"""Authenticator (TOTP 2FA) untuk Ratu/Admin — kelola 2FA akun sendiri dari /app.

Ruang lingkup: pendaftaran & pengelolaan TOTP saja. TIDAK mengubah alur login
(login password/PIN tetap seperti biasa); keputusan 15 Nov 2026.

Otorisasi: hanya actor dengan role `ratu` atau `admin` (sama seperti endpoint
/api/admin/* lain, via `is_ratu_or_admin`). Semua endpoint butuh session Odoo.

Endpoints:
  GET  /api/admin/authenticator/status   → {enabled, login, setupPending}
  POST /api/admin/authenticator/setup    → {secret, otpauthUrl, qrPngBase64}
  POST /api/admin/authenticator/enable   body {code} → aktifkan setelah kode cocok
  POST /api/admin/authenticator/disable  body {code} → matikan (kode wajib)
  GET  /api/admin/authenticator/code     → {code, secondsRemaining, period} — 410 kecuali flag
                                           `namlah.auth.totp.allow_server_code` True DAN TOTP belum aktif
  POST /api/admin/authenticator/activate → aktifkan standalone: secret dibuat & disimpan di server, tanpa aplikasi eksternal

Mode standalone (activate): tidak memerlukan Google Authenticator/sejenisnya.
Konsekuensi: faktor kedua melebur ke sesi web — siapapun yang memegang sesi
admin bisa melihat kode 2FA. Non-keberatan sesuai keputusan owner.

Catatan keamanan endpoint /code: kode di-generate di server hanya untuk
menyelesaikan enrollment (wizard `auth_totp.wizard` masih berjalan dan TOTP
belum aktif). Setelah 2FA aktif endpoint kembali 410 dengan pesan netral —
sesi web tidak boleh dipakai sebagai authenticator permanen. Kode yang
dikembalikan tetap bukan secret.

Secret pending disimpan di `auth_totp.wizard` (TransientModel, otomatis GC) —
tidak pernah masuk `ir.config_parameter`/log. Rate limit kode memakai tabel
bawaan `auth.totp.rate.limit.log` (5 percobaan / jam), sama dengan Odoo.
"""
import base64
import binascii
import io
import logging
import os
import time

import qrcode
import werkzeug.urls

from odoo import http
from ._decorators import namlah_route
from odoo.exceptions import AccessDenied
from odoo.http import request

from odoo.addons.auth_totp.models.totp import ALGORITHM, DIGITS, TIMESTEP, TOTP, TOTP_SECRET_SIZE, hotp

from .helpers import get_actor, is_ratu_or_admin, json_error, json_ok, read_json_body

_logger = logging.getLogger(__name__)

_ISSUER = 'Namlah'
SERVER_CODE_PARAM = 'namlah.auth.totp.allow_server_code'
STEPUP_PARAM = 'namlah.auth.totp.stepup_enabled'
STEPUP_WINDOW = 300  # detik


def _admin_actor():
    actor = get_actor()
    if not actor or not is_ratu_or_admin(actor):
        return None
    return actor


def _code6(value):
    code = ''.join(ch for ch in str(value or '') if ch.isdigit())
    return code if len(code) == 6 else ''


def _pending_wizards(env, uid):
    return env['auth_totp.wizard'].sudo().search([('user_id', '=', uid)])


def _under_rate_limit(user):
    try:
        user._totp_rate_limit('code_check')
        return True
    except AccessDenied:
        return False


def _client_ip():
    http_request = getattr(request, 'httprequest', None)
    forwarded = (http_request.headers.get('X-Forwarded-For') or '') if http_request else ''
    return forwarded.split(',')[0].strip() or (getattr(http_request, 'remote_addr', '') or '')


def _server_code_allowed(env):
    """Flag ICP: kode server sengaja MATI by default (hanya untuk enrollment)."""
    raw = env['ir.config_parameter'].sudo().get_str(SERVER_CODE_PARAM, '') or ''
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _stepup_enabled(env):
    """Flag rollback step-up; default aktif, nonaktif hanya break-glass."""
    raw = env['ir.config_parameter'].sudo().get_str(STEPUP_PARAM, '1') or '1'
    return raw.strip().lower() not in ('0', 'false', 'no', 'off')


def _stepup_ok(env):
    """Perlu login ulang password/PIN lewat /api/auth/login dalam ≤5 menit."""
    if not _stepup_enabled(env):
        return True
    try:
        last = float(request.session.get('namlah_last_auth_at') or 0)
    except (AttributeError, TypeError, ValueError):
        return False
    return 0 < time.time() - last <= STEPUP_WINDOW


def _audit_totp(env, uid, action, ok, detail=''):
    """Audit ke ir.logging — TANPA secret/kode OTP, hanya uid/IP/hasil."""
    message = 'uid={} ip={} action={} result={} detail={}'.format(
        uid or 0, _client_ip() or '-', action,
        'success' if ok else 'failure', str(detail or '-')[:64],
    )
    try:
        env['ir.logging'].sudo().create({
            'name': 'namlah.auth.totp',
            'type': 'server',
            'dbname': env.cr.dbname,
            'level': 'INFO',
            'message': message,
            'path': 'namlah_api/controllers/authenticator.py',
            'func': action,
            'line': 0,
        })
    except Exception:
        _logger.warning('Audit TOTP gagal dicatat', exc_info=True)


class NamlahAuthenticatorApi(http.Controller):

    @namlah_route('/api/admin/authenticator/activate', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['admin', 'ratu'], scope=['global'])
    def activate(self, **_):
        """Standalone: aktifkan 2FA tanpa aplikasi authenticator eksternal.

        Secret dibuat server-side, disimpan di res.users.totp_secret, dan
        diverifikasi memakai TOTP yang sama — sepenuhnya server + webapp.
        """
        actor = _admin_actor()
        env = request.env
        if not actor:
            _audit_totp(env, 0, 'activate', False, 'unauthorized')
            return json_error(403, 'Hanya Ratu/Admin yang boleh membuka Authenticator.')
        uid = actor['uid']
        if not _stepup_ok(env):
            _audit_totp(env, uid, 'activate', False, 'stepup_required')
            return json_error(403, 'Login ulang diperlukan (≤5 menit) untuk mengubah 2FA.')
        user = env['res.users'].browse(uid)
        sudo = user.sudo()
        if sudo.totp_enabled:
            _audit_totp(env, uid, 'activate', False, 'already_enabled')
            return json_error(400, '2FA sudah aktif.')
        # Buang setup via QR yang belum diverifikasi supaya tidak menggantung
        _pending_wizards(env, uid).unlink()

        secret = base64.b32encode(os.urandom(TOTP_SECRET_SIZE // 8)).decode()
        key = base64.b32decode(secret)
        counter = int(time.time() // TIMESTEP)
        ok = user._totp_try_setting(secret, hotp(key, counter))
        if not ok:
            _audit_totp(env, uid, 'activate', False, 'setting_failed')
            _logger.error('Authenticator activate: _totp_try_setting gagal untuk uid #%s', uid)
            return json_error(500, 'Gagal mengaktifkan 2FA. Coba lagi.')
        sudo._totp_rate_limit_purge('code_check')
        _audit_totp(env, uid, 'activate', True, 'enabled')
        # _totp_try_setting sudah flush + refresh session token
        _logger.info('Authenticator (standalone) diaktifkan untuk uid #%s', uid)
        return json_ok({'enabled': True})

    @namlah_route('/api/admin/authenticator/code', type='http', auth='none', methods=['GET'], csrf=False,
                      peran=['admin', 'ratu'], scope=['global'])
    def code(self, **_):
        """Kode hanya tersedia selama enrollment TOTP belum dikonfirmasi."""
        actor = _admin_actor()
        env = request.env
        if not actor:
            _audit_totp(env, 0, 'code', False, 'unauthorized')
            return json_error(403, 'Hanya Ratu/Admin yang boleh membuka Authenticator.')
        uid = actor['uid']
        user = env['res.users'].sudo().browse(uid).exists()
        if not user:
            _audit_totp(env, uid, 'code', False, 'user_missing')
            return json_error(404, 'Sumber daya tidak tersedia.')
        # Setelah aktif (setup QR maupun activate standalone), kode tidak boleh
        # lagi diambil lewat sesi web. Pesan netral sengaja tidak membocorkan
        # status 2FA akun selain status HTTP 410.
        if user.totp_enabled:
            _audit_totp(env, uid, 'code', False, 'totp_enabled')
            return json_error(410, 'Sumber daya tidak tersedia.')
        # Flag ICP opt-in: default False → endpoint tetap 410 sebelum aktif juga.
        if not _server_code_allowed(env):
            _audit_totp(env, uid, 'code', False, 'flag_disabled')
            return json_error(410, 'Sumber daya tidak tersedia.')
        wizards = _pending_wizards(env, uid)
        pending_secret = ''.join((wizards[0].secret if wizards else '').split()).upper()
        if not pending_secret:
            _audit_totp(env, uid, 'code', False, 'no_pending_setup')
            return json_error(404, 'Sumber daya tidak tersedia.')
        try:
            key = base64.b32decode(pending_secret)
        except (binascii.Error, ValueError):
            _audit_totp(env, uid, 'code', False, 'invalid_pending_secret')
            return json_error(410, 'Sumber daya tidak tersedia.')
        now = time.time()
        counter = int(now // TIMESTEP)
        code = f'{hotp(key, counter):0{DIGITS}d}'
        _audit_totp(env, uid, 'code', True, 'issued')
        return json_ok({
            'code': code,
            'period': TIMESTEP,
            'secondsRemaining': TIMESTEP - int(now % TIMESTEP),
        })

    @namlah_route('/api/admin/authenticator/status', type='http', auth='none', methods=['GET'], csrf=False,
                      peran=['admin', 'ratu'], scope=['global'])
    def status(self, **_):
        actor = _admin_actor()
        if not actor:
            return json_error(403, 'Hanya Ratu/Admin yang boleh membuka Authenticator.')
        uid = actor['uid']
        user = request.env['res.users'].sudo().browse(uid).exists()
        if not user:
            return json_error(404, 'User tidak ditemukan.')
        return json_ok({
            'enabled': bool(user.totp_enabled),
            'login': user.login,
            'setupPending': bool(_pending_wizards(request.env, uid)),
        })

    @namlah_route('/api/admin/authenticator/setup', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['admin', 'ratu'], scope=['global'])
    def setup(self, **_):
        actor = _admin_actor()
        if not actor:
            return json_error(403, 'Hanya Ratu/Admin yang boleh membuka Authenticator.')
        uid = actor['uid']
        env = request.env
        if not _stepup_ok(env):
            _audit_totp(env, uid, 'setup', False, 'stepup_required')
            return json_error(403, 'Login ulang diperlukan (≤5 menit) untuk mengubah 2FA.')
        user = env['res.users'].browse(uid)
        if user.sudo().totp_enabled:
            return json_error(400, '2FA sudah aktif. Nonaktifkan dulu untuk mengganti perangkat.')

        # Hanya satu setup berjalan per user
        _pending_wizards(env, uid).unlink()

        secret = base64.b32encode(os.urandom(TOTP_SECRET_SIZE // 8)).decode()
        display_secret = ' '.join(map(''.join, zip(*[iter(secret)] * 4)))
        env['auth_totp.wizard'].sudo().create({'user_id': uid, 'secret': display_secret})

        login = user.login or ''
        otpauth_url = (
            f'otpauth://totp/{werkzeug.urls.url_quote(f"{_ISSUER}:{login}", safe=":")}'
            f'?secret={secret}&issuer={werkzeug.urls.url_quote(_ISSUER)}'
            f'&algorithm={ALGORITHM.upper()}&digits={DIGITS}&period={TIMESTEP}'
        )
        buf = io.BytesIO()
        qrcode.make(otpauth_url.encode(), box_size=4).save(buf, format='PNG', optimise=True)
        qr_b64 = base64.b64encode(buf.getvalue()).decode()

        _logger.info('Authenticator setup dibuat untuk uid #%s', uid)
        return json_ok({
            'secret': display_secret,
            'otpauthUrl': otpauth_url,
            'qrPngBase64': qr_b64,
        })

    @namlah_route('/api/admin/authenticator/enable', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['admin', 'ratu'], scope=['global'])
    def enable(self, **_):
        actor = _admin_actor()
        env = request.env
        if not actor:
            _audit_totp(env, 0, 'enable', False, 'unauthorized')
            return json_error(403, 'Hanya Ratu/Admin yang boleh membuka Authenticator.')
        uid = actor['uid']
        if not _stepup_ok(env):
            _audit_totp(env, uid, 'enable', False, 'stepup_required')
            return json_error(403, 'Login ulang diperlukan (≤5 menit) untuk mengubah 2FA.')
        code = _code6(read_json_body().get('code'))
        if not code:
            _audit_totp(env, uid, 'enable', False, 'invalid_format')
            return json_error(400, 'Kode harus 6 digit angka.')

        user = env['res.users'].browse(uid)
        if user.sudo().totp_enabled:
            _audit_totp(env, uid, 'enable', False, 'already_enabled')
            return json_error(400, '2FA sudah aktif.')
        if not _under_rate_limit(user.sudo()):
            _audit_totp(env, uid, 'enable', False, 'rate_limited')
            return json_error(429, 'Terlalu banyak percobaan. Coba lagi 1 jam lagi.')

        wizards = _pending_wizards(env, uid)
        if not wizards:
            _audit_totp(env, uid, 'enable', False, 'no_pending_setup')
            return json_error(400, 'Tidak ada setup yang berjalan. Mulai dari tombol "Aktifkan" lagi.')

        secret = ''.join(wizards[0].secret.split()).upper()
        # Wizard TIDAK dihapus di sini — bila kode salah, user bisa coba lagi
        # dengan QR yang sama (dibatasi rate limit). Sekali aktif, baru dihapus.
        ok = user._totp_try_setting(secret, int(code))
        if not ok:
            _audit_totp(env, uid, 'enable', False, 'invalid_code')
            return json_error(400, 'Kode salah. Pastikan jam perangkat sama dengan server.')
        wizards.unlink()
        user.sudo()._totp_rate_limit_purge('code_check')
        _audit_totp(env, uid, 'enable', True, 'enabled')
        _logger.info('Authenticator (TOTP) diaktifkan untuk uid #%s', uid)
        return json_ok({'enabled': True})

    @namlah_route('/api/admin/authenticator/disable', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['admin', 'ratu'], scope=['global'])
    def disable(self, **_):
        actor = _admin_actor()
        env = request.env
        if not actor:
            _audit_totp(env, 0, 'disable', False, 'unauthorized')
            return json_error(403, 'Hanya Ratu/Admin yang boleh membuka Authenticator.')
        uid = actor['uid']
        if not _stepup_ok(env):
            _audit_totp(env, uid, 'disable', False, 'stepup_required')
            return json_error(403, 'Login ulang diperlukan (≤5 menit) untuk mengubah 2FA.')
        code = _code6(read_json_body().get('code'))
        if not code:
            _audit_totp(env, uid, 'disable', False, 'invalid_format')
            return json_error(400, 'Kode harus 6 digit angka.')

        user = env['res.users'].browse(uid)
        sudo = user.sudo()
        if not sudo.totp_secret:
            _audit_totp(env, uid, 'disable', False, 'not_active')
            return json_error(400, '2FA tidak aktif.')
        if not _under_rate_limit(sudo):
            _audit_totp(env, uid, 'disable', False, 'rate_limited')
            return json_error(429, 'Terlalu banyak percobaan. Coba lagi 1 jam lagi.')

        try:
            key = base64.b32decode(sudo.totp_secret)
        except (binascii.Error, ValueError):
            _audit_totp(env, uid, 'disable', False, 'invalid_secret')
            return json_error(500, 'Secret 2FA tidak valid. Hubungi admin basis data.')
        match = TOTP(key).match(code)
        if match is None:
            _audit_totp(env, uid, 'disable', False, 'invalid_code')
            return json_error(400, 'Kode salah.')
        if sudo.totp_last_counter and match <= sudo.totp_last_counter:
            _audit_totp(env, uid, 'disable', False, 'code_reused')
            return json_error(400, 'Kode sudah dipakai. Tunggu kode berikutnya.')

        sudo.totp_last_counter = match
        sudo._revoke_all_devices()
        sudo.write({'totp_secret': False})
        _pending_wizards(env, uid).unlink()

        # Seperti alur core: flush + perbarui session token agar sesi tidak putus
        env.flush_all()
        try:
            request.session.session_token = request.env.user._compute_session_token(request.session.sid)
        except Exception:
            _logger.warning('Authenticator disable: session token refresh gagal', exc_info=True)
        sudo._totp_rate_limit_purge('code_check')
        _audit_totp(env, uid, 'disable', True, 'disabled')
        _logger.info('Authenticator (TOTP) dinonaktifkan untuk uid #%s', uid)
        return json_ok({'enabled': False})
