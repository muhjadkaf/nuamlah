"""F2 — rekap trip driver/kurir (Y-6).

Trip yang sudah punya invoice customer tidak masuk jurnal pendapatan rekap
(1140/4120/4130) agar pendapatan tidak dobel; invoice SO menjadi satu-satunya
pendapatan. Insentif driver tetap diakcrual (5210/2120) untuk SEMUA trip.
Besaran insentif diambil dari ``namlah.driver_incentive_rate`` (default 10%)
supaya bisa disesuaikan owner tanpa mengubah kode.
"""
import logging
from collections import defaultdict

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

RATE_PARAM = 'namlah.driver_incentive_rate'
RATE_DEFAULT = 0.1
RECEIVABLE_ACCOUNT = '1140'
INCENTIVE_EXPENSE = '5210'
INCENTIVE_PAYABLE = '2120'
INCOME_TRANSPORT = '4130'
INCOME_COURIER = '4120'
REKAP_JOURNAL_CODE = 'RKAS'

TRANSPORT_ROLES = ('ojek', 'angkot', 'antarkota', 'becak', 'buskota',
                   'kereta', 'shuttle', 'taxi')
COURIER_ROLES = ('kurir', 'jastip')


class ProjectTaskNamlahJournal(models.Model):
    _inherit = 'project.task'

    x_namlah_revenue_move_id = fields.Many2one(
        'account.move', string='Jurnal Pendapatan Trip', readonly=True, copy=False)
    x_namlah_accrual_move_id = fields.Many2one(
        'account.move', string='Jurnal Insentif Driver', readonly=True, copy=False)
    x_namlah_rekap_date = fields.Date(string='Tanggal Rekap Trip', readonly=True, copy=False)

    @api.model
    def _namlah_incentive_rate(self):
        return max(0.0, float(self.env['ir.config_parameter'].sudo().get_float(
            RATE_PARAM, RATE_DEFAULT) or RATE_DEFAULT))

    @api.model
    def _namlah_account(self, code):
        return self.env['account.account'].sudo().search([('code', '=', code)], limit=1)

    @api.model
    def _namlah_rekap_journal(self):
        journal = self.env['account.journal'].sudo().search(
            [('code', '=', REKAP_JOURNAL_CODE)], limit=1)
        if journal:
            return journal
        return self.env['account.journal'].sudo().create({
            'name': 'Rekap Kasir Namlah',
            'code': REKAP_JOURNAL_CODE,
            'type': 'general',
            'company_id': self.env.company.id,
        })

    @api.model
    def _namlah_rekap_driver(self, target_date=None):
        """Buat jurnal pendapatan gross + accrual insentif untuk trip selesai."""
        target = target_date or fields.Date.today()
        if isinstance(target, str):
            target = fields.Date.from_string(target)

        tasks = self.sudo().search([
            ('x_namlah_fare', '>', 0),
            ('x_namlah_accrual_move_id', '=', False),
            ('stage_id.fold', '=', True),
        ])
        tasks = tasks.filtered(lambda t: t.write_date and t.write_date.date() == target)
        if not tasks:
            return 0

        journal = self._namlah_rekap_journal()
        accounts = {code: self._namlah_account(code) for code in (
            RECEIVABLE_ACCOUNT, INCENTIVE_EXPENSE, INCENTIVE_PAYABLE,
            INCOME_TRANSPORT, INCOME_COURIER)}
        if not journal or any(not accounts[c] for c in accounts):
            _logger.warning('Rekap driver batal: jurnal RKAS/akun 1140/5210/2120/4130/4120 tidak lengkap')
            return 0

        groups = defaultdict(list)
        for task in tasks:
            role = (task.x_namlah_role_code or '').strip().lower()
            kind = 'kurir' if role in COURIER_ROLES else 'angkutan'
            koloni = (task.x_namlah_koloni_code or '').strip() or 'KOLONI_PUSAT'
            driver = task.user_ids[:1] or self.env.user
            groups[(koloni, driver.id, kind)].append(task)

        Move = self.env['account.move'].sudo()
        rate = self._namlah_incentive_rate()
        made = 0
        for (koloni, driver_id, kind), grouped in sorted(groups.items(), key=lambda x: str(x[0])):
            rows = self.browse([t.id for t in grouped])
            # Pendapatan rekap HANYA untuk trip tanpa invoice. Trip ber-invoice
            # sudah menghasilkan account.move dari sale.order — jangan dobel.
            fare_rekap = round(sum(
                float(t.x_namlah_fare or 0.0) for t in rows
                if not getattr(t, 'x_namlah_invoice_id', False)), 2)
            fare_all = round(sum(float(t.x_namlah_fare or 0.0) for t in rows), 2)
            billed_count = len(rows.filtered(lambda t: getattr(t, 'x_namlah_invoice_id', False)))
            if abs(fare_all) < 0.01:
                continue
            incentive = round(fare_all * rate, 2)
            income = accounts[INCOME_COURIER if kind == 'kurir' else INCOME_TRANSPORT]
            base = 'REKAP-%s|%s|%s|%s' % (
                'KURIR' if kind == 'kurir' else 'DRIVER', target, koloni, driver_id)

            def new_move(key_suffix, narration, lines, amount):
                key = base + key_suffix
                seq, candidate = 2, key
                while Move.search([('x_namlah_rekap_key', '=', candidate)], limit=1):
                    candidate = '%s|%d' % (key, seq)
                    seq += 1
                approval = Move._namlah_decide_approval(amount)
                move = Move.create({
                    'move_type': 'entry',
                    'journal_id': journal.id,
                    'date': target,
                    'ref': candidate,
                    'narration': narration,
                    'x_namlah_koloni_code': koloni,
                    'x_namlah_role_code': 'kurir' if kind == 'kurir' else 'ojek',
                    'x_namlah_source_app': 'namlah-accounting',
                    'x_namlah_rekap_key': candidate,
                    'x_namlah_approval': approval,
                    'line_ids': lines,
                })
                move._namlah_post_or_request(amount, koloni, 'Rekap trip ' + kind)
                return move

            revenue_move = self.env['account.move'].sudo()
            if abs(fare_rekap) >= 0.01:
                revenue_line = [(0, 0, {
                    'account_id': accounts[RECEIVABLE_ACCOUNT].id,
                    'debit': fare_rekap, 'credit': 0.0,
                    'x_namlah_koloni_code': koloni,
                    'x_namlah_role_code': 'kurir' if kind == 'kurir' else 'ojek',
                    'x_namlah_source_app': 'namlah-accounting',
                }), (0, 0, {
                    'account_id': income.id,
                    'debit': 0.0, 'credit': fare_rekap,
                    'x_namlah_koloni_code': koloni,
                    'x_namlah_role_code': 'kurir' if kind == 'kurir' else 'ojek',
                    'x_namlah_source_app': 'namlah-accounting',
                })]
                revenue_move = new_move(
                    '|PENDAPATAN',
                    'Pendapatan %s %s · %s · %d trip rekap / %d trip ber-invoice · gross %s' % (
                        kind, target, koloni, len(rows) - billed_count, billed_count,
                        int(fare_rekap)),
                    revenue_line, fare_rekap)

            accrual_move = self.env['account.move'].sudo()
            if abs(incentive) >= 0.01:
                accrual_lines = [(0, 0, {
                    'account_id': accounts[INCENTIVE_EXPENSE].id,
                    'debit': incentive, 'credit': 0.0,
                    'x_namlah_koloni_code': koloni,
                    'x_namlah_role_code': 'kurir' if kind == 'kurir' else 'ojek',
                    'x_namlah_source_app': 'namlah-accounting',
                }), (0, 0, {
                    'account_id': accounts[INCENTIVE_PAYABLE].id,
                    'debit': 0.0, 'credit': incentive,
                    'x_namlah_koloni_code': koloni,
                    'x_namlah_role_code': 'kurir' if kind == 'kurir' else 'ojek',
                    'x_namlah_source_app': 'namlah-accounting',
                })]
                accrual_move = new_move(
                    '|INSENTIF',
                    'Accrual insentif %s %s · %s · %d trip · rate %s%% · %s' % (
                        kind, target, koloni, len(rows), int(rate * 100), int(incentive)),
                    accrual_lines, incentive)

            # Jurnal pendapatan HANYA ditautkan ke trip tanpa invoice; trip
            # ber-invoice cukup punya accrual insentif agar tidak tampak
            # seolah pendapatannya di-rekap dua kali.
            unbilled_rows = rows.filtered(lambda t: not getattr(t, 'x_namlah_invoice_id', False))
            accrual_rows = rows.filtered(lambda t: not getattr(t, 'x_namlah_accrual_move_id', False))
            if revenue_move and unbilled_rows:
                unbilled_rows.write({'x_namlah_revenue_move_id': revenue_move.id})
            if accrual_move and accrual_rows:
                accrual_rows.write({'x_namlah_accrual_move_id': accrual_move.id})
            rows.write({'x_namlah_rekap_date': target})
            made += 1

        return made
