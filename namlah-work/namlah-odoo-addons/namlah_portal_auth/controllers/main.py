import logging

from odoo import http
from odoo.exceptions import AccessDenied
from odoo.http import request

from odoo.http.session import save_session, update_session_token
from werkzeug.urls import quote
from odoo.addons.namlah_api.controllers.helpers import (
    get_db,
    hash_pin,
    service_env,
    start_manual_session,
)

_logger = logging.getLogger(__name__)

def _set_icp(key, value):
    env = service_env()
    param = env['ir.config_parameter'].search([('key', '=', key)], limit=1)
    if param:
        param.write({'value': value})
    else:
        env['ir.config_parameter'].create({'key': key, 'value': value})


PIN_KEY = 'namlah.pin.{}'
PIN_LOGIN_LIMIT_KEY = 'namlah.pin_login_limit.{}'
MAX_FAILS = 5


def _verify_pin_for_user(odoo_uid: int, pin: str) -> bool:
    """Verifikasi PIN untuk uid Odoo (portal atau internal)."""
    try:
        stored = request.env['ir.config_parameter'].sudo().get_str(PIN_KEY.format(odoo_uid), '')
        if not stored:
            return False
        fails_key = PIN_LOGIN_LIMIT_KEY.format(odoo_uid)
        try:
            fails = int(request.env['ir.config_parameter'].sudo().get_str(fails_key, '0') or 0)
        except Exception:
            fails = 0
        if fails >= MAX_FAILS:
            return False
        ok = stored == hash_pin(pin)
        if ok:
            _set_icp(fails_key, '0')
        else:
            _set_icp(fails_key, str(fails + 1))
        return ok
    except Exception:
        _logger.warning('PIN verify gagal', exc_info=True)
        return False


def _resolve_identifier(identifier: str):
    users = service_env()['res.users']
    partners = service_env()['res.partner']
    identifier = (identifier or '').strip()
    if not identifier:
        return False
    if '@' in identifier:
        user = users.search([('login', '=ilike', identifier)], limit=1)
        return user or False
    if all(ch.isdigit() or ch in '+()-. ' for ch in identifier):
        digits = ''.join(ch for ch in identifier if ch.isdigit())
        if 8 <= len(digits) <= 16:
            # Nomor HP/WA — cocokkan ekor 9 digit pada phone partner
            tail = digits[-9:]
            candidates = partners.search([('phone', 'ilike', tail)], limit=50)
            ids = []
            for partner in candidates:
                phone_digits = ''.join(ch for ch in str(partner.phone or '') if ch.isdigit())
                if phone_digits.endswith(tail):
                    ids.append(partner.id)
            if ids:
                found = users.search([('partner_id', 'in', ids), ('active', '=', True)], limit=1)
                if found:
                    return found
    partner = service_env()['res.partner'].search([
        '|', ('ref', '=ilike', identifier), ('x_namlah_semut_id', '=ilike', identifier),
    ], limit=1)
    if partner:
        by_partner = users.search([('partner_id', '=', partner[0].id)], limit=1)
        return by_partner or False
    return False


def _namlah_email_issue(user, purpose, channel='email'):
    """Kirim OTP via modul namlah_email (channel: 'email' | 'telegram'). Return (ok, message)."""
    env = service_env()
    try:
        return env['namlah.email.otp']._issue(env, user, purpose, channel=channel)
    except Exception:
        _logger.warning('OTP issue gagal (channel=%s)', channel, exc_info=True)
        return False, 'Gagal mengirim kode. Coba lagi nanti.'


def _namlah_email_verify(user, purpose, code):
    env = service_env()
    try:
        return env['namlah.email.otp']._verify(env, user, purpose, code)
    except Exception:
        _logger.warning('OTP verify gagal', exc_info=True)
        return 'invalid'


def _netral_email(user):
    """Email efektif user atau '' — tanpa bocor info akun."""
    try:
        return user._namlah_email_address()
    except Exception:
        return ''


def _pin_settings_context(uid, **overrides):
    env = service_env()
    user = env['res.users'].sudo().browse(uid).exists()
    ctx = {
        'enabled': bool(request.env['ir.config_parameter'].sudo().get_str(PIN_KEY.format(uid), '')),
        'error': '',
        'ok': '',
        'email': _netral_email(user) if user else '',
        'email_verified': bool(user.x_namlah_email_verified) if user else False,
        'has_telegram': bool(user.partner_id.x_namlah_telegram_chat_id) if (user and hasattr(user, 'partner_id') and hasattr(user.partner_id, 'x_namlah_telegram_chat_id')) else False,
    }
    ctx.update(overrides)
    return ctx


class NamlahPortalRecovery(http.Controller):

    # ---------------------------------------------------------- lupa PIN
    @http.route('/namlah/pin/forgot', type='http', auth='public', website=True, sitemap=False, methods=['GET'], csrf=False)
    def pin_forgot_page(self, **kwargs):
        if request.session.uid:
            return request.redirect('/namlah')
        return request.render('namlah_portal_auth.pin_forgot_page', {
            'error': '', 'ok': '', 'sent': False, 'identifier': '', 'channel': 'telegram',
            'has_telegram': False, 'bot_username': '',
        })

    @http.route('/namlah/pin/forgot', type='http', auth='public', website=True, sitemap=False, methods=['POST'], csrf=False)
    def pin_forgot_submit(self, identifier=None, channel='email', **kwargs):
        identifier = (identifier or '').strip()
        channel = (channel or 'email').strip().lower()
        if channel not in ('email', 'telegram'):
            channel = 'email'
        if not identifier:
            return request.render('namlah_portal_auth.pin_forgot_page', {
                'error': 'ID Pengguna / Email wajib diisi.', 'ok': '', 'sent': False, 'identifier': '', 'channel': channel, 'has_telegram': False, 'bot_username': '',
            }, status=400)
        user = _resolve_identifier(identifier)
        if user:
            has_tg = bool(getattr(user.partner_id, 'x_namlah_telegram_chat_id', '') or '')
            has_mail = bool(user._namlah_email_address())
            if (channel == 'telegram' and has_tg) or (channel == 'email' and has_mail):
                _namlah_email_issue(user, 'reset_pin', channel=channel)
        # Selalu netral — jangan bocorkan apakah akun ada/tidak
        via = 'Telegram' if channel == 'telegram' else 'email'
        return request.render('namlah_portal_auth.pin_forgot_page', {
            'error': '',
            'ok': f'Jika akun ditemukan dan punya {via}, kode OTP sudah dikirim.',
            'sent': True,
            'identifier': identifier,
            'channel': channel,
            'has_telegram': True,
            'bot_username': '',
        })

    @http.route('/namlah/pin/reset', type='http', auth='public', website=True, sitemap=False, methods=['GET'], csrf=False)
    def pin_reset_page(self, identifier='', **kwargs):
        if request.session.uid:
            return request.redirect('/namlah')
        return request.render('namlah_portal_auth.pin_reset_page', {
            'error': '', 'identifier': identifier or '',
        })

    @http.route('/namlah/pin/reset', type='http', auth='public', website=True, sitemap=False, methods=['POST'], csrf=False)
    def pin_reset_submit(self, identifier=None, code=None, new_pin=None, confirm_pin=None, **kwargs):
        identifier = (identifier or '').strip()
        code = (code or '').strip()
        new_pin = (new_pin or '').strip()
        confirm_pin = (confirm_pin or '').strip()

        def render_err(msg):
            return request.render('namlah_portal_auth.pin_reset_page', {
                'error': msg, 'identifier': identifier,
            }, status=400)

        if not identifier:
            return render_err('ID Pengguna / Email wajib diisi.')
        if len(new_pin) != 6 or not new_pin.isdigit():
            return render_err('PIN baru harus tepat 6 digit.')
        if new_pin != confirm_pin:
            return render_err('Konfirmasi PIN tidak sama.')
        if len(code) != 6 or not code.isdigit():
            return render_err('Kode OTP harus 6 digit.')

        user = _resolve_identifier(identifier)
        if not user:
            return render_err('Akun tidak ditemukan atau kode salah.')
        status = _namlah_email_verify(user, 'reset_pin', code)
        if status == 'expired':
            return render_err('Kode kedaluwarsa. Minta kode baru.')
        if status == 'too_many':
            return render_err('Terlalu banyak percobaan. Minta kode baru.')
        if status != 'ok':
            return render_err('Kode OTP salah.')

        _set_icp(PIN_KEY.format(user.id), hash_pin(new_pin))
        _set_icp(PIN_LOGIN_LIMIT_KEY.format(user.id), '0')
        return request.redirect('/namlah/pin?reset=ok')


class NamlahPortalAuth(http.Controller):

    @http.route('/namlah/pin', type='http', auth='public', website=True, sitemap=False, methods=['GET'], csrf=False)
    def pin_login_page(self, reset='', **kwargs):
        if request.session.uid:
            return request.redirect('/namlah')
        ok_msg = 'PIN baru tersimpan. Silakan login.' if reset == 'ok' else ''
        return request.render('namlah_portal_auth.pin_login_page', {'error': '', 'ok_msg': ok_msg})

    @http.route('/namlah/pin', type='http', auth='public', website=True, sitemap=False, methods=['POST'], csrf=False)
    def pin_login_submit(self, identifier=None, pin=None, **kwargs):
        if request.session.uid:
            return request.redirect('/namlah')

        identifier = (identifier or '').strip()
        pin = (pin or '').strip()
        if not identifier or len(pin) != 6 or not pin.isdigit():
            return request.render('namlah_portal_auth.pin_login_page', {
                'error': 'Identifier dan PIN 6 digit wajib diisi.',
                'ok_msg': '',
            }, status=400)

        user = _resolve_identifier(identifier)
        if not user or not _verify_pin_for_user(user.id, pin):
            return request.render('namlah_portal_auth.pin_login_page', {
                'error': 'Login atau PIN salah.',
                'ok_msg': '',
            }, status=401)

        # Pola yang sama seperti /api/auth/login — authenticate + save session cookie
        from odoo import api as _api
        db = get_db()
        start_manual_session(db, user.id, user.login)
        try:
            env = _api.Environment(request.env.cr, user.id, {})
            update_session_token(request.session, env)
            save_session(request, env)
        except Exception:
            _logger.warning('PIN login: save_session gagal', exc_info=True)
        return request.redirect('/namlah')

    @http.route('/namlah/auth/pin', type='http', auth='user', website=True, sitemap=False, methods=['GET'], csrf=False)
    def pin_settings_page(self, ok='', err='', **kwargs):
        uid = request.session.uid
        return request.render('namlah_portal_auth.pin_settings_page', _pin_settings_context(uid, ok=ok, error=err))

    @http.route('/namlah/auth/pin', type='http', auth='user', website=True, sitemap=False, methods=['POST'], csrf=False)
    def pin_settings_submit(self, current_password=None, pin=None, **kwargs):
        uid = request.session.uid
        stored = request.env['ir.config_parameter'].sudo().get_str(PIN_KEY.format(uid), '')
        current_password = (current_password or '').strip()
        pin = (pin or '').strip()

        if len(pin) != 6 or not pin.isdigit():
            return request.render('namlah_portal_auth.pin_settings_page', _pin_settings_context(uid,
                error='PIN harus tepat 6 digit.',
            ), status=400)

        ok = self._verify_password(request.env.user.login, current_password)
        if not ok:
            return request.render('namlah_portal_auth.pin_settings_page', _pin_settings_context(uid,
                error='Password saat ini salah.',
            ), status=401)

        _set_icp(PIN_KEY.format(uid), hash_pin(pin))
        return request.render('namlah_portal_auth.pin_settings_page', _pin_settings_context(uid,
            ok='PIN berhasil disimpan. Anda bisa login dengan PIN di /namlah/pin.',
        ))

    def _verify_password(self, login, password):
        """True bila kredensial valid (service account), tanpa mengubah sesi aktif."""
        try:
            info = service_env()['res.users']._login(
                {'type': 'password', 'login': login, 'password': password},
                {},
            )
            return bool(info.get('uid'))
        except AccessDenied:
            return False
        except Exception:
            _logger.warning('verifikasi password gagal', exc_info=True)
            return False


class NamlahPortalEmail(http.Controller):

    # ---------------------------------------------------------- tambah/ganti email
    @http.route('/namlah/auth/email', type='http', auth='user', website=True, sitemap=False, methods=['POST'], csrf=False)
    def email_submit(self, email=None, **kwargs):
        uid = request.session.uid
        email = (email or '').strip().lower()
        if '@' not in email or len(email) > 120:
            return request.redirect('/namlah/auth/pin?err=' + quote('Email tidak valid.'))

        env = service_env()
        user = env['res.users'].sudo().browse(uid).exists()
        if not user:
            return request.redirect('/namlah/auth/pin?err=' + quote('User tidak ditemukan.'))
        if not user.partner_id:
            return request.redirect('/namlah/auth/pin?err=' + quote('Partner tidak ditemukan.'))

        user.partner_id.sudo().write({'email': email})
        user.sudo().write({'x_namlah_email_verified': False, 'x_namlah_email_verified_at': False})
        ok, msg = _namlah_email_issue(user, 'verify_email')
        if ok:
            return request.redirect('/namlah/auth/pin?ok=' + quote('Email disimpan. Kode verifikasi dikirim — cek inbox/Spam.'))
        return request.redirect('/namlah/auth/pin?err=' + quote(msg))

    @http.route('/namlah/auth/email/resend', type='http', auth='user', website=True, sitemap=False, methods=['POST'], csrf=False)
    def email_resend(self, channel='email', **kwargs):
        uid = request.session.uid
        channel = (channel or 'email').strip().lower()
        if channel not in ('email', 'telegram'):
            channel = 'email'
        env = service_env()
        user = env['res.users'].sudo().browse(uid).exists()
        ok, msg = _namlah_email_issue(user, 'verify_email', channel=channel) if user else (False, 'User tidak ditemukan.')
        key = 'ok' if ok else 'err'
        return request.redirect(f'/namlah/auth/pin?{key}=' + quote(msg))

    @http.route('/namlah/auth/email/verify', type='http', auth='user', website=True, sitemap=False, methods=['POST'], csrf=False)
    def email_verify(self, code=None, **kwargs):
        uid = request.session.uid
        code = (code or '').strip()
        if len(code) != 6 or not code.isdigit():
            return request.redirect('/namlah/auth/pin?err=' + quote('Kode harus 6 digit.'))

        env = service_env()
        user = env['res.users'].sudo().browse(uid).exists()
        if not user:
            return request.redirect('/namlah/auth/pin?err=' + quote('User tidak ditemukan.'))
        status = _namlah_email_verify(user, 'verify_email', code)
        if status == 'expired':
            return request.redirect('/namlah/auth/pin?err=' + quote('Kode kedaluwarsa. Minta kode baru.'))
        if status == 'too_many':
            return request.redirect('/namlah/auth/pin?err=' + quote('Terlalu banyak percobaan. Minta kode baru.'))
        if status != 'ok':
            return request.redirect('/namlah/auth/pin?err=' + quote('Kode salah.'))

        user.sudo()._namlah_mark_email_verified()
        return request.redirect('/namlah/auth/pin?ok=' + quote('Email berhasil diverifikasi.'))
