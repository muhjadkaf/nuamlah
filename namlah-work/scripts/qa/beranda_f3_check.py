"""QA manual F3: tagihan Beranda berbasis akun + analytic & P&L per koloni.

Jalankan lewat Odoo shell (production DB):

    Get-Content scripts/qa/beranda_f3_check.py -Encoding UTF8 |
      & 'C:\\Users\\semua\\odoo\\venv\\Scripts\\python.exe' `
        'C:\\Users\\semua\\odoo\\venv\\Scripts\\odoo' shell `
        -c 'C:\\Users\\semua\\odoo\\odoo.conf' -d namlah --no-http

Skrip ini membuat data uji lalu memanggil ``env.cr.rollback()`` di akhir,
sehingga TIDAK ada data yang tertinggal di produksi.
"""
import json
from datetime import datetime

from odoo.fields import Datetime

from odoo.addons.namlah_api.controllers.beranda_notifications import (
    NamlahBerandaNotifications,
    BILLS_CONFIG_PARAM,
    _bills_config,
    _pnl,
)

ctrl = NamlahBerandaNotifications()
senv = env(user=2, su=True)  # sama dengan helpers.service_env()
now = datetime.now()
today = now.replace(hour=0, minute=0, second=0, microsecond=0)
KOLONI = 'koloni_f3qa'
OTHER = 'koloni_f3qa_lain'

results = []


def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print('%s %-52s %s' % ('PASS' if ok else 'FAIL', name, detail))


def account(code):
    found = senv['account.account'].sudo().with_context(active_test=False).search(
        [('code', '=', code)], limit=1)
    if not found:
        raise RuntimeError('Akun %s tidak ada' % code)
    return found


def make_move(ref, debit_code, credit_code, amount, partner_id=False, koloni=KOLONI):
    journal = senv['account.journal'].sudo().search([('code', '=', 'RKAS')], limit=1)
    assert journal, 'Jurnal RKAS tidak ada — F2 belum terpasang'
    move = senv['account.move'].sudo().create({
        'move_type': 'entry',
        'journal_id': journal.id,
        'date': today.date(),
        'ref': ref,
        'partner_id': partner_id,
        'x_namlah_koloni_code': koloni,
        'line_ids': [
            (0, 0, {
                'account_id': account(debit_code).id,
                'debit': amount, 'credit': 0.0,
                'partner_id': partner_id,
                'x_namlah_koloni_code': koloni,
            }),
            (0, 0, {
                'account_id': account(credit_code).id,
                'debit': 0.0, 'credit': amount,
                'partner_id': partner_id,
                'x_namlah_koloni_code': koloni,
            }),
        ],
    })
    move.action_post()
    return move


def actor_ctx(role, uid, partner_id, koloni=KOLONI):
    actor = {
        'uid': uid, 'login': 'f3qa', 'partnerId': partner_id,
        'semutId': 'F3QA-%s' % role, 'koloniCode': koloni,
        'wilayahCode': '', 'roleCode': role, 'name': 'F3 QA %s' % role,
    }
    ctx = {
        'role': role, 'admin_like': role in ('ratu', 'admin'),
        'koloni': koloni, 'partner_id': partner_id, 'uid': uid,
        'today_str': Datetime.to_string(today), 'today_date': today.date(),
    }
    return actor, ctx


print('=== F3 QA (rollback) ===')

# ---------------------------------------------------------------- 1. config
raw = senv['ir.config_parameter'].sudo().get_str(BILLS_CONFIG_PARAM, '')
try:
    cfg = json.loads(raw) if raw else {}
except ValueError:
    cfg = {}
check('ICP namlah.bills.role_accounts terbaca', bool(cfg), '%d role' % len(cfg))
for role in ('kasir', 'ratu', 'member', 'umkm', 'surveyor', 'koperasi', 'ojek'):
    resolved = _bills_config(senv, role)
    check('config role %s' % role,
          bool(resolved.get('label')) and bool(resolved.get('accounts')),
          '%s / %s' % (resolved.get('label'), resolved.get('accounts')))

# ---------------------------------------------------------------- 2. data uji
partner = senv['res.partner'].sudo().create({
    'name': 'F3 QA Pembeli',
    'x_namlah_semut_id': 'F3QA-PARTNER',
    'x_namlah_koloni_code': KOLONI,
    'x_namlah_role_code': 'member',
})

move_a = make_move('F3QA-A', '1130', '4110', 250000, partner.id)   # piutang kasir
make_move('F3QA-B', '5210', '4110', 25000, partner.id)             # beban ojek
make_move('F3QA-C', '1120', '4110', 175000, partner.id)            # tagihan member
make_move('F3QA-D', '1150', '2100', 300000, partner.id)            # supplier UMKM
make_move('F3QA-E', '5500', '4110', 50000, partner.id)             # honor surveyor
make_move('F3QA-F', '1110', '4150', 80000, partner.id)             # donasi koperasi
make_move('F3QA-G', '1100', '4110', 99000, partner.id, OTHER)      # koloni lain

analytic = senv['account.analytic.account'].sudo().search([('code', '=', KOLONI)], limit=1)
lines = senv['account.move.line'].sudo().search(
    [('move_id', 'in', [move_a.id])])
check('analytic koloni terisi di baris F2', bool(analytic) and all(
    l.analytic_distribution and str(analytic.id) in l.analytic_distribution for l in lines),
    'analytic_id=%s' % (analytic.id if analytic else '-'))

# ---------------------------------------------------------------- 3. _bills
uid = 9
for role in ('kasir', 'ratu', 'member', 'umkm', 'surveyor', 'koperasi'):
    actor, ctx = actor_ctx(role, uid, partner.id)
    section = ctrl._bills(senv, actor, ctx) or {}
    titles = [i['title'] for i in section.get('items', [])]
    expected = _bills_config(senv, role)['label']
    check('_bills %s' % role,
          section.get('label') == expected and bool(titles) and section.get('count', 0) > 0,
          '%s → %s' % (section.get('label'), ' | '.join(titles[:2])))

# Koloni lain tidak boleh bocor ke kasir koloni F3QA
actor, ctx = actor_ctx('kasir', uid, partner.id)
own_only = ctrl._bills(senv, actor, ctx) or {}
check('filter analytic koloni (tidak lintas koloni)',
      all('F3QA-G' not in i['title'] for i in own_only.get('items', []))
      and own_only.get('count', 0) <= 3,
      'count=%s' % own_only.get('count'))

# Transport: task selesai + insentif belum dibayar
project = senv['project.project'].sudo().create({'name': 'F3 QA Trip'})
stage = senv['project.task.type'].sudo().create({
    'name': 'Selesai QA', 'fold': True, 'project_ids': [(6, 0, [project.id])],
})
senv['project.task'].sudo().create({
    'name': 'Trip QA', 'project_id': project.id, 'stage_id': stage.id,
    'user_ids': [(6, 0, [uid])], 'x_namlah_fare': 90000,
    'x_namlah_koloni_code': KOLONI,
})
actor, ctx = actor_ctx('ojek', uid, partner.id)
ojek = ctrl._bills(senv, actor, ctx) or {}
check('_bills ojek (task + koloni)',
      any('90.000' in i['sub'] for i in ojek.get('items', [])),
      ' | '.join(i['title'] for i in ojek.get('items', [])))

# ---------------------------------------------------------------- 4. P&L
pnl = _pnl(senv, KOLONI)
check('P&L income', abs(pnl['income'] - 580000) < 0.01, str(pnl['income']))
check('P&L expense', abs(pnl['expense'] - 75000) < 0.01, str(pnl['expense']))
check('P&L net', abs(pnl['net'] - 505000) < 0.01, str(pnl['net']))
check('P&L punya baris akun', pnl['hasData'] and len(pnl['accounts']) >= 4,
      str([a['code'] for a in pnl['accounts']]))
pnl_other = _pnl(senv, OTHER)
check('P&L koloni lain terpisah',
      abs(pnl_other['income'] - 99000) < 0.01 and pnl_other['net'] == 99000,
      'income=%s net=%s' % (pnl_other['income'], pnl_other['net']))
pnl_empty = _pnl(senv, 'koloni_f3qa_kosong')
check('P&L koloni kosong', not pnl_empty['hasData'] and pnl_empty['net'] == 0.0,
      str(pnl_empty['net']))

print()
print('RINGKASAN: %d PASS / %d FAIL' % (
    sum(1 for _, ok, _ in results if ok), sum(1 for _, ok, _ in results if not ok)))
env.cr.rollback()
print('ROLLBACK selesai — tidak ada data QA yang tersimpan.')
