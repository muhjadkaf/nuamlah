# `KasirStrukScreen` — Doc Layar

> Menu induk: [`../menus/kasir.md`](../menus/kasir.md)
> File UI: `apps/namlah_app/lib/screens/kasir_struk_screen.dart`
> Status: API lengkap, belum diuji live
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `KasirStrukScreen` |
| File | `apps/namlah_app/lib/screens/kasir_struk_screen.dart` |
| Menu induk | `Kasir` |
| Dipanggil dari | `apps/namlah_app/lib/screens/kasir_screen.dart:234,664` (setelah transaksi/dari riwayat); `apps/namlah_app/lib/screens/kasir_customer_history_screen.dart:76` (buka ulang struk) |
| Argumen routed | `receipt` bertipe `ReceiptSnapshot` (sudah jadi, bukan id order) |

## 2. Tampilan & interaksi

- **Tampilan utama:** AppBar "Struk Belanja" dan `_StrukCard` di dalam `RepaintBoundary` berisi kop "NAMLAH LOKALMART", kode koloni, nomor `SO`, tanggal, agen, rincian `qty x harga`, total, metode bayar, pembeli, WA/alamat, catatan, margin agen, dan ucapan terima kasih (`kasir_struk_screen.dart:159-218,221-309`).
- **Aksi pengguna:** "Kirim foto struk via WhatsApp" menangkap widget menjadi PNG lalu share sheet; bila gagal/`:kIsWeb`, unduh PNG dan buka `wa.me` dengan teks struk; "Simpan foto (PNG)"; "Cetak" (khusus web); "Transaksi baru" menutup layar.
- **Empty/error state:** `_capturePng()` mengembalikan `null` bila boundary tidak tersedia → SnackBar "Gagal membuat foto struk."; share sheet gagal → fallback unduh + `wa.me`; cetak di luar web → SnackBar "Cetak hanya tersedia di aplikasi web."

## 3. Alur data

```text
KasirStrukScreen (tanpa API/Odoo di layar ini)
  → sumber data: argumen receipt (ReceiptSnapshot) dari KasirScreen / KasirCustomerHistoryScreen
  → _capturePng() (RepaintBoundary → PNG) + SharePlus / wa.me + saveBytes + printPage

Alur penghasil snapshot di pemanggil:
KasirCustomerHistoryScreen._openReceipt / KasirScreen
  → ApiClient.fetchCashierOrderDetail(orderId)
  → GET /api/cashier/orders/<id>
  → NamlahKasir.order_detail (cashier.py:450)
  → sale.order + order_line → CashierOrderDetail.toReceipt() → KasirStrukScreen
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/kasir_struk_screen.dart:22-60,70-157,159-218,221-309` | render, PNG, share, cetak |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/catalog_kasir.dart:101-112` | dipanggil pemanggil, bukan layar ini |
| Route | `GET /api/cashier/orders/<id>` | `peran=['member'], scope=['koloni']` + gate role kasir/agen |
| Controller | `namlah-odoo-addons/namlah_api/controllers/cashier.py:450` | `order_detail`; filter koloni/agen |
| Model | `sale.order`, `sale.order.line` | detail diubah ke `ReceiptSnapshot` oleh model bersama |
| Eksternal | WhatsApp via share sheet / `wa.me`; penyimpanan file lokal | bukan endpoint Odoo |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `receipt` | argumen konstruktor | ya | berisi `lines`, `total`, `agentName`, `buyerPhone`, `koloniCode`, `saleOrderId` |
| `_boundaryKey` | `GlobalKey` lokal | — | menangkap kartu menjadi PNG (`pixelRatio: 3`) |
| `_busy` | state lokal | — | menonaktifkan semua aksi saat menangkap/membagikan |
| `_orderLabel`, `_filename` | turunan `receipt.saleOrderId`/`date` | — | nama file `struk-kasir-<id>.png` |
| `_waText`, `_waPhone` | turunan `receipt` | — | nomor dinormalisasi ke awalan `62`; teks tidak mengandung kredensial |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/kasir_struk_screen.dart:15-35,70-157,159-309` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/catalog_kasir.dart:101-112`; `packages/namlah_shared/lib/src/api_contract.dart:95` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/cashier.py:450` (cross-check `scripts/api_route_inventory.json`) |
| Smoke test | `belum ada` — `GET /api/cashier/orders/<id>` **sudah ditambahkan 2026-11-27** tetapi **belum diuji live**; `GET /api/cashier/orders` (tanpa id) OK pada smoke read-only 2026-11-27. Pengiriman WhatsApp tidak diuji smoke. |

## 6. Gap & referensi

- Gap/risiko: route `GET /api/cashier/orders/<id>` sudah ditambahkan 2026-11-27 (`cashier.py:450`) dan belum diuji live; status layar tetap `API lengkap, belum diuji live` walaupun layar struk sendiri tidak memanggil API. Struk hanya dirender dari snapshot; bila snapshot usang, tidak ada penyegaran otomatis dari server. Pengiriman WA bergantung aplikasi/share sheet perangkat dan tidak membuktikan pesan terkirim ke pembeli.
- Referensi: [`../menus/kasir.md`](../menus/kasir.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md), [`kasir-customer-history-screen.md`](kasir-customer-history-screen.md), [`../WEBAPP-AUDIT-20261116.md`](../WEBAPP-AUDIT-20261116.md) (perlu verifikasi terhadap kode saat ini).
