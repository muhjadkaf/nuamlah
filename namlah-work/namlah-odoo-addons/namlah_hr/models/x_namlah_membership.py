"""ADR-002: relasi HR ditambahkan di sini agar namlah_core tidak depend HR."""

from odoo import fields, models


class XNamlahMembershipHr(models.Model):
    _inherit = 'x_namlah.membership'

    # Sumber data anggota (D2) dan koloni hasil pendaftaran (D5).
    x_employee_id = fields.Many2one(
        'hr.employee', string='Semut Employee', index=True, ondelete='set null')
    x_department_id = fields.Many2one(
        'hr.department', string='Koloni Department', index=True, ondelete='set null')
