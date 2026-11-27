from odoo import fields, models


class NamlahTelegramMessage(models.Model):
    _name = 'x_namlah.telegram.message'
    _description = 'Namlah Telegram Message Log'
    _inherit = ['mail.thread']
    _order = 'create_date desc, id desc'

    name = fields.Char(string='Ringkasan', required=True, index=True)
    partner_id = fields.Many2one('res.partner', string='Pelanggan / Semut', index=True, ondelete='set null')
    chat_id = fields.Char(string='Chat ID')
    direction = fields.Selection(
        [('out', 'Keluar'), ('in', 'Masuk')],
        string='Arah', default='out', required=True, index=True,
    )
    purpose = fields.Selection(
        [('notification', 'Notifikasi'),
         ('otp', 'OTP / Pemulihan'),
         ('cs', 'CS Bot AI'),
         ('command', 'Perintah'),
         ('other', 'Lainnya')],
        string='Keperluan', default='notification', index=True,
    )
    body = fields.Text(string='Isi Pesan')

    state = fields.Selection(
        [('sent', 'Terkirim'), ('skipped', 'Dilewati'), ('failed', 'Gagal')],
        string='Status', required=True, default='skipped', index=True, tracking=True,
    )
    error = fields.Char(string='Keterangan', help='dry_run / bot_disabled / not_configured / belum_terhubung / error Telegram')
    message_id = fields.Char(string='Telegram Message ID', readonly=True)

    res_model = fields.Char(string='Dokumen Sumber (model)', index=True)
    res_id = fields.Integer(string='Dokumen Sumber (id)', index=True)
    koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    sent_by_user_id = fields.Many2one('res.users', string='Dikirim oleh', ondelete='set null')
