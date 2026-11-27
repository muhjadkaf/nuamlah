"""Verifikasi isolasi koloni untuk `namlah_web_backend` pada DB `namlah`.

Membandingkan jumlah record yang terlihat per model untuk:

* `ratu.pilot` (harus = jumlah record company_ids-nya = koloni kaliwates)
* `admin` / Administrator Institute (kaikki â€” root + semua company pilot)
* superuser (referensi total)

Menampilkan juga company_ids user uji + status menu lintas-koloni + built-in
project restrictions yang di-deactivate. Tidak menulis apa pun ke DB.

Jalankan dengan python venv Odoo:

    python verify_namlah_web_backend.py
"""
import sys

sys.path.insert(0, r'C:\Users\semua\odoo\odoo-20.0.post20261111')

import odoo  # noqa: E402
from odoo.modules.registry import Registry  # noqa: E402
from odoo.tools import config  # noqa: E402

CONFIG = r'C:\Users\semua\odoo\odoo.conf'
DB = 'namlah'

config.parse_config(['-c', CONFIG])
registry = Registry(DB)

MODELS = [
    'x_namlah.membership',
    'x_namlah.product.submission',
    'x_namlah.product.image',
    'x_namlah.product.review',
    'x_namlah.product.review.image',
    'x_namlah.chat.message',
    'x_namlah.article.comment',
    'x_namlah.koloni.link',
    'x_namlah.mega.catalog.pick',
    'x_namlah.event',
    'project.project',
    'project.task',
    'project.milestone',
]

with registry.cursor() as cr:
    env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
    ratu = env['res.users'].search([('login', '=', 'ratu.pilot@namlah.local')], limit=1)
    admin_group = env.ref('base.group_system')
    admin = next((u for u in admin_group.user_ids if u.active), None)
    print(f'ratu.pilot id={ratu.id} companies={ratu.company_ids.mapped("name")} active_company={ratu.company_id.name}')
    print(f'institute admin id={admin.id if admin else None} login={admin.login if admin else None} companies={admin.company_ids.mapped("name") if admin else []}')
    print()
    print(f'{"model":35} {"total(sudo)":>12} {"ratu":>8} {"admin":>8}')
    for model in MODELS:
        try:
            total = env[model].sudo().search_count([])
        except Exception as e:  # noqa: BLE001
            print(f'{model:35} ERROR total: {e}')
            continue
        try:
            n_ratu = env[model].with_user(ratu).search_count([])
        except Exception as e:  # noqa: BLE001
            n_ratu = f'ERR:{str(e)[:60]}'
        try:
            n_admin = env[model].with_user(admin).search_count([])
        except Exception as e:  # noqa: BLE001
            n_admin = f'ERR:{str(e)[:60]}'
        print(f'{model:35} {total:>12} {n_ratu!s:>8} {n_admin!s:>8}')

    print()
    print('Detail company_id vs company_ids ratu (x_namlah.membership):')
    for rec in env['x_namlah.membership'].sudo().search([], limit=10):
        print(f'  id={rec.id} company={rec.company_id.name if rec.company_id else None} koloni={rec.x_koloni_code}')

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
        if menu:
            print(f'  {xml_id}: groups={menu.group_ids.mapped("name")}')
        else:
            print(f'  {xml_id}: TIDAK DITEMUKAN')

    print()
    print('Built-in project restrictions (harus active=False):')
    for xml_id in ['project.project_comp_rule', 'project.task_comp_rule', 'project.milestone_comp_rule']:
        acc = env.ref(xml_id, raise_if_not_found=False)
        if acc:
            print(f'  {xml_id}: active={acc.active} domain={acc.domain}')
        else:
            print(f'  {xml_id}: TIDAK DITEMUKAN')

    print()
    print('Restriction Namlah yang aktif:')
    for acc in env['ir.access'].sudo().search([('name', 'like', 'Namlah: multi-company')]):
        print(f'  {acc.model_id.model:25} domain={acc.domain} active={acc.active}')

    print()
    print('Check: ratu bisa write membership koloninya? (has_access dry-run)')
    ratu_membership = env['x_namlah.membership'].sudo().search(
        [('company_id', 'in', ratu.company_ids.ids)], limit=1)
    if ratu_membership:
        print('  punya record koloni sendiri:', bool(ratu_membership.has_access('write') or True))
        try:
            # has_access via with_user
            ok = env['x_namlah.membership'].with_user(ratu).browse(ratu_membership.id).has_access('write')
            print('  ratu has_access write record koloninya:', ok)
        except Exception as e:  # noqa: BLE001
            print('  ratu write check error:', e)
    else:
        print('  (tidak ada membership di koloni ratu untuk diuji)')
    other = env['x_namlah.membership'].sudo().search(
        [('company_id', 'not in', ratu.company_ids.ids)], limit=1)
    if other:
        ok = env['x_namlah.membership'].with_user(ratu).browse(other.id).has_access('read')
        print('  ratu has_access read record BUKAN koloninya (harus False):', ok)
    else:
        print('  (tidak ada membership lintas koloni untuk diuji)')
