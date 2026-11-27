"""Field tambahan `toko jastip` (toko eksternal) pada res.partner.

Toko eksternal (Mr DIY, Indomaret, dst.) didaftarkan sebagai partner dengan
`x_namlah_partner_kind='toko_jastip'` + koordinat GPS (dipakai peta/order).
Status jual & bukti izin dikontrol dari field `x_jastip_*` — toko TIDAK bisa
dipakai untuk pesanan selama `x_jastip_active` = False atau (bila
`require_store_permit` aktif di konfigurasi) `x_jastip_permit_status = 'none'`.
"""
from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    x_jastip_chain = fields.Selection(
        [('mr_diy', 'Mr DIY'), ('indomaret', 'Indomaret'), ('other', 'Toko Lainnya')],
        string='Chain Toko', index=True,
    )
    x_jastip_store_code = fields.Char(
        string='Kode Toko (chain)', help='Kode/ID cabang dari pihak toko, mis. nomor gerai.',
    )
    x_jastip_active = fields.Boolean(
        string='Toko Jastip Aktif', default=False, index=True,
        help='Aktifkan hanya setelah izin tercatat (lisan/tertulis/MOU) dan gerai diverifikasi.',
    )
    x_jastip_permit_status = fields.Selection(
        [('none', 'Belum ada izin'),
         ('lisan', 'Persetujuan lisan (dicatat)'),
         ('tertulis', 'Persetujuan tertulis (surat/WA/email)'),
         ('mou', 'MOU / kontrak kerja sama')],
        string='Status Izin dari Toko', default='none', required=True, index=True,
        help='Bukti jenis izin/persetujuan yang didapat dari toko. Tanpa ini toko tidak bisa dipakai untuk jastip (bila gerbang izin aktif di Konfigurasi Jastip).',
    )
    x_jastip_permit_date = fields.Date(string='Tanggal Izin')
    x_jastip_permit_ref = fields.Char(
        string='Rujukan Izin', help='No. surat / kontak pemberi izin / link chat WA-email, mis. "WA 0812… 12/11/2026".',
    )
    x_jastip_permit_note = fields.Text(
        string='Catatan Izin', help='Isi persetujuan, lingkup (rantai/nasional/gerai ini), syarat khusus toko.',
    )
    x_jastip_permit_file = fields.Binary(string='Scan/Foto Bukti Izin', attachment=True)
    x_jastip_permit_filename = fields.Char(string='Nama File Bukti')
    x_jastip_permit_noted_by = fields.Many2one(
        'res.users', string='Izin dicatat oleh', readonly=True, copy=False,
    )
    x_jastip_permit_noted_at = fields.Datetime(string='Izin dicatat pada', readonly=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        stamped = []
        for vals in vals_list:
            vals = dict(vals or {})
            if (vals.get('x_jastip_permit_status') or 'none') != 'none':
                vals.update(self._permit_stamp_vals())
            stamped.append(vals)
        return super().create(stamped)

    def write(self, vals):
        if self._permit_stamp_needed(vals):
            vals = dict(vals or {}, **self._permit_stamp_vals())
        return super().write(vals)

    def _permit_stamp_needed(self, vals):
        new_status = (vals or {}).get('x_jastip_permit_status')
        if new_status is None:
            return False
        return any((p.x_jastip_permit_status or 'none') != new_status for p in self)

    def _permit_stamp_vals(self):
        return {
            'x_jastip_permit_noted_by': self.env.user.id,
            'x_jastip_permit_noted_at': fields.Datetime.now(),
        }
