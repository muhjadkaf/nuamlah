# `Kasir` — Arsitektur & Review

> Status: teruji sebagian
> Review terakhir: 2026-11-27
> Bukti: route baru di `namlah-odoo-addons/namlah_api/controllers/cashier.py:321,363,406,450`; inventaris `scripts/api_route_inventory.json` (281 route/102 file per 30 Nov 2026; 252 adalah angka historis); guard deny-by-default 0 violation. Perbaikan masih di working tree, belum di-commit.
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
| Label launcher | `Kasir` |
| Kategori | `Niaga` |
| Role yang melihat | `kasir`, `agen` |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/kasir_screen.dart` |
| Layar turunan | `kasir_contacts_screen.dart` (kelola kontak pembeli), `kasir_customer_history_screen.dart` (riwayat per pembeli), `kasir_location_picker_screen.dart` (pilih koordinat), `kasir_struk_screen.dart` (struk transaksi) |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → cari produk koloni → susun keranjang → pilih pembeli dari kontak atau isi nama Umum → pilih metode bayar → "Terbitkan" → `sale.order` dibuat → riwayat dimuat ulang → `KasirStrukScreen` tampil.
- **Empty state:** Riwayat kosong menampilkan "Belum ada transaksi"; kontak kosong menampilkan daftar kosong dengan aksi tambah.
- **Error state:** Role bukan kasir/agen/ratu/admin ditolak `403`; kasir/agen yang belum lulus onboarding ditolak dengan pesan kursus `/slides/5`. Kontak/order yang tidak ditemukan atau bukan milik akun ditolak `404`.
- **Batas kewenangan:** Kasir/agen hanya melihat order `x_namlah_role_code in ('kasir','agen')` di koloni aktif; kontak yang bisa diubah hanya pembeli buatan akun sendiri (`source='own'`), sedangkan kontak koloni bersifat baca saja; tidak boleh mengubah harga dasar produk atau memvalidasi kurasi.

## 3. Arsitektur (alur data)

```text
UI widget (KasirScreen)
  → ApiClient.fetchCatalog(query)
  → GET /api/catalog/products
  → NamlahCatalog.catalog_products + catalog.py
  → x_namlah.product.submission / product.product

UI widget (KasirScreen)
  → ApiClient.fetchCashierOrdersWithSummary
  → GET /api/cashier/orders
  → NamlahKasir.orders + cashier.py
  → sale.order (x_namlah_role_code in ('kasir','agen'), koloni aktif)

UI widget (KasirScreen)
  → ApiClient.createCashierOrder
  → POST /api/cashier/orders
  → NamlahKasir.create_order + cashier.py
  → sale.order + res.partner

UI widget (KasirScreen → detail)
  → ApiClient.fetchCashierOrderDetail
  → GET /api/cashier/orders/:id
  → NamlahKasir.order_detail + cashier.py:450
  → sale.order + order_line (detail struk)

UI widget (KasirContactsScreen)
  → ApiClient.fetchCashierContacts
  → GET /api/cashier/contacts
  → NamlahKasir.contacts + cashier.py:321
  → res.partner (pembeli sendiri + kontak koloni)

UI widget (KasirContactsScreen)
  → ApiClient.createCashierContact / updateCashierContact
  → POST /api/cashier/contacts · PUT /api/cashier/contacts/:id
  → NamlahKasir.create_contact / update_contact + cashier.py:363,406
  → res.partner (x_namlah_partner_kind='buyer')
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `kasir_screen.dart:91,113,225,632`; `kasir_contacts_screen.dart:66,214,222,286` | transaksi + kontak |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/catalog_kasir.dart:83,91,104,127,260,280,303` | method & payload |
| Route | `GET/POST /api/cashier/orders`, `GET /api/cashier/orders/:id`, `GET/POST /api/cashier/contacts`, `PUT /api/cashier/contacts/:id` tersedia | semua memakai `peran=['member']`, `scope=['koloni']` via `@namlah_route` |
| Controller | `cashier.py:156,198,321,363,406,450`; `dashboard.py:430` (`/api/cashier/monitor`) | guard deny-by-default lolos |
| Model | `sale.order`, `res.partner`, `product.product` | `cashier.py:166,285,402,463` + helper kontak/detail |
| Eksternal | tidak ada | QRIS klien ada tetapi tidak dipanggil UI |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/catalog/products` | `q`, scope koloni | `products` | `401/403/404` |
| `GET /api/cashier/orders` | `buyerId` opsional | `orders`, `summary` | `403` bila onboarding belum selesai |
| `POST /api/cashier/orders` | `lines[]`, `amount`, `paymentMethod`, `buyerId`, data pengiriman | `ok`, `saleOrderId`, `bridge` opsional | `403` role/onboarding; `400` payload |
| `GET /api/cashier/orders/:id` | `orderId` di path | `ok`, `order` (`CashierOrderDetail`) | `403` role/onboarding; `404` transaksi tidak ditemukan |
| `GET /api/cashier/contacts` | `q` opsional | `ok`, `contacts`, `total` | `403` role/onboarding |
| `POST /api/cashier/contacts` | `name*`, `phone?`, `address?`, `latitude?` + `longitude?` | `ok`, `contact` (`KasirContact`) | `400` nama kosong; `403` role/onboarding |
| `PUT /api/cashier/contacts/:id` | `id` di path + field kontak opsional | `ok`, `contact` (`KasirContact`) | `403` role/onboarding; `404` bukan milik akun ini |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: produk koloni publish, partner pembeli/rumah sakit, serta role aktif `kasir` atau `agen` dengan koloni terhubung.
- Parameter `ir.config_parameter`: tidak ada yang perlu disetel khusus untuk transaksi kasir.
- Layanan eksternal: tidak ada. Mutasi API wajib membawa header `X-Namlah-Client` (`_decorators.py:95`).
- Onboarding: kasir/agen wajib lulus kursus `/slides/5` (`cashier.py:121,162,206`); ratu/admin dibypass.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `kasir_screen.dart:91,113,225,632`; `kasir_contacts_screen.dart:66,214,222,286` |
| Klien | `catalog_kasir.dart:83,91,104,127,260,280,303`; QRIS `:162,192` |
| Route backend | ada: `cashier.py:156,198,321,363,406,450` (orders, detail, kontak) serta `dashboard.py:430`. `qris/*` masih tidak ada — inventaris `scripts/api_route_inventory.json` (281 route/102 file per 30 Nov 2026) |
| Guard & compile | `python3 scripts/check_deny_by_default.py --enforce --check-inventory --enforce-adr002` → 0 violation, inventory cocok; `compileall` cashier.py lolos |
| Commit terakhir terkait | `39ce073` (sebelum perbaikan); 4 route baru masih di working tree, belum di-commit |
| Status | teruji sebagian |
| Smoke test | 2026-11-27 (read-only, akun admin; lihat [MENU-SMOKE](../MENU-SMOKE-2026-11-27.md)) — smoke parsial: `cashier/orders` dan `cashier/contacts` OK; `POST/PUT cashier/contacts` (alur utama) dan role kasir/agen belum diuji. |

## 7. Gap, risiko & keputusan owner

- **Sudah diperbaiki 2026-11-27:** gap route kontak (`GET/POST /api/cashier/contacts`, `PUT /api/cashier/contacts/:id`) dan detail order (`GET /api/cashier/orders/:id`) sudah ditambahkan di `cashier.py:321,363,406,450`. Kontak disimpan sebagai `res.partner` bertipe `delivery` di bawah partner koloni; pembeli buatan agen sendiri memakai `source='own'` (`canEdit=true`), kontak koloni `source='koloni'` (`canEdit=false`). Detail order mengembalikan `CashierOrderDetail` untuk struk. Inventaris route regenerasi dan guard deny-by-default lolos dengan 0 violation.
- **Sisa catatan:** smoke 2026-11-27 baru parsial read-only (akun admin): `cashier/orders` dan `cashier/contacts` OK. `POST/PUT cashier/contacts` serta pembuatan order belum diuji; status `teruji sebagian` sampai ada bukti write dan uji role `kasir`/`agen`, onboarding, serta batas kepemilikan kontak/detail di `../MENU-SMOKE-YYYY-MM-DD.md`.
- **Keputusan owner masih terbuka:** QRIS (`POST /api/qris/create-invoice` dan `POST /api/qris/check-status` dari `catalog_kasir.dart:162,192`) masih belum ada di inventaris dan belum dipanggil UI Kasir; tentukan apakah controller QRIS perlu dibuat atau alur QRIS tetap dinonaktifkan. Keputusan penyimpanan kontak (`res.partner` baru vs partner existing) sudah dijawab oleh implementasi di atas.
- **Catatan QRIS 2026-11-27:** butir "masih terbuka" di atas adalah catatan lama; keputusan owner 2026-11-27 adalah **mencari API QRIS dengan biaya minimal** dari penyedia/bank mana pun. Hasil riset ada di [`../QRIS-COST-RESEARCH-2026-11-27.md`](../QRIS-COST-RESEARCH-2026-11-27.md).
- **Ringkasan riset:** sejak 1 Okt 2026 MDR QRIS Bank Indonesia **0% untuk UMI sampai Rp500.000**; biaya **gateway/acquirer tetap ada** dan wajib dikonfirmasi tertulis — MDR 0% bukan berarti transaksi tanpa biaya.
- **Fase 1:** pakai `/api/checkout` dengan `paymentMethod=qris` (Xendit lewat Odoo `payment_xendit`); kredensial disimpan di backend/Odoo settings, bukan di klien/repo.
- **Fase 2:** evaluasi acquirer bank langsung (kandidat **BRI**, dengan klasifikasi merchant UMI dan penawaran biaya tertulis); baru bangun `/api/qris/create-invoice` dan `/api/qris/check-status` bila memang perlu (route ini belum ada saat ini).
- **Gap method klien:** `createQrisInvoice()` / `checkQrisStatus()` di `catalog_kasir.dart:162,192` memanggil `/api/qris/*`, yang **tidak punya route backend** saat ini — arahkan ke `/api/checkout` atau nonaktifkan di fase 1.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `kasir`/`agen` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (terbitkan transaksi & buka struk).
- [ ] Origin/role jahat ditolak (`403`); kontak/order milik agen lain ditolak (`404`), bukan `404/405` route.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-WRITE-2026-11-27.md`](../MENU-WRITE-2026-11-27.md) — bukti write 2026-11-27: akun `uji_kasir` berhasil POST + PUT kontak pembeli; status tetap `teruji sebagian` karena cakupan terbatas.
- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../API-SESSION-TENANT.md`](../API-SESSION-TENANT.md)
- [`../SECURITY-AUDIT-2026-11-15.md`](../SECURITY-AUDIT-2026-11-15.md)
- `namlah-odoo-addons/README.md`
