{
    'name': 'Arabiyyun Web',
    'version': '20.0.1.0.0',
    'category': 'Website/Website',
    'summary': 'Website kelima "Arabiyyun" (arabiyyun.lokal.or.id) — web app publik belajar bahasa Arab (Flutter web)',
    'description': """
Arabiyyun Web — website kelima di instance Odoo ini (domain arabiyyun.lokal.or.id).

* Menyajikan web app "Arabiyyun" (belajar bahasa Arab: huruf hijaiyah, harakat,
  kosakata, nahwu & shorof; 3 jenjang, 24 pelajaran) sebagai website tersendiri.
* Halaman / di website Arabiyyun (homepage_url → /arabiyyun-app) memuat build Flutter web.
* Kode app ada di repo TERPISAH: github.com/muhjadkaf/arabiyyun (Flutter web).
  Build: `flutter build web --release --base-href /arabiyyun/` lalu salin
  `build/web` → `build/arabiyyun_web` (ARABIYYUN_WEB_ROOT env var bisa override lokasi).
* Asset statis (JS/wasm/font/icon) disajikan lewat controller /arabiyyun/<path>
  dengan allow-list host arabiyyun.lokal.or.id saja, anti path-traversal, dan cache header.
* Publik, tanpa login. Progres belajar tersimpan di perangkat pengunjung
  (SharedPreferences) — Odoo/backend tidak menyimpan apa pun.
* Deploy: lihat Docs/DEPLOY-ARABIYYUN.md (install modul + public hostname Cloudflare Zero Trust).
""",
    'author': 'PT LokalKaryaBakti',
    'website': 'https://arabiyyun.lokal.or.id',
    'license': 'LGPL-3',
    'depends': ['website'],
    'data': [
        'views/website_data.xml',
    ],
    'installable': True,
    'application': False,
}
