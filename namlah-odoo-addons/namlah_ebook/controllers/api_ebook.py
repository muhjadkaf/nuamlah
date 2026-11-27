"""API JSON Pustaka Namlah — dipakai menu **Pustaka** di web app.

Kontrak:

- GET  /api/pustaka/categories[?includeInactive=1]   kategori
- GET  /api/pustaka/books[?includeUnpublished=1]     katalog + progres saya
- GET  /api/pustaka/books/<id>                       detail buku
- GET  /api/pustaka/books/<id>/cover                 sampul (pratinjau katalog)
- GET  /api/pustaka/books/<id>/file?format=pdf|epub  berkas (butuh hak baca)
- POST /api/pustaka/books/<id>/progress              simpan progres baca
- POST/PATCH/DELETE /api/pustaka/categories/...      kelola kategori (internal)
- POST/PATCH/DELETE /api/pustaka/books/...           kelola buku (internal)
- POST /api/pustaka/books/<id>/publish|unpublish     status terbit (internal)

Endpoint tidak di-host-gate ke `pustaka.lokal.or.id` karena web app dilayani
dari `namlah.lokal.or.id`. Aturan akses buku identik dengan halaman /pustaka:
`public` boleh dibaca siapa pun; `member` hanya untuk anggota koloni buku
(atau koloni kosong = global); internal/ratu/admin melihat semua.

Semua endpoint kelola (create/update/archive/publish) serta query
`includeInactive` / `includeUnpublished` hanya untuk ratu/admin Odoo maupun
user internal (`base.group_user`) — dicek manual lewat `_is_internal(actor)`.
"""
import base64
import binascii
import logging
import re

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.exceptions import ValidationError
from odoo.http import Response, request

from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    is_ratu_or_admin,
    json_error,
    json_ok,
    read_json_body,
    service_env,
)

_logger = logging.getLogger(__name__)

_LANGUAGE_LABEL = {
    'id': 'Indonesia',
    'ar': 'Arab',
    'en': 'Inggris',
    'jv': 'Jawa',
    'su': 'Sunda',
}


def _as_int(value, default=0, low=0, high=1000000):
    try:
        number = int(value or default)
    except (TypeError, ValueError):
        number = default
    return min(high, max(low, number))


def _as_float(value, default=0.0):
    try:
        return float(value if value is not None else default)
    except (TypeError, ValueError):
        return default


def _plain(html, max_len=0):
    text = re.sub(r'<[^>]+>', ' ', str(html or ''))
    text = re.sub(r'\s+', ' ', text).strip()
    return text[:max_len] if max_len else text


def _binary_bytes(value):
    if not value:
        return None
    content = getattr(value, 'content', None)
    if content is not None:
        return content
    try:
        return base64.b64decode(value)
    except Exception:
        return value if isinstance(value, bytes) else None


_MAX_COVER_BYTES = 5 * 1024 * 1024
_MAX_FILE_BYTES = 40 * 1024 * 1024


def _is_internal(actor):
    if is_ratu_or_admin(actor):
        return True
    try:
        user = request.env['res.users'].sudo().browse(actor['uid'])
        return bool(user.exists() and user.has_group('base.group_user'))
    except Exception:
        return False


def _manage_actor():
    """Gate manual untuk semua endpoint kelola Pustaka."""
    actor = get_actor()
    if not actor:
        return None, json_error(401, 'Silakan login dulu untuk mengelola pustaka.')
    if not _is_internal(actor):
        return None, json_error(403, 'Hanya ratu/admin atau user internal yang boleh mengelola pustaka.')
    return actor, None


def _flag(name):
    return (request.httprequest.args.get(name) or '').strip().lower() in ('1', 'true', 'yes')


def _text(value):
    if value is None:
        return ''
    return str(value).strip()


def _filename(value, default):
    name = re.sub(r'[^A-Za-z0-9._-]', '_', _text(value)).strip('._')
    return name or default


def _decode_upload(value, max_bytes):
    """Decode base64 (boleh data URL) → base64 siap simpan; (None, error) bila invalid.

    Field Binary attachment Odoo 20 menerima base64 ASCII; batas ukuran
    dihitung dari hasil decode (bukan panjang string base64-nya).
    """
    if value is None or value is False or value == '':
        return None, None
    if isinstance(value, str):
        text = value.strip()
        if text.lower().startswith('data:') and ',' in text:
            text = text.split(',', 1)[1]
        text = re.sub(r'\s', '', text)
        if not text:
            return None, None
        if len(text) > ((max_bytes + 2) // 3) * 4 + 64:
            return None, 'Berkas terlalu besar.'
        try:
            raw = base64.b64decode(text, validate=True)
        except (ValueError, binascii.Error):
            return None, 'Data base64 tidak valid.'
    elif isinstance(value, (bytes, bytearray, memoryview)):
        raw = bytes(value)
    else:
        return None, 'Data base64 tidak valid.'
    if not raw:
        return None, None
    if len(raw) > max_bytes:
        return None, f'Ukuran maksimal {max_bytes // (1024 * 1024)} MB.'
    return base64.b64encode(raw).decode('ascii'), None


def _book_write_vals(body, creating=False):
    """Valuasi create/update buku dari body; return (vals, error)."""
    vals = {}
    if creating or 'title' in body:
        title = _text(body.get('title'))
        if not title:
            return None, 'Judul buku wajib diisi.'
        vals['name'] = title

    for key, field in (
        ('author', 'x_author'),
        ('publisher', 'x_publisher'),
        ('isbn', 'x_isbn'),
        ('description', 'x_description'),
    ):
        if key in body:
            vals[field] = _text(body.get(key))

    if 'year' in body:
        vals['x_year'] = _as_int(body.get('year'), 0, 0, 9999)
    if 'pageCount' in body:
        vals['x_page_count'] = _as_int(body.get('pageCount'), 0, 0, 100000)
    if creating or 'language' in body:
        language = _text(body.get('language')) or 'id'
        if language not in _LANGUAGE_LABEL:
            return None, 'Bahasa tidak dikenali.'
        vals['x_language'] = language
    if creating or 'access' in body:
        access = (_text(body.get('access')) or 'member').lower()
        if access not in ('public', 'member'):
            return None, "Akses harus 'public' atau 'member'."
        vals['x_access'] = access
    if creating or 'categoryId' in body:
        raw = body.get('categoryId')
        category_id = _as_int(raw, 0, 0, 1000000) if raw not in (None, '', False) else 0
        vals['x_category_id'] = category_id or False
    if creating or 'koloniCode' in body:
        vals['x_koloni_code'] = _text(body.get('koloniCode'))
    if creating or 'published' in body:
        vals['x_published'] = bool(body.get('published'))

    for key, field, limit in (
        ('coverBase64', 'x_cover', _MAX_COVER_BYTES),
        ('pdfBase64', 'x_file_pdf', _MAX_FILE_BYTES),
        ('epubBase64', 'x_file_epub', _MAX_FILE_BYTES),
    ):
        if key not in body:
            continue
        encoded, err = _decode_upload(body.get(key), limit)
        if err:
            return None, f'{key}: {err}'
        vals[field] = encoded or False
        if field == 'x_file_pdf' and encoded:
            vals.setdefault('x_file_pdf_name', _filename(body.get('pdfFileName'), 'ebook.pdf'))
        if field == 'x_file_epub' and encoded:
            vals.setdefault('x_file_epub_name', _filename(body.get('epubFileName'), 'ebook.epub'))
    if 'pdfFileName' in body and 'x_file_pdf_name' not in vals:
        vals['x_file_pdf_name'] = _filename(body.get('pdfFileName'), 'ebook.pdf')
    if 'epubFileName' in body and 'x_file_epub_name' not in vals:
        vals['x_file_epub_name'] = _filename(body.get('epubFileName'), 'ebook.epub')
    return vals, None


def _check_book_category(env, vals):
    category_id = vals.get('x_category_id')
    if not category_id:
        return None
    category = env['x_namlah.ebook.category'].sudo().browse(category_id)
    return None if category.exists() else json_error(400, 'Kategori tidak ditemukan.')


def _koloni_of(env, actor):
    code = (actor.get('koloniCode') or '').strip()
    if not code:
        row = env['x_namlah.membership'].sudo().search([
            ('x_user_id', '=', actor['uid']),
            ('x_status', '=', 'active'),
        ], limit=1, order='id desc')
        if row:
            code = (row.x_koloni_code or '').strip()
    return code


def _can_read(book, actor, internal, koloni):
    if internal or book.x_access == 'public':
        return True
    if not actor:
        return False
    book_koloni = (book.x_koloni_code or '').strip()
    return not book_koloni or book_koloni == koloni


def _progress_map(env, actor, book_ids):
    if not actor or not book_ids:
        return {}
    rows = env['x_namlah.ebook.progress'].sudo().search_read([
        ('x_user_id', '=', actor['uid']),
        ('x_ebook_id', 'in', list(book_ids)),
    ], ['x_ebook_id', 'x_percent', 'x_page'])
    return {
        r['x_ebook_id'][0]: {
            'percent': _as_float(r.get('x_percent')),
            'page': _as_int(r.get('x_page')),
        }
        for r in rows if r.get('x_ebook_id')
    }


def _book_dict(book, actor, internal, koloni, progress=None, detail=False):
    can_read = _can_read(book, actor, internal, koloni)
    data = {
        'id': book.id,
        'title': book.name or '',
        'author': book.x_author or '',
        'category': book.x_category_id.name or '',
        'categoryId': book.x_category_id.id if book.x_category_id else None,
        'year': book.x_year or 0,
        'pageCount': book.x_page_count or 0,
        'language': book.x_language or 'id',
        'isPublic': book.x_access == 'public',
        'published': bool(book.x_published),
        'access': book.x_access or 'member',
        'koloniCode': book.x_koloni_code or '',
        'canRead': can_read,
        'hasCover': bool(book.x_cover),
        'coverUrl': f'/api/pustaka/books/{book.id}/cover' if book.x_cover else '',
        'hasPdf': bool(book.x_file_pdf),
        'hasEpub': bool(book.x_file_epub),
        'readCount': book.x_read_count or 0,
        'description': _plain(book.x_description, 220),
        'percent': (progress or {}).get('percent', 0.0),
        'page': (progress or {}).get('page', 0),
    }
    if can_read:
        data['fileUrl'] = f'/api/pustaka/books/{book.id}/file'
    if detail:
        data.update({
            'publisher': book.x_publisher or '',
            'isbn': book.x_isbn or '',
            'languageLabel': _LANGUAGE_LABEL.get(book.x_language, book.x_language or ''),
            'descriptionFull': _plain(book.x_description),
        })
    return data


def _find_book(env, book_id, include_unpublished=False):
    book = env['x_namlah.ebook'].sudo().browse(book_id)
    if not book.exists() or not book.active:
        return None
    if not include_unpublished and not book.x_published:
        return None
    return book


class NamlahPustakaApi(http.Controller):

    @namlah_route('/api/pustaka/categories', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_categories(self):
        env = service_env()
        actor = get_actor()
        internal = bool(actor and _is_internal(actor))
        include_inactive = internal and _flag('includeInactive')
        domain = [] if include_inactive else [('active', '=', True)]
        rows = env['x_namlah.ebook.category'].sudo().search(domain, order='sequence, name')
        return json_ok({
            'categories': [
                {
                    'id': c.id,
                    'name': c.name or '',
                    'sequence': c.sequence or 0,
                    'active': bool(c.active),
                }
                for c in rows
            ],
            'canManage': internal,
        })

    @namlah_route('/api/pustaka/books', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_books(self):
        env = service_env()
        actor = get_actor()
        internal = _is_internal(actor) if actor else False
        koloni = _koloni_of(env, actor) if actor else ''
        q = (request.httprequest.args.get('q') or '').strip()
        category_id = _as_int(request.httprequest.args.get('categoryId'), 0, 0, 1000000)
        limit = _as_int(request.httprequest.args.get('limit'), 24, 1, 100)
        offset = _as_int(request.httprequest.args.get('offset'), 0, 0, 1000000)
        domain = [('active', '=', True)]
        if not (internal and _flag('includeUnpublished')):
            domain.append(('x_published', '=', True))
        if category_id:
            domain.append(('x_category_id', '=', category_id))
        if q:
            domain += ['|', ('name', 'ilike', q), ('x_author', 'ilike', q)]
        books = env['x_namlah.ebook'].sudo().search(domain, order='name, id')
        visible = [b for b in books if _can_read(b, actor, internal, koloni)]
        progress = _progress_map(env, actor, [b.id for b in visible[offset:offset + limit]])
        rows = [
            _book_dict(b, actor, internal, koloni, progress.get(b.id))
            for b in visible[offset:offset + limit]
        ]
        return json_ok({
            'books': rows,
            'total': len(visible),
            'offset': offset,
            'limit': limit,
            'canManage': internal,
        })

    @namlah_route('/api/pustaka/books/<int:book_id>', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_book_detail(self, book_id):
        env = service_env()
        actor = get_actor()
        internal = _is_internal(actor) if actor else False
        koloni = _koloni_of(env, actor) if actor else ''
        include_unpublished = internal and _flag('includeUnpublished')
        book = _find_book(env, book_id, include_unpublished=include_unpublished)
        if not book:
            return json_error(404, 'Buku tidak ditemukan.')
        if not _can_read(book, actor, internal, koloni):
            return json_error(403, 'Buku ini hanya untuk anggota koloni tertentu.')
        progress = _progress_map(env, actor, [book.id]).get(book.id)
        return json_ok({
            'book': _book_dict(book, actor, internal, koloni, progress, detail=True),
            'canManage': internal,
        })

    @namlah_route('/api/pustaka/books/<int:book_id>/cover', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_cover(self, book_id):
        env = service_env()
        book = _find_book(env, book_id)
        if not book or not book.x_cover:
            return request.not_found()
        body = _binary_bytes(book.x_cover)
        if body is None:
            return request.not_found()
        return Response(body, status=200, mimetype='image/jpeg', headers={
            'Cache-Control': 'public, max-age=86400',
            'X-Content-Type-Options': 'nosniff',
        })

    @namlah_route('/api/pustaka/books/<int:book_id>/file', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_file(self, book_id):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Silakan login dulu untuk membaca buku.')
        env = service_env()
        book = _find_book(env, book_id)
        if not book:
            return json_error(404, 'Buku tidak ditemukan.')
        if not _can_read(book, actor, _is_internal(actor), _koloni_of(env, actor)):
            return json_error(403, 'Anda tidak memiliki akses ke buku ini.')
        fmt = 'epub' if (request.httprequest.args.get('format') or '').lower() == 'epub' else 'pdf'
        payload = book.x_file_epub if fmt == 'epub' else book.x_file_pdf
        if not payload:
            return json_error(404, 'Berkas buku tidak tersedia.')
        body = _binary_bytes(payload)
        if body is None:
            return json_error(404, 'Berkas buku tidak valid.')
        filename = (book.x_file_epub_name if fmt == 'epub' else book.x_file_pdf_name) or f'ebook-{book.id}.{fmt}'
        safe_name = re.sub(r'[^A-Za-z0-9._-]', '_', filename)
        mimetype = 'application/epub+zip' if fmt == 'epub' else 'application/pdf'
        return Response(body, status=200, mimetype=mimetype, headers={
            'Content-Disposition': f'inline; filename="{safe_name}"',
            'Cache-Control': 'no-store, max-age=0',
            'X-Content-Type-Options': 'nosniff',
        })

    @namlah_route('/api/pustaka/books/<int:book_id>/progress', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_progress(self, book_id):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Silakan login dulu untuk menyimpan progres.')
        env = service_env()
        book = _find_book(env, book_id)
        if not book:
            return json_error(404, 'Buku tidak ditemukan.')
        if not _can_read(book, actor, _is_internal(actor), _koloni_of(env, actor)):
            return json_error(403, 'Anda tidak memiliki akses ke buku ini.')
        body = read_json_body()
        percent = min(100.0, max(0.0, _as_float(body.get('percent'))))
        page = _as_int(body.get('page'), 0, 0, 1000000)
        Progress = env['x_namlah.ebook.progress'].sudo()
        row = Progress.search([
            ('x_ebook_id', '=', book.id),
            ('x_user_id', '=', actor['uid']),
        ], limit=1)
        vals = {'x_percent': percent, 'x_page': page}
        if row:
            row.write(vals)
        else:
            Progress.create({**vals, 'x_ebook_id': book.id, 'x_user_id': actor['uid']})
        return json_ok({'bookId': book.id, 'percent': percent, 'page': page})

    # -------------------------------------------------- manage: kategori (internal)

    @namlah_route('/api/pustaka/categories', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_category_create(self):
        _, err = _manage_actor()
        if err:
            return err
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus JSON objek.')
        name = _text(body.get('name'))
        if not name:
            return json_error(400, 'Nama kategori wajib diisi.')
        vals = {'name': name}
        if 'sequence' in body:
            vals['sequence'] = _as_int(body.get('sequence'), 10, 0, 1000000)
        if 'active' in body:
            vals['active'] = bool(body.get('active'))
        row = service_env()['x_namlah.ebook.category'].sudo().create(vals)
        return json_ok({'id': row.id})

    @namlah_route('/api/pustaka/categories/<int:category_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_category_update(self, category_id):
        _, err = _manage_actor()
        if err:
            return err
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus JSON objek.')
        row = service_env()['x_namlah.ebook.category'].sudo().browse(category_id)
        if not row.exists():
            return json_error(404, 'Kategori tidak ditemukan.')
        vals = {}
        if 'name' in body:
            name = _text(body.get('name'))
            if not name:
                return json_error(400, 'Nama kategori wajib diisi.')
            vals['name'] = name
        if 'sequence' in body:
            vals['sequence'] = _as_int(body.get('sequence'), 10, 0, 1000000)
        if 'active' in body:
            vals['active'] = bool(body.get('active'))
        if vals:
            row.write(vals)
        return json_ok({})

    @namlah_route('/api/pustaka/categories/<int:category_id>', type='http', auth='none', methods=['DELETE'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_category_archive(self, category_id):
        _, err = _manage_actor()
        if err:
            return err
        row = service_env()['x_namlah.ebook.category'].sudo().browse(category_id)
        if not row.exists():
            return json_error(404, 'Kategori tidak ditemukan.')
        row.write({'active': False})
        return json_ok({})

    # ------------------------------------------------------- manage: buku (internal)

    @namlah_route('/api/pustaka/books', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_book_create(self):
        _, err = _manage_actor()
        if err:
            return err
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus JSON objek.')
        vals, err = _book_write_vals(body, creating=True)
        if err:
            return json_error(400, err)
        env = service_env()
        err = _check_book_category(env, vals)
        if err:
            return err
        if vals.get('x_published') and not (vals.get('x_file_pdf') or vals.get('x_file_epub')):
            return json_error(400, 'Buku tidak bisa diterbitkan tanpa file PDF/EPUB.')
        try:
            book = env['x_namlah.ebook'].sudo().create(vals)
        except ValidationError as exc:
            env.cr.rollback()
            return json_error(400, str(exc))
        except Exception:
            env.cr.rollback()
            _logger.exception('Gagal membuat buku Pustaka')
            return json_error(500, 'Gagal menyimpan buku.')
        return json_ok({'id': book.id})

    @namlah_route('/api/pustaka/books/<int:book_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_book_update(self, book_id):
        _, err = _manage_actor()
        if err:
            return err
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus JSON objek.')
        env = service_env()
        book = env['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists():
            return json_error(404, 'Buku tidak ditemukan.')
        vals, err = _book_write_vals(body)
        if err:
            return json_error(400, err)
        err = _check_book_category(env, vals)
        if err:
            return err
        published = vals.get('x_published', book.x_published)
        has_file = (
            (vals['x_file_pdf'] if 'x_file_pdf' in vals else book.x_file_pdf)
            or (vals['x_file_epub'] if 'x_file_epub' in vals else book.x_file_epub)
        )
        if published and not has_file:
            return json_error(400, 'Buku tidak bisa diterbitkan tanpa file PDF/EPUB.')
        try:
            if vals:
                book.write(vals)
        except ValidationError as exc:
            env.cr.rollback()
            return json_error(400, str(exc))
        except Exception:
            env.cr.rollback()
            _logger.exception('Gagal memperbarui buku Pustaka %s', book_id)
            return json_error(500, 'Gagal menyimpan buku.')
        return json_ok({})

    @namlah_route('/api/pustaka/books/<int:book_id>', type='http', auth='none', methods=['DELETE'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_book_archive(self, book_id):
        _, err = _manage_actor()
        if err:
            return err
        book = service_env()['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists():
            return json_error(404, 'Buku tidak ditemukan.')
        book.write({'active': False, 'x_published': False})
        return json_ok({})

    @namlah_route('/api/pustaka/books/<int:book_id>/publish', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_book_publish(self, book_id):
        _, err = _manage_actor()
        if err:
            return err
        book = service_env()['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists() or not book.active:
            return json_error(404, 'Buku tidak ditemukan.')
        if not (book.x_file_pdf or book.x_file_epub):
            return json_error(400, 'Buku tidak bisa diterbitkan tanpa file PDF/EPUB.')
        book.write({'x_published': True})
        return json_ok({})

    @namlah_route('/api/pustaka/books/<int:book_id>/unpublish', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def pustaka_book_unpublish(self, book_id):
        _, err = _manage_actor()
        if err:
            return err
        book = service_env()['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists() or not book.active:
            return json_error(404, 'Buku tidak ditemukan.')
        book.write({'x_published': False})
        return json_ok({})
