{
    'name': 'Namlah Telegram Ã¢â‚¬â€ Lokalmart',
    'version': '20.0.3.0.2',
    'category': 'Sales/CRM',
    'summary': 'Bot Telegram resmi Namlah: notifikasi pesanan/task, OTP & pemulihan via Telegram, CS AI bot',
    'description': """
Namlah Telegram menghubungkan Odoo 20 ke **Telegram Bot API**:

* **Notifikasi pesanan** ke pelanggan (state change + tombol manual)
* **Notifikasi task/koloni** ke semut/assignee (penugasan + stage selesai)
* **OTP & pemulihan** PIN/password via Telegram (untuk user yang terhubung)
* **PIN login LokalMart** Ã¢â‚¬â€ registrasi customer LokalMart diarahkan ke bot: kirim
  PIN saat /start link (log di-redaksi) + perintah `/pin` untuk kirim ulang kapan pun
* **Link akun** Ã¢â‚¬â€ /namlah/telegram/link menampilkan tautan t.me/bot?start=<kode> untuk mengaitkan chat_id ke akun
* **CS bot AI (Gemini)** Ã¢â‚¬â€ pelanggan tanya langsung ke bot (/tanya atau teks bebas)
* **Log pesan** (x_namlah.telegram.message)
* **Webhook** di /namlah/telegram/webhook (dengan secret token header)

Catatan: bot Telegram hanya bisa mengirim pesan ke chat_id yang pernah /start ke bot Ã¢â‚¬â€
wajib proses linking dulu sebelum bot bisa mengirim notif ke user.
""",
    'depends': ['base_setup', 'namlah_core', 'namlah_project', 'namlah_email', 'namlah_portal_auth',
                'sale_management', 'project', 'mail'],
    'data': [
        'security/ir.access.csv',
        'views/res_config_settings_views.xml',
        'views/namlah_telegram_message_views.xml',
        'views/telegram_link_templates.xml',
        'views/telegram_app_templates.xml',
        'views/sale_order_views.xml',
        'views/namlah_telegram_faq_views.xml',
        'views/partner_views.xml',
    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'website': 'https://lokal.or.id',
    'application': False,
    'installable': True,
}
