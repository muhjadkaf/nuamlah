"""/api/semut/register + /api/koloni/create — registrasi anggota & koloni baru."""
import logging
import re
import secrets
from datetime import datetime, timedelta

from odoo import fields, http
from ._decorators import namlah_route
from odoo.http import request

from .helpers import (
    TEMPLATE_KOLONI, TEMPLATE_SEMUT, ensure_external_id,
    ensure_namlah_employee, json_error, json_ok, rate_check, rate_record,
    read_json_body, service_env, set_pin,
)

_logger = logging.getLogger(__name__)


def _client_ip():
    forwarded = request.httprequest.headers.get('X-Forwarded-For')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.httprequest.remote_addr or 'unknown'


def _registration_allowed(scope, limit, window_seconds):
    ip = _client_ip()
    return rate_check(scope, ip, ip, limit, window_seconds, env=request.env)


def _registration_record(scope):
    ip = _client_ip()
    rate_record(scope, ip, ip, metadata={'route': scope}, env=request.env)


def _clean(value, fallback=''):
    return str(value or fallback).strip()


def _is_phone(value):
    digits = ''.join(ch for ch in str(value) if ch.isdigit())
    return 8 <= len(digits) <= 16


def _normalize_login_phone(raw):
    """Normalisasi nomor Indonesia ke format WA tanpa '+' (login portal).

    0812xx -> 62812xx ; 812xx -> 62812xx ; +62 812-xx -> 62812xx ; 0062812 -> 62812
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


def _generate_pin():
    return str(secrets.randbelow(900000) + 100000)


def _set_icp(key, value):
    env = service_env()
    param = env['ir.config_parameter'].search([('key', '=', key)], limit=1)
    if param:
        param.write({'value': value})
    else:
        env['ir.config_parameter'].create({'key': key, 'value': value})


def _send_pin_telegram(env, partner, pin, koloni_code=None):
    """Kirim PIN via Telegram (best-effort) — log di-redaksi. Return (terkirim, keterangan)."""
    try:
        from odoo.addons.namlah_telegram.services.telegram_sender import send_pin_telegram
        return send_pin_telegram(env, partner, pin, koloni_code=koloni_code)
    except Exception:
        _logger.warning('kirim PIN Telegram gagal', exc_info=True)
        return False, 'telegram_error'


def _create_telegram_link(env, partner, user, minutes=60):
    """Buat kode sekali pakai untuk /start <kode> di bot. Return URL https://t.me/<bot>?start=<kode> atau ''."""
    try:
        from odoo.addons.namlah_telegram.services.telegram_client import TelegramClient
        client = TelegramClient(env)
        bot = (client.bot_username or '').strip()
        if not bot:
            return ''
        code = secrets.token_urlsafe(9).replace('-', '').replace('_', '')[:12]
        env['x_namlah.telegram.link'].create({
            'code': code,
            'partner_id': partner.id,
            'user_id': user.id,
            'expires_at': datetime.utcnow() + timedelta(minutes=minutes),
        })
        return f'https://t.me/{bot}?start={code}'
    except Exception:
        _logger.warning('gagal membuat tautan Telegram', exc_info=True)
        return ''


def _slug_base(name):
    text = str(name or '').lower()
    # NFD-ish: buang accent sederhana
    text = re.sub(r'[^a-z0-9]+', '_', text)
    text = re.sub(r'_+', '_', text).strip('_')
    return text[:32] or 'baru'


def _unique_koloni_code(env, name):
    base = _slug_base(name)
    for idx in range(1, 30):
        code = f'koloni_{base}' if idx == 1 else f'koloni_{base}_{idx}'
        exists = env['res.partner'].search_count([('x_namlah_koloni_code', '=', code)])
        if not exists:
            return code
    raise ValueError('Nama koloni tidak bisa dijadikan kode unik — coba nama lain.')


def _make_semut_id(name):
    clean = re.sub(r'[^A-Z0-9]', '', str(name or '').upper())[:5] or 'SEMUT'
    import random
    return f'SMT-{clean}-{random.randint(1000, 9999)}'


def _founder_semut_id(name):
    import random
    clean = re.sub(r'[^a-z0-9]', '', str(name or '').lower()).replace(' ', '')[:6].upper() or 'RATU'
    return f'SMT-{clean}{random.randint(1000, 9999)}'


def _portal_identity(semut_id):
    clean = re.sub(r'[^a-z0-9]+', '_', str(semut_id).lower()).strip('_') or 'semut'
    return {
        'login': f'{clean}@portal.namlah.local',
        'partner_external': f'namlah_partner.{clean}',
        'user_external': f'namlah_portal.{clean}',
    }


def _group_by_xmlid(env, xml_id):
    return env.ref(xml_id, raise_if_not_found=False)


def _create_portal_user(env, name, login, partner_id, password, group_xml_ids):
    groups = []
    for xml_id in group_xml_ids:
        group = env.ref(xml_id, raise_if_not_found=False)
        if group:
            groups.append(group.id)
    if not groups:
        raise ValueError('Grup portal / role Namlah tidak ditemukan di database.')
    portal_group = env.ref('base.group_portal', raise_if_not_found=False)
    if portal_group:
        groups = list({*groups, portal_group.id})

    return env['res.users'].with_context(
        no_reset_password=True,
        mail_create_nosubscribe=True,
        tracking_disable=True,
    ).create({
        'name': name,
        'login': login,
        'partner_id': partner_id,
        'active': True,
        'password': password,
        'group_ids': [(6, 0, groups)],
    })


class NamlahSemut(http.Controller):
    # ---------------------------------------------------------- semut/register
    @namlah_route('/api/semut/register', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['public'], scope=['public'], justification='endpoint autentikasi/registrasi publik sesuai desain')
    def register(self):
        if not _registration_allowed('register', 4, 3600):
            return json_error(429, 'Terlalu banyak percobaan pendaftaran. Coba lagi nanti.')
        _registration_record('register')

        body = read_json_body()
        display_name = _clean(body.get('displayName'))
        phone = _clean(body.get('phone'))
        email = _clean(body.get('email'))
        koloni_code = _clean(body.get('koloniCode')) or 'koloni_kaliwates'
        password = _clean(body.get('password'))
        requested_semut = _clean(body.get('semutId'))
        requested_pin = _clean(body.get('pin'))

        # Login portal = nomor telepon ternormalisasi (format WA, tanpa '+').
        phone_digits = _normalize_login_phone(phone)

        if not display_name:
            digits = ''.join(ch for ch in phone if ch.isdigit())
            display_name = 'Pelanggan ' + (digits[-4:] if len(digits) >= 4 else 'Semut')
        if not display_name or not (2 <= len(display_name) <= 80):
            return json_error(400, 'Nama tampilan wajib diisi (2–80 karakter).')
        if email and ('@' not in email or len(email) > 120):
            return json_error(400, 'Format email tidak valid.')
        if not _is_phone(phone_digits):
            return json_error(400, 'Nomor WhatsApp tidak valid (minimal 8 digit).')
        # Password OPSIONAL (kompatibilitas). Tanpa password, portal login hanya via PIN.
        if password and (len(password) < 8 or len(password) > 72):
            return json_error(400, 'Password minimal 8 karakter (maks. 72).')

        env = service_env()
        koloni = env['res.partner'].search([
            ('x_namlah_is_koloni', '=', True),
            ('x_namlah_koloni_code', '=', koloni_code),
        ], limit=1)
        if not koloni:
            return json_error(400, 'Koloni yang dipilih belum terbuka untuk pendaftaran.')

        # Login tidak boleh dipakai ulang oleh akun lain (internal/portal).
        if env['res.users'].search_count([('login', '=', phone_digits)]):
            return json_error(400, 'Nomor WhatsApp ini sudah dipakai akun lain. Silakan masuk dengan PIN, atau hubungi Ratu Koloni.')

        # Cari partner existing dengan nomor sama (mis. pembeli kasir) — portal user
        # otomatis dibuat untuknya bila belum punya.
        tail = phone_digits[-9:]
        phone_candidates = env['res.partner'].search([('phone', 'ilike', tail)], limit=50)
        existing_partner = None
        for cand in phone_candidates:
            cand_digits = ''.join(ch for ch in str(cand.phone or '') if ch.isdigit())
            if cand_digits.endswith(tail):
                existing_partner = cand
                break
        if existing_partner:
            existing_user = env['res.users'].search([('partner_id', '=', existing_partner.id), ('active', '=', True)], limit=1)
            if existing_user:
                return json_error(400, 'Nomor WhatsApp ini sudah terdaftar. Silakan masuk dengan nomor & PIN Anda, atau gunakan lupa PIN.')

        # Semut-ID: valid & unik, atau buat baru
        semut_id = requested_semut if (requested_semut and re.match(r'^[A-Za-z0-9_-]{3,40}$', requested_semut) and not env['res.partner'].search_count([('x_namlah_semut_id', '=', requested_semut)])) else _make_semut_id(display_name)
        if env['res.partner'].search_count([('x_namlah_semut_id', '=', semut_id)]):
            return json_error(400, 'Semut-ID ini sudah terdaftar. Gunakan login Portal Odoo atau hubungi Ratu Koloni.')

        member_group = _group_by_xmlid(env, 'namlah_security.group_namlah_member')
        if not member_group:
            return json_error(500, 'Grup Namlah Member belum ada. Pasang modul namlah_security dulu.')

        if existing_partner:
            # Lengkapi partner lama (mis. pembeli kasir) yang belum punya portal user.
            # ADR-002 D2/D3: saat baru mendaftar ulang, mirror role/kind dipaksa
            # ke 'member' (netral). Role lama — termasuk ratu/admin/umkm — tidak
            # boleh dipertahankan sebelum membership aktif; sumber kanoniknya
            # adalah hr.employee + membership aktif.
            partner = existing_partner
            partner_vals = {
                'customer_rank': max(partner.customer_rank or 0, 1),
                'x_namlah_koloni_code': partner.x_namlah_koloni_code or koloni_code,
                'x_namlah_role_code': 'member',
                'x_namlah_partner_kind': 'member',
            }
            if not partner.x_namlah_semut_id:
                partner_vals['x_namlah_semut_id'] = semut_id
                partner_vals['ref'] = partner.ref or semut_id
            if not partner.name:
                partner_vals['name'] = display_name
            if email and not partner.email:
                partner_vals['email'] = email
            if not partner.phone:
                partner_vals['phone'] = phone_digits
            partner.sudo().write(partner_vals)
            semut_id = partner.x_namlah_semut_id or semut_id
        else:
            partner = env['res.partner'].create({
                'name': display_name,
                'ref': semut_id,
                'phone': phone_digits,
                'email': email or False,
                'customer_rank': 1,
                'x_namlah_semut_id': semut_id,
                'x_namlah_role_code': 'member',
                'x_namlah_koloni_code': koloni_code,
                'x_namlah_partner_kind': 'member',
                'x_namlah_is_koloni': False,
            })
        identity = _portal_identity(semut_id)
        identity['login'] = phone_digits
        ensure_external_id('namlah_partner', identity['partner_external'], 'res.partner', partner.id)

        # Password Odoo acak tak diketahui siapa pun — autentikasi via PIN.
        odoo_password = password or secrets.token_urlsafe(24)
        # D3: akses portal ada, tetapi role-ID/group member baru diberikan
        # setelah membership aktif (request_semut + gate fee/course/approval).
        user = _create_portal_user(env, display_name, identity['login'], partner.id, odoo_password, ['base.group_portal'])
        user.write({'x_namlah_active_koloni_code': koloni_code})
        ensure_external_id('namlah_portal', identity['user_external'], 'res.users', user.id)

        # PIN — user-chosen (4 atau 6 digit) dari app, atau acak 6 digit via Telegram.
        _set_icp(f'namlah.pin_login_limit.{user.id}', '0')
        pin_sent = False
        pin_note = ''
        pin_channel = 'pending'
        telegram_link_url = ''

        requested_pin_clean = (requested_pin or '').strip()
        if requested_pin_clean:
            if requested_pin_clean.isdigit() and len(requested_pin_clean) in (4, 6):
                set_pin(env, user.id, requested_pin_clean)
                pin_sent = True
                pin_note = f'PIN {len(requested_pin_clean)} digit sudah dibuat di HP Anda.'
                pin_channel = 'app'
            else:
                return json_error(400, 'PIN harus 4 atau 6 digit angka.')
        else:
            chat_id = (getattr(partner, 'x_namlah_telegram_chat_id', False) or '').strip()
            if chat_id:
                pin = _generate_pin()
                pin_sent, pin_note = _send_pin_telegram(env, partner, pin, koloni_code=koloni_code)
                if pin_sent:
                    set_pin(env, user.id, pin)
                    pin_channel = 'telegram'
        if not pin_sent:
            # Belum terhubung / pengiriman gagal → tautan linking; PIN dikirim saat /start.
            telegram_link_url = _create_telegram_link(env, partner, user, minutes=60)
        _set_icp(f'namlah.pin_channel.{user.id}', pin_channel)

        # Fallback email (independen): OTP reset PIN — customer bisa setel PIN sendiri.
        pin_fallback = False
        if not pin_sent and email:
            try:
                pin_fallback, _msg = env['namlah.email.otp']._issue(env, user, 'reset_pin')
            except Exception:
                _logger.warning('kirim OTP reset PIN fallback gagal', exc_info=True)
                pin_fallback = False

        # ADR-002 D3/D4: pendaftaran Semut masuk activation gate membership.
        # Template menentukan fee/course/approval; status aktif HANYA setelah
        # gate terpenuhi — endpoint publik tidak boleh mengaktifkan sendiri.
        Membership = env['x_namlah.membership']
        membership_vals = {
            'x_partner_id': partner.id,
            'x_user_id': user.id,
            'x_koloni_partner_id': koloni.id,
            'x_semut_id': semut_id,
            'x_koloni_code': koloni_code,
            'x_role_code': 'member',
            'x_fee_mode': 'free',
            'x_template_id': TEMPLATE_SEMUT,
        }
        request_semut = getattr(Membership, 'request_semut', None)
        membership = None
        if request_semut:
            try:
                membership = request_semut(dict(membership_vals))
            except Exception:
                _logger.warning('request_semut gagal; pakai membership fallback', exc_info=True)
                membership = None
        if not membership:
            fallback = dict(membership_vals)
            fallback.update({
                'x_status': 'pending',
                'x_active': False,
                'x_approval_mode': 'ratu_or_admin',
            })
            membership = Membership.create(fallback)

        # ADR-002 D3: employee dibuat lebih awal tanpa role aktif; role dan
        # tautan x_membership_id menyusul setelah gate membership terpenuhi.
        employee = ensure_namlah_employee(
            env, partner, semut_id, koloni_code, role_code=False)
        if (employee and membership
                and 'x_employee_id' in getattr(Membership, '_fields', {})):
            try:
                membership.sudo().write({'x_employee_id': employee.id})
            except Exception:
                _logger.warning('gagal menautkan employee ke membership', exc_info=True)

        email_sent = False
        if email:
            try:
                email_sent, _msg = env['namlah.email.otp']._issue(env, user, 'verify_email')
            except Exception:
                _logger.warning('kirim OTP verifikasi gagal', exc_info=True)

        if pin_sent and pin_channel == 'app':
            pin_delivery = pin_note
        elif pin_sent:
            pin_delivery = 'PIN 6 digit sudah dikirim lewat Telegram (LokalMart Bot). Cek chat Anda.'
        elif telegram_link_url:
            pin_delivery = 'Buka Telegram, tekan /start di bot LokalMart — PIN 6 digit langsung terkirim.'
        elif pin_fallback:
            pin_delivery = 'PIN belum terkirim via Telegram; kode reset PIN dikirim ke email — buka /namlah/pin/reset.'
        else:
            pin_delivery = 'PIN belum terkirim. Hubungi Ratu Koloni (atau ketik /pin di bot Telegram setelah menghubungkan akun).'

        return json_ok({
            'status': 'pending',
            'approvalRequired': True,
            'message': 'Pendaftaran diterima. Semut-ID aktif setelah validasi Ratu/admin Namlah.',
            'semutId': semut_id,
            'portalLogin': identity['login'],
            'pinSent': pin_sent,
            'pinDelivery': pin_delivery,
            'pinChannel': pin_channel,
            'telegramLinkUrl': telegram_link_url,
            'pinFallbackEmail': pin_fallback,
            'partnerId': partner.id,
            'userId': user.id,
            'membershipId': membership.id,
            'emailSent': email_sent,
        })

    # ---------------------------------------------------------- koloni/create
    @namlah_route('/api/koloni/create', type='http', auth='none', methods=['POST'], csrf=False,
                      peran=['ratu', 'admin'], scope=['koloni'])
    def koloni_create(self):
        """ADR-002 D5: pengajuan koloni menunggu validasi admin Namlah.

        Tidak ada auto-approve: department draft, user member, membership pending.
        Role Ratu/QR hanya diterbitkan setelah admin menyetujui pengajuan.
        """
        if not _registration_allowed('koloni_create', 2, 3600):
            return json_error(429, 'Terlalu banyak percobaan pendaftaran. Coba lagi nanti.')
        _registration_record('koloni_create')

        body = read_json_body()
        founder_name = _clean(body.get('founderName'))
        founder_phone = _clean(body.get('founderPhone'))
        founder_email = _clean(body.get('founderEmail'))
        koloni_name = _clean(body.get('koloniName'))
        kecamatan = _clean(body.get('kecamatan'))
        password = _clean(body.get('password'))

        if not (2 <= len(founder_name) <= 80):
            return json_error(400, 'Nama founder wajib diisi (2–80 karakter).')
        if not _is_phone(founder_phone):
            return json_error(400, 'Nomor WhatsApp tidak valid.')
        if not (3 <= len(koloni_name) <= 90):
            return json_error(400, 'Nama koloni wajib diisi (3–90 karakter).')
        if not (3 <= len(kecamatan) <= 80):
            return json_error(400, 'Kecamatan/wilayah wajib diisi.')
        if len(password) < 8 or len(password) > 72:
            return json_error(400, 'Password minimal 8 karakter.')

        try:
            latitude = float(body.get('latitude')) if body.get('latitude') not in (None, '') else -8.173
        except (TypeError, ValueError):
            latitude = -8.173
        try:
            longitude = float(body.get('longitude')) if body.get('longitude') not in (None, '') else 113.697
        except (TypeError, ValueError):
            longitude = 113.697

        env = service_env()
        koloni_code = _unique_koloni_code(env, koloni_name)
        founder_semut = _founder_semut_id(founder_name)
        for _ in range(10):
            if not env['res.partner'].search_count([('x_namlah_semut_id', '=', founder_semut)]):
                break
            founder_semut = _founder_semut_id(founder_name)

        if founder_phone:
            existing_phone = env['res.partner'].search([('phone', '=', founder_phone), ('customer_rank', '>', 0)], limit=1)
            if existing_phone:
                return json_error(400, 'Nomor WhatsApp ini sudah terdaftar pada akun lain.')

        now = fields.Datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        koloni_partner = env['res.partner'].create({
            'name': koloni_name,
            'is_company': True,
            'phone': founder_phone or False,
            'email': founder_email or False,
            'street': f'{kecamatan}, Jember',
            'x_namlah_semut_id': f'{koloni_code}-ROOT',
            'x_namlah_role_code': 'koloni',
            'x_namlah_koloni_code': koloni_code,
            'x_namlah_partner_kind': 'koloni',
            'x_namlah_is_koloni': True,
            'x_namlah_latitude': latitude,
            'x_namlah_longitude': longitude,
            'x_namlah_lokasi_gps': f'{latitude},{longitude}',
            'x_namlah_location_source': 'namlah-superapp-koloni-create',
            'x_namlah_location_updated_at': now,
        })
        ensure_external_id('namlah_partner', f'koloni_{koloni_code}'.lower(), 'res.partner', koloni_partner.id)

        founder_partner = env['res.partner'].create({
            'name': founder_name,
            'ref': founder_semut,
            'phone': founder_phone or False,
            'email': founder_email or False,
            'customer_rank': 1,
            'x_namlah_semut_id': founder_semut,
            'x_namlah_role_code': 'member',
            'x_namlah_koloni_code': koloni_code,
            'x_namlah_partner_kind': 'member',
            'x_namlah_is_koloni': False,
        })
        ensure_external_id('namlah_partner', f'founder_{founder_semut}'.lower(), 'res.partner', founder_partner.id)

        # ADR-002 D5: unit koloni ada sebagai hr.department draft sejak pengajuan.
        # Field baru hanya ditulis bila tersedia agar tidak menambah depend modul.
        department_id = False
        try:
            Department = env['hr.department']
            dept_vals = {'name': koloni_name}
            if 'x_namlah_koloni_code' in Department._fields:
                dept_vals['x_namlah_koloni_code'] = koloni_code
            if 'x_namlah_status' in Department._fields:
                dept_vals['x_namlah_status'] = 'draft'
            # D5: draft = department tidak aktif sampai admin menyetujui.
            if 'active' in Department._fields:
                dept_vals['active'] = False
            department_id = Department.create(dept_vals).id
        except Exception:
            _logger.warning('gagal membuat hr.department draft untuk %s', koloni_code, exc_info=True)

        # D5: sebelum persetujuan admin, founder hanya punya login portal —
        # TIDAK ada grup member/Ratu dan belum ada role-ID yang diakui.
        identity = _portal_identity(founder_semut)
        user = _create_portal_user(env, founder_name, identity['login'], founder_partner.id, password, ['base.group_portal'])
        user.write({'x_namlah_active_koloni_code': koloni_code})
        ensure_external_id('namlah_portal', identity['user_external'], 'res.users', user.id)

        # Panggil request_koloni bila modul membership menyediakannya; jika tidak,
        # tetap buat membership pending dengan field yang sudah ada.
        Membership = env['x_namlah.membership']
        request_vals = {
            'founderName': founder_name,
            'founderPhone': founder_phone,
            'founderEmail': founder_email,
            'koloniName': koloni_name,
            'kecamatan': kecamatan,
            'latitude': latitude,
            'longitude': longitude,
            'password': password,
            'partnerId': founder_partner.id,
            'userId': user.id,
            'koloniPartnerId': koloni_partner.id,
            'koloniCode': koloni_code,
            'semutId': founder_semut,
            'departmentId': department_id,
            'x_kind': 'koloni',
            'x_approval_mode': 'admin',
            # Kontrak kanonik modul namlah_membership (request_koloni).
            'x_koloni_code': koloni_code,
            'x_koloni_name': koloni_name,
            'x_partner_id': founder_partner.id,
            'x_user_id': user.id,
            'x_koloni_partner_id': koloni_partner.id,
            'x_semut_id': founder_semut,
            'x_department_id': department_id,
            # ADR-002 D4/D5: alur pendaftaran koloni ditentukan template pusat.
            'x_template_id': TEMPLATE_KOLONI,
            'email': founder_email,
            'phone': founder_phone,
        }
        pending_vals = {
            'x_partner_id': founder_partner.id,
            'x_user_id': user.id,
            'x_koloni_partner_id': koloni_partner.id,
            'x_semut_id': founder_semut,
            'x_koloni_code': koloni_code,
            'x_role_code': 'member',
            'x_status': 'pending',
            'x_active': False,
            'x_approval_mode': 'admin',
            'x_template_id': TEMPLATE_KOLONI,
        }
        fn = getattr(Membership, 'request_koloni', None)
        membership = fn(request_vals) if fn else None
        if not membership:
            membership = Membership.create(pending_vals)
        membership_id = getattr(membership, 'id', False)
        if not membership_id and isinstance(membership, dict):
            membership_id = membership.get('id') or membership.get('membershipId') or False

        # D5: founder masih pending persetujuan admin — jangan beri role aktif.
        employee = ensure_namlah_employee(
            env, founder_partner, founder_semut, koloni_code,
            role_code=False, department_id=department_id,
            membership_id=membership_id)
        if (employee and membership
                and 'x_employee_id' in getattr(Membership, '_fields', {})):
            try:
                membership.sudo().write({'x_employee_id': employee.id})
            except Exception:
                _logger.warning('gagal menautkan employee founder', exc_info=True)

        email_sent = False
        if founder_email:
            try:
                email_sent, _msg = env['namlah.email.otp']._issue(env, user, 'verify_email')
            except Exception:
                _logger.warning('kirim OTP verifikasi gagal', exc_info=True)

        return json_ok({
            'status': 'pending',
            'approvalRequired': True,
            'message': 'Pengajuan koloni diterima. Admin Namlah akan memvalidasi; koloni aktif dan role diterbitkan setelah persetujuan.',
            'semutId': founder_semut,
            'portalLogin': identity['login'],
            'partnerId': founder_partner.id,
            'userId': user.id,
            'koloniCode': koloni_code,
            'koloniPartnerId': koloni_partner.id,
            'departmentId': department_id,
            'membershipId': membership_id,
            'emailSent': email_sent,
        })
