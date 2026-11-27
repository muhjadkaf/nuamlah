"""Permintaan top-up E-Wallet anggota Namlah.

Alur: anggota request (amount, note) -> kasir/agen/Ratu/admin approve ->
saldo masuk sebagai `loyalty.history` (issued) pada `loyalty.card` milik
partner pemohon, tertaut ke record ini. Reject = tidak ada mutasi saldo.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class NamlahWalletTopup(models.Model):
    _name = 'x_namlah.wallet.topup'
    _inherit = ['mail.thread']
    _description = 'Permintaan Top-up E-Wallet'
    _order = 'create_date desc'

    partner_id = fields.Many2one(
        'res.partner', string='Pemohon', required=True, index=True, ondelete='cascade',
    )
    user_id = fields.Many2one(
        'res.users', string='User pemohon', index=True,
        default=lambda self: self.env.user, readonly=True,
    )
    x_koloni_code = fields.Char(string='Koloni', index=True)
    amount = fields.Float(string='Nominal', required=True, tracking=True)
    note = fields.Char(string='Catatan')
    state = fields.Selection(
        [('pending', 'Menunggu'), ('approved', 'Disetujui'), ('rejected', 'Ditolak')],
        default='pending', required=True, index=True, tracking=True, readonly=True,
    )
    reject_reason = fields.Char(string='Alasan penolakan', readonly=True)
    approved_by = fields.Many2one('res.users', string='Diproses oleh', readonly=True)
    approved_at = fields.Datetime(string='Diproses pada', readonly=True)
    card_id = fields.Many2one('loyalty.card', string='Kartu E-Wallet', readonly=True)

    @api.constrains('amount')
    def _check_amount(self):
        for rec in self:
            if rec.amount < 10_000:
                raise ValidationError(_('Nominal top-up minimal Rp 10.000.'))
            if rec.amount > 100_000_000:
                raise ValidationError(_('Nominal top-up maksimal Rp 100.000.000.'))

    def action_approve(self):
        """Setujui: kreditkan saldo. Idempotent - record approved tidak diproses ulang.

        Mengambil row lock (FOR UPDATE) agar dua approver yang klik bersamaan
        tidak mengkredit dua kali.
        """
        program = self.env.ref('namlah_wallet.ewallet_program')
        if self.ids:
            self.env.cr.execute(
                'SELECT id FROM x_namlah_wallet_topup WHERE id = ANY(%s) FOR UPDATE',
                (list(self.ids),),
            )
        for rec in self.filtered(lambda r: r.state == 'pending'):
            card = program._namlah_ensure_ewallet_card(rec.partner_id)
            card._adjust_points(
                rec.amount,
                description=f'Top-up E-Wallet (disetujui: {self.env.user.name})',
            )
            rec.write({
                'state': 'approved',
                'approved_by': self.env.user.id,
                'approved_at': fields.Datetime.now(),
                'card_id': card.id,
            })
        return True

    def action_reject(self, reason=None):
        if self.ids:
            self.env.cr.execute(
                'SELECT id FROM x_namlah_wallet_topup WHERE id = ANY(%s) FOR UPDATE',
                (list(self.ids),),
            )
        for rec in self.filtered(lambda r: r.state == 'pending'):
            rec.write({
                'state': 'rejected',
                'approved_by': self.env.user.id,
                'approved_at': fields.Datetime.now(),
                'reject_reason': (reason or '').strip() or False,
            })
        return True
