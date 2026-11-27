"""Mastery konsep per peserta, course, dan konsep.

Nilai mastery adalah turunan yang bisa dibangun ulang dari attempt. Placement
bersifat sementara dan hanya boleh dipromosikan setelah checkpoint H+1.
"""
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

_REVIEW_LADDER = (1, 3, 7, 14)


def _to_datetime(value):
    if isinstance(value, str):
        return fields.Datetime.from_string(value)
    return value


class AkademiMastery(models.Model):
    _name = 'akademi.mastery'
    _description = 'Mastery Konsep Akademi'
    _order = 'user_id, course_id, concept'

    user_id = fields.Many2one(
        'res.users', string='Peserta', required=True, index=True, ondelete='cascade')
    course_id = fields.Many2one(
        'slide.channel', string='Course', required=True, index=True, ondelete='cascade')
    concept = fields.Char(string='Konsep', size=64, required=True, index=True)
    mastery = fields.Float(string='Mastery', default=0.0)
    ease_factor = fields.Float(string='Faktor Kemudahan', default=2.5)
    interval_days = fields.Integer(string='Jarak Ulang (hari)', default=0)
    next_review_at = fields.Datetime(string='Ulang Berikutnya')
    last_review_at = fields.Datetime(string='Ulang Terakhir')
    provisional = fields.Boolean(string='Sementara', default=False)
    source = fields.Selection(
        [('attempt', 'Attempt'), ('placement', 'Placement'), ('manual', 'Manual')],
        string='Sumber', default='attempt', required=True, index=True)
    review_only = fields.Boolean(string='Hanya Ulang', default=False)
    home_course_id = fields.Many2one(
        'slide.channel', string='Course Pemilik Mastery', index=True, ondelete='set null')

    _user_course_concept_uniq = models.Constraint(
        'unique(user_id, course_id, concept)',
        'Mastery untuk pengguna, course, dan konsep ini sudah ada.')

    @api.constrains('mastery')
    def _check_mastery(self):
        for rec in self:
            if not 0.0 <= rec.mastery <= 1.0:
                raise ValidationError(_('Nilai mastery harus berada antara 0 dan 1.'))

    @api.constrains('source', 'provisional')
    def _check_placement(self):
        for rec in self:
            if rec.source == 'placement' and not rec.provisional:
                raise ValidationError(
                    _('Hasil placement wajib bertanda sementara sampai checkpoint H+1.'))

    def effective_mastery(self, as_of=None):
        """Mastery efektif dengan peluruhan ``m * 2 ** (-delta/30)``."""
        self.ensure_one()
        moment = _to_datetime(as_of) or fields.Datetime.now()
        reference = self.last_review_at or self.create_date
        if not reference:
            return max(0.0, min(1.0, self.mastery))
        delta_days = max(0.0, (moment - reference).total_seconds() / 86400.0)
        decayed = self.mastery * 2 ** (-delta_days / 30.0)
        return max(0.0, min(1.0, decayed))

    def _home_course_domain(self):
        self.ensure_one()
        return [
            ('user_id', '=', self.user_id.id),
            ('problem_id', '!=', False),
            ('problem_id.concept', '=', self.concept),
            '|',
            ('problem_id.home_course_id', '=', self.course_id.id),
            '&',
            ('problem_id.home_course_id', '=', False),
            ('problem_id.course_id', '=', self.course_id.id),
        ]

    def recompute_from_attempts(self):
        """Hitung ulang mastery dari attempt dengan bobot ``mastery_weight``."""
        now = fields.Datetime.now()
        for rec in self.sudo():
            if rec.source == 'placement' and rec.provisional:
                if not rec.next_review_at:
                    # Tentukan checkpoint H+1 lebih dulu sebelum ada promosi.
                    rec.schedule_next()
                    continue
                if rec.next_review_at > now:
                    # Placement belum melewati checkpoint H+1; jangan dipromosikan.
                    continue
            if rec.review_only or not rec.user_id or not rec.concept:
                continue
            attempts = self.env['akademi.attempt'].sudo().search(rec._home_course_domain())
            total, weight_sum, last_at = 0.0, 0.0, False
            for attempt in attempts:
                problem = attempt.problem_id
                if problem.review_only:
                    continue
                weight = problem.mastery_weight or 1.0
                total += weight * (attempt.score or 0.0)
                weight_sum += weight
                if attempt.occurred_at and (not last_at or attempt.occurred_at > last_at):
                    last_at = attempt.occurred_at
            if weight_sum <= 0:
                continue
            vals = {'mastery': max(0.0, min(1.0, total / weight_sum))}
            if last_at:
                vals['last_review_at'] = last_at
            if rec.source == 'placement':
                vals.update({'source': 'attempt', 'provisional': False})
            rec.write(vals)
            rec.schedule_next()
        return True

    def schedule_next(self):
        """Jadwalkan ulang pada tangga H+1/H+3/H+7/H+14."""
        now = fields.Datetime.now()
        for rec in self.sudo():
            base = rec.last_review_at or rec.create_date or now
            if rec.source == 'placement' and rec.provisional:
                interval = _REVIEW_LADDER[0]
            else:
                index = next(
                    (i for i, days in enumerate(_REVIEW_LADDER) if days > (rec.interval_days or 0)),
                    len(_REVIEW_LADDER) - 1,
                )
                if rec.effective_mastery(as_of=now) < 0.70 or rec.ease_factor < 2.0:
                    # Nilai atau faktor kemudahan rendah menahan tangga saat ini.
                    index = (_REVIEW_LADDER.index(rec.interval_days)
                             if rec.interval_days in _REVIEW_LADDER else 0)
                interval = _REVIEW_LADDER[index]
            rec.write({
                'interval_days': interval,
                'next_review_at': base + timedelta(days=interval),
            })
        return True
