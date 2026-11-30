from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    x_namlah_semut_id = fields.Char(string='Namlah Semut-ID', index=True)
    x_namlah_active_koloni_code = fields.Char(string='Namlah Active Koloni Code')
    x_namlah_koloni_ids = fields.Many2many(
        'res.partner',
        'res_users_x_namlah_koloni_rel',
        'user_id',
        'partner_id',
        string='Namlah Koloni',
    )
    x_namlah_pin_hash = fields.Char(string='Namlah PIN Hash')
    x_namlah_is_assignable = fields.Boolean(
        string='Namlah Is Assignable (bisa di-assign dari backend)',
        default=False,
    )
