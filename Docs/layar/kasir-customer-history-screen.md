# `KasirCustomerHistoryScreen` — Doc Layar

> Menu induk: [`../menus/kasir.md`](../menus/kasir.md)
> File UI: `apps/namlah_app/lib/screens/kasir_customer_history_screen.dart`
> Status: API lengkap, belum diuji live
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `KasirCustomerHistoryScreen` |
| File | `apps/namlah_app/lib/screens/kasir_customer_history_screen.dart` |
| Menu induk | `Kasir` |
| Dipanggil dari | `apps/namlah_app/lib/screens/kasir_screen.dart:215` (banner pembeli); `apps/namlah_app/lib/screens/kasir_contacts_screen.dart:468` (tombol Riwayat pada kartu kontak) |
| Argumen routed | `contact` bertipe `KasirContact` (memakai `contact.id` sebagai `buyerId`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** AppBar "Riwayat pelanggan" dengan nama kontak dan tombol muat ulang; dua kartu statistik (`Transaksi`, `Total tercatat`); nomor WA opsional; daftar kartu transaksi dengan nama, tanggal, nominal, dan petunjuk "Ketuk untuk buka struk" (`kasir_customer_history_screen.dart:83-197`).
- **Aksi pengguna:** pull-to-refresh/muat ulang; mengetuk kartu transaksi memanggil detail lalu membuka `KasirStrukScreen`; kartu terkunci sementara detail sedang dimuat (`_openingOrderId`).
- **Empty/error state:** `EmptyState` "Belum ada transaksi" bila daftar kosong; error menampilkan pesan `friendlyError` + "Coba lagi"; bila detail tidak ditemukan, muncul SnackBar "Detail transaksi tidak ditemukan." tanpa navigasi.

## 3. Alur data

```text
KasirCustomerHistoryScreen._load
  → ApiClient.fetchCashierOrdersWithSummary(buyerId: widget.contact.id)
  → GET /api/cashier/orders?buyerId=<id>
  → NamlahKasir.orders (cashier.py:156)
  → sale.order (x_namlah_role_code in ('kasir','agen'), koloni aktif) + ringkasan

KasirCustomerHistoryScreen._openReceipt
  → ApiClient.fetchCashierOrderDetail(order.id)
  → GET /api/cashier/orders/<id>
  → NamlahKasir.order_detail (cashier.py:450)
  → sale.order + order_line → CashierOrderDetail.toReceipt()
  → KasirStrukScreen(receipt: ...)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/kasir_customer_history_screen.dart:38-81,83-197` | fetch daftar, buka detail, state kosong |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/catalog_kasir.dart:89-99,101-112`; `packages/namlah_shared/lib/src/api_contract.dart:94-95` | satu request untuk orders + summary |
| Route | `GET /api/cashier/orders?buyerId=<id>` · `GET /api/cashier/orders/<id>` | `peran=['member'], scope=['koloni']` + gate role kasir/agen |
| Controller | `namlah-odoo-addons/namlah_api/controllers/cashier.py:156,450` | `orders`, `order_detail` |
| Model | `sale.order`, `sale.order.line` | detail membatasi koloni, peran, dan kepemilikan agen |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `contact` | argumen konstruktor | ya | `contact.id` dipakai sebagai `buyerId` bila `> 0` |
| `buyerId` | `widget.contact.id` | ya | filter server agar hanya transaksi pembeli ini |
| `order.id` | kartu hasil fetch | ya | disisipkan ke path detail |
| `_orders`, `_summary` | hasil `fetchCashierOrdersWithSummary` | — | ringkasan berasal dari server, bukan dihitung ulang di UI |
| `_loading`, `_error`, `_openingOrderId` | state lokal | — | mencegah detail ganda saat kartu diketuk berulang |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/kasir_customer_history_screen.dart:13-23,32-81,116-197` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/catalog_kasir.dart:89-112` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/cashier.py:156,450` (cross-check `scripts/api_route_inventory.json`) |
| Smoke test | `2026-11-27 (read-only, teruji sebagian)` — `GET /api/cashier/orders` tanpa filter OK; varian `?buyerId=<id>` dan `GET /api/cashier/orders/<id>` belum masuk smoke. Route detail sudah ditambahkan 2026-11-27 tetapi belum diuji live. |

## 6. Gap & referensi

- Gap/risiko: `fetchCashierOrderDetail` menelan semua error dan mengembalikan `null` (`catalog_kasir.dart:109-111`), sehingga beda antara `403`, `404`, dan gangguan jaringan tidak tampil di layar ini. Ringkasan mengikuti cakupan yang dikembalikan server; perlu verifikasi apakah `countListed`/`totalListed` sudah difilter `buyerId`. Role kasir/agen dan data transaksi aktual belum diuji smoke.
- Referensi: [`../menus/kasir.md`](../menus/kasir.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md), [`kasir-struk-screen.md`](kasir-struk-screen.md), [`kasir-contacts-screen.md`](kasir-contacts-screen.md).
