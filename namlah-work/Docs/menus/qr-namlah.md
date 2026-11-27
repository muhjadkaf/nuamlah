# `QR Namlah` — Arsitektur & Review

> Status: teruji sebagian
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## Label status (pakai persis)

| Label | Arti |
| --- | --- |
| `API lengkap, belum diuji live` | UI + method klien + route backend ditemukan oleh audit statis; smoke test per role belum tercatat. |
| `API lengkap, teruji live` | Ada bukti smoke test tanggal tertentu di `../MENU-SMOKE-YYYY-MM-DD.md`. |
| `Bergantung data/role` | Kode ada; perilaku bergantung seed, koloni, atau role tertentu. |
| `Alias menu lain` | Tidak punya layar sendiri; membuka menu lain. |
| `Statis/simulasi` | Tidak memakai Odoo; data lokal atau iframe simulasi. |
| `Gap teridentifikasi` | Ada ketidaksesuaian kode/kontrak yang belum diperbaiki. |

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `QR Namlah` |
| Kategori | `Koloni` |
| Role yang melihat | `admin` (`beranda_screen.dart:395-402`) |
| `instituteOnly` | ya (`beranda_screen.dart:401`) |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/qr_manager_screen.dart` |
| Layar turunan | `qr_form_screen.dart` (tambah/edit QR), `services/qr_exporter.dart` (PNG/PDF lokal), `services/file_saver.dart` (unduh berkas) |

## 2. Perilaku semestinya

- **Happy path:** Admin membuka menu → daftar QR dan kategori dimuat bersamaan (`qr_manager_screen.dart:62-65`) → pengguna mencari/filter menurut nama, kode, judul, deskripsi, kategori, kind, atau status → memilih satu/beberapa QR → mengekspor kartu PNG lembar atau PDF → tombol tambah/edit membuka `QrFormScreen`, menyimpan ke `/api/qr`, lalu daftar dimuat ulang.
- **Empty state:** Daftar QR/kategori kosong → tab masing-masing kosong; ekspor tanpa pilihan → SnackBar "Pilih minimal 1 QR untuk diexport." (`qr_manager_screen.dart:215-217`); form baru memakai URL pratinjau `https://namlah.lokal.or.id/q/<code>` (`qr_form_screen.dart:114-117`).
- **Error state:** Fetch/CRUD gagal → teks error tanpa awalan `Exception: ` atau SnackBar (`qr_manager_screen.dart:71-73,177-180`). Backend mengembalikan `403` "Hanya Admin Institute..." bila bukan admin (`qr_admin.py:166-167,204-205`), `400` untuk nama/kind/status/kategori tidak valid, dan `404` bila QR/kategori tidak ada.
- **Batas kewenangan:** Dua lapis pemeriksaan: launcher `instituteOnly` hanya muncul untuk `admin` (`beranda_screen.dart:445-450`), UI menampilkan layar kunci "Khusus Admin Institute" bila `roleCode != 'admin'` (`qr_manager_screen.dart:38,240-259`), dan setiap handler backend memanggil `is_admin(actor)` (`qr_admin.py:166,204,271,351,364,373,398,429`). Penghapusan meminta konfirmasi dan memperingatkan bahwa statistik scan ikut terhapus serta link cetak menjadi mati (`qr_manager_screen.dart:153-180`).

## 3. Arsitektur (alur data)

```text
UI widget (QrManagerScreen._load)
  → ApiClient.fetchQrCodes(limit: 500) + ApiClient.fetchQrCategories()
  → GET /api/qr?limit=500&offset=0 · GET /api/qr/categories
  → NamlahQrApi.list_qr / list_categories (qr_admin.py:163,361)
  → x_namlah.qr + x_namlah.qr.category
  → tidak ada layanan eksternal

UI widget (QrFormScreen simpan)
  → ApiClient.createQrCode(body) / ApiClient.updateQrCode(id, body)
  → POST /api/qr · PATCH /api/qr/<id>
  → qr_admin.create_qr / update_qr (qr_admin.py:201,268)
  → x_namlah.qr (+ relasi x_namlah.qr.category / product.product)
  → tidak ada

UI widget (hapus QR)
  → ApiClient.deleteQrCode(id)
  → DELETE /api/qr/<id>
  → qr_admin.delete_qr (qr_admin.py:348)
  → x_namlah.qr dihapus; statistik scan ikut terhapus
  → link https://namlah.lokal.or.id/q/<code> menjadi mati

UI widget (kelola kategori)
  → ApiClient.createQrCategory / updateQrCategory / deleteQrCategory
  → POST /api/qr/categories · PATCH /api/qr/categories/<id> · DELETE /api/qr/categories/<id>
  → qr_admin (qr_admin.py:370,395,426)
  → x_namlah.qr.category
  → tidak ada

UI widget (cari produk di form)
  → ApiClient.fetchCatalogPage(query: q, limit: 6)
  → GET /api/catalog/products (lihat katalog-koloni.md)
  → katalog controller
  → product.product / x_namlah.product.submission
  → tidak ada
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `qr_manager_screen.dart:12-38,55-77,143-235,240-259`; `qr_form_screen.dart:14-52,90-117` | Dua tab, seleksi/ekspor, form, pratinjau QR |
| Klien | `chatter_auth_qr_trace.dart:154-229` | 8 method QR; katalog memakai `katalog_lanjutan_komunitas.dart:69` |
| Route | `GET /api/qr`; `POST /api/qr`; `PATCH /api/qr/<id>`; `DELETE /api/qr/<id>`; `GET /api/qr/categories`; `POST /api/qr/categories`; `PATCH /api/qr/categories/<id>`; `DELETE /api/qr/categories/<id>` | Inventaris memuat 8 entri; seluruh decorator `peran=['member'], scope=['koloni']`, handler tetap `is_admin` |
| Controller | `qr_admin.py:163-437` | `get_actor()` + `is_admin(actor)` pada semua handler |
| Model | `x_namlah.qr`, `x_namlah.qr.category`, `product.product` | Akses memakai `.sudo()` di controller; ACL rinci: `perlu verifikasi` |
| Eksternal | tidak ada | PNG/PDF dibuat di perangkat via `qr_flutter`/`qr_exporter`, bukan layanan luar |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/qr` | `q`, `category`, `kind`, `status`, `limit`, `offset` | `items[]`, `total` | `403` bukan admin |
| `POST /api/qr` | `name`, `kind`, `status`, `categoryId`, `title`, `body`, `ctaLabel`, `ctaUrl`, `productId`, opsional `imageBase64` | `item` | `400` field invalid; `403` bukan admin |
| `PATCH /api/qr/<id>` | field partial yang diubah | `item` | `400` field invalid; `403` bukan admin; `404` QR tidak ada |
| `DELETE /api/qr/<id>` | tanpa body | `ok: true` | `403` bukan admin; `404` QR tidak ada |
| `GET /api/qr/categories` | tanpa query | `items[]` | `403` bukan admin |
| `POST /api/qr/categories` | `name`, `color`, `sequence` opsional | `item` | `400` validasi; `403` bukan admin |
| `PATCH /api/qr/categories/<id>` | field partial | `item` | `403` bukan admin; `404` kategori tidak ada |
| `DELETE /api/qr/categories/<id>` | tanpa body | `ok: true` | `403` bukan admin; `404` kategori tidak ada |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: actor `admin` dengan sesi terverifikasi, minimal satu `x_namlah.qr.category` bila ingin mengelola warna chip, dan `product.product`/submission bila QR bertipe `product`.
- Parameter `ir.config_parameter`: tidak ada yang khusus; flag keamanan mutasi umum tetap berlaku (`_decorators.py:91-95`).
- Layanan eksternal: tidak ada. QR tidak di-host oleh modul ini; yang tersimpan di Odoo adalah metadata dan kode, sedangkan kartu diekspor lokal.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `qr_manager_screen.dart:12-38,55-77,143-235,240-259`; `qr_form_screen.dart:14-117`; `beranda_screen.dart:395-402` |
| Klien | `chatter_auth_qr_trace.dart:154-229` |
| Route backend | `qr_admin.py:163,201,268,348,361,370,395,426` |
| Inventaris route | `scripts/api_route_inventory.json` memuat 8 entri `/api/qr*` |
| Commit terakhir terkait | `4b7a144` (commit terakhir yang menyentuh grup berkas QR Namlah) |
| Status | teruji sebagian |
| Smoke test | 2026-11-27 (read-only, akun admin; lihat [MENU-SMOKE](../MENU-SMOKE-2026-11-27.md)) — `qr`, `qr/categories`, `identity/card` OK (`identity/card` sempat 500, sudah diperbaiki); CRUD QR/kategori belum diuji. |

## 7. Gap, risiko & keputusan owner

- **Sudah diperbaiki 2026-11-27:** `GET identity/card` sempat mengalami 500 karena `partner.mobile` tidak ada di Odoo 20. Akses field diganti guard `_fields` di `namlah_qr/controllers/identity_shared.py`, `namlah_api/controllers/misc.py`, dan `namlah_jastip/models/jastip_config.py`; smoke ulang 2026-11-27 mengembalikan `200`. Gap ini selesai, bukan lagi keputusan owner yang terbuka.
- **RESOLVED 2026-11-27 (keputusan owner):** decorator sudah diketatkan menjadi `peran=['member'], scope=['koloni']` untuk enam route yang sebelumnya `public` (`qr_admin.py:268,348,361,370,395,426`), tanpa argumen `justification`. Delapan route `/api/qr*` kini semuanya memakai dekorator `member`/`koloni`, sedangkan handler tetap memanggil `get_actor()` + `is_admin(actor)` (`qr_admin.py:163-437`). Gap dekorator `public` dinyatakan selesai; status doc sengaja tidak diubah. Route `/api/identity/scan/<string:code>` tidak diubah karena memang dipakai pemindai.
- Sisa risiko: penghapusan QR bersifat permanen dan memutus link yang sudah dicetak. Ekspor bergantung pada kemampuan browser/perangkat untuk menyimpan berkas; form pratinjau memakai URL publik `namlah.lokal.or.id/q/<code>`.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `admin` → daftar QR dan kategori tampil tanpa error.
- [ ] Empty state tampil bila belum ada QR/kategori, dan SnackBar tampil bila ekspor tanpa seleksi.
- [ ] Aksi utama berhasil (buat QR, edit QR, hapus QR dengan konfirmasi, kelola kategori, ekspor PNG/PDF).
- [ ] Origin/role jahat ditolak (`403`), termasuk mencoba endpoint `/api/qr*` sebagai member non-admin atau anonim.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-WRITE-2026-11-27.md`](../MENU-WRITE-2026-11-27.md) — cakupan write per role 2026-11-27; mutasi QR sebagai admin belum termasuk dalam uji ini.
- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../QR-NAMLAH.md`](../QR-NAMLAH.md)
- [`../QR-TRACE.md`](../QR-TRACE.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/namlah_qr/README.md`
