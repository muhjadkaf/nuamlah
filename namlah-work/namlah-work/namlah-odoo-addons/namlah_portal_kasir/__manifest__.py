{
    'name': 'Namlah Portal Kasir',
    'summary': 'Kasir posko (Agen LokalMart) — daftar transaksi, input transaksi, struk + kirim WA',
    'description': """
Namlah Portal Kasir.

Halaman kasir posko untuk role `kasir`/`ratu`/`admin`: riwayat 30 transaksi
terakhir + ringkasan hari ini, form transaksi cepat (pilih produk terbit,
multi-baris, total otomatis), membuat `sale.order` dengan field `x_namlah_*`
sesuai alur `cashier_transaction_flow`, halaman struk dengan tautan kirim
WhatsApp. Server-rendered QWeb + sedikit JS vanilla di form.
""",
    'version': '20.0.3.0.0',
    'author': 'Namlah',
    'category': 'Website/Website',
    'license': 'LGPL-3',
    'depends': ['namlah_portal', 'namlah_project', 'sale', 'mail'],
    'data': [
        'views/templates.xml',
        'views/assets.xml',
    ],
    'installable': True,
    'application': False,
}
