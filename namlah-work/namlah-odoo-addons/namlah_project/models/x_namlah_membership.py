"""ADR-002: relasi template ditambahkan di sini agar core tidak circular dependency."""

from odoo import fields, models


class XNamlahMembershipProject(models.Model):
    _inherit = 'x_namlah.membership'

    x_template_id = fields.Many2one(
        'x_namlah.work.template', string='Activation Template', index=True,
        ondelete='set null',
        help='Template yang menentukan fee/course/approval/masa berlaku.')
