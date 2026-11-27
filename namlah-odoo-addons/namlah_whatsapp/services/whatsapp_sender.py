"""Sender bersama: dipanggil dari sale.order / project.task / tombol manual.

Alur: resolve nomor -> hormati send_mode (all|opt_in) -> kirim via client ->
tulis record log x_namlah.whatsapp.message -> catat catatan chatter di dokumen sumber.
Tidak pernah raise exception ke caller (notifikasi tidak boleh menggagalkan transaksi).
"""

import logging

from .whatsapp_client import WhatsAppCloudClient, normalize_wa_phone

_logger = logging.getLogger(__name__)


def _wa_phone_of(partner):
    # Odoo 20: res.partner tidak punya field 'mobile' — hanya 'phone'.
    for attr in ('x_namlah_wa_phone', 'phone'):
        value = getattr(partner, attr, False)
        digits = ''.join(ch for ch in str(value or '') if ch.isdigit())
        if digits:
            return value
    return False


def send_whatsapp(env, partners, body, res_model=None, res_id=None, koloni_code=None):
    """Kirim `body` ke tiap partner. Return list record log yang dibuat."""
    logs = env['x_namlah.whatsapp.message']
    client = WhatsAppCloudClient(env)
    partner_model = env['res.partner']

    for partner in partners:
        partner = partner_model.browse(partner.id if hasattr(partner, 'id') else partner)
        if not partner.exists():
            continue

        title = (body.strip().splitlines() or ['WhatsApp'])[0][:120]
        log_vals = {
            'name': title,
            'partner_id': partner.id,
            'koloni_code': koloni_code or getattr(partner, 'x_namlah_koloni_code', False) or False,
            'body': body,
            'res_model': res_model or False,
            'res_id': res_id or 0,
            'sent_by_user_id': env.user.id,
        }

        phone = _wa_phone_of(partner)
        if phone:
            phone = normalize_wa_phone(phone)
        # Mode 'opt_in': hanya partner dengan centang opt-in yang dihubungi.
        if client.send_mode == 'opt_in' and not partner.x_namlah_wa_opt_in:
            log_vals.update(state='skipped', error='opt_out', phone=phone or '')
            logs += env['x_namlah.whatsapp.message'].create(log_vals)
            continue

        if not phone:
            log_vals.update(state='skipped', error='no_phone', phone='')
            logs += env['x_namlah.whatsapp.message'].create(log_vals)
            continue

        result = client.send(phone, body)
        log_vals.update(
            state=result.get('state', 'failed'),
            error=result.get('error') or '',
            message_id=result.get('message_id') or '',
            phone=phone,
        )
        logs += env['x_namlah.whatsapp.message'].create(log_vals)

    # Catatan chatter di dokumen sumber (best-effort; hanya model mail.thread).
    if res_model and res_id:
        try:
            record = env[res_model].browse(res_id)
            if not hasattr(record, 'message_post'):
                return logs
            total = len(logs)
            sent = len(logs.filtered(lambda m: m.state == 'sent'))
            failed = len(logs.filtered(lambda m: m.state == 'failed'))
            skipped = total - sent - failed
            record.message_post(body=(
                f'📲 WhatsApp: {sent} terkirim, {skipped} dilewati, {failed} gagal '
                f'(log: Menu Namlah Koloni ▸ WhatsApp Log).'
            ))
        except Exception as err:
            _logger.info('namlah_whatsapp: gagal menulis chatter di %s(%s): %s', res_model, res_id, err)

    return logs
