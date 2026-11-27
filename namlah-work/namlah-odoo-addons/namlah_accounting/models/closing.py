"""F4 — penutupan buku bulanan, kesiapan PPN (Y-5), paket migrasi M0–M3 (Y-2).

Penutupan hanya membaca baris jurnal yang sudah ``posted`` dan membuat SATU
``account.move`` per koloni per bulan. Kunci idempotensi
``TUTUP-BULAN|<tanggal-awal>|<koloni>`` mencegah penutupan ganda. Akun 1145/2195
sengaja tetap nonaktif sampai tanggal aktivasi PPN (default 1 Jan 2027) dan
perlu keputusan legal — modul ini TIDAK mengaktifkannya otomatis.

Paket migrasi M0–M3 hanya berupa **template** yang bisa ditinjau lewat
``_namlah_migration_packages()`` / ``_namlah_migration_preview()``. Tidak ada
jurnal yang dibuat dari paket ini sebelum owner menyetujui legal readiness.
"""
import logging
from datetime import timedelta

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

PPN_DATE_PARAM = 'namlah.ppn_activation_date'
PPN_DATE_DEFAULT = '2027-01-01'

RETAINED_EARNINGS = '3200'
CURRENT_EARNINGS = '3300'
CAPITAL = '3100'
PPN_INPUT = '1145'
PPN_OUTPUT = '2195'

INCOME_TYPES = {'income', 'income_other'}
EXPENSE_TYPES = {'expense', 'expense_direct_cost', 'expense_depreciation'}
DEFAULT_KOLONI = 'KOLONI_PUSAT'
CLOSE_JOURNAL_CODE = 'RKAS'

# Template penyesuaian Koperasi/Yayasan (Y-2). URUTAN M0 → M3.
# `lines` memakai kode akun agar tetap terbaca bila id akun berubah.
MIGRATION_PACKAGES = [
    {
        'code': 'M0',
        'name': 'Pemetaan ulang akun & saldo awal',
        'status': 'template',
        'note': 'Cocokkan kode CoA Institute ke CoA Koperasi/Yayasan; rekam saldo '
                'awal per 1 Januari tahun migrasi. Belum ada jurnal otomatis.',
        'lines': [
            {'debit': CAPITAL, 'credit': CAPITAL, 'note': 'Reklasifikasi modal Institute → Koperasi/Yayasan'},
        ],
    },
    {
        'code': 'M1',
        'name': 'Alih modal & laba ditahan',
        'status': 'template',
        'note': 'Pindahkan saldo 3100 dan 3200 ke buku entitas baru setelah akta '
                'Koperasi/Yayasan berlaku. Nilai diambil dari neraca penutup.',
        'lines': [
            {'debit': CAPITAL, 'credit': RETAINED_EARNINGS, 'note': 'Alih modal ke entitas baru'},
        ],
    },
    {
        'code': 'M2',
        'name': 'Alih liabilitas berjalan',
        'status': 'template',
        'note': 'Termasuk 2140 e-wallet, 2120 insentif driver, 2200 donasi terikat, '
                'dan 2190 utang pajak. Harus direkonsiliasi dengan daftar pemegang saldo.',
        'lines': [
            {'debit': '2140', 'credit': '2140', 'note': 'Alih liabilitas e-wallet'},
            {'debit': '2120', 'credit': '2120', 'note': 'Alih utang insentif driver'},
            {'debit': '2200', 'credit': '2200', 'note': 'Alih liabilitas donasi terikat'},
        ],
    },
    {
        'code': 'M3',
        'name': 'Tutup buku Institute & buka buku Koperasi/Yayasan',
        'status': 'template',
        'note': 'Jurnal penutup terakhir Institute, lalu saldo awal Koperasi/Yayasan. '
                'Dijalankan manual setelah persetujuan owner & audit.',
        'lines': [
            {'debit': CURRENT_EARNINGS, 'credit': RETAINED_EARNINGS, 'note': 'Tutup laba berjalan tahun berjalan'},
        ],
    },
]


class AccountMoveNamlahClosing(models.Model):
    _inherit = 'account.move'

    # ------------------------------------------------------------- helpers
    @api.model
    def _namlah_account(self, code):
        return self.env['account.account'].sudo().with_context(active_test=False).search(
            [('code', '=', code)], limit=1)

    @api.model
    def _namlah_close_journal(self):
        journal = self.env['account.journal'].sudo().search(
            [('code', '=', CLOSE_JOURNAL_CODE)], limit=1)
        if journal:
            return journal
        return self.env['account.journal'].sudo().create({
            'name': 'Rekap Kasir Namlah',
            'code': CLOSE_JOURNAL_CODE,
            'type': 'general',
            'company_id': self.env.company.id,
        })

    @api.model
    def _namlah_month_range(self, period_date=None):
        """Awal/akhir bulan untuk tanggal mana pun (default: bulan lalu)."""
        if isinstance(period_date, str):
            period_date = fields.Date.from_string(period_date)
        if not period_date:
            today = fields.Date.today()
            period_date = today.replace(day=1) - timedelta(days=1)
        first = period_date.replace(day=1)
        next_first = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
        last = next_first - timedelta(days=1)
        return first, last

    @api.model
    def _namlah_ppn_activation_date(self):
        raw = self.env['ir.config_parameter'].sudo().get_str(
            PPN_DATE_PARAM, PPN_DATE_DEFAULT)
        try:
            return fields.Date.from_string(raw)
        except (TypeError, ValueError):
            return fields.Date.from_string(PPN_DATE_DEFAULT)

    @api.model
    def _namlah_ppn_active(self, on_date=None):
        """Y-5: PPN baru aktif 1 Jan 2027 — tidak pernah mengaktifkan akun otomatis."""
        return (on_date or fields.Date.today()) >= self._namlah_ppn_activation_date()

    @api.model
    def _namlah_line_koloni(self, line, analytic_codes):
        code = (line.x_namlah_koloni_code or '').strip()
        if code:
            return code
        code = (line.move_id.x_namlah_koloni_code or '').strip()
        if code:
            return code
        for analytic_id in (line.analytic_distribution or {}):
            try:
                code = analytic_codes.get(int(analytic_id), '')
            except (TypeError, ValueError):
                code = ''
            if code:
                return code
        return DEFAULT_KOLONI

    # ------------------------------------------------------------- preview
    @api.model
    def _namlah_close_preview(self, period_date=None):
        """Angka penutupan per koloni tanpa membuat jurnal (dipakai QA/UI)."""
        first, last = self._namlah_month_range(period_date)
        analytic_codes = {
            a.id: a.code for a in self.env['account.analytic.account'].sudo().search([])
            if a.code
        }
        lines = self.env['account.move.line'].sudo().search([
            ('parent_state', '=', 'posted'),
            ('move_id.date', '>=', first),
            ('move_id.date', '<=', last),
            ('account_id.account_type', 'in', sorted(INCOME_TYPES | EXPENSE_TYPES)),
        ], limit=10000)

        raw = {}
        for line in lines:
            koloni = self._namlah_line_koloni(line, analytic_codes)
            account = line.account_id
            is_income = account.account_type in INCOME_TYPES
            amount = ((float(line.credit or 0.0) - float(line.debit or 0.0)) if is_income
                      else (float(line.debit or 0.0) - float(line.credit or 0.0)))
            if amount <= 0.0:
                continue
            bucket = raw.setdefault(koloni, {'income': 0.0, 'expense': 0.0, 'accounts': {}})
            key = (account.code or str(account.id), 'income' if is_income else 'expense')
            bucket['accounts'][key] = bucket['accounts'].get(key, 0.0) + amount
            bucket['income' if is_income else 'expense'] += amount

        result = []
        for koloni in sorted(raw):
            data = raw[koloni]
            accounts = [
                {'code': code, 'kind': kind, 'amount': round(value, 2)}
                for (code, kind), value in sorted(data['accounts'].items())
            ]
            result.append({
                'koloni': koloni,
                'dateFrom': str(first),
                'dateTo': str(last),
                'income': round(data['income'], 2),
                'expense': round(data['expense'], 2),
                'net': round(data['income'] - data['expense'], 2),
                'accounts': accounts,
            })
        return result

    # --------------------------------------------------------------- close
    @api.model
    def _namlah_close_month(self, period_date=None, koloni=None):
        """Buat jurnal penutup per koloni untuk satu bulan.

        Pendapatan ditutup ke 3300 (debit pendapatan, kredit 3300), beban
        ditutup dari 3300 (debit 3300, kredit beban). Bulan Desember tambahan
        memindahkan 3300 ke 3200. Mengembalikan jumlah jurnal yang dibuat.
        """
        first, last = self._namlah_month_range(period_date)
        preview = self._namlah_close_preview(first)
        if koloni:
            preview = [row for row in preview if row['koloni'] == koloni]
        if not preview:
            _logger.info('Tutup buku %s–%s: tidak ada baris posted', first, last)
            return 0

        journal = self._namlah_close_journal()
        earnings = self._namlah_account(CURRENT_EARNINGS)
        retained = self._namlah_account(RETAINED_EARNINGS)
        if not journal or not earnings or not retained:
            _logger.warning('Tutup buku batal: jurnal RKAS / akun 3300 / 3200 tidak lengkap')
            return 0

        Move = self.env['account.move'].sudo()
        made = 0
        year_end = first.month == 12
        for row in preview:
            key = 'TUTUP-BULAN|%s|%s' % (first, row['koloni'])
            if Move.search([('x_namlah_rekap_key', '=', key)], limit=1):
                continue

            lines = []
            for account_row in row['accounts']:
                account = self._namlah_account(account_row['code'])
                if not account:
                    continue
                amount = account_row['amount']
                if account_row['kind'] == 'income':
                    lines.append((0, 0, {
                        'account_id': account.id, 'debit': amount, 'credit': 0.0,
                        'x_namlah_koloni_code': row['koloni'],
                        'x_namlah_role_code': 'close',
                        'x_namlah_source_app': 'namlah-accounting',
                    }))
                else:
                    lines.append((0, 0, {
                        'account_id': account.id, 'debit': 0.0, 'credit': amount,
                        'x_namlah_koloni_code': row['koloni'],
                        'x_namlah_role_code': 'close',
                        'x_namlah_source_app': 'namlah-accounting',
                    }))
            lines += [
                (0, 0, {
                    'account_id': earnings.id, 'debit': 0.0, 'credit': row['income'],
                    'x_namlah_koloni_code': row['koloni'], 'x_namlah_role_code': 'close',
                    'x_namlah_source_app': 'namlah-accounting',
                }),
                (0, 0, {
                    'account_id': earnings.id, 'debit': row['expense'], 'credit': 0.0,
                    'x_namlah_koloni_code': row['koloni'], 'x_namlah_role_code': 'close',
                    'x_namlah_source_app': 'namlah-accounting',
                }),
            ]
            approval = Move._namlah_decide_approval(row['net'])
            move = Move.create({
                'move_type': 'entry',
                'journal_id': journal.id,
                'date': last,
                'ref': key,
                'narration': 'Tutup buku %s · koloni %s · pendapatan %s · beban %s' % (
                    first, row['koloni'], int(row['income']), int(row['expense'])),
                'x_namlah_koloni_code': row['koloni'],
                'x_namlah_role_code': 'close',
                'x_namlah_source_app': 'namlah-accounting',
                'x_namlah_rekap_key': key,
                'x_namlah_approval': approval,
                'line_ids': lines,
            })
            move._namlah_post_or_request(row['net'], row['koloni'], 'Tutup buku')
            made += 1

            if year_end:
                year_key = 'TUTUP-TAHUN|%s|%s' % (first.year, row['koloni'])
                if not Move.search([('x_namlah_rekap_key', '=', year_key)], limit=1):
                    net = abs(row['net'])
                    debit_account, credit_account = (
                        (earnings, retained) if row['net'] >= 0 else (retained, earnings))
                    year_move = Move.create({
                        'move_type': 'entry',
                        'journal_id': journal.id,
                        'date': last,
                        'ref': year_key,
                        'narration': 'Tutup tahun %s · koloni %s · laba berjalan %s' % (
                            first.year, row['koloni'], int(row['net'])),
                        'x_namlah_koloni_code': row['koloni'],
                        'x_namlah_role_code': 'close',
                        'x_namlah_source_app': 'namlah-accounting',
                        'x_namlah_rekap_key': year_key,
                        'x_namlah_approval': Move._namlah_decide_approval(net),
                        'line_ids': [
                            (0, 0, {
                                'account_id': debit_account.id, 'debit': net, 'credit': 0.0,
                                'x_namlah_koloni_code': row['koloni'],
                                'x_namlah_role_code': 'close',
                                'x_namlah_source_app': 'namlah-accounting',
                            }),
                            (0, 0, {
                                'account_id': credit_account.id, 'debit': 0.0, 'credit': net,
                                'x_namlah_koloni_code': row['koloni'],
                                'x_namlah_role_code': 'close',
                                'x_namlah_source_app': 'namlah-accounting',
                            }),
                        ],
                    })
                    year_move._namlah_post_or_request(
                        net, row['koloni'], 'Tutup tahun')
                    made += 1

        _logger.info('Tutup buku %s–%s: %d jurnal dibuat', first, last, made)
        return made

    def action_namlah_close_month(self):
        """Tombol manual (dipanggil dari shell / server action)."""
        self._namlah_close_month()
        return True

    # ------------------------------------------------------------ migrasi
    @api.model
    def _namlah_migration_packages(self):
        """Template M0–M3 untuk penyesuaian Koperasi/Yayasan (bukan eksekusi)."""
        return [dict(package, lines=[dict(line) for line in package['lines']])
                for package in MIGRATION_PACKAGES]

    @api.model
    def _namlah_migration_preview(self, package_code=None):
        """Hitung saldo akun yang terlibat pada paket migrasi, tanpa jurnal."""
        packages = self._namlah_migration_packages()
        if package_code:
            packages = [p for p in packages if p['code'] == package_code]
        result = []
        for package in packages:
            codes = sorted({line[side] for line in package['lines']
                            for side in ('debit', 'credit')})
            accounts = self.env['account.account'].sudo().with_context(
                active_test=False).search([('code', 'in', codes)])
            balances = []
            for account in accounts:
                balance = sum(float(l.balance or 0.0) for l in self.env[
                    'account.move.line'].sudo().search([
                        ('account_id', '=', account.id), ('parent_state', '=', 'posted')]))
                balances.append({
                    'code': account.code, 'name': account.name or '',
                    'balance': round(balance, 2),
                })
            result.append({
                'code': package['code'], 'name': package['name'],
                'status': package['status'], 'note': package['note'],
                'lines': package['lines'], 'balances': balances,
            })
        return result
