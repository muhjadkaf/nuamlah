import base64
import logging
import re

from odoo import http
from odoo.http import request, Response

_logger = logging.getLogger(__name__)

# Pustaka hanya hidup di subdomain ini — host lain mendapat 404.
ALLOWED_HOSTS = frozenset({'pustaka.lokal.or.id'})

_LANGUAGE_LABEL = {'id': 'Indonesia', 'ar': 'Arab', 'en': 'Inggris', 'jv': 'Jawa', 'su': 'Sunda'}


def _host_ok():
    host = (request.httprequest.host or '').split(':', 1)[0].strip().lower()
    return host in ALLOWED_HOSTS


def _binary_bytes(value):
    """Binary field (attachment=True) di Odoo 20 → bytes. Kompatibel dengan
    nilai lama (str/bytes base64)."""
    if not value:
        return None
    content = getattr(value, 'content', None)
    if content is not None:
        return content
    try:
        return base64.b64decode(value)
    except Exception:
        return value


def _akses(user):
    """Return (is_internal, koloni_code) untuk user yang sedang login (atau publik)."""
    is_internal = user.has_group('base.group_user')
    koloni = ''
    if not user._is_public():
        koloni = (user.x_namlah_active_koloni_code or '').strip()
        if not koloni:
            membership = request.env['x_namlah.membership'].sudo().search(
                [('x_user_id', '=', user.id), ('x_status', '=', 'active')],
                limit=1, order='id desc',
            )
            if membership:
                koloni = (membership.x_koloni_code or '').strip()
    return is_internal, koloni


def _book_state(book, user, is_internal, koloni):
    """Return (can_read: bool, needs_login: bool) untuk buku terbit di katalog."""
    if is_internal:
        return True, False
    if user._is_public():
        return (book.x_access == 'public'), (book.x_access != 'public')
    if book.x_access == 'public':
        return True, False
    book_koloni = (book.x_koloni_code or '').strip()
    if not book_koloni or book_koloni == koloni:
        return True, False
    return False, False


def _plain(html):
    """Ringkasan HTML (ditulis admin) → teks biasa untuk template."""
    text = re.sub(r'<[^>]+>', ' ', str(html or ''))
    return re.sub(r'\s+', ' ', text).strip()


def _book_dict(book, user, is_internal, koloni):
    can_read, _needs_login = _book_state(book, user, is_internal, koloni)
    return {
        'id': book.id,
        'title': book.name,
        'author': book.x_author or '',
        'category': book.x_category_id.name or '',
        'year': book.x_year or '',
        'page_count': book.x_page_count or '',
        'has_cover': bool(book.x_cover),
        'is_public': book.x_access == 'public',
        'can_read': can_read,
        'has_pdf': bool(book.x_file_pdf),
        'has_epub': bool(book.x_file_epub),
    }


def _progress_for(user, book):
    if user._is_public() or not user.id:
        return 0, 0
    prog = request.env['x_namlah.ebook.progress'].sudo().search(
        [('x_ebook_id', '=', book.id), ('x_user_id', '=', user.id)], limit=1,
    )
    return (int(prog.x_percent), prog.x_page) if prog else (0, 0)


class NamlahPustaka(http.Controller):

    # ------------------------------------------------------------------
    # Katalog
    # ------------------------------------------------------------------
    @http.route(['/pustaka'], type='http', auth='public', website=True, sitemap=False, methods=['GET'])
    def pustaka_catalog(self, q=None, kategori=None, **kwargs):
        if not _host_ok():
            return request.not_found()
        user = request.env.user
        is_internal, koloni = _akses(user)

        try:
            kategori_id = int(kategori) if kategori else 0
        except (TypeError, ValueError):
            kategori_id = 0
        q = (q or '').strip()

        domain = [('x_published', '=', True), ('active', '=', True)]
        if kategori_id:
            domain.append(('x_category_id', '=', kategori_id))
        if q:
            domain += ['|', ('name', 'ilike', q), ('x_author', 'ilike', q)]

        Book = request.env['x_namlah.ebook'].sudo()
        books = Book.search(domain, order='name')
        # Sembunyikan buku anggota milik koloni lain (tidak relevan & bukan urusan user).
        visible = []
        for b in books:
            can_read, _nl = _book_state(b, user, is_internal, koloni)
            bk = (b.x_koloni_code or '').strip()
            if not is_internal and not can_read and bk and bk != koloni:
                continue
            visible.append(b)
        categories = request.env['x_namlah.ebook.category'].sudo().search(
            [('active', '=', True)], order='sequence, name',
        )
        return request.render('namlah_ebook.pustaka_catalog', {
            'user_name': 'Semut' if user._is_public() else (user.partner_id.name or user.login),
            'is_internal': is_internal,
            'q': q,
            'kategori': kategori_id,
            'total_books': Book.search_count([('x_published', '=', True), ('active', '=', True)]),
            'categories': [{'id': c.id, 'name': c.name} for c in categories],
            'books': [_book_dict(b, user, is_internal, koloni) for b in visible],
        })

    # ------------------------------------------------------------------
    # Detail buku
    # ------------------------------------------------------------------
    @http.route(['/pustaka/buku/<int:book_id>'], type='http', auth='public', website=True, sitemap=False, methods=['GET'])
    def pustaka_detail(self, book_id, **kwargs):
        if not _host_ok():
            return request.not_found()
        user = request.env.user
        is_internal, koloni = _akses(user)

        book = request.env['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists() or not book.active:
            return request.not_found()
        is_draft_preview = not book.x_published
        if is_draft_preview and not is_internal:
            return request.not_found()

        can_read, needs_login = _book_state(book, user, is_internal, koloni)
        if not can_read and not needs_login and not is_internal:
            return request.render('namlah_ebook.pustaka_forbidden', {})

        percent, _page = _progress_for(user, book)
        values = _book_dict(book, user, is_internal, koloni)
        values.update({
            'can_read': can_read,
            'draft': is_draft_preview,
            'publisher': book.x_publisher or '',
            'isbn': book.x_isbn or '',
            'language_label': _LANGUAGE_LABEL.get(book.x_language, book.x_language or ''),
            'description': _plain(book.x_description),
            'read_count': book.x_read_count,
            'koloni': book.x_koloni_code or '',
            'percent': percent,
        })
        return request.render('namlah_ebook.pustaka_detail', {
            'book': values,
            'is_public_user': user._is_public(),
        })

    # ------------------------------------------------------------------
    # Pembaca
    # ------------------------------------------------------------------
    @http.route(['/pustaka/baca/<int:book_id>'], type='http', auth='public', website=True, sitemap=False, methods=['GET'])
    def pustaka_reader(self, book_id, **kwargs):
        if not _host_ok():
            return request.not_found()
        user = request.env.user
        is_internal, koloni = _akses(user)

        book = request.env['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists() or not book.active:
            return request.not_found()
        if not book.x_published and not is_internal:
            return request.not_found()
        can_read, needs_login = _book_state(book, user, is_internal, koloni)
        if needs_login:
            return request.render('namlah_ebook.pustaka_need_login', {})
        if not can_read:
            return request.render('namlah_ebook.pustaka_forbidden', {})

        # hits baca (sekali per kunjungan halaman baca)
        book.sudo().write({'x_read_count': book.x_read_count + 1})

        percent, page = _progress_for(user, book)
        has_pdf = bool(book.x_file_pdf)
        return request.render('namlah_ebook.pustaka_reader', {
            'book': {
                'id': book.id,
                'title': book.name,
                'author': book.x_author or '',
                'has_pdf': has_pdf,
                'has_epub': bool(book.x_file_epub),
            },
            'has_pdf': has_pdf,
            'has_epub': bool(book.x_file_epub),
            'percent': percent,
            'page': page,
        })

    # ------------------------------------------------------------------
    # Berkas PDF/EPUB (inline) dengan pengecekan hak akses
    # ------------------------------------------------------------------
    @http.route(['/pustaka/file/<int:book_id>'], type='http', auth='public', website=True, sitemap=False, methods=['GET'])
    def pustaka_file(self, book_id, fmt='pdf', **kwargs):
        if not _host_ok():
            return request.not_found()
        fmt = 'epub' if (fmt or '').lower() == 'epub' else 'pdf'
        user = request.env.user
        is_internal, koloni = _akses(user)

        book = request.env['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists() or not book.active:
            return request.not_found()
        if not book.x_published and not is_internal:
            return request.not_found()
        can_read, _needs_login = _book_state(book, user, is_internal, koloni)
        if not can_read:
            return request.not_found()

        if fmt == 'pdf':
            payload = book.x_file_pdf
            mimetype = 'application/pdf'
            filename = book.x_file_pdf_name or f'ebook-{book.id}.pdf'
        else:
            payload = book.x_file_epub
            mimetype = 'application/epub+zip'
            filename = book.x_file_epub_name or f'ebook-{book.id}.epub'
        if not payload:
            return request.not_found()
        body = _binary_bytes(payload)
        if body is None:
            _logger.warning('Berkas buku %s (%s) tidak valid (base64)', book_id, fmt)
            return request.not_found()

        safe_name = re.sub(r'[^A-Za-z0-9._-]', '_', filename)
        return Response(body, status=200, mimetype=mimetype, headers={
            'Content-Disposition': f'inline; filename="{safe_name}"',
            'Cache-Control': 'private, no-store',
            'X-Content-Type-Options': 'nosniff',
        })

    # ------------------------------------------------------------------
    # Cover (buku terbit saja — untuk pratinjau katalog)
    # ------------------------------------------------------------------
    @http.route(['/pustaka/cover/<int:book_id>'], type='http', auth='public', website=True, sitemap=False, methods=['GET'])
    def pustaka_cover(self, book_id, **kwargs):
        if not _host_ok():
            return request.not_found()
        user = request.env.user
        is_internal, _koloni = _akses(user)

        book = request.env['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists() or not book.active:
            return request.not_found()
        if not book.x_published and not is_internal:
            return request.not_found()
        if not book.x_cover:
            return request.not_found()
        body = _binary_bytes(book.x_cover)
        if body is None:
            return request.not_found()
        return Response(body, status=200, mimetype='image/jpeg', headers={
            'Cache-Control': 'public, max-age=86400',
            'X-Content-Type-Options': 'nosniff',
        })

    # ------------------------------------------------------------------
    # Progres baca (jsonrpc) — dipanggil dari halaman /pustaka/baca
    # ------------------------------------------------------------------
    @http.route(['/pustaka/progress'], type='jsonrpc', auth='user', website=True, methods=['POST'], sitemap=False)
    def pustaka_progress(self, ebook_id, percent=0.0, page=0, **kwargs):
        if not _host_ok():
            return {'ok': False, 'error': 'host'}
        user = request.env.user
        if user._is_public():
            return {'ok': False, 'error': 'login'}

        try:
            book_id = int(ebook_id)
        except (TypeError, ValueError):
            return {'ok': False, 'error': 'bad_id'}
        book = request.env['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists():
            return {'ok': False, 'error': 'not_found'}
        is_internal, koloni = _akses(user)
        can_read, _needs_login = _book_state(book, user, is_internal, koloni)
        if not can_read:
            return {'ok': False, 'error': 'forbidden'}

        percent = min(100.0, max(0.0, float(percent or 0.0)))
        page = max(0, int(page or 0))
        Progress = request.env['x_namlah.ebook.progress'].sudo()
        prog = Progress.search([('x_ebook_id', '=', book.id), ('x_user_id', '=', user.id)], limit=1)
        if prog:
            prog.write({'x_percent': percent, 'x_page': page})
        else:
            Progress.create({
                'x_ebook_id': book.id,
                'x_user_id': user.id,
                'x_percent': percent,
                'x_page': page,
            })
        return {'ok': True, 'percent': percent}
