from odoo import api, fields, models


class ProductPricelist(models.Model):
    _inherit = 'product.pricelist'

    # ADR-002 §7.5 transitional mirror: company adalah satu ledger Yayasan,
    # BUKAN koloni. Dipertahankan untuk kompatibilitas data lama saja.
    # Sunset: setelah backfill `x_lokalmart_koloni_code` selesai di DB live.
    x_lokalmart_company_id = fields.Many2one(
        'res.company',
        string='Company (LokalMart, legacy mirror)',
        index=True,
        ondelete='cascade',
        help='ADR-002 §7.5 transitional: mirror pembukuan satu company; '
             'bukan scope koloni. Scope koloni = x_lokalmart_koloni_code '
             '(hr.department). Kosong = pricelist default global.',
    )
    # ADR-002 §11.1: koloni = hr.department; kode ini diisi dari department
    # (bukan dari company per koloni). Kosong = default yang dipakai semua koloni.
    x_lokalmart_koloni_code = fields.Char(
        string='Koloni Code (ADR-002)', index=True,
        help='Kode koloni kanonik (hr.department.x_namlah_koloni_code). '
             'Kosong = pricelist default PT LKB untuk semua koloni.',
    )
    x_lokalmart_pricelist_kind = fields.Selection(
        [('siang', 'LokalMart Siang (markup)'),
         ('malam', 'LokalMart Malam (default)'),
         ('custom', 'Kustom cabang/koloni')],
        string='Kind (LokalMart)',
        default='custom',
        help='Jenis pricelist: siang = markup otomatis PT LKB (digunakan PIC branch sebagai default), malam = default, custom = editan PIC cabang.',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('x_lokalmart_company_id'):
                vals['x_lokalmart_company_id'] = False
        return super().create(vals_list)
