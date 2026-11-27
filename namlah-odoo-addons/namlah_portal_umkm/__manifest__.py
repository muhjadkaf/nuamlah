{
    'name': 'Namlah Portal Toko (UMKM/Pedagang)',
    'summary': 'Portal Toko UMKM — kelola etalase & produk, profil toko, tambah produk',
    'description': """
Namlah Portal Toko.

Halaman portal untuk role `umkm`/`pedagang`/`ratu`/`admin`: ringkasan etalase,
daftar produk toko (edit, toggle jual, tambah produk), dan edit profil toko.
Semua role bisa baca; perubahan etalase hanya umkm/pedagang yang lulus
Onboarding Wajib Pedagang — ratu/admin bypass. Server-rendered QWeb.
""",
    'version': '20.0.2.0.0',
    'author': 'Namlah',
    'category': 'Website/Website',
    'license': 'LGPL-3',
    'depends': ['namlah_portal', 'sale', 'mail'],
    'data': [
        'views/templates.xml',
        'views/assets.xml',
    ],
    'installable': True,
    'application': False,
}
