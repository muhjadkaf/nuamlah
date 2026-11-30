import logging
import uuid
from datetime import date as _date

from odoo import _, api, fields, models

_logger = logging.getLogger(__name__)

# ADR-002 D3: state turunan tanggal. `due` = akan kedaluwarsa dalam 30 hari.
_RENEWAL_DUE_DAYS = 30


def renewal_state_for(valid_until, today=None):
    """Hitung `x_renewal_state` dari tanggal berlaku (murni, tanpa DB).

    Dipakai migration dan bisa dipakai cron harian agar aturan `valid|due|expired`
    tidak diduplikasi. Tanggal boleh `date` atau string ISO ``YYYY-MM-DD``.
    """
    if not valid_until:
        return 'valid'
    if isinstance(valid_until, str):
        try:
            valid_until = _date.fromisoformat(valid_until[:10])
        except ValueError:
            return 'valid'
    if not isinstance(valid_until, _date):
        return 'valid'
    today = today or _date.today()
    if isinstance(today, str):
        today = _date.fromisoformat(today[:10])
    days_left = (valid_until - today).days
    if days_left < 0:
        return 'expired'
    if days_left <= _RENEWAL_DUE_DAYS:
        return 'due'
    return 'valid'


class XNamlahMembership(models.Model):
    _name = 'x_namlah.membership'
    _description = 'Namlah Membership — keanggotaan Semut-ID per koloni'
    _order = 'id desc'
    # ADR-002 §7.5 transitional: mirror satu company pembukuan, BUKAN pembeda
    # koloni (koloni = hr.department + x_namlah_koloni_code + membership aktif).
    # Sunset: 2026-12-31.
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_name = fields.Char(string='Membership', compute='_compute_x_name', store=True)
    x_partner_id = fields.Many2one('res.partner', string='Semut Partner', index=True, ondelete='set null')
    x_user_id = fields.Many2one('res.users', string='Portal User', index=True, ondelete='set null')
    x_koloni_partner_id = fields.Many2one('res.partner', string='Koloni Partner', index=True, ondelete='set null')
    x_koloni_code = fields.Char(string='Koloni Code', index=True)
    x_semut_id = fields.Char(string='Semut-ID', index=True)
    x_role_code = fields.Selection(
        [
            ('member', 'Member'),
            ('surveyor', 'Surveyor'),
            ('driver', 'Driver/Ojek Lokal'),
            ('kurir', 'Kurir'),
            ('kasir', 'Kasir'),
            ('umkm', 'UMKM'),
            ('koperasi', 'Koperasi'),
            ('admin', 'Admin'),
            ('ratu', 'Ratu Semut'),
            # --- Moda transportasi ---
            ('ojek', 'Ojek'),
            ('becak', 'Becak'),
            ('taxi', 'Taxi'),
            ('angkot', 'Angkot'),
            ('buskota', 'Bus Kota'),
            ('kereta', 'Kereta'),
            ('shuttle', 'Shuttle'),
            ('antarkota', 'Bus Antar Kota'),
        ],
        string='Role',
        default='member',
        required=True,
    )
    x_status = fields.Selection(
        [
            ('pending', 'Pending'),
            ('active', 'Active'),
            ('rejected', 'Rejected'),
            ('blocked', 'Blocked'),
        ],
        string='Status',
        default='pending',
        required=True,
        index=True,
    )
    x_joined_at = fields.Date(string='Joined At', default=fields.Date.today)
    x_left_at = fields.Date(string='Left At')
    x_active = fields.Boolean(string='Active', default=True)

    # ── ADR-002 D3: activation gate + reminder (field lama tetap dipertahankan) ──
    x_kind = fields.Selection(
        [('semut', 'Semut'), ('koloni', 'Koloni')],
        string='Membership Kind', default='semut', required=True, index=True,
        help='Pendaftaran anggota (semut) atau unit koloni baru.',
    )
    x_fee_mode = fields.Selection(
        [('free', 'Free'), ('paid', 'Paid')],
        string='Fee Mode', default='free', required=True,
        help='Diisi dari template saat pendaftaran; paid ditagih di satu ledger.',
    )
    # Monetary butuh currency_field eksplisit — pola yang sama seperti x_namlah.subscription.
    x_currency_id = fields.Many2one(
        'res.currency', string='Fee Currency',
        default=lambda self: self.env.company.currency_id.id)
    x_fee_product_id = fields.Many2one(
        'product.product', string='Fee Product', index=True, ondelete='set null')
    x_fee_amount = fields.Monetary(
        string='Fee Amount', currency_field='x_currency_id')
    x_course_required = fields.Boolean(string='Course Required', default=False)
    x_course_code = fields.Char(string='Course Code', index=True)
    x_course_completed = fields.Boolean(
        string='Course Completed', default=False,
        help='Hasil course_completed(), bukan input manual.')
    x_approval_mode = fields.Selection(
        [
            ('none', 'None'),
            ('ratu', 'Ratu'),
            ('admin', 'Admin Namlah'),
            ('ratu_or_admin', 'Ratu atau Admin'),
        ],
        string='Approval Mode', default='none', required=True,
        help='Koloni baru memakai admin.',
    )
    x_approved_by_id = fields.Many2one(
        'res.users', string='Approved By', index=True, ondelete='set null')
    x_approved_at = fields.Datetime(string='Approved At')
    x_decision_note = fields.Text(string='Decision Note')
    x_valid_until = fields.Date(string='Valid Until', index=True)
    x_renewal_state = fields.Selection(
        [('valid', 'Valid'), ('due', 'Due'), ('expired', 'Expired')],
        string='Renewal State', default='valid', required=True, index=True,
        help='Dihitung dari x_valid_until: expired bila lewat, due bila <= 30 hari.',
    )
    x_next_reminder_at = fields.Datetime(string='Next Reminder At')
    x_last_reminder_at = fields.Datetime(string='Last Reminder At')
    x_reminder_count = fields.Integer(string='Reminder Count', default=0)
    x_semut_id_confirmed_at = fields.Datetime(string='Semut-ID Confirmed At')
    x_role_id_confirmed_at = fields.Datetime(string='Role-ID Confirmed At')

    _NAMLAH_AUDIT_FIELDS = (
        'x_status', 'x_role_code', 'x_koloni_code', 'x_valid_until',
        'x_renewal_state', 'x_approved_by_id', 'x_active', 'x_partner_id',
    )

    @staticmethod
    def _namlah_audit_val(v):
        if hasattr(v, 'ids'):
            return v.ids
        if hasattr(v, 'id'):
            return v.id
        return v

    def write(self, vals):
        tracked = [f for f in self._NAMLAH_AUDIT_FIELDS if f in vals and f in self._fields]
        old = {}
        if tracked:
            for rec in self:
                old[rec.id] = {f: self._namlah_audit_val(rec[f]) for f in tracked}
        res = super().write(vals)
        Event = self.env.get('x_namlah.event')
        if tracked and Event is not None:
            for rec in self:
                before = old.get(rec.id, {})
                after = {f: self._namlah_audit_val(rec[f]) for f in tracked}
                changes = {f: {'before': before.get(f), 'after': after.get(f)}
                           for f in tracked if before.get(f) != after.get(f)}
                if not changes:
                    continue
                try:
                    event_id = f'evt-{uuid.uuid4().hex[:16]}'
                    Event.sudo().create({
                        'x_event_id': event_id,
                        'x_type': 'membership.audit.write',
                        'x_waktu': fields.Datetime.now(),
                        'x_asal': 'namlah_core',
                        'x_aktor': self.env.user.login or str(self.env.uid),
                        'x_koloni': (rec.x_koloni_code or 'GLOBAL').strip() or 'GLOBAL',
                        'x_kunci_idempoten': f'membership.audit.write:{rec.id}:{event_id}',
                        'x_payload': {'membership_id': rec.id, 'member_name': rec.x_name, 'changes': changes},
                    })
                except Exception:
                    _logger.exception('membership audit write failed for %s', rec.id)
        return res
    @api.depends('x_role_code', 'x_semut_id', 'x_koloni_code')
    def _compute_x_name(self):
        for rec in self:
            parts = [p for p in [rec.x_semut_id, rec.x_koloni_code, rec.x_role_code] if p]
            rec.x_name = ' · '.join(parts) or _('Membership #%s') % rec.id
