# `BookTripScreen` — Doc Layar

> Menu induk: [`../menus/ojek.md`](../menus/ojek.md)
> File UI: `apps/namlah_app/lib/screens/book_trip_screen.dart`
> Status: `API lengkap, belum diuji live`
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `BookTripScreen` |
| File | `apps/namlah_app/lib/screens/book_trip_screen.dart` |
| Menu induk | Ojek |
| Dipanggil dari | `ojek_screen.dart:270-273` (pilih driver online dari tab “Cari Ojek”) |
| Argumen routed | `driver: OnlineDriver?` (`book_trip_screen.dart:20-24`); `null` bila tanpa driver tertentu |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppHeroBanner` (judul “Pesan Ojek” atau “Ojek · <nama driver>”), `NamlahMapView` dengan marker jemput/tujuan dan polyline rute, petunjuk tap peta, dua kolom pencarian alamat dengan debounce 450 ms, tombol “Pakai lokasi saya” (GPS), kartu jarak/estimasi, field ongkos, `SegmentedButton` pembayaran `cod`/`ewallet`, catatan, dan tombol “Pesan Sekarang” (`book_trip_screen.dart:255-429`).
- **Aksi pengguna:** mengetik alamat → pilih hasil; tap peta bergantian mengisi jemput/tujuan; tombol GPS; mengubah ongkos; memilih pembayaran; mengirim pesanan; kembali lewat banner.
- **Empty/error state:** daftar tempat kosong bila query < 3 karakter atau Nominatim gagal; rute fallback garis lurus bila OSRM gagal (`discuss_keranjang_transport.dart:194-210`); SnackBar bila izin GPS ditolak, titik belum dipilih, ongkos invalid, atau booking gagal; tombol submit dinonaktifkan saat mengirim (`book_trip_screen.dart:152-166,215-251,412-417`).

## 3. Alur data

```text
BookTripScreen._runSearch (book_trip_screen.dart:84-117)
  → ApiClient.searchOjekPlace (discuss_keranjang_transport.dart:178-192)
  → GET https://nominatim.openstreetmap.org/search   [eksternal, bukan /api/Odoo]
  → OjekPlace[]

BookTripScreen._recalcRoute (book_trip_screen.dart:183-204)
  → ApiClient.computeOjekRoute (discuss_keranjang_transport.dart:196-210)
  → GET https://router.project-osrm.org/route/v1/driving/...   [eksternal]
  → OjekRoute (jarak, durasi, geometry) → ongkos rekomendasi

BookTripScreen._submit (book_trip_screen.dart:215-251)
  → ApiClient.bookTrip (discuss_keranjang_transport.dart:213-254)
  → POST /api/transport/book
  → NamlahTransportApi.transport_book (transport_app.py:243-292)
  → project.project + project.task (jobKind 'ojek')
  → BookTripResult → Navigator.pop(result)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/book_trip_screen.dart:106,188,226` | pencarian, rute, booking |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:178-254` | Nominatim & OSRM publik; `bookTrip` membungkus `DioException` jadi `BookTripResult` |
| Route | `POST /api/transport/book` | `peran=['member'], scope=['koloni']`, `@require_api_session()` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/transport_app.py:243-292` | validasi pickup/dropoff/fare; `paymentMethod` dibatasi `cod`/`ewallet` (`:264-266`) |
| Model | `project.project`, `project.task`, `project.task.type` (`transport_app.py:288-292`) | project `driver_jobs` pada koloni aktif |
| Eksternal | Nominatim + OSRM public (`discuss_keranjang_transport.dart:183,199`) | `User-Agent` tetap; tanpa API key |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `pickup`, `dropoff` | kolom pencarian/tap peta | ya | dikirim sebagai `displayName` teks |
| `originLat/Lng`, `destLat/Lng` | `OjekPlace.latLng` | ya dikirim, opsional di kontrak | dipakai controller untuk koordinat task |
| `fare` | `_fareCtrl`, awal `10000` | ya | rekomendasi diisi otomatis bila `_fareDirty == false` |
| `distanceMeters`, `durationSeconds`, `routePoints` | `_route` (`OjekRoute`) | tidak | polyline dikirim ke Odoo untuk pemantauan |
| `notes` | `_noteCtrl` | tidak | maks 200 karakter di UI |
| `driverPartnerId` | `widget.driver?.partnerId ?? 0` | tidak | hanya dikirim bila `> 0` (`discuss_keranjang_transport.dart:236`) |
| `paymentMethod` | `_payment` (`cod`/`ewallet`) | ya | default `cod` |
| `_submitting`, `_loadingRoute`, `_fareDirty` | state lokal | ya | mengontrol spinner dan replace ongkos |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/book_trip_screen.dart:20-24,84-117,183-251,395-417` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:178-254` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/transport_app.py:243`; `scripts/api_route_inventory.json` → `POST /api/transport/book` ada |
| Smoke test | `belum ada` untuk `POST /api/transport/book`; smoke 2026-11-27 hanya `GET /api/transport/profile` dan `/history` (`Docs/MENU-SMOKE-2026-11-27.md:64-65`), tidak dipakai layar ini |

## 6. Gap & referensi

- Gap/risiko: write booking belum diuji live; jangan klaim trip berhasil dibuat. Ongkos dapat diubah manual sehingga perlu kesepakatan pemesan–driver. Nominatim/OSRM publik dapat membatasi permintaan; fallback OSRM hanya garis lurus. Teks UI menyebut “Pembayaran digital (Xendit/QRIS) menyusul” (`book_trip_screen.dart:404-408`), sementara controller hanya menerima `cod`/`ewallet` (`transport_app.py:264-266`) — pembayaran digital trip `perlu verifikasi`.
- Referensi: [`../menus/ojek.md`](../menus/ojek.md), [`../menus/peta-trip.md`](../menus/peta-trip.md), [`call-screen.md`](call-screen.md), `packages/namlah_shared/lib/src/namlah_api_parts/api_contract.dart:678-695`.
