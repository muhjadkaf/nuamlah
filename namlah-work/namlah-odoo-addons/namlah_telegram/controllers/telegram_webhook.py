"""Webhook Telegram Bot API — menerima update (pesan) dan membalas.

Dipanggil Telegram setiap ada pesan baru. Verifikasi lewat header
X-Telegram-Bot-Api-Secret-Token (di-set saat setWebhook).
"""

import logging
import threading
from datetime import datetime

import odoo
import odoo.modules.registry
from odoo import http, api as _api
from odoo.http import request

import secrets

from odoo.addons.namlah_api.controllers.helpers import service_env

from ..services.cs_ai import answer_question
from ..services.telegram_client import TelegramClient
from ..services.telegram_sender import send_pin_telegram

_logger = logging.getLogger(__name__)


def _log_inbound(env, chat_id, body, user=None, purpose='command', partner=None):
    env['x_namlah.telegram.message'].sudo().create({
        'name': (body.strip().splitlines() or ['(pesan)'])[0][:120],
        'chat_id': chat_id,
        'direction': 'in',
        'purpose': purpose,
        'body': body,
        'state': 'sent',
        'error': '',
        'partner_id': partner.id if partner else False,
        'sent_by_user_id': user.id if user else False,
    })


def _set_icp(env, key, value):
    icp = env['ir.config_parameter'].sudo()
    row = icp.search([('key', '=', key)], limit=1)
    if row:
        row.write({'value': value})
    else:
        icp.create({'key': key, 'value': value})


def _hash_pin_env(env, pin):
    """Hash PIN identik dengan helpers.hash_pin, tapi pakai env eksplisit
    (tidak bergantung pada `request` — aman di thread latar)."""
    import hashlib
    cfg = env['ir.config_parameter'].sudo().get_str('namlah.pin_pepper', '')
    base = (cfg or 'namlah').strip()
    return hashlib.sha256(f'{base}:pin:{pin}'.encode('utf-8')).hexdigest()


def _issue_pin(env, partner, odoo_uid, koloni_code=None, chat_id=None):
    """Generate PIN baru + simpan hash + kirim via Telegram. Return (sent, note)."""
    if not partner or not odoo_uid:
        return False, 'user tidak diketahui'
    pin = str(secrets.randbelow(900000) + 100000)
    _set_icp(env, f'namlah.pin.{odoo_uid}', _hash_pin_env(env, pin))
    _set_icp(env, f'namlah.pin_login_limit.{odoo_uid}', '0')
    sent, note = send_pin_telegram(env, partner, pin, koloni_code=koloni_code, chat_id=chat_id)
    if sent:
        _set_icp(env, f'namlah.pin_channel.{odoo_uid}', 'telegram')
    return sent, note


def _spawn_pin_worker(db_name, chat_id, partner_id, user_id, koloni_code=None):
    """Kirim PIN di thread latar — webhook langsung balas 200 ke Telegram."""

    def _work():
        try:
            registry = odoo.modules.registry.Registry(db_name)
            with registry.cursor() as cr:
                env = _api.Environment(cr, 2, {})
                partner = env['res.partner'].sudo().browse(partner_id).exists() if partner_id else None
                if not partner:
                    _logger.warning('namlah_telegram pin worker: partner %s tidak ada', partner_id)
                    return
                sent, note = _issue_pin(env, partner, user_id, koloni_code=koloni_code or None, chat_id=chat_id)
                _logger.info('namlah_telegram pin worker partner=%s sent=%s note=%s', partner_id, sent, note)
                env.cr.commit()
        except Exception:
            _logger.warning('namlah_telegram pin worker error', exc_info=True)

    threading.Thread(target=_work, daemon=True, name='namlah-telegram-pin').start()


def _spawn_ai_worker(db_name, chat_id, text, partner_id):
    """Jawab AI di thread latar — webhook langsung balas 200 supaya Odoo tidak macet."""

    def _work():
        try:
            registry = odoo.modules.registry.Registry(db_name)
            with registry.cursor() as cr:
                env = _api.Environment(cr, 2, {})
                partner = env['res.partner'].sudo().browse(partner_id).exists() if partner_id else None
                ok, answer = answer_question(env, text, partner=partner, chat_id=chat_id)
                client = TelegramClient(env)
                result = client.send_message(chat_id, answer)
                env['x_namlah.telegram.message'].sudo().create({
                    'name': answer[:120],
                    'chat_id': chat_id,
                    'direction': 'out',
                    'purpose': 'cs',
                    'body': answer,
                    'state': result.get('state', 'failed'),
                    'error': result.get('error') or '',
                    'message_id': str(result.get('message_id') or ''),
                    'partner_id': partner.id if partner else False,
                })
                env.cr.commit()
        except Exception:
            _logger.warning('namlah_telegram ai worker error', exc_info=True)

    threading.Thread(target=_work, daemon=True, name='namlah-telegram-ai').start()


def _reply(client, env, chat_id, partner, text, purpose='command'):
    result = client.send_message(chat_id, text)
    env['x_namlah.telegram.message'].sudo().create({
        'name': (text.strip().splitlines() or ['(balasan)'])[0][:120],
        'chat_id': chat_id,
        'direction': 'out',
        'purpose': purpose,
        'body': text,
        'state': result.get('state', 'failed'),
        'error': result.get('error') or '',
        'message_id': str(result.get('message_id') or ''),
        'partner_id': partner.id if partner else False,
    })


class NamlahTelegramWebhook(http.Controller):

    @http.route('/namlah/telegram/webhook', type='http', auth='public', methods=['POST'], csrf=False)
    def webhook(self):
        env = service_env()
        client = TelegramClient(env)

        # Verifikasi secret header bila dikonfigurasi
        if client.webhook_secret:
            header = request.httprequest.headers.get('X-Telegram-Bot-Api-Secret-Token', '')
            if header != client.webhook_secret:
                return request.make_response('forbidden', status=403)

        try:
            update = request.httprequest.get_json(force=True, silent=True) or {}
        except Exception:
            update = {}
        message = (update.get('message') or {})
        text = (message.get('text') or '').strip()
        chat = message.get('chat') or {}
        chat_id = str(chat.get('id') or '').strip()
        username = (message.get('from') or {}).get('username') or ''
        if not chat_id or not text:
            return request.make_response('ok', status=200)

        # Resolve partner pemilik chat_id (jika sudah linked)
        partners = env['res.partner'].search([('x_namlah_telegram_chat_id', '=', chat_id)], limit=1)
        partner = partners[0] if partners else None

        _log_inbound(env, chat_id, text, partner=partner)

        # /start <kode> — linking akun + kirim PIN di thread latar
        if text.startswith('/start'):
            payload = text[6:].strip()
            if payload:
                ok, linked_partner, uid, err = self._link_chat(env, chat_id, username, payload)
                if ok and linked_partner:
                    _reply(client, env, chat_id, linked_partner, (
                        f'Akun berhasil terhubung ke Telegram, {linked_partner.name}! '
                        'PIN dikirim lewat pesan terpisah — cek chat ini sebentar lagi.'
                    ), purpose='command')
                    _spawn_pin_worker(env.cr.dbname, chat_id, linked_partner.id, uid,
                                      koloni_code=linked_partner.x_namlah_koloni_code or None)
                else:
                    _reply(client, env, chat_id, partner, err or 'Gagal menautkan akun.', purpose='command')
            else:
                _reply(client, env, chat_id, partner, (
                    'Salam! Saya *Namlah Bot*.\n'
                    'Hubungkan dulu akun Namlah Anda: buka /namlah/telegram/link di aplikasi web '
                    'lalu klik tautan yang muncul — atau tunggu admin mengirim tautan linking Anda.\n'
                    'Setelah terhubung, Anda bisa tanya CS (/tanya ...), terima notifikasi pesanan/task, '
                    'dan kirim ulang PIN kapan pun lewat /pin.'
                ))
            return request.make_response('ok', status=200)

        if text.startswith('/pin'):
            if not partner:
                _reply(client, env, chat_id, partner, (
                    'Belum ada akun terhubung. Daftar di aplikasi LokalMart lalu tekan tautan Telegram '
                    'dari aplikasi untuk menerima PIN.'
                ))
                return request.make_response('ok', status=200)
            users = env['res.users'].sudo().search([('partner_id', '=', partner.id), ('active', '=', True)], limit=1)
            sent, note = _issue_pin(env, partner, users.id if users else 0, koloni_code=partner.x_namlah_koloni_code or None)
            if sent:
                _reply(client, env, chat_id, partner, 'PIN baru sudah dikirim ke chat ini. Cek pesan di atas — jangan disebarkan.', purpose='otp')
            else:
                _reply(client, env, chat_id, partner, f'Gagal mengirim PIN ({note}). Coba /pin lagi nanti.', purpose='otp')
            return request.make_response('ok', status=200)

        if text.startswith('/help'):
            _reply(client, env, chat_id, partner, (
                'Perintah yang tersedia:\n'
                '/start <kode> — hubungkan akun Telegram Anda ke Namlah (PIN dikirim sekaligus)\n'
                '/pin — kirim ulang PIN 6 digit LokalMart\n'
                '/tanya <pertanyaan> — tanya CS Namlah (AI)\n'
                '/hubungakun — info cara menghubungkan akun\n'
                '/help — daftar perintah ini'
            ))
            return request.make_response('ok', status=200)

        if text.startswith('/hubungakun'):
            _reply(client, env, chat_id, partner, (
                'Untuk menghubungkan akun: login di aplikasi web Namlah → buka halaman '
                'Telegram di /namlah/telegram/link → klik "Buat kode" → klik tautan t.me-nya dari HP '
                '(bukan dari browser). Setelah itu chat ini otomatis terkait akun Anda.'
            ))
            return request.make_response('ok', status=200)

        # /tanya atau teks bebas -> CS (mode: ai | relay | off)
        question = text[6:].strip() if text.startswith('/tanya') else text
        if question:
            mode = env['ir.config_parameter'].sudo().get_str('namlah_telegram.cs_mode', 'ai')
            if mode == 'relay':
                _reply(client, env, chat_id, partner, (
                    '📨 Pesan Anda sudah diterima. CS Namlah akan membalas langsung di sini sebentar lagi.'
                ), purpose='command')
                return request.make_response('ok', status=200)
            if mode == 'off':
                return request.make_response('ok', status=200)
            # jawab AI di thread latar — Odoo tetap responsif
            db_name = request.session.db if hasattr(request, 'session') else None
            if not db_name:
                db_name = env.cr.dbname
            partner_id = partner.id if partner else 0
            _spawn_ai_worker(db_name, chat_id, question, partner_id)
            return request.make_response('ok', status=200)

        return request.make_response('ok', status=200)

    def _link_chat(self, env, chat_id, username, code):
        link = env['x_namlah.telegram.link'].search([
            ('code', '=', code), ('consumed', '=', False),
        ], limit=1)
        if not link:
            return False, None, None, 'Kode tidak valid atau sudah terpakai.'
        if link.expires_at < datetime.utcnow():
            return False, None, None, 'Kode kedaluwarsa. Buat kode baru.'
        if not link.partner_id:
            return False, None, None, 'Gagal menautkan akun (partner kosong).'

        link.partner_id.sudo().write({
            'x_namlah_telegram_chat_id': chat_id,
            'x_namlah_telegram_username': username or False,
            'x_namlah_telegram_linked_at': datetime.utcnow(),
        })
        link.sudo().write({'consumed': True})
        return True, link.partner_id, (link.user_id.id if link.user_id else 0), None
