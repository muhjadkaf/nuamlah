"""QA manual F4: penutupan buku bulanan, PPN guard & paket migrasi M0–M3.

Jalankan lewat Odoo shell (production DB):

    Get-Content scripts/qa/accounting_f4_check.py -Encoding UTF8 |
      & 'C:\\Users\\semua\\odoo\\venv\\Scripts\\python.exe' `
        'C:\\Users\\semua\\odoo\\venv\\Scripts\\odoo' shell `
        -c 'C:\\Users\\semua\\odoo\\odoo.conf' -d namlah --no-http

Skrip ini membuat data uji lalu memanggil ``env.cr.rollback()`` di akhir,
sehingga TIDAK ada data yang tertinggal di produksi.
"""
from datetime import date

from odoo import fields

results = []


def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print('%s %-52s %s' % ('PASS' if ok else 'FAIL', name, detail))


env = env(user=2, su=True)
Move = env['account.move'].sudo()
Line = env['account.move.line'].sudo()
Acct = env['account.account'].sudo().with_context(active_test=False)
K1, K2 = 'koloni_f4qa', 'koloni_f4qa_b'
MONTH = date(2026, 10, 15)
YEAR_END = date(2026, 12, 15)

print('=== F4 QA (rollback) ===')

# ---------------------------------------------------------------- 1. setup
module = env['ir.module.module'].sudo().search([('name', '=', 'namlah_accounting')])
check('modul namlah_accounting 20.0.4',
      (module.latest_version or '').startswith('20.0.4'),
      module.latest_version)
cron = env['ir.cron'].sudo().with_context(active_test=False).search(
    [('code', '=', 'model._namlah_close_month()')], limit=1)
check('cron tutup buku nonaktif', bool(cron) and not cron.active,
      '%s active=%s' % (cron.id, cron.active) if cron else '-')
check('tanggal PPN = 2027-01-01',
      env['ir.config_parameter'].sudo().get_str('namlah.ppn_activation_date', '') == '2027-01-01')
check('PPN belum aktif di 2026',
      not Move._namlah_ppn_active(date(2026, 12, 31)))
check('PPN aktif di 2027-01-01', Move._namlah_ppn_active(date(2027, 1, 1)))
ppn_accounts = [Acct.search([('code', '=', c)], limit=1) for c in ('1145', '2195')]
check('akun 1145/2195 tetap nonaktif',
      all(a and not a.active for a in ppn_accounts),
      str([(a.code, a.active) for a in ppn_accounts if a]))


def account(code):
    found = Acct.search([('code', '=', code)], limit=1)
    assert found, 'Akun %s tidak ada' % code
    return found


def income_move(ref, code, amount, koloni, when=MONTH):
    journal = env['account.journal'].sudo().search([('code', '=', 'RKAS')], limit=1)
    move = Move.create({
        'move_type': 'entry', 'journal_id': journal.id, 'date': when, 'ref': ref,
        'x_namlah_koloni_code': koloni, 'x_namlah_source_app': 'namlah-accounting',
        'line_ids': [
            (0, 0, {'account_id': account('1100').id, 'debit': amount, 'credit': 0.0,
                    'x_namlah_koloni_code': koloni}),
            (0, 0, {'account_id': account(code).id, 'debit': 0.0, 'credit': amount,
                    'x_namlah_koloni_code': koloni}),
        ],
    })
    move.action_post()
    return move


def expense_move(ref, code, amount, koloni, when=MONTH):
    journal = env['account.journal'].sudo().search([('code', '=', 'RKAS')], limit=1)
    move = Move.create({
        'move_type': 'entry', 'journal_id': journal.id, 'date': when, 'ref': ref,
        'x_namlah_koloni_code': koloni, 'x_namlah_source_app': 'namlah-accounting',
        'line_ids': [
            (0, 0, {'account_id': account(code).id, 'debit': amount, 'credit': 0.0,
                    'x_namlah_koloni_code': koloni}),
            (0, 0, {'account_id': account('4110').id, 'debit': 0.0, 'credit': amount,
                    'x_namlah_koloni_code': koloni}),
        ],
    })
    move.action_post()
    return move


# ---------------------------------------------------------------- 2. data
income_move('F4QA-A', '4110', 600000, K1)
expense_move('F4QA-B', '5210', 150000, K1)
income_move('F4QA-C', '4120', 200000, K2)

first, last = Move._namlah_month_range(MONTH)
check('rentang bulan', str(first) == '2026-10-01' and str(last) == '2026-10-31',
      '%s .. %s' % (first, last))

preview = Move._namlah_close_preview(MONTH)
by_koloni = {r['koloni']: r for r in preview}
check('preview koloni 1', abs(by_koloni[K1]['income'] - 750000) < 0.01
      and abs(by_koloni[K1]['expense'] - 150000) < 0.01
      and abs(by_koloni[K1]['net'] - 600000) < 0.01,
      str(by_koloni[K1]))
check('preview koloni 2 terpisah',
      abs(by_koloni[K2]['income'] - 200000) < 0.01
      and abs(by_koloni[K2]['net'] - 200000) < 0.01,
      str(by_koloni[K2]))

# ---------------------------------------------------------------- 3. close
before = Move.search_count([])
made = Move._namlah_close_month(MONTH)
check('close bulan membuat 2 jurnal', made == 2, str(made))
check('close second run idempoten', Move._namlah_close_month(MONTH) == 0)

closings = Move.search([('x_namlah_rekap_key', 'ilike', 'TUTUP-BULAN|2026-10-01')])
check('2 jurnal TUTUP-BULAN', len(closings) == 2,
      str([(m.x_namlah_koloni_code, m.state, m.x_namlah_approval) for m in closings]))
check('jurnal close seimbang & posted',
      all(m.state == 'posted' and abs(sum(l.balance for l in m.line_ids)) < 0.01
          for m in closings))
check('analytic koloni terisi di jurnal close',
      all(l.analytic_distribution for m in closings for l in m.line_ids))

close_k1 = closings.filtered(lambda m: m.x_namlah_koloni_code == K1)
lines_k1 = close_k1.line_ids
earnings = account('3300')
net_earnings = sum(l.balance for l in lines_k1 if l.account_id == earnings)
check('3300 koloni 1 = laba 600.000', abs(net_earnings + 600000) < 0.01,
      'balance=%s (kredit = laba)' % net_earnings)
check('akun 4110 & 5210 ikut ditutup',
      any(l.account_id.code == '4110' and abs(l.debit - 750000) < 0.01 for l in lines_k1)
      and any(l.account_id.code == '5210' and abs(l.credit - 150000) < 0.01 for l in lines_k1))

after_close = Move.search_count([])
check('tidak ada jurnal tak terduga', after_close - before == 2,
      '%d -> %d' % (before, after_close))

# ---------------------------------------------------------------- 4. year end
income_move('F4QA-D', '4110', 300000, K1, YEAR_END)
made_year = Move._namlah_close_month(YEAR_END)
check('tutup Desember = bulanan + tahunan', made_year == 2, str(made_year))
year_moves = Move.search([('x_namlah_rekap_key', 'ilike', 'TUTUP-TAHUN|2026')])
check('jurnal TUTUP-TAHUN ada & posted',
      len(year_moves) == 1 and year_moves.state == 'posted',
      str([(m.ref, m.state) for m in year_moves]))
check('tutup tahun memakai 3300 -> 3200',
      any(l.account_id.code == '3200' for l in year_moves.line_ids)
      and any(l.account_id.code == '3300' for l in year_moves.line_ids),
      str([l.account_id.code for l in year_moves.line_ids]))

# ---------------------------------------------------------------- 5. migrasi
packages = Move._namlah_migration_packages()
check('paket M0–M3 tersedia', [p['code'] for p in packages] == ['M0', 'M1', 'M2', 'M3'],
      str([p['code'] for p in packages]))
check('semua paket berstatus template',
      all(p['status'] == 'template' for p in packages))
moves_before_preview = Move.search_count([])
preview_m0 = Move._namlah_migration_preview('M0')
check('preview M0 mengembalikan saldo',
      len(preview_m0) == 1 and bool(preview_m0[0]['balances']),
      str([b['code'] for b in preview_m0[0]['balances']]))
check('preview migrasi tidak membuat jurnal',
      Move.search_count([]) == moves_before_preview)

print()
print('RINGKASAN: %d PASS / %d FAIL' % (
    sum(1 for _, ok, _ in results if ok), sum(1 for _, ok, _ in results if not ok)))
env.cr.rollback()
print('ROLLBACK selesai — tidak ada data QA yang tersimpan.')
