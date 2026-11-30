from odoo import api, fields, models

# Context bersama dengan namlah_hr/models/res_partner.py: menandai write yang
# memanggil balik model lain supaya tidak ada loop create/write.
_SYNC_CONTEXT_KEY = 'namlah_skip_employee_partner_sync'
_MIRROR_FIELDS = ('x_namlah_semut_id', 'x_namlah_role_code', 'x_namlah_koloni_code')


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    # Identitas Semut kanonik (field lama dipertahankan).
    x_namlah_semut_id = fields.Char(string='Namlah Semut-ID', index=True)
    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_namlah_role_code = fields.Char(string='Namlah Role Code')

    # ADR-002 D2/D3: employee = anggota Semut; membership = activation gate.
    x_membership_id = fields.Many2one(
        'x_namlah.membership', string='Namlah Membership', index=True,
        ondelete='set null')
    x_role_valid_until = fields.Date(string='Role Valid Until')

    @api.model_create_multi
    def create(self, vals_list):
        employees = super().create(vals_list)
        if self.env.context.get(_SYNC_CONTEXT_KEY):
            return employees
        for employee, vals in zip(employees, vals_list):
            partner = employee.partner_id
            if not partner:
                continue
            sync_vals = {}
            if partner.x_namlah_employee_id != employee:
                sync_vals['x_namlah_employee_id'] = employee.id
            for field in _MIRROR_FIELDS:
                if field in vals and partner[field] != vals[field]:
                    sync_vals[field] = vals[field]
            if sync_vals:
                partner.with_context(**{_SYNC_CONTEXT_KEY: True}).sudo().write(sync_vals)
        return employees

    def write(self, vals):
        # Simpan partner lama sebelum super() bila relasi dipindah.
        previous = {}
        if 'partner_id' in vals and not self.env.context.get(_SYNC_CONTEXT_KEY):
            previous = {emp.id: emp.partner_id for emp in self}
        result = super().write(vals)
        if self.env.context.get(_SYNC_CONTEXT_KEY):
            return result
        for employee in self:
            partner = employee.partner_id
            if 'partner_id' in vals:
                old_partner = previous.get(employee.id)
                if (old_partner and old_partner != partner
                        and old_partner.x_namlah_employee_id == employee):
                    old_partner.with_context(
                        **{_SYNC_CONTEXT_KEY: True}).sudo().write(
                            {'x_namlah_employee_id': False})
            if not partner:
                continue
            sync_vals = {}
            if ('partner_id' in vals
                    and partner.x_namlah_employee_id != employee):
                sync_vals['x_namlah_employee_id'] = employee.id
            for field in _MIRROR_FIELDS:
                if field in vals and partner[field] != employee[field]:
                    sync_vals[field] = employee[field]
            if sync_vals:
                partner.with_context(**{_SYNC_CONTEXT_KEY: True}).sudo().write(sync_vals)
        return result
