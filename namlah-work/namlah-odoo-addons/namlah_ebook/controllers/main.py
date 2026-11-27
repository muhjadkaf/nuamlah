import base64
import logging
import re
from urllib.parse import quote_plus

from markupsafe import escape

from odoo import http
from odoo.http import request, Response

from odoo.addons.namlah_ebook.models.x_namlah_ebook import validate_ebook_format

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


def _entitlement_for(user, book):
    if user._is_public() or not user.id:
        return False, None
    ent = book.sudo().pustaka_active_entitlement(user)
    return bool(ent), ent


def _book_dict(book, user, is_internal, koloni, percent=0):
    can_read, _needs_login = _book_state(book, user, is_internal, koloni)
    has_entitlement, ent = _entitlement_for(user, book)
    can_download = bool(is_internal or (not book.pustaka_requires_entitlement_for_download()) or has_entitlement)
    is_free_checkout = bool(book.pustaka_is_free_checkout())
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
        'read_count': book.x_read_count or 0,
        'language': book.x_language or '',
        'language_label': _LANGUAGE_LABEL.get(book.x_language, book.x_language or ''),
        'source': book.x_source or '',
        'source_url': book.x_source_url or '',
        'license': book.x_license or '',
        'license_url': book.x_license_url or '',
        'percent': int(percent or 0),
        'sale_mode': book.x_sale_mode or 'free',
        'price': float(book.x_price or 0.0),
        'currency': (book.x_currency_id or request.env.company.currency_id).name or 'IDR',
        'is_digital_asset': bool(book.x_is_digital_asset),
        'is_free_checkout': is_free_checkout,
        'has_entitlement': has_entitlement,
        'can_download': can_download,
        'entitlement_receipt': ent.x_receipt_number if ent else '',
        'entitlement_granted_at': ent.x_granted_at if ent else False,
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
    def pustaka_catalog(self, q=None, kategori=None, lang=None, sort=None, **kwargs):
        if not _host_ok():
            return request.not_found()
        user = request.env.user
        is_internal, koloni = _akses(user)

        try:
            kategori_id = int(kategori) if kategori else 0
        except (TypeError, ValueError):
            kategori_id = 0
        q = (q or '').strip()
        lang = (lang or '').strip().lower()
        if lang not in _LANGUAGE_LABEL:
            lang = ''
        sort = (sort or '').strip().lower()
        if sort not in ('terbaru', 'name', 'populer'):
            sort = 'terbaru'
        order_map = {
            'terbaru': 'id desc',
            'name': 'name asc, id desc',
            'populer': 'x_read_count desc, name asc, id desc',
        }

        domain = [('x_published', '=', True), ('active', '=', True)]
        if kategori_id:
            domain.append(('x_category_id', '=', kategori_id))
        if lang:
            domain.append(('x_language', '=', lang))
        if q:
            domain += ['|', ('name', 'ilike', q), ('x_author', 'ilike', q)]

        Book = request.env['x_namlah.ebook'].sudo()
        books = Book.search(domain, order=order_map[sort])
        # Sembunyikan buku anggota milik koloni lain (tidak relevan & bukan urusan user).
        visible = []
        for b in books:
            can_read, _nl = _book_state(b, user, is_internal, koloni)
            bk = (b.x_koloni_code or '').strip()
            if not is_internal and not can_read and bk and bk != koloni:
                continue
            visible.append(b)

        # Batch progress for visible books (lightweight; catalog size is small).
        progress_map = {}
        if not user._is_public() and user.id and visible:
            prog_rows = request.env['x_namlah.ebook.progress'].sudo().search([
                ('x_user_id', '=', user.id),
                ('x_ebook_id', 'in', [b.id for b in visible]),
            ])
            for p in prog_rows:
                progress_map[p.x_ebook_id.id] = int(p.x_percent or 0)

        categories = request.env['x_namlah.ebook.category'].sudo().search(
            [('active', '=', True)], order='sequence, name',
        )
        return request.render('namlah_ebook.pustaka_catalog', {
            'user_name': 'Semut' if user._is_public() else (user.partner_id.name or user.login),
            'is_internal': is_internal,
            'q': q,
            'q_enc': quote_plus(q) if q else '',
            'kategori': kategori_id,
            'lang': lang,
            'sort': sort,
            'total_books': Book.search_count([('x_published', '=', True), ('active', '=', True)]),
            'result_count': len(visible),
            'languages': [{'id': k, 'name': v} for k, v in _LANGUAGE_LABEL.items()],
            'categories': [{'id': c.id, 'name': c.name} for c in categories],
            'books': [_book_dict(b, user, is_internal, koloni, percent=progress_map.get(b.id, 0)) for b in visible],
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
            'rating_avg': float(book.rating_avg or 0.0),
            'rating_count': int(book.rating_count or 0),
        })
        reviews = book.pustaka_review_vals(limit=20)
        try:
            discussion = book.sudo().pustaka_discussion_info(limit=5)
        except Exception:
            _logger.warning('Gagal memuat info diskusi pustaka book=%s', book.id, exc_info=True)
            discussion = {'available': False, 'postId': None, 'url': '', 'replyCount': 0, 'recentReplies': [], 'canCreate': False}
        return request.render('namlah_ebook.pustaka_detail', {
            'book': values,
            'is_public_user': user._is_public(),
            'reviews': reviews,
            'discussion': discussion,
            'review_error': (kwargs.get('review_error') or '').strip(),
            'review_ok': (kwargs.get('review_ok') or '').strip(),
            'checkout_error': (kwargs.get('checkout_error') or '').strip(),
            'checkout_ok': (kwargs.get('checkout_ok') or '').strip(),
            'diskusi_error': (kwargs.get('diskusi_error') or '').strip(),
            'diskusi_ok': (kwargs.get('diskusi_ok') or '').strip(),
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
        has_entitlement, ent = _entitlement_for(user, book)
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
            'can_download': book.pustaka_can_download(user),
            'has_entitlement': has_entitlement,
            'receipt_number': ent.x_receipt_number if ent else '',
        })

    # ------------------------------------------------------------------
    # Berkas PDF/EPUB (inline) dengan pengecekan hak akses
    # ------------------------------------------------------------------
    def _serve_book_file(self, book, fmt='pdf', download=False):
        fmt = 'epub' if (fmt or '').lower() == 'epub' else 'pdf'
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
            _logger.warning('Berkas buku %s (%s) tidak valid (base64)', book.id, fmt)
            return request.not_found()
        body = bytes(body) if isinstance(body, (bytes, bytearray)) else bytes(body)

        ok, reason = validate_ebook_format(fmt, body)
        if not ok:
            _logger.warning('Berkas buku %s (%s) struktur tidak valid: %s', book.id, fmt, reason)

        safe_name = re.sub(r'[^A-Za-z0-9._-]', '_', filename) or f'ebook-{book.id}.{fmt}'
        disposition = 'attachment' if download else 'inline'
        headers = {
            'Content-Disposition': f'{disposition}; filename="{safe_name}"',
            'Content-Length': str(len(body)),
            'Accept-Ranges': 'none',
            'Cache-Control': 'private, no-store',
            'X-Content-Type-Options': 'nosniff',
        }
        if not download:
            headers['X-Frame-Options'] = 'SAMEORIGIN'
        return Response(body, status=200, mimetype=mimetype, headers=headers)

    @http.route(['/pustaka/file/<int:book_id>'], type='http', auth='public', website=True, sitemap=False, methods=['GET'])
    def pustaka_file(self, book_id, fmt='pdf', download=None, **kwargs):
        if not _host_ok():
            return request.not_found()
        fmt = 'epub' if (fmt or '').lower() == 'epub' else 'pdf'
        wants_download = str(download or '').lower() in ('1', 'true', 'yes')
        user = request.env.user
        is_internal, koloni = _akses(user)

        book = request.env['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists() or not book.active:
            return request.not_found()
        if not book.x_published and not is_internal:
            return request.not_found()
        can_read, needs_login = _book_state(book, user, is_internal, koloni)
        if wants_download:
            if needs_login and not is_internal:
                return request.redirect(f'/web/login?redirect=/pustaka/buku/{book_id}')
            if not can_read and not is_internal:
                return request.not_found()
            if not book.pustaka_can_download(user):
                return request.redirect(f'/pustaka/buku/{book_id}?checkout_error=entitlement')
            return self._serve_book_file(book, fmt=fmt, download=True)

        # Inline read: keep existing behavior; allow if can_read.
        if not can_read:
            return request.not_found()
        return self._serve_book_file(book, fmt=fmt, download=False)

    @http.route(['/pustaka/download/<int:book_id>'], type='http', auth='public', website=True, sitemap=False, methods=['GET'])
    def pustaka_download(self, book_id, fmt='pdf', **kwargs):
        return self.pustaka_file(book_id=book_id, fmt=fmt, download='1', **kwargs)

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
    # Pustaka Saya / Entitlement / Struk
    # ------------------------------------------------------------------
    @http.route(['/pustaka/saya', '/pustaka/pembelian'], type='http', auth='user', website=True, sitemap=False, methods=['GET'])
    def pustaka_saya(self, **kwargs):
        if not _host_ok():
            return request.not_found()
        user = request.env.user
        if user._is_public():
            return request.redirect('/web/login?redirect=/pustaka/saya')
        is_internal, koloni = _akses(user)
        Ent = request.env['x_namlah.ebook.entitlement'].sudo()
        ents = Ent.search([
            ('x_user_id', '=', user.id),
            ('active', '=', True),
        ], order='x_granted_at desc, id desc')
        rows = []
        for ent in ents:
            book = ent.x_ebook_id.sudo()
            if not book.exists():
                continue
            can_read, _needs_login = _book_state(book, user, is_internal, koloni)
            rows.append({
                'id': ent.id,
                'receipt_number': ent.x_receipt_number or '',
                'source': ent.x_source or '',
                'state': ent.x_state or 'active',
                'granted_at': ent.x_granted_at,
                'amount': float(ent.x_amount or 0.0),
                'currency': (ent.x_currency_id or request.env.company.currency_id).name or 'IDR',
                'invoice_name': ent.x_invoice_name or '',
                'book_id': book.id,
                'book_title': book.name,
                'book_author': book.x_author or '',
                'has_cover': bool(book.x_cover),
                'can_read': can_read,
                'can_download': book.pustaka_can_download(user),
                'has_pdf': bool(book.x_file_pdf),
                'has_epub': bool(book.x_file_epub),
            })
        return request.render('namlah_ebook.pustaka_saya', {
            'user_name': user.partner_id.name or user.login,
            'entitlements': rows,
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

    @http.route(['/pustaka/buku/<int:book_id>/checkout'], type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def pustaka_checkout(self, book_id, **kwargs):
        if not _host_ok():
            return request.not_found()
        user = request.env.user
        if user._is_public():
            return request.redirect(f'/web/login?redirect=/pustaka/buku/{book_id}')
        is_internal, koloni = _akses(user)
        book = request.env['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists() or not book.active or (not book.x_published and not is_internal):
            return request.not_found()
        can_read, _needs_login = _book_state(book, user, is_internal, koloni)
        if not can_read:
            return request.redirect(f'/pustaka/buku/{book_id}?checkout_error=forbidden')

        if not book.pustaka_is_free_checkout():
            return request.redirect(f'/pustaka/buku/{book_id}?checkout_error=not_free')

        try:
            ent = book.sudo().pustaka_grant_entitlement(
                user,
                source='free_checkout',
                note='Checkout Rp0 via Pustaka web',
            )
        except Exception:
            _logger.exception('Gagal checkout gratis pustaka book=%s user=%s', book_id, user.id)
            return request.redirect(f'/pustaka/buku/{book_id}?checkout_error=save')
        if not ent:
            return request.redirect(f'/pustaka/buku/{book_id}?checkout_error=save')
        return request.redirect(f'/pustaka/buku/{book_id}?checkout_ok=1#pustaka-entitlement')

    @http.route(['/pustaka/buku/<int:book_id>/diskusi'], type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def pustaka_diskusi(self, book_id, **kwargs):
        if not _host_ok():
            return request.not_found()
        user = request.env.user
        if user._is_public():
            return request.redirect(f'/web/login?redirect=/pustaka/buku/{book_id}')
        is_internal, koloni = _akses(user)
        book = request.env['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists() or not book.active or (not book.x_published and not is_internal):
            return request.not_found()
        can_read, _needs_login = _book_state(book, user, is_internal, koloni)
        if not can_read:
            return request.redirect(f'/pustaka/buku/{book_id}?diskusi_error=forbidden#pustaka-diskusi')

        try:
            post, err = book.sudo().pustaka_ensure_discussion_post(user=user)
        except Exception:
            _logger.exception('Gagal membuat/mencari diskusi pustaka book=%s user=%s', book_id, user.id)
            return request.redirect(f'/pustaka/buku/{book_id}?diskusi_error=save#pustaka-diskusi')

        if err or not post:
            err_code = err or 'save'
            return request.redirect(f'/pustaka/buku/{book_id}?diskusi_error={err_code}#pustaka-diskusi')
        return request.redirect(f'/namlah/komunitas/diskusi/post/{post.id}')

    @http.route(['/pustaka/buku/<int:book_id>/review'], type='http', auth='user', website=True, sitemap=False, methods=['POST'])
    def pustaka_review_submit(self, book_id, rating=None, feedback=None, **kwargs):
        if not _host_ok():
            return request.not_found()
        user = request.env.user
        if user._is_public():
            return request.redirect(f'/pustaka/buku/{book_id}?review_error=login')
        is_internal, koloni = _akses(user)
        book = request.env['x_namlah.ebook'].sudo().browse(book_id)
        if not book.exists() or not book.active or (not book.x_published and not is_internal):
            return request.not_found()
        can_read, _needs_login = _book_state(book, user, is_internal, koloni)
        if not can_read:
            return request.redirect(f'/pustaka/buku/{book_id}?review_error=forbidden')

        try:
            rate = int(rating)
        except (TypeError, ValueError):
            return request.redirect(f'/pustaka/buku/{book_id}?review_error=rating')
        if rate < 1 or rate > 5:
            return request.redirect(f'/pustaka/buku/{book_id}?review_error=rating')

        feedback = (feedback or '').strip()
        if len(feedback) > 2000:
            return request.redirect(f'/pustaka/buku/{book_id}?review_error=long')

        body = escape(feedback) if feedback else ''
        try:
            book.sudo().with_context(mail_create_nosubscribe=True).message_post(
                body=body or '<p></p>',
                message_type='comment',
                subtype_xmlid='mail.mt_comment',
                author_id=user.partner_id.id,
                rating_value=str(rate),
            )
        except Exception:
            _logger.exception('Gagal menyimpan ulasan pustaka book=%s user=%s', book_id, user.id)
            return request.redirect(f'/pustaka/buku/{book_id}?review_error=save')
        return request.redirect(f'/pustaka/buku/{book_id}?review_ok=1#pustaka-reviews')
