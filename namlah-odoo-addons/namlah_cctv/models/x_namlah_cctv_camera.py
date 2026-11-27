from odoo import fields, models


class XNamlahCctvCamera(models.Model):
    _name = 'x_namlah.cctv.camera'
    _description = 'Namlah CCTV — Kamera'
    _order = 'sequence, id'
    _rec_name = 'name'

    STREAM_TYPES = [
        ('hls', 'HLS (go2rtc/mediamtx → .m3u8)'),
        ('mjpeg', 'MJPEG (stream .mjpeg)'),
        ('webrtc', 'WebRTC (go2rtc)'),
        ('iframe', 'Embed (iframe bebas)'),
    ]
    STATUS = [
        ('offline', 'Offline'),
        ('online', 'Online'),
        ('maintenance', 'Maintenance'),
    ]

    name = fields.Char(string='Nama Kamera', required=True)
    site_id = fields.Many2one(
        'x_namlah.cctv.site', string='Kios/Lokasi', required=True,
        ondelete='cascade', index=True,
    )
    x_koloni_code = fields.Char(
        string='Koloni', related='site_id.x_koloni_code', store=True, index=True, readonly=True,
    )
    sequence = fields.Integer(string='Urutan', default=10)
    x_stream_type = fields.Selection(
        selection=STREAM_TYPES, string='Tipe Stream', required=True, default='hls',
    )
    x_stream_url = fields.Char(
        string='Stream URL', required=True,
        help='URL yang dibuka oleh browser, mis. https://iot.lokal.or.id/cam/stream.m3u8?src=kios01. '
             'Jangan taruh password kamera di URL ini jika tidak perlu — gunakan token dari go2rtc.',
    )
    x_username = fields.Char(string='Username (opsional)')
    x_password = fields.Char(string='Password (opsional)')
    x_status = fields.Selection(
        selection=STATUS, string='Status', required=True, default='offline', index=True,
    )
    x_last_seen = fields.Datetime(string='Terakhir Terlihat', index=True)
    x_note = fields.Text(string='Catatan')
    x_snapshot = fields.Image(
        string='Snapshot Terakhir', max_width=960, max_height=540, attachment=True,
        help='Gambar still terakhir dari kamera (diunggah manual atau dari integrasi).',
    )
    x_snapshot_at = fields.Datetime(string='Snapshot Diperbarui', readonly=True)
    active = fields.Boolean(string='Aktif', default=True)

    def action_mark_online(self):
        self.write({'x_status': 'online', 'x_last_seen': fields.Datetime.now()})

    def action_mark_offline(self):
        self.write({'x_status': 'offline'})

    def action_mark_maintenance(self):
        self.write({'x_status': 'maintenance'})
