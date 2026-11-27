from odoo import api, fields, models

SERIAL_PREFIX = 'NAM-'


class XNamlahQrUnit(models.Model):
    _name = 'x_namlah.qr.unit'
    _description = 'Namlah QR Trace — Serial per Unit Produk'
    _order = 'id desc'
    _rec_name = 'x_serial'

    _serial_unique = models.Constraint('unique(x_serial)', 'Serial harus unik.')

    x_serial = fields.Char(string='Serial', required=True, index=True)
    batch_id = fields.Many2one('x_namlah.qr.batch', string='Batch',
                               ondelete='restrict', required=True, index=True)
    x_seq = fields.Integer(string='No. Urut', default=0, index=True)
    x_carton_id = fields.Many2one('x_namlah.qr.carton', string='Kardus/Koli',
                                  ondelete='set null', index=True)
    x_owner_kind = fields.Selection(
        [('partner', 'Mitra/PT'), ('koloni', 'Koloni/Namlah'), ('konsumen', 'Konsumen')],
        string='Jenis Pemilik', default='partner', required=True)
    x_owner_partner_id = fields.Many2one('res.partner', string='Pemilik (Mitra/PT)',
                                         ondelete='set null')
    x_owner_company_id = fields.Many2one('res.company', string='Pemilik (Koloni/Namlah)',
                                         ondelete='set null')
    x_owner_name = fields.Char(string='Pemilik (ringkas)', compute='_compute_owner_name',
                               store=True)
    x_status = fields.Selection(
        [('in_stock', 'Di stok'), ('in_transit', 'Dalam perjalanan'),
         ('on_display', 'Di etalase'), ('sold', 'Terjual'), ('expired', 'Kadaluarsa'),
         ('disposed', 'Dibuang'), ('returned', 'Retur')],
        string='Status', default='in_stock', required=True, index=True)
    x_location_name = fields.Char(string='Lokasi Terakhir')
    x_last_scan_at = fields.Datetime(string='Scan Terakhir', readonly=True)
    x_last_scan_by_id = fields.Many2one('res.partner', string='Scan Oleh', ondelete='set null')
    x_so_id = fields.Many2one('sale.order', string='SO/Dokumen', ondelete='set null')
    x_sold_at = fields.Datetime(string='Terjual Pada', readonly=True)

    @api.depends('x_owner_kind', 'x_owner_partner_id', 'x_owner_company_id')
    def _compute_owner_name(self):
        for rec in self:
            if rec.x_owner_kind == 'partner':
                rec.x_owner_name = rec.x_owner_partner_id.name or 'Mitra ?'
            elif rec.x_owner_kind == 'koloni':
                rec.x_owner_name = rec.x_owner_company_id.name or 'Koloni ?'
            else:
                rec.x_owner_name = 'Konsumen'

    def owner_label(self):
        self.ensure_one()
        return self.x_owner_name or ('Konsumen' if self.x_owner_kind == 'konsumen' else '-')

    def effective_expiry(self):
        """Tanggal kadaluarsa efektif (dari batch)."""
        self.ensure_one()
        return self.batch_id.x_expiry_date

    def days_to_expiry(self):
        self.ensure_one()
        expiry = self.effective_expiry()
        if not expiry:
            return None
        today = fields.Date.today()
        return (expiry - today).days
