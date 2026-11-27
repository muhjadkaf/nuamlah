# `Survey` — Arsitektur & Review

> Status: teruji sebagian
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Survey` |
| Kategori | `Komunitas` |
| Role yang melihat | `surveyor` (`beranda_screen.dart:300-306`) |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/survey_screen.dart` |
| Layar turunan | `barcode_scan_screen.dart` (scan barcode); form survey ada di layar yang sama |

## 2. Perilaku semestinya

- **Happy path:** Surveyor membuka menu → pin lokasi koloni, tree kategori, dan submission milik sendiri dimuat → scan barcode produk yang sudah terdaftar → `lookupProduct` mengisi nama/harga otomatis → ambil foto tampak depan → pilih jenis `survey` (UMKM, wajib `storePartnerId`) atau `jastip` (toko luar, mis. MR DIY) → kirim → submission masuk antrean Ratu; surveyor dapat menarik submission masih `pending` lewat `patchSubmission(..., 'withdraw')`.
- **Empty state:** Belum ada pin/kategori/submission → daftar kosong; barcode baru tidak dikenal → nama tetap wajib diisi manual (`survey_screen.dart:327,334-337`).
- **Error state:** Method mengembalikan `(ok, error, id)`; validasi server menolak nama kosong tanpa barcode dan harga negatif (`products.py:170-173`); role selain surveyor/ratu/admin ditolak `403` (`products.py:181-183`); tarik submission hanya untuk pemilik & status `pending` (`products.py:273-285`).
- **Batas kewenangan:** Surveyor hanya mengajukan dan menarik usulannya sendiri. Publish/reject tetap milik ratu/admin (`products.py:288-290`).

## 3. Arsitektur (alur data)

```text
UI widget (SurveyScreen + BarcodeScanScreen)
  → ApiClient.fetchPins              → GET /api/partners/locations[?koloniCode=]
  → ApiClient.fetchCategoryTree      → GET /api/catalog/categories
  → ApiClient.fetchMySubmissions     → GET /api/products/submissions?scope=mine
  → ApiClient.lookupProduct(barcode) → GET /api/products/lookup?barcode=
  → ApiClient.submitProductSurvey / submitJastip → POST /api/products/submissions
  → ApiClient.patchSubmission(..., 'withdraw') → PATCH /api/products/submissions/<id>
  → namlah_api/controllers/{partner,catalog,products}.py
  → x_namlah.product.submission (pending/published/rejected) + res.partner toko UMKM
  → tidak ada layanan eksternal (foto dikirim sebagai data URL ke Odoo)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/survey_screen.dart:125,147,180,241,290,300-329,358-378` | form, scan, daftar, tarik usulan |
| Scan | `apps/namlah_app/lib/screens/barcode_scan_screen.dart` | hasil → `_barcode.text` → `lookupProduct` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase2_validasi_kurasi.dart:176-277,343-364` | lookup, submit, patch |
| Klien pin | `packages/namlah_shared/lib/src/namlah_api_parts/katalog_lanjutan_komunitas.dart:129-140` | `fetchPins` |
| Klien kategori | `packages/namlah_shared/lib/src/namlah_api_parts/katalog_belanja.dart:5-15` | `fetchCategoryTree` |
| Route | `GET /api/partners/locations` | `peran=['member'], scope=['koloni']`, `partner.py:98` |
| Route | `GET /api/catalog/categories` | `catalog.py:233` |
| Route | `GET /api/products/submissions?scope=mine` | `products.py:125-153` |
| Route | `GET /api/products/lookup` | `products.py:106-122` |
| Route | `POST /api/products/submissions` | `products.py:156-249`, role gate `181` |
| Route | `PATCH /api/products/submissions/<int:submission_id>` | `products.py:252-290`, withdraw `273-286` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/products.py:106-290` | guard deny-by-default + scope koloni |
| Model | `x_namlah.product.submission`, `product.product`, `res.partner` (toko UMKM) | status & kepemilikan |
| Eksternal | tidak ada | barcode/foto diproses di Odoo |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/partners/locations` | `koloniCode` | `ok`, `pins[]` | `401/403` |
| `GET /api/catalog/categories` | scope | `ok`, `tree[]` | `401/403` |
| `GET /api/products/submissions?scope=mine` | `scope=mine` | `ok`, `submissions[]` | `401/403` |
| `GET /api/products/lookup` | `barcode` (≥3 char) | `found`, `productId`, `name`, `price` | `403`; barcode pendek → `found=false` |
| `POST /api/products/submissions` | `name`, `price`, `kind`, opsional `barcode`, `sku`, `category`, `uom`, `notes`, `image`, `storePartnerId` | `ok`, `id` | `400` nama/harga, `403` role |
| `PATCH /api/products/submissions/<id>` | `action='withdraw'`, `reason` | `ok` | `403` bukan pemilik, `400` status bukan pending, `404` beda koloni |

> `submitJastip` memakai `kind='jastip'` dan menuliskan toko asal ke `notes` (`fase2_validasi_kurasi.dart:241-277`); `submitProductSurvey` memakai `kind='survey'` dan mensyaratkan `storePartnerId` UMKM (`fase2_validasi_kurasi.dart:193-236`).

## 5. Prasyarat & konfigurasi

- Seed/data minimum: akun dengan role aktif `surveyor`, koloni dengan pin lokasi, minimal satu toko UMKM (`res.partner`) untuk `storePartnerId`, dan kategori katalog.
- Parameter `ir.config_parameter`: tidak ada khusus untuk menu ini.
- Layanan eksternal: tidak ada. Foto dikirim sebagai data URL (batas ukuran & tipe ditentukan server, `products.py:185-186`).

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/survey_screen.dart:125,147,180,241,290,300-329,358-378` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase2_validasi_kurasi.dart:176-277,343-364`; `katalog_lanjutan_komunitas.dart:129-140` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/products.py:106,125,156,252`; `partner.py:98`; `catalog.py:233` |
| Commit terakhir terkait | tidak tersedia (workspace bukan git repo) |
| Status | teruji sebagian |
| Smoke test | 2026-11-27 (read-only, akun admin; lihat [MENU-SMOKE](../MENU-SMOKE-2026-11-27.md)) — smoke parsial: endpoint read-only terkait (submission, pin, kategori, lookup produk) OK; `POST products/submissions` (alur utama) dan role surveyor belum diuji. |

## 7. Gap, risiko & keputusan owner

- Gap: Status `teruji sebagian` — semua method & route ditemukan secara statis. Smoke 2026-11-27 baru bersifat parsial (read-only, akun admin) pada endpoint read-only terkait; `POST products/submissions` dan role surveyor/ratu belum diuji.
- Gap: `patchSubmission` juga dipakai ratu untuk publish/reject (`fase2_validasi_kurasi.dart:342-364`), tetapi layar `Survey` hanya memanggil `withdraw` (`survey_screen.dart:241,290`). Alur validasi ada di menu Validasi Produk/Ratu, bukan di sini.
- Risiko: `scan barcode` bergantung barcode terdaftar di `product.product`; barcode baru tetap bisa diajukan namun nama harus diisi manual (`survey_screen.dart:327,334-337`).
- Risiko: Submission jastip tanpa `storePartnerId` sengaja ditujukan ke katalog scope `jastip` (global), bukan UMKM koloni; pastikan teks form tidak menyesatkan.
- Perlu keputusan owner: Apakah surveyor boleh langsung mengajukan `umkm` tanpa verifikasi toko, atau harus ada approval pemilik toko? Lihat catatan hardening koloni di `../WEBAPP-AUDIT-20261116.md:148-156`.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `surveyor` → pin, kategori, dan daftar submission tampil tanpa error.
- [ ] Empty state tampil bila belum ada pin/submission.
- [ ] Aksi utama berhasil: scan barcode terdaftar → nama terisi → kirim `submitProductSurvey` → id submission dibuat; kirim `submitJastip` → masuk antrean ratu.
- [ ] Tarik submission `pending` melalui `patchSubmission(..., 'withdraw')` → status berubah `rejected` dengan alasan.
- [ ] Origin/role jahat ditolak (`403`) saat anggota biasa mengirim submission atau saat non-pemilik menarik usulan.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-WRITE-2026-11-27.md`](../MENU-WRITE-2026-11-27.md) — bukti write 2026-11-27: akun `uji_surveyor` berhasil `POST /api/products/submissions` (status `pending`, menunggu kurasi).
- [`../MENU-MATRIX.md`](../MENU-MATRIX.md) — status Survey & ringkasan fitur.
- [`../WEBAPP-AUDIT-20261116.md`](../WEBAPP-AUDIT-20261116.md) — catatan hardening koloni/onboarding.
- [`validasi-produk.md`](validasi-produk.md) — kelanjutan antrean bagi ratu/admin.
- `namlah-odoo-addons/namlah_api/controllers/products.py` — kontrak submission produk.
