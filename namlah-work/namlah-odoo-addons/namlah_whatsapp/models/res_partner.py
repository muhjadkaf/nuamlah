from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    x_namlah_wa_phone = fields.Char(
        string='No. WhatsApp (override)',
        help='Kosongkan untuk memakai field Phone. Format bebas, dinormalisasi otomatis ke 62…',
    )
    x_namlah_wa_opt_in = fields.Boolean(
        string='Namlah WA Opt-in',
        default=False,
        help='Dipakai bila cakupan penerima di General Settings ▸ WhatsApp Namlah = "Hanya yang opt-in".',
    )
