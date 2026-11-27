from odoo import api, fields, models


class ProductPricelist(models.Model):
    _inherit = 'product.pricelist'

    x_lokalmart_company_id = fields.Many2one(
        'res.company',
        string='Company (LokalMart)',
        index=True,
        ondelete='cascade',
        help='Company (branch) pemilik pricelist. Kosong = default PT LKB yang dipakai semua cabang.',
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
