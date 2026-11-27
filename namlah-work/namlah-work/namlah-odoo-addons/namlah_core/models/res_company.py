from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    # --- Jam Toko & Mode Offline (default global Namlah Pusat) ---
    # Dipakai bila koloni tidak override (mode 'auto' / jam kosong).
    x_namlah_gl_store_mode = fields.Selection(
        selection=[
            ('auto', 'Otomatis (ikuti jadwal)'),
            ('always_open', 'Selalu buka (paksa)'),
            ('always_closed', 'Tutup paksa'),
            ('maintenance', 'Maintenance (jendela waktu)'),
        ],
        string='Namlah Global Store Mode', default='auto')
    x_namlah_gl_open_hour = fields.Float(string='Namlah Global Open Hour', default=6.0)
    x_namlah_gl_close_hour = fields.Float(string='Namlah Global Close Hour', default=22.0)
    x_namlah_gl_maintenance_start = fields.Datetime(string='Namlah Global Maintenance Start')
    x_namlah_gl_maintenance_end = fields.Datetime(string='Namlah Global Maintenance End')
    x_namlah_gl_store_note = fields.Char(string='Namlah Global Store Note')
