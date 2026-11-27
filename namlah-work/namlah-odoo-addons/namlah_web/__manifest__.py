{
    'name': 'Namlah Web',
    'version': '20.0.1.0.0',
    'category': 'Website/Website',
    'summary': 'Superapp Namlah (Flutter web) di https://namlah.lokal.or.id/app/',
    'description': """
Namlah Web — aplikasi superapp Namlah (Flutter web) disajikan langsung oleh Odoo
di namlah.lokal.or.id/app/, terpisah dari website pemasaran Namlah (/).

* Halaman /app memuat build Flutter web Namlah (target lib/main.dart — kode yang sama
  dengan aplikasi Android).
* Asset statis disajikan lewat controller /app/<path> dengan allow-list host
  namlah.lokal.or.id saja, anti path-traversal, dan cache header.
* Same-origin dengan /api/* → cookie sesi Portal Odoo terkirim (tidak perlu CORS).
* Build web: `flutter build web --target lib/main.dart --base-href /app/`
  lalu salin `build/web` ke `build/namlah_web` (NAMLAH_WEB_ROOT env var bisa override lokasi).
""",
    'author': 'PT LokalKaryaBakti',
    'website': 'https://namlah.lokal.or.id',
    'license': 'LGPL-3',
    'depends': ['website'],
    'data': [
        'views/website_data.xml',
    ],
    'installable': True,
    'application': False,
}
