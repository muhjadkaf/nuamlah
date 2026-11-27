"""Halaman linking akun Telegram (login required).

User: /namlah/telegram/link → tampilkan status + tautan t.me/bot?start=<kode>.
Kode sekali pakai, berlaku 10 menit.
"""

import logging
import secrets
from datetime import datetime, timedelta

from odoo import http
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import service_env

from ..services.telegram_client import TelegramClient

_logger = logging.getLogger(__name__)
LINK_TTL_MINUTES = 10


class NamlahTelegramLink(http.Controller):

    @http.route('/namlah/telegram/link', type='http', auth='user', website=True, sitemap=False, methods=['GET', 'POST'], csrf=False)
    def link_page(self, action='', **kwargs):
        env = service_env()
        uid = request.session.uid
        user = env['res.users'].browse(uid)
        partner = user.partner_id
        client = TelegramClient(env)

        if action == 'create':
            # Buat kode sekali pakai baru
            old = env['x_namlah.telegram.link'].search([('partner_id', '=', partner.id), ('consumed', '=', False)])
            old.write({'consumed': True})
            code = secrets.token_urlsafe(9).replace('-', '').replace('_', '')[:12]
            env['x_namlah.telegram.link'].create({
                'code': code,
                'partner_id': partner.id,
                'user_id': uid,
                'expires_at': datetime.utcnow() + timedelta(minutes=LINK_TTL_MINUTES),
            })
            return request.redirect('/namlah/telegram/link')

        if action == 'unlink':
            partner.sudo().write({
                'x_namlah_telegram_chat_id': False,
                'x_namlah_telegram_username': False,
                'x_namlah_telegram_linked_at': False,
            })
            return request.redirect('/namlah/telegram/link')

        pending = env['x_namlah.telegram.link'].search([
            ('partner_id', '=', partner.id), ('consumed', '=', False), ('expires_at', '>', datetime.utcnow()),
        ], limit=1)

        values = {
            'linked': bool(partner.x_namlah_telegram_chat_id),
            'telegram_username': partner.x_namlah_telegram_username or '',
            'linked_at': partner.x_namlah_telegram_linked_at,
            'bot_username': client.bot_username,
            'pending_code': pending.code if pending else '',
            'pending_expires_at': pending.expires_at if pending else None,
        }
        return request.render('namlah_telegram.link_page', values)
