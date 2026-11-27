from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    namlah_tg_enabled = fields.Boolean(
        string='Aktifkan Bot Telegram',
        config_parameter='namlah_telegram.enabled',
        default=True,
    )
    namlah_tg_dry_run = fields.Boolean(
        string='Mode simulasi Telegram (dry-run)',
        config_parameter='namlah_telegram.dry_run',
        default=True,
        help='Tidak ada request jaringan. Semua pesan dicatat di Telegram Log dengan status "Dilewati / dry_run".',
    )
    namlah_tg_bot_token = fields.Char(
        string='Bot Token',
        config_parameter='namlah_telegram.bot_token',
        help='Dari @BotFather: contoh \'7123456789:AAH...\' — jangan dibagikan.',
    )
    namlah_tg_bot_username = fields.Char(
        string='Bot Username (tanpa @)',
        config_parameter='namlah_telegram.bot_username',
        help='mis. namlah_bot — dipakai untuk membuat tautan t.me/<username>?start=<kode>',
    )
    namlah_tg_webhook_secret = fields.Char(
        string='Webhook Secret',
        config_parameter='namlah_telegram.webhook_secret',
        help='Dipakai memverifikasi header X-Telegram-Bot-Api-Secret-Token pada request webhook.',
    )
    namlah_tg_ollama_url = fields.Char(
        string='Ollama URL',
        config_parameter='namlah_telegram.ollama_url',
        default='http://127.0.0.1:11434',
    )
    namlah_tg_ollama_model = fields.Char(
        string='Ollama Model',
        config_parameter='namlah_telegram.ollama_model',
        default='qwen2.5:3b',
        help='Model yang berjalan di mesin lokal (tanpa biaya/kuota). mis. qwen2.5:3b',
    )
    namlah_tg_cs_context = fields.Char(
        string='Konteks Toko / FAQ untuk CS AI',
        config_parameter='namlah_telegram.cs_context',
        help='Info yang boleh dipakai CS AI untuk menjawab: jam buka, alamat, cara daftar, promo berjalan, kontak admin. Baris per baris, bebas.',
    )
