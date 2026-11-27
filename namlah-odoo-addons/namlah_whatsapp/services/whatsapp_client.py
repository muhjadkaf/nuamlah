"""Thin client untuk Meta WhatsApp Cloud API (graph.facebook.com).

Dipakai oleh models/* lewat fungsi `send_whatsapp(...)` di whatsapp_sender.py.
Tidak ada dependency eksternal selain `requests` (sudah pasti ada di venv Odoo).
"""

import logging

import requests

_logger = logging.getLogger(__name__)


def normalize_wa_phone(raw):
    """Normalisasi nomor Indonesia ke format internasional tanpa '+' (WA API).

    0812xxxx -> 62812xxxx ; 812xxxx -> 62812xxxx ; +62 812-xx -> 62812xx ; 0062812 -> 62812
    """
    digits = ''.join(ch for ch in str(raw or '') if ch.isdigit())
    if not digits:
        return ''
    if digits.startswith('0062'):
        digits = digits[2:]
    elif digits.startswith('0'):
        digits = '62' + digits[1:]
    elif digits.startswith('8'):
        digits = '62' + digits
    return digits


class WhatsAppCloudClient:
    """Baca konfigurasi dari ir.config_parameter (namlah_whatsapp.*)."""

    def __init__(self, env):
        icp = env['ir.config_parameter'].sudo()
        self.enabled = icp.get_bool('namlah_whatsapp.enabled', True)
        self.dry_run = icp.get_bool('namlah_whatsapp.dry_run', True)
        self.send_mode = str(icp.get_str('namlah_whatsapp.send_mode', 'all')).lower()  # all | opt_in
        self.base_url = str(icp.get_str('namlah_whatsapp.base_url', 'https://graph.facebook.com')).rstrip('/')
        self.api_version = str(icp.get_str('namlah_whatsapp.api_version', 'v21.0')).strip() or 'v21.0'
        self.phone_number_id = str(icp.get_str('namlah_whatsapp.phone_number_id', '')).strip()
        self.access_token = str(icp.get_str('namlah_whatsapp.access_token', '')).strip()
        self.template_name = str(icp.get_str('namlah_whatsapp.template_name', '')).strip()
        self.template_lang = str(icp.get_str('namlah_whatsapp.template_lang', 'id')).strip() or 'id'

    @property
    def is_configured(self):
        return bool(self.access_token and self.phone_number_id)

    def send(self, to, body):
        """Kirim pesan. Return dict:
        {'state': 'sent'|'failed'|'skipped', 'message_id': str|None,
         'error': str|None, 'dry_run': bool}
        """
        to = normalize_wa_phone(to)
        out = {'state': 'skipped', 'message_id': None, 'error': None, 'dry_run': self.dry_run}

        if not to:
            out['error'] = 'no_phone'
            return out
        if not self.enabled:
            out['error'] = 'wa_disabled'
            return out
        if self.dry_run:
            out['error'] = 'dry_run'
            return out
        if not self.is_configured:
            out['error'] = 'not_configured'
            return out

        if self.template_name:
            # Template bisnis: seluruh teks dikirim sebagai parameter {{1}}.
            # Template yang di-approve harus berisi satu variabel di body, mis:
            #   "Halo, berikut update dari Namlah Lokalmart:\n{{1}}"
            payload = {
                'messaging_product': 'whatsapp',
                'to': to,
                'type': 'template',
                'template': {
                    'name': self.template_name,
                    'language': {'code': self.template_lang},
                    'components': [{
                        'type': 'body',
                        'parameters': [{'type': 'text', 'text': body[:1024]}],
                    }],
                },
            }
        else:
            payload = {
                'messaging_product': 'whatsapp',
                'to': to,
                'type': 'text',
                'text': {'preview_url': False, 'body': body[:4096]},
            }

        url = f'{self.base_url}/{self.api_version}/{self.phone_number_id}/messages'
        try:
            resp = requests.post(
                url,
                headers={
                    'Authorization': f'Bearer {self.access_token}',
                    'Content-Type': 'application/json',
                },
                json=payload,
                timeout=15,
            )
        except Exception as err:  # jaringan / TLS / DNS
            _logger.warning('namlah_whatsapp network error ke %s: %s', url, err)
            return {'state': 'failed', 'message_id': None, 'error': f'network: {err}', 'dry_run': False}

        if resp.status_code in (200, 201):
            message_id = None
            try:
                messages = (resp.json() or {}).get('messages') or []
                if messages:
                    message_id = messages[0].get('id')
            except Exception:
                message_id = None
            return {'state': 'sent', 'message_id': message_id, 'error': None, 'dry_run': False}

        try:
            err = (resp.json() or {}).get('error') or {}
            detail = f"{err.get('code')}: {err.get('message')}"
        except Exception:
            detail = resp.text[:500]
        _logger.warning('namlah_whatsapp API error HTTP %s: %s', resp.status_code, detail)
        return {'state': 'failed', 'message_id': None, 'error': f'http_{resp.status_code}: {detail}', 'dry_run': False}
