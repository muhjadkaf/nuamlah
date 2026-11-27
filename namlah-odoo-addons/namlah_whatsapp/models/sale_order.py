from odoo import fields, models

from ..services.whatsapp_sender import send_whatsapp

_STATE_LABELS = {
    'sent': 'penawaran terkirim',
    'sale': 'dikonfirmasi',
    'done': 'selesai',
    'cancel': 'dibatalkan',
}
_NOTIFY_STATES = tuple(_STATE_LABELS)


def _format_idr(amount):
    return f"Rp {amount:,.0f}".replace(',', '.')


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def write(self, vals):
        old_states = {}
        if 'state' in vals:
            old_states = {o.id: o.state for o in self}
        res = super().write(vals)
        new_state = vals.get('state')
        if new_state:
            for order in self:
                old = old_states.get(order.id)
                if old != new_state and new_state in _NOTIFY_STATES:
                    order._namlah_wa_notify_state(new_state)
        return res

    # ─────────────────────────────────────────────
    # Pesan
    # ─────────────────────────────────────────────

    def _namlah_wa_order_text(self, state=None, manual=False):
        self.ensure_one()
        state = state or self.state
        partner = self.partner_id
        sapaan = (getattr(partner, 'x_namlah_nama_sapaan', False) or partner.name or 'Kakak').strip()

        lines = []
        for line in self.order_line:
            if line.display_type in ('line_section', 'line_note'):
                continue
            disc = f" (diskon {line.discount:.0f}%)" if line.discount else ''
            lines.append(f'- {line.product_uom_qty:g}x {line.product_id.name}{disc}')
            if len(lines) >= 8:
                break
        remaining = len(self.order_line.filtered(lambda l: l.display_type not in ('line_section', 'line_note'))) - len(lines)
        if remaining > 0:
            lines.append(f'... +{remaining} item lainnya')

        chunks = []
        if state in ('draft', 'sent'):
            chunks.append(f'Halo {sapaan}, berikut rincian penawaran *{self.name}* dari Namlah Lokalmart:')
        else:
            label = _STATE_LABELS.get(state, state)
            chunks.append(f'Halo {sapaan}, pesanan *{self.name}* {label}.')
        if lines:
            chunks.append('\n'.join(lines))
        chunks.append(f'Total: *{_format_idr(self.amount_total)}*')
        if state in ('draft', 'sent'):
            chunks.append('Balas WA ini atau datang ke kasir untuk memproses pesanan.')
        elif state == 'sale':
            chunks.append('Terima kasih! Pesanan sedang kami proses.')
        if self.x_namlah_koloni_code:
            chunks.append(f'Koloni: {self.x_namlah_koloni_code}')
        if manual:
            chunks.append('(pesan dikirim manual dari Odoo)')
        return '\n\n'.join(chunks)

    def _namlah_wa_notify_state(self, new_state):
        self.ensure_one()
        if not self.partner_id:
            return
        body = self._namlah_wa_order_text(new_state)
        send_whatsapp(
            self.env, [self.partner_id], body,
            res_model='sale.order', res_id=self.id,
            koloni_code=self.x_namlah_koloni_code,
        )

    def action_send_whatsapp(self):
        """Tombol 'Kirim WA' di form sale.order — berbagi promo quotation / update status."""
        logs = self.env['x_namlah.whatsapp.message']
        for order in self:
            body = order._namlah_wa_order_text(manual=True)
            logs += send_whatsapp(
                self.env, [order.partner_id], body,
                res_model='sale.order', res_id=order.id,
                koloni_code=order.x_namlah_koloni_code,
            )
        sent = len(logs.filtered(lambda m: m.state == 'sent'))
        failed = len(logs.filtered(lambda m: m.state == 'failed'))
        skipped = len(logs) - sent - failed
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'WhatsApp',
                'message': f'{sent} terkirim · {skipped} dilewati · {failed} gagal (lihat Menu Namlah Koloni ▸ WhatsApp Log).',
                'type': 'danger' if failed else 'success',
                'sticky': False,
            },
        }
