# `Katalog Koloni` — Arsitektur & Review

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
| Label launcher | `Katalog Koloni` |
| Kategori | `Niaga` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/catalog_screen.dart` |
| Layar turunan | `cart_screen.dart` (keranjang), `checkout_screen.dart` (checkout/pengiriman), `product_image.dart` (widget gambar produk) |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → kategori dimuat → produk `published` untuk scope koloni aktif tampil → pilih kategori/cari → tambah ke keranjang → checkout → `sale.order` dibuat di Odoo.
- **Empty state:** Belum ada submission `published` untuk koloni/scope aktif; daftar produk kosong dan kategori hanya berisi fallback `Lainnya`.
- **Error state:** `fetchCatalogPage` mencoba snapshot lokal saat `DioException`; bila cache/snapshot tidak ada, UI menampilkan pesan gagal muat dan opsi tarik-refresh. Kategori gagal dimuat tidak menggagalkan daftar produk.
- **Batas kewenangan:** Katalog hanya menampilkan produk `x_sell_on_lokalmart=True` dan mengecualikan `x_kind='jastip'`. Ratu/admin tanpa koloni aktif mendapat cakupan lintas koloni; member biasa terikat `x_koloni_code` aktif + basis koloni.

  > ADR-002 §11.1 (30 Nov 2026): "koloni aktif" di sini = `hr.department` +
  > `x_namlah_koloni_code` + membership `active`; `company`/`company_ids` bukan
  > pembeda koloni (§7.5 transitional, sunset 2026-12-31).

## 3. Arsitektur (alur data)

```text
UI widget (CatalogScreen)
  → ApiClient.fetchCategoryTree
  → GET /api/catalog/categories
  → NamlahCatalog.catalog_categories + catalog.py
  → x_namlah.product.submission (published, scope koloni)
  → tidak ada layanan eksternal

UI widget (CatalogScreen / CartScreen)
  → ApiClient.fetchCatalogPage / fetchCatalog
  → GET /api/catalog/products
  → NamlahCatalog.catalog_products + catalog.py
  → x_namlah.product.submission + product.product
  → tidak ada layanan eksternal

UI widget (offline)
  → ApiClient.fetchCatalogSnapshot
  → GET /api/catalog/snapshot
  → NamlahCatalogSnapshot + snapshot.py
  → SnapshotStore lokal (gzip JSON)

UI widget (checkout)
  → ApiClient.checkout
  → POST /api/checkout
  → controller checkout.py
  → sale.order (Odoo)
  → tidak ada layanan eksternal
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `catalog_screen.dart:109,125,152` | tree kategori, page pertama, pagination |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/katalog_lanjutan_komunitas.dart:69`, `katalog_belanja.dart:5,110` | `fetchCatalogPage`, `fetchCategoryTree`, `checkout` |
| Route | `GET /api/catalog/products`, `GET /api/catalog/categories`, `GET /api/catalog/snapshot`, `POST /api/checkout` | `peran=['member']`, `scope=['koloni']` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/catalog.py:229,233`, `snapshot.py:30`, `checkout.py:248` | guard deny-by-default via `@namlah_route` |
| Model | `x_namlah.product.submission`, `product.product`, `sale.order` | company/koloni scope di `catalog.py:18-39` |
| Eksternal | tidak ada | — |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/catalog/categories` | `scope`, `koloni` (opsional) | `tree`, `total` | `401/403` + pesan; tree fallback kosong di UI |
| `GET /api/catalog/products` | `offset`, `limit`, `category`, `categoryPath`, `q`, `kind`, `scope` | `products`, `total`, `hasMore`, `nextOffset` | `401/403/404`; `DioException` → fallback snapshot |
| `GET /api/catalog/snapshot` | `since` (opsional) | gzip `CatalogSnapshot` | gagal → `null`, UI tetap pakai cache |
| `POST /api/checkout` | `items[]`, `fulfillment`, alamat, `note` | `saleOrderId`, `saleOrderName` | `401/403/400` + `error` |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: submission dengan `x_status='published'`, `x_sell_on_lokalmart=True`, `x_kind` bukan `jastip`, dan `x_koloni_code` sesuai koloni aktif.
- Parameter `ir.config_parameter`: tidak ada yang perlu disetel khusus untuk pembacaan katalog.
- Layanan eksternal: tidak ada. Mutasi API wajib membawa header `X-Namlah-Client` (`_decorators.py:95`).
- Cache offline: `SnapshotStore` harus terisi untuk fallback saat jaringan putus (`katalog_lanjutan_komunitas.dart:114-125`).

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `catalog_screen.dart:109,125,152`; `catalog_screen.dart:813,899,928` |
| Klien | `katalog_belanja.dart:5-7,23-33,110-130`; `katalog_lanjutan_komunitas.dart:69-126` |
| Route backend | `catalog.py:229,233`; `snapshot.py:30`; `checkout.py:248` |
| Commit terakhir terkait | `39ce073` |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: tidak ada ketidaksesuaian API pada alur baca katalog; hasil tetap bergantung seed produk dan koloni aktif.
- Risiko: koloni tanpa produk publish menampilkan katalog kosong; produk `usedgoods` ikut tampil bacaannya, tetapi penjualan barang bekas tetap lewat alur kurasi terpisah.
- Perlu keputusan owner: pastikan seed produk per koloni dan kebijakan fallback basis (`mega_lokalkaryabakti`, `koloni_mitramart`) sudah disetujui.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua role` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (pilih kategori, tambah keranjang, checkout).
- [ ] Origin/role jahat ditolak (`403`).
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../PRODUK-KATALOG-2026-11-16.md`](../PRODUK-KATALOG-2026-11-16.md)
- [`../RANCANGAN-PRODUK-STRUKTUR-NAMLAH-2026-11-20.md`](../RANCANGAN-PRODUK-STRUKTUR-NAMLAH-2026-11-20.md)
- [`../API-SESSION-TENANT.md`](../API-SESSION-TENANT.md)
- `namlah-odoo-addons/README.md`
