"""/api/social/* — kontak koloni, DM, komentar artikel (kontrak sama dengan Next)."""
import logging
from datetime import datetime, timezone

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import (
    actor_koloni_scope_codes,
    get_actor,
    is_admin,
    is_central_actor,
    is_ratu_or_admin,
    json_error,
    json_ok,
    read_json_body,
    service_env,
)

_logger = logging.getLogger(__name__)


def _parse_iso(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except ValueError:
        return None


def _odoo_dt(value):
    return value.strftime('%Y-%m-%d %H:%M:%S') if value else None


def _relation_name(value):
    if isinstance(value, (list, tuple)) and len(value) > 1:
        return value[1] or ''
    return str(value or '')


def _relation_id(value):
    if isinstance(value, (list, tuple)) and len(value) >= 1:
        try:
            return int(value[0])
        except (TypeError, ValueError):
            return None
    if isinstance(value, int):
        return value
    return None


def _partner_to_contact(row, kind):
    return {
        'partnerId': row.id,
        'name': row.name or '',
        'semutId': row.x_namlah_semut_id or '',
        'roleCode': row.x_namlah_role_code or 'member',
        'koloniCode': row.x_namlah_koloni_code or '',
        'kind': kind,
    }


def _list_member_contacts(actor, koloni_code, exclude_partner_id):
    env = service_env()
    domain = [
        ('id', '!=', exclude_partner_id),
        ('x_namlah_is_koloni', '=', False),
    ]
    central = is_central_actor(actor, env=env)
    admin_all = (not koloni_code and is_admin(actor)) or central
    if not admin_all:
        domain.append(('x_namlah_koloni_code', '=', koloni_code))
    rows = env['res.partner'].search(
        domain, limit=500 if admin_all else 100, order='name asc')
    return [_partner_to_contact(r, 'member') for r in rows]


def _list_ratu_contacts(exclude_partner_id, my_koloni_code):
    env = service_env()
    memberships = env['x_namlah.membership'].search([
        ('x_role_code', 'in', ['ratu', 'admin']),
        ('x_status', '=', 'active'),
    ], limit=1000)
    ratu_partner_ids = list({m.x_partner_id.id for m in memberships if m.x_partner_id})
    ratu_partner_ids = [i for i in ratu_partner_ids if i != exclude_partner_id]
    if not ratu_partner_ids:
        return []

    partners = env['res.partner'].search([
        ('id', 'in', ratu_partner_ids),
        ('x_namlah_is_koloni', '=', False),
    ], limit=100, order='name asc')

    koloni_codes = {p.x_namlah_koloni_code for p in partners if p.x_namlah_koloni_code and p.x_namlah_koloni_code != my_koloni_code}
    koloni_names = {}
    if koloni_codes:
        for koloni in env['res.partner'].search([('x_namlah_koloni_code', 'in', list(koloni_codes)), ('x_namlah_is_koloni', '=', True)], limit=100):
            koloni_names[koloni.x_namlah_koloni_code] = koloni.name or koloni.x_namlah_koloni_code

    contacts = []
    for row in partners:
        contact = _partner_to_contact(row, 'ratu')
        code = row.x_namlah_koloni_code or ''
        if code:
            contact['koloniName'] = koloni_names.get(code, code)
        contacts.append(contact)
    return contacts


class NamlahSocial(http.Controller):
    # ---------------------------------------------------------- contacts
    @namlah_route('/api/social/contacts', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def contacts(self, koloniCode=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        effective = actor.get('koloniCode') or (koloniCode or request.httprequest.args.get('koloniCode') or '').strip()
        if not effective and not is_admin(actor):
            return json_error(400, 'koloniCode wajib diisi.')

        contacts = _list_member_contacts(actor, effective, actor['partnerId'])
        ratu_contacts = []
        if is_ratu_or_admin(actor):
            try:
                ratu_contacts = _list_ratu_contacts(actor['partnerId'], effective)
            except Exception:
                _logger.warning('listRatuContacts gagal', exc_info=True)
                ratu_contacts = []

        seen = {c['partnerId'] for c in contacts}
        merged = contacts + [c for c in ratu_contacts if c['partnerId'] not in seen]
        return json_ok({'koloniCode': effective, 'contacts': merged, 'ratuCount': len(ratu_contacts)})

    # ---------------------------------------------------------- messages
    @namlah_route('/api/social/messages', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def messages(self, with_=None, koloniCode=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        effective = actor.get('koloniCode') or (koloniCode or request.httprequest.args.get('koloniCode') or '').strip()
        with_param = with_ if with_ is not None else request.httprequest.args.get('with')
        try:
            with_id = int(with_param)
        except (TypeError, ValueError):
            return json_error(400, 'Parameter with (partnerId) wajib valid.')
        if with_id <= 0:
            return json_error(400, 'Parameter with (partnerId) wajib valid.')

        env = service_env()
        rows = env['x_namlah.chat.message'].search([
            '|',
            '&', ('x_from_partner_id', '=', actor['partnerId']), ('x_to_partner_id', '=', with_id),
            '&', ('x_from_partner_id', '=', with_id), ('x_to_partner_id', '=', actor['partnerId']),
        ], limit=200, order='id asc')
        messages = []
        for row in rows:
            messages.append({
                'id': row.id,
                'fromPartnerId': row.x_from_partner_id.id if row.x_from_partner_id else 0,
                'toPartnerId': row.x_to_partner_id.id if row.x_to_partner_id else 0,
                'fromSemutId': row.x_from_semut_id or '',
                'toSemutId': row.x_to_semut_id or '',
                'body': row.x_body or '',
                'createdAt': row.create_date.strftime('%Y-%m-%d %H:%M:%S') if row.create_date else '',
                'koloniCode': row.x_koloni_code or '',
            })
        return json_ok({'koloniCode': effective, 'messages': messages})

    @namlah_route('/api/social/messages', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def messages_post(self):
        body = read_json_body()
        koloni_code = str(body.get('koloniCode') or '').strip()
        message = str(body.get('body') or body.get('message') or '').strip()
        try:
            with_id = int(body.get('with') or 0)
        except (TypeError, ValueError):
            with_id = 0
        if with_id <= 0:
            return json_error(400, 'Penerima tidak valid.')
        if not message or len(message) > 4000:
            return json_error(400, 'Pesan 1–4000 karakter.')

        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        effective = actor.get('koloniCode') or koloni_code
        env = service_env()
        central = is_central_actor(actor, env=env)
        admin_all = (not effective and is_admin(actor)) or central

        if admin_all:
            # Admin/pusat: boleh menulis ke partner mana pun (ADR-005).
            target = env['res.partner'].browse(with_id).exists()
            if not target or target.x_namlah_is_koloni:
                return json_error(403, 'Penerima tidak valid.')
            effective = effective or target.x_namlah_koloni_code or ''
        else:
            # Lawan bicara: partner koloni sendiri/aliansi, atau Ratu/Admin CS koloni mana pun
            scope_codes = actor_koloni_scope_codes(actor, env=env) or {effective}
            target = env['res.partner'].search([
                ('id', '=', with_id),
                ('x_namlah_koloni_code', 'in', list(scope_codes)),
                ('x_namlah_is_koloni', '=', False),
            ], limit=1)
            if not target:
                ratu = env['x_namlah.membership'].search([
                    ('x_partner_id', '=', with_id),
                    ('x_status', '=', 'active'),
                    ('x_role_code', 'in', ['ratu', 'admin']),
                ], limit=1)
                if ratu:
                    target = env['res.partner'].browse(with_id).exists()
            if not target:
                return json_error(403, 'Penerima bukan anggota koloni/aliansi ini.')

        created = env['x_namlah.chat.message'].create({
            'x_from_partner_id': actor['partnerId'],
            'x_to_partner_id': target.id,
            'x_from_semut_id': actor['semutId'],
            'x_to_semut_id': target.x_namlah_semut_id or False,
            'x_body': message[:900],
            'x_koloni_code': effective,
        })
        return json_ok({'id': created.id}, status=201)

    # ---------------------------------------------------------- comments
    @namlah_route('/api/social/comments', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def comments(self, postId=None, koloniCode=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        effective = actor.get('koloniCode') or (koloniCode or request.httprequest.args.get('koloniCode') or '').strip()
        post_param = postId if postId is not None else request.httprequest.args.get('postId')
        try:
            post_id = int(post_param)
        except (TypeError, ValueError):
            return json_error(400, 'postId wajib valid.')
        if post_id <= 0:
            return json_error(400, 'postId wajib valid.')

        env = service_env()
        domain = [('x_post_id', '=', post_id)]
        if not is_central_actor(actor, env=env):
            domain.append(('x_koloni_code', '=', effective))
        rows = env['x_namlah.article.comment'].search(domain, limit=100, order='id asc')

        partner_ids = list({r.x_from_partner_id.id for r in rows if r.x_from_partner_id})
        names = {p.id: (p.name or '') for p in env['res.partner'].browse(partner_ids)} if partner_ids else {}

        comments = []
        for row in rows:
            comments.append({
                'id': row.id,
                'postId': post_id,
                'fromPartnerId': row.x_from_partner_id.id if row.x_from_partner_id else 0,
                'fromSemutId': row.x_from_semut_id or '',
                'fromName': names.get(row.x_from_partner_id.id if row.x_from_partner_id else 0) or 'Anggota Koloni',
                'body': row.x_body or '',
                'koloniCode': effective,
                'createdAt': row.create_date.strftime('%Y-%m-%d %H:%M:%S') if row.create_date else '',
            })
        return json_ok({'koloniCode': effective, 'comments': comments})

    @namlah_route('/api/social/comments', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def comments_post(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        koloni_code = str(body.get('koloniCode') or '').strip()
        comment = str(body.get('body') or body.get('comment') or '').strip()
        try:
            post_id = int(body.get('postId') or 0)
        except (TypeError, ValueError):
            post_id = 0
        if post_id <= 0:
            return json_error(400, 'postId wajib valid.')
        if not comment or len(comment) > 4000:
            return json_error(400, 'Komentar 1–4000 karakter.')
        effective = actor.get('koloniCode') or koloni_code

        env = service_env()
        author = env['res.partner'].browse(actor['partnerId'])
        author_name = author.name or actor['semutId']

        created = env['x_namlah.article.comment'].create({
            'x_post_id': post_id,
            'x_from_partner_id': actor['partnerId'],
            'x_from_semut_id': actor['semutId'],
            'x_body': comment,
            'x_koloni_code': effective,
        })
        name = created.id
        # Mirror best-effort ke chatter blog (sesuai gateway lama)
        try:
            post = env['blog.post'].browse(post_id)
            if post.exists():
                post.message_post(
                    body=f'{author_name} · {actor["semutId"]} (via Namlah)\n{comment}',
                    subtype_xmlid='mail.mt_comment',
                )
        except Exception:
            _logger.warning('mirror komentar ke chatter blog gagal (non-fatal)', exc_info=True)
        return json_ok({'id': name}, status=201)

    # ---------------------------------------------------------- unread
    @namlah_route('/api/social/unread', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def unread(self):
        forum_since = _parse_iso(request.httprequest.args.get('forum'))
        chat_since = _parse_iso(request.httprequest.args.get('chat'))
        article_since = _parse_iso(request.httprequest.args.get('article'))

        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')

        env = service_env()
        dm = 0
        if chat_since:
            dm = env['x_namlah.chat.message'].search_count([
                ('x_to_partner_id', '=', actor['partnerId']),
                ('create_date', '>', _odoo_dt(chat_since)),
            ])
        forum = 0
        if forum_since:
            try:
                forum = env['forum.post'].search_count([('create_date', '>', _odoo_dt(forum_since))])
            except Exception:
                forum = 0
        article_comments = 0
        if article_since:
            article_comments = env['x_namlah.article.comment'].search_count([
                ('create_date', '>', _odoo_dt(article_since)),
                ('x_from_partner_id', '!=', actor['partnerId']),
            ])
        pending_links = 0
        try:
            pending_links = env['x_namlah.koloni.link'].search_count([
                ('x_to_koloni_code', '=', actor['koloniCode']),
                ('x_status', '=', 'proposed'),
            ])
        except Exception:
            pending_links = 0
        return json_ok({'dm': dm, 'forum': forum, 'articleComments': article_comments, 'pendingLinks': pending_links})
