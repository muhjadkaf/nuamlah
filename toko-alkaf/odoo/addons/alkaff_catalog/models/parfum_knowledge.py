"""Basis pengetahuan parfum Alkaff yang ikut terpasang bersama modul.

Record dibuat dari data/pengetahuan-parfum.json oleh data/knowledge.xml.
Isinya bersifat edukasi (keluarga, notes, deskriptor, accord, tema, frasa,
pagar klaim) dan bukan komposisi resmi pabrik maupun klaim identik brand.
"""
from odoo import fields, models


class ParfumKnowledge(models.Model):
    _name = 'alkaff.parfum.knowledge'
    _description = 'Pengetahuan Parfum Alkaff'
    _order = 'kategori, nama'

    kategori = fields.Selection([
        ('keluarga', 'Keluarga Aroma'),
        ('notes', 'Taksonomi Notes'),
        ('deskriptor', 'Deskriptor'),
        ('accord', 'Resep Accord'),
        ('tema', 'Tema Layanan'),
        ('frasa', 'Frasa Sensorik'),
        ('pagarKlaim', 'Pagar Klaim'),
    ], string='Kategori', required=True, index=True)
    nama = fields.Char(string='Nama / Judul', required=True, index=True)
    kunci = fields.Char(string='Kunci / Alias', index=True)
    ringkasan = fields.Text(string='Ringkasan')
    detail = fields.Text(string='Detail (JSON)')
    sumber = fields.Char(string='Sumber')
