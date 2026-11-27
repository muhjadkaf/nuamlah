"""Attempt akademi bersifat append-only.

Koreksi selalu berupa baris/event baru bertanda ``correction_of``. Penulisan
langsung hanya diperbolehkan untuk base.group_system; layanan lain memakai
metode eksplisit seperti ``claim_guest_attempts``.
"""
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class AkademiAttempt(models.Model):
    _name = 'akademi.attempt'
    _description = 'Attempt Soal Akademi'
    _order = 'occurred_at desc, id desc'

    problem_id = fields.Many2one(
        'akademi.problem', string='Soal', required=True, index=True,
        ondelete='restrict')
    correction_of = fields.Many2one(
        'akademi.attempt', string='Koreksi dari', index=True, ondelete='restrict')
    user_id = fields.Many2one(
        'res.users', string='Peserta', index=True, ondelete='set null')
    guest_uuid = fields.Char(string='UUID Tamu', size=64, index=True, copy=False)
    attempt_uuid = fields.Char(
        string='UUID Attempt', size=64, required=True, index=True, copy=False)
    event_uid = fields.Char(
        string='UID Event', size=128, required=True, index=True, copy=False)
    session_uuid = fields.Char(string='UUID Sesi', size=64, index=True)
    answer_json = fields.Text(string='Jawaban Peserta')
    is_correct = fields.Boolean(string='Benar', default=False)
    score = fields.Float(string='Skor', default=0.0)
    feedback_json = fields.Text(string='Umpan Balik')
    duration_ms = fields.Integer(string='Durasi (ms)', default=0)
    occurred_at = fields.Datetime(string='Waktu Kejadian', default=lambda self: fields.Datetime.now())
    karma_awarded = fields.Integer(string='Karma Diberikan', default=0)
    mastery_delta = fields.Float(string='Perubahan Mastery', default=0.0)

    _attempt_uuid_uniq = models.Constraint(
        'unique(attempt_uuid)', 'UUID attempt sudah digunakan.')
    _event_uid_uniq = models.Constraint(
        'unique(event_uid)', 'UID event sudah digunakan.')

    @api.constrains('duration_ms')
    def _check_duration(self):
        for rec in self:
            if rec.duration_ms < 300:
                raise ValidationError(
                    _('Durasi jawaban minimal 300 milidetik. Attempt terlalu cepat ditolak.'))

    @api.constrains('score')
    def _check_score(self):
        for rec in self:
            if not 0.0 <= rec.score <= 1.0:
                raise ValidationError(_('Skor attempt harus berada antara 0 dan 1.'))

    def write(self, vals):
        """Tolak perubahan langsung; koreksi memakai baris baru."""
        if self and not (self.env.su or self.env.user.has_group('base.group_system')):
            raise UserError(
                _('Attempt bersifat append-only. Gunakan baris baru dengan kolom koreksi dari; '
                  'hanya administrator yang boleh mengubah catatan ini.'))
        return super().write(vals)

    def unlink(self):
        """Tolak penghapusan catatan attempt kecuali administrator."""
        if self and not (self.env.su or self.env.user.has_group('base.group_system')):
            raise UserError(
                _('Attempt bersifat append-only dan tidak boleh dihapus. '
                  'Hubungi administrator bila ada data yang perlu dikoreksi.'))
        return super().unlink()

    @api.model
    def claim_guest_attempts(self, user_id, guest_uuid):
        """Klaim attempt tamu ke akun Odoo dengan UUID attempt tetap.

        Baris lama tidak disalin dan tidak dihapus: hanya kepemilikan yang
        ditempelkan ke pengguna sehingga idempotensi ``attempt_uuid`` utuh.
        """
        guest_uuid = (guest_uuid or '').strip()
        if not guest_uuid:
            raise UserError(_('UUID tamu wajib diisi untuk klaim attempt.'))
        user = self.env['res.users'].sudo().browse(int(user_id))
        if not user.exists():
            raise UserError(_('Pengguna tujuan klaim tidak ditemukan.'))
        if not (self.env.su or self.env.uid == user.id
                or self.env.user.has_group('base.group_system')):
            raise UserError(_('Anda hanya boleh mengklaim attempt untuk akun sendiri.'))
        attempts = self.sudo().search([
            ('guest_uuid', '=', guest_uuid),
            ('user_id', '=', False),
        ])
        if attempts:
            attempts.write({'user_id': user.id})
        return attempts.with_env(self.env)
