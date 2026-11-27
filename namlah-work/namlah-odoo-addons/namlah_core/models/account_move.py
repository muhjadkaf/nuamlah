from odoo import fields, models

class AccountMove(models.Model):
    _inherit = 'account.move'

    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_lokal_wilayah_code = fields.Char(string='Namlah Wilayah Code')
    x_namlah_source_app = fields.Char(string='Namlah Source App')
    x_namlah_template_code = fields.Char(string='Namlah Template Code')
    x_namlah_plan_code = fields.Char(string='Namlah Plan Code')


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_lokal_wilayah_code = fields.Char(string='Namlah Wilayah Code')
    x_namlah_source_app = fields.Char(string='Namlah Source App')
    x_namlah_template_code = fields.Char(string='Namlah Template Code')
    x_namlah_plan_code = fields.Char(string='Namlah Plan Code')
    x_namlah_price_kind = fields.Selection(
        selection=[('siang', 'Siang'), ('malam', 'Malam')],
        string='Namlah Price Kind',
        readonly=True,
        help='Ikut dari baris Sale Order asal (via _prepare_invoice_line).',
    )
