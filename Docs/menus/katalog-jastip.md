# `Katalog Jastip` — Arsitektur & Review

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
| Label launcher | `Katalog Jastip` |
| Kategori | `Niaga` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/jastip_screen.dart` |
| Layar turunan | `apps/namlah_app/lib/customer/jastip_compare_screen.dart` (banding harga antar toko) |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → tree kategori `scope=jastip` dimuat → produk `x_kind='jastip'` tampil → pilih kategori/cari → buka pembanding harga yang mengelompokkan produk sama dari beberapa supplier.
- **Empty state:** Kategori gagal/kosong → SnackBar "Tree kategori belum tersedia"; pembandingan kosong → `EmptyState` "Katalog jastip belum tersedia" atau hasil kata kunci lain.
- **Error state:** Katalog gagal → pesan "Gagal memuat katalog jastip. Tarik ke bawah untuk coba lagi."; pembandingan gagal → `friendlyError(e)` + tombol muat ulang.
- **Batas kewenangan:** Endpoint pembandingan sengaja publik (`peran=['public']`, `scope=['public']`, `justification=...`). Katalog jastip tidak boleh ikut LokalMart (`x_kind='jastip'` dikecualikan dari scope koloni). Toko eksternal baru boleh dipakai bila status izin/aktif tercatat; lihat dokumen historis Jastip.

## 3. Arsitektur (alur data)

```text
UI widget (JastipScreen)
  → ApiClient.fetchCategoryTree(scope: 'jastip')
  → GET /api/catalog/categories?scope=jastip
  → NamlahCatalog.catalog_categories + catalog.py
  → x_namlah.product.submission (x_kind='jastip')
  → tidak ada layanan eksternal

UI widget (JastipScreen)
  → ApiClient.fetchCatalogPage(scope: 'jastip')
  → GET /api/catalog/products?scope=jastip
  → NamlahCatalog.catalog_products + catalog.py
  → x_namlah.product.submission + product.product
  → tidak ada layanan eksternal

UI widget (JastipCompareScreen)
  → ApiClient.fetchJastipCompare
  → GET /api/jastip/public
  → NamlahJastipCompareApi.jastip_compare + jastip.py
  → x_namlah.product.submission + res.partner (nama toko)
  → data toko eksternal (Mr DIY/Indomaret) hanya sebagai referensi harga
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `jastip_screen.dart:62,78,105`; `jastip_compare_screen.dart:60` | katalog + pembanding |
| Klien | `katalog_belanja.dart:5-20`; `katalog_lanjutan_komunitas.dart:5-20` | `fetchJastipPage`, `fetchJastipCompare` |
| Route | `GET /api/catalog/categories?scope=jastip`, `GET /api/catalog/products?scope=jastip`, `GET /api/jastip/public` | dua pertama `peran=['member'], scope=['koloni']`; terakhir publik dengan justification |
| Controller | `catalog.py:229,233`; `jastip.py:32` | `misc.py:642` juga punya `/api/catalog/jastip`, tetapi tidak dipakai UI ini |
| Model | `x_namlah.product.submission`, `res.partner` | domain `published`, `x_sell_on_lokalmart=True`, `x_kind='jastip'` di `jastip.py:42-50` |
| Eksternal | tidak ada koneksi live ke toko | harga bersifat data submission, bukan struk realtime |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/catalog/categories` | `scope=jastip`, `koloni` opsional | `tree`, `total` | `401/403`; kategori diabaikan UI |
| `GET /api/catalog/products` | `scope=jastip`, `offset`, `limit`, `categoryPath`, `q` | `products`, `total`, `hasMore`, `nextOffset` | `401/403/404`; fallback snapshot seperti katalog koloni |
| `GET /api/jastip/public` | `q`, `limit`, `offset` | `groups[]` berisi `suppliers[]` & `count` | `401/403/503` + `error`; pengecualian publik tercatat |
| `POST /api/jastip/order` (historis, belum dipanggil UI) | `items`, `storeId`, `shipAddress`, `clientRef`, `paymentMethod` | `saleOrderId`, `taskId`, rincian fee | `403` bila gerbang izin/aktif gagal |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: submission `x_kind='jastip'`, `x_status='published'`, `x_sell_on_lokalmart=True`, dan `res.partner` toko dengan kebijakan izin/aktif (`x_jastip_*`).
- Parameter `ir.config_parameter`: tidak dipakai langsung oleh UI; konfigurasi lama berada di model `x_namlah.jastip.config` (`../JASTIP-NAMLAH-2026-11-17.md:69`) — perlu verifikasi untuk alur saat ini.
- Layanan eksternal: tidak ada. Nama toko berasal dari `res.partner`, bukan API toko eksternal.
- Mutasi API wajib membawa header `X-Namlah-Client` (`_decorators.py:95`); pembandingan bersifat GET publik.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `jastip_screen.dart:62,78,105`; `jastip_compare_screen.dart:60,85-92` |
| Klien | `katalog_belanja.dart:5-20`; `katalog_lanjutan_komunitas.dart:5-20` |
| Route backend | `jastip.py:32-50`; `catalog.py:229,233`; inventaris `scripts/api_route_inventory.json:647` |
| Commit terakhir terkait | `39ce073` |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: UI baru memakai katalog + pembandingan; alur order Jastip historis (`/api/jastip/config`, `/api/jastip/stores`, `/api/jastip/order`, `/api/jastip/jobs/<id>/receipt`) belum di-wire dari layar ini.
- Risiko: toko demo historis sengaja nonaktif sampai izin tercatat; tanpa seed jastip publish, pembandingan dan katalog kosong. Harga adalah estimasi submission, bukan struk toko realtime.
- Perlu keputusan owner: apakah order Jastip akan disambungkan ke UI Flutter atau tetap lewat web/portal; dan pastikan status izin toko eksternal sebelum diaktifkan.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua role` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (buka kategori, cari, buka pembandingan harga).
- [ ] Origin/role jahat ditolak (`403`) pada endpoint member; akses publik tetap sesuai justification.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../JASTIP-NAMLAH-2026-11-17.md`](../JASTIP-NAMLAH-2026-11-17.md)
- [`../RANCANGAN-PRODUK-STRUKTUR-NAMLAH-2026-11-20.md`](../RANCANGAN-PRODUK-STRUKTUR-NAMLAH-2026-11-20.md)
- `namlah-odoo-addons/README.md`
- `namlah-odoo-addons/namlah_jastip/README.md`
