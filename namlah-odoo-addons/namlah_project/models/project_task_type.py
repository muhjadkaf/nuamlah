from odoo import fields, models


class ProjectTaskType(models.Model):
    _inherit = 'project.task.type'

    x_namlah_sop_article_id = fields.Integer(string='Namlah SOP Article ID')
    x_namlah_sop_step_code = fields.Char(string='Namlah SOP Step Code')
    x_namlah_required_proof = fields.Char(string='Namlah Required Proof')
    x_namlah_checklist_json = fields.Text(string='Namlah Checklist JSON')
    x_namlah_mobile_hint = fields.Char(string='Namlah Mobile Hint')
