from odoo import api, fields, models

from .hr_employee import _MIRROR_FIELDS, _SYNC_CONTEXT_KEY


class ResPartnerNamlahHr(models.Model):
    """Relasi partner ↔ employee ADR-002 §11.2.

    `hr.employee` adalah sumber kanonik Semut-ID/role/koloni; tiga field mirror
    di `res.partner` (didefinisikan di `namlah_core`) dijaga tetap sinkron.
    """

    _inherit = 'res.partner'

    x_namlah_employee_id = fields.Many2one(
        'hr.employee', string='Namlah Employee', index=True,
        ondelete='set null')

    @api.model
    def _namlah_employee_mirror_vals(self, employee):
        """Nilai mirror dari employee kanonik ke partner."""
        if not employee:
            return {}
        return {field: employee[field] for field in _MIRROR_FIELDS}

    def _namlah_sync_from_employee(self, employee):
        """Dual-write: employee.partner_id → partner + mirror field identitas."""
        self.ensure_one()
        if not employee:
            return
        old_partner = employee.partner_id
        if (old_partner and old_partner != self
                and old_partner.x_namlah_employee_id == employee):
            # Lepas pointer lama supaya tidak ada dua partner yang mengklaim
            # employee yang sama (field kustom aman dikosongkan).
            old_partner.with_context(**{_SYNC_CONTEXT_KEY: True}).sudo().write(
                {'x_namlah_employee_id': False})
        if old_partner != self:
            employee.with_context(**{_SYNC_CONTEXT_KEY: True}).sudo().write(
                {'partner_id': self.id})
        mirror = self._namlah_employee_mirror_vals(employee)
        if mirror:
            self.with_context(**{_SYNC_CONTEXT_KEY: True}).sudo().write(mirror)

    @api.model_create_multi
    def create(self, vals_list):
        partners = super().create(vals_list)
        if self.env.context.get(_SYNC_CONTEXT_KEY):
            return partners
        for partner, vals in zip(partners, vals_list):
            employee_id = vals.get('x_namlah_employee_id')
            if employee_id:
                employee = self.env['hr.employee'].sudo().browse(employee_id).exists()
                partner._namlah_sync_from_employee(employee)
        return partners

    def write(self, vals):
        result = super().write(vals)
        if self.env.context.get(_SYNC_CONTEXT_KEY):
            return result
        if 'x_namlah_employee_id' in vals:
            for partner in self:
                employee = partner.x_namlah_employee_id
                if employee:
                    partner._namlah_sync_from_employee(employee)
        return result
