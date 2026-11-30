# Namlah QR — Manajemen & Engineering QR Code

Versi modul: `20.0.1.4.0` — sudah sinkron dengan `__manifest__.py` (tambahan QR Role ID
ADR-002; `Docs/VERSIONS.md` belum diperbarui oleh agen ini).

Stiker QR unik bertema Namlah untuk produk/aktivitas Namlah. Sejak 28 Nov 2026,
`x_namlah.qr` juga menjadi **registry identitas terpadu** (Semut-ID, produk,
serial, aktivitas, kustom) — lihat `Docs/QR-IDENTITY-MANAGER-RENCANA.md` §11.
**Status: terpasang di DB produksi `namlah` (28 Nov 2026).**
`py_compile`, deny-by-default guard 281 route, validasi JSON, `flutter analyze`
bersih (app + shared), `flutter test` 14/14, dan `flutter build web --target
lib/main.dart --base-href /app/` sudah sukses. Update `-u namlah_qr` dan migrasi
`20.0.1.3.0/post-migration.py` berhasil (backfill 1 kunci, 1 owner). Smoke anonim
dan landing tamu lolos; smoke dengan sesi login per peran masih menyusul.

Catatan deploy: `odoo.conf` produksi memuat addon dari
`C:\Users\semua\Desktop\Lokalmart\namlah-odoo-addons`, bukan folder repo ini.
Sinkronkan folder `namlah_qr` ke path tersebut sebelum menjalankan `-u namlah_qr`.
`controllers/route_compat.py` membuat deklarasi `scope` tetap kompatibel dengan
`namlah_api` versi lama yang dipakai server.

* **Model** `x_namlah.qr` — satu baris per QR. `x_code` (10 char lowercase+angka,
  unik) dipakai di URL publik `/q/<kode>`. Field: nama/label default, kategori,
  jenis (`product`/`activity`/`custom`/`identity`), `x_identity_type` +
  `x_identity_key` unik, `x_ref`, `x_owner_partner_id`/`x_owner_semut_id`,
  tautan opsional `product.template`/`product.product` dan/atau `project.task`,
  konten landing (judul, deskripsi, CTA, gambar/cover, `x_landing_blocks`),
  `x_show_transactions`/`x_transaction_limit` (maks 20), status
  (`draft`/`active`/`revoked`), audit revoke (`x_revoked_at`/`x_revoked_by_id`),
  dan penghitung scan.
* **Model** `x_namlah.qr.category` — kategori dengan warna chip (dikelola dari UI).
* **Model** `x_namlah.qr.image` — galeri foto landing (caption, urutan, cover).
* **Model** `x_namlah.qr.scan` — log audit scan append-only (aktor, role, tier,
  sumber, IP ter-hash). Scan dari resolver/app **tidak** menaikkan
  `x_scan_count` (log terpisah).
* **Landing publik** `/q/<kode>` — tanpa login, HTML bertema Namlah
  (deep green + krem + aksen emas). Produk yang tertaut menampilkan harga &
  foto otomatis; tombol CTA harus http/https. Setiap kunjungan menambah
  `x_scan_count` (metrik kasar, tanpa anti-bot). QR `draft` → halaman
  "belum aktif" (HTTP 410). Galeri/blok tampil sesuai konten admin; seksi
  transaksi pemilik hanya untuk tier `ops|owner|admin`. `revoked` → 410 permanen.
* **API Admin Institute** `/api/qr*` — tile "QR Namlah" di beranda web app
  (`/app/`) tetap khusus admin; handler mutasi `is_admin()` → 403 untuk non-admin.
  CRUD QR + CRUD kategori, `GET /api/qr/<id>/transactions`,
  `POST /api/qr/<id>/revoke` (permanen, tanpa `/activate`),
  `GET /api/qr/identity/lookup`, `GET /api/qr/export`. Gambar dikirim sebagai
  `data:image/jpeg|png|webp;base64,...` (maks ±4.5 MB biner).
* **Resolver scan** `GET /api/qr/resolve?code=` — tersedia untuk semua peran
  login (termasuk surveyor; anonim 403). Menerima `/q/...`, `/trace/...`,
  `SMT-...`, barcode; payload/`actions` dipotong menurut peran: admin kelola
  penuh, ops transaksi, surveyor prefill survey (tanpa transaksi). Tile
  "Pindai QR" tersedia untuk semua peran login; mutasi tetap Admin Institute.
* **Transaksi** — semua `sale.order` pemilik QR dengan `amount_total` penuh,
  diurutkan terbaru, dibatasi `x_transaction_limit`; tidak dikirim sama sekali
  ke `public`/`same_colony`/surveyor/anonim.
* **QR Role ID (ADR-002 D7 / §11.3)** — `x_identity_type='role'`, varian tampilan
  `x_kind='identity_role'`, kunci kanonik `<ROLECODE>@<KOLONICODE>` uppercase,
  terikat `x_membership_id` / `x_ref='x_namlah.membership,<id>'`. Kontrak model
  `_ensure_role_qr(membership)` idempoten: satu QR role aktif per membership,
  tidak memakai ulang QR yang sudah `revoked`. Scan/mematuhi landing memeriksa
  `x_status='active'`, `x_renewal_state!='expired'`, dan `x_valid_until`; bila
  tidak aktif, tier diturunkan dan halaman menampilkan pemberitahuan.
  Payload role **tidak pernah** memuat `semutId`/`ownerSemutId`/nama/kontak/
  saldo/transaksi; detail membership hanya untuk `owner|ops|admin` dengan syarat
  membership aktif. Admin Institute dapat mengelola via `identityType='role'` +
  `membershipId` pada `GET/POST/PATCH /api/qr` (validasi kunci wajib
  `<role>@<koloni>`). Uji: `python -m unittest discover -s namlah_qr/tests`.
* Desain & export PNG/PDF (batch, label di bawah QR diatur admin) ada di
  Flutter: `apps/namlah_app/lib/services/qr_exporter.dart`.
  Kartu: krem `#FFFDF7` + bingkai emas `#F0B848`, wordmark NAMLAH, QR hitam-hijau
  lingkaran di kotak putih, label ≤2 baris auto-shrink. PDF A4 = 12 stiker/halaman.

## Deploy

```powershell
& "C:\Users\semua\odoo\venv\Scripts\python.exe" "C:\Users\semua\odoo\venv\Scripts\odoo" -c "C:\Users\semua\odoo\odoo.conf" -d namlah -i namlah_qr --stop-after-init
```

(Modul baru → install 1×; Python berubah cukup restart server; CSV/data berubah → `-u namlah_qr`.)

**Uji dulu sebelum produksi:** ganti `-d namlah` dengan `-d namlah_qr_check`,
jalankan migrasi `20.0.1.3.0/post-migration.py` otomatis saat update, lalu smoke
test §10 di rencana. Update DB produksi dan restart `NamlahOdoo` tetap aksi owner.

Akses admin Institute: menu **QR Namlah** di beranda web app `/app/` (role `admin`
saja). Tile **Pindai QR** tersedia untuk semua peran login. Lihat
`Docs/QR-NAMLAH.md` dan `Docs/QR-IDENTITY-MANAGER-RENCANA.md` untuk detail desain,
rencana & status verifikasi.
