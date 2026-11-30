"""Prasyarat course kanonik, termasuk deteksi cycle lintas course."""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class AkademiPrerequisite(models.Model):
    _name = 'akademi.prerequisite'
    _description = 'Prasyarat Course Akademi'
    _order = 'course_id, kind, id'

    course_id = fields.Many2one(
        'slide.channel', string='Course Tujuan', required=True, index=True, ondelete='cascade')
    required_course_id = fields.Many2one(
        'slide.channel', string='Course Prasyarat', index=True, ondelete='cascade')
    required_lesson_id = fields.Many2one(
        'slide.slide', string='Lesson Prasyarat', index=True, ondelete='cascade')
    kind = fields.Selection(
        [('hard', 'Hard'), ('soft', 'Soft')], string='Jenis', default='soft',
        required=True, index=True)
    min_mastery = fields.Float(string='Mastery Minimum', default=0.80)
    active = fields.Boolean(string='Aktif', default=True, index=True)
    code = fields.Char(string='Kode Edge', size=64, required=True, index=True)

    _code_uniq = models.Constraint('unique(code)', 'Kode prasyarat sudah digunakan.')
    _edge_uniq = models.Constraint(
        'unique(course_id, required_course_id, required_lesson_id)',
        'Edge prasyarat ini sudah terdaftar.')

    def _required_course(self):
        self.ensure_one()
        if self.required_course_id:
            return self.required_course_id
        return self.required_lesson_id.channel_id

    @api.constrains('min_mastery')
    def _check_min_mastery(self):
        for rec in self:
            if not 0.0 <= rec.min_mastery <= 1.0:
                raise ValidationError(_('Mastery minimum harus berada antara 0 dan 1.'))

    @api.constrains('course_id', 'required_course_id', 'required_lesson_id', 'active')
    def _check_edge(self):
        for rec in self:
            required_course = rec._required_course()
            if not required_course:
                raise ValidationError(
                    _('Prasyarat wajib memiliki course prasyarat atau lesson prasyarat.'))
            if rec.required_course_id and rec.required_lesson_id:
                lesson_course = rec.required_lesson_id.channel_id
                if lesson_course and lesson_course != rec.required_course_id:
                    raise ValidationError(
                        _('Course prasyarat harus sama dengan course pada lesson prasyarat.'))
            source = rec.course_id.id
            target = required_course.id
            if source and target and source == target:
                raise ValidationError(_('Prasyarat tidak boleh mengarah ke course dirinya sendiri.'))
            if not rec.active:
                continue
            adjacency = {}
            for edge in self.sudo().search([('active', '=', True)]):
                start, end = edge.course_id.id, edge._required_course().id
                if start and end and start != end:
                    adjacency.setdefault(start, set()).add(end)
            stack, seen = [target], set()
            detected = False
            while stack:
                node = stack.pop()
                if node == source:
                    detected = True
                    break
                if node in seen:
                    continue
                seen.add(node)
                stack.extend(adjacency.get(node, ()))
            if detected:
                raise ValidationError(
                    _('Prasyarat membentuk cycle lintas course. Hapus salah satu edge terlebih dahulu.'))

    @api.constrains('course_id', 'required_course_id', 'required_lesson_id')
    def _check_duplicate_edge(self):
        for rec in self:
            duplicate = self.sudo().search_count([
                ('course_id', '=', rec.course_id.id),
                ('required_course_id', '=', rec.required_course_id.id),
                ('required_lesson_id', '=', rec.required_lesson_id.id),
                ('id', '!=', rec.id),
            ])
            if duplicate:
                raise ValidationError(_('Kombinasi course dan prasyarat ini sudah ada.'))

    @api.model
    def active_edges_for(self, course_id):
        """Kembalikan edge aktif untuk satu course target."""
        target_id = course_id.id if hasattr(course_id, 'id') else course_id
        return self.sudo().search([
            ('course_id', '=', target_id),
            ('active', '=', True),
        ], order='kind desc, id')
