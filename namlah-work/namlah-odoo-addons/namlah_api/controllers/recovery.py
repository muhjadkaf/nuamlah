"""/api/auth/forgot-pin, /api/auth/reset-pin,
/api/auth/forgot-password, /api/auth/reset-password,
/api/auth/send-verification-email, /api/auth/verify-email

Semua pemulihan identitas lewat OTP 6 digit via email (modul namlah_email).
Respons selalu netral — tidak membocorkan ada/tidaknya akun.
"""
import logging

from odoo import http
from ._decorators import namlah_route
from odoo.http import request

from .helpers import (
    json_error, json_ok, rate_check, rate_record, read_json_body, service_env, set_pin,
)
from .auth import _resolve_identifier

_logger = logging.getLogger(__name__)

OTP_REQUEST_LIMIT = 5
OTP_REQUEST_WINDOW = 3600
OTP_VERIFY_LIMIT = 5
OTP_VERIFY_WINDOW = 900


def _client_ip():
    forwarded = request.httprequest.headers.get('X-Forwarded-For') or ''
    return forwarded.split(',')[0].strip() or request.httprequest.remote_addr or ''


def _rate_key(identifier):
    return str(identifier or '').strip().lower() or _client_ip()


def _otp_allowed(scope, identifier, limit, window):
    return rate_check(scope, _rate_key(identifier), _client_ip(), limit, window, env=request.env)


def _otp_record(scope, identifier, route):
    rate_record(
        scope, _rate_key(identifier), _client_ip(),
        metadata={'route': route}, env=request.env,
    )


def _issue_for_identifier(identifier, purpose, channel='email'):
    """Resolve user; kirim OTP bila channel tersedia. Return True bila terkirim."""
    user = _resolve_identifier(identifier)
    if not user:
        return False
    env = service_env()
    try:
        if channel == 'email':
            ok_target = bool(user._namlah_email_address())
        else:
            ok_target = bool(getattr(user.partner_id, 'x_namlah_telegram_chat_id', '') or '')
    except Exception:
        return False
    if not ok_target:
        return False
    try:
        ok, _msg = env['namlah.email.otp']._issue(env, user, purpose, channel=channel)
        return ok
    except Exception:
        _logger.warning('OTP issue gagal (%s)', purpose, exc_info=True)
        return False


def _verify_for_identifier(identifier, purpose, code):
    """Resolve user + verify OTP. Return (user, status)."""
    user = _resolve_identifier(identifier)
    if not user:
        return None, 'invalid'
    env = service_env()
    try:
        status = env['namlah.email.otp']._verify(env, user, purpose, code)
    except Exception:
        _logger.warning('OTP verify gagal (%s)', purpose, exc_info=True)
        status = 'invalid'
    return user, status


_ERROR_MAP = {
    'expired': 'Kode kedaluwarsa. Minta kode baru.',
    'too_many': 'Terlalu banyak percobaan. Minta kode baru.',
    'invalid': 'Kode OTP salah.',
}


class NamlahRecovery(http.Controller):

    # ---------------------------------------------------------- lupa PIN
    @namlah_route('/api/auth/forgot-pin', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def forgot_pin(self):
        body = read_json_body()
        identifier = str(body.get('identifier') or body.get('login') or '').strip()
        channel = str(body.get('channel') or 'email').strip().lower()
        if channel not in ('email', 'telegram'):
            channel = 'email'
        if not _otp_allowed('otp_request', identifier, OTP_REQUEST_LIMIT, OTP_REQUEST_WINDOW):
            return json_error(429, 'Terlalu banyak permintaan. Coba lagi nanti.')
        _otp_record('otp_request', identifier, 'auth/forgot-pin')
        if identifier:
            _issue_for_identifier(identifier, 'reset_pin', channel=channel)
        via = 'Telegram' if channel == 'telegram' else 'email'
        return json_ok({
            'sent': True,
            'message': f'Jika akun ditemukan dan punya {via}, kode OTP dikirim.',
        })

    @namlah_route('/api/auth/reset-pin', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def reset_pin(self):
        body = read_json_body()
        identifier = str(body.get('identifier') or '').strip()
        code = str(body.get('otp') or body.get('code') or '').strip()
        new_pin = str(body.get('newPin') or body.get('new_pin') or '').strip()

        if not identifier:
            return json_error(400, 'identifier wajib diisi.')
        if len(code) != 6 or not code.isdigit():
            return json_error(400, 'Kode OTP harus 6 digit.')
        if len(new_pin) != 6 or not new_pin.isdigit():
            return json_error(400, 'PIN baru harus tepat 6 digit angka.')

        if not _otp_allowed('otp_verify', identifier, OTP_VERIFY_LIMIT, OTP_VERIFY_WINDOW):
            return json_error(429, 'Terlalu banyak permintaan. Coba lagi nanti.')
        _otp_record('otp_verify', identifier, 'auth/reset-pin')
        user, status = _verify_for_identifier(identifier, 'reset_pin', code)
        if user is None:
            return json_error(400, 'Akun tidak ditemukan atau kode salah.')
        if status != 'ok':
            return json_error(400, _ERROR_MAP.get(status, 'Kode OTP salah.'))

        set_pin(service_env(), user.id, new_pin)
        return json_ok({'reset': True})

    # ---------------------------------------------------------- lupa password
    @namlah_route('/api/auth/forgot-password', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def forgot_password(self):
        body = read_json_body()
        identifier = str(body.get('identifier') or body.get('login') or '').strip()
        channel = str(body.get('channel') or 'email').strip().lower()
        if channel not in ('email', 'telegram'):
            channel = 'email'
        if not _otp_allowed('otp_request', identifier, OTP_REQUEST_LIMIT, OTP_REQUEST_WINDOW):
            return json_error(429, 'Terlalu banyak permintaan. Coba lagi nanti.')
        _otp_record('otp_request', identifier, 'auth/forgot-password')
        if identifier:
            _issue_for_identifier(identifier, 'reset_password', channel=channel)
        via = 'Telegram' if channel == 'telegram' else 'email'
        return json_ok({
            'sent': True,
            'message': f'Jika akun ditemukan dan punya {via}, kode OTP dikirim.',
        })

    @namlah_route('/api/auth/reset-password', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def reset_password(self):
        body = read_json_body()
        identifier = str(body.get('identifier') or '').strip()
        code = str(body.get('otp') or body.get('code') or '').strip()
        new_password = str(body.get('newPassword') or body.get('new_password') or '')

        if not identifier:
            return json_error(400, 'identifier wajib diisi.')
        if len(code) != 6 or not code.isdigit():
            return json_error(400, 'Kode OTP harus 6 digit.')
        if len(new_password) < 8 or len(new_password) > 72:
            return json_error(400, 'Password baru minimal 8 karakter (maks. 72).')

        if not _otp_allowed('otp_verify', identifier, OTP_VERIFY_LIMIT, OTP_VERIFY_WINDOW):
            return json_error(429, 'Terlalu banyak permintaan. Coba lagi nanti.')
        _otp_record('otp_verify', identifier, 'auth/reset-password')
        user, status = _verify_for_identifier(identifier, 'reset_password', code)
        if user is None:
            return json_error(400, 'Akun tidak ditemukan atau kode salah.')
        if status != 'ok':
            return json_error(400, _ERROR_MAP.get(status, 'Kode OTP salah.'))

        service_env()['res.users'].sudo().browse(user.id).write({'password': new_password})
        return json_ok({'reset': True})

    # ---------------------------------------------------------- verifikasi email
    @namlah_route('/api/auth/send-verification-email', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def send_verification_email(self):
        uid = request.session.uid
        if not uid:
            return json_error(401, 'Sesi tidak aktif. Login dulu.')
        body = read_json_body()
        channel = str(body.get('channel') or 'email').strip().lower()
        if channel not in ('email', 'telegram'):
            channel = 'email'
        env = service_env()
        user = env['res.users'].sudo().browse(uid).exists()
        if not user:
            return json_error(401, 'Sesi tidak valid.')
        try:
            if channel == 'email':
                target_ok = bool(user._namlah_email_address())
            else:
                target_ok = bool(getattr(user.partner_id, 'x_namlah_telegram_chat_id', '') or '')
        except Exception:
            target_ok = False
        if not target_ok:
            return json_error(400, 'Saluran tidak tersedia pada akun ini.')
        try:
            ok, msg = env['namlah.email.otp']._issue(env, user, 'verify_email', channel=channel)
        except Exception:
            _logger.warning('send verification gagal', exc_info=True)
            ok, msg = False, 'Gagal mengirim kode. Coba lagi nanti.'
        if not ok:
            return json_error(400, msg)
        via = 'Telegram' if channel == 'telegram' else 'email'
        return json_ok({'sent': True, 'message': f'Kode verifikasi dikirim ke {via} Anda.'})

    @namlah_route('/api/auth/verify-email', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def verify_email(self):
        uid = request.session.uid
        if not uid:
            return json_error(401, 'Sesi tidak aktif. Login dulu.')
        body = read_json_body()
        code = str(body.get('otp') or body.get('code') or '').strip()
        if len(code) != 6 or not code.isdigit():
            return json_error(400, 'Kode OTP harus 6 digit.')
        env = service_env()
        user = env['res.users'].sudo().browse(uid).exists()
        if not user:
            return json_error(401, 'Sesi tidak valid.')
        if not _otp_allowed('otp_verify', uid, OTP_VERIFY_LIMIT, OTP_VERIFY_WINDOW):
            return json_error(429, 'Terlalu banyak permintaan. Coba lagi nanti.')
        _otp_record('otp_verify', uid, 'auth/verify-email')
        try:
            status = env['namlah.email.otp']._verify(env, user, 'verify_email', code)
        except Exception:
            status = 'invalid'
        if status != 'ok':
            return json_error(400, _ERROR_MAP.get(status, 'Kode OTP salah.'))
        user.sudo()._namlah_mark_email_verified()
        return json_ok({'verified': True})
