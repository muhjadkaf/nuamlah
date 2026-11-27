from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    namlah_wa_enabled = fields.Boolean(
        string='Aktifkan WhatsApp',
        config_parameter='namlah_whatsapp.enabled',
        default=True,
    )
    namlah_wa_dry_run = fields.Boolean(
        string='Mode simulasi (dry-run)',
        config_parameter='namlah_whatsapp.dry_run',
        default=True,
        help='Tidak ada request jaringan. Semua pesan dicatat di WhatsApp Log dengan status "Dilewati / dry_run". Matikan setelah kredensial terisi.',
    )
    namlah_wa_send_mode = fields.Selection(
        [('all', 'Semua pelanggan & semut'), ('opt_in', 'Hanya yang opt-in')],
        string='Cakupan penerima',
        config_parameter='namlah_whatsapp.send_mode',
        default='all',
    )
    namlah_wa_base_url = fields.Char(
        string='Base URL Graph API',
        config_parameter='namlah_whatsapp.base_url',
        default='https://graph.facebook.com',
    )
    namlah_wa_api_version = fields.Char(
        string='Versi Graph API',
        config_parameter='namlah_whatsapp.api_version',
        default='v21.0',
    )
    namlah_wa_phone_number_id = fields.Char(
        string='Phone Number ID',
        config_parameter='namlah_whatsapp.phone_number_id',
    )
    namlah_wa_access_token = fields.Char(
        string='Access Token',
        config_parameter='namlah_whatsapp.access_token',
    )
    namlah_wa_template_name = fields.Char(
        string='Nama template (opsional)',
        config_parameter='namlah_whatsapp.template_name',
        help='Jika diisi, pesan dikirim sebagai template (wajib untuk pesan bisnis di luar jendela 24 jam). Template harus berisi satu variabel {{1}} di body.',
    )
    namlah_wa_template_lang = fields.Char(
        string='Bahasa template',
        config_parameter='namlah_whatsapp.template_lang',
        default='id',
    )
