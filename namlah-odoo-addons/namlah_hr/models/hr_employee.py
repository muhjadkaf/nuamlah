from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# Context bersama dengan namlah_hr/models/res_partner.py: menandai write yang
# memanggil balik model lain supaya tidak ada loop create/write.
_SYNC_CONTEXT_KEY = 'namlah_skip_employee_partner_sync'
_MIRROR_FIELDS = ('x_namlah_semut_id', 'x_namlah_role_code', 'x_namlah_koloni_code')


def _namlah_membership_is_active(env, value):
    """ADR-002 D3: hanya membership aktif yang boleh mengangkat role mirror."""
    if not value:
        return False
    membership_id = value.id if hasattr(value, 'id') else value
    try:
        membership_id = int(membership_id)
    except (TypeError, ValueError):
        return False
    if not membership_id:
        return False
    row = env['x_namlah.membership'].sudo().browse(membership_id).exists()
    if not row or str(getattr(row, 'x_status', False) or '').lower() != 'active':
        return False
    return getattr(row, 'x_active', True) is not False


def _namlah_safe_role_vals(env, vals, employee=None):
    """Role selain 'member' ditolak sampai membership aktif tertaut."""
    if 'x_namlah_role_code' not in vals:
        return vals
    role = str(vals.get('x_namlah_role_code') or '').strip().lower()
    if not role or role == 'member':
        return vals
    membership = vals.get('x_membership_id')
    if not membership and employee is not None:
        membership = employee.x_membership_id
    if _namlah_membership_is_active(env, membership):
        return vals
    safe = dict(vals)
    safe['x_namlah_role_code'] = 'member'
    return safe


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    # Identitas Semut kanonik (field lama dipertahankan).
    x_namlah_semut_id = fields.Char(string='Namlah Semut-ID', index=True)
    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_namlah_role_code = fields.Char(string='Namlah Role Code')

    # ADR-002 D2/D3: employee = anggota Semut; membership = activation gate.
    x_membership_id = fields.Many2one(
        'x_namlah.membership', string='Namlah Membership', index=True,
        ondelete='set null', domain=[('x_status', '=', 'active')])
    x_role_valid_until = fields.Date(string='Role Valid Until')

    @api.constrains('x_membership_id')
    def _check_namlah_membership_active(self):
        """D3: domain UI saja tidak cukup — blokir tautan membership non-aktif.

        Constraint ini berlaku juga untuk `create()`/`write()` dari modul lain
        (sudo tidak mengecualikan constraint). Role istimewa tetap disanitasi
        oleh `_namlah_safe_role_vals()` sebelum record disimpan.
        """
        for employee in self:
            membership = employee.x_membership_id
            if not membership:
                continue
            if not _namlah_membership_is_active(employee.env, membership):
                raise ValidationError(_(
                    'Employee hanya dapat menautkan membership aktif '
                    '(status active dan x_active tidak False).'))

    @api.model_create_multi
    def create(self, vals_list):
        # D3: employee baru tidak boleh lahir dengan role istimewa sebelum
        # membership aktif. Role yang diminta tetap tersimpan di membership.
        vals_list = [_namlah_safe_role_vals(self.env, vals) for vals in vals_list]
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
        role_requested = 'x_namlah_role_code' in vals and str(
            vals.get('x_namlah_role_code') or '').strip().lower() not in ('', 'member')
        if role_requested:
            result = True
            for employee in self:
                safe_vals = _namlah_safe_role_vals(self.env, vals, employee)
                result = super(HrEmployee, employee).write(safe_vals) and result
        else:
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
