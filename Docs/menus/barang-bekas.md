# `Barang Bekas` — Arsitektur & Review

> Status: Bergantung data/role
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
| Label launcher | `Barang Bekas` |
| Kategori | `Niaga` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/barang_bekas_screen.dart` |
| Layar turunan | `fase2_validasi_kurasi.dart` bukan layar, melainkan klien `submitUsedGoods`; antrean validasi ditangani `RatuScreen`/`Validasi Produk` |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → lihat pengajuan saya & katalog barang bekas tervalidasi → pilih tawaran (jual/gratis/pinjam), isi nama/harga atau jaminan/kondisi/kategori/foto → kirim → submission `kind='usedgoods'` masuk antrean Ratu → setelah disetujui tampil di katalog dengan `kind='usedgoods'`.
- **Empty state:** "Belum ada barang diajukan" pada tab saya; "Belum ada barang bekas" pada tab katalog.
- **Error state:** Validasi lokal menolak nama < 2 karakter, harga/jaminan bukan angka, foto > 400 KB; server `403` bila partner tidak terhubung koloni; submission ditolak Ratu tidak tampil di katalog.
- **Batas kewenangan:** Semua semut terhubung boleh mengajukan `usedgoods` tanpa role khusus. Hanya Ratu/admin yang boleh mempublikasikan/menolak; admin juga boleh mengubah `x_koloni_code`.

## 3. Arsitektur (alur data)

```text
UI widget (BarangBekasScreen → Pengajuan saya)
  → ApiClient.fetchMySubmissions
  → GET /api/products/submissions?scope=mine
  → products.py (submissions)
  → x_namlah.product.submission (x_kind='usedgoods')

UI widget (BarangBekasScreen → Katalog)
  → ApiClient.fetchCatalog
  → GET /api/catalog/products
  → catalog.py
  → x_namlah.product.submission (published, x_kind='usedgoods')

UI widget (BarangBekasScreen → Kirim)
  → ApiClient.submitUsedGoods
  → POST /api/products/submissions
  → products.py (submissions_create)
  → x_namlah.product.submission (status pending, kind='usedgoods')

UI widget (ValidasiProduk / RatuScreen)
  → ApiClient.approveSubmission / rejectSubmission
  → POST /api/products/submissions/:id (action approve/reject)
  → products.py (submissions_action)
  → x_namlah.product.submission → product.product saat publish
  → tidak ada layanan eksternal
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `barang_bekas_screen.dart:76,99,171,421,515` | pengajuan, katalog, empty state |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase2_validasi_kurasi.dart:282-315`; `katalog_belanja.dart:23-35` | `submitUsedGoods`, `fetchCatalog` |
| Route | `GET /api/products/submissions`, `POST /api/products/submissions`, `PATCH /api/products/submissions/:id`, `GET /api/catalog/products` | `peran=['member']`, `scope=['koloni']` |
| Controller | `products.py:125,156,252`; `catalog.py:229` | role guard di `products.py:179-182,289-301` |
| Model | `x_namlah.product.submission`, `product.product` | `x_kind='usedgoods'`, `x_status='pending'/'published'` |
| Eksternal | tidak ada | foto dikirim sebagai data-URL |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/products/submissions` | `scope=mine` | `submissions[]` | `401/403` |
| `GET /api/catalog/products` | scope koloni, `kind=usedgoods` bila dipakai | `products[]`, `total` | `401/403/404` |
| `POST /api/products/submissions` | `kind='usedgoods'`, `name`, `price`, `tawaran`, `deposit`, `condition`, `category`, `image` | `ok`, `id` | `403` partner/role; `400` payload |
| `PATCH /api/products/submissions/:id` | action `approve`/`reject` | `ok` | `403` bukan ratu/admin |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: partner pengaju terhubung koloni, Ratu/admin untuk validasi, dan submission `published` agar tampil di katalog.
- Parameter `ir.config_parameter`: tidak ada yang perlu disetel khusus untuk `usedgoods`.
- Layanan eksternal: tidak ada. Mutasi API wajib membawa header `X-Namlah-Client` (`_decorators.py:95`).
- Foto dibatasi 400 KB di klien (`barang_bekas_screen.dart:121-123`); batas server perlu verifikasi.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `barang_bekas_screen.dart:76,99,148-181,421,515` |
| Klien | `fase2_validasi_kurasi.dart:282-315`; `katalog_belanja.dart:23-35` |
| Route backend | `products.py:125,156,252`; `catalog.py:229` |
| Commit terakhir terkait | `39ce073` |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: tidak ada route yang hilang; katalog hanya menampilkan barang setelah Ratu/admin mempublikasikan submission.
- Risiko: pengajuan tanpa validator tetap `pending`; harga 0 ditampilkan sebagai GRATIS, jadi mustahil membedakan barang gratis dan harga belum diisi tanpa `tawaran`.
- Perlu keputusan owner: kebijakan jaminan/batas waktu pinjam dan apakah barang pinjaman boleh tampil di katalog publik yang sama dengan barang jual.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua role` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (ajukan barang, lihat status, lihat katalog setelah validasi).
- [ ] Origin/role jahat ditolak (`403`).
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../PRODUK-KATALOG-2026-11-16.md`](../PRODUK-KATALOG-2026-11-16.md)
- [`../RANCANGAN-PRODUK-STRUKTUR-NAMLAH-2026-11-20.md`](../RANCANGAN-PRODUK-STRUKTUR-NAMLAH-2026-11-20.md)
- `namlah-odoo-addons/README.md`
