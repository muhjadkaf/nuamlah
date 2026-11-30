"""Verifikasi ADR-002 isolasi koloni untuk `namlah_web_backend` — READ ONLY.

Pembeda koloni aktif = ``hr.department.x_namlah_koloni_code`` + membership
aktif (D2/D3/D6). ``company_ids`` TIDAK dipakai sebagai pembeda. Field
``company_id`` yang masih ada hanya mirror ledger satu company (ADR-002
§7.5 transitional; sunset 2026-12-31) dan dicetak sebagai informasi saja.

Script ini TIDAK menulis apa pun ke DB. Untuk menghindari koneksi tidak
sengaja, jalankan hanya dengan opt-in eksplisit::

    NAMLAH_VERIFY_DB=1 \
    NAMLAH_ODOO_PATH=/path/ke/odoo \
    NAMLAH_ODOO_CONF=/path/ke/odoo.conf \
    NAMLAH_DB=namlah \
      python verify_namlah_web_backend.py
"""
import os
import sys

LEDGER_SUNSET = '2026-12-31'
ALL = 'ALL'

if os.environ.get('NAMLAH_VERIFY_DB') != '1':
    print('Lewati verifikasi DB: set NAMLAH_VERIFY_DB=1 untuk mengaktifkan '
          '(script ini read-only, tetapi sengaja tidak menyentuh DB secara default).')
    raise SystemExit(0)

ODOO_PATH = os.environ.get('NAMLAH_ODOO_PATH')
CONFIG = os.environ.get('NAMLAH_ODOO_CONF')
DB = os.environ.get('NAMLAH_DB', 'namlah')
if not ODOO_PATH or not CONFIG:
    print('Butuh NAMLAH_ODOO_PATH dan NAMLAH_ODOO_CONF di environment.')
    raise SystemExit(2)

sys.path.insert(0, ODOO_PATH)

import odoo  # noqa: E402
from odoo.modules.registry import Registry  # noqa: E402
from odoo.tools import config  # noqa: E402

config.parse_config(['-c', CONFIG])
registry = Registry(DB)

# model -> field kode koloni kanonik (bukan company_id)
MODEL_CODE_FIELD = {
    'x_namlah.membership': 'x_koloni_code',
    'x_namlah.product.submission': 'x_koloni_code',
    'x_namlah.product.image': 'x_koloni_code',
    'x_namlah.product.review': 'x_koloni_code',
    'x_namlah.product.review.image': 'x_koloni_code',
    'x_namlah.chat.message': 'x_koloni_code',
    'x_namlah.article.comment': 'x_koloni_code',
    'x_namlah.koloni.link': 'x_from_koloni_code',
    'x_namlah.mega.catalog.pick': 'x_source_koloni_code',
    'project.project': 'x_namlah_koloni_code',
    'project.task': 'x_namlah_koloni_code',
}


def _ledger_company(env):
    """Satu company pembukuan (informasi; bukan pembeda koloni)."""
    return env.ref('base.main_company', raise_if_not_found=False) or env.company


def _allowed_codes(env, user):
    """Kode koloni yang diizinkan dari helper ACL department/membership."""
    if not user:
        return (), ALL
    try:
        from odoo.addons.namlah_catalog.models.namlah_acl import (  # noqa: PLC0415
            ALL_KOLONI_CODES,
            allowed_koloni_codes,
        )
        return allowed_koloni_codes(user), ALL_KOLONI_CODES
    except Exception:  # noqa: BLE001 — fallback bila modul catalog belum terpasang
        reader = user.sudo()
        codes = set()
        employee = getattr(reader, 'employee_id', None)
        for source in (employee,
                       getattr(employee, 'department_id', None) if employee else None,
                       getattr(reader, 'partner_id', None)):
            if source:
                code = (getattr(source, 'x_namlah_koloni_code', None) or '').strip()
                if code:
                    codes.add(code)
        return tuple(sorted(codes)), ALL


def _domain_for(model, code_field, codes):
    if codes == ALL or not code_field:
        return []
    return [(code_field, 'in', list(codes))]


with registry.cursor() as cr:
    env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
    ratu = env['res.users'].search([('login', '=', 'ratu.pilot@namlah.local')], limit=1)
    admin_group = env.ref('base.group_system')
    admin = next((u for u in admin_group.user_ids if u.active), None)
    ledger = _ledger_company(env)

    print(f'ADR-002 ledger (mirror §7.5, sunset {LEDGER_SUNSET}): '
          f'id={ledger.id if ledger else None} name={ledger.name if ledger else None}')
    print('Pembeda koloni: hr.department.x_namlah_koloni_code + membership aktif '
          '(BUKAN company_ids).')
    ratu_codes, sentinel = _allowed_codes(env, ratu)
    admin_codes, _sentinel_admin = _allowed_codes(env, admin)
    print(f'ratu.pilot id={ratu.id if ratu else None} koloni={ratu_codes}')
    print(f'institute admin id={admin.id if admin else None} '
          f'login={admin.login if admin else None} koloni={admin_codes}')
    print()

    print('Department koloni aktif (hr.department):')
    Department = env['hr.department'].sudo()
    dept_domain = [('x_namlah_koloni_code', '!=', False)]
    if 'active' in Department._fields:
        dept_domain.append(('active', '=', True))
    if 'x_namlah_status' in Department._fields:
        dept_domain.append(('x_namlah_status', '=', 'active'))
    for dept in Department.search(dept_domain):
        analytic = getattr(dept, 'x_namlah_analytic_account_id', None)
        print(f'  id={dept.id} code={dept.x_namlah_koloni_code} '
              f'status={getattr(dept, "x_namlah_status", "-")} '
              f'analytic={analytic.name if analytic else None}')
    print()

    print('Membership aktif per koloni:')
    Membership = env['x_namlah.membership'].sudo()
    try:
        groups = Membership.read_group(
            [('x_status', '=', 'active'), ('x_active', '=', True)],
            ['x_koloni_code'], ['x_koloni_code'], lazy=False)
        for grp in groups:
            print(f'  {grp.get("x_koloni_code") or "-":30} '
                  f'{grp.get("__count", 0):>5}')
    except Exception as exc:  # noqa: BLE001
        print(f'  read_group gagal: {exc}')
    print()

    print(f'{"model":35} {"total(sudo)":>12} {"ratu":>8} {"admin":>8}')
    for model, code_field in MODEL_CODE_FIELD.items():
        Model = env[model]
        field = code_field if code_field in Model._fields else False
        try:
            total = Model.sudo().search_count([])
        except Exception as exc:  # noqa: BLE001
            print(f'{model:35} ERROR total: {exc}')
            continue
        values = []
        for user, codes in ((ratu, ratu_codes), (admin, admin_codes)):
            try:
                if not user:
                    values.append('-')
                else:
                    values.append(Model.with_user(user).search_count(
                        _domain_for(model, field, codes)))
            except Exception as exc:  # noqa: BLE001
                values.append(f'ERR:{str(exc)[:60]}')
        print(f'{model:35} {total:>12} {values[0]!s:>8} {values[1]!s:>8}')
    print()

    print('Menu lintas-koloni (groups setelah web_backend):')
    for xml_id in [
        'namlah_core.namlah_menu_koloni_link',
        'namlah_core.namlah_menu_mega_pick',
        'namlah_whatsapp.namlah_menu_whatsapp_log',
        'namlah_telegram.namlah_menu_telegram_log',
        'namlah_catalog.namlah_menu_kurasi_katalog',
    ]:
        menu = env.ref(xml_id, raise_if_not_found=False)
        print(f'  {xml_id}: '
              f'groups={menu.group_ids.mapped("name") if menu else "TIDAK DITEMUKAN"}')
    print()

    print('Restriction Namlah yang aktif (harus berbasis department/kode, bukan company):')
    for acc in env['ir.access'].sudo().search([('name', 'like', 'Namlah:')]):
        print(f'  {acc.model_id.model:25} domain={acc.domain} active={acc.active}')
    print()

    print('Check: ratu bisa write membership koloninya? (has_access dry-run)')
    if ratu and ratu_codes != ALL and ratu_codes:
        own = Membership.search([('x_koloni_code', 'in', list(ratu_codes))], limit=1)
        print('  punya record koloni sendiri:', bool(own))
        if own:
            try:
                ok = env['x_namlah.membership'].with_user(ratu).browse(own.id).has_access('write')
                print('  ratu has_access write record koloninya:', ok)
            except Exception as exc:  # noqa: BLE001
                print('  ratu write check error:', exc)
        other = Membership.search(
            [('x_koloni_code', 'not in', list(ratu_codes))], limit=1)
        if other:
            ok = env['x_namlah.membership'].with_user(ratu).browse(other.id).has_access('read')
            print('  ratu has_access read record BUKAN koloninya (harus False):', ok)
        else:
            print('  (tidak ada membership lintas koloni untuk diuji)')
    else:
        print('  (ratu tidak ditemukan / admin — tidak ada uji lintas koloni)')
