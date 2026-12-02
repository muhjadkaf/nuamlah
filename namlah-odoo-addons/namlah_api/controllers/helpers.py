"""Helper bersama untuk controller Namlah API.

Semua identitas actor di-resolve dari session Odoo — tidak pernah dari body.
"""
import hashlib
import hmac
import json
import logging
import re
from datetime import timedelta
from urllib.parse import urlsplit

from odoo import fields, http
from odoo.exceptions import AccessError
from odoo.http import request

_logger = logging.getLogger(__name__)

ALLOWED_ORIGINS_PARAM = 'namlah.security.allowed_origins'
WEB_BASE_URL_PARAM = 'namlah.web_base_url'
DEFAULT_APP_ORIGIN = 'https://namlah.lokal.or.id'
TENANT_SHADOW_PARAM = 'namlah.security.tenant_shadow'
TENANT_ENFORCE_PARAM = 'namlah.security.tenant_enforce'
LEGACY_PIN_CLEANUP_PARAM = 'namlah.pin.legacy_cleanup'
_SHADOW_REPORTED = set()

# Role pengemudi: semua moda transportasi + admin/ratu
TRANSPORT_ROLES = {'kurir', 'ojek', 'angkutan', 'becak', 'taxi', 'angkot', 'buskota', 'kereta', 'shuttle', 'antarkota'}
DRIVER_ROLES = TRANSPORT_ROLES | {'admin', 'ratu'}

# Koloni pusat (ADR-005): admin/member aktif koloni ini punya akses lintas koloni.
CENTRAL_KOLONI_CODE = 'namlah_institute'

# ---------------------------------------------------------------- responses

def json_ok(data, status=200, headers=None):
    body = dict(data or {})
    body.setdefault('ok', True)
    merged = {'Cache-Control': 'no-store, max-age=0'}
    if headers:
        merged.update(headers)
    return request.make_json_response(body, headers=merged, status=status)


def json_error(status, error, **extra):
    return request.make_json_response({'ok': False, 'error': error, **extra}, headers={
        'Cache-Control': 'no-store, max-age=0',
    }, status=status)


def require_api_session():
    """Decorator: 401 bila tidak ada session. Pakai sebagai @require_api_session."""
    def outer(fn):
        def inner(*args, **kwargs):
            if getattr(request, 'session', None) and getattr(request.session, 'uid', None):
                return fn(*args, **kwargs)
            return json_error(401, 'Sesi tidak aktif. Login dulu.')
        inner.__name__ = getattr(fn, '__name__', 'decorated')
        return inner
    return outer


def no_store_headers():
    return {'Cache-Control': 'no-store, max-age=0'}


def read_json_body():
    try:
        raw = request.httprequest.get_data(cache=True) or b'{}'
        return json.loads(raw.decode('utf-8')) if raw.strip() else {}
    except Exception:
        return {}


def system_env():
    """Environment teknis eksplisit: ``request.env(user=2, su=True)``.

    Ini adalah perilaku lama ``service_env()`` — dipertahankan sebagai named
    primitive supaya pemanggil baru bisa menyatakan niatnya. HANYA untuk kode
    sistem/bridge yang memang butuh bypass ACL, bukan untuk akses actor.
    """
    env = request.env(user=2, su=True)
    main_company = env.ref('base.main_company', raise_if_not_found=False)
    return env.user.with_company(main_company.id).env if main_company else env


def _security_flag(name, default=False):
    """Flag ICP untuk kontrol keamanan; aman bila dipanggil di luar request."""
    try:
        env = getattr(request, 'env', None)
    except Exception:
        return default
    if env is None:
        return default
    try:
        return env['ir.config_parameter'].sudo().get_bool(name, default)
    except Exception:
        return default


def service_env():
    """Kompatibilitas 274 pemanggil lama; default tetap ``system_env()``.

    Dua flag mengatur migrasi bertahap tanpa menyunting semua pemanggil sekaligus:

    * ``namlah.security.tenant_shadow`` (default True) — log sekali per
      (uid, koloni) bila ada actor tenant yang masih melewati env teknis.
    * ``namlah.security.tenant_enforce`` (default False) — bila aktif, actor
      dengan kode koloni benar-benar memakai ``tenant_env()`` (tanpa ``su``).
      Akses yang ditolak ACL akan melempar AccessError (fail closed); matikan
      flag hanya lewat prosedur insiden yang tercatat.

    Rencana jangka panjang: ganti pemanggil per kelompok model ke
    ``tenant_env(actor)`` eksplisit, lalu hapus alias ini setelah flag enforce
    stabil dan seluruh ACL terverifikasi.
    """
    actor = None
    try:
        actor = get_actor()
    except Exception:
        actor = None
    code = (actor or {}).get('koloniCode') or ''
    if code and _security_flag(TENANT_ENFORCE_PARAM, False):
        return tenant_env(actor)
    if code and _security_flag(TENANT_SHADOW_PARAM, True):
        key = (actor.get('uid'), code)
        if key not in _SHADOW_REPORTED:
            _SHADOW_REPORTED.add(key)
            _logger.info(
                'tenant shadow: uid=%s koloni=%s masih memakai service_env(); '
                'tenant_env() tersedia untuk migrasi.', key[0], code,
            )
    return system_env()


# ADR-002 D1 / §11.1: koloni = `hr.department` + `x_namlah_koloni_code`
# + membership aktif — BUKAN `res.company`. Company yayasan hanya dipakai
# sebagai context company pembukuan tunggal (satu ledger).
#
# ADR-002 §7.5 (TRANSISI, sunset 2026-12-31 / 20.0.19.0.0): modul lama boleh
# menulis `company_id`/`company_ids` sebagai mirror entitas legal. Mirror ini
# DILARANG dipakai sebagai filter koloni aktif; yang dipakai adalah koloniCode
# actor, department, dan `x_namlah.membership` berstatus `active`.
_LEDGER_COMPANY_REF = 'base.main_company'
LEDGER_COMPANY_SUNSET = '2026-12-31 / 20.0.19.0.0'
TENANT_KOLONI_CONTEXT_KEYS = (
    'namlah_koloni_code',
    'namlah_allowed_koloni_codes',
    'namlah_koloni_department_ids',
    'namlah_active_membership_ids',
    'namlah_active_role_codes',
)


def _tenant_company(env, koloni_code=None):
    """ADR-002 D1: company pembukuan TUNGGAL untuk context company saja.

    `koloni_code` tetap diterima untuk kompatibilitas pemanggil lama, tetapi
    sengaja diabaikan: mencari company per koloni melanggar D1/§11.1.
    """
    company = env.sudo().ref(_LEDGER_COMPANY_REF, raise_if_not_found=False)
    return company or env.company


def _as_id(value):
    """Id numerik dari actor/record; 0 bila tidak bisa diparsing."""
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _tenant_koloni_scope(env, actor, koloni_code=None):
    """Scope kanonik actor: koloniCode + hr.department + membership aktif.

    Sengaja tidak menyentuh `res.company` (D1/§11.1/D6). Hasilnya dipakai
    `tenant_env()` sebagai context untuk domain/ACL koloni.
    """
    actor = actor or {}
    code = (koloni_code or actor.get('koloniCode') or '').strip()
    partner_id = _as_id(actor.get('partnerId'))
    codes = {code} if code else set()
    department_ids = set()
    membership_ids = set()
    role_codes = set()

    try:
        Member = env['x_namlah.membership'].sudo()
        member_fields = getattr(Member, '_fields', {})
        domain = []
        if partner_id and 'x_partner_id' in member_fields:
            domain.append(('x_partner_id', '=', partner_id))
        if 'x_status' in member_fields:
            domain.append(('x_status', '=', 'active'))
        if 'x_active' in member_fields:
            domain.append(('x_active', '=', True))
        if code and 'x_koloni_code' in member_fields:
            domain.append(('x_koloni_code', '=', code))
        for row in Member.search(domain, limit=100):
            membership_ids.add(row.id)
            row_code = (getattr(row, 'x_koloni_code', False) or '').strip()
            if row_code:
                codes.add(row_code)
            koloni_partner = getattr(row, 'x_koloni_partner_id', None)
            partner_code = (getattr(koloni_partner, 'x_namlah_koloni_code', False) or '').strip()
            if partner_code:
                codes.add(partner_code)
            department = getattr(row, 'x_department_id', None)
            if department:
                department_ids.add(department.id)
            role = (getattr(row, 'x_role_code', False) or '').strip().lower()
            if role:
                role_codes.add(role)
    except Exception:
        _logger.debug('scope membership aktif tidak tersedia', exc_info=True)

    try:
        Employee = env['hr.employee'].sudo()
        employee = Employee.search(
            [('partner_id', '=', partner_id)], limit=1) if partner_id else None
        department = getattr(employee, 'department_id', None)
        if department:
            department_ids.add(department.id)
            dept_code = (getattr(department, 'x_namlah_koloni_code', False) or '').strip()
            if dept_code:
                codes.add(dept_code)
    except Exception:
        _logger.debug('scope employee/department tidak tersedia', exc_info=True)

    try:
        Department = env['hr.department'].sudo()
        dept_fields = getattr(Department, '_fields', {})
        if 'x_namlah_koloni_code' in dept_fields and codes:
            domain = [('x_namlah_koloni_code', 'in', sorted(codes))]
            if 'x_namlah_status' in dept_fields:
                domain.append(('x_namlah_status', '=', 'active'))
            elif 'active' in dept_fields:
                domain.append(('active', '=', True))
            rows = Department.search(domain)
            department_ids.update(row.id for row in rows)
    except Exception:
        _logger.debug('scope department tidak tersedia', exc_info=True)

    return {
        'koloni_code': code,
        'allowed_koloni_codes': tuple(sorted(codes)),
        'department_ids': tuple(sorted(department_ids)),
        'membership_ids': tuple(sorted(membership_ids)),
        'role_codes': tuple(sorted(role_codes)),
    }


def tenant_env(actor):
    """Environment actor ADR-002 §11.1: ACL user, TANPA sudo.

    Company pembukuan tunggal (D1) HANYA menjadi context company. Scope data
    diambil dari `koloniCode` actor, `hr.department`, dan membership aktif —
    company_id/company_ids bukan pembeda koloni.
    """
    uid = (actor or {}).get('uid') or getattr(getattr(request, 'session', None), 'uid', None)
    if not uid:
        raise AccessError('Sesi tidak aktif.')
    env = request.env(user=uid)
    scope = _tenant_koloni_scope(env, actor)
    company = _tenant_company(env)
    if company:
        # ADR-002 §7.5 (transisi, sunset 2026-12-31): company_ids hanya
        # mengecek hak entitas legal, BUKAN filter koloni aktif (§11.1).
        allowed_ids = set(env.user.sudo().company_ids.ids)
        if company.id not in allowed_ids:
            raise AccessError('Company pembukuan tidak tersedia untuk akun ini.')
        env = env.user.with_company(company.id).env
    return env.with_context(**{
        'namlah_koloni_code': scope['koloni_code'],
        'namlah_allowed_koloni_codes': scope['allowed_koloni_codes'],
        'namlah_koloni_department_ids': scope['department_ids'],
        'namlah_active_membership_ids': scope['membership_ids'],
        'namlah_active_role_codes': scope['role_codes'],
    })


# ------------------------------------------------------- ADR-002 membership gate
SYNC_CONTEXT_KEY = 'namlah_skip_employee_partner_sync'
TEMPLATE_SEMUT = 'AKT-SEMUT-BARU-01'
TEMPLATE_KOLONI = 'AKT-KOLONI-BARU-01'

# ADR-002 D3: grup role hanya boleh diberikan setelah membership aktif.
ROLE_GROUP_XML = {
    'ratu': 'namlah_security.group_namlah_ratu',
    'admin': 'namlah_security.group_namlah_admin',
}
PENDING_ROLE_CODE = 'pending'


def _membership_is_active(row):
    """Satu-satunya definisi aktif: x_status=active DAN x_active bukan False."""
    if not row:
        return False
    status = str(getattr(row, 'x_status', False) or '').strip().lower()
    if status != 'active':
        return False
    return getattr(row, 'x_active', True) is not False


def _active_memberships(env, partner_id=None, user_id=None, limit=50):
    """Membership aktif kanonik; aman bila model/field belum terpasang."""
    partner_id = _as_id(partner_id)
    user_id = _as_id(user_id)
    try:
        Member = env['x_namlah.membership'].sudo()
    except Exception:
        return []
    try:
        fields_map = getattr(Member, '_fields', {})
        if 'x_status' not in fields_map:
            return Member
        domain = [('x_status', '=', 'active')]
        if 'x_active' in fields_map:
            domain.append(('x_active', '=', True))
        identity = []
        if partner_id:
            identity.append(('x_partner_id', '=', partner_id))
        if user_id:
            identity.append(('x_user_id', '=', user_id))
        if len(identity) > 1:
            domain += ['|', *identity]
        elif identity:
            domain += identity
        return Member.search(domain, limit=limit)
    except Exception:
        _logger.debug('membership aktif tidak tersedia', exc_info=True)
        return []


def ensure_namlah_employee(env, partner, semut_id, koloni_code,
                           role_code='member', department_id=False,
                           membership_id=False):
    """ADR-002 D2/D3: pastikan partner punya `hr.employee` kanonik.

    Aman bila `namlah_hr` belum terpasang (field check). Saat terpasang,
    `namlah_hr` melakukan mirror employee → partner. Role yang diminta
    (``role_code``) HANYA ditulis ke employee/partner bila ``membership_id``
    benar-benar aktif; sebelum itu mirror tetap ``member`` / nilai lama.
    """
    Employee = env['hr.employee'].sudo()
    fields_map = getattr(Employee, '_fields', {})
    if 'x_namlah_semut_id' not in fields_map:
        return None
    employee = Employee.search([('partner_id', '=', partner.id)], limit=1)
    if not employee and semut_id:
        employee = Employee.search(
            [('x_namlah_semut_id', '=', semut_id)], limit=1)
    # ADR-002 D2/D3: `x_membership_id` hanya boleh menunjuk membership aktif.
    # Banyak jalur membuat employee lebih awal (pending) lalu memutuskan;
    # penautan final dilakukan ulang setelah keputusan aktif. Jangan pernah
    # menautkan record pending lewat parameter ini.
    active_membership = None
    if membership_id and 'x_membership_id' in fields_map:
        try:
            Membership = env['x_namlah.membership'].sudo()
            row = Membership.browse(membership_id).exists()
            if _membership_is_active(row):
                active_membership = row
        except Exception:
            _logger.debug('gagal memvalidasi membership aktif untuk employee',
                          exc_info=True)
    old_role = ''
    if employee and 'x_namlah_role_code' in fields_map:
        old_role = (getattr(employee, 'x_namlah_role_code', False) or '').strip().lower()
    mirror_role = active_membership and (role_code or '').strip().lower() or old_role or 'member'
    vals = {
        'x_namlah_semut_id': semut_id or False,
        'x_namlah_role_code': mirror_role,
        'x_namlah_koloni_code': koloni_code or False,
    }
    if active_membership:
        vals['x_membership_id'] = active_membership.id or membership_id
    if 'partner_id' in fields_map:
        vals['partner_id'] = partner.id
    if department_id and 'department_id' in fields_map:
        vals['department_id'] = department_id
    if employee:
        employee.write(vals)
    else:
        create_vals = dict(vals)
        if 'name' in fields_map:
            create_vals['name'] = partner.name or semut_id or 'Semut'
        employee = Employee.create(create_vals)
    if (employee and 'x_namlah_employee_id' in getattr(partner, '_fields', {})
            and partner.x_namlah_employee_id != employee):
        target = partner.sudo()
        if hasattr(target, 'with_context'):
            target = target.with_context(**{SYNC_CONTEXT_KEY: True})
        target.write({'x_namlah_employee_id': employee.id})
    return employee


def request_membership(env, vals):
    """ADR-002 D3: permintaan membership pending via gate bila tersedia."""
    Membership = env['x_namlah.membership']
    payload = dict(vals or {})
    fn = getattr(Membership, 'request_semut', None)
    if fn:
        try:
            return fn(payload)
        except Exception:
            _logger.warning('request_semut gagal; pakai fallback pending',
                            exc_info=True)
    payload.setdefault('x_status', 'pending')
    payload.setdefault('x_active', False)
    return Membership.sudo().create(payload)


def decide_membership(env, membership, approved, note=''):
    """Keputusan Ratu/admin lewat aksi membership; kembalikan status akhir.

    Satu-satunya jalur yang sah adalah `action_approve`/`action_reject` pada
    model (fee/course/approval dihitung di sana). Bila aksi tidak tersedia,
    keputusan gagal tertutup: membership tetap menunggu, tanpa write langsung.
    """
    if not membership:
        return False
    # ADR-002 D3: satu-satunya jalur keputusan adalah aksi model. Bila modul
    # `namlah_membership` belum terpasang, jangan membuka bypass dengan write
    # langsung — keputusan gagal ditutup dan membership tetap menunggu.
    try:
        action_name = 'action_approve' if approved else 'action_reject'
        action = getattr(membership, action_name, None)
        if not action:
            _logger.warning(
                'ADR-002 D3: %s tidak tersedia; keputusan ditolak (tidak ada '
                'bypass write x_status)', action_name)
            return False
        action(note=note or '')
        return (getattr(membership, 'x_status', False) == 'active')
    except Exception:
        _logger.warning('Keputusan membership gagal', exc_info=True)
        return False


def promote_user_to_role(env, user, role_code, membership=None):
    """ADR-002 D3: grup role hanya setelah membership aktif (fail closed).

    Untuk role istimewa (Ratu/Admin) ``membership`` wajib diberikan dan
    aktif. Pemanggil tidak boleh memberikan grup berdasarkan role yang
    diminta sebelum ``decide_membership`` mengaktifkan membership.
    """
    if not user:
        return False
    role = (role_code or '').strip().lower()
    xml = ROLE_GROUP_XML.get(role)
    if xml and not _membership_is_active(membership):
        _logger.info('Grup %s ditunda: membership belum aktif', role)
        return False
    internal = env.ref('base.group_user', raise_if_not_found=False)
    if not internal:
        return False
    portal = env.ref('base.group_portal', raise_if_not_found=False)
    role_group = env.ref(xml, raise_if_not_found=False) if xml else None
    privileged = [
        group for group in (
            env.ref(name, raise_if_not_found=False)
            for name in ROLE_GROUP_XML.values()
        ) if group
    ]
    cmds = []
    for group in list(user.group_ids):
        if portal and (group == portal or portal in group.all_implied_ids):
            cmds.append((3, group.id))
        if group in privileged and group != role_group:
            cmds.append((3, group.id))
    if internal not in user.all_group_ids:
        cmds.append((4, internal.id))
    if role_group and role_group not in user.all_group_ids:
        cmds.append((4, role_group.id))
    if cmds:
        user.sudo().write({'group_ids': cmds})
    return True


def koloni_domain(actor, field='x_koloni_code'):
    """Domain Odoo yang membatasi record ke koloni actor.

    Admin lintas-koloni mendapat domain kosong (tidak dibatasi). Actor tanpa
    koloni mendapat domain mustahil — deny-by-default, bukan kebocoran global.
    """
    code = (actor or {}).get('koloniCode') or ''
    if not code:
        return [] if is_admin(actor) else [(field, '=', False)]
    return [(field, '=', code)]


def assert_koloni_scope(actor, koloni_code):
    """Raise AccessError bila actor tidak boleh mengakses koloni_code.

    Ratu/admin diizinkan lintas koloni; member hanya koloninya sendiri.
    Mengembalikan kode koloni yang sudah dinormalisasi.
    """
    if not actor:
        raise AccessError('Sesi tidak terhubung ke partner koloni.')
    wanted = (koloni_code or '').strip()
    if not wanted:
        raise ValueError('koloniCode wajib diisi.')
    if is_ratu_or_admin(actor):
        return wanted
    if (actor.get('koloniCode') or '').strip() != wanted:
        raise AccessError('Anda tidak memiliki akses ke koloni ini.')
    return wanted


def _origin_of(url):
    """Normalkan URL menjadi origin ``scheme://host[:port]`` (tanpa path)."""
    try:
        parts = urlsplit((url or '').strip())
        if parts.scheme and parts.netloc:
            return f'{parts.scheme.lower()}://{parts.netloc.lower()}'
    except ValueError:
        pass
    return ''


def _configured_origins(env):
    raw = env['ir.config_parameter'].sudo().get_str(ALLOWED_ORIGINS_PARAM, '') or ''
    return [item for part in raw.replace('\n', ',').replace(' ', ',').split(',')
            for item in [_origin_of(part)] if item]


def origin_allowed(request):
    """Cek Origin/Referer terhadap allowlist IR config parameter.

    Sumber allowlist: ``namlah.security.allowed_origins`` (comma/newline
    separated). Default selalu mencakup same-origin request dan origin aplikasi
    web (``namlah.web_base_url``, fallback https://namlah.lokal.or.id).

    Request tanpa Origin/Referer (klien non-browser, mis. Flutter) diterima —
    primitive ini hanya memvalidasi header yang memang dikirim browser.
    """
    req = request
    http_request = getattr(req, 'httprequest', None)
    headers = getattr(http_request, 'headers', {}) or {}

    def header(name):
        value = headers.get(name)
        if value is None:
            value = headers.get(name.lower())
        return value or ''

    candidate = _origin_of(header('Origin')) or _origin_of(header('Referer'))
    if not candidate:
        return True

    allowed = set()
    env = getattr(req, 'env', None)
    if env is not None:
        try:
            allowed.update(_configured_origins(env))
            app_url = env['ir.config_parameter'].sudo().get_str(
                WEB_BASE_URL_PARAM, DEFAULT_APP_ORIGIN)
        except Exception:
            app_url = DEFAULT_APP_ORIGIN
    else:
        app_url = DEFAULT_APP_ORIGIN
    same_origin = _origin_of(getattr(http_request, 'host_url', ''))
    if same_origin:
        allowed.add(same_origin)
    allowed.add(_origin_of(app_url) or DEFAULT_APP_ORIGIN)

    return '*' in allowed or candidate in allowed


def ensure_external_id(module, name, model, res_id):
    """Idempotensi gaya ir.model.data untuk objek yang dibuat gateway."""
    env = service_env()
    row = env['ir.model.data'].search([
        ('module', '=', module),
        ('name', '=', name),
        ('model', '=', model),
    ], limit=1)
    if row:
        return row.res_id
    env['ir.model.data'].create({
        'module': module,
        'name': name,
        'model': model,
        'res_id': res_id,
        'noupdate': True,
    })
    return res_id


def resolve_external_id(module, name, model):
    env = service_env()
    row = env['ir.model.data'].search([
        ('module', '=', module),
        ('name', '=', name),
        ('model', '=', model),
    ], limit=1)
    return row.res_id if row else None


def upsert_koloni_partner(koloni_code, wilayah_code=''):
    env = service_env()
    partner = env['res.partner'].search([
        ('x_namlah_is_koloni', '=', True),
        ('x_namlah_koloni_code', '=', koloni_code),
    ], limit=1)
    if partner:
        return partner
    partner = env['res.partner'].create({
        'name': f'Koloni {koloni_code}',
        'ref': koloni_code,
        'is_company': True,
        'x_namlah_koloni_code': koloni_code,
        'x_lokal_wilayah_code': wilayah_code or '',
        'x_namlah_partner_kind': 'koloni',
        'x_namlah_is_koloni': True,
    })
    ensure_external_id('namlah_partner', f'koloni_{koloni_code}'.lower().replace(' ', '_'), 'res.partner', partner.id)
    return partner


KASIR_TEMPLATE_CODE = 'cashier_transaction_flow'


def ensure_cashier_project_task(env, koloni_code, semut_id, wilayah=''):
    """Idempoten: project + "semut kasir" di template cashier_transaction_flow.

    Dipanggil saat role kasir/agen disetujui DAN saat transaksi kasir dibuat.
    Kunci idempotensi: ``cashier_task.{koloni}.{semut_id}``. Aman diulang.
    """
    koloni_code = (koloni_code or '').strip()
    semut_id = (semut_id or '').strip()
    if not koloni_code or not semut_id:
        return None, None

    project = env['project.project'].search([
        ('x_namlah_template_code', '=', KASIR_TEMPLATE_CODE),
        ('x_namlah_koloni_code', '=', koloni_code),
    ], limit=1)
    if not project:
        project = env['project.project'].namlah_ensure_project({
            'name': f'Kasir {koloni_code}',
            'x_namlah_koloni_code': koloni_code,
            'x_lokal_wilayah_code': (wilayah or '').strip(),
            'x_namlah_source_app': 'namlah-kasir',
            'x_namlah_template_code': KASIR_TEMPLATE_CODE,
            'x_namlah_plan_code': f'{KASIR_TEMPLATE_CODE}.{koloni_code}',
        })

    plan_code = f'cashier_task.{koloni_code}.{semut_id}'
    task = env['project.task'].search([
        ('x_namlah_template_code', '=', KASIR_TEMPLATE_CODE),
        ('x_namlah_plan_code', '=', plan_code),
    ], limit=1)
    if not task:
        task = env['project.task'].namlah_create_mission({
            'name': f'Kasir {semut_id}',
            'project_id': project.id,
            'x_namlah_semut_id': semut_id,
            'x_namlah_role_code': 'kasir',
            'x_namlah_koloni_code': koloni_code,
            'x_namlah_source_app': 'namlah-kasir',
            'x_namlah_template_code': KASIR_TEMPLATE_CODE,
            'x_namlah_plan_code': plan_code,
            'x_namlah_mobile_status': 'synced',
            'x_namlah_proof_status': 'submitted',
        })
    return project, task


def get_db(fallback='namlah'):
    """Nama database Odoo yang aktif (single-db pilot; bisa di-override via ICP)."""
    try:
        cfg = request.env['ir.config_parameter'].sudo().get_str('namlah.db', '')
        if cfg:
            return cfg
    except Exception:
        pass
    return request.db or fallback


PIN_CREDENTIAL_MODEL = 'namlah.pin.credential'
RATE_LIMIT_MODEL = 'namlah.rate.limit'


def _security_env(env=None):
    """Env eksplisit (dipakai model/test) atau request.env dari controller."""
    if env is not None:
        return env
    try:
        return request.env
    except Exception:
        return None


def pin_pepper(env=None):
    """Pepper legacy. HARUS sama dengan yang dipakai saat PIN di-seed."""
    env = _security_env(env)
    cfg = ''
    if env is not None:
        cfg = env['ir.config_parameter'].sudo().get_str('namlah.pin_pepper', '') or ''
    base = cfg.strip() or 'namlah'
    return f'{base}:pin:'


def hash_pin(pin, env=None):
    """Hash PIN legacy (SHA-256 + pepper). Dipertahankan untuk kompatibilitas."""
    return hashlib.sha256((pin_pepper(env) + str(pin)).encode('utf-8')).hexdigest()


def _clear_legacy_pin(env, uid, force=False):
    """Hapus ICP PIN lama hanya saat cleanup eksplisit/cutoff.

    Selama masa transisi hash lama sengaja dipertahankan supaya rollback bisa
    memakai kembali verifikasi legacy. Flag `namlah.pin.legacy_cleanup` default
    False; `force=True` dipakai untuk aksi user `clear_pin`.
    """
    if not force and not _security_flag(LEGACY_PIN_CLEANUP_PARAM, False):
        return False
    key = f'namlah.pin.{uid}'
    # ACL: technical rate-limit/credential store
    param = env['ir.config_parameter'].sudo().search([('key', '=', key)], limit=1)
    if param:
        param.unlink()
        return True
    return False


def pin_enabled(env, uid):
    """True bila ada kredensial KDF maupun PIN legacy yang belum ter-upgrade."""
    env = _security_env(env)
    if env is None or not uid:
        return False
    if env[PIN_CREDENTIAL_MODEL].sudo().search_count([('user_id', '=', uid)]):
        return True
    return bool(env['ir.config_parameter'].sudo().get_str(f'namlah.pin.{uid}', '') or '')


def set_pin(env, uid, pin):
    """Simpan PIN memakai scrypt + salt acak per user; hapus ICP legacy."""
    env = _security_env(env)
    if env is None or not uid or not pin:
        return False
    # ACL: technical rate-limit/credential store
    credentials = env[PIN_CREDENTIAL_MODEL].sudo()
    values = credentials.make_values(uid, pin)
    existing = credentials.search([('user_id', '=', uid)], limit=1)
    if existing:
        existing.write(values)
    else:
        credentials.create(values)
    _clear_legacy_pin(env, uid)
    return True


def verify_pin(env, uid, pin):
    """Verifikasi PIN KDF; fallback legacy + opportunistic upgrade sekali cocok."""
    env = _security_env(env)
    if env is None or not uid or not pin:
        return False
    # ACL: technical rate-limit/credential store
    credentials = env[PIN_CREDENTIAL_MODEL].sudo()
    row = credentials.search([('user_id', '=', uid)], limit=1)
    if row:
        return row.match_pin(pin)
    stored = env['ir.config_parameter'].sudo().get_str(f'namlah.pin.{uid}', '') or ''
    if not stored:
        return False
    if not hmac.compare_digest(stored, hash_pin(pin, env=env)):
        return False
    # PIN legacy terbukti benar → tulis ulang ke KDF dan buang ICP legacy.
    set_pin(env, uid, pin)
    return True


def clear_pin(env, uid):
    """Hapus kredensial KDF dan sisa PIN legacy untuk `uid`."""
    env = _security_env(env)
    if env is None or not uid:
        return False
    # ACL: technical rate-limit/credential store
    env[PIN_CREDENTIAL_MODEL].sudo().search([('user_id', '=', uid)]).unlink()
    _clear_legacy_pin(env, uid, force=True)
    return True


def rate_check(scope, identifier, ip, limit, window, env=None):
    """True bila percobaan berikutnya masih diizinkan (DB-backed, multi-worker)."""
    env = _security_env(env)
    if env is None:
        return False
    try:
        limit = int(limit)
        window = int(window)
    except (TypeError, ValueError):
        return False
    if limit <= 0 or window <= 0:
        return False
    since = fields.Datetime.to_string(fields.Datetime.now() - timedelta(seconds=window))
    # ACL: technical rate-limit/credential store
    used = env[RATE_LIMIT_MODEL].sudo().count_since(scope, identifier, ip, since)
    return used < limit


def rate_record(scope, identifier, ip, metadata=None, env=None):
    """Catat satu percobaan; identifier/IP di-HMAC di sisi model."""
    env = _security_env(env)
    if env is None:
        return None
    # ACL: technical rate-limit/credential store
    return env[RATE_LIMIT_MODEL].sudo().record(scope, identifier, ip, metadata=metadata)


# ---------------------------------------------------------------- actor

def _request_env():
    try:
        return getattr(request, 'env', None)
    except Exception:
        return None


def _actor_is_system_admin(actor):
    """Hanya `base.group_system` (atau flag dari get_actor) yang admin eksplisit."""
    if not actor:
        return False
    if actor.get('systemAdmin') is True:
        return True
    uid = _as_id(actor.get('uid'))
    env = _request_env()
    if not uid or env is None:
        return False
    try:
        user = env['res.users'].sudo().browse(uid).exists()
        return bool(user and user.has_group('base.group_system'))
    except Exception:
        return False


def _verified_active_roles(actor):
    """Role actor dari membership aktif kanonik — bukan mirror partner."""
    if not actor:
        return frozenset()
    if _actor_is_system_admin(actor):
        return frozenset({'admin'})
    env = _request_env()
    if env is None:
        return frozenset()  # fail closed: actor.roleCode tidak dipercaya
    rows = _active_memberships(
        env,
        partner_id=actor.get('partnerId'),
        user_id=actor.get('uid'),
    )
    roles = set()
    for row in rows:
        code = (getattr(row, 'x_role_code', False) or '').strip().lower()
        if code:
            roles.add(code)
    return frozenset(roles)


def _membership_koloni_code(row):
    koloni = getattr(row, 'x_koloni_partner_id', None)
    return (
        (getattr(koloni, 'x_namlah_koloni_code', False) or '').strip()
        or (getattr(row, 'x_koloni_code', False) or '').strip()
    )


def _rows_have_central_access(rows):
    return any(_membership_koloni_code(row) == CENTRAL_KOLONI_CODE for row in rows or [])


def is_central_actor(actor, env=None):
    """True bila actor punya akses lintas-koloni (ADR-005).

    Pusat: system admin (`base.group_system`) atau membership aktif di koloni
    `namlah_institute`. Akses ini memberi visibilitas/data lintas seluruh
    koloni; actor non-pusat tetap dibatasi koloni sendiri + aliansi approved.
    """
    if not actor:
        return False
    if actor.get('centralAccess') is True or actor.get('systemAdmin') is True:
        return True
    env = env or _request_env()
    if env is None:
        return False
    uid = actor.get('uid')
    try:
        user = env['res.users'].sudo().browse(uid).exists()
        if user and user.has_group('base.group_system'):
            return True
    except Exception:
        pass
    rows = _active_memberships(
        env,
        partner_id=actor.get('partnerId'),
        user_id=uid,
        limit=50,
    )
    return _rows_have_central_access(rows)


def ally_koloni_codes(env, koloni_code):
    """Kode koloni sendiri + mitra aliansi approved (dua arah)."""
    code = (koloni_code or '').strip()
    if not code:
        return set()
    codes = {code}
    try:
        Link = env['x_namlah.koloni.link'].sudo()
    except Exception:
        return codes
    links = Link.search([
        ('x_status', '=', 'approved'),
        '|',
        ('x_from_koloni_code', '=', code),
        ('x_to_koloni_code', '=', code),
    ])
    for link in links:
        for other in (getattr(link, 'x_from_koloni_code', False), getattr(link, 'x_to_koloni_code', False)):
            other = (other or '').strip()
            if other:
                codes.add(other)
    return codes


def actor_koloni_scope_codes(actor, env=None):
    """Set koloni yang boleh dilihat actor; None = semua koloni (pusat)."""
    env = env or _request_env()
    if is_central_actor(actor, env=env):
        return None
    code = (actor or {}).get('koloniCode') or ''
    if not code:
        return set()
    return ally_koloni_codes(env, code)


def koloni_code_in_scope(koloni_code, scope_codes):
    """True bila kode koloni diizinkan oleh scope. scope_codes None = pusat."""
    if scope_codes is None:
        return True
    code = (koloni_code or '').strip()
    if not code:
        return False
    return code in scope_codes


def get_actor():
    """Actor dari session saat ini (ADR-002 D3, ADR-005 scope pusat).

    Semut-ID/role-ID hanya diakui bila ada membership aktif. Role actor
    diambil dari membership aktif kanonik; mirror partner hanya dipakai
    untuk memilih salah satu role aktif yang cocok. User login biasa tanpa
    membership aktif mendapat ``semutId=''`` dan ``roleCode='pending'``.
    Administrator sistem (`base.group_system`) tetap admin eksplisit lewat
    ``systemAdmin=True`` dan mendapat ``centralAccess=True`` (ADR-005).
    Membership aktif di koloni pusat (`namlah_institute`) juga mendapat
    ``centralAccess=True``.
    """
    uid = request.session.uid
    if not uid:
        return None
    env = request.env
    user = env['res.users'].sudo().browse(uid).exists()
    if not user:
        return None
    partner = user.partner_id
    koloni_code = (partner.x_namlah_koloni_code or '').strip()
    mirror_role = (partner.x_namlah_role_code or '').strip().lower()
    rows = _active_memberships(env, partner_id=partner.id, user_id=uid)
    system_admin = user.has_group('base.group_system')
    if system_admin:
        return {
            'uid': uid,
            'login': user.login,
            'partnerId': partner.id,
            'semutId': '',
            'koloniCode': koloni_code,
            'wilayahCode': (partner.x_lokal_wilayah_code or '').strip(),
            'roleCode': 'admin',
            'systemAdmin': True,
            'centralAccess': True,
            'name': partner.name or user.login,
        }
    if not rows:
        # Tanpa membership aktif, Semut-ID tidak diakui — walau mirror partner
        # mengandung nilai lama. Role tetap 'pending' sampai ada keputusan.
        if not koloni_code:
            return None
        return {
            'uid': uid,
            'login': user.login,
            'partnerId': partner.id,
            'semutId': '',
            'koloniCode': koloni_code,
            'wilayahCode': (partner.x_lokal_wilayah_code or '').strip(),
            'roleCode': PENDING_ROLE_CODE,
            'centralAccess': False,
            'name': partner.name or user.login,
        }
    # Utamakan role aktif yang sama dengan mirror; bila tidak ada, role aktif
    # yang koloninya cocok; terakhir, salah satu role aktif (terbaru).
    chosen = next((row for row in rows
                   if (getattr(row, 'x_role_code', False) or '').strip().lower() == mirror_role), None)
    if chosen is None:
        chosen = next((row for row in rows
                       if (getattr(row, 'x_koloni_code', False) or '').strip() == koloni_code), None)
    chosen = chosen or rows[0]
    role = (getattr(chosen, 'x_role_code', False) or '').strip().lower() or PENDING_ROLE_CODE
    return {
        'uid': uid,
        'login': user.login,
        'partnerId': partner.id,
        'semutId': (getattr(chosen, 'x_semut_id', False) or '').strip(),
        'koloniCode': (getattr(chosen, 'x_koloni_code', False) or '').strip() or koloni_code,
        'wilayahCode': (partner.x_lokal_wilayah_code or '').strip(),
        'roleCode': role,
        'membershipId': chosen.id,
        'centralAccess': _rows_have_central_access(rows),
        'name': partner.name or user.login,
    }


# ------------------------------------------------ template / SOP work guard
# Setiap mutasi API menuntut template aktif untuk menu sumber route.
# Template umum `x_menu_code='*'` dipakai bila menu belum punya template khusus.
MENU_ROUTE_MAP = {
    '/api/account': 'akun-saya',
    '/api/activity': 'aktivitas',
    '/api/activity/access': 'aktivitas',
    '/api/activity/templates': 'aktivitas',
    '/api/admin': 'akun-saya',
    '/api/akademi': 'pustaka',
    '/api/buyers': 'kasir',
    '/api/cashier': 'kasir',
    '/api/checkout': 'katalog-koloni',
    '/api/colonies': 'koloni',
    '/api/discuss': 'komunitas',
    '/api/driver': 'paket',
    '/api/forum': 'komunitas',
    '/api/iot': 'cctv-kios',
    '/api/jastip': 'katalog-jastip',
    '/api/koloni': 'koloni',
    '/api/kurasi': 'kurasi-katalog',
    '/api/livekit': 'komunitas',
    '/api/messages': 'komunitas',
    '/api/missions': 'misi-namlah',
    '/api/partners': 'akun-saya',
    '/api/pinjam': 'pustaka',
    '/api/products': 'toko',
    '/api/projects': 'aktivitas',
    '/api/pustaka': 'pustaka',
    '/api/qr': 'qr-namlah',
    '/api/ratu': 'validasi-produk',
    '/api/roles': 'akun-saya',
    '/api/semut': 'akun-saya',
    '/api/social': 'komunitas',
    '/api/store': 'toko',
    '/api/survey': 'survey',
    '/api/tasks': 'aktivitas',
    '/api/trace': 'tracing-namlah',
    '/api/transport': 'transportasi',
    '/api/umkm': 'toko',
    '/api/wallet': 'e-wallet',
    '/api/whatsapp': 'log-whatsapp',
}
# Route onboarding/login tidak boleh terkena gate template (tidak bisa login
# kalau belum punya template). Semua route lain mengikuti aturan template.
MUTATION_ALLOWLIST = ('/api/auth', '/api/odoo')
# Pelaksanaan lapangan: actor wajib memiliki tugas aktif yang dicetak template.
FIELD_EXECUTION_PREFIXES = (
    '/api/driver/', '/api/survey/', '/api/products/submissions',
    '/api/cashier/', '/api/transport/', '/api/iot/',
)
# Endpoint pengajuan akses sengaja membawa `model`/`resId`/`operation` di body.
# Guard level-record dilewati di sini (guard template tetap berlaku).
_RECORD_ACCESS_EXEMPT_PREFIXES = ('/api/activity/access',)
_GUARD_MUTATING = frozenset({'POST', 'PUT', 'PATCH', 'DELETE'})
_ACCESS_DENIED_MESSAGE = 'Ajukan lewat Aktivitas/Misi Namlah.'
_PATH_PARAM_RE = re.compile(r'<(?:(?P<conv>[^:<>]+):)?(?P<name>[^<>]+)>')


def _menu_code_for_rule(rule):
    """Petakan rule Odoo ke slug menu superapp; jatuh ke '*' bila tak dikenal."""
    for prefix in sorted(MENU_ROUTE_MAP, key=len, reverse=True):
        if rule.startswith(prefix):
            return MENU_ROUTE_MAP[prefix]
    return '*'


def _coerce_int(value):
    """Angka dari query/body/route; 0 bila tidak bisa diparsing."""
    if value in (None, '', False):
        return 0
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return 0


def _request_path_params(rule):
    """Ambil parameter path Odoo (`<int:task_id>`) dari URL aktual."""
    try:
        path = str(request.httprequest.path or '')
    except Exception:
        return {}
    parts = []
    pos = 0
    for match in _PATH_PARAM_RE.finditer(str(rule or '')):
        parts.append(re.escape(str(rule)[pos:match.start()]))
        name = match.group('name')
        converter = match.group('conv') or 'string'
        parts.append(
            f'(?P<{name}>\\d+)' if converter == 'int' else f'(?P<{name}>[^/]+)'
        )
        pos = match.end()
    parts.append(re.escape(str(rule)[pos:]))
    found = re.match('^' + ''.join(parts) + '$', path)
    return found.groupdict() if found else {}


def _request_record_access_context(rule):
    """Kumpulkan konteks record dari query, body JSON, dan parameter path."""
    context = {}
    try:
        query = dict(getattr(request, 'params', {}) or {})
    except Exception:
        query = {}
    body = read_json_body()
    if not isinstance(body, dict):
        body = {}

    def put(mapping, target, *names):
        for name in names:
            value = mapping.get(name)
            if value not in (None, '', False):
                context[target] = value
                return

    # Body menang atas query string (nilai akhir yang dikirim klien).
    for source in (query, body):
        put(source, 'templateCode', 'templateCode', 'template_code')
        put(source, 'templateId', 'templateId', 'template_id')
        put(source, 'taskId', 'taskId', 'task_id')
        put(source, 'model', 'model')
        put(source, 'resId', 'resId', 'res_id')
        put(source, 'operation', 'operation')

    for key, value in _request_path_params(rule).items():
        lowered = str(key).lower()
        if lowered in ('task_id', 'taskid', 'mission_id', 'missionid'):
            context['taskId'] = value
        elif lowered in ('template_id', 'templateid'):
            context.setdefault('templateId', value)
        elif lowered.endswith('_id') or lowered.endswith('id'):
            context.setdefault('resId', value)
    return context


def _record_ratu_access(env, actor, template, template_code, model, res_id,
                        operation, role_code, koloni_code):
    """Tulis satu grant idempoten untuk Ratu/admin (audit, bukan bypass diam)."""
    if not (model and res_id and operation):
        return None
    return env['x_namlah.data_access'].sudo()._namlah_record_ratu_access(
        actor=actor,
        template=template,
        template_code=template_code,
        model=model,
        res_id=res_id,
        operation=operation,
        role_code=role_code,
        koloni_code=koloni_code,
    )


def _record_access_decision(actor, template=None, context=None, record=True):
    """Putuskan akses record: ratu → task aktif → grant → ditolak.

    Mengembalikan ``None`` bila request tidak membawa konteks record, sehingga
    guard generik tidak mengubah perilaku mutasi tanpa identifier.
    """
    ctx = dict(context or {})
    if not actor:
        return {'allowed': False, 'source': 'none', 'reason': 'Sesi tidak valid.'}

    env = service_env()
    template_model = env['x_namlah.work.template'].sudo()
    tpl = template
    template_code = str(ctx.get('templateCode') or '').strip()
    if tpl is None:
        template_id = _coerce_int(ctx.get('templateId'))
        if template_id:
            tpl = template_model.browse(template_id).exists()
        elif template_code:
            tpl = template_model.search([('x_code', '=', template_code)], limit=1)
    if tpl:
        template_code = tpl.x_code or template_code

    task_id = _coerce_int(ctx.get('taskId'))
    model = str(ctx.get('model') or '').strip()
    res_id = _coerce_int(ctx.get('resId'))
    operation = str(ctx.get('operation') or '').strip().lower()
    # Mutasi bertaut misi tanpa model eksplisit dicatat sebagai project.task.
    if task_id and not model:
        model = 'project.task'
        res_id = res_id or task_id

    if not template_code or not (task_id or (model and res_id and operation)):
        return None

    partner_id = _coerce_int(actor.get('partnerId'))
    uid = _coerce_int(actor.get('uid'))
    role_code = (actor.get('roleCode') or '').strip().lower()
    koloni_code = (actor.get('koloniCode') or '').strip()

    if is_ratu_or_admin(actor):
        if record:
            try:
                _record_ratu_access(
                    env, actor, tpl, template_code, model, res_id, operation,
                    role_code, koloni_code,
                )
            except Exception:
                _logger.exception('Gagal mencatat akses Ratu/admin; akses tetap diizinkan.')
        return {'allowed': True, 'source': 'ratu', 'reason': ''}

    # Level 2: actor harus punya tugas aktif dari template yang sama.
    if task_id or (model == 'project.task' and res_id):
        domain = [('x_namlah_template_code', '=', template_code)]
        if task_id:
            domain.append(('id', '=', task_id))
        elif res_id:
            domain.append(('id', '=', res_id))
        if role_code:
            domain.append(('x_namlah_role_code', '=', role_code))
        if koloni_code:
            domain.append(('x_namlah_koloni_code', '=', koloni_code))
        actor_domain = []
        if partner_id:
            actor_domain.append(('x_namlah_actor_partner_id', '=', partner_id))
        if uid:
            actor_domain.append(('user_ids', 'in', [uid]))
        if actor_domain:
            # (actor_partner = actor) OR (actor_user ikut ditugaskan)
            domain = ['|'] * (len(actor_domain) - 1) + actor_domain + domain
        domain += [
            '|', ('stage_id', '=', False), ('stage_id.fold', '=', False),
            '|', ('x_namlah_proof_status', '=', False),
            ('x_namlah_proof_status', 'not in', ('required', 'pending')),
        ]
        if env['project.task'].sudo().search_count(domain, limit=1):
            return {'allowed': True, 'source': 'task', 'reason': ''}

    # Level 3: grant yang masih berlaku untuk actor/role/koloni ini.
    if model and res_id and operation:
        access_domain = [
            ('x_state', '=', 'granted'),
            ('x_model', '=', model),
            ('x_res_id', '=', res_id),
            ('x_operation', '=', operation),
            ('x_partner_id', '=', partner_id),
        ]
        if tpl:
            access_domain.append(('x_template_id', '=', tpl.id))
        elif template_code:
            access_domain.append(('x_template_id.x_code', '=', template_code))
        if role_code:
            access_domain.append(('x_role_code', '=', role_code))
        if koloni_code:
            access_domain.append(('x_koloni_code', '=', koloni_code))
        access_domain += [
            '|', ('x_expires_at', '=', False),
            ('x_expires_at', '>', fields.Datetime.now()),
        ]
        if env['x_namlah.data_access'].sudo().search_count(access_domain, limit=1):
            return {'allowed': True, 'source': 'grant', 'reason': ''}

    decision = {'allowed': False, 'source': 'none', 'reason': _ACCESS_DENIED_MESSAGE}
    if record:
        try:
            env['x_namlah.data_access'].sudo()._namlah_publish_access_event(
                None, 'access.denied', actor, {
                    'templateCode': template_code,
                    'model': model,
                    'resId': res_id,
                    'operation': operation,
                    'reason': decision['reason'],
                },
            )
        except Exception:
            _logger.exception('Gagal menulis event penolakan akses.')
    return decision


def record_access_allowed(actor, template=None, context=None, record=True):
    """Bool untuk guard; ``None`` bila konteks record tidak tersedia."""
    decision = _record_access_decision(
        actor, template=template, context=context, record=record,
    )
    return None if decision is None else bool(decision['allowed'])


def record_access_check(actor, template=None, context=None, record=True):
    """Respons kanonik `/api/activity/access/check`."""
    return _record_access_decision(
        actor, template=template, context=context, record=record,
    ) or {
        'allowed': False,
        'source': 'none',
        'reason': _ACCESS_DENIED_MESSAGE,
    }


def menu_template_guard(rule, methods):
    """Return respons 403 bila mutasi belum memiliki template/SOP aktif.

    Level 1 (semua mutasi): template aktif harus ada untuk menu tersebut.
    Level 1b (mutasi dengan identifier): actor harus punya tugas aktif atau
    grant yang masih berlaku untuk record yang disentuh.
    Level 2 (pelaksanaan lapangan): actor harus punya tugas aktif hasil
    template bila template menandai `x_require_active_task`.
    """
    if not _GUARD_MUTATING.intersection({str(m).upper() for m in (methods or ())}):
        return None
    if any(str(rule).startswith(prefix) for prefix in MUTATION_ALLOWLIST):
        return None
    actor = get_actor()
    if not actor:
        return None  # otorisasi sesi ditangani handler masing-masing
    try:
        env = service_env()
        menu_code = _menu_code_for_rule(rule)
        rows = env['x_namlah.work.template'].sudo().search([
            ('x_active', '=', True),
            ('x_menu_code', 'in', [menu_code, '*']),
        ], order='x_sequence, id')
        template = next((row for row in rows if row.x_menu_code == menu_code), None)
        template = template or (rows[:1] and rows[0])
        if not template:
            return json_error(403, (
                f'Menu {menu_code} belum memiliki template/SOP aktif. '
                'Minta Ratu/platform menyiapkan template terlebih dahulu.'
            ))

        # Enforcemen level-record berlaku untuk semua mutasi yang menyentuh
        # identifier. Endpoint /api/activity/access dikecualikan karena body
        # `model`/`resId`/`operation`-nya memang sedang mengajukan akses.
        if not any(str(rule).startswith(prefix)
                   for prefix in _RECORD_ACCESS_EXEMPT_PREFIXES):
            allowed = record_access_allowed(
                actor, template, _request_record_access_context(rule),
            )
            if allowed is False:
                _logger.warning(
                    'Akses ditolak untuk %s oleh actor %s', rule, actor.get('semutId'),
                )
                return json_error(403, _ACCESS_DENIED_MESSAGE)

        if not template.x_require_active_task:
            return None
        if not any(str(rule).startswith(p) for p in FIELD_EXECUTION_PREFIXES):
            return None
        if is_ratu_or_admin(actor):
            return None
        role = (actor.get('roleCode') or '').lower()
        roles = [part.strip().lower() for part in (template.x_role_code or '').split(',') if part.strip()]
        domain = [('x_namlah_template_code', '=', template.x_code)]
        if roles:
            domain.append(('x_namlah_role_code', 'in', roles))
        if actor.get('koloniCode'):
            domain.append(('x_namlah_koloni_code', '=', actor['koloniCode']))
        tasks = env['project.task'].sudo().search(domain, limit=50)
        active = [
            task for task in tasks
            if not (task.stage_id and task.stage_id.fold)
            and (task.x_namlah_proof_status or 'none') not in ('required', 'pending')
        ]
        if not active:
            return json_error(403, (
                f'Anda belum memiliki tugas aktif dari template {template.x_code}. '
                'Ambil tugas di Aktivitas/Misi Namlah sebelum bekerja di lapangan.'
            ))
    except Exception:
        _logger.exception('Gagal memeriksa template/SOP untuk %s; menolak (fail closed).', rule)
        return json_error(503, 'Pemeriksaan template/SOP sedang tidak tersedia.')
    return None


def is_ratu_or_admin(actor):
    """Ratu/Admin harus dibuktikan membership aktif atau system admin."""
    if not actor:
        return False
    if _actor_is_system_admin(actor):
        return True
    return bool(_verified_active_roles(actor) & {'ratu', 'admin'})


def is_admin(actor):
    """Admin = membership aktif ber-role admin ATAU superuser `base.group_system`."""
    if not actor:
        return False
    if _actor_is_system_admin(actor):
        return True
    return 'admin' in _verified_active_roles(actor)


def actor_has_active_membership(actor, env=None):
    if not actor:
        return False
    if _actor_is_system_admin(actor):
        return True
    env = env or _request_env()
    if env is None:
        return False
    rows = _active_memberships(
        env,
        partner_id=actor.get('partnerId'),
        user_id=actor.get('uid'),
        limit=1,
    )
    return bool(rows)


def koloni_or_admin(actor, field='x_koloni_code'):
    """Domain koloni: admin atau akses pusat (ADR-005) -> tidak dibatasi."""
    if is_admin(actor) or is_central_actor(actor):
        return []
    return [(field, '=', actor['koloniCode'])]


def jastip_paid_total(so):
    """Total transaksi pembayaran berstatus `done` (non-refund) yang tertaut ke SO.

    Dipakai sebagai sumber kebenaran "lunas" untuk guard prepaid jastip —
    transaksi refund (Xendit) juga berstatus `done` dan dikecualikan di sini.
    """
    env = service_env()
    domain = [('sale_order_ids', 'in', [so.id]), ('state', '=', 'done')]
    try:
        txs = env['payment.transaction'].search(domain + [('operation', '!=', 'refund')])
    except Exception:  # sebagian instalasi tidak punya field `operation`
        txs = env['payment.transaction'].search(domain)
    return sum(txs.mapped('amount') or [])


def koloni_or_global(actor, field='x_koloni_code'):
    """Admin/pusat -> semua. Lainnya -> koloni sendiri ATAU jastip global.

    Hanya submission *jastip* nasional (mis. katalog toko eksternal MR DIY) yang
    dibuat tanpa koloni yang boleh terlihat lintas-koloni; submission tanpa
    koloni dari jenis lain TIDAK ikut bocor.
    """
    if is_admin(actor) or is_central_actor(actor):
        return []
    return ['|', (field, '=', actor['koloniCode']),
            '&', ('x_kind', '=', 'jastip'), '|', (field, '=', False), (field, '=', '')]


def has_active_role(actor, role_codes):
    """Role aktif diverifikasi dari membership; actor.roleCode tidak dipercaya."""
    wanted = {str(r).strip().lower() for r in role_codes if r and str(r).strip()}
    if not wanted:
        return False
    if _actor_is_system_admin(actor) and 'admin' in wanted:
        return True
    return bool(_verified_active_roles(actor) & wanted)


def list_active_memberships(actor):
    """Daftar role dari membership aktif kanonik (tanpa mengarang role actor)."""
    env = _request_env()
    if env is None or not actor:
        return []
    rows = _active_memberships(
        env,
        partner_id=actor.get('partnerId'),
        user_id=actor.get('uid'),
        limit=20,
    )
    roles = []
    seen = set()
    for row in rows:
        role = (getattr(row, 'x_role_code', False) or '').strip().lower()
        if not role or role in seen:
            continue
        seen.add(role)
        koloni = getattr(row, 'x_koloni_partner_id', None)
        koloni_code = (
            (getattr(koloni, 'x_namlah_koloni_code', False) or '').strip()
            or (getattr(row, 'x_koloni_code', False) or '').strip()
            or (actor.get('koloniCode') or '')
        )
        roles.append({
            'roleCode': role,
            'koloniCode': koloni_code,
            'membershipId': row.id,
        })
    # Pengecualian eksplisit: superuser tetap admin walau tanpa membership.
    if _actor_is_system_admin(actor) and 'admin' not in seen:
        roles.insert(0, {
            'roleCode': 'admin',
            'koloniCode': '',
            'membershipId': 0,
        })
    return roles


# ---------------------------------------------------------------- sessions

def start_manual_session(db, uid, login):
    """Suntik session manual (dipakai jalur PIN, tanpa password Odoo).

    Bukan Odoo web session penuh — cukup untuk controller Namlah API.
    """
    context = {}
    try:
        context = dict(request.env(user=uid)['res.users'].context_get())
    except Exception:
        pass
    request.session.update({'db': db, 'login': login, 'uid': uid, 'context': context})
    try:
        request.session.context.update(context)
    except Exception:
        pass


def public_user(uid, login, name, db):
    user = {'uid': uid, 'login': login, 'name': name or login, 'db': db}
    return user


# ---------------------------------------------------------------- eLearning

ONBOARDING_COURSE_NAME = 'Onboarding Wajib Semut Ratu'
KURIR_COURSE_NAME = 'Onboarding Wajib Kurir & Angkutan'
KASIR_COURSE_NAME = 'Onboarding Wajib Kasir'
PEDAGANG_COURSE_NAME = 'Onboarding Wajib Pedagang'

def is_kasir_onboarded(actor) -> bool:
    if (actor or {}).get('roleCode', '').lower() in ('ratu', 'admin'):
        return True
    return course_completed((actor or {}).get('partnerId'), KASIR_COURSE_NAME)

def is_pedagang_onboarded(actor) -> bool:
    if (actor or {}).get('roleCode', '').lower() in ('ratu', 'admin'):
        return True
    return course_completed((actor or {}).get('partnerId'), PEDAGANG_COURSE_NAME)
ROLE_COURSE_MAP = {
    'ratu': ONBOARDING_COURSE_NAME,
    'kurir': KURIR_COURSE_NAME,
    'ojek': KURIR_COURSE_NAME,
    'angkutan': KURIR_COURSE_NAME,
    'becak': KURIR_COURSE_NAME,
    'taxi': KURIR_COURSE_NAME,
    'angkot': KURIR_COURSE_NAME,
    'buskota': KURIR_COURSE_NAME,
    'kereta': KURIR_COURSE_NAME,
    'shuttle': KURIR_COURSE_NAME,
    'antarkota': KURIR_COURSE_NAME,
    'kasir': KASIR_COURSE_NAME,
    'umkm': PEDAGANG_COURSE_NAME,
    'pedagang': PEDAGANG_COURSE_NAME,
}


def course_completed(partner_id: int, channel_name: str = ONBOARDING_COURSE_NAME) -> bool:
    """True bila partner menyelesaikan kursus (member_status=completed)."""
    if not partner_id:
        return False
    try:
        env = service_env()
        channel = env['slide.channel'].search([('name', '=', channel_name)], limit=1)
        if not channel:
            return False
        row = env['slide.channel.partner'].search([
            ('partner_id', '=', partner_id),
            ('channel_id', '=', channel.id),
            ('member_status', '=', 'completed'),
        ], limit=1)
        return bool(row)
    except Exception:
        _logger.warning('course_completed gagal', exc_info=True)
        return False


def koloni_scope_error(actor, koloni_code):
    """Return JSON error bila actor TIDAK boleh akses koloni ini; None bila boleh.

    Aturan: actor wajib terhubung ke partner koloni; akses hanya ke koloni
    actor sendiri (atau Ratu/Admin). Portal user tanpa semut juga ditolak.
    """
    if not actor:
        return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
    wanted = (koloni_code or '').strip()
    if not wanted:
        return json_error(400, 'koloniCode wajib diisi.')
    if is_ratu_or_admin(actor):
        return None
    if (actor.get('koloniCode') or '').strip() == wanted:
        return None
    return json_error(403, 'Anda tidak memiliki akses ke koloni ini.')


def is_ratu_onboarded(actor) -> bool:
    """Ratu + onboarding wajib selesai — syarat akses fitur Ratu."""
    if not is_ratu_or_admin(actor):
        return False
    return course_completed((actor or {}).get('partnerId'))
