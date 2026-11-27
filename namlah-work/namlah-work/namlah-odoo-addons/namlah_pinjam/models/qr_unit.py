from odoo import fields, models


class XNamlahQrUnit(models.Model):
    _inherit = 'x_namlah.qr.unit'

    x_status = fields.Selection(
        selection_add=[
            ('dipinjam', 'Dipinjam'),
            ('gratis', 'Gratis diberikan'),
            ('hilang', 'Hilang / Rusak'),
        ],
        ondelete={
            'dipinjam': 'set default',
            'gratis': 'set default',
            'hilang': 'set default',
        },
    )
    x_last_pinjam_id = fields.Many2one(
        'x_namlah.pinjam',
        string='Transaksi Pinjam Terakhir',
        ondelete='set null',
        index=True,
    )
