"""
Namlah Forum helpers — mencari & memastikan forum + tag koloni di
website_forum (modul bawaan Odoo Community, mode Discussions).
"""
import logging

_logger = logging.getLogger(__name__)

NAMLAH_FORUM_NAME = 'Namlah Forum'
_koloni_tag_ids = {}
_forum_id = None


def get_forum(env):
    """Ambil / buat Namlah Forum (singleton)."""
    global _forum_id
    if _forum_id:
        return _forum_id
    forum = env['forum.forum'].sudo().search([('name', 'ilike', NAMLAH_FORUM_NAME)], limit=1)
    if not forum:
        forum = env['forum.forum'].sudo().create({
            'name': NAMLAH_FORUM_NAME,
            'description': 'Diskusi terbuka anggota koloni Lokalmart — Q&A, produk, & kabar koloni.',
            'mode': 'discussions',
            'active': True,
            'sequence': 15,
        })
        # karma 0: semua anggota boleh bertanya / menjawab
        karma = {f: 0 for f, v in forum._fields.items() if f.startswith('karma_') and isinstance(v, type(forum.karma_ask))}
        if karma:
            forum.sudo().write(karma)
    _forum_id = forum.id
    return _forum_id


def get_koloni_tag(env, koloni_code):
    """Ambil / buat tag koloni untuk filter forum berbasis koloni."""
    code = (koloni_code or '').strip()
    if not code:
        return None
    tag_key = code.lower()
    if tag_key in _koloni_tag_ids:
        return _koloni_tag_ids[tag_key]
    tag = env['forum.tag'].sudo().search([('name', '=ilike', code)], limit=1)
    if not tag:
        forum_id = get_forum(env)
        tag = env['forum.tag'].sudo().create({'name': code, 'forum_id': forum_id})
    _koloni_tag_ids[tag_key] = tag.id
    return tag.id


def koloni_post_domain(env, koloni_code):
    """Domain forum.post yang difilter koloni (via tag)."""
    koloni_tag_id = get_koloni_tag(env, koloni_code)
    if koloni_tag_id:
        return [('tag_ids', 'in', [koloni_tag_id])]
    return []


def post_payload(row, koloni_code=None):
    """Flatten forum.post -> dict kontrak superapp."""
    parent = row.parent_id
    return {
        'id': f'forum_post_{row.id}',
        'odooId': row.id,
        'title': (row.name or '').strip(),
        'body': (row.content or '').strip(),
        'author': (row.create_uid.name or '').split('(')[0].strip() if row.create_uid else 'Anggota',
        'forum': (row.forum_id.name or '').strip() if row.forum_id else '',
        'forumId': row.forum_id.id if row.forum_id else None,
        'createdAt': row.create_date.strftime('%Y-%m-%d %H:%M:%S') if row.create_date else '',
        'koloniCode': koloni_code or '',
        'parentId': parent.id if parent else None,
        'childCount': row.child_count or 0,
    }
