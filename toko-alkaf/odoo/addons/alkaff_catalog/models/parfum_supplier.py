"""Data supplier / brand owner parfum yang menjadi referensi katalog Alkaff.

Data bersifat referensi publik pada saat pengumpulan; alamat, kontak, MOQ,
sertifikasi, dan harga wajib dikonfirmasi ulang sebelum transaksi.
"""
from odoo import fields, models


class ParfumSupplier(models.Model):
    _name = 'alkaff.parfum.supplier'
    _description = 'Supplier / Brand Parfum Alkaff'
    _order = 'sequence, brand'

    sequence = fields.Integer(string='Urutan', default=10)
    brand = fields.Char(string='Brand / Nama', required=True, index=True)
    peringkat = fields.Char(string='Peringkat')
    pangsa = fields.Char(string='Pangsa')
    perusahaan = fields.Char(string='Badan Hukum / Perusahaan')
    jenis = fields.Char(string='Jenis Usaha')
    alamat = fields.Text(string='Alamat')
    kota = fields.Char(string='Kota')
    kontak = fields.Char(string='Kontak')
    email = fields.Char(string='Email')
    website = fields.Char(string='Website')
    kanal = fields.Text(string='Kanal Pembelian')
    sertifikasi = fields.Text(string='Sertifikasi')
    catatan = fields.Text(string='Catatan untuk Alkaff')
    sumber = fields.Text(string='Sumber Data')
