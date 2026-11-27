"""project.project: company_id diprioritaskan dari pemetaan koloni-code.

Compute bawaan Odoo hanya menurunkan company dari `account_id`/`partner_id`,
sehingga project yang dibuat otomatis API (user 2, root company) tidak akan
mengikuti koloni-nya. Di sini koloni-code menang; bila tidak ada kode koloni,
pakai account/partner, sisanya milik root Namlah Institute (global = Institute
only). Tidak ada project company_id NULL di scope ini.
"""
from odoo import api, models

from .koloni_scope import koloni_company_map, institute_company_id


class ProjectProject(models.Model):
    _inherit = 'project.project'

    @api.depends('account_id.company_id', 'partner_id.company_id', 'x_namlah_koloni_code')
    def _compute_company_id(self):
        cmap = koloni_company_map(self.env)
        institute = institute_company_id(self.env)
        for project in self:
            code = (project.x_namlah_koloni_code or '').strip()
            mapped = cmap.get(code) if code else None
            if mapped:
                project.company_id = mapped
                continue
            if project.account_id.company_id:
                project.company_id = project.account_id.company_id
            elif project.partner_id.company_id:
                project.company_id = project.partner_id.company_id
            else:
                project.company_id = institute or False
