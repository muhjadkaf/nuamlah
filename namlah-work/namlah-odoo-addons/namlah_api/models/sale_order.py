"""sale.order — isi koloni otomatis + activity Namlah.

Field ``x_namlah_koloni_code`` sudah didefinisikan di ``namlah_core``. Modul ini
hanya memastikan field itu tidak kosong (sumber: partner → project/task →
membership Semut-ID → user → parameter default) dan membuat mail.activity saat
order dibuat/dikonfirmasi.
"""
import logging

from odoo import api, models

from .activity import SKIP_CONTEXT, notify_sale_order

_logger = logging.getLogger(__name__)

DEFAULT_KOLONI_PARAM = 'namlah.default_koloni'
DEFAULT_KOLONI = 'koloni_localpilot'


def _value(vals, record, key):
    """Kembalikan id (bukan recordset) dari vals atau record untuk browse()."""
    value = vals.get(key) if key in vals else False
    if not value and record is not None and record:
        value = record[key]
    if not value:
        return False
    return getattr(value, 'id', value)


def _resolve_koloni(env, vals, record=None):
    """Kembalikan kode koloni dari banyak sumber; '' bila tidak ada."""
    explicit = (vals.get('x_namlah_koloni_code') or '').strip()
    if explicit:
        return explicit

    for key in ('partner_id', 'partner_invoice_id', 'partner_shipping_id'):
        partner = env['res.partner'].sudo().browse(_value(vals, record, key)).exists()
        if partner:
            code = (partner.x_namlah_koloni_code or '').strip()
            if code:
                return code

    for key, model in (('x_namlah_project_id', 'project.project'),
                       ('x_namlah_task_id', 'project.task')):
        linked = env[model].sudo().browse(_value(vals, record, key)).exists()
        if linked:
            code = (linked.x_namlah_koloni_code or '').strip()
            if code:
                return code

    semut = (vals.get('x_namlah_semut_id') or '').strip()
    if not semut and record is not None and record:
        semut = (record.x_namlah_semut_id or '').strip()
    if semut:
        membership = env['x_namlah.membership'].sudo().search([
            ('x_semut_id', '=', semut),
            ('x_status', '=', 'active'),
            ('x_koloni_code', '!=', False),
        ], limit=1, order='id desc')
        if membership and (membership.x_koloni_code or '').strip():
            return membership.x_koloni_code.strip()

    actor = env['res.partner'].sudo().browse(
        _value(vals, record, 'x_namlah_actor_partner_id')).exists()
    if actor:
        code = (actor.x_namlah_koloni_code or '').strip()
        if code:
            return code

    user_partner = env.user.partner_id
    code = (user_partner.x_namlah_koloni_code or '').strip() if user_partner else ''
    if code:
        return code

    param = env['ir.config_parameter'].sudo().get_str(
        DEFAULT_KOLONI_PARAM, DEFAULT_KOLONI)
    return (param or DEFAULT_KOLONI).strip() or DEFAULT_KOLONI


class SaleOrderNamlah(models.Model):
    _inherit = 'sale.order'

    # ------------------------------------------------------------ lifecycle
    @api.model_create_multi
    def create(self, vals_list):
        prepared = []
        for raw in vals_list:
            vals = dict(raw or {})
            if not (vals.get('x_namlah_koloni_code') or '').strip():
                code = _resolve_koloni(self.env, vals)
                if code:
                    vals['x_namlah_koloni_code'] = code
            prepared.append(vals)
        orders = super().create(prepared)
        if not self.env.context.get(SKIP_CONTEXT):
            for order in orders:
                try:
                    notify_sale_order(order, 'new')
                except Exception:
                    _logger.warning('Activity order baru gagal untuk %s', order.id, exc_info=True)
        return orders

    def write(self, vals):
        vals = dict(vals or {})
        if 'x_namlah_koloni_code' in vals and not (vals['x_namlah_koloni_code'] or '').strip():
            resolved = _resolve_koloni(self.env, vals, record=self[:1])
            if resolved:
                vals['x_namlah_koloni_code'] = resolved
        before = {row.id: row.state for row in self} if 'state' in vals else {}
        result = super().write(vals)
        if not self.env.context.get(SKIP_CONTEXT) and 'state' in vals:
            for order in self:
                if before.get(order.id) != order.state and order.state in ('sale', 'done'):
                    try:
                        notify_sale_order(order, 'confirmed')
                    except Exception:
                        _logger.warning('Activity orderconfirmed gagal untuk %s', order.id,
                                        exc_info=True)
        return result

    # ------------------------------------------------------------- backfill
    @api.model
    def _namlah_backfill_koloni_code(self):
        """Isi koloni kosong pada SO lama. Dipanggil migrasi & bisa dijalankan ulang."""
        rows = self.sudo().search([
            '|', ('x_namlah_koloni_code', '=', False), ('x_namlah_koloni_code', '=', ''),
        ])
        filled = 0
        for order in rows:
            code = _resolve_koloni(self.env, {}, record=order)
            if code:
                order.with_context(**{SKIP_CONTEXT: True}).write({
                    'x_namlah_koloni_code': code,
                })
                filled += 1
        _logger.info('Backfill koloni sale.order: %d dari %d order terisi', filled, len(rows))
        return filled
