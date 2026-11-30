"""Analytic account otomatis untuk setiap kode koloni Namlah.

Keputusan Y-1 memakai hybrid bertahap: semua koloni tetap satu buku besar
(Namlah Institute) dan dipotong lewat analytic account. bila suatu hari koloni
perlu company sendiri, baris analytic ini tetap menjadi jejak dimensinya.
"""
import logging

from odoo import api, models

_logger = logging.getLogger(__name__)

PLAN_NAME = 'Namlah Koloni'


class ResPartnerNamlahAccounting(models.Model):
    _inherit = 'res.partner'

    @api.model
    def _namlah_accounting_plan(self):
        plan = self.env['account.analytic.plan'].sudo().search(
            [('name', '=', PLAN_NAME)], limit=1)
        if plan:
            return plan
        return self.env['account.analytic.plan'].sudo().create({
            'name': PLAN_NAME,
            'description': 'Dimensi koloni Namlah (Y-1 hybrid bertahap)',
        })

    @api.model
    def _namlah_analytic_has_lines(self, analytic):
        """Analytic account dengan line tidak boleh diubah company-nya."""
        self.env.cr.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_name = 'account_analytic_line'
              AND column_name ~ '^x_plan[0-9]+_id$'
        """)
        columns = [row[0] for row in self.env.cr.fetchall()] + ['account_id']
        where = ' OR '.join(f'{col} = %s' for col in columns)
        self.env.cr.execute(
            f'SELECT 1 FROM account_analytic_line WHERE {where} LIMIT 1',
            [analytic.id] * len(columns))
        return bool(self.env.cr.fetchone())

    @api.model
    def _namlah_shared_partner(self, partner):
        """Account shared (company_id=False) tak boleh menaut partner yang
        company-specific — check_company Odoo akan menolak. Nama partner sudah
        tercantum di analytic name, relasi partner dipertahankan di rule."""
        if partner and partner.company_id:
            _logger.info(
                'Analytic koloni: partner %s company-specific, tautan dilepas',
                partner.id)
            return None
        return partner

    @api.model
    def _namlah_ensure_analytic_for_code(self, code, partner=None):
        """Pastikan satu analytic account aktif dan shared untuk code. Idempoten."""
        code = (code or '').strip()
        if not code:
            return None
        Analytic = self.env['account.analytic.account'].sudo()
        plan = self._namlah_accounting_plan()
        shared_partner = self._namlah_shared_partner(partner)
        analytic = Analytic.search([
            ('code', '=', code),
            ('plan_id', '=', plan.id),
        ], limit=1)
        vals = {}
        if analytic:
            if analytic.company_id and not self._namlah_analytic_has_lines(analytic):
                vals['company_id'] = False
            wanted = shared_partner.id if shared_partner else False
            if analytic.partner_id.id != wanted:
                vals['partner_id'] = wanted
            if not analytic.active:
                vals['active'] = True
            if vals:
                analytic.write(vals)
            return analytic
        create_vals = {
            'name': (partner.name if partner else code) or code,
            'code': code,
            'plan_id': plan.id,
            'company_id': False,
            'active': True,
        }
        if shared_partner:
            create_vals['partner_id'] = shared_partner.id
        try:
            return Analytic.create(create_vals)
        except Exception:
            _logger.warning('Gagal membuat analytic account koloni %s', code, exc_info=True)
            return None

    @api.model_create_multi
    def create(self, vals_list):
        partners = super().create(vals_list)
        for partner in partners:
            code = partner.x_namlah_koloni_code
            if code:
                self._namlah_ensure_analytic_for_code(code, partner)
        return partners

    def write(self, vals):
        result = super().write(vals)
        if 'x_namlah_koloni_code' in vals:
            for partner in self:
                if partner.x_namlah_koloni_code:
                    self._namlah_ensure_analytic_for_code(
                        partner.x_namlah_koloni_code, partner)
        return result

    @api.model
    def _namlah_backfill_analytic_accounts(self):
        """Buat analytic account untuk semua kode koloni yang sudah dipakai."""
        partners = self.sudo().search([('x_namlah_koloni_code', '!=', False)])
        by_code = {}
        for partner in partners:
            code = (partner.x_namlah_koloni_code or '').strip()
            if not code:
                continue
            if code not in by_code or partner.x_namlah_is_koloni:
                by_code[code] = partner
        filled = 0
        for code, partner in by_code.items():
            if self._namlah_ensure_analytic_for_code(code, partner):
                filled += 1
        _logger.info('Analytic koloni Namlah: %d kode dipastikan', filled)
        return filled

    @api.model
    def namlah_accounting_safe_load_data(self):
        """Manifest-safe loader for guarded accounting data files.

        DB namlah has pre-existing accounts/journals/categories with same codes
        but conflicting xmlids/external refs. Loading raw data files can fail;
        this method uses savepoint+reconcile+filtered load and is idempotent.
        """
        try:
            from odoo.addons.namlah_accounting.hooks import _load_safe_data_file, _SAFE_DATA_FILES
        except Exception:
            _logger.exception('namlah_accounting: cannot import safe loader hooks')
            return False
        for filename in _SAFE_DATA_FILES:
            try:
                _load_safe_data_file(self.env, 'namlah_accounting', filename)
            except Exception:
                _logger.exception('namlah_accounting: safe load failed for %s', filename)
        return True
