from odoo import fields, models


class NamlahWhatsappMessage(models.Model):
    _name = 'x_namlah.whatsapp.message'
    _description = 'Namlah WhatsApp Message Log'
    _inherit = ['mail.thread']
    _order = 'create_date desc, id desc'

    name = fields.Char(string='Ringkasan', required=True, index=True)
    partner_id = fields.Many2one('res.partner', string='Pelanggan / Semut', index=True, ondelete='set null')
    phone = fields.Char(string='Nomor Tujuan')
    body = fields.Text(string='Isi Pesan')

    state = fields.Selection(
        [('sent', 'Terkirim'), ('skipped', 'Dilewati'), ('failed', 'Gagal')],
        string='Status',
        required=True,
        default='skipped',
        index=True,
        tracking=True,
    )
    error = fields.Char(string='Keterangan', help='Kode skip (dry_run, no_phone, opt_out, wa_disabled, not_configured) atau error dari Meta, mis. 131047 template required.')
    message_id = fields.Char(string='WA Message ID', readonly=True)

    res_model = fields.Char(string='Dokumen Sumber (model)', index=True)
    res_id = fields.Integer(string='Dokumen Sumber (id)', index=True)
    koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    sent_by_user_id = fields.Many2one('res.users', string='Dikirim oleh', ondelete='set null')
