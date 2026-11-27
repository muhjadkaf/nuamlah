"""
API Discuss untuk app/webapp Komunitas (member internal).

Mengikuti pola namlah_api: sesi cookie Odoo → actor (bukan body), service_env
(admin teknis) untuk akses model; identitas asli actor tercatat sebagai author.

Endpoint:
  GET  /api/discuss/channels                → daftar channel + unread + penulis terakhir
  GET  /api/discuss/channel/<id>/messages   → halaman pesan (query: before, limit)
  POST /api/discuss/channel/<id>/message    → kirim pesan (body: {body, parentId?})
  POST /api/discuss/channel/<id>/seen       → tandai semua pesan sebagai terbaca
"""
import json
import logging

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request
from odoo.tools import html2plaintext

from odoo.addons.namlah_api.controllers.helpers import get_actor, service_env

_logger = logging.getLogger(__name__)


# ----------------------------------------------------------------- responses

def json_ok(data, status=200):
    body = dict(data or {})
    body.setdefault('ok', True)
    return request.make_json_response(body, headers={'Cache-Control': 'no-store, max-age=0'}, status=status)


def json_error(status, error, **extra):
    return request.make_json_response({'ok': False, 'error': error, **extra}, headers={'Cache-Control': 'no-store, max-age=0'}, status=status)


def read_json_body():
    try:
        raw = request.httprequest.get_data(cache=True) or b'{}'
        return json.loads(raw.decode('utf-8')) if raw.strip() else {}
    except Exception:
        return {}


# ----------------------------------------------------------------- helpers

def _ally_codes(env, koloni_code):
    """Kode koloni semut + koloni mitra aliansi 'approved' (dua arah)."""
    koloni_code = (koloni_code or '').strip()
    if not koloni_code:
        return set()
    codes = {koloni_code}
    links = env['x_namlah.koloni.link'].search([
        ('x_status', '=', 'approved'),
        '|',
        ('x_from_koloni_code', '=', koloni_code),
        ('x_to_koloni_code', '=', koloni_code),
    ])
    for link in links:
        for code in (link.x_from_koloni_code, link.x_to_koloni_code):
            if code:
                codes.add(code)
    return codes


def _can_see_channel(env, actor, channel):
    """Scope koloni: channel ber-koloni hanya untuk semut koloni itu (+ mitra
    aliansi Approved) atau admin sistem. Channel kosong = lintas koloni."""
    kol = getattr(channel, 'x_namlah_koloni_code', None)
    if not kol:
        return True
    if (actor.get('roleCode') or '').lower() == 'admin':
        return True
    return kol in _ally_codes(env, actor.get('koloniCode'))


def _check_access(env, actor, channel):
    """Kembalikan pesan error bila akses ditolak, None bila lolos."""
    groups = env['res.users'].browse(actor['uid']).all_group_ids.ids
    if channel.group_public_id and channel.group_public_id.id not in groups:
        return 'Bukan member channel ini.'
    if not _can_see_channel(env, actor, channel):
        return 'Channel khusus koloni Anda (dan koloni beraliansi).'
    return None


def _visible_channels(env, actor):
    groups = env['res.users'].browse(actor['uid']).all_group_ids.ids
    channels = env['discuss.channel'].search([('channel_type', '=', 'channel'), ('active', '=', True)])
    visible = channels.filtered(lambda ch: not ch.group_public_id or ch.group_public_id.id in groups)
    return visible.filtered(lambda ch: _can_see_channel(env, actor, ch))


def _member(env, channel, partner_id):
    return env['discuss.channel.member'].search([('channel_id', '=', channel.id), ('partner_id', '=', partner_id)], limit=1)


def _can_post(env, channel, actor):
    member = _member(env, channel, actor['partnerId'])
    if member and (member.channel_role or '').lower() in ('admin', 'owner'):
        return True
    if (actor.get('roleCode') or '').lower() in ('ratu', 'admin'):
        return True
    user = env['res.users'].browse(actor['uid'])
    if user._is_admin():
        return True
    return not channel.is_readonly


def _message_preview(m):
    if not m:
        return None
    return {
        'id': m['id'],
        'body': html2plaintext(m.get('body') or '').strip(),
        'author': (m.get('author_id') or (0, ''))[1],
        'date': m['date'].isoformat() if m.get('date') else '',
    }


# ----------------------------------------------------------------- routes

class NamlahDiscussApi(http.Controller):

    @namlah_route('/api/discuss/channels', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def channels(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        channels = _visible_channels(env, actor)
        if not channels:
            return json_ok({'channels': []})

        channel_ids = channels.ids
        # Pesan terakhir per channel (1 query, ambil id terbesar dulu)
        last_rows = env['mail.message'].search_read(
            [('model', '=', 'discuss.channel'), ('res_id', 'in', channel_ids), ('message_type', '=', 'comment')],
            ['res_id', 'id', 'body', 'author_id', 'date'],
            order='id desc',
        )
        last_by_channel = {}
        total_unread_query = []
        for row in last_rows:
            last_by_channel.setdefault(row['res_id'], row)
        # Member actor
        members = env['discuss.channel.member'].search([
            ('channel_id', 'in', channel_ids),
            ('partner_id', '=', actor['partnerId']),
        ])
        member_by_channel = {m.channel_id.id: m for m in members}
        out = []
        for ch in channels:
            lm = last_by_channel.get(ch.id)
            member = member_by_channel.get(ch.id)
            seen_id = 0
            if member and member.seen_message_id:
                seen_id = member.seen_message_id.id
            unread = 0
            if lm:
                unread = env['mail.message'].search_count([
                    ('model', '=', 'discuss.channel'),
                    ('res_id', '=', ch.id),
                    ('message_type', '=', 'comment'),
                    ('id', '>', seen_id),
                ])
            out.append({
                'id': ch.id,
                'name': ch.name,
                'description': ch.description or '',
                'category': ch.discuss_category_id.name or '',
                'isReadonly': bool(ch.is_readonly),
                'canPost': bool(_can_post(env, ch, actor)),
                'unread': unread,
                'lastMessage': _message_preview(lm),
            })
        out.sort(key=lambda c: ((c['lastMessage'] or {}).get('id') or 0), reverse=True)
        return json_ok({'channels': out})

    @namlah_route('/api/discuss/channel/<int:channel_id>/messages', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def channel_messages(self, channel_id, before=None, limit=40, **_):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        channel = env['discuss.channel'].browse(channel_id).exists()
        if not channel:
            return json_error(404, 'Channel tidak ditemukan.')
        # visibility: grup internal (bila ada) + scope koloni
        err = _check_access(env, actor, channel)
        if err:
            return json_error(403, err)

        try:
            before_id = int(before) if before else None
        except (TypeError, ValueError):
            before_id = None
        try:
            limit_n = max(1, min(int(limit), 50))
        except (TypeError, ValueError):
            limit_n = 40

        domain = [('model', '=', 'discuss.channel'), ('res_id', '=', channel.id), ('message_type', '=', 'comment')]
        if before_id:
            domain.append(('id', '<', before_id))
        rows = env['mail.message'].search_read(
            domain,
            ['id', 'body', 'date', 'author_id', 'parent_id'],
            order='id desc',
            limit=limit_n,
        )
        out = []
        for row in reversed(rows):
            pid = (row.get('parent_id') or (False, False))[0]
            out.append({
                'id': row['id'],
                'body': html2plaintext(row.get('body') or '').strip(),
                'authorId': (row.get('author_id') or (0, ''))[0],
                'author': (row.get('author_id') or (0, ''))[1],
                'isSelf': bool(row.get('author_id') and row['author_id'][0] == actor['partnerId']),
                'parentId': int(pid) if pid else None,
                'date': row['date'].isoformat() if row.get('date') else '',
            })
        return json_ok({'messages': out, 'hasMore': len(rows) >= limit_n})

    @namlah_route('/api/discuss/channel/<int:channel_id>/message', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def channel_post(self, channel_id, **_):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        channel = env['discuss.channel'].browse(channel_id).exists()
        if not channel:
            return json_error(404, 'Channel tidak ditemukan.')
        err = _check_access(env, actor, channel)
        if err:
            return json_error(403, err)
        if channel.is_readonly and not _can_post(env, channel, actor):
            return json_error(403, 'Channel read-only — hanya admin/owner yang bisa menulis.')

        data = read_json_body()
        body = str(data.get('body') or '').strip()
        if not body:
            return json_error(400, 'Pesan kosong.')
        if len(body) > 4000:
            return json_error(400, 'Pesan maksimal 4000 karakter.')
        parent_id = data.get('parentId')
        try:
            parent_id = int(parent_id) if parent_id else False
        except (TypeError, ValueError):
            parent_id = False

        try:
            channel = channel.with_context(mail_post_autofollow_author_skip=True, mail_post_autofollow=False)
            kwargs = {'body': body, 'message_type': 'comment', 'author_id': actor['partnerId']}
            if parent_id:
                kwargs['parent_id'] = parent_id
            message = channel.message_post(**kwargs)
        except Exception as e:
            _logger.warning('discuss post gagal: %s', e)
            return json_error(500, 'Gagal mengirim pesan.')
        return json_ok({'messageId': message.id})

    @namlah_route('/api/discuss/channel/<int:channel_id>/seen', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def channel_seen(self, channel_id, **_):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        env = service_env()
        channel = env['discuss.channel'].browse(channel_id).exists()
        if not channel:
            return json_error(404, 'Channel tidak ditemukan.')
        err = _check_access(env, actor, channel)
        if err:
            return json_error(403, err)

        last = env['mail.message'].search_read(
            [('model', '=', 'discuss.channel'), ('res_id', '=', channel.id), ('message_type', '=', 'comment')],
            ['id'], order='id desc', limit=1,
        )
        if not last:
            return json_ok({'seen': False})
        partner_id = actor['partnerId']
        member = _member(env, channel, partner_id)
        if not member:
            try:
                channel._add_members(partners=env['res.partner'].browse(partner_id))
                member = _member(env, channel, partner_id)
            except Exception:
                member = None
        if member:
            member._set_last_seen_message(env['mail.message'].browse(last[0]['id']), notify=False)
        return json_ok({'seen': bool(member)})
