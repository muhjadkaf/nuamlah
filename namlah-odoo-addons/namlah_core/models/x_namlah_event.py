from odoo import _, api, fields, models


class XNamlahEvent(models.Model):
    _name = 'x_namlah.event'
    _description = 'Namlah Event Log - append-only'
    _order = 'id desc'
    # ADR-002 §7.5 transitional: mirror satu company pembukuan, BUKAN pembeda
    # koloni (koloni = hr.department + x_namlah_koloni_code + membership aktif).
    # Sunset: 2026-12-31.
    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_event_id = fields.Char(string='Event ID', required=True, index=True)
    x_type = fields.Char(string='Event Type', required=True, index=True)
    x_waktu = fields.Datetime(string='Waktu', default=fields.Datetime.now, required=True, index=True)
    x_asal = fields.Char(string='Source', default='lokal.or.id', required=True)
    x_aktor = fields.Char(string='Actor (Semut-ID)', required=True, index=True)
    x_koloni = fields.Char(string='Koloni Code', required=True, index=True)
    x_kunci_idempoten = fields.Char(string='Idempotency Key', required=True, index=True)
    x_payload = fields.Json(string='Payload', required=True)
    x_consumed_at = fields.Datetime(string='Consumed At', index=True)
    x_task_id = fields.Many2one('project.task', string='Misi', ondelete='set null', index=True)
    x_sale_order_id = fields.Many2one('sale.order', string='Order', ondelete='set null', index=True)

    _x_event_id_unique = models.Constraint(
        'unique(x_event_id)',
        'Event ID must be unique.',
    )
    _x_idempoten_unique = models.Constraint(
        'unique(x_aktor, x_kunci_idempoten)',
        'Idempotency key must be unique per actor.',
    )

    def _sync_outbox(self):
        """Process pending events (outbox consumer). Returns number consumed."""
        events = self.search([('x_consumed_at', '=', False)], limit=50, order='x_waktu asc')
        consumed = 0
        for ev in events:
            try:
                # Trigger side-effects (WA/Telegram notifications)
                # For now: just mark as consumed; actual dispatch happens in namlah_whatsapp cron
                pass
                ev.x_consumed_at = fields.Datetime.now()
                consumed += 1
            except Exception:
                pass
        if consumed:
            self._cr.commit()
        return consumed
