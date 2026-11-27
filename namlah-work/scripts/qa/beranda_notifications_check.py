"""QA manual: verifikasi seksi notifikasi beranda untuk setiap role.

Jalankan lewat Odoo shell (production DB):

    Get-Content scripts/qa/beranda_notifications_check.py -Encoding UTF8 |
      & 'C:\\Users\\semua\\odoo\\venv\\Scripts\\python.exe' `
        'C:\\Users\\semua\\odoo\\venv\\Scripts\\odoo' shell `
        -c 'C:\\Users\\semua\\odoo\\odoo.conf' -d namlah --no-http

Skrip ini TIDAK memodifikasi data. Ia memanggil builder seksi controller
langsung dengan env service, sehingga aturan role-aware bisa diuji tanpa
harus login sebagai tiap user. `odoo.http.request` tidak dipakai builder.
"""
from datetime import datetime, timedelta

from odoo.fields import Datetime
from odoo.addons.namlah_api.controllers.beranda_notifications import (
    NamlahBerandaNotifications,
)

ctrl = NamlahBerandaNotifications()
senv = env(user=2, su=True)  # sama dengan helpers.service_env()
now = datetime.now()
today = now.replace(hour=0, minute=0, second=0, microsecond=0)
since = now - timedelta(days=7)

SECTIONS = (
    ('community', lambda a, c: ctrl._community(senv, a, c, None, None, None)),
    ('chatter', lambda a, c: ctrl._chatter(senv, a, c, since)),
    ('activities', lambda a, c: ctrl._activities(senv, a, c)),
    ('tasks', lambda a, c: ctrl._tasks(senv, a, c)),
    ('cart', lambda a, c: ctrl._cart(senv, a, c)),
    ('bills', lambda a, c: ctrl._bills(senv, a, c)),
)


def admin_like(actor):
    """Mirror helpers.is_ratu_or_admin tanpa memakai request."""
    if actor['roleCode'] in ('ratu', 'admin'):
        return True
    return bool(senv['x_namlah.membership'].sudo().search([
        ('x_partner_id', '=', actor['partnerId']),
        ('x_status', '=', 'active'),
        ('x_role_code', 'in', ['ratu', 'admin']),
    ], limit=1))


def make_actor(user):
    p = user.partner_id
    semut = (p.x_namlah_semut_id or '').strip()
    koloni = (p.x_namlah_koloni_code or '').strip()
    if not semut or not koloni:
        if user.has_group('base.group_system'):
            return {
                'uid': user.id, 'login': user.login, 'partnerId': p.id,
                'semutId': '', 'koloniCode': '', 'wilayahCode': '',
                'roleCode': 'admin', 'name': p.name or user.login,
            }
        return None
    return {
        'uid': user.id, 'login': user.login, 'partnerId': p.id,
        'semutId': semut, 'koloniCode': koloni,
        'wilayahCode': (p.x_lokal_wilayah_code or '').strip(),
        'roleCode': ((p.x_namlah_role_code or 'member').strip().lower()) or 'member',
        'name': p.name or user.login,
    }


def make_ctx(actor):
    return {
        'role': actor['roleCode'],
        'admin_like': admin_like(actor),
        'koloni': actor['koloniCode'],
        'partner_id': actor['partnerId'],
        'uid': actor['uid'],
        'today_str': Datetime.to_string(today),
        'today_date': today.date(),
    }


# ── Data availability (membantu menafsirkan hasil kosong) ──────────────────
print('=== DATA AVAILABILITY (production DB) ===')
print('mail.followers        :', senv['mail.followers'].sudo().search_count([]))
print('mail.activity         :', senv['mail.activity'].sudo().search_count([]))
print('project.task open     :', senv['project.task'].sudo().search_count([('stage_id.fold', '=', False)]))
print('sale.order kasir      :', senv['sale.order'].sudo().search_count([('x_namlah_role_code', '=', 'kasir')]))
print('account.move unpaid   :', senv['account.move'].sudo().search_count([
    ('state', '=', 'posted'), ('payment_state', 'in', ['not_paid', 'partial'])]))

# ── Per role ───────────────────────────────────────────────────────────────
print()
print('=== PER ROLE ===')
print('role        uid  ' + '  '.join('%-11s' % k for k, _ in SECTIONS) + '  ADMIN  ITEMS')
users = senv['res.users'].sudo().search([('active', '=', True)])
seen_roles = set()
for user in users:
    actor = make_actor(user)
    if not actor:
        continue
    ctx = make_ctx(actor)
    cells = []
    detail = []
    for key, builder in SECTIONS:
        try:
            section = builder(actor, ctx)
            count = (section or {}).get('count', 0)
            cells.append('%-11s' % (('%d/%d' % (count, len((section or {}).get('items', [])))) if section else '-'))
            if section and section.get('items'):
                detail.append('%s=%s' % (key, ' | '.join(i['title'][:44] for i in section['items'][:2])))
        except Exception as exc:
            cells.append('%-11s' % 'ERR')
            detail.append('%s ERROR %s: %s' % (key, type(exc).__name__, exc))
    print('%-11s %-4s %s  %-5s  %s' % (
        actor['roleCode'], actor['uid'], '  '.join(cells),
        'YA' if ctx['admin_like'] else '-',
        ' ;; '.join(detail)[:220],
    ))
    seen_roles.add(actor['roleCode'])

print()
print('ROLES_TESTED', sorted(seen_roles))

# ── Role yang tidak punya user aktif dengan semut/koloni ───────────────────
all_roles = set()
for p in senv['res.partner'].sudo().search([('x_namlah_role_code', '!=', False)]):
    all_roles.add((p.x_namlah_role_code or '').strip().lower() or 'member')
print('ROLES_IN_PARTNER_BUT_NO_TEST_USER', sorted(all_roles - seen_roles))

# ── Kontrak response (tanpa HTTP) ──────────────────────────────────────────
print()
print('=== CONTRACT CHECK (kunci seksi) ===')
for actor in (
    {'roleCode': 'ratu', 'partnerId': 9, 'koloniCode': 'koloni_localpilot', 'uid': 7},
    {'roleCode': 'kasir', 'partnerId': 8, 'koloniCode': 'koloni_localpilot', 'uid': 6},
    {'roleCode': 'member', 'partnerId': 12, 'koloniCode': 'koloni_localpilot', 'uid': 9},
):
    ctx = {
        'role': actor['roleCode'], 'admin_like': admin_like(actor),
        'koloni': actor['koloniCode'], 'partner_id': actor['partnerId'],
        'uid': actor['uid'], 'today_str': Datetime.to_string(today),
        'today_date': today.date(),
    }
    built = []
    for key, builder in SECTIONS:
        section = builder(actor, ctx)
        if section and (section.get('count', 0) > 0 or section.get('always')):
            built.append('%s:%s' % (key, section['count']))
    print(actor['roleCode'], '->', ', '.join(built) or '(kosong)')
