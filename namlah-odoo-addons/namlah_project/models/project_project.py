import logging
import uuid

from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class ProjectProject(models.Model):
    _inherit = 'project.project'

    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_lokal_wilayah_code = fields.Char(string='Namlah Wilayah Code')
    x_namlah_source_app = fields.Char(string='Namlah Source App')
    x_namlah_template_code = fields.Char(string='Namlah Template Code')
    x_namlah_plan_code = fields.Char(string='Namlah Plan Code')

    _NAMLAH_AUDIT_FIELDS = (
        'name', 'active', 'user_id', 'partner_id', 'company_id',
        'x_namlah_koloni_code', 'x_namlah_template_code', 'x_namlah_plan_code',
    )

    @staticmethod
    def _namlah_audit_val(v):
        if hasattr(v, 'ids'):
            return v.ids
        if hasattr(v, 'id'):
            return v.id
        return v

    def _namlah_emit_audit(self, changes):
        self.ensure_one()
        Event = self.env.get('x_namlah.event')
        if Event is None or not changes:
            return
        koloni = (self.x_namlah_koloni_code or '').strip() or 'GLOBAL'
        actor = self.env.user.login or str(self.env.uid)
        try:
            event_id = f'evt-{uuid.uuid4().hex[:16]}'
            Event.sudo().create({
                'x_event_id': event_id,
                'x_type': 'project.audit.write',
                'x_waktu': fields.Datetime.now(),
                'x_asal': 'namlah_project',
                'x_aktor': actor,
                'x_koloni': koloni,
                'x_kunci_idempoten': f'project.audit.write:{self.id}:{event_id}',
                'x_payload': {'project_id': self.id, 'project_name': self.name, 'changes': changes},
            })
        except Exception:
            _logger.exception('project.audit.write failed for project %s', self.id)

    def write(self, vals):
        tracked = [f for f in self._NAMLAH_AUDIT_FIELDS if f in vals and f in self._fields]
        old = {}
        if tracked:
            for rec in self:
                old[rec.id] = {f: self._namlah_audit_val(rec[f]) for f in tracked}
        res = super().write(vals)
        if tracked:
            for rec in self:
                before = old.get(rec.id, {})
                after = {f: self._namlah_audit_val(rec[f]) for f in tracked}
                changes = {f: {'before': before.get(f), 'after': after.get(f)}
                           for f in tracked if before.get(f) != after.get(f)}
                if changes:
                    rec._namlah_emit_audit(changes)
        return res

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
