"""Auth tambahan — PIN, change-password, sapaan, verify (kontrak sama dengan Next)."""
import logging
import re

from odoo import http
from ._decorators import namlah_route
from odoo.http import request

from .helpers import (
    clear_pin, get_actor, json_error, json_ok, pin_enabled, read_json_body,
    service_env, set_pin, verify_pin,
)

_logger = logging.getLogger(__name__)

SAPAAN_KEY = 'namlah.sapaan.{}'


def _icp_get(key, default=''):
    try:
        return request.env['ir.config_parameter'].sudo().get_str(key, default)
    except Exception:
        return default


def _icp_set(key, value):
    env = service_env()
    param = env['ir.config_parameter'].search([('key', '=', key)], limit=1)
    if param:
        param.write({'value': value})
        return
    env['ir.config_parameter'].create({'key': key, 'value': value})


def _icp_clear(key):
    env = service_env()
    param = env['ir.config_parameter'].search([('key', '=', key)], limit=1)
    if param:
        param.write({'value': ''})


def _normalize_sapaan(raw):
    value = ' '.join(str(raw or '').strip().split())
    if len(value) < 2:
        return None, 'Nama sapaan minimal 2 karakter.'
    if len(value) > 40:
        return None, 'Nama sapaan maksimal 40 karakter.'
    if not re.match(r"^[A-Za-z0-9 .,'\-]+$", value):
        return None, 'Nama sapaan hanya boleh huruf, angka, spasi, titik, koma, strip, dan apostrof.'
    return value, None


def _verify_password(login, password):
    """True bila kredensial valid (Odoo user sesungguhnya) — tanpa mengubah sesi."""
    from odoo.exceptions import AccessDenied
    try:
        info = service_env()['res.users']._login(
            {'type': 'password', 'login': login, 'password': password},
            {},
        )
        return bool(info.get('uid'))
    except AccessDenied:
        return False
    except Exception:
        return False


def _verify_pin(uid, pin):
    """True bila PIN cocok — KDF scrypt, dengan fallback legacy sekali pakai."""
    return verify_pin(request.env, uid, pin)


class NamlahAuth2(http.Controller):
    # ---------------------------------------------------------- PIN
    @namlah_route('/api/auth/pin', type='http', auth='none', methods=['GET'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def pin_status(self):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Silakan login dulu.')
        return json_ok({'enabled': pin_enabled(request.env, actor['uid'])})

    @namlah_route('/api/auth/pin', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def pin_set(self):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Silakan login dulu.')
        body = read_json_body()
        current = str(body.get('currentPassword') or '')
        current_pin = str(body.get('currentPin') or '').strip()
        pin = str(body.get('pin') or '').strip()
        if not current and not current_pin:
            return json_error(400, 'Password atau PIN saat ini wajib diisi.')
        if len(pin) != 6 or not pin.isdigit():
            return json_error(400, 'PIN harus tepat 6 digit angka.')
        if current_pin:
            if not _verify_pin(actor['uid'], current_pin):
                return json_error(400, 'PIN saat ini salah.')
        elif not _verify_password(actor['login'], current):
            return json_error(400, 'Password saat ini salah.')
        set_pin(request.env, actor['uid'], pin)
        return json_ok({'enabled': True})

    @namlah_route('/api/auth/pin', type='http', auth='none', methods=['DELETE'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def pin_delete(self):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Silakan login dulu.')
        body = read_json_body()
        current = str(body.get('currentPassword') or '')
        current_pin = str(body.get('currentPin') or '').strip()
        if not current and not current_pin:
            return json_error(400, 'Password atau PIN saat ini wajib diisi.')
        if current_pin:
            if not _verify_pin(actor['uid'], current_pin):
                return json_error(400, 'PIN saat ini salah.')
        elif not _verify_password(actor['login'], current):
            return json_error(400, 'Password saat ini salah.')
        clear_pin(request.env, actor['uid'])
        return json_ok({'enabled': False})

    # ---------------------------------------------------------- change password
    @namlah_route('/api/auth/change-password', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def change_password(self):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Sesi tidak valid atau sudah berakhir. Silakan login ulang.')
        body = read_json_body()
        current = str(body.get('currentPassword') or '')
        new = str(body.get('newPassword') or '')
        if not current:
            return json_error(400, 'Password saat ini wajib diisi.')
        if len(new) < 8 or len(new) > 72:
            return json_error(400, 'Password baru minimal 8 karakter (maks. 72).')
        if new == current:
            return json_error(400, 'Password baru harus berbeda dari password saat ini.')
        if not _verify_password(actor['login'], current):
            return json_error(401, 'Password saat ini salah.')
        service_env()['res.users'].browse(actor['uid']).write({'password': new})
        return json_ok({})

    # ---------------------------------------------------------- sapaan
    @namlah_route('/api/auth/sapaan', type='http', auth='none', methods=['GET'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def sapaan_get(self):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Silakan login dulu.')
        value = _icp_get(SAPAAN_KEY.format(actor['partnerId']), '')
        return json_ok({'namaSapaan': value or None})

    @namlah_route('/api/auth/sapaan', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def sapaan_set(self):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Silakan login dulu.')
        body = read_json_body()
        value, error = _normalize_sapaan(body.get('namaSapaan'))
        if error:
            return json_error(400, error)
        _icp_set(SAPAAN_KEY.format(actor['partnerId']), value)
        return json_ok({'namaSapaan': value})

    @namlah_route('/api/auth/sapaan', type='http', auth='none', methods=['DELETE'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def sapaan_clear(self):
        actor = get_actor()
        if not actor:
            return json_error(401, 'Silakan login dulu.')
        _icp_clear(SAPAAN_KEY.format(actor['partnerId']))
        return json_ok({'namaSapaan': None})

    # ---------------------------------------------------------- verify (probe kredensial portal)
    @namlah_route('/api/semut/verify', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def semut_verify(self):
        body = read_json_body()
        portal_login = str(body.get('portalLogin') or '').strip()
        pin = str(body.get('pin') or '').strip()
        if not portal_login or len(pin) < 4:
            return json_error(400, 'portalLogin dan PIN wajib diisi untuk login portal Odoo.')
        if not _verify_password(portal_login, pin):
            return json_error(401, 'Login atau PIN salah.')
        users = service_env()['res.users'].search([('login', '=', portal_login)], limit=1)
        return json_ok({
            'uid': users.id,
            'user': {'id': users.id, 'login': users.login, 'name': users.name},
        })
