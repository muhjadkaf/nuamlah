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

    @api.model
    def _namlah_get_kurasi_project(self, koloni_code, company_id=None, wilayah_code=None):
        """Cari/buat project kurasi khusus wilayah (idempoten)."""
        code = (koloni_code or '').strip() or False
        domain = [
            ('x_namlah_is_kurasi', '=', True),
            ('x_namlah_koloni_code', '=', code),
        ]
        if company_id:
            domain.append(('company_id', '=', company_id))
        project = self.sudo().search(domain, limit=1)
        vals = {
            'name': f'Kurasi Katalog - Wilayah {code or "Umum"}',
            'x_namlah_koloni_code': code,
            'x_lokal_wilayah_code': (wilayah_code or code or False),
            'x_namlah_source_app': 'namlah-catalog',
            'x_namlah_template_code': 'kurasi_katalog',
            'x_namlah_plan_code': f'kurasi_katalog.{code or "umum"}',
            'x_namlah_is_kurasi': True,
        }
        if company_id:
            vals['company_id'] = company_id
        if not project:
            project = self.sudo().create(vals)
        else:
            patch = {k: v for k, v in vals.items() if k != 'name' and not project[k]}
            if company_id and not project.company_id:
                patch['company_id'] = company_id
            if patch:
                project.sudo().write(patch)
        project._namlah_ensure_kurasi_stages()
        return project

    def _namlah_ensure_kurasi_stages(self):
        Stage = self.env['project.task.type']
        for project in self:
            existing = Stage.search([('project_ids', 'in', project.ids)])
            existing_names = set(existing.mapped('name'))
            for name, seq, fold in _KURASI_STAGES:
                if name in existing_names:
                    continue
                Stage.create({
                    'name': name,
                    'sequence': seq,
                    'fold': fold,
                    'project_ids': [(6, 0, [project.id])],
                })

    def _namlah_kurasi_stage(self, name):
        self.ensure_one()
        return self.env['project.task.type'].search([
            ('project_ids', 'in', self.ids),
            ('name', '=', name),
        ], limit=1)
