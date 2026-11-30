import logging
import uuid

from odoo import fields, models

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    # --- Scope koloni ---
    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_lokal_wilayah_code = fields.Char(string='Namlah Wilayah Code')
    x_namlah_source_app = fields.Char(string='Namlah Source App')
    x_namlah_template_code = fields.Char(string='Namlah Template Code')
    x_namlah_plan_code = fields.Char(string='Namlah Plan Code')

    # --- Actor Semut-ID ---
    x_namlah_semut_id = fields.Char(string='Namlah Semut-ID', index=True)
    x_namlah_role_code = fields.Char(string='Namlah Role Code')
    x_namlah_actor_partner_id = fields.Many2one('res.partner', string='Namlah Actor Partner')
    x_namlah_mobile_status = fields.Char(string='Namlah Mobile Status', default='draft')
    x_namlah_proof_status = fields.Char(string='Namlah Proof Status', default='none')

    # --- Relasi project / task / outlet / kasir ---
    x_namlah_project_id = fields.Many2one('project.project', string='Namlah Project')
    x_namlah_task_id = fields.Many2one('project.task', string='Namlah Task')
    x_namlah_outlet_code = fields.Char(string='Namlah Outlet Code')
    x_namlah_cashier_partner_id = fields.Many2one('res.partner', string='Namlah Cashier Partner')

    _NAMLAH_AUDIT_FIELDS = (
        'state', 'partner_id', 'user_id', 'amount_total',
        'x_namlah_mobile_status', 'x_namlah_proof_status',
        'x_namlah_koloni_code', 'x_namlah_template_code',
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
                        'x_type': 'sale.order.audit.write',
                        'x_waktu': fields.Datetime.now(),
                        'x_asal': 'namlah_core',
                        'x_aktor': self.env.user.login or str(self.env.uid),
                        'x_koloni': (rec.x_namlah_koloni_code or 'GLOBAL').strip() or 'GLOBAL',
                        'x_kunci_idempoten': f'sale.order.audit.write:{rec.id}:{event_id}',
                        'x_payload': {'order_id': rec.id, 'order_name': rec.name, 'changes': changes},
                    })
                except Exception:
                    _logger.exception('sale.order audit write failed for %s', rec.id)
        return res
