{
    'name': 'LokalMart Web',
    'version': '20.0.1.0.0',
    'category': 'Website/Website',
    'summary': 'Website kedua "LokalMart Web" (mart.lokal.or.id) — customer portal LokalMart (Flutter web)',
    'description': """
LokalMart Web — website kedua di Odoo (website ke-2, domain mart.lokal.or.id).

* Menyajikan aplikasi pelanggan LokalMart (Flutter web, customer portal) sebagai
  website tersendiri, terpisah dari website Namlah ("Namlah — Sarang Semut").
* Halaman / di website LokalMart Web (homepage_url → /lokalmart-app) memuat build Flutter web.
* Asset statis (JS/wasm/font/icon) disajikan lewat controller /lokalmart/<path>
  dengan allow-list host mart.lokal.or.id saja, anti path-traversal, dan cache header.
* Same-origin dengan /api/* → cookie sesi Portal Odoo terkirim (tidak perlu CORS).
* Dua build Flutter web yang benar-benar terpisah:
  - mart.lokal.or.id (light) ← `apps/namlah_app` (target lib/main_customer.dart),
    disalin ke `build/lokalmart_web` (override: LOKALMART_WEB_ROOT).
  - mart2.lokal.or.id (dark) ← `apps/namlah_customer` (tampilan utama replika Namlah
    Customer APK; dipromosikan dari archive 22 Nov 2026), build di `build/web`
    (override: LOKALMART_DARK_WEB_ROOT). Jangan pernah menyalin build light ke root dark.
* Build dark: `flutter build web --base-href=/lokalmart/ --dart-define=LOKALMART_API_BASE=https://mart2.lokal.or.id`
  dijalankan dari `apps/namlah_customer`. Perubahan root dark perlu restart Odoo.
""",
    'author': 'PT LokalKaryaBakti',
    'website': 'https://mart.lokal.or.id',
    'license': 'LGPL-3',
    'depends': ['website'],
    'data': [
        'views/website_data.xml',
        'views/website_data_mart2.xml',
        'views/lokalmart_promo_views.xml',
    ],
    'installable': True,
    'application': False,
}
