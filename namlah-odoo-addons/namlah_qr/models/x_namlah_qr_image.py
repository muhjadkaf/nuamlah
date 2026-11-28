from odoo import fields, models


class XNamlahQrImage(models.Model):
    _name = 'x_namlah.qr.image'
    _description = 'Namlah QR — Foto Galeri Landing'
    _order = 'x_sequence, id'

    x_qr_id = fields.Many2one('x_namlah.qr', string='QR', required=True,
                              ondelete='cascade', index=True)
    x_image = fields.Binary(string='Foto')
    x_caption = fields.Char(string='Keterangan')
    x_sequence = fields.Integer(string='Urutan', default=10)
    x_is_cover = fields.Boolean(string='Jadi Sampul', default=False)
