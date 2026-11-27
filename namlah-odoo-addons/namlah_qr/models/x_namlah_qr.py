import re
import secrets

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# Alfabet tanpa karakter yang gampang tertukar (0/O, 1/l/I) —
# aman untuk diketik ulang manual kalau stiker rusak.
_CODE_ALPHABET = 'abcdefghjkmnpqrstuvwxyz23456789'


def _generate_code(length=10):
    return ''.join(secrets.choice(_CODE_ALPHABET) for _ in range(length))


def _identity_code(semut_id):
    """Kode URL stabil untuk kartu identitas.

    URL tetap opaque (tidak mengandung spasi/tanda baca) agar lolos
    `_CODE_RE` di landing, tapi turunan Semut-ID sehingga satu Semut
    selalu punya satu URL kartu yang sama.
    """
    cleaned = re.sub(r'[^a-z0-9]', '', str(semut_id or '').lower())
    return cleaned[:32] if len(cleaned) >= 6 else ''


class XNamlahQr(models.Model):
    _name = 'x_namlah.qr'
    _description = 'Namlah QR Code — stiker QR Unik produk/aktivitas Namlah'
    _order = 'id desc'

    _code_unique = models.Constraint(
        'unique(x_code)',
        'Kode QR harus unik.',
    )

    x_name = fields.Char(string='Nama (label default)', required=True, index=True)
    x_code = fields.Char(string='Kode Unik', required=True, readonly=True, index=True,
                         default=lambda self: _generate_code(10),
                         help='Bagian unik dari URL publik: /q/<kode>')
    x_category_id = fields.Many2one('x_namlah.qr.category', string='Kategori',
                                    ondelete='set null', index=True)
    x_kind = fields.Selection(
        [('product', 'Produk'), ('activity', 'Aktivitas'), ('custom', 'Kustom'),
         ('identity', 'Kartu Identitas Semut')],
        string='Jenis', default='product', required=True, index=True,
    )
    x_product_id = fields.Many2one('product.template', string='Produk Terkait',
                                   ondelete='set null')
    x_task_id = fields.Many2one('project.task', string='Aktivitas Terkait',
                                ondelete='set null')

    # Kartu identitas: satu QR statis per Semut/partner.
    x_partner_id = fields.Many2one('res.partner', string='Pemilik Kartu',
                                   ondelete='set null', index=True)
    x_semut_id = fields.Char(string='Semut-ID Pemilik', index=True,
                             help='Diisi otomatis untuk QR jenis Kartu Identitas.')

    # Konten landing page publik (/q/<kode>)
    x_title = fields.Char(string='Judul Landing',
                          help='Contoh: nama produk atau nama aktivitas di bawah QR. Kosong = pakai nama produk/aktivitas terkait.')
    x_body = fields.Text(string='Deskripsi Landing')
    x_cta_label = fields.Char(string='Teks Tombol (opsional)')
    x_cta_url = fields.Char(string='URL Tombol (opsional)',
                            help='Harus diawali http:// atau https://')
    x_image = fields.Binary(string='Gambar Landing')

    x_status = fields.Selection(
        [('draft', 'Draft'), ('active', 'Aktif'), ('revoked', 'Dicabut')],
        string='Status', default='active', required=True, index=True,
    )
    x_scan_count = fields.Integer(string='Jumlah Scan', readonly=True, default=0)
    x_last_scan = fields.Datetime(string='Scan Terakhir', readonly=True)

    @api.constrains('x_cta_url')
    def _check_cta_url(self):
        for rec in self:
            url = (rec.x_cta_url or '').strip()
            if url and not (url.startswith('http://') or url.startswith('https://')):
                raise ValidationError(_('URL tombol harus diawali http:// atau https://'))

    _rec_name = 'x_name'

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('x_kind') == 'identity':
                partner = self.env['res.partner'].sudo().browse(
                    vals.get('x_partner_id')).exists()
                if not partner:
                    raise ValidationError(
                        _('Kartu identitas wajib terikat ke partner/semut.'))
                semut_id = (vals.get('x_semut_id') or partner.x_namlah_semut_id or '').strip()
                if not semut_id:
                    raise ValidationError(_('Partner belum memiliki Semut-ID.'))
                vals['x_semut_id'] = semut_id
                vals.setdefault('x_name', f'Kartu {semut_id}')
                vals.setdefault('x_title', 'Kartu Anggota Namlah')
                candidate = _identity_code(semut_id)
                if candidate and not self.search_count([('x_code', '=', candidate)]):
                    vals['x_code'] = candidate
            code = (vals.get('x_code') or '').strip().lower()
            if not code:
                vals['x_code'] = self._unique_code()
            elif self.search_count([('x_code', '=', code)]):
                raise ValidationError(_('Kode QR "%s" sudah dipakai.') % code)
            else:
                vals['x_code'] = code
        return super().create(vals_list)

    @api.model
    def _ensure_identity_qr(self, partner):
        """Satu QR identitas permanen per partner (dibuat otomatis bila belum ada)."""
        model = self.sudo()
        rec = model.search([
            ('x_kind', '=', 'identity'),
            ('x_partner_id', '=', partner.id),
        ], limit=1)
        if rec:
            return rec
        semut_id = (partner.x_namlah_semut_id or '').strip()
        if not semut_id:
            return model.browse()
        return model.create({
            'x_name': f'Kartu {semut_id}',
            'x_kind': 'identity',
            'x_title': 'Kartu Anggota Namlah',
            'x_status': 'active',
            'x_partner_id': partner.id,
            'x_semut_id': semut_id,
        })

    def _unique_code(self):
        for _attempt in range(20):
            code = _generate_code(10)
            if not self.search_count([('x_code', '=', code)]):
                return code
        # Sangat tidak mungkin; fallback lebih panjang.
        return _generate_code(16)

    def _landing_title(self):
        self.ensure_one()
        return (self.x_title or '').strip() \
            or (self.x_product_id.name if self.x_product_id else '') \
            or (self.x_task_id.name if self.x_task_id else '') \
            or self.x_name
