from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class XNamlahEbook(models.Model):
    _name = 'x_namlah.ebook'
    _description = 'Namlah Pustaka — Ebook'
    _order = 'x_published desc, name'
    _rec_name = 'name'

    LANGUAGES = [('id', 'Indonesia'), ('ar', 'Arab'), ('en', 'Inggris'), ('jv', 'Jawa'), ('su', 'Sunda')]
    ACCESS = [
        ('public', 'Publik (tanpa login)'),
        ('member', 'Anggota Semut (login)'),
    ]

    name = fields.Char(string='Judul', required=True, index=True)
    x_author = fields.Char(string='Penulis')
    x_publisher = fields.Char(string='Penerbit')
    x_year = fields.Integer(string='Tahun Terbit')
    x_isbn = fields.Char(string='ISBN')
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
    x_published = fields.Boolean(string='Terbit', default=False, index=True)
    x_file_pdf = fields.Binary(string='File PDF', attachment=True)
    x_file_pdf_name = fields.Char(string='Nama File PDF')
    x_file_epub = fields.Binary(string='File EPUB', attachment=True)
    x_file_epub_name = fields.Char(string='Nama File EPUB')
    x_page_count = fields.Integer(string='Jumlah Halaman')
    x_read_count = fields.Integer(string='Dibaca (kali)', readonly=True, default=0)
    active = fields.Boolean(string='Aktif', default=True)

    x_progress_ids = fields.One2many('x_namlah.ebook.progress', 'x_ebook_id', string='Progres Baca')

    @api.constrains('x_published', 'x_file_pdf', 'x_file_epub')
    def _check_file_on_publish(self):
        for book in self:
            if book.x_published and not (book.x_file_pdf or book.x_file_epub):
                raise ValidationError(_('Buku "%s" tidak bisa diterbitkan tanpa file PDF/EPUB.', book.name))

    def has_file(self, fmt):
        return bool(self.x_file_epub if fmt == 'epub' else self.x_file_pdf)
