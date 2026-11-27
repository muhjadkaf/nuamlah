from odoo import fields, models


class XNamlahEbookCategory(models.Model):
    _name = 'x_namlah.ebook.category'
    _description = 'Namlah Pustaka — Kategori Ebook'
    _order = 'sequence, name'

    name = fields.Char(string='Kategori', required=True)
    sequence = fields.Integer(string='Urutan', default=10)
    active = fields.Boolean(string='Aktif', default=True)
    x_description = fields.Char(string='Deskripsi Singkat')
    x_ebook_ids = fields.One2many('x_namlah.ebook', 'x_category_id', string='Ebook')
