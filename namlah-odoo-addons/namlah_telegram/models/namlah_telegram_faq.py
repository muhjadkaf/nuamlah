from odoo import fields, models


class NamlahTelegramFaq(models.Model):
    _name = 'x_namlah.telegram.faq'
    _description = 'Namlah Telegram CS FAQ — Knowledge base CS AI'
    _order = 'sequence asc, id asc'

    sequence = fields.Integer(string='Urutan', default=10)
    question = fields.Char(string='Pertanyaan (contoh customer)', required=True, index=True)
    answer = fields.Text(string='Jawaban resmi', required=True)
    keyword = fields.Char(string='Kata kunci (opsional)', help='mis. "jam buka,tutup,operasional" — memudahkan pencarian internal.')
    active = fields.Boolean(string='Aktif', default=True)
