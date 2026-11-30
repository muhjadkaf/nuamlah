"""Thin client untuk Telegram Bot API (api.telegram.org)."""

import logging

import requests

_logger = logging.getLogger(__name__)


class TelegramClient:
    """Baca konfigurasi dari ir.config_parameter (namlah_telegram.*)."""

    def __init__(self, env):
        icp = env['ir.config_parameter'].sudo()
        self.enabled = icp.get_bool('namlah_telegram.enabled', True)
        self.dry_run = icp.get_bool('namlah_telegram.dry_run', True)
        self.bot_token = str(icp.get_str('namlah_telegram.bot_token', '')).strip()
        self.bot_username = str(icp.get_str('namlah_telegram.bot_username', '')).strip().lstrip('@')
        self.webhook_secret = str(icp.get_str('namlah_telegram.webhook_secret', '')).strip()

    @property
    def is_configured(self):
        return bool(self.bot_token)

    @property
    def api_base(self):
        return f'https://api.telegram.org/bot{self.bot_token}'

    def send_message(self, chat_id, text):
        """Return dict {state, message_id, error, dry_run}."""
        out = {'state': 'skipped', 'message_id': None, 'error': None, 'dry_run': self.dry_run}
        chat_id = str(chat_id or '').strip()
        if not chat_id:
            out['error'] = 'no_chat'
            return out
        if not self.enabled:
            out['error'] = 'bot_disabled'
            return out
        if self.dry_run:
            out['error'] = 'dry_run'
            return out
        if not self.is_configured:
            out['error'] = 'not_configured'
            return out

        payload = {
            'chat_id': chat_id,
            'text': text[:4096],
            'parse_mode': 'Markdown',
            'disable_web_page_preview': True,
        }
        payload_plain = {k: v for k, v in payload.items() if k != 'parse_mode'}

        def _post(p):
            try:
                return requests.post(f'{self.api_base}/sendMessage', json=p, timeout=30), None
            except Exception as err:
                _logger.warning('namlah_telegram network error: %s', err)
                return None, err

        resp, err = _post(payload)
        if err:
            resp, err = _post(payload)  # retry sekali
            if err:
                return {'state': 'failed', 'message_id': None, 'error': f'network: {err}', 'dry_run': False}
        if resp.status_code == 400:
            try:
                desc = str((resp.json() or {}).get('description') or '')
            except Exception:
                desc = ''
            if 'parse' in desc.lower():
                # Markdown rusak (underscore/asterisk tak seimbang) → kirim ulang sebagai plain text
                resp, err = _post(payload_plain)
                if err:
                    resp, err = _post(payload_plain)
                    if err:
                        return {'state': 'failed', 'message_id': None, 'error': f'network: {err}', 'dry_run': False}

        if resp.status_code == 200:
            try:
                result = (resp.json() or {}).get('result') or {}
                message_id = result.get('message_id')
            except Exception:
                message_id = None
            return {'state': 'sent', 'message_id': message_id, 'error': None, 'dry_run': False}

        try:
            detail = (resp.json() or {}).get('description') or resp.text[:300]
        except Exception:
            detail = resp.text[:300]
        _logger.warning('namlah_telegram API error HTTP %s: %s', resp.status_code, detail)
        return {'state': 'failed', 'message_id': None, 'error': f'http_{resp.status_code}: {detail}', 'dry_run': False}

    def set_webhook(self, public_url, secret_token=''):
        payload = {
            'url': public_url,
            'allowed_updates': ['message'],
        }
        if secret_token:
            payload['secret_token'] = secret_token
        resp = requests.post(f'{self.api_base}/setWebhook', json=payload, timeout=15)
        try:
            return resp.status_code, resp.json()
        except Exception:
            return resp.status_code, {'raw': resp.text[:300]}

    def get_me(self):
        resp = requests.get(f'{self.api_base}/getMe', timeout=15)
        try:
            return resp.status_code, resp.json()
        except Exception:
            return resp.status_code, {'raw': resp.text[:300]}
