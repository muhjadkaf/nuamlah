from odoo import fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    x_namlah_price_kind = fields.Selection(
        selection=[('siang', 'Siang'), ('malam', 'Malam')],
        string='Namlah Price Kind',
        readonly=True,
        help='Jenis harga saat baris dibuat (siang = toko buka/markup, malam = default). '
             'Dikunci server-side saat order dibuat; tidak dihitung ulang setelah konfirmasi.',
    )

    def _prepare_invoice_line(self, **kwargs):
        vals = super()._prepare_invoice_line(**kwargs)
        vals['x_namlah_price_kind'] = self.x_namlah_price_kind
        return vals
