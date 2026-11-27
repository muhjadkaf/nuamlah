{
    'name': 'Namlah Portal Member',
    'summary': 'Portal member — katalog koloni (produk terbit), detail produk',
    'description': """
Namlah Portal Member.

Katalog koloni untuk Semut-ID: produk yang sudah `published` oleh Ratu
(`x_namlah.product.submission`), mencakup koloni sendiri + jaringan mega.
Pencarian server-side; gambar via `/web/image`.
Keranjang & checkout tersedia di halaman ini (`/namlah/keranjang`, `/namlah/checkout`);
jalur utama checkout = app (`POST /api/checkout`, mesin native sale).
""",
    'version': '20.0.3.0.0',
    'author': 'Namlah',
    'category': 'Website/Website',
    'license': 'LGPL-3',
    'depends': ['namlah_portal'],
    'data': [
        'views/templates.xml',
        'views/assets.xml',
    ],
    'installable': True,
    'application': False,
}
