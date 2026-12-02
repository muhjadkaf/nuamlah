import logging

from markupsafe import Markup

from odoo import fields, http
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import (
    CENTRAL_KOLONI_CODE,
    _active_memberships,
    ally_koloni_codes,
)

_logger = logging.getLogger(__name__)

ROLE_LABELS = {
    'member': 'Member',
    'surveyor': 'Surveyor',
    'kurir': 'Kurir',
    'kasir': 'Kasir',
    'umkm': 'UMKM',
    'koperasi': 'Koperasi',
    'ratu': 'PIC Wilayah',
    'admin': 'Admin Namlah',
    'ojek': 'Ojek',
    'becak': 'Becak',
    'taxi': 'Taxi',
    'angkot': 'Angkot',
    'buskota': 'Bus Kota',
    'kereta': 'Kereta',
    'shuttle': 'Shuttle',
    'antarkota': 'Bus Antar Kota',
}

AVATAR_COLORS = ['#155e42', '#286fbc', '#b75f1d', '#6c4fc2', '#a53f55',
                 '#8a6a1d', '#27555d', '#1f7a4d', '#805ad5', '#c53030']


def _format_datetime(dt):
    return dt.strftime('%d %b %Y %H:%M') if dt else ''


class NamlahPortalKomunitas(http.Controller):

    # ------------------------------------------------------------------
    # Context helpers
    # ------------------------------------------------------------------
    def _actor(self):
        user = request.env.user
        partner = user.partner_id
        env = request.env
        rows = _active_memberships(env, partner_id=partner.id, user_id=user.id, limit=50)
        system_admin = user.has_group('base.group_system')
        memberships = rows
        primary = memberships[:1]
        for row in memberships:
            if (getattr(row, 'x_koloni_code', False) or '').strip():
                primary = row
                break
        if primary and not isinstance(primary, models := type(env['res.partner'])):  # no-op guard
            pass
        if hasattr(primary, '__iter__') and not hasattr(primary, 'id'):
            primary = list(primary)[:1]
            primary = primary[0] if primary else None
        else:
            primary = primary if getattr(primary, 'id', False) else None
        koloni_code = ''
        semut_id = ''
        roles = []
        if primary:
            koloni_code = (
                (getattr(primary.x_koloni_partner_id, 'x_namlah_koloni_code', False) or '').strip()
                or (getattr(primary, 'x_koloni_code', False) or '').strip()
            )
            semut_id = (getattr(primary, 'x_semut_id', False) or '').strip()
        for row in memberships:
            role = (getattr(row, 'x_role_code', False) or '').strip().lower()
            if role and role not in roles:
                roles.append(role)
        if not koloni_code:
            koloni_code = (partner.x_namlah_koloni_code or '').strip()
        if not semut_id:
            semut_id = (partner.x_namlah_semut_id or partner.ref or '').strip()
        central = system_admin or any(
            ((getattr(r.x_koloni_partner_id, 'x_namlah_koloni_code', False) or '').strip()
             or (getattr(r, 'x_koloni_code', False) or '').strip()) == CENTRAL_KOLONI_CODE
            for r in memberships
        )
        koloni_name = koloni_code
        if koloni_code:
            koloni = env['res.partner'].sudo().search(
                [('x_namlah_koloni_code', '=', koloni_code), ('x_namlah_is_koloni', '=', True)], limit=1,
            )
            if koloni:
                koloni_name = koloni.name
        return {
            'uid': user.id,
            'name': partner.name or 'Semut',
            'semut_id': semut_id,
            'koloni_code': koloni_code,
            'koloni_name': koloni_name,
            'roles': roles,
            'partner_id': partner.id,
            'central_access': central,
            'has_active_membership': bool(memberships) or system_admin,
        }

    def _tabs(self, active):
        return [
            {'id': 'kabar', 'label': 'Kabar Koloni', 'href': '/namlah/komunitas', 'active': active == 'kabar'},
            {'id': 'diskusi', 'label': 'Diskusi', 'href': '/namlah/komunitas/diskusi', 'active': active == 'diskusi'},
            {'id': 'anggota', 'label': 'Anggota', 'href': '/namlah/komunitas/anggota', 'active': active == 'anggota'},
            {'id': 'pesan', 'label': 'Pesan', 'href': '/namlah/komunitas/pesan', 'active': active == 'pesan'},
        ]

    def _member_career(self, partner):
        return {
            'partner_id': partner.id,
            'name': partner.name or 'Semut',
            'semut_id': partner.x_namlah_semut_id or partner.ref or '',
            'role_code': (partner.x_namlah_role_code or 'member').lower(),
            'role_label': ROLE_LABELS.get((partner.x_namlah_role_code or 'member').lower(), (partner.x_namlah_role_code or 'Member').title()),
            'avatar': (partner.name or 'S')[:1].upper(),
            'avatar_color': AVATAR_COLORS[(partner.id or 0) % len(AVATAR_COLORS)],
        }

    # ------------------------------------------------------------------
    # Kabar Koloni — feed artikel + komentar
    # ------------------------------------------------------------------
    @http.route('/namlah/komunitas', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def komunitas_feed(self, **kwargs):
        actor = self._actor()
        posts = request.env['blog.post'].sudo().search([('is_published', '=', True)], order='create_date desc', limit=20)
        feed = []
        for post in posts:
            comment_domain = [('x_post_id', '=', post.id)]
            if not actor.get('central_access'):
                comment_domain.append(('x_koloni_code', '=', actor['koloni_code']))
            comments = request.env['x_namlah.article.comment'].sudo().search_count(comment_domain)
            excerpt = (post.teaser or post.subtitle or post.name or '').strip()
            feed.append({
                'id': post.id,
                'title': post.name or 'Artikel',
                'excerpt': excerpt[:180],
                'comments': comments,
                'created': _format_datetime(post.create_date),
                'blog_name': post.blog_id.name if post.blog_id else 'Our blog',
            })
        return request.render('namlah_portal_komunitas.komunitas_kabor', {
            'page_name': 'namlah_komunitas',
            'actor': actor,
            'tabs': self._tabs('kabar'),
            'posts': feed,
        })

    @http.route('/namlah/komunitas/kabar/<int:post_id>', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def komunitas_post(self, post_id, **kwargs):
        actor = self._actor()
        post = request.env['blog.post'].sudo().search([('id', '=', post_id)], limit=1)
        if not post:
            return request.render('namlah_portal_komunitas.komunitas_error', {
                'page_name': 'namlah_komunitas',
                'actor': actor,
                'tabs': self._tabs('kabar'),
                'message': 'Artikel tidak ditemukan.',
            }, status=404)
        comment_domain = [('x_post_id', '=', post_id)]
        if not actor.get('central_access'):
            comment_domain.append(('x_koloni_code', '=', actor['koloni_code']))
        comment_rows = request.env['x_namlah.article.comment'].sudo().search(comment_domain, order='id asc')
        comments = []
        for row in comment_rows:
            author = row.x_from_partner_id
            comments.append({
                'id': row.id,
                'name': author.name or row.x_from_semut_id or 'Anggota',
                'semut_id': row.x_from_semut_id or '',
                'body': row.x_body or '',
                'created': _format_datetime(row.create_date),
                'avatar': (author.name or 'S')[:1].upper(),
                'avatar_color': AVATAR_COLORS[(author.id or 0) % len(AVATAR_COLORS)],
            })
        return request.render('namlah_portal_komunitas.komunitas_post', {
            'page_name': 'namlah_komunitas_post',
            'actor': actor,
            'tabs': self._tabs('kabar'),
            'post': {
                'id': post.id,
                'title': post.name or 'Artikel',
                'content': Markup(post.content or ''),
                'blog_name': post.blog_id.name if post.blog_id else '',
                'created': _format_datetime(post.create_date),
            },
            'comments': comments,
            'message': '',
            'message_style': 'ok',
        })

    @http.route('/namlah/komunitas/kabar/<int:post_id>/komentar', type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def komunitas_post_comment(self, post_id, body=None, **kwargs):
        actor = self._actor()
        post = request.env['blog.post'].sudo().search([('id', '=', post_id)], limit=1)
        if not post:
            return request.redirect('/namlah/komunitas')
        message = (body or '').strip()
        if not message or len(message) > 2000:
            return request.redirect(f'/namlah/komunitas/kabar/{post_id}?error=Komentar%201-2000%20karakter')
        author = request.env['res.partner'].sudo().browse(actor['partner_id'])
        request.env['x_namlah.article.comment'].sudo().create({
            'x_post_id': post_id,
            'x_from_partner_id': actor['partner_id'],
            'x_from_semut_id': actor['semut_id'],
            'x_body': message,
            'x_koloni_code': actor['koloni_code'],
        })
        try:
            post.message_post(
                body=f'{author.name} ({actor["semut_id"]}): {message}',
                subtype_xmlid='mail.mt_comment',
            )
        except Exception:
            _logger.warning('mirror komentar ke chatter blog gagal (non-fatal)', exc_info=True)
        return request.redirect(f'/namlah/komunitas/kabar/{post_id}')

    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # Diskusi — forum koloni (native website_forum, filter tag per koloni)
    # ------------------------------------------------------------------
    def _forum(self):
        from odoo.addons.namlah_api.controllers.forum_helpers import get_forum, get_koloni_tag, koloni_post_domain
        forum_id = get_forum(request.env)
        return forum_id

    @http.route('/namlah/komunitas/diskusi', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def komunitas_diskusi(self, **kwargs):
        actor = self._actor()
        koloni = actor['koloni_code']
        env = request.env['forum.post'].sudo()
        from odoo.addons.namlah_api.controllers.forum_helpers import get_forum, get_koloni_tag, koloni_post_domain
        forum_id = get_forum(request.env)
        tag_domain = [] if actor.get('central_access') else koloni_post_domain(request.env, koloni)
        posts = env.search(
            [('forum_id', '=', forum_id), ('state', '=', 'active'), ('parent_id', '=', False)] + tag_domain,
            order='create_date desc', limit=50,
        )
        forum = request.env['forum.forum'].sudo().browse(forum_id)
        return request.render('namlah_portal_komunitas.komunitas_diskusi', {
            'page_name': 'namlah_komunitas_diskusi',
            'actor': actor,
            'tabs': self._tabs('diskusi'),
            'forum': {
                'id': forum.id,
                'name': forum.name or 'Namlah Forum',
                'description': forum.description or '',
            },
            'posts': [{
                'id': p.id,
                'title': p.name or '(tanpa judul)',
                'body': (p.content or '').strip(),
                'author': p.create_uid.name if p.create_uid else 'Anggota',
                'created': _format_datetime(p.create_date),
                'replies': p.child_count or 0,
            } for p in posts],
        })

    @http.route('/namlah/komunitas/diskusi/buat', type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def komunitas_diskusi_buat(self, title=None, body=None, **kwargs):
        actor = self._actor()
        koloni = actor['koloni_code']
        from odoo.addons.namlah_api.controllers.forum_helpers import get_forum, get_koloni_tag
        forum_id = get_forum(request.env)
        tag_id = get_koloni_tag(request.env, koloni)
        text = (body or '').strip()
        post_title = (title or '').strip()[:200] or text[:72]
        if not text or len(text) > 4000:
            return request.redirect('/namlah/komunitas/diskusi')
        request.env['forum.post'].sudo().create({
            'name': post_title,
            'content': text,
            'forum_id': forum_id,
            'tag_ids': [(6, 0, [tag_id])] if tag_id else [(5, 0, 0)],
            'state': 'active',
        })
        return request.redirect('/namlah/komunitas/diskusi')

    @http.route('/namlah/komunitas/diskusi/post/<int:post_id>', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def komunitas_thread_view(self, post_id, **kwargs):
        actor = self._actor()
        koloni = actor['koloni_code']
        from odoo.addons.namlah_api.controllers.forum_helpers import get_koloni_tag
        domain = [('id', '=', post_id)]
        if not actor.get('central_access'):
            tag_id = get_koloni_tag(request.env, koloni)
            if tag_id:
                domain.append(('tag_ids', 'in', [tag_id]))
        post = request.env['forum.post'].sudo().search(domain, limit=1)
        if not post:
            return request.render('namlah_portal_komunitas.komunitas_error', {
                'page_name': 'namlah_komunitas',
                'actor': actor,
                'tabs': self._tabs('diskusi'),
                'message': 'Topik diskusi tidak ditemukan.',
            }, status=404)
        replies = post.child_ids.sorted(key=lambda r: r.create_date.timestamp()) if post.child_ids else request.env['forum.post']
        return request.render('namlah_portal_komunitas.komunitas_thread_forum', {
            'page_name': 'namlah_komunitas_thread_forum',
            'actor': actor,
            'tabs': self._tabs('diskusi'),
            'post': {
                'id': post.id,
                'title': post.name or '(tanpa judul)',
                'body': post.content or '',
                'author': post.create_uid.name if post.create_uid else 'Anggota',
                'created': _format_datetime(post.create_date),
                'forum_name': post.forum_id.name or 'Namlah Forum',
            },
            'replies': [{
                'id': r.id,
                'body': r.content or '',
                'author': r.create_uid.name if r.create_uid else 'Anggota',
                'created': _format_datetime(r.create_date),
            } for r in replies],
        })

    @http.route('/namlah/komunitas/diskusi/post/<int:post_id>/reply', type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def komunitas_thread_reply(self, post_id, body=None, **kwargs):
        actor = self._actor()
        koloni = actor['koloni_code']
        from odoo.addons.namlah_api.controllers.forum_helpers import get_forum, get_koloni_tag
        tag_id = get_koloni_tag(request.env, koloni)
        text = (body or '').strip()
        if not text or len(text) > 4000:
            return request.redirect(f'/namlah/komunitas/diskusi/post/{post_id}')
        post = request.env['forum.post'].sudo().browse(post_id)
        if not post.exists():
            return request.redirect('/namlah/komunitas/diskusi')
        tag_ids = post.tag_ids.ids
        if tag_id and tag_id not in tag_ids:
            tag_ids = tag_ids + [tag_id]
        request.env['forum.post'].sudo().create({
            'name': f'Re: {(post.name or "Topik")[:180]}',
            'content': text,
            'forum_id': post.forum_id.id,
            'tag_ids': [(6, 0, tag_ids)],
            'parent_id': post.id,
            'state': 'active',
        })
        return request.redirect(f'/namlah/komunitas/diskusi/post/{post_id}')

    # ------------------------------------------------------------------
    # Anggota — direktori koloni
    # ------------------------------------------------------------------
    @http.route('/namlah/komunitas/anggota', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def komunitas_members(self, q=None, **kwargs):
        actor = self._actor()
        query = (q or '').strip().lower()
        domain = [
            ('x_namlah_is_koloni', '=', False),
            ('type', 'in', ['contact', 'private']),
        ]
        if not actor.get('central_access'):
            domain.append(('x_namlah_koloni_code', '=', actor['koloni_code']))
        partners = request.env['res.partner'].sudo().search(domain, order='name asc', limit=300)
        members = []
        for partner in partners:
            career = self._member_career(partner)
            haystack = ' '.join(str(v or '') for v in (partner.name, career['semut_id'], career['role_label'])).lower()
            if not query or query in haystack:
                members.append(career)
        role_order = ['ratu', 'admin', 'kasir', 'kurir', 'umkm', 'surveyor', 'koperasi', 'member']
        members.sort(key=lambda m: (role_order.index(m['role_code']) if m['role_code'] in role_order else 99, m['name'].lower()))
        return request.render('namlah_portal_komunitas.komunitas_anggota', {
            'page_name': 'namlah_komunitas_anggota',
            'actor': actor,
            'tabs': self._tabs('anggota'),
            'members': members,
            'total': len(members),
            'query': query,
        })

    # ------------------------------------------------------------------
    # Pesan — DM antar anggota
    # ------------------------------------------------------------------
    @http.route('/namlah/komunitas/pesan', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def komunitas_messages(self, **kwargs):
        actor = self._actor()
        env = request.env['x_namlah.chat.message'].sudo()
        rows = env.search([
            '|',
            ('x_from_partner_id', '=', actor['partner_id']),
            ('x_to_partner_id', '=', actor['partner_id']),
        ], order='id desc', limit=200)
        conversations = {}
        for row in rows:
            other_id = row.x_to_partner_id.id if row.x_from_partner_id.id == actor['partner_id'] else row.x_from_partner_id.id
            if other_id not in conversations:
                conversations[other_id] = {
                    'partner_id': other_id,
                    'name': row.x_to_semut_id if row.x_from_partner_id.id == actor['partner_id'] else row.x_from_semut_id,
                    'preview': (row.x_body or '')[:120],
                    'created': _format_datetime(row.create_date),
                }
        partners = request.env['res.partner'].sudo().browse(list(conversations.keys())) if conversations else request.env['res.partner']
        name_map = {p.id: p.name for p in partners}
        convo = []
        for partner_id, item in conversations.items():
            name = name_map.get(partner_id) or item['name'] or 'Anggota Koloni'
            convo.append({**item, 'name': name})
        return request.render('namlah_portal_komunitas.komunitas_pesan', {
            'page_name': 'namlah_komunitas_pesan',
            'actor': actor,
            'tabs': self._tabs('pesan'),
            'conversations': convo,
        })

    @http.route('/namlah/komunitas/pesan/<int:partner_id>', type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def komunitas_thread(self, partner_id, **kwargs):
        actor = self._actor()
        target = request.env['res.partner'].sudo().browse(partner_id)
        allowed = actor.get('central_access') or target.x_namlah_koloni_code == actor['koloni_code']
        if not target.exists() or not allowed:
            return request.render('namlah_portal_komunitas.komunitas_error', {
                'page_name': 'namlah_komunitas',
                'actor': actor,
                'tabs': self._tabs('pesan'),
                'message': 'Anggota tidak ditemukan di wilayah Anda.',
            }, status=404)
        rows = request.env['x_namlah.chat.message'].sudo().search([
            '|',
            '&', ('x_from_partner_id', '=', actor['partner_id']), ('x_to_partner_id', '=', partner_id),
            '&', ('x_from_partner_id', '=', partner_id), ('x_to_partner_id', '=', actor['partner_id']),
        ], order='id asc')
        messages = []
        for row in rows:
            messages.append({
                'id': row.id,
                'body': row.x_body or '',
                'own': row.x_from_partner_id.id == actor['partner_id'],
                'created': _format_datetime(row.create_date),
            })
        return request.render('namlah_portal_komunitas.komunitas_thread', {
            'page_name': 'namlah_komunitas_thread',
            'actor': actor,
            'tabs': self._tabs('pesan'),
            'target': self._member_career(target),
            'messages': messages,
        })

    @http.route('/namlah/komunitas/pesan/<int:partner_id>/kirim', type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def komunitas_thread_send(self, partner_id, body=None, **kwargs):
        actor = self._actor()
        target = request.env['res.partner'].sudo().browse(partner_id)
        allowed = actor.get('central_access') or target.x_namlah_koloni_code == actor['koloni_code']
        if not target.exists() or not allowed:
            return request.redirect('/namlah/komunitas/pesan')
        message = (body or '').strip()
        if message and len(message) <= 900:
            request.env['x_namlah.chat.message'].sudo().create({
                'x_from_partner_id': actor['partner_id'],
                'x_to_partner_id': partner_id,
                'x_from_semut_id': actor['semut_id'],
                'x_to_semut_id': target.x_namlah_semut_id or False,
                'x_body': message,
                'x_koloni_code': actor['koloni_code'] or (target.x_namlah_koloni_code or ''),
            })
        return request.redirect(f'/namlah/komunitas/pesan/{partner_id}')
