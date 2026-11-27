from odoo import _, api, fields, models


class XNamlahProductSubmission(models.Model):
    _name = 'x_namlah.product.submission'
    _description = 'Namlah Product Submission — antrean produk menunggu validasi Ratu'
    _order = 'id desc'
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_name = fields.Char(string='Nama Produk', required=True, default='Produk Baru')
    x_barcode = fields.Char(string='Barcode')
    x_sku = fields.Char(string='SKU', index=True)
    x_category = fields.Char(string='Kategori (teks lama)')
    x_category_id = fields.Many2one(
        'product.category', string='Kategori', index=True, ondelete='set null',
        help='Dipilih dari tree kategori Odoo. Field teks x_category disinkronkan otomatis.',
    )
    x_price = fields.Float(string='Harga')
    x_uom = fields.Char(string='UOM', default='Unit')
    x_notes = fields.Text(string='Catatan')
    x_image_1920 = fields.Binary(string='Foto', attachment=True)

    x_product_id = fields.Many2one('product.product', string='Product', index=True, ondelete='set null')
    x_store_partner_id = fields.Many2one('res.partner', string='Toko (Partner)', index=True, ondelete='set null')
    x_koloni_code = fields.Char(string='Koloni Code', index=True)
    x_kind = fields.Selection(
        [('survey', 'Survey'), ('umkm', 'UMKM'), ('koloni', 'Koloni'), ('usedgoods', 'Barang Bekas'), ('jastip', 'Jastip')],
        string='Kind',
        default='survey',
        required=True,
    )
    x_status = fields.Selection(
        [('pending', 'Pending'), ('published', 'Published'), ('rejected', 'Rejected')],
        string='Status',
        default='pending',
        required=True,
        index=True,
    )
    x_rejection_reason = fields.Char(string='Alasan Ditolak')
    x_sell_on_lokalmart = fields.Boolean(string='Jual di Lokalmart', default=True)
    # "Koin" barang bekas: satu field untuk menyatakan nasib barang.
    x_tawaran = fields.Selection(
        [('jual', 'Dijual'), ('gratis', 'Diberi Gratis'), ('pinjam', 'Dipinjamkan')],
        string='Tawaran Barang', default='jual', required=True, index=True,
        help='Barang bekas: dijual (sale.order), gratis (milik penerima), atau dipinjamkan (wajib kembali).',
    )
    x_pinjam_deposit = fields.Float(
        string='Jaminan / Biaya Pinjam (Rp)', default=0.0,
        help='Nilai jaminan/biaya bila Tawaran Barang = Dipinjamkan. 0 berarti tanpa biaya.',
    )
    x_pinjam_due_date = fields.Date(
        string='Batas Waktu Kembali', index=True,
        help='Tanggal jatuh tempo pinjaman. Kosongkan untuk memakai lama pinjam default (namlah.pinjam.max_days).',
    )

    x_submitted_by_partner_id = fields.Many2one('res.partner', string='Diajukan oleh', ondelete='set null')
    x_reviewed_by_partner_id = fields.Many2one('res.partner', string='Ditinjau oleh (Ratu)', ondelete='set null',
        default=lambda self: self.env.user.partner_id.id)

    # ---------- sinkronisasi kategori teks <-> kategori Odoo ----------
    @api.onchange('x_category_id')
    def _onchange_x_category_id(self):
        self.x_category = self.x_category_id.complete_name if self.x_category_id else False

    @staticmethod
    def _complete_name(category):
        return category.complete_name if category else False

    @api.model
    def _category_id_from_text(self, text):
        """Reverse-match 'A / B / C' (complete_name) -> product.category id."""
        text = (text or '').strip()
        if not text:
            return False
        categories = self.env['product.category'].search([])
        for cat in categories:
            if (cat.complete_name or cat.name or '').strip() == text:
                return cat.id
        # fallback: sesuaikan separator '>' yang dipakai skrip import lama
        alt = ' / '.join(part.strip() for part in text.split('>') if part.strip())
        for cat in categories:
            if (cat.complete_name or '').strip() == alt:
                return cat.id
        return False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('x_category_id') and not vals.get('x_category'):
                vals['x_category'] = self._complete_name(
                    self.env['product.category'].browse(vals['x_category_id']))
            elif vals.get('x_category') and not vals.get('x_category_id'):
                vals['x_category_id'] = self._category_id_from_text(vals['x_category']) or False
        return super().create(vals_list)

    def write(self, vals):
        vals = dict(vals)
        if vals.get('x_category_id'):
            vals['x_category'] = self._complete_name(
                self.env['product.category'].browse(vals['x_category_id']))
        elif 'x_category_id' in vals and not vals['x_category_id']:
            vals['x_category'] = False
        elif vals.get('x_category') and 'x_category_id' not in vals:
            match = self._category_id_from_text(vals['x_category'])
            if match:
                vals['x_category_id'] = match
        return super().write(vals)
