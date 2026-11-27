"""Sender bersama: dipanggil dari sale.order / project.task / tombol manual / OTP.

Alur: resolve chat target -> kirim via client -> tulis log x_namlah.telegram.message ->
catatan chatter di dokumen sumber. Tidak pernah raise exception ke caller.
"""

import logging

from .telegram_client import TelegramClient

_logger = logging.getLogger(__name__)


def send_pin_telegram(env, partner, pin, koloni_code=None, chat_id=None):
    """Kirim PIN login via Telegram — isi pesan TIDAK disimpan di log.

    Return (terkirim: bool, keterangan: str). Dipakai saat registrasi,
    saat /start link, dan saat /pin (kirim ulang).
    `chat_id` bisa diisi eksplisit (mis. dari webhook yang baru saja menautkan)
    agar tidak bergantung pada commit transaksi yang masih berjalan.
    """
    client = TelegramClient(env)
    chat_id = str(chat_id or (getattr(partner, 'x_namlah_telegram_chat_id', False) or '')).strip()
    log_vals = {
        'name': 'PIN LokalMart (login)',
        'partner_id': partner.id,
        'koloni_code': koloni_code or getattr(partner, 'x_namlah_koloni_code', False) or False,
        'body': 'PIN LokalMart dikirim (isi pesan disembunyikan demi keamanan).',
        'res_model': 'res.partner',
        'res_id': partner.id,
        'sent_by_user_id': env.user.id,
        'purpose': 'otp',
        'direction': 'out',
        'chat_id': chat_id or '',
    }
    if not chat_id:
        log_vals.update(state='skipped', error='belum_terhubung')
        env['x_namlah.telegram.message'].sudo().create(log_vals)
        return False, 'Telegram belum terhubung'

    message = (
        f'PIN LokalMart Anda: {pin}\n'
        f'Login: nomor telepon Anda\n'
        f'Jangan sebarkan PIN ini. Kirim ulang kapan pun lewat /pin.'
    )
    result = client.send_message(chat_id, message)
    state = (result or {}).get('state') or 'failed'
    error = (result or {}).get('error') or ''
    log_vals.update(
        state=state if state in ('sent', 'failed') else 'failed',
        error=error,
        message_id=str((result or {}).get('message_id') or ''),
    )
    env['x_namlah.telegram.message'].sudo().create(log_vals)
    return state == 'sent', (error or state)


def send_telegram(env, partners, body, purpose='notification', res_model=None, res_id=None, koloni_code=None):
    """Kirim `body` ke tiap partner yang punya chat_id. Return list record log."""
    logs = env['x_namlah.telegram.message']
    client = TelegramClient(env)
    partner_model = env['res.partner']

    for partner in partners:
        partner = partner_model.browse(partner.id if hasattr(partner, 'id') else partner)
        if not partner.exists():
            continue

        title = (body.strip().splitlines() or ['Telegram'])[0][:120]
        log_vals = {
            'name': title,
            'partner_id': partner.id,
            'koloni_code': koloni_code or getattr(partner, 'x_namlah_koloni_code', False) or False,
            'body': body,
            'res_model': res_model or False,
            'res_id': res_id or 0,
            'sent_by_user_id': env.user.id,
            'purpose': purpose,
            'direction': 'out',
        }

        chat_id = (getattr(partner, 'x_namlah_telegram_chat_id', False) or '').strip()
        if not chat_id:
            log_vals.update(state='skipped', error='belum_terhubung', chat_id='')
            logs += env['x_namlah.telegram.message'].create(log_vals)
            continue

        result = client.send_message(chat_id, body)
        log_vals.update(
            state=result.get('state', 'failed'),
            error=result.get('error') or '',
            message_id=str(result.get('message_id') or ''),
            chat_id=chat_id,
        )
        logs += env['x_namlah.telegram.message'].create(log_vals)

    if res_model and res_id:
        try:
            record = env[res_model].browse(res_id)
            if hasattr(record, 'message_post'):
                total = len(logs)
                sent = len(logs.filtered(lambda m: m.state == 'sent'))
                failed = len(logs.filtered(lambda m: m.state == 'failed'))
                skipped = total - sent - failed
                record.message_post(body=(
                    f'Telegram: {sent} terkirim, {skipped} dilewati, {failed} gagal '
                    f'(log: Menu Namlah Koloni › Telegram Log).'
                ))
        except Exception as err:
            _logger.info('namlah_telegram: gagal menulis chatter di %s(%s): %s', res_model, res_id, err)

    return logs
