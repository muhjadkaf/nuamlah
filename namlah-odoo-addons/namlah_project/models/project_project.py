from odoo import api, fields, models


class ProjectProject(models.Model):
    _inherit = 'project.project'

    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_lokal_wilayah_code = fields.Char(string='Namlah Wilayah Code')
    x_namlah_source_app = fields.Char(string='Namlah Source App')
    x_namlah_template_code = fields.Char(string='Namlah Template Code')
    x_namlah_plan_code = fields.Char(string='Namlah Plan Code')

    # ----------------------------------------------------------- service API
    @api.model
    def namlah_ensure_project(self, vals):
        """Pastikan project Namlah ada, tanpa membuat duplikat.

        Dedup memakai pasangan ``x_namlah_koloni_code`` +
        ``x_namlah_template_code``. Bila kedua kode kosong, dedup jatuh ke
        ``name``. Project baru dibuat dengan hak service.

        :param dict vals: vals ``project.project``
        :return: record project yang sudah ada atau yang baru dibuat
        """
        vals = dict(vals or {})
        koloni = (vals.get('x_namlah_koloni_code') or '').strip()
        template = (vals.get('x_namlah_template_code') or '').strip()
        name = (vals.get('name') or '').strip()

        Project = self.sudo()
        domain = []
        if koloni:
            domain.append(('x_namlah_koloni_code', '=', koloni))
        if template:
            domain.append(('x_namlah_template_code', '=', template))
        if not domain and name:
            domain = [('name', '=', name)]

        if not domain:
            return Project.create(vals)
        existing = Project.search(domain, limit=1, order='id asc')
        return existing or Project.create(vals)

    def namlah_patch_project(self, vals):
        """Tulis field project Namlah lewat Service API (hak service).

        :param dict vals: vals ``project.project`` yang akan ditulis
        :return: self (untuk chaining)
        """
        self.ensure_one()
        self.sudo().write(dict(vals or {}))
        return self
