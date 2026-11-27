"""
Token LiveKit — dipakai app Flutter (namlah_app) & UI web Discuss untuk bergabung
ke room call.

Keputusan owner (15 Nov 2026): semua telepon/video call memakai **LiveKit self-hosted**
di infra lokal.or.id — termasuk Discuss (lihat Docs/RTC-DISCUSS-PROPOSAL.md).

Endpoint:
  POST /api/livekit/token
    Body: {"channelId": 123}   → room = namlah-discuss-<id> (validasi membership channel)
          {"room": "namlah-..."} → room bebas (prefix `namlah-`, ratu/admin/semut saja)
    Resp: {"ok": true, "url", "token", "room", "identity", "expiresAt"}

Konfigurasi via ir.config_parameter (System Parameters), JANGAN di-commit ke repo:
  namlah.livekit.url          contoh: wss://rtc.lokal.or.id
  namlah.livekit.api_key      API key LiveKit (public)
  namlah.livekit.api_secret   API secret LiveKit (RAHASIA — never in git/klien)
  namlah.livekit.ttl_seconds  umur token (default 3600, clamp 300..21600)

Identitas diambil server-side dari session Odoo — tidak pernah dari body.
"""
import base64
import hashlib
import hmac
import json
import logging
import re
import secrets
import time
from datetime import datetime, timezone
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import get_actor, is_admin, is_ratu_or_admin, json_error, json_ok, read_json_body, service_env

_logger = logging.getLogger(__name__)

ROOM_RE = re.compile(r'^namlah-[a-z0-9][a-z0-9-]{0,63}$')
ROOM_PREFIX = 'namlah-'
DEFAULT_TTL = 3600
MIN_TTL, MAX_TTL = 300, 21600
INVITE_TYP = 'namlah-lk-invite'
INVITE_DEFAULT_TTL = 86400
INVITE_MIN_TTL, INVITE_MAX_TTL = 300, 604800


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')


def _unb64url(value: str) -> bytes:
    return base64.urlsafe_b64decode(str(value) + '=' * (-len(str(value)) % 4))


def _sign(secret, header, payload):
    """JWT HS256 dengan payload kanonik (dipakai token LiveKit & undangan)."""
    signing_input = (
        _b64url(json.dumps(header, separators=(',', ':'), sort_keys=True).encode())
        + '.'
        + _b64url(json.dumps(payload, separators=(',', ':'), sort_keys=True).encode())
    )
    sig = hmac.new(secret.encode('utf-8'), signing_input.encode('ascii'), hashlib.sha256).digest()
    return signing_input + '.' + _b64url(sig)


def _config():
    icp = request.env['ir.config_parameter'].sudo()
    url = (icp.get_str('namlah.livekit.url', '') or '').strip()
    key = (icp.get_str('namlah.livekit.api_key', '') or '').strip()
    secret = (icp.get_str('namlah.livekit.api_secret', '') or '').strip()
    try:
        ttl = int((icp.get_str('namlah.livekit.ttl_seconds', str(DEFAULT_TTL)) or str(DEFAULT_TTL)).strip())
    except ValueError:
        ttl = DEFAULT_TTL
    ttl = max(MIN_TTL, min(ttl, MAX_TTL))
    return url, key, secret, ttl


def _session_user():
    """uid dari session (bukan body). None bila tidak login."""
    uid = getattr(getattr(request, 'session', None), 'uid', None)
    return uid or None


def _identity_and_name(uid):
    """Identitas stabil per device; nama tampilan dari partner."""
    actor = get_actor()
    user = request.env['res.users'].sudo().browse(uid).exists()
    partner = user.partner_id if user else None
    name = (partner.name if partner else None) or (actor or {}).get('name') or user.login or 'user'
    if actor:
        base = f"semut-{actor['partnerId']}"
    else:
        base = f'user-{uid}'
    # suffix unik agar 2 device dengan akun yang sama tidak saling melempar sesi
    return f'{base}-{secrets.token_hex(3)}', name, actor


def _invite_dm_target(actor, partner_id):
    """Resolusi penerima DM — samakan dengan aturan /api/social/messages POST."""
    env = service_env()
    if is_admin(actor) and not (actor.get('koloniCode') or ''):
        target = env['res.partner'].browse(partner_id).exists()
        if not target or target.x_namlah_is_koloni:
            return None
        return target

    effective = (actor.get('koloniCode') or '').strip()
    target = env['res.partner'].search([
        ('id', '=', partner_id),
        ('x_namlah_koloni_code', '=', effective),
        ('x_namlah_is_koloni', '=', False),
    ], limit=1)
    if target:
        return target
    ratu = env['x_namlah.membership'].search([
        ('x_partner_id', '=', partner_id),
        ('x_status', '=', 'active'),
        ('x_role_code', 'in', ['ratu', 'admin']),
    ], limit=1)
    if ratu:
        target = env['res.partner'].browse(partner_id).exists()
        if target and not target.x_namlah_is_koloni:
            return target
    return None


def _channel_allowed(channel, uid):
    env = service_env()
    user = env['res.users'].browse(uid)
    if user._is_admin():
        return True
    if channel.group_public_id:
        groups = user.all_group_ids.ids
        return channel.group_public_id.id in groups
    # channel tanpa group pembatas: semua user internal boleh join
    return True


def _make_token(api_key, secret, identity, name, room, ttl, metadata, grants=None):
    now = int(time.time())
    video = dict(grants or {
        'roomJoin': True,
        'roomCreate': True,
        'canPublish': True,
        'canSubscribe': True,
        'canPublishData': True,
    })
    video['room'] = room
    payload = {
        'iss': api_key,
        'sub': identity,
        'nbf': now,
        'exp': now + ttl,
        'name': name,
        'metadata': json.dumps(metadata, separators=(',', ':')),
        'video': video,
    }
    return _sign(secret, {'alg': 'HS256', 'typ': 'JWT'}, payload)


def _make_invite(secret, room, ttl, source):
    """Undangan bertanda tangan untuk link publik /call/<slug>?inv=..."""
    now = int(time.time())
    payload = {
        'typ': INVITE_TYP,
        'iss': 'namlah_api',
        'room': room,
        'source': source,
        'iat': now,
        'exp': now + ttl,
        'nonce': secrets.token_hex(8),
    }
    return _sign(secret, {'alg': 'HS256', 'typ': 'JWT'}, payload)


def _lk_http_url(url):
    u = (url or '').strip()
    if u.startswith('wss://'):
        return 'https://' + u[6:]
    if u.startswith('ws://'):
        return 'http://' + u[5:]
    return u.rstrip('/')


def _lk_api_token(api_key, secret, room):
    now = int(time.time())
    payload = {
        'iss': api_key,
        'sub': 'namlah-server',
        'nbf': now,
        'exp': now + 60,
        'video': {'roomAdmin': True, 'room': room},
    }
    return _sign(secret, {'alg': 'HS256', 'typ': 'JWT'}, payload)


def _lk_room_participants(url, api_key, secret, room):
    base = _lk_http_url(url)
    if not base:
        return {'ok': False, 'error': 'LiveKit URL kosong.'}
    token = _lk_api_token(api_key, secret, room)
    endpoint = base + '/twirp/livekit.RoomService/ListParticipants'
    body = json.dumps({'room': room}).encode('utf-8')
    req = Request(endpoint, data=body, headers={
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + token,
    }, method='POST')
    try:
        with urlopen(req, timeout=8) as resp:
            raw = resp.read().decode('utf-8', errors='replace')
    except HTTPError as e:
        raw = e.read().decode('utf-8', errors='replace') if hasattr(e, 'read') else ''
        return {'ok': False, 'error': f'LiveKit HTTP {getattr(e, "code", "?")}', 'detail': raw[:300]}
    except URLError as e:
        return {'ok': False, 'error': f'LiveKit tidak terjangkau: {getattr(e, "reason", e)}'}
    except Exception as e:
        return {'ok': False, 'error': str(e)}
    try:
        data = json.loads(raw) if raw else {}
    except Exception:
        return {'ok': False, 'error': 'Respons LiveKit tidak valid.'}
    participants = []
    for p in data.get('participants') or []:
        identity = str(p.get('identity') or '')
        participants.append({
            'identity': identity,
            'name': str(p.get('name') or identity or 'Tamu'),
            'isGuest': identity.startswith('guest-'),
            'joinedAt': p.get('joinedAt'),
        })
    return {'ok': True, 'participants': participants, 'count': len(participants)}


def _invite_revoked(claims):
    """Cek pencabutan berbasis ir.config_parameter (tanpa tabel baru)."""
    try:
        icp = request.env['ir.config_parameter'].sudo()
        min_iat = int((icp.get_str('namlah.livekit.invite_min_iat', '0') or '0').strip() or 0)
        if int(claims.get('iat') or 0) < min_iat:
            return True
        raw = (icp.get_str('namlah.livekit.invite_revoked_nonces', '') or '').strip()
        if raw:
            revoked = [x.strip() for x in raw.split(',') if x.strip()]
            nonce = str(claims.get('nonce') or '').strip()
            if nonce and nonce in revoked:
                return True
    except Exception:
        return False
    return False


def _verify_invite(secret, invite):
    """Kembalikan klaim undangan yang sah, atau None."""
    try:
        parts = str(invite or '').split('.')
        if len(parts) != 3:
            return None
        head, body, signature = parts
        expected = _b64url(hmac.new(
            secret.encode('utf-8'), f'{head}.{body}'.encode('ascii'), hashlib.sha256).digest())
        if not hmac.compare_digest(expected, signature):
            return None
        claims = json.loads(_unb64url(body).decode('utf-8'))
        if claims.get('typ') != INVITE_TYP:
            return None
        now = int(time.time())
        if int(claims.get('exp') or 0) <= now or int(claims.get('iat') or 0) > now + 60:
            return None
        if not ROOM_RE.match(str(claims.get('room') or '')):
            return None
        if _invite_revoked(claims):
            return None
        return claims
    except Exception:
        return None


class NamlahLivekitApi(http.Controller):

    @namlah_route('/api/livekit/invite', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def invite(self, **_):
        """Undangan link publik. Host wajib login; tamu tidak perlu akun."""
        uid = _session_user()
        if not uid:
            return json_error(401, 'Sesi tidak aktif. Login dulu.')

        _url, api_key, secret, _ttl = _config()
        if not api_key or not secret:
            return json_error(503, 'LiveKit belum dikonfigurasi. Set namlah.livekit.url/api_key/api_secret di System Parameters.')

        body = read_json_body()
        channel_id = body.get('channelId')
        partner_id = body.get('partnerId')
        room_arg = str(body.get('room') or '').strip().lower()
        env = service_env()
        actor = get_actor()

        if channel_id not in (None, ''):
            try:
                channel_id = int(channel_id)
            except (TypeError, ValueError):
                return json_error(400, 'channelId harus bilangan bulat.')
            channel = env['discuss.channel'].browse(channel_id).exists()
            if not channel:
                return json_error(404, 'Channel tidak ditemukan.')
            if not _channel_allowed(channel, uid):
                return json_error(403, 'Bukan member channel ini.')
            room = f'{ROOM_PREFIX}discuss-{channel.id}'
            title = (channel.name or 'Panggilan Namlah').strip()
            source = {'kind': 'discuss', 'channelId': channel.id, 'title': title}
        elif partner_id not in (None, ''):
            if not actor:
                return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
            try:
                partner_id = int(partner_id)
            except (TypeError, ValueError):
                return json_error(400, 'partnerId harus bilangan bulat.')
            if partner_id <= 0 or partner_id == actor['partnerId']:
                return json_error(400, 'Partner tidak valid.')
            target = _invite_dm_target(actor, partner_id)
            if not target:
                return json_error(403, 'Penerima bukan anggota koloni ini.')
            # Buat channel dengan identitas host agar host menjadi member.
            # sudo() hanya melewati ACL (user biasa tidak punya akses discuss.channel),
            # env.user tetap host sehingga _get_or_create_chat memakai partner host.
            try:
                channel = request.env(user=uid)['discuss.channel'].sudo()._get_or_create_chat([target.id])
            except Exception:
                _logger.warning('Gagal membuat channel DM untuk invite', exc_info=True)
                return json_error(500, 'Gagal menyiapkan percakapan DM.')
            room = f'{ROOM_PREFIX}discuss-{channel.id}'
            title = f"Panggilan dengan {(target.name or 'Anggota').strip()}"
            source = {'kind': 'dm', 'channelId': channel.id, 'partnerId': target.id, 'title': title}
        elif room_arg:
            if not ROOM_RE.match(room_arg):
                return json_error(400, 'room harus cocok pola namlah-<slug> (a-z, 0-9, dash; maks 71 karakter).')
            room = room_arg
            source = {'kind': 'meeting', 'title': 'Ruang Panggilan Namlah'}
        else:
            return json_error(400, 'Isi salah satu: {"channelId": <id>}, {"partnerId": <id>}, atau {"room": "namlah-<slug>"}.')

        try:
            invite_ttl = int(body.get('ttlSeconds') or INVITE_DEFAULT_TTL)
        except (TypeError, ValueError):
            invite_ttl = INVITE_DEFAULT_TTL
        invite_ttl = max(INVITE_MIN_TTL, min(invite_ttl, INVITE_MAX_TTL))

        invite = _make_invite(secret, room, invite_ttl, source)
        slug = room[len(ROOM_PREFIX):]
        base = request.httprequest.host_url.rstrip('/')
        invite_url = f'{base}/call/{slug}?inv={quote(invite)}'
        expires_at = datetime.fromtimestamp(int(time.time()) + invite_ttl, tz=timezone.utc).isoformat()
        return json_ok({
            'inviteUrl': invite_url,
            'invite': invite,
            'room': room,
            'expiresAt': expires_at,
        })

    @namlah_route('/api/livekit/invite/revoke', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def invite_revoke(self, **_):
        """Cabut undangan (SOP insiden). Hanya ratu/admin."""
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak aktif. Login dulu.')
        if not (is_admin(actor) or is_ratu_or_admin(actor)):
            return json_error(403, 'Hanya ratu/admin yang boleh mencabut undangan.')

        body = read_json_body()
        scope = str(body.get('scope') or '').strip().lower()
        nonce = str(body.get('nonce') or '').strip()

        icp = request.env['ir.config_parameter'].sudo()
        revoked_nonces = []

        if scope == 'all':
            now = int(time.time())
            icp.set_str('namlah.livekit.invite_min_iat', str(now))
            result = {'scope': 'all', 'inviteMinIat': now}
        elif nonce:
            if not re.fullmatch(r'[a-f0-9]{8,32}', nonce):
                return json_error(400, 'nonce tidak valid.')
            raw = (icp.get_str('namlah.livekit.invite_revoked_nonces', '') or '').strip()
            revoked_nonces = [x.strip() for x in raw.split(',') if x.strip()]
            if nonce not in revoked_nonces:
                revoked_nonces.append(nonce)
            # simpan 200 terbaru agar param tidak membengkak
            revoked_nonces = revoked_nonces[-200:]
            icp.set_str('namlah.livekit.invite_revoked_nonces', ','.join(revoked_nonces))
            result = {'scope': 'nonce', 'nonce': nonce, 'revokedCount': len(revoked_nonces)}
        else:
            return json_error(400, 'Isi {"scope":"all"} atau {"nonce":"<nonce>"}. ')

        _logger.info('LiveKit invite revoked by actor=%s result=%s', actor.get('partnerId'), result)
        return json_ok(result)

    @namlah_route('/api/livekit/guest-token', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def guest_token(self, **_):
        """Token tamu: identitas dari undangan bertanda tangan, bukan dari sesi."""
        url, api_key, secret, ttl = _config()
        if not url or not api_key or not secret:
            return json_error(503, 'LiveKit belum dikonfigurasi. Set namlah.livekit.url/api_key/api_secret di System Parameters.')

        body = read_json_body()
        claims = _verify_invite(secret, body.get('invite'))
        if not claims:
            return json_error(403, 'Undangan tidak valid atau sudah kedaluwarsa.')

        room = claims['room']
        name = re.sub(r'[\x00-\x1f\x7f]', '', str(body.get('name') or 'Tamu').strip())[:40] or 'Tamu'
        nonce = str(claims.get('nonce') or '')[:8]
        identity = f'guest-{nonce}-{secrets.token_hex(3)}'
        metadata = {
            'kind': 'guest',
            'room': room,
            'inviteId': claims.get('nonce') or '',
            'source': claims.get('source') or {},
            'name': name,
        }
        # Tamu tidak boleh membuat room / mengirim data ke peserta lain.
        grants = {
            'roomJoin': True,
            'roomCreate': False,
            'canPublish': True,
            'canSubscribe': True,
            'canPublishData': False,
        }
        token = _make_token(api_key, secret, identity, name, room, ttl, metadata, grants=grants)
        expires_at = datetime.fromtimestamp(int(time.time()) + ttl, tz=timezone.utc).isoformat()
        return json_ok({
            'url': url,
            'token': token,
            'room': room,
            'identity': identity,
            'name': name,
            'expiresAt': expires_at,
        })

    @namlah_route('/api/livekit/token', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def token(self, **_):
        uid = _session_user()
        if not uid:
            return json_error(401, 'Sesi tidak aktif. Login dulu.')

        url, api_key, secret, ttl = _config()
        if not url or not api_key or not secret:
            return json_error(503, 'LiveKit belum dikonfigurasi. Set namlah.livekit.url/api_key/api_secret di System Parameters.')

        body = read_json_body()
        channel_id = body.get('channelId')
        room_arg = str(body.get('room') or '').strip()

        env = service_env()
        metadata = {}

        if channel_id not in (None, ''):
            try:
                channel_id = int(channel_id)
            except (TypeError, ValueError):
                return json_error(400, 'channelId harus bilangan bulat.')
            channel = env['discuss.channel'].browse(channel_id).exists()
            if not channel:
                return json_error(404, 'Channel tidak ditemukan.')
            if not _channel_allowed(channel, uid):
                return json_error(403, 'Bukan member channel ini.')
            room = f'{ROOM_PREFIX}discuss-{channel.id}'
            metadata = {'kind': 'discuss', 'channelId': channel.id}
        elif room_arg:
            room = room_arg.lower()
            if not ROOM_RE.match(room):
                return json_error(400, 'room harus cocok pola namlah-<slug> (a-z, 0-9, dash; maks 71 karakter).')
            metadata = {'kind': 'meeting'}
        else:
            return json_error(400, 'Isi salah satu: {"channelId": <id>} atau {"room": "namlah-<slug>"}.')

        identity, name, actor = _identity_and_name(uid)
        if actor:
            metadata['semutId'] = actor['semutId']
            metadata['koloniCode'] = actor['koloniCode']

        token = _make_token(api_key, secret, identity, name, room, ttl, metadata)
        expires_at = datetime.fromtimestamp(int(time.time()) + ttl, tz=timezone.utc).isoformat()
        return json_ok({
            'url': url,          # dipakai klien sebagai wss URL LiveKit
            'token': token,
            'room': room,
            'identity': identity,
            'expiresAt': expires_at,
        })

    @namlah_route('/api/livekit/room-status', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def room_status(self, **_):
        uid = _session_user()
        if not uid:
            return json_error(401, 'Sesi tidak aktif. Login dulu.')

        url, api_key, secret, _ttl = _config()
        if not url or not api_key or not secret:
            return json_error(503, 'LiveKit belum dikonfigurasi.')

        body = read_json_body()
        channel_id = body.get('channelId')
        room_arg = str(body.get('room') or '').strip()
        env = service_env()

        if channel_id not in (None, ''):
            try:
                channel_id = int(channel_id)
            except (TypeError, ValueError):
                return json_error(400, 'channelId harus bilangan bulat.')
            channel = env['discuss.channel'].browse(channel_id).exists()
            if not channel:
                return json_error(404, 'Channel tidak ditemukan.')
            if not _channel_allowed(channel, uid):
                return json_error(403, 'Bukan member channel ini.')
            room = f'{ROOM_PREFIX}discuss-{channel.id}'
        elif room_arg:
            room = room_arg.lower()
            if not ROOM_RE.match(room):
                return json_error(400, 'room tidak valid.')
        else:
            return json_error(400, 'Isi channelId atau room.')

        status = _lk_room_participants(url, api_key, secret, room)
        if not status.get('ok'):
            return json_ok({
                'ok': True,
                'room': room,
                'active': False,
                'count': 0,
                'participants': [],
                'livekitError': status.get('error'),
            })
        participants = status.get('participants') or []
        return json_ok({
            'ok': True,
            'room': room,
            'active': len(participants) > 0,
            'count': len(participants),
            'participants': participants,
        })
