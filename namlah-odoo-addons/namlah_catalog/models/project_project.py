from odoo import api, fields, models

_KURASI_STAGES = [
    ('Diusulkan', 10, False),
    ('Validasi Ratu', 20, False),
    ('Terbit', 30, True),
    ('Ditolak', 40, True),
]


class ProjectProject(models.Model):
    _inherit = 'project.project'

    x_namlah_is_kurasi = fields.Boolean(string='Project Kurasi Katalog', default=False, copy=False)
    # ADR-002 §11.1: koloni = hr.department, bukan company.
    x_namlah_department_id = fields.Many2one(
        'hr.department', string='Koloni (hr.department)', index=True, ondelete='set null')

    @api.model
    def _namlah_get_kurasi_project(self, koloni_code, company_id=None, wilayah_code=None):
        """Cari/buat project kurasi khusus koloni (idempoten).

        ADR-002 §11.1 — scope = `x_namlah_koloni_code` + `hr.department`.
        `company_id` adalah argumen legacy yang DITERIMA untuk kompatibilitas
        caller lama tetapi TIDAK dipakai sebagai discriminator (ADR-002 §7.5
        transitional; sunset: setelah semua caller memakai kode/department).
        """
        code = (koloni_code or '').strip() or False
        domain = [
            ('x_namlah_is_kurasi', '=', True),
            ('x_namlah_koloni_code', '=', code),
        ]
        project = self.sudo().search(domain, limit=1)
        department = self.env['hr.department'].sudo().search([
            ('x_namlah_koloni_code', '=', code),
        ], limit=1) if code else self.env['hr.department']
        vals = {
            'name': f'Kurasi Katalog - Wilayah {code or "Umum"}',
            'x_namlah_koloni_code': code,
            'x_namlah_department_id': department.id or False,
            'x_lokal_wilayah_code': (wilayah_code or code or False),
            'x_namlah_source_app': 'namlah-catalog',
            'x_namlah_template_code': 'kurasi_katalog',
            'x_namlah_plan_code': f'kurasi_katalog.{code or "umum"}',
            'x_namlah_is_kurasi': True,
        }
        if not project:
            project = self.namlah_ensure_project(vals)
        else:
            patch = {k: v for k, v in vals.items() if k != 'name' and not project[k]}
            if patch:
                project.namlah_patch_project(patch)
        project._namlah_ensure_kurasi_stages()
        return project


class ProjectTask(models.Model):
    _inherit = 'project.task'

    # ADR-002 §11.1 — department koloni untuk task kurasi (bukan company koloni).
    x_namlah_department_id = fields.Many2one(
        'hr.department', string='Koloni (hr.department)', index=True, ondelete='set null')

    def _namlah_ensure_kurasi_stages(self):
        Stage = self.env['project.task.type']
        for project in self:
            existing = Stage.search([('project_ids', 'in', project.ids)])
            existing_names = set(existing.mapped('name'))
            for name, seq, fold in _KURASI_STAGES:
                if name in existing_names:
                    continue
                Stage.namlah_ensure_stage(project, {
                    'name': name,
                    'sequence': seq,
                    'fold': fold,
                })

    def _namlah_kurasi_stage(self, name):
        self.ensure_one()
        return self.env['project.task.type'].search([
            ('project_ids', 'in', self.ids),
            ('name', '=', name),
        ], limit=1)
