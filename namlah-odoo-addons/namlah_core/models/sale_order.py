from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    # --- Scope koloni ---
    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_lokal_wilayah_code = fields.Char(string='Namlah Wilayah Code')
    x_namlah_source_app = fields.Char(string='Namlah Source App')
    x_namlah_template_code = fields.Char(string='Namlah Template Code')
    x_namlah_plan_code = fields.Char(string='Namlah Plan Code')

    # --- Actor Semut-ID ---
    x_namlah_semut_id = fields.Char(string='Namlah Semut-ID', index=True)
    x_namlah_role_code = fields.Char(string='Namlah Role Code')
    x_namlah_actor_partner_id = fields.Many2one('res.partner', string='Namlah Actor Partner')
    x_namlah_mobile_status = fields.Char(string='Namlah Mobile Status', default='draft')
    x_namlah_proof_status = fields.Char(string='Namlah Proof Status', default='none')

    # --- Relasi project / task / outlet / kasir ---
    x_namlah_project_id = fields.Many2one('project.project', string='Namlah Project')
    x_namlah_task_id = fields.Many2one('project.task', string='Namlah Task')
    x_namlah_outlet_code = fields.Char(string='Namlah Outlet Code')
    x_namlah_cashier_partner_id = fields.Many2one('res.partner', string='Namlah Cashier Partner')
