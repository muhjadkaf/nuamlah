{
    'name': 'Namlah Pustaka — Ebook',
    'version': '20.0.3.0.0',
    'category': 'Website/Website',
    'summary': 'Pustaka digital koloni — katalog & pembaca ebook (pustaka.lokal.or.id)',
    'description': """
Namlah Pustaka — Ebook.

Modul pustaka digital (katalog + pembaca) untuk koloni, di-serve dari instance
Odoo yang sama sebagai website ke-4 **pustaka.lokal.or.id** (pola sama dengan
iot.lokal.or.id dan mart.lokal.or.id):

* Model `x_namlah.ebook` (buku), `x_namlah.ebook.category` (kategori),
  `x_namlah.ebook.progress` (progres baca per user).
* File PDF & EPUB disimpan sebagai attachment (Binary attachment=True) dan
  di-serve lewat controller `/pustaka/file/<id>` dengan pengecekan hak akses.
* Halaman publik (host-gated ke pustaka.lokal.or.id):
  * `/pustaka` — katalog + cari + filter kategori.
  * `/pustaka/buku/<id>` — detail buku.
  * `/pustaka/baca/<id>` — pembaca (PDF iframe / EPUB epub.js) — butuh login.
* Kontrol akses per buku: `public` (siapa pun boleh baca) atau `member`
  (butuh login; opsional dibatasi koloni). Internal (group_user) lihat semua.
* Backend: menu **Namlah Koloni → Pustaka (Ebook)**.
* Progres baca tersimpan otomatis (tombol "Sudah baca X%") — jsonrpc
  `/pustaka/progress`.
""",
    'author': 'Namlah',
    'website': 'https://pustaka.lokal.or.id',
    'license': 'LGPL-3',
    'depends': ['website', 'portal', 'namlah_core', 'namlah_security', 'namlah_portal', 'namlah_api'],
    'data': [
        'security/ir.access.csv',
        'views/assets.xml',
        'views/backend.xml',
        'views/pustaka_templates.xml',
        'views/website_data.xml',
    ],
    'installable': True,
    'application': False,
}
