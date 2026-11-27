# `TripReceiptScreen` — Doc Layar

> Menu induk: [`../menus/ojek.md`](../menus/ojek.md)
> File UI: `apps/namlah_app/lib/screens/trip_receipt_screen.dart`
> Status: API lengkap, belum diuji live
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `TripReceiptScreen` |
| File | `apps/namlah_app/lib/screens/trip_receipt_screen.dart` |
| Menu induk | `Ojek` (struk riwayat trip); juga dipakai deep link WhatsApp via `TripLink` |
| Dipanggil dari | `trip_history_screen.dart:106-117` (setelah `fetchTripReceipt` sukses); `services/trip_link.dart:89-91` (URL `?trip=<id>&t=<token>`) |
| Argumen routed | `receipt: TripReceipt` (`:20-22`); layar tidak menerima `taskId`/token secara langsung |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppBar` "Struk `<serviceLabel>`" dan `RepaintBoundary` berisi `_TripStrukCard` selebar 340 (`:147-161`). Kartu memuat `NAMLAH LOKALMART`, `Struk <Ojek/Kurir> — <koloniCode>`, `Trip #<id> · <createdAt>`, SO/invoice, garis pemisah, rute jemput/tujuan, jarak, durasi, berangkat/tiba, driver + kendaraan, `TOTAL` tarif, pembayaran, pelanggan, WhatsApp, dan ucapan terima kasih (`:212-275`).
- **Aksi pengguna:** `Kirim struk via WhatsApp` → `_shareViaWhatsApp()` (`:78-123`): memotong kartu jadi PNG, memakai `SharePlus` dengan teks + file, dengan fallback `wa.me` dan/atau `saveBytes`; `Simpan foto` → `_savePng()` (`:125-139`); `Cetak` → `printPage()` hanya web (`:141-145`); `Buka peta & monitoring trip` → `launchUrl(_r.shareUrl)` bila tautan tersedia (`:196-203`).
- **Empty/error state:** layar tidak memiliki loading/empty state karena data berasal dari argumen. Gagal memotong kartu → SnackBar "Gagal membuat foto struk." (`:130-133`); cetak di non-web → "Cetak hanya tersedia di aplikasi web." (`:142-144`); WhatsApp gagal dibuka → SnackBar (`:116-119`); di web, bila gambar tersimpan tetapi launch gagal → pesan fallback (`:90-99`). Error fetch ditangani pemanggil (`trip_history_screen.dart:113-116`, `services/trip_link.dart:69-71`).

## 3. Alur data

```text
trip_history_screen.dart:108 (tombol Lihat struk)
  → ApiClient.fetchTripReceipt(trip.id)
  → GET /api/transport/share/resolve?trip=<id>
  → NamlahTransportShare.transport_share_resolve (transport_share.py:164)
  → project.task._namlah_trip_receipt() (trip_invoice.py:240)
  → TripReceipt.fromJson → argumen TripReceiptScreen

services/trip_link.dart:42,65 (deep link bertoken)
  → ApiClient.fetchTripReceipt(taskId, token: ...)
  → GET /api/transport/share/resolve?trip=<id>&t=<token>
  → resolve_share + transport_share_resolve (transport_share.py:171,164)
  → TripReceipt.fromJson → argumen TripReceiptScreen

TripReceiptScreen.build / _shareViaWhatsApp / _savePng / _print
  → TANPA ApiClient, TANPA ROUTE /api/...
  → render argumen + SharePlus / wa.me / saveBytes / printPage() (web)
  → tanpa controller Odoo
  → tanpa model Odoo tambahan

Tombol "Buka peta & monitoring trip"
  → launchUrl(_r.shareUrl)
  → TANPA route Odoo baru (URL berasal dari make_share saat resolve)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/trip_receipt_screen.dart:19-210,212-287`; pemanggil `trip_history_screen.dart:106-117`, `services/trip_link.dart:37-100` | Layar murni render argumen |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:289-302` | `fetchTripReceipt` dipanggil pemanggil, bukan layar |
| Route | `GET /api/transport/share/resolve` | `trip` wajib; `t` opsional bila memakai tautan bertoken |
| Controller | `namlah-odoo-addons/namlah_api/controllers/transport_share.py:164-194`; model `namlah_accounting/models/trip_invoice.py:240-293` | `make_share` menyediakan `shareUrl` |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `receipt` | argumen pemanggil (`trip_history_screen.dart:111`, `trip_link.dart:90`) | ya | Objek `TripReceipt`; seluruh isi kartu berasal dari sini |
| `taskId` | `receipt.taskId` | ya | Dipakai nama file `struk-trip-<id>.png`, judul WA, dan identitas trip |
| `serviceLabel` | getter `TripReceipt` (`trip_receipt.dart:143`) | ya | `Kurir` untuk `kurir`/`jastip`, selainnya `Ojek` |
| `driver`, `customer` | `TripReceiptParty` dari JSON (`trip_receipt.dart:189-190`) | tidak | Nama/kendaraan dan nomor WA tampil bila tidak kosong |
| `shareUrl` | `TripReceipt.fromJson` (`trip_receipt.dart:194`, dari `share.url`) | tidak | Tombol peta hanya tampil bila tidak kosong |
| `_waText`, `_waPhone` | dibuat dari `receipt` (`:36-63`) | ya untuk bagikan | Nomor dinormalisasi ke awalan `62` |
| `_boundaryKey`, `_busy` | state lokal (`:29-30`) | ya | Menentukan area screenshot dan menonaktifkan tombol saat proses |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/trip_receipt_screen.dart:19-287`; pemanggil `trip_history_screen.dart:106-117`, `services/trip_link.dart:37-100` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/transport_share.py:164`; `namlah-odoo-addons/namlah_accounting/models/trip_invoice.py:240` |
| Smoke test | `belum ada` untuk `GET /api/transport/share/resolve` (tidak masuk smoke 2026-11-27; `GET /api/transport/history` OK tetapi bukan route layar ini) |

## 6. Gap & referensi

- Gap/risiko: layar tidak memuat ulang data; bila task/SO/invoice berubah setelah struk diambil, tampilan tetap memakai argumen lama sampai pemanggil membuka ulang. Teks WhatsApp dirakit di klien (`_waText`, `:36-55`) sementara server juga punya `receipt_message` (`transport_share.py:84`), sehingga kedua format bisa berbeda. `share_plus`, `wa.me`, `saveBytes`, dan `printPage()` bergantung platform; cetak hanya tersedia di web. Tautan dan tanda tangan dibuat server (`make_share`), klien tidak menyimpan secret. Tombol struk di riwayat ditentukan `canViewReceipt`/`invoiceId`, bukan oleh layar ini.
- Referensi: [`../menus/ojek.md`](../menus/ojek.md), [`trip-history-screen.md`](trip-history-screen.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
