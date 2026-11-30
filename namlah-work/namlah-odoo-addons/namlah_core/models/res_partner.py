import logging
import uuid

from odoo import fields, models

_logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = 'res.partner'

    # --- Scope koloni / Lokalmart ---
    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_lokal_wilayah_code = fields.Char(string='Namlah Wilayah Code')
    x_namlah_is_koloni = fields.Boolean(string='Namlah Is Koloni (Partner Koloni)', default=False)
    x_namlah_partner_kind = fields.Char(string='Namlah Partner Kind')
    # ADR-002 D2: tiga field di bawah adalah mirror; nilai kanonik ada di
    # hr.employee (lihat namlah_hr/models/res_partner.py untuk dual-write).
    x_namlah_semut_id = fields.Char(string='Namlah Semut-ID', index=True)
    x_namlah_role_code = fields.Char(string='Namlah Role Code')

    _NAMLAH_AUDIT_FIELDS = (
        'name', 'active', 'x_namlah_koloni_code', 'x_namlah_semut_id',
        'x_namlah_role_code', 'x_namlah_is_koloni', 'x_namlah_partner_kind',
    )

    @staticmethod
    def _namlah_audit_val(v):
        if hasattr(v, 'ids'):
            return v.ids
        if hasattr(v, 'id'):
            return v.id
        return v

    def write(self, vals):
        tracked = [f for f in self._NAMLAH_AUDIT_FIELDS if f in vals and f in self._fields]
        old = {}
        if tracked:
            for rec in self:
                old[rec.id] = {f: self._namlah_audit_val(rec[f]) for f in tracked}
        res = super().write(vals)
        Event = self.env.get('x_namlah.event')
        if tracked and Event is not None:
            for rec in self:
                before = old.get(rec.id, {})
                after = {f: self._namlah_audit_val(rec[f]) for f in tracked}
                changes = {f: {'before': before.get(f), 'after': after.get(f)}
                           for f in tracked if before.get(f) != after.get(f)}
                if not changes:
                    continue
                try:
                    event_id = f'evt-{uuid.uuid4().hex[:16]}'
                    Event.sudo().create({
                        'x_event_id': event_id,
                        'x_type': 'res.partner.audit.write',
                        'x_waktu': fields.Datetime.now(),
                        'x_asal': 'namlah_core',
                        'x_aktor': self.env.user.login or str(self.env.uid),
                        'x_koloni': (rec.x_namlah_koloni_code or 'GLOBAL').strip() or 'GLOBAL',
                        'x_kunci_idempoten': f'res.partner.audit.write:{rec.id}:{event_id}',
                        'x_payload': {'partner_id': rec.id, 'partner_name': rec.name, 'changes': changes},
                    })
                except Exception:
                    _logger.exception('res.partner audit write failed for %s', rec.id)
        return res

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

