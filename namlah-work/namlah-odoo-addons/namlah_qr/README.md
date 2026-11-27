# Namlah QR — Manajemen & Engineering QR Code

Stiker QR unik bertema Namlah untuk produk/aktivitas Namlah.

* **Model** `x_namlah.qr` — satu baris per QR. `x_code` (10 char lowercase+angka,
  unik) dipakai di URL publik `/q/<kode>`. Field: nama/label default, kategori,
  jenis (`product`/`activity`/`custom`), tautan opsional `product.template`
  dan/atau `project.task`, konten landing (judul, deskripsi, tombol CTA,
  gambar), status (`draft`/`active`), penghitung scan.
* **Model** `x_namlah.qr.category` — kategori dengan warna chip (dikelola dari UI).
* **Landing publik** `/q/<kode>` — tanpa login, HTML bertema Namlah
  (deep green + krem + aksen emas). Produk yang tertaut menampilkan harga &
  foto otomatis; tombol CTA harus http/https. Setiap kunjungan menambah
  `x_scan_count` (metrik kasar, tanpa anti-bot). QR `draft` → halaman
  "belum aktif" (HTTP 410).
* **API Admin Institute** `/api/qr*` — dipakai tile "QR Namlah" di beranda web
  app (`/app/`). Semua route `is_admin()` → 403 untuk non-admin.
  CRUD QR + CRUD kategori. Gambar dikirim sebagai `data:image/jpeg|png|webp;base64,...`
  (maks ±4.5 MB biner).
* Desain & export PNG/PDF (batch, label di bawah QR diatur admin) ada di
  Flutter: `apps/namlah_app/lib/services/qr_exporter.dart`.
  Kartu: krem `#FFFDF7` + bingkai emas `#F0B848`, wordmark NAMLAH, QR hitam-hijau
  lingkaran di kotak putih, label ≤2 baris auto-shrink. PDF A4 = 12 stiker/halaman.

## Deploy

```powershell
& "C:\Users\semua\odoo\venv\Scripts\python.exe" "C:\Users\semua\odoo\venv\Scripts\odoo" -c "C:\Users\semua\odoo\odoo.conf" -d namlah -i namlah_qr --stop-after-init
```

(Modul baru → install 1×; Python berubah cukup restart server; CSV/data berubah → `-u namlah_qr`.)

Akses admin Institute: menu **QR Namlah** di beranda web app `/app/` (role `admin`
saja). Lihat `Docs/QR-NAMLAH.md` untuk detail desain & verifikasi.
