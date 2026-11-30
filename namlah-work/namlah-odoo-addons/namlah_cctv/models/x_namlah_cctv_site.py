from odoo import api, fields, models


class XNamlahCctvSite(models.Model):
    _name = 'x_namlah.cctv.site'
    _description = 'Namlah CCTV — Lokasi/Kios'
    _order = 'x_koloni_code, name'
    _rec_name = 'name'

    name = fields.Char(string='Nama Kios/Lokasi', required=True)
    x_koloni_code = fields.Char(
        string='Koloni', index=True,
        help='Kode koloni pemilik kios. Kosongkan untuk lokasi global (semua portal boleh melihat).',
    )
    partner_id = fields.Many2one(
        'res.partner', string='Partner (toko/UMKM)', ondelete='set null', index=True,
    )
    x_address = fields.Char(string='Alamat')
    x_note = fields.Text(string='Catatan')
    active = fields.Boolean(string='Aktif', default=True)
    sequence = fields.Integer(string='Urutan', default=10)

    camera_ids = fields.One2many('x_namlah.cctv.camera', 'site_id', string='Kamera')
    x_camera_count = fields.Integer(string='Jumlah Kamera', compute='_compute_camera_count')
    x_online_count = fields.Integer(string='Kamera Online', compute='_compute_camera_count')

    @api.depends('camera_ids', 'camera_ids.x_status')
    def _compute_camera_count(self):
        for site in self:
            cams = site.camera_ids
            site.x_camera_count = len(cams)
            site.x_online_count = len(cams.filtered(lambda c: c.x_status == 'online'))
