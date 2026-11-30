import logging
import uuid

from odoo import fields, models

_logger = logging.getLogger(__name__)


class XNamlahKoloniLink(models.Model):
    _name = 'x_namlah.koloni.link'
    _description = 'Namlah Koloni Link — keterkaitan/approval antar koloni'
    _order = 'id desc'
    # ADR-002 §7.5 transitional: mirror satu company pembukuan, BUKAN pembeda
    # koloni (koloni = hr.department + x_namlah_koloni_code + membership aktif).
    # Sunset: 2026-12-31.
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_name = fields.Char(string='Nama', default='Koloni Link')
    x_from_koloni_code = fields.Char(string='Dari Koloni Code', index=True)
    x_from_koloni_partner_id = fields.Many2one('res.partner', string='Dari Koloni (Partner)', ondelete='set null')
    x_from_partner_id = fields.Many2one('res.partner', string='Pengusul (Partner)', ondelete='set null')
    x_from_semut_id = fields.Char(string='Semut-ID Pengusul')
    x_to_koloni_code = fields.Char(string='Ke Koloni Code', index=True)
    x_to_koloni_partner_id = fields.Many2one('res.partner', string='Ke Koloni (Partner)', ondelete='set null')
    x_to_partner_id = fields.Many2one('res.partner', string='Lawan (Partner)', ondelete='set null')
    x_to_semut_id = fields.Char(string='Semut-ID Lawan')
    x_message = fields.Text(string='Pesan')
    x_status = fields.Selection(
        [('proposed', 'Proposed'), ('approved', 'Approved'), ('rejected', 'Rejected')],
        string='Status',
        default='proposed',
        required=True,
        index=True,
    )
    x_rejection_reason = fields.Char(string='Alasan Ditolak')
    x_reviewed_by_partner_id = fields.Many2one('res.partner', string='Ditinjau oleh (Ratu)', ondelete='set null')

    _NAMLAH_AUDIT_FIELDS = (
        'x_status', 'x_from_koloni_code', 'x_to_koloni_code',
        'x_from_partner_id', 'x_to_partner_id', 'x_reviewed_by_partner_id', 'x_rejection_reason',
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
                        'x_type': 'koloni_link.audit.write',
                        'x_waktu': fields.Datetime.now(),
                        'x_asal': 'namlah_core',
                        'x_aktor': self.env.user.login or str(self.env.uid),
                        'x_koloni': (rec.x_from_koloni_code or 'GLOBAL').strip() or 'GLOBAL',
                        'x_kunci_idempoten': f'koloni_link.audit.write:{rec.id}:{event_id}',
                        'x_payload': {'link_id': rec.id, 'changes': changes},
                    })
                except Exception:
                    _logger.exception('koloni_link audit write failed for %s', rec.id)
        return res
