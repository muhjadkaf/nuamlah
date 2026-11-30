# namlah_ebook — Namlah Pustaka · Ebook

Modul Odoo 20 pustaka digital (katalog + pembaca) untuk koloni —
**https://pustaka.lokal.or.id** (website ke-4 di instance Odoo yang sama;
pola sama dengan `mart.lokal.or.id` dan `iot.lokal.or.id`).

## Yang disediakan

- Model `x_namlah.ebook` (buku, PDF + EPUB as attachment), `x_namlah.ebook.category`,
  `x_namlah.ebook.progress` (progres baca per user).
- Backend: menu **Namlah Koloni → Pustaka (Ebook)** — Ebook, Kategori, Progres Baca.
- Website Pustaka (host-gated ke `pustaka.lokal.or.id`, host lain → 404):
  - `/pustaka` — katalog terbit + cari + filter kategori (bisa diakses publik;
    buku ber-akses `member` tampil terkunci untuk publik; buku milik koloni lain
    disembunyikan total).
  - `/pustaka/buku/<id>` — detail buku.
  - `/pustaka/baca/<id>` — pembaca: PDF (iframe viewer bawaan browser) atau EPUB
    (epub.js). Butuh login untuk buku `member`; publik boleh untuk buku `public`.
  - `/pustaka/file/<id>?fmt=pdf|epub` — stream berkas inline dengan cek hak akses.
  - `/pustaka/cover/<id>` — cover JPEG (buku terbit saja).
  - `/pustaka/progress` — jsonrpc untuk simpan progres baca (0–100%).
- Kontrol akses: internal (group_user) = kelola semua; `public` = bisa baca siapa pun;
  `member` = login Semut; opsional dibatasi koloni (`x_koloni_code`; kosong = global).
  Portal hanya mendapat `read` (buku yang terbit & berhak) — ditegakkan via
  `ir.access` + pembatasan di controller (pola Namlah).

## Mengisi buku (backend)

1. Namlah Koloni → Pustaka (Ebook) → **Ebook** → Buat.
2. Isi judul, penulis, dll. Upload **File PDF** (dan/atau EPUB), isi Cover,
   pilih Akses (`Publik` / `Anggota Semut`), pilih Koloni bila buku khusus koloni.
3. Centang **Terbit** — buku langsung tampil di https://pustaka.lokal.or.id/pustaka.
   Buku tanpa berkas PDF/EPUB ditolak oleh constraint (tidak bisa terbit).

## Instalasi

```powershell
python "C:\Users\semua\odoo\venv\Scripts\odoo" -c "C:\Users\semua\odoo\odoo.conf" -d namlah -i namlah_ebook --stop-after-init
python "C:\Users\semua\odoo\venv\Scripts\odoo" -c "C:\Users\semua\odoo\odoo.conf" -d namlah -u namlah_ebook --stop-after-init
```

## Catatan

- Ukuran berkas: attachment tersimpan di filestore Odoo. Untuk pustaka besar
  pertimbangkan `ir_attachment.location = db` (DB cloud) atau R2 — lihat
  `Docs/Ide-Namlah-Pengembangan.md`.
- Catalog buku anggota koloni tampil dengan ikon gembok untuk yang belum login.
- Progres baca dicatat otomatis saat user menekan "Simpan" di halaman baca.
