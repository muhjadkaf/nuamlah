from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    x_namlah_telegram_chat_id = fields.Char(
        string='Telegram Chat ID', index=True,
        help='Chat ID Telegram partner — diisi otomatis saat user melakukan /start ke bot Namlah lewat tautan linking.',
    )
    x_namlah_telegram_username = fields.Char(string='Telegram Username')
    x_namlah_telegram_linked_at = fields.Datetime(string='Telegram Terhubung Pada')
