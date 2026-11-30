from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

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

    @api.constrains('x_namlah_employee_id', *_MIRROR_FIELDS)
    def _namlah_check_employee_mirror(self):
        """ADR-002 D2/D11.2: employee adalah kanonik, partner hanya mirror.

        Edit langsung field mirror di partner ditolak supaya tidak ada dua
        sumber kebenaran. Penulisan dari dual-write memakai context khusus
        dan dengan demikian lolos dari constraint ini.
        """
        if self.env.context.get(_SYNC_CONTEXT_KEY):
            return
        for partner in self:
            employee = partner.x_namlah_employee_id
            if not employee:
                continue
            for field in _MIRROR_FIELDS:
                if (partner[field] or '') != (employee[field] or ''):
                    raise ValidationError(_(
                        '%s di partner harus mengikuti hr.employee (sumber kanonik).'
                    ) % field)

    @api.model_create_multi
    def create(self, vals_list):
        skip = self.env.context.get(_SYNC_CONTEXT_KEY)
        has_link = not skip and any(
            vals.get('x_namlah_employee_id') for vals in vals_list)
        if has_link:
            # Saat employee ditautkan, mirror selalu diambil dari employee —
            # nilai mirror yang dikirim klien sengaja diabaikan. Constraint
            # ditunda sampai dual-write selesai (context skip di super).
            normalized = []
            for vals in vals_list:
                vals = dict(vals)
                if vals.get('x_namlah_employee_id'):
                    for field in _MIRROR_FIELDS:
                        vals.pop(field, None)
                normalized.append(vals)
            vals_list = normalized
        if has_link:
            partners = super().with_context(**{_SYNC_CONTEXT_KEY: True}).create(vals_list)
        else:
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
        vals = dict(vals)
        skip = self.env.context.get(_SYNC_CONTEXT_KEY)
        has_link = not skip and vals.get('x_namlah_employee_id')
        if has_link:
            for field in _MIRROR_FIELDS:
                vals.pop(field, None)
        result = (super().with_context(**{_SYNC_CONTEXT_KEY: True}).write(vals)
                  if has_link else super().write(vals))
        if self.env.context.get(_SYNC_CONTEXT_KEY):
            return result
        if 'x_namlah_employee_id' in vals:
            for partner in self:
                employee = partner.x_namlah_employee_id
                if employee:
                    partner._namlah_sync_from_employee(employee)
        return result
