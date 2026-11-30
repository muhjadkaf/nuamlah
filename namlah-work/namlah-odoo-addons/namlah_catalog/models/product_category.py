from odoo import api, fields, models


class ProductCategory(models.Model):
    _inherit = 'product.category'

    x_namlah_status = fields.Selection(
        [('pending', 'Menunggu Persetujuan'), ('approved', 'Disetujui')],
        string='Status Namlah',
        default='approved',
        required=True,
        index=True,
        help='Kategori yang diusulkan ratu koloni berstatus pending hingga Institute menyetujui.',
    )
    x_namlah_koloni_code = fields.Char(string='Usulan Koloni Code', index=True)
    x_namlah_proposed_by_partner_id = fields.Many2one(
        'res.partner', string='Diajukan oleh (Partner)', ondelete='set null')

    def action_approve_category(self):
        """Institute/backend: setujui kategori usulan ratu koloni."""
        for categ in self:
            categ.write({'x_namlah_status': 'approved'})
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Kategori',
                'message': 'Kategori disetujui.',
                'type': 'success',
                'sticky': False,
            },
        }
