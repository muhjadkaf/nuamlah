{
    'name': 'Namlah WhatsApp — Lokalmart',
    'version': '20.0.1.0.0',
    'category': 'Sales/CRM',
    'summary': 'Konektor Meta WhatsApp Cloud API: laporkan status pesanan & aktivitas koloni ke pelanggan/semut',
    'description': """
Namlah WhatsApp menghubungkan Odoo 20 ke **Meta WhatsApp Cloud API** (resmi):

* **Status pesanan**: notifikasi otomatis ke pelanggan saat quotation/pesanan berubah
  (penawaran terkirim, dikonfirmasi, selesai, dibatalkan) + tombol **Kirim WA**
  manual di form sale.order (bisa dipakai berbagi *promo quotation* ke pelanggan).
* **Aktivitas koloni**: notifikasi otomatis ke semut/assignee saat ditugaskan ke task
  atau task masuk stage terminal (fold/selesai) + tombol **Kabari WA** di form task.
* **Log pesan** (`x_namlah.whatsapp.message`): semua percobaan kirim tercatat —
  state sent/failed/skipped + pesan error Meta (mis. 131047 template required).
* **Pengaturan** di General Settings ▸ *WhatsApp Namlah* (Phone Number ID, Access Token,
  template opsional, mode dry-run, cakupan penerima).
* Default **dry-run**: tanpa kredensial, tidak ada request jaringan — semua hanya tercatat.

Catatan Meta: pesan bisnis yang diprakarsai bisnis di luar jendela 24 jam
membutuhkan *message template* yang sudah di-approve. Isi `namlah_whatsapp.template_name`
dengan template berisi satu variabel (`{{1}}`); isi pesan lengkap akan dikirim sebagai
parameter template. Tanpa template, teks bebas hanya sampai selama jendela 24 jam.
""",
    'depends': ['base_setup', 'namlah_core', 'namlah_project', 'sale_management', 'project', 'mail'],
    'data': [
        'security/ir.access.csv',
        'data/ir_config_parameter.xml',
        'views/res_config_settings_views.xml',
        'views/namlah_whatsapp_message_views.xml',
        'views/partner_views.xml',
        'views/sale_order_views.xml',
        'views/project_task_views.xml',
    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'website': 'https://lokal.or.id',
    'application': False,
    'installable': True,
}
