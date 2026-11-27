"""Helper bersama untuk controller Namlah API.

Semua identitas actor di-resolve dari session Odoo — tidak pernah dari body.
"""
import hashlib
import hmac
import json
import logging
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


def _tenant_company(env, koloni_code):
    """res.company koloni (via partner koloni), atau None bila tidak ada."""
    code = (koloni_code or '').strip()
    if not code:
        return None
    partner = env['res.partner'].sudo().search([
        ('x_namlah_koloni_code', '=', code),
        ('x_namlah_is_koloni', '=', True),
    ], limit=1)
    if not partner:
        partner = env['res.partner'].sudo().search([
            ('x_namlah_koloni_code', '=', code),
        ], limit=1)
    if partner:
        company = env['res.company'].sudo().search([
            ('partner_id', '=', partner.id),
        ], limit=1)
        if company:
            return company
    return None


def tenant_env(actor):
    """Environment actor: user session, TANPA sudo, company dibatasi koloni.

    Primitive untuk migrasi bertahap dari ``service_env()`` (274 pemanggil):
    ACL Odoo tetap berlaku dan company aktif mengikuti koloni actor. Admin
    tanpa koloni memakai company utama, tetap tanpa ``su=True``.
    """
    uid = (actor or {}).get('uid') or getattr(getattr(request, 'session', None), 'uid', None)
    if not uid:
        raise AccessError('Sesi tidak aktif.')
    env = request.env(user=uid)
    code = (actor or {}).get('koloniCode') or ''
    company = _tenant_company(env, code)
    if not company and is_admin(actor):
        company = env.ref('base.main_company', raise_if_not_found=False)
    if company:
        allowed_ids = set(env.user.sudo().company_ids.ids)
        if company.id not in allowed_ids:
            raise AccessError('Koloni ini tidak tersedia untuk akun ini.')
        env = env.user.with_company(company.id).env
    return env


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
        project = env['project.project'].create({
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

def get_actor():
    """Actor dari session saat ini. None bila sesi tidak terhubung ke partner Semut.

    Pengecualian: Administrator sistem (grup `base.group_system`) boleh
    mengoperasikan web app Namlah sebagai pembaca lintas-koloni tanpa wajib
    terdaftar sebagai semut di koloni mana pun.
    """
    uid = request.session.uid
    if not uid:
        return None
    user = request.env['res.users'].sudo().browse(uid).exists()
    if not user:
        return None
    partner = user.partner_id
    semut_id = (partner.x_namlah_semut_id or '').strip()
    koloni_code = (partner.x_namlah_koloni_code or '').strip()
    if not semut_id or not koloni_code:
        if user.has_group('base.group_system'):
            return {
                'uid': uid,
                'login': user.login,
                'partnerId': partner.id,
                'semutId': '',
                'koloniCode': '',
                'wilayahCode': '',
                'roleCode': 'admin',
                'name': partner.name or user.login,
            }
        return None
    return {
        'uid': uid,
        'login': user.login,
        'partnerId': partner.id,
        'semutId': semut_id,
        'koloniCode': koloni_code,
        'wilayahCode': (partner.x_lokal_wilayah_code or '').strip(),
        'roleCode': ((partner.x_namlah_role_code or 'member').strip().lower()) or 'member',
        'name': partner.name or user.login,
    }


# ------------------------------------------------ template / SOP work guard
# Setiap mutasi API menuntut template aktif untuk menu sumber route.
# Template umum `x_menu_code='*'` dipakai bila menu belum punya template khusus.
MENU_ROUTE_MAP = {
    '/api/account': 'akun-saya',
    '/api/activity': 'aktivitas',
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
_GUARD_MUTATING = frozenset({'POST', 'PUT', 'PATCH', 'DELETE'})


def _menu_code_for_rule(rule):
    """Petakan rule Odoo ke slug menu superapp; jatuh ke '*' bila tak dikenal."""
    for prefix in sorted(MENU_ROUTE_MAP, key=len, reverse=True):
        if rule.startswith(prefix):
            return MENU_ROUTE_MAP[prefix]
    return '*'


def menu_template_guard(rule, methods):
    """Return respons 403 bila mutasi belum memiliki template/SOP aktif.

    Level 1 (semua mutasi): template aktif harus ada untuk menu tersebut.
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
    role = (actor or {}).get('roleCode', '')
    if role in ('ratu', 'admin'):
        return True
    memberships = request.env['x_namlah.membership'].sudo().search([
        ('x_partner_id', '=', actor['partnerId']),
        ('x_status', '=', 'active'),
        ('x_role_code', 'in', ['ratu', 'admin']),
    ], limit=1)
    return bool(memberships)


def is_admin(actor):
    """Akun Administrator (Superuser/Namlah) — lintas-koloni, tidak dibatasi koloni."""
    return (actor or {}).get('roleCode', '').strip().lower() == 'admin'


def koloni_or_admin(actor, field='x_koloni_code'):
    """Domain koloni: admin tanpa koloni -> semua kol = True (tidak dibatasi)."""
    if is_admin(actor):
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
    """Admin -> semua. Ratu/admin lainnya -> koloni sendiri ATAU tanpa koloni.

    Hanya submission *jastip* nasional (mis. katalog toko eksternal MR DIY) yang
    dibuat tanpa `x_koloni_code` yang boleh terlihat lintas-koloni; submission
    tanpa koloni dari jenis lain (mis. impor/manual dengan bug) TIDAK ikut bocor.
    "Kosong" = NULL atau string kosong.
    """
    if is_admin(actor):
        return []
    return ['|', (field, '=', actor['koloniCode']),
            '&', ('x_kind', '=', 'jastip'), '|', (field, '=', False), (field, '=', '')]


def has_active_role(actor, role_codes):
    wanted = [r.strip().lower() for r in role_codes if r and str(r).strip()]
    if not wanted:
        return False
    if (actor.get('roleCode') or '').lower() in wanted:
        return True
    memberships = request.env['x_namlah.membership'].sudo().search([
        ('x_partner_id', '=', actor['partnerId']),
        ('x_status', '=', 'active'),
        ('x_role_code', 'in', wanted),
    ], limit=1)
    return bool(memberships)


def list_active_memberships(actor):
    rows = request.env['x_namlah.membership'].sudo().search([
        ('x_partner_id', '=', actor['partnerId']),
        ('x_status', '=', 'active'),
    ], limit=20)
    roles = []
    seen = set()
    for row in rows:
        role = (row.x_role_code or '').lower()
        if role and role not in seen:
            seen.add(role)
            koloni_code = (row.x_koloni_partner_id.x_namlah_koloni_code or '').strip() or actor['koloniCode']
            roles.append({'roleCode': role, 'koloniCode': koloni_code, 'membershipId': row.id})
    if (actor.get('roleCode') or 'member') not in seen:
        roles.append({'roleCode': actor.get('roleCode') or 'member', 'koloniCode': actor['koloniCode'], 'membershipId': 0})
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
