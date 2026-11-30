from odoo import api, fields, models

# (name, sequence, fold, sop_step_code, required_proof)
_PINJAM_STAGES = [
    ('Diajukan', 10, False, 'pinjam_requested', False),
    ('Siap Diambil', 20, False, 'pinjam_ready', False),
    ('Dipinjam', 30, False, 'pinjam_active', False),
    ('Menunggu Kembali', 40, False, 'pinjam_returned', False),
    ('Selesai', 50, True, 'pinjam_done', False),
    ('Dibatalkan', 60, True, 'pinjam_cancelled', False),
]


class ProjectProject(models.Model):
    _inherit = 'project.project'

    x_namlah_is_pinjam = fields.Boolean(
        string='Project Pinjam Namlah',
        default=False,
        copy=False,
    )

    @api.model
    def _namlah_get_pinjam_project(self, koloni_code, company_id=None, wilayah_code=None):
        """Cari/buat project pinjam khusus wilayah (idempoten)."""
        code = (koloni_code or '').strip() or 'Umum'
        domain = [
            ('x_namlah_is_pinjam', '=', True),
            ('x_namlah_koloni_code', '=', code),
        ]
        if company_id:
            domain.append(('company_id', '=', company_id))
        project = self.sudo().search(domain, limit=1)
        vals = {
            'name': f'Pinjam Barang - Wilayah {code}',
            'x_namlah_koloni_code': code,
            'x_lokal_wilayah_code': (wilayah_code or code),
            'x_namlah_source_app': 'namlah-pinjam',
            'x_namlah_template_code': 'pinjam_barang',
            'x_namlah_plan_code': f'pinjam_barang.{code}',
            'x_namlah_is_pinjam': True,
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
        project._namlah_ensure_pinjam_stages()
        return project

    def _namlah_ensure_pinjam_stages(self):
        Stage = self.env['project.task.type'].sudo()
        for project in self:
            existing = Stage.search([('project_ids', 'in', project.ids)])
            by_name = {s.name: s for s in existing}
            for name, seq, fold, step_code, required_proof in _PINJAM_STAGES:
                stage = by_name.get(name)
                vals = {
                    'sequence': seq,
                    'fold': fold,
                    'x_namlah_sop_step_code': step_code,
                    'x_namlah_required_proof': 'photo' if required_proof else False,
                }
                if stage:
                    patch = {k: v for k, v in vals.items() if not stage[k] and v is not False}
                    # always ensure step code/fold/sequence correctness
                    patch.update({'sequence': seq, 'fold': fold, 'x_namlah_sop_step_code': step_code})
                    stage.sudo().write(patch)
                    continue
                Stage.create({
                    'name': name,
                    'project_ids': [(6, 0, [project.id])],
                    **vals,
                })

    def _namlah_pinjam_stage(self, name):
        self.ensure_one()
        return self.env['project.task.type'].sudo().search([
            ('project_ids', 'in', self.ids),
            ('name', '=', name),
        ], limit=1)
