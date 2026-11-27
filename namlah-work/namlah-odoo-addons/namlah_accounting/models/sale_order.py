"""F2 — rekap harian kasir (Y-3).

Tidak ada auto-invoice per SO. Semua SO kasir/agen pada satu hari, koloni, dan
kasir (Semut-ID) dikumpulkan menjadi SATU ``account.move`` rekap. Idempotensi
dijaga oleh ``x_namlah_rekap_key`` di jurnal dan ``x_namlah_rekap_move_id`` di SO.
"""
import logging
import re
from collections import defaultdict

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

SOURCE_APP = 'namlah-kasir'
ROLE_KASIR = 'kasir'
INCOME_ACCOUNT = '4110'
REKAP_JOURNAL_CODE = 'RKAS'

# Metode bayar → akun debit. QRIS/transfer sengaja masuk 1120 sementara sampai
# webhook settle (lihat rancangan §4); e-wallet memakai liabilitas 2140 (Y-4).
DEBIT_BY_PAYMENT = (
    ('e-wallet', '2140'), ('ewallet', '2140'), ('dompet', '2140'), ('poin', '2140'),
    ('qris', '1120'), ('transfer', '1120'), ('bank', '1120'),
    ('cod', '1130'), ('bayar di tempat', '1130'), ('tempo', '1130'),
    ('tunai', '1100'), ('cash', '1100'),
)
DEFAULT_DEBIT = '1100'


class SaleOrderNamlahJournal(models.Model):
    _inherit = 'sale.order'

    x_namlah_rekap_move_id = fields.Many2one(
        'account.move', string='Jurnal Rekap Kasir', readonly=True, copy=False,
        ondelete='set null', index=True)
    x_namlah_rekap_date = fields.Date(string='Tanggal Rekap', readonly=True, copy=False)

    # ----------------------------------------------------------------- helpers
    @api.model
    def _namlah_account(self, code):
        return self.env['account.account'].sudo().search([('code', '=', code)], limit=1)

    @api.model
    def _namlah_debit_account(self, note):
        text = re.sub(r'<[^>]+>', ' ', str(note or '')).lower()
        for needle, code in DEBIT_BY_PAYMENT:
            if needle in text:
                return self._namlah_account(code)
        return self._namlah_account(DEFAULT_DEBIT)

    @api.model
    def _namlah_rekap_journal(self):
        journal = self.env['account.journal'].sudo().search(
            [('code', '=', REKAP_JOURNAL_CODE)], limit=1)
        if journal:
            return journal
        company = self.env.company
        journal = self.env['account.journal'].sudo().create({
            'name': 'Rekap Kasir Namlah',
            'code': REKAP_JOURNAL_CODE,
            'type': 'general',
            'company_id': company.id,
        })
        _logger.info('Jurnal rekap kasir RKAS dibuat untuk company %s', company.id)
        return journal

    # -------------------------------------------------------------- rekap harian
    @api.model
    def _namlah_rekap_kasir(self, target_date=None):
        """Buat rekap untuk satu tanggal. Dipanggil cron / tombol / shell.

        :return: jumlah account.move rekap yang dibuat
        """
        target = target_date or fields.Date.today()
        if isinstance(target, str):
            target = fields.Date.from_string(target)

        orders = self.sudo().search([
            ('x_namlah_source_app', '=', SOURCE_APP),
            ('x_namlah_role_code', '=', ROLE_KASIR),
            ('state', 'in', ('draft', 'sale', 'done')),
            ('x_namlah_rekap_move_id', '=', False),
        ])
        orders = orders.filtered(
            lambda o: o.date_order and o.date_order.date() == target)
        if not orders:
            return 0

        groups = defaultdict(list)
        for order in orders:
            koloni = (order.x_namlah_koloni_code or '').strip() or 'KOLONI_PUSAT'
            semut = (order.x_namlah_semut_id or '').strip() or 'umum'
            groups[(koloni, semut)].append(order)

        Move = self.env['account.move'].sudo()
        journal = self._namlah_rekap_journal()
        income = self._namlah_account(INCOME_ACCOUNT)
        if not journal or not income:
            _logger.warning('Rekap kasir batal: jurnal RKAS/akun 4110 tidak tersedia')
            return 0

        made = 0
        for (koloni, semut), grouped in sorted(groups.items()):
            rows = self.browse([o.id for o in grouped])
            total = round(sum(float(o.amount_total or 0.0) for o in rows), 2)
            if abs(total) < 0.01:
                continue

            base_key = 'REKAP-KASIR|%s|%s|%s' % (target, koloni, semut)
            key, seq = base_key, 2
            while Move.search([('x_namlah_rekap_key', '=', key)], limit=1):
                key = '%s|%d' % (base_key, seq)
                seq += 1

            lines = []
            for order in rows:
                debit = self._namlah_debit_account(order.note)
                amount = round(float(order.amount_total or 0.0), 2)
                if not debit or abs(amount) < 0.01:
                    continue
                lines.append((0, 0, {
                    'account_id': debit.id,
                    'debit': amount,
                    'credit': 0.0,
                    'partner_id': order.partner_id.id or False,
                    'x_namlah_koloni_code': koloni,
                    'x_namlah_role_code': ROLE_KASIR,
                    'x_namlah_semut_id': semut,
                    'x_namlah_source_app': SOURCE_APP,
                }))
            lines.append((0, 0, {
                'account_id': income.id,
                'debit': 0.0,
                'credit': total,
                'x_namlah_koloni_code': koloni,
                'x_namlah_role_code': ROLE_KASIR,
                'x_namlah_semut_id': semut,
                'x_namlah_source_app': SOURCE_APP,
            }))

            approval = Move._namlah_decide_approval(total)
            move = Move.create({
                'move_type': 'entry',
                'journal_id': journal.id,
                'date': target,
                'ref': key,
                'narration': (
                    'Rekap harian kasir %s · koloni %s · kasir %s · %d order · total %s'
                ) % (target, koloni, semut, len(rows),
                     format(int(round(total)), ',').replace(',', '.')),
                'partner_id': rows[0].partner_id.id or False,
                'x_namlah_koloni_code': koloni,
                'x_namlah_role_code': ROLE_KASIR,
                'x_namlah_source_app': SOURCE_APP,
                'x_namlah_rekap_key': key,
                'x_namlah_approval': approval,
                'line_ids': lines,
            })
            rows.write({
                'x_namlah_rekap_move_id': move.id,
                'x_namlah_rekap_date': target,
            })
            move._namlah_post_or_request(total, koloni, 'Rekap kasir')
            made += 1

        _logger.info('Rekap kasir %s: %d jurnal dibuat dari %d order',
                     target, made, len(orders))
        return made

    def action_namlah_rekap_kasir(self):
        """Tombol manual dari form/list sale.order."""
        self._namlah_rekap_kasir()
        return True
