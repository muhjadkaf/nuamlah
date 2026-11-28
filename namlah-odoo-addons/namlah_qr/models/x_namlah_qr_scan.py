from odoo import fields, models


class XNamlahQrScan(models.Model):
    _name = 'x_namlah.qr.scan'
    _description = 'Namlah QR — Log Scan (append-only)'
    _order = 'x_at desc, id desc'

    x_qr_id = fields.Many2one('x_namlah.qr', string='QR', required=True,
                              ondelete='cascade', index=True)
    x_at = fields.Datetime(string='Waktu Scan', default=fields.Datetime.now,
                           required=True, index=True)
    x_actor_partner_id = fields.Many2one('res.partner', string='Pemindai',
                                         ondelete='set null', index=True)
    x_actor_semut_id = fields.Char(string='Semut-ID Pemindai', index=True)
    x_scanner_role = fields.Char(string='Peran Pemindai')
    x_tier = fields.Char(string='Tier Akses')
    x_source = fields.Selection(
        [('landing', 'Landing'), ('app_scan', 'Scan Aplikasi'),
         ('identity_api', 'API Identitas')],
        string='Sumber', default='app_scan', required=True, index=True,
    )
    x_ip_hash = fields.Char(string='Hash IP', help='IP sudah di-hash; tidak menyimpan alamat mentah.')
