from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    x_lokalmart_kind = fields.Selection(
        selection=[
            ('institute', 'Namlah Institute (root)'),
            ('pt', 'PT / Pusat'),
            ('wilayah', 'Wilayah'),
            # ADR-002 §11.1 transitional: nilai lama dipertahankan hanya untuk
            # kompatibilitas DB; koloni yang benar adalah hr.department.
            # Sunset: setelah migrasi live selesai, hapus pilihan ini.
            ('koloni', 'Koloni (legacy — ADR-002 §7.5 transitional)'),
        ],
        string='LokalMart Kind',
        required=True,
        default='wilayah',
        help='Peran company LokalMart. ADR-002 §11.1: koloni = hr.department, '
             'bukan company; pilihan "koloni" hanya legacy (ADR-002 §7.5 transitional).',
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
