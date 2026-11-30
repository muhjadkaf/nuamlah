from odoo import fields, models


class XNamlahMegaCatalogPick(models.Model):
    _name = 'x_namlah.mega.catalog.pick'
    _description = 'Namlah Mega Catalog Pick — kurasi Mega atas katalog koloni'
    _order = 'id desc'
    # ADR-002 §7.5 transitional: mirror satu company pembukuan, BUKAN pembeda
    # koloni (koloni = hr.department + x_namlah_koloni_code + membership aktif).
    # Sunset: 2026-12-31.
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_name = fields.Char(string='Nama', default='Mega Pick')
    x_product_id = fields.Many2one('product.product', string='Product', index=True, ondelete='set null')
    x_source_koloni_code = fields.Char(string='Koloni Sumber', index=True)
    x_source_submission_id = fields.Many2one(
        'x_namlah.product.submission',
        string='Submission Sumber',
        index=True,
        ondelete='cascade',
    )
    x_active = fields.Boolean(string='Aktif di Kurasi Mega', default=True)
    x_picked_by_partner_id = fields.Many2one('res.partner', string='Dikurasi oleh', ondelete='set null')
