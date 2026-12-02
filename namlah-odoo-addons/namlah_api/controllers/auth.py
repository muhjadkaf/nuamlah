"""Auth JSON API — kontrak sama dengan `namlah-superapp/app/api/auth/*`.

Paths: /api/auth/login, /api/auth/session, /api/auth/logout, /api/auth/identity
"""
import logging
import time

import odoo
import odoo.modules.registry
from odoo import http
from ._decorators import namlah_route
from odoo.http import request
from odoo.http.session import authenticate, logout, save_session, update_session_token

from .helpers import (
    DRIVER_ROLES,  # noqa: F401  (di-reexport untuk modul lain bila perlu)
    actor_has_active_membership,
    get_actor,
    get_db,
    is_central_actor,
    is_ratu_or_admin,  # noqa: F401
    json_error,
    json_ok,
    list_active_memberships,
    public_user,
    rate_check,
    rate_record,
    read_json_body,
    start_manual_session,
    verify_pin,
)

_logger = logging.getLogger(__name__)

LOGIN_PIN_LIMIT = 5
LOGIN_PIN_WINDOW = 900  # 15 menit


def _resolve_identifier(identifier):
    """email / login, nomor HP, atau Semut-ID (ref partner) → res.users."""
    users = request.env['res.users'].sudo()
    partners = request.env['res.partner'].sudo()

    text = str(identifier or '').strip()
    if not text:
        return None

    # 1) Email / login langsung
    if '@' in text:
        found = users.search([('login', 'ilike', text)], limit=1)
        return found or None

    # 1b) Login polos (mis. `admin`) — sesuai kontrak identifier.
    found = users.search([('login', '=ilike', text), ('active', '=', True)], limit=1)
    if found:
        return found

    digits = ''.join(ch for ch in text if ch.isdigit())
    if 8 <= len(digits) <= 16 and all(ch.isdigit() or ch in '+()-. ' for ch in text):
        # 2) Nomor HP/WA — cocokkan 9 digit terakhir pada phone partner.
        #    (Odoo 20 tidak punya field res.partner.mobile)
        tail = digits[-9:]
        candidates = partners.search([('phone', 'ilike', tail)], limit=50)
        partner_ids = []
        for partner in candidates:
            phone_digits = ''.join(ch for ch in str(partner.phone or '') if ch.isdigit())
            if phone_digits.endswith(tail):
                partner_ids.append(partner.id)
        if not partner_ids:
            return None
        found = users.search([('partner_id', 'in', partner_ids), ('active', '=', True)], limit=1)
        return found or None

    # 3) Semut-ID / ref partner (case-insensitive)
    partner_rows = partners.search(['|', ('x_namlah_semut_id', 'ilike', text), ('ref', 'ilike', text)], limit=10)
    if not partner_rows:
        return None
    found = users.search([('partner_id', 'in', partner_rows.ids), ('active', '=', True)], limit=1)
    return found or None


def _pin_authenticate(user, pin):
    """Verifikasi PIN via KDF (legacy di-upgrade sekali cocok). Return True/False."""
    ip = request.httprequest.remote_addr if request and request.httprequest else ''
    login = (user.login if getattr(user, 'login', None) else '') or (user.partner_id.ref if getattr(user, 'partner_id', None) else '') or ''
    env = request.env
    if not rate_check('login_pin', login, ip, LOGIN_PIN_LIMIT, LOGIN_PIN_WINDOW, env=env):
        return False
    ok = verify_pin(env, user.id, pin)
    if not ok:
        rate_record('login_pin', login, ip, metadata={'route': 'auth/login'}, env=env)
    return ok


class NamlahAuth(http.Controller):
    # ---------------------------------------------------------- login
    @namlah_route('/api/auth/login', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def login(self):
        body = read_json_body()
        identifier = (body.get('identifier') or body.get('login') or body.get('portalLogin') or '')
        identifier = str(identifier).strip()
        password = body.get('password') if isinstance(body.get('password'), str) else ''
        pin = str(body.get('pin') or '').strip()

        if not identifier or (not password and not pin):
            return json_error(400, 'identifier dan (password atau PIN) wajib diisi.')
        if pin and not (pin.isdigit() and len(pin) == 6):
            return json_error(400, 'PIN harus 6 digit angka.')

        db = get_db()

        # ── Jalur PIN ─────────────────────────────────────────────────
        if pin:
            user = _resolve_identifier(identifier)
            if not user:
                is_email = '@' in identifier
                return json_error(401, 'Login atau PIN salah.' if is_email else 'Akun tidak ditemukan.')
            if not _pin_authenticate(user, pin):
                return json_error(401, 'PIN salah.')
            start_manual_session(db, user.id, user.login)
            # Step-up 2FA: catat saat autentikasi faktur pertama berhasil.
            request.session['namlah_last_auth_at'] = time.time()
            env = odoo.api.Environment(request.env.cr, user.id, {}) if request.env else None
            if env:
                try:
                    # Sesi manual harus diberi session_token agar tidak 403 di request berikutnya
                    update_session_token(request.session, env)
                    save_session(request, env)
                except Exception:
                    _logger.warning('namlah pin session: save_session gagal, cookie tidak diset')
            return json_ok({
                'authenticated': True,
                'via': 'pin',
                'user': public_user(user.id, user.login, user.name, db),
                'ttlSeconds': 7 * 24 * 3600,
                'authMode': 'enforced',
            })

        # ── Jalur password ─────────────────────────────────────────────
        login_value = identifier
        if '@' not in identifier:
            user = _resolve_identifier(identifier)
            if not user:
                return json_error(401, 'Akun tidak ditemukan untuk identifier tersebut.')
            login_value = user.login

        env = request.env
        if not env:
            cr = odoo.modules.registry.Registry(db).cursor()
            env = odoo.api.Environment(cr, None, {})

        try:
            auth_info = authenticate(request.session, env, {
                'login': login_value,
                'password': password,
                'type': 'password',
            })
        except Exception as error:
            _logger.warning('namlah login gagal: %s', error)
            return json_error(401, 'Login atau password salah.')

        uid = auth_info.get('uid')
        if not uid or uid != request.session.uid:
            return json_error(401, 'Login atau password salah.')

        # Step-up 2FA: login password baru saja terjadi (≤5 menit untuk setup/
        # enable/disable/activate). Disimpan di session, bukan di DB/body.
        request.session['namlah_last_auth_at'] = time.time()

        user = env(user=uid)['res.users'].browse(uid)
        name = user.name if user else login_value
        return json_ok({
            'authenticated': True,
            'user': public_user(uid, login_value, name, db),
            'ttlSeconds': 7 * 24 * 3600,
            'authMode': 'enforced',
        })

    # ---------------------------------------------------------- logout
    @namlah_route('/api/auth/logout', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def logout_route(self):
        try:
            logout(request.session)
        except Exception:
            pass
        return json_ok({'authenticated': False})

    # ---------------------------------------------------------- session
    @namlah_route('/api/auth/session', type='http', auth='none', methods=['GET'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def session_info(self):
        uid = request.session.uid
        if not uid:
            return json_ok({'authenticated': False, 'authConfigured': True, 'authMode': 'enforced'})
        user = request.env['res.users'].sudo().browse(uid).exists()
        if not user:
            return json_ok({'authenticated': False, 'authConfigured': True, 'authMode': 'enforced'})
        return json_ok({
            'authenticated': True,
            'authConfigured': True,
            'authMode': 'enforced',
            'user': public_user(uid, user.login, user.name, request.session.get('db') or get_db()),
        })

    # ---------------------------------------------------------- identity
    @namlah_route('/api/auth/identity', type='http', auth='none', methods=['GET'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def identity(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        # Role berasal dari membership aktif; list_active_memberships sudah
        # menambahkan 'admin' untuk pengecualian `base.group_system`.
        memberships = list_active_memberships(actor)
        role_codes = [m['roleCode'] for m in memberships]
        partner = request.env['res.partner'].sudo().browse(actor['partnerId'])
        sanaan = partner.x_namlah_nama_sapaan or None
        central = is_central_actor(actor)
        return json_ok({
            'semutId': actor['semutId'],
            'koloniCode': actor['koloniCode'],
            'roleCode': actor['roleCode'],
            'partnerId': actor['partnerId'],
            'uid': actor['uid'],
            'name': actor['name'],
            'login': actor['login'],
            'namaSapaan': sanaan,
            'roleCodes': role_codes,
            'memberships': [{'roleCode': m['roleCode'], 'koloniCode': m['koloniCode']} for m in memberships],
            'centralAccess': central,
            'hasActiveMembership': actor_has_active_membership(actor),
        })

    @namlah_route('/api/auth/identity', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def identity_switch(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        role_code = str(body.get('roleCode') or '').strip().lower()
        if not role_code:
            return json_error(400, 'roleCode wajib diisi.')
        memberships = list_active_memberships(actor)
        chosen = next((m for m in memberships if m['roleCode'] == role_code), None)
        if not chosen:
            return json_error(403, 'Anda belum punya akses role ini. Ajukan dulu lewat Akun → Pilih Role.')
        # Switch hanya memilih di antara role yang sudah aktif. Tulis ke
        # employee kanonik (mirror partner mengikuti), bukan mengarang role.
        env = request.env
        Employee = env['hr.employee']
        employee = None
        if 'x_namlah_role_code' in getattr(Employee, '_fields', {}):
            employee = Employee.sudo().search(
                [('partner_id', '=', actor['partnerId'])], limit=1)
        if employee:
            vals = {'x_namlah_role_code': role_code}
            if chosen.get('membershipId'):
                vals['x_membership_id'] = chosen['membershipId']
            employee.sudo().write(vals)
        else:
            partner = env['res.partner'].sudo().browse(actor['partnerId']).exists()
            if partner:
                partner.sudo().write({'x_namlah_role_code': role_code})
        fresh = get_actor() or actor
        return json_ok({
            'semutId': actor['semutId'],
            'koloniCode': fresh['koloniCode'],
            'roleCode': fresh['roleCode'],
            'partnerId': actor['partnerId'],
            'uid': actor['uid'],
        })
