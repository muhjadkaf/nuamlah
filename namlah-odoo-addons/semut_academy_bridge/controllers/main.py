"""Jembatan Semut Academy (belajar.lokal.or.id, akademi.lokal.or.id) -> Odoo.

Endpoint:
  POST /api/semut/academy/login   {login, pin, client} -> {token, uid, name}
  POST /api/semut/academy/sync    {token, events, totalXp} -> {karmaAwarded, badgesGranted, totalKarma}
  GET  /api/semut/academy/profile -> {uid, name, karma, badges}

Autentikasi memakai PIN portal Namlah (helper ``verify_pin``: scrypt + fallback
legacy). Token = HMAC-SHA256 bertanggal-kedaluwarsa (30 hari), bukan sesi Odoo.
Token lama ``uid:exp`` tetap diterima; token baru menyisipkan audiens
``semut``/``akademi`` dengan secret yang SAMA (tidak dirotasi).

Idempoten: per uid, server mencatat ``kind:id`` yang sudah diproses
(ir.config_parameter ``namlah.semut.synced.<uid>``), di samping bucket lama
``lessons``/``songs``/``badges``. Lock advisory per uid mencegah dua worker
menghitung karma yang sama. CORS multi-origin ditangani di models/ir_http.py.
"""
import base64
import hashlib
import hmac
import json
import logging
import time
from urllib.parse import urlsplit

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.addons.namlah_api.controllers.helpers import (
    json_error,
    json_ok,
    rate_check,
    rate_record,
    read_json_body,
    service_env,
    verify_pin,
)
from odoo.http import request

_logger = logging.getLogger(__name__)

TOKEN_TTL = 30 * 24 * 3600
TOKEN_SECRET_KEY = 'namlah.semut_academy.token_secret'
SYNCED_KEY = 'namlah.semut.synced.{}'
CLIENTS = ('semut', 'akademi')
DEFAULT_CLIENT = 'semut'
AKADEMI_ORIGIN = 'https://akademi.lokal.or.id'
RATE_SCOPE = 'semut_academy_login'
RATE_LIMIT = 5
RATE_WINDOW = 900

# Semut Academy badge id -> external id modul ini
BADGE_REF = {
    'first': 'semut_academy_bridge.badge_sm_first',
    'kalimba1': 'semut_academy_bridge.badge_sm_kalimba1',
    'kalimba3': 'semut_academy_bridge.badge_sm_kalimba3',
    'kalimba-all': 'semut_academy_bridge.badge_sm_kalimba_all',
    'biola1': 'semut_academy_bridge.badge_sm_biola1',
    'biola-all': 'semut_academy_bridge.badge_sm_biola_all',
    'arab1': 'semut_academy_bridge.badge_sm_arab1',
    'arab-all': 'semut_academy_bridge.badge_sm_arab_all',
    'songs5': 'semut_academy_bridge.badge_sm_songs5',
    'songs10': 'semut_academy_bridge.badge_sm_songs10',
    'akhlak-all': 'semut_academy_bridge.badge_sm_akhlak_all',
    'tasawuf-all': 'semut_academy_bridge.badge_sm_tasawuf_all',
    'all': 'semut_academy_bridge.badge_sm_all',
}

LEGACY_BUCKETS = ('lessons', 'songs', 'badges')
KARMA_BY_KIND = {
    'course_mastered': 15,
    'forum_post': 5,
}


# ------------------------------------------------------------------ konfigurasi

def _icp_get(key, default=''):
    try:
        return service_env()['ir.config_parameter'].sudo().get_str(key, default)
    except Exception:
        return default


def _icp_set(key, value):
    env = service_env()
    param = env['ir.config_parameter'].sudo().search([('key', '=', key)], limit=1)
    if param:
        param.write({'value': value})
    else:
        env['ir.config_parameter'].sudo().set_str(key, value)


def _secret():
    s = _icp_get(TOKEN_SECRET_KEY, '')
    if not s:
        import secrets as _secrets
        s = _secrets.token_hex(32)
        _icp_set(TOKEN_SECRET_KEY, s)
    return s


# ---------------------------------------------------------------------- token

def _make_token(uid, audience=None):
    """Token ``uid:exp`` (legacy) atau ``uid:exp:aud`` (multi-origin)."""
    audience = str(audience).strip() if audience is not None else None
    exp = int(time.time()) + TOKEN_TTL
    payload = f'{uid}:{exp}' if not audience else f'{uid}:{exp}:{audience}'
    sig = hmac.new(_secret().encode(), payload.encode(), hashlib.sha256).hexdigest()
    return base64.urlsafe_b64encode(payload.encode()).decode().rstrip('=') + '.' + sig


def _read_token(token, expected_aud=None):
    """Kembalikan uid bila tanda tangan/expired/audiens valid, jika tidak None.

    Token lama tanpa audiens diterima untuk audiens apa pun; token baru hanya
    diterima bila ``expected_aud`` kosong atau sama dengan audiens token.
    """
    try:
        b64, sig = str(token or '').rsplit('.', 1)
        payload = base64.urlsafe_b64decode(b64 + '=' * (-len(b64) % 4)).decode()
        parts = payload.split(':')
        if len(parts) == 2:
            uid_s, exp_s = parts
            aud = None
        elif len(parts) == 3:
            uid_s, exp_s, aud = parts
        else:
            return None
        expect = hmac.new(_secret().encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expect, sig):
            return None
        if int(exp_s) < int(time.time()):
            return None
        if aud and expected_aud and aud != expected_aud:
            return None
        return int(uid_s)
    except Exception:
        return None


# --------------------------------------------------------------------- umum

def _normalize_login(raw):
    digits = ''.join(ch for ch in str(raw or '') if ch.isdigit())
    if not digits:
        return ''
    if digits.startswith('0062'):
        digits = digits[2:]
    elif digits.startswith('0'):
        digits = '62' + digits[1:]
    elif digits.startswith('8'):
        digits = '62' + digits
    return digits


def _origin_of(value):
    """Normalkan header menjadi ``scheme://host[:port]`` (sama seperti ir_http)."""
    try:
        parts = urlsplit((value or '').strip())
        if parts.scheme and parts.netloc:
            return f'{parts.scheme.lower()}://{parts.netloc.lower()}'
    except (AttributeError, TypeError, ValueError):
        pass
    return ''


def _expected_audience(body=None):
    """Audiens token: ``client`` dari body/query, atau origin akademi, else semut."""
    client = ''
    if isinstance(body, dict):
        client = str(body.get('client') or '').strip().lower()
    if client not in CLIENTS:
        args = getattr(getattr(request, 'httprequest', None), 'args', {}) or {}
        client = str(args.get('client') or '').strip().lower()
    if client in CLIENTS:
        return client
    http_request = getattr(request, 'httprequest', None)
    headers = getattr(http_request, 'headers', {}) or {}
    if _origin_of(headers.get('Origin')) == AKADEMI_ORIGIN:
        return 'akademi'
    return DEFAULT_CLIENT


def _nilai_karma(value):
    """Nilai karma dari payload lama; non-numerik dibaca 0 (jangan sampai 500)."""
    try:
        return int(value or 0)
    except (TypeError, ValueError, OverflowError):
        try:
            return int(float(value))
        except (TypeError, ValueError, OverflowError):
            return 0


# ------------------------------------------------------------- idempotensi

def _synced(uid):
    """Baca bentuk lama (bucket) dan bentuk baru (``kind:id``)."""
    try:
        raw = _icp_get(SYNCED_KEY.format(uid), '{}')
        data = json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}

    buckets = {}
    for name in LEGACY_BUCKETS:
        value = data.get(name)
        if isinstance(value, dict):
            value = list(value.keys())
        buckets[name] = {str(item) for item in value} if isinstance(value, (list, tuple, set)) else set()

    keys = set()
    for field in ('keys', 'events'):
        value = data.get(field)
        if isinstance(value, dict):
            keys.update(str(item) for item in value.keys())
        elif isinstance(value, (list, tuple, set)):
            for item in value:
                if isinstance(item, dict):
                    if item.get('key'):
                        keys.add(str(item['key']))
                    elif item.get('kind') and item.get('id') is not None:
                        keys.add(f"{item['kind']}:{item['id']}")
                else:
                    keys.add(str(item))
    return data, buckets, keys


def _save_synced(uid, old_data, buckets, keys):
    payload = {
        key: value for key, value in (old_data or {}).items()
        if key not in LEGACY_BUCKETS and key not in ('keys', 'events')
    }
    for name in LEGACY_BUCKETS:
        payload[name] = sorted(buckets.get(name) or [])
    # `events` adalah alias agar pembaca lama maupun baru mengenali key baru.
    payload['keys'] = sorted(keys)
    payload['events'] = sorted(keys)
    _icp_set(SYNCED_KEY.format(uid), json.dumps(payload))


# ---------------------------------------------------------- handler event

def _add_to_bucket(ctx, bucket, eid, karma):
    if eid in ctx['buckets'][bucket]:
        return 0
    ctx['buckets'][bucket].add(eid)
    return karma


def _handle_lesson(ctx, _ev, eid, nilai_karma):
    return _add_to_bucket(ctx, 'lessons', eid, max(0, nilai_karma))


def _handle_song(ctx, _ev, eid, nilai_karma):
    return _add_to_bucket(ctx, 'songs', eid, max(0, nilai_karma))


def _badge_granted(env, badge_id, uid):
    return bool(env['gamification.badge.user'].sudo().search_count([
        ('badge_id', '=', badge_id), ('user_id', '=', uid),
    ]))


def _badge_create(env, badge_id, uid):
    return env['gamification.badge.user'].sudo().create({
        'badge_id': badge_id,
        'user_id': uid,
    })


def _handle_badge(ctx, _ev, eid, _nilai_karma):
    env = ctx['env']
    try:
        badge = env.ref(BADGE_REF[eid], raise_if_not_found=False)
    except Exception:
        badge = None
    if not badge:
        # Tidak ditandai selesai: boleh dicoba lagi saat data badge tersedia.
        return None
    if _badge_granted(env, badge.id, ctx['uid']):
        ctx['buckets']['badges'].add(eid)
        return 0
    try:
        _badge_create(env, badge.id, ctx['uid'])
    except Exception:
        _logger.warning('Semut Academy: badge create gagal untuk %s/%s', ctx['uid'], eid, exc_info=True)
        # Gagal => jangan tandai selesai dan jangan masukkan badgesGranted.
        return None
    ctx['buckets']['badges'].add(eid)
    ctx['badge_names'].append(badge.name)
    return 0


def _handle_quiz(ctx, ev, _eid, _nilai_karma):
    if not ev.get('correct'):
        return 0
    return 20 if ev.get('first_try') else 10


def _fixed_karma(amount):
    def handler(_ctx, _ev, _eid, _nilai_karma):
        return amount
    return handler


EVENT_HANDLERS = {
    'lesson': _handle_lesson,
    'lesson_completed': _handle_lesson,
    'song': _handle_song,
    'badge': _handle_badge,
    'quiz_answered': _handle_quiz,
    'course_mastered': _fixed_karma(KARMA_BY_KIND['course_mastered']),
    'forum_post': _fixed_karma(KARMA_BY_KIND['forum_post']),
}


# ---------------------------------------------------------------- controller

class SemutAcademyBridge(http.Controller):

    @namlah_route('/api/semut/academy/login', type='http', auth='none', methods=['POST', 'OPTIONS'], csrf=False,
                  peran=['member'], scope=['koloni'])
    def login(self, **_):
        body = read_json_body() or {}
        login = _normalize_login(body.get('login'))
        pin = str(body.get('pin') or '').strip()
        client_raw = str(body.get('client') or '').strip().lower()
        if client_raw and client_raw not in CLIENTS:
            return json_error(400, 'client harus semut atau akademi.')
        client = client_raw or _expected_audience(body)
        if not login or not pin:
            return json_error(400, 'login dan pin wajib diisi.')

        env = service_env()
        ip = getattr(getattr(request, 'httprequest', None), 'remote_addr', '') or ''
        if not rate_check(RATE_SCOPE, login, ip, RATE_LIMIT, RATE_WINDOW, env=env):
            response = json_error(429, 'Terlalu banyak percobaan login. Coba lagi dalam 15 menit.')
            response.headers['Retry-After'] = str(RATE_WINDOW)
            return response

        user = env['res.users'].sudo().search([('login', '=', login)], limit=1)
        if not user or not verify_pin(env, user.id, pin):
            # Hanya percobaan PIN gagal yang dicatat, bukan login sukses/429.
            rate_record(RATE_SCOPE, login, ip, env=env)
            return json_error(401, 'Login atau PIN salah.')

        return json_ok({
            'token': _make_token(user.id, audience=client),
            'uid': user.id,
            'name': user.partner_id.name or user.login,
        })

    @namlah_route('/api/semut/academy/sync', type='http', auth='none', methods=['POST', 'OPTIONS'], csrf=False,
                  peran=['member'], scope=['koloni'])
    def sync(self, **_):
        body = read_json_body() or {}
        uid = _read_token(
            str(body.get('token') or ''),
            expected_aud=_expected_audience(body),
        )
        if not uid:
            return json_error(401, 'Token tidak valid atau kedaluarsa. Login ulang.')
        env = service_env()
        user = env['res.users'].sudo().browse(uid).exists()
        if not user:
            return json_error(404, 'User tidak ditemukan.')

        env.cr.execute(
            'SELECT pg_advisory_xact_lock(hashtext(%s))',
            (f'semut_academy_sync:{uid}',),
        )

        old_data, buckets, done_keys = _synced(uid)
        ctx = {
            'env': env,
            'uid': uid,
            'buckets': buckets,
            'keys': done_keys,
            'badge_names': [],
            'deltas': [],
        }

        events = body.get('events')
        if not isinstance(events, list):
            events = []
        for ev in events:
            if not isinstance(ev, dict):
                continue
            kind = str(ev.get('kind') or '').strip().lower()
            handler = EVENT_HANDLERS.get(kind)
            if handler is None:
                continue
            eid = str(ev.get('id') or '').strip()
            if not eid:
                continue
            key = f'{kind}:{eid}'
            if key in done_keys:
                continue
            delta = handler(ctx, ev, eid, _nilai_karma(ev.get('xp')))
            if delta is None:
                continue  # gagal (mis. badge): key tidak ditandai, boleh retry
            done_keys.add(key)
            if delta:
                ctx['deltas'].append((key, int(delta)))

        running = int(user.karma or 0)
        tracking = env['gamification.karma.tracking'].sudo()
        for key, delta in ctx['deltas']:
            new_value = running + delta
            tracking.create({
                'user_id': user.id,
                'old_value': running,
                'new_value': new_value,
                'reason': f'Semut Academy: {key} (+{delta} karma)',
                'origin_ref': f'res.users,{user.id}',
            })
            running = new_value

        _save_synced(uid, old_data, buckets, done_keys)

        # Karma adalah field stored compute dari tracking terakhir (Q7).
        user.invalidate_recordset(['karma', 'karma_tracking_ids'])
        total_karma = int(user.karma or 0)

        return json_ok({
            'karmaAwarded': sum(delta for _key, delta in ctx['deltas']),
            'badgesGranted': ctx['badge_names'],
            'totalKarma': total_karma,
        })

    @namlah_route('/api/semut/academy/profile', type='http', auth='none', methods=['GET', 'OPTIONS'], csrf=False,
                  peran=['member'], scope=['koloni'])
    def profile(self, **_):
        http_request = getattr(request, 'httprequest', None)
        authorization = ''
        try:
            authorization = http_request.headers.get('Authorization') or ''
        except AttributeError:
            pass
        token = ''
        if authorization.lower().startswith('bearer '):
            token = authorization[7:].strip()
        if not token:
            args = getattr(http_request, 'args', {}) or {}
            token = str(args.get('token') or '')
        uid = _read_token(token, expected_aud=_expected_audience())
        if not uid:
            return json_error(401, 'Token tidak valid atau kedaluarsa. Login ulang.')
        env = service_env()
        user = env['res.users'].sudo().browse(uid).exists()
        if not user:
            return json_error(404, 'User tidak ditemukan.')
        badges = [
            row.badge_id.name for row in env['gamification.badge.user'].sudo().search([
                ('user_id', '=', uid),
            ]) if row.badge_id
        ]
        return json_ok({
            'uid': uid,
            'name': user.partner_id.name or user.login,
            'karma': int(user.karma or 0),
            'badges': badges,
        })
