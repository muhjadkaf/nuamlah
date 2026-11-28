from odoo import api, fields, models


class ProjectTaskType(models.Model):
    _inherit = 'project.task.type'

    x_namlah_sop_article_id = fields.Integer(string='Namlah SOP Article ID')
    x_namlah_sop_step_code = fields.Char(string='Namlah SOP Step Code')
    x_namlah_required_proof = fields.Char(string='Namlah Required Proof')
    x_namlah_checklist_json = fields.Text(string='Namlah Checklist JSON')
    x_namlah_mobile_hint = fields.Char(string='Namlah Mobile Hint')

    # ----------------------------------------------------------- service API
    @api.model
    def namlah_ensure_stage(self, project, vals):
        """Pastikan stage project ada, tanpa membuat duplikat.

        Stage dicari berdasarkan ``name`` yang terhubung ke ``project``
        (field ``project_ids``). Bila belum ada, stage dibuat dengan hak
        service dan ditautkan ke project tersebut.

        :param project: record ``project.project`` (atau id-nya)
        :param dict vals: vals ``project.task.type``
        :return: record stage yang sudah ada atau yang baru dibuat
        """
        vals = dict(vals or {})
        if isinstance(project, int):
            project = self.env['project.project'].browse(project)

        Stage = self.sudo()
        name = (vals.get('name') or '').strip()
        domain = []
        if name:
            domain.append(('name', '=', name))
        if project:
            domain.append(('project_ids', 'in', project.ids))
        if not domain:
            return Stage.create(vals)

        existing = Stage.search(domain, limit=1, order='id asc')
        if existing:
            return existing

        create_vals = dict(vals)
        if project:
            create_vals['project_ids'] = [(4, project.id)]
        return Stage.create(create_vals)

    def namlah_patch_stage(self, vals):
        """Tulis field stage Namlah lewat Service API (hak service).

        :param dict vals: vals ``project.task.type`` yang akan ditulis
        :return: self (untuk chaining)
        """
        self.ensure_one()
        self.sudo().write(dict(vals or {}))
        return self
