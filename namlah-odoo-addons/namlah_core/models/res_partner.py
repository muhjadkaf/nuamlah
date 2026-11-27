from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    # --- Scope koloni / Lokalmart ---
    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_lokal_wilayah_code = fields.Char(string='Namlah Wilayah Code')
    x_namlah_is_koloni = fields.Boolean(string='Namlah Is Koloni (Partner Koloni)', default=False)
    x_namlah_partner_kind = fields.Char(string='Namlah Partner Kind')
    x_namlah_semut_id = fields.Char(string='Namlah Semut-ID', index=True)
    x_namlah_role_code = fields.Char(string='Namlah Role Code')

    # --- Kendaraan pengemudi transportasi (ojek/becak/taxi/angkutan/kurir) ---
    x_namlah_vehicle_type = fields.Char(string='Namlah Vehicle Type')
    x_namlah_vehicle_plate = fields.Char(string='Namlah Vehicle Plate')
    x_namlah_vehicle_color = fields.Char(string='Namlah Vehicle Color')

    # --- Lokasi UMKM / koloni ---
    x_namlah_latitude = fields.Float(string='Namlah Latitude', digits=(10, 7))
    x_namlah_longitude = fields.Float(string='Namlah Longitude', digits=(10, 7))
    x_namlah_lokasi_gps = fields.Char(string='Namlah Lokasi GPS')
    x_namlah_location_source = fields.Char(string='Namlah Location Source')
    x_namlah_location_updated_at = fields.Datetime(string='Namlah Location Updated At')

    # --- Toko UMKM ---
    x_namlah_open_hours = fields.Char(string='Namlah Open Hours')
    x_namlah_store_description = fields.Text(string='Namlah Store Description')
    x_namlah_nama_sapaan = fields.Char(string='Namlah Nama Sapaan')

    # --- Jam Toko & Mode Offline (diatur Ratu Pusat, per koloni) ---
    # mode 'auto' = ikuti jadwal jam buka/tutup (koloni, atau default global bila kosong).
    # mode lain memaksa buka/tutup/maintenance tanpa memedulikan jadwal.
    x_namlah_store_mode = fields.Selection(
        selection=[
            ('auto', 'Otomatis (ikuti jadwal)'),
            ('always_open', 'Selalu buka (paksa)'),
            ('always_closed', 'Tutup paksa'),
            ('maintenance', 'Maintenance (jendela waktu)'),
        ],
        string='Namlah Store Mode', default='auto')
    x_namlah_open_hour = fields.Float(string='Namlah Open Hour', default=False)
    x_namlah_close_hour = fields.Float(string='Namlah Close Hour', default=False)
    x_namlah_maintenance_start = fields.Datetime(string='Namlah Maintenance Start')
    x_namlah_maintenance_end = fields.Datetime(string='Namlah Maintenance End')
    x_namlah_store_note = fields.Char(string='Namlah Store Note')

    # --- Transport (ojek/kurir lokal) ---
    x_namlah_transport_route = fields.Char(string='Namlah Transport Route')
    x_namlah_transport_active = fields.Boolean(string='Namlah Transport Active', default=False)

