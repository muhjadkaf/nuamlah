# `TripRouteScreen` — Doc Layar

> Menu induk: [`../menus/peta-trip.md`](../menus/peta-trip.md)
> File UI: `apps/namlah_app/lib/screens/trip_route_screen.dart`
> Status: Statis/simulasi
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `TripRouteScreen` |
| File | `apps/namlah_app/lib/screens/trip_route_screen.dart` |
| Menu induk | `Peta Trip` (render rute); dipakai lintas Ojek, Paket, Aktivitas, dan Beranda |
| Dipanggil dari | `trip_history_screen.dart:236` (`fromHistory`); `paket_screen.dart:387` (`fromJob`); `aktivitas_screen.dart:1285` (konstruktur langsung); `beranda_screen.dart:153` (`fromHistory` dari `resolveTripShare`); `services/trip_link.dart:99` (`fromHistory` dari deep link) |
| Argumen routed | `title`, `pickupName`, `dropoffName`, `pickup`/`dropoff` (`LatLng?`), `distanceMeters`, `durationSeconds`, `fare`, `paymentMethod`, `stageName`, `taskId` (`:16-29`); factory `fromJob` (`:31-43`) dan `fromHistory` (`:45-57`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** `ColoredBox` + `AppHeroBanner` dengan judul tetap "Perjalanan Ojek" dan tombol kembali (`:153-161`); `NamlahMapView` dengan `MarkerLayer` hijau untuk jemput, merah untuk tujuan, serta `PolylineLayer` bila geometri rute lebih dari satu titik (`:137-145,169-177`). Overlay spinner saat hitung rute (`:179-180`) dan banner error (`:181-195`). Kartu bawah menampilkan chip jarak, durasi, pembayaran, dua label titik, tarif `rupiah`, stage, dan tombol `Bagikan trip` (`:199-257`).
- **Aksi pengguna:** tombol kembali → `maybePop()`; `Bagikan trip` → `copyTripLink(context, taskId)` (`:246-255`); peta otomatis `fitCamera` ke bounds pickup/dropoff setelah rute dimuat (`:119-125`). Tidak ada tombol panggil, navigasi eksternal, atau ubah status di layar ini.
- **Empty/error state:** tanpa koordinat, `_error` = "Trip ini belum memiliki koordinat jemput/tujuan (dibuat sebelum fitur peta)." dan spinner dimatikan (`:101-108`, ditampilkan di `:181-195`). Bila rute kosong, polyline tidak digambar dan chip memakai `distanceMeters`/`durationSeconds` dari argumen (`:143-150`). Gagal `fitCamera` diabaikan (`:125`); kegagalan OSRM ditangani klien dengan fallback garis lurus.

## 3. Alur data

```text
Pemanggil (TripHistory / DriverJob / KanbanTask / deep link)
  → TripRouteScreen.fromHistory / fromJob / konstruktur langsung
  → argumen pickup, dropoff, jarak, durasi, tarif, stage
  → TANPA ROUTE /api/... untuk memuat layar (render dari argumen)

_TripRouteScreenState._loadRoute
  → ApiClient.computeOjekRoute(pickup, dropoff)
  → TANPA ROUTE /api/... (OSRM eksternal: https://router.project-osrm.org/route/v1/driving/...)
  → tanpa controller Odoo
  → OjekRoute (distanceMeters, durationSeconds, geometry) → PolylineLayer + chip

Fallback bila OSRM gagal
  → Distance().as(LengthUnit.Meter, ...) + estimasi 22 km/jam
  → TANPA ROUTE /api/... (garis lurus [origin, destination])
  → tanpa controller/model Odoo

_TripRouteScreenState (tombol Bagikan trip)
  → copyTripLink(context, taskId) → ApiClient.shareTrip(taskId)
  → POST /api/transport/share
  → NamlahTransportShare.transport_share (transport_share.py:141)
  → project.task + make_share
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/trip_route_screen.dart:15-126,130-281` | Render peta dan kartu bawah dari argumen |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:194-210,269-287`; `apps/namlah_app/lib/services/trip_share.dart:9-20` | `computeOjekRoute` (OSRM) dan `shareTrip` (saat bagikan) |
| Route | `TANPA ROUTE /api/...` untuk render/OSRM; `POST /api/transport/share` hanya untuk tombol Bagikan | URL OSRM bukan entri inventaris `/api/...` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/transport_share.py:141` | Tidak ada controller Odoo untuk perhitungan rute |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `title` | argumen pemanggil (`:18`) | ya di signature | Disimpan tetapi tidak dipakai `build()`; hero tetap "Perjalanan Ojek" (`:159`) |
| `pickupName`, `dropoffName` | argumen / factory | ya | Fallback teks "Titik jemput" dan "Tujuan" (`:224,233`) |
| `pickup`, `dropoff` | `LatLng?` dari `DriverJob`/`TripHistory`/`KanbanTask` | tidak | Bila null, layar menampilkan error koordinat (`:101-108`) |
| `distanceMeters`, `durationSeconds` | argumen, awal `0` (`:23-24`) | tidak | Dipakai bila `computeOjekRoute` tidak menghasilkan rute (`:147-150`) |
| `fare`, `paymentMethod` | argumen, awal `0` dan `cod` (`:25-26`) | tidak | `cod` ditampilkan sebagai "COD (Tunai)" (`:151`) |
| `stageName`, `taskId` | argumen (`:27-28`) | tidak | `taskId` menentukan tampilan tombol `Bagikan trip` (`:246-255`) |
| `_route`, `_loading`, `_error`, `_banner`, `_mapController` | state lokal (`:76-80`) | ya | Menyimpan hasil OSRM, spinner, pesan, dan kontrol peta |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/trip_route_screen.dart:15-281`; pemanggil `trip_history_screen.dart:236`, `paket_screen.dart:387`, `aktivitas_screen.dart:1285`, `beranda_screen.dart:153`, `services/trip_link.dart:99` |
| Route backend | `TANPA ROUTE /api/...` untuk render dan OSRM; `POST /api/transport/share` di `transport_share.py:141` hanya untuk bagikan |
| Smoke test | `belum ada` untuk OSRM dan tombol Bagikan; `GET /api/transport/history` OK pada 2026-11-27 tetapi bukan route layar ini |

## 6. Gap & referensi

- Gap/risiko: seluruh detail trip berasal dari argumen — tidak ada `fetchTrip` khusus layar ini, selaras dengan catatan `MENU-MATRIX.md:18`. Rute dihitung ulang dari OSRM publik setiap dibuka dan jatuh ke garis lurus bercepatan 22 km/jam bila gagal (`discuss_keranjang_transport.dart:205-209`); URL OSRM tidak ada di `scripts/api_route_inventory.json` karena bukan route Odoo. Argumen `title` tidak dipakai, sehingga konteks trip kurir/Aktivitas hilang di hero. `TripReceipt` menyimpan `routePoints` dari Odoo, tetapi layar ini tidak memakainya. Tombol `Bagikan trip` satu-satunya aksi yang menyentuh API Odoo; render peta tetap bekerja tanpa sesi Odoo selama argumen lengkap.
- Referensi: [`../menus/peta-trip.md`](../menus/peta-trip.md), [`../menus/ojek.md`](../menus/ojek.md), [`trip-history-screen.md`](trip-history-screen.md), [`trip-receipt-screen.md`](trip-receipt-screen.md), [`../MENU-MATRIX.md`](../MENU-MATRIX.md).
