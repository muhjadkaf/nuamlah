from odoo import api, fields, models


class LokalMartPromo(models.Model):
    _name = 'lokalmart.promo'
    _description = 'Promo / program LokalMart (banner beranda customer portal)'
    _order = 'sequence asc, id desc'

    name = fields.Char(string='Judul', required=True)
    subtitle = fields.Text(string='Subjudul / deskripsi singkat')
    image = fields.Binary(string='Gambar', attachment=True)
    cta_label = fields.Char(string='Label tombol', default='Belanja sekarang')
    cta_url = fields.Char(string='Tujuan (internal route / URL)', help='Mis. /lokalmart/jastip, /lokalmart/katalog, atau https://mart.lokal.or.id/...')
    sequence = fields.Integer(string='Urutan', default=10)
    date_from = fields.Datetime(string='Tayang mulai')
    date_to = fields.Datetime(string='Tayang sampai')
    active = fields.Boolean(string='Aktif', default=True)

    @api.model_create_multi
    def create(self, vals_list):
        # jaga gambar tetap rasio wajar; biarkan Odoo menyimpan seperti adanya
        return super().create(vals_list)
