"""Langganan anggota Namlah — addon Odoo 20 Community.

Sumber kebenaran status langganan untuk Kartu Identitas Semut. Tidak memakai
modul Enterprise (`sale_subscription`, dll.) dan tidak mengubah perilaku e-Wallet.
"""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

_CURRENT_STATUSES = ('active', 'trial')


class XNamlahSubscription(models.Model):
    _name = 'x_namlah.subscription'
    _description = 'Langganan Anggota Namlah'
    _rec_name = 'x_plan_name'
    _order = 'x_end_date desc, id desc'

    x_partner_id = fields.Many2one(
        'res.partner', string='Semut / Pelanggan', required=True, index=True,
        ondelete='cascade')
    x_semut_id = fields.Char(
        related='x_partner_id.x_namlah_semut_id', string='Semut-ID',
        store=True, index=True, readonly=True)
    x_plan_code = fields.Char(string='Kode Paket', index=True)
    x_plan_name = fields.Char(string='Nama Paket', required=True)
    x_status = fields.Selection([
        ('trial', 'Trial'),
        ('active', 'Aktif'),
        ('past_due', 'Tunggakan'),
        ('expired', 'Kedaluwarsa'),
        ('cancelled', 'Dibatalkan'),
    ], string='Status', default='active', required=True, index=True)
    x_start_date = fields.Date(string='Mulai')
    x_end_date = fields.Date(string='Berakhir')
    x_amount = fields.Monetary(string='Nominal', currency_field='x_currency_id')
    x_currency_id = fields.Many2one(
        'res.currency', string='Mata Uang',
        default=lambda self: self.env.company.currency_id.id)
    x_auto_renew = fields.Boolean(string='Perpanjang otomatis', default=False)
    x_notes = fields.Text(string='Catatan internal')

    @api.constrains('x_start_date', 'x_end_date')
    def _check_dates(self):
        for rec in self:
            if (rec.x_start_date and rec.x_end_date
                    and rec.x_end_date < rec.x_start_date):
                raise ValidationError(
                    _('Tanggal berakhir tidak boleh sebelum tanggal mulai.'))

    def _is_current(self):
        self.ensure_one()
        if self.x_status not in _CURRENT_STATUSES:
            return False
        today = fields.Date.today()
        if self.x_start_date and self.x_start_date > today:
            return False
        if self.x_end_date and self.x_end_date < today:
            return False
        return True

    @api.model
    def current_for_partner(self, partner_id):
        """Langganan berlaku saat ini untuk partner, atau record kosong."""
        rows = self.search([
            ('x_partner_id', '=', partner_id),
            ('x_status', 'in', _CURRENT_STATUSES),
        ], limit=20)
        return next((row for row in rows if row._is_current()), self.browse())
