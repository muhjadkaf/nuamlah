from odoo import api, fields, models


class XNamlahQrCategory(models.Model):
    _name = 'x_namlah.qr.category'
    _description = 'Namlah QR — Kategori (dikelola Admin Institute di web app)'
    _order = 'sequence, name, id'

    name = fields.Char(string='Nama Kategori', required=True)
    sequence = fields.Integer(string='Urutan', default=10)
    description = fields.Char(string='Keterangan')
    x_color = fields.Char(string='Warna (hex)', default='#1F7A4D')
    qr_count = fields.Integer(string='Jumlah QR', compute='_compute_qr_count')

    _name_unique = models.Constraint(
        'unique(name)',
        'Nama kategori QR harus unik.',
    )

    @api.depends('name')
    def _compute_qr_count(self):
        for rec in self:
            rec.qr_count = self.env['x_namlah.qr'].search_count([('x_category_id', '=', rec.id)])
