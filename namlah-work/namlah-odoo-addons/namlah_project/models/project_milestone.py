from odoo import api, fields, models


class ProjectMilestone(models.Model):
    _inherit = 'project.milestone'

    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_lokal_wilayah_code = fields.Char(string='Namlah Wilayah Code')
    x_namlah_source_app = fields.Char(string='Namlah Source App')
    x_namlah_template_code = fields.Char(string='Namlah Template Code')
    x_namlah_plan_code = fields.Char(string='Namlah Plan Code')

    # ----------------------------------------------------------- service API
    @api.model
    def namlah_ensure_milestone(self, vals):
        """Pastikan milestone Namlah ada, tanpa membuat duplikat.

        Dedup memakai ``name`` + ``project_id`` bila keduanya tersedia;
        bila salah satu tidak ada, dipakai field yang ada. Milestone baru
        dibuat dengan hak service.

        :param dict vals: vals ``project.milestone``
        :return: record milestone yang sudah ada atau yang baru dibuat
        """
        vals = dict(vals or {})
        Milestone = self.sudo()
        domain = []
        name = (vals.get('name') or '').strip()
        if name:
            domain.append(('name', '=', name))
        if vals.get('project_id'):
            domain.append(('project_id', '=', vals['project_id']))

        if domain:
            existing = Milestone.search(domain, limit=1, order='id asc')
            if existing:
                return existing
        return Milestone.create(vals)
