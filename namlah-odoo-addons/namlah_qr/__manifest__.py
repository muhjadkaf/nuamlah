{
    'name': 'Namlah QR — Manajemen & Engineering QR Code',
    'version': '20.0.1.2.0',
    'category': 'Website/Website',
    'summary': 'QR Code unik bertema Namlah untuk produk & aktivitas — kelola dari web app /app/, landing publik /q/<kode>',
    'description': """
Namlah QR membawa manajemen QR code Namlah ke web app (`/app/`):

* **Model** `x_namlah.qr` — satu baris per QR: kode unik (`x_code`, dipakai di URL
  publik `/q/<kode>`), label/nama, kategori (`x_namlah.qr.category`), jenis
  (Produk / Aktivitas / Kustom), tautan opsional ke `product.template` dan/atau
  `project.task`, konten landing (judul, deskripsi, gambar, tombol CTA),
  status (draft/aktif) dan penghitung scan.
* **API Admin Institute** (`/api/qr*`) — dipakai tile "QR Namlah" di beranda web app.
  HANYA Administrator Institute (`base.group_system`, actor role `admin`) yang boleh;
  Ratu koloni & role lain → 403.
* **Landing publik** (`/q/<kode>`) — halaman scan bertema Namlah (hijau tua + krem +
  aksen emas), tanpa login. Produk menampilkan nama + harga + foto; tombol CTA
  opsional (http/https saja). Setiap kunjungan menambah `x_scan_count`.
* Desain QR (modul lingkaran, mata bulat, logo semut Namlah di tengah, bingkai
  hijau deep) & ekspor massal PNG/PDF dengan label di bawah QR dikerjakan di
  sisi Flutter (`qr_manager_screen.dart` + `qr_exporter.dart`).
* **Kartu identitas digital** (`x_kind='identity'`): satu QR statis per Semut,
  dipakai kartu fisik/virtual. Landing `/q/<kode>` dan `/api/identity/*`
  memakai aturan akses berlapis (tamu/koloni lain → data minimal; pemilik,
  kasir/ratu koloni sama, dan Admin Institute → data lengkap). Semua URL `/q/*`
  diberi `X-Robots-Tag: noindex` dan dilarang di `robots.txt`.
* Status langganan diambil dari addon Community `namlah_subscription`
  (`x_namlah.subscription`) — tidak bergantung modul Enterprise.
""",
    'depends': ['namlah_api', 'website', 'namlah_subscription'],
    'data': [
        'security/ir.access.csv',
        'data/robots.xml',
    ],
    'license': 'LGPL-3',
    'author': 'PT Lokal Karya Bakti',
    'website': 'https://lokal.or.id',
    'application': False,
    'installable': True,
}
