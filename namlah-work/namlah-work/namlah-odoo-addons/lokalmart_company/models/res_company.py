from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    x_lokalmart_kind = fields.Selection(
        selection=[
            ('institute', 'Namlah Institute (root)'),
            ('pt', 'PT / Pusat'),
            ('wilayah', 'Wilayah'),
            ('koloni', 'Koloni'),
        ],
        string='LokalMart Kind',
        required=True,
        default='wilayah',
        help='Peran company dalam pohon LokalMart. Terisi otomatis oleh lokalmart_company.',
    )
    x_lokalmart_level = fields.Integer(
        string='Level Wilayah (1-4)',
        default=0,
        help='1 = parent (PT LKB), 2 = provinsi, 3 = kab/kota, 4 = kecamatan. 0 untuk kind bukan wilayah/pt.',
    )
    x_lokal_wilayah_code = fields.Char(
        string='Kode Wilayah',
        help='Kode wilayah administratif (rename dari x_namlah_wilayah_code).',
    )
