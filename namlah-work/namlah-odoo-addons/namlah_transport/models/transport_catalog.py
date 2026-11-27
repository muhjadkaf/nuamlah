"""Model katalog transportasi & jadwal kereta Namlah (Fase 1).

Catatan penting: kelima model ini menyimpan data referensi GLOBAL. Nilai
`company_id=False` dan `x_koloni_code` kosong adalah kondisi normal hasil seed.
ACL di `security/ir.access.csv` hanya memberi hak akses; pembatasan koloni
dilakukan secara eksplisit di controller dengan domain server-side.
"""
import json

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class XNamlahTransportRoute(models.Model):
    """Rute angkot/AKDP/rel. Polyline disimpan sebagai JSON teks."""

    _name = 'x_namlah.transport.route'
    _description = 'Namlah Transport Route — rute angkot/AKDP/rel'
    _order = 'x_code, id'

    x_code = fields.Char(string='Kode Rute', required=True, index=True)
    x_relation = fields.Char(string='Relasi Rute')
    x_mode = fields.Selection(
        [('angkot', 'Angkot'), ('akdp', 'AKDP/DAMRI'), ('rail', 'Rel/Kereta')],
        string='Moda', required=True, default='angkot', index=True,
    )
    x_color = fields.Char(string='Warna Polyline')
    x_lines_json = fields.Text(
        string='Polyline (JSON array of [lat, lng])',
        help='Array JSON berupa [[[lat, lng], ...], ...]. Hanya dikirim di endpoint detail.',
    )
    x_distance_km_cache = fields.Float(string='Estimasi Jarak (km)')
    x_duration_min_cache = fields.Integer(string='Estimasi Durasi (menit)')
    x_fare_estimate = fields.Integer(string='Estimasi Tarif (IDR)')
    x_source = fields.Char(string='Sumber Data', required=True, index=True)
    x_license = fields.Char(string='Lisensi Data')
    x_source_url = fields.Char(string='URL Sumber')
    x_active = fields.Boolean(string='Aktif', default=True, index=True)
    x_effective_from = fields.Date(string='Berlaku Sejak')
    x_effective_to = fields.Date(string='Berlaku Sampai')
    x_koloni_code = fields.Char(string='Kode Koloni', index=True)
    company_id = fields.Many2one('res.company', string='Company', index=True)

    _sql_constraints = [
        ('transport_route_source_code_mode_uniq',
         'unique (x_source, x_code, x_mode)',
         'Kombinasi sumber, kode, dan moda rute harus unik.'),
    ]

    @api.constrains('x_lines_json')
    def _check_lines_json(self):
        """Jamin bentuk array koordinat yang bisa dikonsumsi endpoint detail."""
        for route in self:
            raw = (route.x_lines_json or '').strip()
            if not raw:
                continue
            try:
                value = json.loads(raw)
            except (TypeError, ValueError):
                raise ValidationError(_('Polyline rute harus berupa JSON array.'))
            if not isinstance(value, list):
                raise ValidationError(_('Polyline rute harus berupa JSON array.'))
            for line in value:
                if not isinstance(line, list):
                    raise ValidationError(_('Setiap jalur rute harus berupa array titik.'))
                for point in line:
                    if (not isinstance(point, (list, tuple)) or len(point) != 2
                            or any(isinstance(v, bool) or not isinstance(v, (int, float))
                                   for v in point)):
                        raise ValidationError(_('Setiap titik rute harus berupa [lat, lng] numerik.'))


class XNamlahTransportFareRule(models.Model):
    """Aturan tarif referensi. Seluruh hasilnya wajib diberi label ESTIMASI."""

    _name = 'x_namlah.transport.fare.rule'
    _description = 'Namlah Transport Fare Rule — tarif estimasi (bukan tarif resmi)'
    _order = 'x_route_id, x_kind'

    x_route_id = fields.Many2one(
        'x_namlah.transport.route', string='Rute', required=True, ondelete='cascade', index=True,
    )
    x_kind = fields.Char(string='Jenis Aturan', required=True, index=True)
    x_base = fields.Float(string='Dasar Tarif')
    x_per_km = fields.Float(string='Tarif per km')
    x_min = fields.Float(string='Minimum')
    x_max = fields.Float(string='Maksimum')
    x_currency = fields.Char(string='Mata Uang', default='IDR')
    x_estimate_only = fields.Boolean(string='Estimasi Saja', default=True)
    x_source = fields.Char(string='Sumber Data', index=True)
    x_effective_from = fields.Date(string='Berlaku Sejak')
    x_effective_to = fields.Date(string='Berlaku Sampai')
    x_koloni_code = fields.Char(string='Kode Koloni', index=True)
    company_id = fields.Many2one('res.company', string='Company', index=True)


class XNamlahRailStation(models.Model):
    """Stasiun kereta (kode GAPEKA) untuk dropdown asal/tujuan."""

    _name = 'x_namlah.rail.station'
    _description = 'Namlah Rail Station — stasiun kereta'
    _order = 'x_code, id'

    x_code = fields.Char(string='Kode Stasiun', required=True, index=True)
    x_name = fields.Char(string='Nama Stasiun', required=True)
    x_lat = fields.Float(string='Latitude')
    x_lng = fields.Float(string='Longitude')
    x_source = fields.Char(string='Sumber Data', required=True, index=True)
    x_active = fields.Boolean(string='Aktif', default=True, index=True)
    x_koloni_code = fields.Char(string='Kode Koloni', index=True)
    company_id = fields.Many2one('res.company', string='Company', index=True)

    _sql_constraints = [
        ('rail_station_source_code_uniq',
         'unique (x_source, x_code)',
         'Kombinasi sumber dan kode stasiun harus unik.'),
    ]


class XNamlahRailTrain(models.Model):
    """Layanan kereta beserta kelas dan relasi stasiun awal/akhir."""

    _name = 'x_namlah.rail.train'
    _description = 'Namlah Rail Train — layanan kereta'
    _order = 'x_code, id'

    x_code = fields.Char(string='Nomor KA', required=True, index=True)
    x_name = fields.Char(string='Nama KA')
    x_from_station_id = fields.Many2one('x_namlah.rail.station', string='Stasiun Asal', ondelete='set null', index=True)
    x_to_station_id = fields.Many2one('x_namlah.rail.station', string='Stasiun Tujuan', ondelete='set null', index=True)
    x_class = fields.Selection(
        [('commuter', 'KRL/Komuter'), ('bandara', 'KA Bandara'),
         ('ekonomi', 'Ekonomi'), ('eksekutif', 'Eksekutif')],
        string='Kelas', default='ekonomi', index=True,
    )
    x_source = fields.Char(string='Sumber Data', required=True, index=True)
    x_active = fields.Boolean(string='Aktif', default=True, index=True)
    x_koloni_code = fields.Char(string='Kode Koloni', index=True)
    company_id = fields.Many2one('res.company', string='Company', index=True)

    _sql_constraints = [
        ('rail_train_source_code_uniq',
         'unique (x_source, x_code)',
         'Kombinasi sumber dan nomor KA harus unik.'),
    ]


class XNamlahRailStop(models.Model):
    """Perhentian KA.

    `x_arrival_ms`/`x_departure_ms` adalah milidetik sejak 00:00 pada hari
    ke-`x_day_offset`. Waktu absolut = x_day_offset * 86400000 + *_ms. Bila
    pemberangkatan lewat tengah malam pada hari yang sama, `x_departure_ms`
    boleh lebih besar dari 86400000 agar urutan waktu tetap monoton.
    """

    _name = 'x_namlah.rail.stop'
    _description = 'Namlah Rail Stop — jadwal perhentian kereta'
    _order = 'x_train_id, x_sequence'

    x_train_id = fields.Many2one(
        'x_namlah.rail.train', string='Kereta', required=True, ondelete='cascade', index=True,
    )
    x_sequence = fields.Integer(string='Urutan', required=True)
    x_station_id = fields.Many2one(
        'x_namlah.rail.station', string='Stasiun', required=True, ondelete='cascade', index=True,
    )
    x_arrival_ms = fields.Integer(string='Tiba (ms sejak 00:00)')
    x_departure_ms = fields.Integer(string='Berangkat (ms sejak 00:00)')
    x_day_offset = fields.Integer(string='Offset Hari', default=0)
    x_source = fields.Char(string='Sumber Data', index=True)

    _sql_constraints = [
        ('rail_stop_train_sequence_uniq',
         'unique (x_train_id, x_sequence)',
         'Urutan perhentian pada satu kereta harus unik.'),
    ]
