from odoo import api, fields, models


class XNamlahEbookProgress(models.Model):
    _name = 'x_namlah.ebook.progress'
    _description = 'Namlah Pustaka — Progres Baca'
    _order = 'x_updated desc'
    _rec_name = 'x_ebook_id'

    x_ebook_id = fields.Many2one(
        'x_namlah.ebook', string='Ebook', required=True, ondelete='cascade', index=True,
    )
    x_user_id = fields.Many2one(
        'res.users', string='User', required=True, ondelete='cascade', index=True,
    )
    x_percent = fields.Float(string='Progres (%)', default=0.0)
    x_page = fields.Integer(string='Halaman', default=0)
    x_updated = fields.Datetime(string='Diperbarui', default=fields.Datetime.now, index=True)

    _sql_constraints = [
        ('ebook_user_unique', 'unique(x_ebook_id, x_user_id)', 'Satu progres per user per ebook.'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            rec.x_percent = min(100.0, max(0.0, rec.x_percent))
        return records

    def write(self, vals):
        if 'x_percent' in vals:
            vals['x_percent'] = min(100.0, max(0.0, float(vals['x_percent'])))
        if 'x_percent' in vals or 'x_page' in vals:
            vals['x_updated'] = fields.Datetime.now()
        return super().write(vals)
