from odoo import fields, models


class HrDepartment(models.Model):
    _inherit = 'hr.department'

    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
