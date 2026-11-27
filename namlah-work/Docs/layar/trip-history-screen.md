# `TripHistoryView` — Doc Layar

> Menu induk: [`../menus/ojek.md`](../menus/ojek.md)
> File UI: `apps/namlah_app/lib/screens/trip_history_screen.dart`
> Status: teruji sebagian
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `TripHistoryView` |
| File | `apps/namlah_app/lib/screens/trip_history_screen.dart` |
| Menu induk | `Ojek` (tab `Riwayat Trip`) |
| Dipanggil dari | `ojek_screen.dart:116-127` (`TabBarView`, entri `TripHistoryView` di `:121`) |
| Argumen routed | Tidak ada (`const TripHistoryView()`); navigasi keluar: `TripReceiptScreen(receipt: ...)` (`:111`), `TripRouteScreen.fromHistory(trip)` (`:236`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** `RefreshIndicator` berisi `ListView.separated` kartu trip (`:163-172`). Tiap kartu menampilkan ikon peran (`customer` → `hail`, sebaliknya `two_wheeler`), `jemput → tujuan`, lawan transaksi + tanggal, pill status, tarif `rupiah`, label `E-Wallet`/`COD`, jarak dan estimasi menit (`:175-229`). Tombol `Lihat Rute`, `Lihat struk`, `Bagikan`, dan baris 5 bintang untuk trip selesai (`:230-272,279-294`).
- **Aksi pengguna:** tarik ke bawah untuk `_load`; `Lihat Rute` membuka peta dari data kartu; `Lihat struk` memanggil `fetchTripReceipt` lalu mendorong `TripReceiptScreen`; `Bagikan` menyalin tautan via `copyTripLink`; bintang 1-5 memanggil `_rate`; `Coba lagi` tersedia pada error state.
- **Empty/error state:** loading awal `CircularProgressIndicator` (`:139`); gagal memuat menampilkan ikon `wifi_off`, teks `friendlyError(e)`, dan `Coba lagi` (`:140-153,48-54`); daftar kosong menampilkan `EmptyState` 🛵 "Belum ada trip" (`:154-162`). Rating gagal/berhasil dilaporkan lewat SnackBar (`:65-67`); tombol bintang dinonaktifkan selama `_ratingBusy` (`:265-269,286`).

## 3. Alur data

```text
_TripHistoryViewState._load
  → ApiClient.fetchTripHistory()
  → GET /api/transport/history
  → NamlahTransportApi.transport_history (transport_app.py:351)
  → project.task (domain role/koloni, maks 60) → List<TripHistory> → _trips

_TripHistoryViewState._rate
  → ApiClient.rateTrip(taskId, score, role)
  → POST /api/transport/rate
  → NamlahTransportApi.transport_rate (transport_app.py:424)
  → project.task.x_namlah_customer_rating / x_namlah_driver_rating
  → update optimistik _trips (`:68-103`)

_TripHistoryViewState._openReceipt
  → ApiClient.fetchTripReceipt(trip.id)
  → GET /api/transport/share/resolve?trip=<id>
  → NamlahTransportShare.transport_share_resolve (transport_share.py:164)
  → project.task._namlah_trip_receipt() (trip_invoice.py:240)
  → TripReceipt.fromJson → TripReceiptScreen

Tombol Bagikan (copyTripLink, services/trip_share.dart:9-20)
  → ApiClient.shareTrip(taskId)
  → POST /api/transport/share
  → NamlahTransportShare.transport_share (transport_share.py:141)
  → project.task + URL bertanda tangan dari make_share

Tombol Lihat Rute
  → TripRouteScreen.fromHistory(trip)
  → TANPA route Odoo untuk memuat layar (render dari argumen)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/trip_history_screen.dart:36-117,137-295`; pemanggil `ojek_screen.dart:121` | Satu view untuk pemesan dan driver |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:256-265,269-287,290-302,340-349` | `fetchTripHistory`, `shareTrip`, `fetchTripReceipt`, `rateTrip` |
| Route | `GET /api/transport/history`, `POST /api/transport/rate`, `GET /api/transport/share/resolve`, `POST /api/transport/share` | `shareTrip` dipanggil lewat `copyTripLink` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/transport_app.py:351,424`; `transport_share.py:141,164` | Model utama `project.task`; struk dari `trip_invoice.py:240` |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `trip.id` | entri `GET /api/transport/history` | ya | Dipakai rating, struk, rute, dan bagikan |
| `trip.myRole` | respons history (`:61,176-178`) | ya | Menentukan `role` rating `customer`/`driver` dan label lawan transaksi |
| `score` | `_starRow` 1-5 (`:279-294`) | ya | Divalidasi server 1-5 (`transport_app.py:440-441`) |
| `trip.stage` | respons history | ya | Baris bintang tampil bila `done` (`:257`); server mengizinkan rating pada `driver_done` (`transport_app.py:449-451`) |
| `trip.hasCoords` | getter `TripHistory` (`trip_history.dart:64`) | tidak | Tombol `Lihat Rute` hanya tampil bila koordinat lengkap |
| `canViewReceipt`, `invoiceId` | respons history (`:241`) | tidak | Tombol struk tampil bila salah satu benar |
| `_trips`, `_loading`, `_error`, `_ratingBusy` | state lokal (`:25-28`) | ya | Mengontrol daftar, spinner, error, dan spinner rating |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/trip_history_screen.dart:17-295`; pemanggil `ojek_screen.dart:116-127` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/transport_app.py:351,424`; `transport_share.py:141,164` |
| Smoke test | `2026-11-27 (read-only, teruji sebagian)` — `GET /api/transport/history` OK; `POST /api/transport/rate`, `POST /api/transport/share`, `GET /api/transport/share/resolve` belum diuji |

## 6. Gap & referensi

- Gap/risiko: server membatasi riwayat ke 60 task terbaru (`transport_app.py:369`), sehingga trip lama tidak tampil. UI menampilkan bintang berdasarkan `stage == 'done'` (`:257`) dan tidak memakai field `canRate` dari server. Tombol struk juga tampil bila `invoiceId != null` walaupun `canViewReceipt` false (`:241`); server `resolve` tetap memfilter task yang terlihat (`transport_share.py:185-188`). Setelah rating berhasil, daftar diperbarui secara lokal tanpa refetch (`:68-103`). `Lihat Rute` dan `Lihat struk` baru memuat data saat ditekan, bukan saat kartu dibuat.
- Referensi: [`../menus/ojek.md`](../menus/ojek.md), [`trip-receipt-screen.md`](trip-receipt-screen.md), [`trip-route-screen.md`](trip-route-screen.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
