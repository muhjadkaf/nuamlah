from odoo import fields, models


class NamlahTelegramLink(models.Model):
    _name = 'x_namlah.telegram.link'
    _description = 'Namlah Telegram Account Link'
    _order = 'create_date desc'

    code = fields.Char(string='Kode Linked', required=True, index=True)
    partner_id = fields.Many2one('res.partner', string='Partner', required=True, ondelete='cascade', index=True)
    user_id = fields.Many2one('res.users', string='User', ondelete='set null')
    expires_at = fields.Datetime(string='Kedaluwarsa', required=True)
    consumed = fields.Boolean(string='Terpakai', default=False, index=True)
