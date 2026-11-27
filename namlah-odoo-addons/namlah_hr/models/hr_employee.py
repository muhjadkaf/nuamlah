from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    x_namlah_semut_id = fields.Char(string='Namlah Semut-ID', index=True)
    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_namlah_role_code = fields.Char(string='Namlah Role Code')
