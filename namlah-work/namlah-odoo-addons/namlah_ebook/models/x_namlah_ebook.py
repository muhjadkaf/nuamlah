import base64
import io
import logging
import re
import zipfile
from urllib.parse import quote_plus

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


def binary_to_bytes(value):
    """Kembalikan bytes mentah dari field Binary Odoo (attachment/base64)."""
    if not value:
        return None
    content = getattr(value, 'content', None)
    if content is not None:
        if isinstance(content, memoryview):
            content = content.tobytes()
        if isinstance(content, bytearray):
            content = bytes(content)
        return content if isinstance(content, bytes) else None
    if isinstance(value, memoryview):
        value = value.tobytes()
    if isinstance(value, bytearray):
        value = bytes(value)
    if isinstance(value, bytes):
        try:
            return base64.b64decode(value, validate=True)
        except Exception:
            try:
                return base64.b64decode(value)
            except Exception:
                return value
    if isinstance(value, str):
        try:
            return base64.b64decode(value)
        except Exception:
            return None
    return None


def validate_pdf_bytes(data):
    """Validasi dasar PDF: harus diawali header %PDF."""
    if not data:
        return False, 'File PDF kosong.'
    if not data.startswith(b'%PDF'):
        return False, 'File PDF tidak valid (header %PDF tidak ditemukan).'
    return True, ''


def validate_epub_bytes(data):
    """Validasi dasar EPUB: ZIP valid, punya mimetype application/epub+zip, dan META-INF/container.xml."""
    if not data:
        return False, 'File EPUB kosong.'
    if not zipfile.is_zipfile(io.BytesIO(data)):
        return False, 'File EPUB tidak valid (bukan arsip ZIP).'
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = set(zf.namelist())
            if 'mimetype' not in names:
                return False, 'File EPUB tidak valid (mimetype tidak ditemukan).'
            mimetype = zf.read('mimetype').strip()
            if mimetype != b'application/epub+zip':
                return False, 'File EPUB tidak valid (mimetype harus application/epub+zip).'
            if 'META-INF/container.xml' not in names:
                return False, 'File EPUB tidak valid (META-INF/container.xml tidak ditemukan).'
    except (zipfile.BadZipFile, OSError, KeyError, RuntimeError) as exc:
        return False, f'File EPUB tidak valid ({exc}).'
    return True, ''


def validate_ebook_format(fmt, data):
    fmt = (fmt or '').lower()
    if fmt == 'pdf':
        return validate_pdf_bytes(data)
    if fmt == 'epub':
        return validate_epub_bytes(data)
    return False, 'Format file tidak dikenali.'


class XNamlahEbook(models.Model):
    _name = 'x_namlah.ebook'
    _description = 'Namlah Pustaka — Ebook'
    _inherit = ['rating.mixin', 'mail.activity.mixin', 'portal.mixin']
    _order = 'x_published desc, name'
    _rec_name = 'name'

    LANGUAGES = [('id', 'Indonesia'), ('ar', 'Arab'), ('en', 'Inggris'), ('jv', 'Jawa'), ('su', 'Sunda')]
    ACCESS = [
        ('public', 'Publik (tanpa login)'),
        ('member', 'Anggota Semut (login)'),
    ]
    SALE_MODES = [
        ('free', 'Gratis (Checkout Rp0)'),
        ('member', 'Khusus Anggota'),
        ('purchase', 'Pembelian'),
    ]

    name = fields.Char(string='Judul', required=True, index=True)
    x_author = fields.Char(string='Penulis')
    x_publisher = fields.Char(string='Penerbit')
    x_year = fields.Integer(string='Tahun Terbit')
    x_isbn = fields.Char(string='ISBN')
    x_source = fields.Char(string='Sumber')
    x_source_url = fields.Char(string='URL Sumber')
    x_license = fields.Char(string='Lisensi', default='Public Domain / Open Access')
    x_license_url = fields.Char(string='URL Lisensi')
    x_language = fields.Selection(LANGUAGES, string='Bahasa', default='id', required=True)
    x_category_id = fields.Many2one(
        'x_namlah.ebook.category', string='Kategori', ondelete='set null', index=True,
    )
    x_koloni_code = fields.Char(
        string='Koloni (opsional)', index=True,
        help='Kosongkan untuk pustaka global. Isi kode koloni untuk buku khusus koloni tersebut.',
    )
    x_description = fields.Html(string='Ringkasan')
    x_cover = fields.Image(
        string='Cover', max_width=480, max_height=720, attachment=True,
    )
    x_access = fields.Selection(
        ACCESS, string='Akses', default='member', required=True, index=True,
    )
    x_sale_mode = fields.Selection(SALE_MODES, string='Mode Akses/Digital', default='free', required=True, index=True)
    x_price = fields.Float(string='Harga', digits='Product Price', default=0.0)
    x_currency_id = fields.Many2one(
        'res.currency', string='Mata Uang',
        default=lambda self: self.env.company.currency_id.id,
    )
    x_is_digital_asset = fields.Boolean(string='Aset Digital', default=True)
    x_product_id = fields.Many2one('product.product', string='Produk (Opsional)', ondelete='set null')
    x_published = fields.Boolean(string='Terbit', default=False, index=True)
    x_file_pdf = fields.Binary(string='File PDF', attachment=True)
    x_file_pdf_name = fields.Char(string='Nama File PDF')
    x_file_epub = fields.Binary(string='File EPUB', attachment=True)
    x_file_epub_name = fields.Char(string='Nama File EPUB')
    x_page_count = fields.Integer(string='Jumlah Halaman')
    x_read_count = fields.Integer(string='Dibaca (kali)', readonly=True, default=0)
    active = fields.Boolean(string='Aktif', default=True)

    x_progress_ids = fields.One2many('x_namlah.ebook.progress', 'x_ebook_id', string='Progres Baca')
    x_entitlement_ids = fields.One2many('x_namlah.ebook.entitlement', 'x_ebook_id', string='Entitlement/Struk')
    x_forum_post_id = fields.Integer(
        string='Forum Post ID',
        index=True,
        help='ID forum.post diskusi komunitas untuk buku ini (soft integration, website_forum).',
    )
    x_discussion_url = fields.Char(string='URL Diskusi', compute='_compute_x_discussion_url')
    x_library_notes = fields.Text(
        string='Catatan Perpustakaan',
        help='Catatan kurasi manual ketersediaan buku di perpustakaan fisik/digital (opsional).',
    )

    def _compute_x_discussion_url(self):
        for book in self:
            post_id = int(book.x_forum_post_id or 0)
            if post_id and 'forum.post' in book.env:
                post = book.env['forum.post'].sudo().browse(post_id).exists()
                if post:
                    book.x_discussion_url = '/namlah/komunitas/diskusi/post/%s' % post.id
                    continue
            book.x_discussion_url = False

    @api.constrains('x_published', 'x_file_pdf', 'x_file_epub')
    def _check_file_on_publish(self):
        for book in self:
            if book.x_published and not (book.x_file_pdf or book.x_file_epub):
                raise ValidationError(_('Buku "%s" tidak bisa diterbitkan tanpa file PDF/EPUB.', book.name))
            if book.x_file_pdf:
                data = binary_to_bytes(book.x_file_pdf)
                ok, reason = validate_pdf_bytes(data)
                if not ok:
                    raise ValidationError(_('Buku "%s": %s', book.name, reason))
            if book.x_file_epub:
                data = binary_to_bytes(book.x_file_epub)
                ok, reason = validate_epub_bytes(data)
                if not ok:
                    raise ValidationError(_('Buku "%s": %s', book.name, reason))

    def has_file(self, fmt):
        return bool(self.x_file_epub if fmt == 'epub' else self.x_file_pdf)

    def _compute_access_url(self):
        for book in self:
            book.access_url = f'/pustaka/buku/{book.id}' if book.id else '#'

    def _rating_domain(self):
        # Include only consumed/published ratings tied to this ebook.
        return super()._rating_domain()

    def pustaka_review_vals(self, limit=20):
        """Return recent public reviews for portal/API consumption."""
        self.ensure_one()
        Rating = self.env['rating.rating'].sudo()
        ratings = Rating.search([
            ('res_model', '=', self._name),
            ('res_id', '=', self.id),
            ('consumed', '=', True),
        ], order='write_date desc, id desc', limit=max(1, min(int(limit or 20), 100)))
        vals = []
        for r in ratings:
            partner = r.partner_id.sudo()
            vals.append({
                'id': r.id,
                'rating': float(r.rating or 0.0),
                'feedback': (r.feedback or '').strip(),
                'author': partner.name or 'Semut',
                'author_id': partner.id,
                'date': r.write_date or r.create_date,
                'publisher_comment': (getattr(r, 'publisher_comment', '') or '').strip(),
            })
        return vals

    # ------------------------------------------------------------------
    # P3: digital asset / entitlement / checkout bridge
    # ------------------------------------------------------------------
    def pustaka_is_free_checkout(self):
        self.ensure_one()
        mode = self.x_sale_mode or 'free'
        price = float(self.x_price or 0.0)
        return mode == 'free' or price <= 0.0

    def pustaka_requires_entitlement_for_download(self):
        self.ensure_one()
        return bool(self.x_is_digital_asset)

    def pustaka_active_entitlement(self, user=None):
        self.ensure_one()
        user = user or self.env.user
        if not user or user._is_public() or not user.id:
            return self.env['x_namlah.ebook.entitlement'].sudo().browse()
        return self.env['x_namlah.ebook.entitlement'].sudo().search([
            ('x_ebook_id', '=', self.id),
            ('x_user_id', '=', user.id),
            ('x_state', '=', 'active'),
            ('active', '=', True),
        ], limit=1, order='x_granted_at desc, id desc')

    def user_has_entitlement(self, user=None):
        self.ensure_one()
        user = user or self.env.user
        if not user:
            return False
        if user.has_group('base.group_user'):
            return True
        return bool(self.pustaka_active_entitlement(user))

    def pustaka_can_download(self, user=None):
        self.ensure_one()
        user = user or self.env.user
        if user and user.has_group('base.group_user'):
            return True
        if not self.pustaka_requires_entitlement_for_download():
            return True
        return self.user_has_entitlement(user)

    def _pustaka_create_receipt_move(self, user, entitlement):
        """Best-effort: create a zero-amount customer invoice if account.move is available.

        This keeps the module lightweight (no hard dependency on account module).
        Failures are logged and do not block entitlement creation.
        """
        self.ensure_one()
        if 'account.move' not in self.env:
            return None
        Move = self.env['account.move'].sudo()
        partner = user.partner_id.commercial_partner_id or user.partner_id
        if not partner:
            return None
        company = self.env.company
        journal = self.env['account.journal'].sudo().search([
            ('type', '=', 'sale'),
            ('company_id', 'in', [company.id, False]),
        ], limit=1, order='company_id desc, id asc')
        if not journal:
            return None
        currency = self.x_currency_id or company.currency_id
        line_name = f"Pustaka: {self.name}"
        move_vals = {
            'move_type': 'out_invoice',
            'partner_id': partner.id,
            'invoice_date': fields.Date.context_today(self),
            'date': fields.Date.context_today(self),
            'journal_id': journal.id,
            'currency_id': currency.id if currency else company.currency_id.id,
            'invoice_origin': entitlement.x_receipt_number or f'PUSTAKA-{self.id}',
            'ref': entitlement.x_receipt_number or f'PUSTAKA-{self.id}',
            'narration': f'Entitlement digital Pustaka untuk {self.name} (user {user.login}).',
            'invoice_line_ids': [(0, 0, {
                'name': line_name,
                'quantity': 1.0,
                'price_unit': 0.0,
            })],
        }
        try:
            move = Move.with_context(mail_create_nosubscribe=True).create(move_vals)
            # Best effort post; if accounting isn't configured, keep draft.
            try:
                move.action_post()
            except Exception:
                _logger.info('Invoice struk pustaka dibuat draft (belum bisa post): %s', move.id)
            return move
        except Exception:
            _logger.exception('Gagal membuat account.move untuk entitlement pustaka ebook=%s user=%s', self.id, user.id)
            return None

    def pustaka_grant_entitlement(self, user, source='free_checkout', note=''):
        """Create or reactivate entitlement for user. Idempotent for active entitlement."""
        self.ensure_one()
        user = user.sudo() if user and not user._is_public() else user
        if not user or user._is_public():
            return self.env['x_namlah.ebook.entitlement'].sudo().browse()
        Ent = self.env['x_namlah.ebook.entitlement'].sudo()
        ent = Ent.search([('x_ebook_id', '=', self.id), ('x_user_id', '=', user.id)], limit=1)
        if ent and ent.x_state == 'active' and ent.active:
            return ent
        vals = {
            'x_ebook_id': self.id,
            'x_user_id': user.id,
            'x_source': source,
            'x_state': 'active',
            'x_granted_at': fields.Datetime.now(),
            'x_amount': float(self.x_price or 0.0),
            'x_currency_id': (self.x_currency_id or self.env.company.currency_id).id,
            'x_note': note or '',
            'active': True,
        }
        if ent:
            ent.write(vals)
        else:
            ent = Ent.create(vals)
        if not ent.x_receipt_number:
            ent.write({'x_receipt_number': Ent._generate_receipt_number()})
        move = self._pustaka_create_receipt_move(user, ent)
        if move:
            ent.write({
                'x_invoice_name': move.name or move.ref or '',
                'x_invoice_id_int': move.id,
            })
        return ent

    # ------------------------------------------------------------------
    # P4: Forum / Discuss integration (soft dependency on website_forum)
    # ------------------------------------------------------------------
    def _pustaka_forum_available(self):
        self.ensure_one()
        return 'forum.post' in self.env and 'forum.forum' in self.env

    def pustaka_discussion_post(self):
        """Return linked forum.post or empty recordset/browse."""
        self.ensure_one()
        post_id = int(self.x_forum_post_id or 0)
        if not post_id or not self._pustaka_forum_available():
            return self.env['forum.post'].sudo().browse() if self._pustaka_forum_available() else None
        post = self.env['forum.post'].sudo().browse(post_id).exists()
        if not post or not post.active or post.state != 'active':
            return self.env['forum.post'].sudo().browse()
        return post

    def _pustaka_get_or_create_book_tag(self, forum_id):
        self.ensure_one()
        if 'forum.tag' not in self.env:
            return None
        Tag = self.env['forum.tag'].sudo()
        tag_name = f"Buku: {self.name[:60]}"
        tag = Tag.search([('name', '=', tag_name), ('forum_id', '=', forum_id)], limit=1)
        if not tag:
            try:
                tag = Tag.create({'name': tag_name, 'forum_id': forum_id})
            except Exception:
                _logger.warning('Gagal membuat forum.tag buku untuk ebook=%s', self.id, exc_info=True)
                return None
        return tag

    def pustaka_ensure_discussion_post(self, user=None):
        """Find or create a forum.post for this ebook. Defensive: returns (post, error)."""
        self.ensure_one()
        if not self._pustaka_forum_available():
            return None, 'forum_unavailable'
        try:
            from odoo.addons.namlah_api.controllers.forum_helpers import get_forum, get_koloni_tag
        except Exception:
            _logger.warning('forum_helpers tidak tersedia untuk ebook=%s', self.id, exc_info=True)
            return None, 'forum_unavailable'

        post = self.pustaka_discussion_post()
        if post:
            return post, None

        try:
            forum_id = get_forum(self.env)
        except Exception:
            _logger.warning('Gagal get_forum untuk ebook=%s', self.id, exc_info=True)
            return None, 'forum_unavailable'

        forum = self.env['forum.forum'].sudo().browse(forum_id).exists()
        if not forum:
            return None, 'forum_unavailable'

        tag_ids = []
        koloni = (self.x_koloni_code or '').strip()
        if koloni:
            try:
                tag_id = get_koloni_tag(self.env, koloni)
                if tag_id:
                    tag_ids.append(tag_id)
            except Exception:
                _logger.warning('Gagal get_koloni_tag untuk ebook=%s koloni=%s', self.id, koloni, exc_info=True)
        try:
            book_tag = self._pustaka_get_or_create_book_tag(forum_id)
            if book_tag and book_tag.id not in tag_ids:
                tag_ids.append(book_tag.id)
        except Exception:
            _logger.warning('Gagal tag buku untuk ebook=%s', self.id, exc_info=True)

        author = user.partner_id.name if user and not user._is_public() else 'Semut Namlah'
        content_lines = [
            f'<p>Diskusi komunitas untuk buku <strong>{self.name}</strong>.</p>',
        ]
        if self.x_author:
            content_lines.append(f'<p>Penulis: {self.x_author}</p>')
        if self.x_description:
            content_lines.append(f'<div>{self.x_description}</div>')
        content_lines.append(f'<p><a href="/pustaka/buku/{self.id}">Lihat detail buku di Pustaka</a></p>')

        vals = {
            'name': f"[Pustaka] {self.name[:180]}",
            'content': '\n'.join(content_lines),
            'forum_id': forum_id,
            'state': 'active',
            'tag_ids': [(6, 0, tag_ids)] if tag_ids else [(5, 0, 0)],
        }
        # Try to set author if possible (forum.post may support create_uid override via sudo with context not reliable;
        # keep simple: create as sudo, author shown as create_uid)
        try:
            post = self.env['forum.post'].sudo().create(vals)
        except Exception:
            _logger.exception('Gagal membuat forum.post diskusi untuk ebook=%s', self.id)
            return None, 'create_failed'

        self.sudo().write({'x_forum_post_id': post.id})
        return post, None

    def pustaka_discussion_info(self, limit=5):
        """Return discussion info dict for templates/API."""
        self.ensure_one()
        post_id = int(self.x_forum_post_id or 0)
        info = {
            'available': bool(self._pustaka_forum_available()),
            'postId': post_id or None,
            'url': '',
            'replyCount': 0,
            'recentReplies': [],
            'canCreate': bool(self._pustaka_forum_available()),
        }
        if not post_id or not self._pustaka_forum_available():
            return info
        post = self.env['forum.post'].sudo().browse(post_id).exists()
        if not post or not post.active or post.state != 'active':
            # stale link
            return info
        info['url'] = f'/namlah/komunitas/diskusi/post/{post.id}'
        try:
            replies = post.child_ids.filtered(lambda r: r.active and r.state == 'active').sorted(
                key=lambda r: r.create_date.timestamp() if r.create_date else 0, reverse=True,
            )
        except Exception:
            replies = self.env['forum.post'].sudo().browse()
        info['replyCount'] = len(replies)
        recent = []
        for r in replies[:max(0, min(int(limit or 5), 20))]:
            body = re.sub(r'<[^>]+>', ' ', str(r.content or ''))
            body = re.sub(r'\s+', ' ', body).strip()
            if len(body) > 280:
                body = body[:277].rstrip() + '...'
            recent.append({
                'id': r.id,
                'author': (r.create_uid.name or 'Anggota').split('(')[0].strip() if r.create_uid else 'Anggota',
                'body': body,
                'createdAt': r.create_date.strftime('%Y-%m-%d %H:%M:%S') if r.create_date else '',
            })
        info['recentReplies'] = recent
        return info

    def pustaka_library_links(self):
        """Build external library/catalog search links for this book.

        Links are search/catalog sources (not guaranteed availability). The
        mobile/web UI should label them clearly as availability checks.
        """
        self.ensure_one()
        isbn = re.sub(r'[^0-9Xx]', '', str(self.x_isbn or '')).upper()
        title = (self.name or '').strip()
        author = (self.x_author or '').strip()
        query = isbn or ' '.join(part for part in [title, author] if part).strip()
        title_query = ' '.join(part for part in [title, author] if part).strip() or title
        links = []

        if isbn:
            onesearch_url = f"https://onesearch.id/Search/Results?lookfor={quote_plus(isbn)}&type=ISN"
            onesearch_note = 'Cari berdasarkan ISBN di katalog Perpusnas OneSearch.'
        else:
            onesearch_url = f"https://onesearch.id/Search/Results?lookfor={quote_plus(title_query)}&type=AllFields"
            onesearch_note = 'Cari berdasarkan judul/penulis di katalog Perpusnas OneSearch.'
        links.append({
            'id': 'onesearch',
            'name': 'Perpusnas OneSearch',
            'url': onesearch_url,
            'type': 'catalog',
            'description': onesearch_note,
            'availability': 'search',
        })

        ipusnas_query = quote_plus(isbn or title_query)
        links.append({
            'id': 'ipusnas',
            'name': 'iPusnas',
            'url': f"https://ipusnas.id/?q={ipusnas_query}",
            'type': 'digital',
            'description': 'Cek koleksi digital/pinjam di iPusnas (aplikasi/web Perpusnas).',
            'availability': 'search',
        })

        gbooks_q = quote_plus(f"isbn:{isbn}" if isbn else title_query)
        links.append({
            'id': 'google_books',
            'name': 'Google Books',
            'url': f"https://www.google.com/search?tbm=bks&q={gbooks_q}",
            'type': 'catalog',
            'description': 'Lihat metadata/pratinjau buku di Google Books.',
            'availability': 'search',
        })

        if isbn:
            openlibrary_url = f"https://openlibrary.org/isbn/{quote_plus(isbn)}"
        else:
            openlibrary_url = f"https://openlibrary.org/search?q={quote_plus(title_query)}"
        links.append({
            'id': 'open_library',
            'name': 'Open Library',
            'url': openlibrary_url,
            'type': 'catalog',
            'description': 'Cek katalog dan edisi di Open Library.',
            'availability': 'search',
        })

        worldcat_q = quote_plus(isbn or title_query)
        links.append({
            'id': 'worldcat',
            'name': 'WorldCat',
            'url': f"https://search.worldcat.org/search?q={worldcat_q}",
            'type': 'catalog',
            'description': 'Cek ketersediaan di katalog perpustakaan dunia (WorldCat).',
            'availability': 'search',
        })

        return {
            'query': query,
            'isbn': isbn,
            'title': title,
            'author': author,
            'notes': (self.x_library_notes or '').strip(),
            'items': links,
        }
