# `Kurasi Katalog` — Arsitektur & Review

> Status: Bergantung data/role
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Kurasi Katalog` |
| Kategori | `Kurasi` |
| Role yang melihat | `ratu`, `admin` |
| `instituteOnly` | tidak |
| Alias | tidak ada (doc lama menyebut alias `RatuScreen`, sudah basi — lihat Gap) |
| File UI utama | `apps/namlah_app/lib/screens/kurasi_katalog_screen.dart` |
| Layar turunan | tidak ada (satu layar daftar katalog + dialog pindah) |

## 2. Perilaku semestinya

- **Happy path:** Ratu/admin membuka menu → katalog produk terbit dimuat beserta daftar koloni dan tree kategori → memilih satu atau beberapa produk → memilih koloni tujuan, `kind`, dan/atau kategori → `moveProducts` memindahkan submission antar katalog → daftar diperbarui dengan jumlah `moved`/`failedCount`.
- **Empty state:** Katalog kosong menampilkan daftar kosong; daftar koloni kosong membuat aksi pindah tidak dapat dipilih tujuan.
- **Error state:** `fetchCatalogPage`/`fetchColonies`/`fetchCategoryTree` melempar `error` server; `moveProducts` mengembalikan `(ok, error, moved, failedCount)` sehingga sebagian produk gagal tetap dilaporkan (`chatter_auth_qr_trace.dart:31-43`).
- **Batas kewenangan:** Hanya `ratu`/`admin` (`is_ratu_or_admin`, `products.py:418-419`). Anggota biasa ditolak `403`; perpindahan ke koloni lain tetap dibatasi scope koloni pada dekorator route.

## 3. Arsitektur (alur data)

```text
UI widget (KurasiKatalogScreen)
  → ApiClient.fetchCatalogPage → GET /api/catalog/products
  → ApiClient.fetchColonies    → GET /api/colonies
  → ApiClient.fetchCategoryTree → GET /api/catalog/categories
  → ApiClient.moveProducts     → POST /api/products/move
  → namlah_api/controllers/{catalog,colonies,products}.py
  → submission produk (model katalog) + scope koloni + guard is_ratu_or_admin
  → tidak ada layanan eksternal
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/kurasi_katalog_screen.dart:168,207-210,238,521` | daftar + filter + dialog pindah |
| Klien katalog | `packages/namlah_shared/lib/src/namlah_api_parts/katalog_lanjutan_komunitas.dart:69-113` | `fetchCatalogPage`, cache/offline fallback |
| Klien koloni | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:298-315` | `fetchColonies` |
| Klien kategori | `packages/namlah_shared/lib/src/namlah_api_parts/katalog_belanja.dart:5-15` | `fetchCategoryTree` |
| Klien mutasi | `packages/namlah_shared/lib/src/namlah_api_parts/chatter_auth_qr_trace.dart:28-43` | `moveProducts` |
| Route | `GET /api/catalog/products` | `peran=['member'], scope=['koloni']`, `catalog.py:229` |
| Route | `GET /api/catalog/categories` | `catalog.py:233` |
| Route | `GET /api/colonies` | `colonies.py:747` |
| Route | `POST /api/products/move` | `peran=['member'], scope=['koloni']`, `products.py:413-419`, guard ratu/admin |
| Controller | `namlah-odoo-addons/namlah_api/controllers/products.py:413+` | 100 id per permintaan, validasi id |
| Model | submission produk/katalog (`namlah_api/models/`) | ACL/company scope |
| Eksternal | tidak ada | — |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/catalog/products` | `offset`, `limit`, `category`, `categoryPath`, `q`, `kind`, scope | `ok`, `products[]`, `total` | `401/403` |
| `GET /api/catalog/categories` | scope | `ok`, `tree[]` | `401/403` |
| `GET /api/colonies` | `q`, `limit`, `offset` | `ok`, `colonies[]`, `total` | `401/403` |
| `POST /api/products/move` | `ids[]` (maks 100), opsional `koloniCode`, `categoryPath`, `kind` | `ok`, `moved`, `failedCount` | `400` tanpa id, `403` bukan ratu/admin |

> `koloniCode='global'` melepaskan produk dari koloni; kode koloni menetapkan koloni; `null` berarti tidak diubah (`chatter_auth_qr_trace.dart:29-30`).

## 5. Prasyarat & konfigurasi

- Seed/data minimum: minimal dua koloni, kategori, dan beberapa submission produk terbit agar perpindahan dapat dibuktikan.
- Parameter `ir.config_parameter`: tidak ada khusus untuk menu ini selain konfigurasi scope koloni umum.
- Layanan eksternal: tidak ada; katalog dibaca dari Odoo (dengan fallback snapshot lokal pada `fetchCatalogPage`).

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/kurasi_katalog_screen.dart:168,207-210,238,521` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/chatter_auth_qr_trace.dart:28-43`; `katalog_lanjutan_komunitas.dart:69-113` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/products.py:413-419`; `catalog.py:229,233`; `colonies.py:747` |
| Commit terakhir terkait | tidak tersedia (workspace bukan git repo) |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap dokumentasi: `../WEBAPP-AUDIT-20261116.md:105` menyebut `Kurasi Katalog` sebagai alias `RatuScreen`. Kode saat ini memakai `KurasiKatalogScreen()` tersendiri (`beranda_screen.dart:590-592`), jadi catatan lama sudah basi.
- Gap data: Status bergantung seed koloni & kategori. Tanpa koloni tujuan, aksi pindah tidak berguna; tanpa produk terbit, layar kosong.
- Risiko: `moveProducts` membatasi 100 id per request (`products.py:430`); UI perlu memecah pilihan besar atau memberi pesan jelas bila ada yang gagal.
- Risiko: Perpindahan ke `global` melepas produk dari koloni (`chatter_auth_qr_trace.dart:29`); perlu konfirmasi pengguna sebelum eksekusi.
- Perlu keputusan owner: Apakah ratu koloni boleh memindahkan produk lintas koloni secara bebas, atau hanya PIC Nasional? Rujuk `../Perencanaan-Lokalmart.md` untuk batasan mega-katalog.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `ratu`/`admin` → katalog, koloni, dan kategori tampil tanpa error.
- [ ] Empty state tampil bila belum ada produk/koloni.
- [ ] Aksi utama berhasil: pilih produk → pindah ke koloni lain/kategori lain → `moved` bertambah dan daftar segar.
- [ ] Produk dengan `koloniCode='global'` benar-benar lepas dari koloni.
- [ ] Origin/role jahat ditolak (`403`) saat memanggil `/api/products/move` sebagai anggota biasa.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md) — status Kurasi Katalog.
- [`../WEBAPP-AUDIT-20261116.md`](../WEBAPP-AUDIT-20261116.md) — catatan alias lama yang perlu dikoreksi.
- [`../Perencanaan-Lokalmart.md`](../Perencanaan-Lokalmart.md) — batasan PIC Nasional untuk mega-katalog.
- `namlah-odoo-addons/namlah_api/controllers/products.py` — kontrak `POST /api/products/move`.
