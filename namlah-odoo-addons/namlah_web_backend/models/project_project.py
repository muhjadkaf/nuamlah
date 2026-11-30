"""project.project: company_id = mirror ledger tunggal (ADR-002 §7.5).

Compute bawaan Odoo menurunkan company dari `account_id`/`partner_id`; dulu
kode koloni dipetakan ke company koloni. Sesuai D1/§11.1 pemetaan itu dihapus:
semua project memakai satu company pembukuan (Yayasan). Koloni aktif dibaca
dari `hr.department.x_namlah_koloni_code` + membership aktif, bukan company.

`account_id`/`partner_id`/`x_namlah_koloni_code` tetap menjadi trigger
recompute agar perilaku lama tidak berubah, tetapi nilainya bukan discriminator
lagi. Mirror ini bukan pembeda utama. Sunset: 2026-12-31.
"""
from odoo import api, models

from .koloni_scope import ledger_company_id


class ProjectProject(models.Model):
    _inherit = 'project.project'

    @api.depends('account_id.company_id', 'partner_id.company_id', 'x_namlah_koloni_code')
    def _compute_company_id(self):
        cid = ledger_company_id(self.env)
        for project in self:
            project.company_id = cid
