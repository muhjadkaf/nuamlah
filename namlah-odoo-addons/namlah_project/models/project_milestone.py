from odoo import fields, models


class ProjectMilestone(models.Model):
    _inherit = 'project.milestone'

    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_lokal_wilayah_code = fields.Char(string='Namlah Wilayah Code')
    x_namlah_source_app = fields.Char(string='Namlah Source App')
    x_namlah_template_code = fields.Char(string='Namlah Template Code')
    x_namlah_plan_code = fields.Char(string='Namlah Plan Code')
