from odoo import fields, models


class HrDepartment(models.Model):
    _inherit = 'hr.department'

    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)

    # ADR-002 D2/D4/D5: department = unit koloni (bukan res.company).
    x_namlah_status = fields.Selection(
        [('draft', 'Draft'), ('active', 'Active'), ('archived', 'Archived')],
        string='Namlah Status', default='draft', required=True, index=True)
    x_namlah_analytic_account_id = fields.Many2one(
        'account.analytic.account', string='Namlah Analytic Account',
        index=True, ondelete='set null',
        help='Satu analytic account per koloni (satu ledger, Y-1 hybrid).')
    # Bukan hierarki company Odoo — hanya penanda induk koloni bila diperlukan.
    x_namlah_parent_department_id = fields.Many2one(
        'hr.department', string='Namlah Parent Department', index=True,
        ondelete='set null')
