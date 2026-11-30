"""Pengecualian gate akademi yang disetujui guru atau administrator."""
from odoo import fields, models


class AkademiGateWaiver(models.Model):
    _name = 'akademi.gate.waiver'
    _description = 'Waiver Gate Akademi'
    _order = 'id desc'

    user_id = fields.Many2one(
        'res.users', string='Peserta', required=True, index=True, ondelete='cascade')
    course_id = fields.Many2one(
        'slide.channel', string='Course', required=True, index=True, ondelete='cascade')
    reason = fields.Selection(
        [('ARCHIVED_PREREQUISITE', 'Prasyarat Terarsip'), ('MANUAL', 'Manual')],
        string='Alasan', required=True, default='MANUAL', index=True)
    approver_id = fields.Many2one(
        'res.users', string='Penyetuju', required=True, index=True, ondelete='restrict')
    active = fields.Boolean(string='Aktif', default=True, index=True)
    note = fields.Text(string='Catatan')
