# `Ojek` — Arsitektur & Review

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
| Label launcher | `Ojek` |
| Kategori | `Niaga` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/ojek_screen.dart` |
| Layar turunan | `book_trip_screen.dart` (cari tempat, hitung rute, pesan trip), `call_screen.dart`, `trip_history_screen.dart`, `trip_receipt_screen.dart`, `task_map_screen.dart` (`TaskMapView` disisipkan di `ojek_screen.dart:935-943`) |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → GPS perangkat diminta → driver online `role=ojek` tampil di peta → pilih driver → isi pickup/dropoff → cari alamat via Nominatim → rute dihitung via OSRM → tarif disetujui → `bookTrip` membuat task di Odoo → histori/struk bisa dibuka.
- **Empty state:** Tidak ada driver online → `EmptyState` pada peta; riwayat kosong bila belum ada trip.
- **Error state:** Izin GPS ditolak → koordinat sendiri tidak tersedia, driver tetap bisa dilihat; Nominatim/OSRM gagal → daftar tempat kosong/rute fallback garis lurus; `401/403` bila sesi/role tidak valid.
- **Batas kewenangan:** Semua role melihat menu, tetapi profil kendaraan/GPS aktif hanya bermakna untuk akun driver (`fetchTransportProfile`, `saveTransportProfile`). Tarif dapat diisi manual oleh pemesan; denda/approval tidak diatur di sini.

## 3. Arsitektur (alur data)

```text
UI widget (OjekScreen)
  → ApiClient.fetchOnlineTransport(role: 'ojek')
  → GET /api/transport/online?role=ojek
  → transport_app.py (NamlahTransportApi)
  → res.partner / profil driver online

UI widget (OjekScreen → GPS)
  → Geolocator.getCurrentPosition
  → ApiClient.toggleTransportGps
  → POST /api/transport/gps
  → transport_app.py
  → koordinat driver di koloni

UI widget (BookTripScreen)
  → ApiClient.searchOjekPlace
  → GET https://nominatim.openstreetmap.org/search
  → Nominatim (OpenStreetMap)
  → daftar OjekPlace

UI widget (BookTripScreen)
  → ApiClient.computeOjekRoute
  → GET https://router.project-osrm.org/route/v1/driving/...
  → OSRM public
  → jarak, durasi, polyline; fallback garis lurus 22 km/jam

UI widget (BookTripScreen → Pesan)
  → ApiClient.bookTrip
  → POST /api/transport/book
  → transport_app.py
  → project.task (jobKind='ojek')

UI widget (OjekScreen → Profil/Riwayat)
  → ApiClient.fetchTransportProfile / saveTransportProfile / fetchTripHistory
  → GET/POST /api/transport/profile · GET /api/transport/history
  → transport_app.py
  → res.partner + project.task

UI widget (TaskMapView di OjekScreen)
  → ApiClient.fetchTaskMap
  → GET /api/transport/map
  → task_map.py
  → project.task (visible_task_domain)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `ojek_screen.dart:209,228-255,270-273,588,620,695,935-943`; `book_trip_screen.dart:106,188,226` | peta, GPS, profil, histori, booking |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:138-253,257-359` | profil, GPS, booking, riwayat, peta, rating |
| Route | `GET /api/transport/online`, `POST /api/transport/gps`, `POST /api/transport/book`, `GET/POST /api/transport/profile`, `GET /api/transport/history`, `GET /api/transport/map` | `peran=['member']`, `scope=['koloni']` |
| Controller | `transport_app.py:133,143,171,198,243,351`; `task_map.py:16` | guard deny-by-default |
| Model | `res.partner`, `project.task` | profil driver & task trip |
| Eksternal | Nominatim `https://nominatim.openstreetmap.org/search`, OSRM `https://router.project-osrm.org/route/v1/driving/...` | `discuss_keranjang_transport.dart:183,199` |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/transport/online` | `role=ojek` | `drivers[]` | `401/403`; daftar kosong bila tidak ada driver aktif |
| `POST /api/transport/gps` | `active`, `latitude`, `longitude` | `ok: true` | `403`; koordinat wajib saat aktif |
| `GET/POST /api/transport/profile` | field kendaraan/telepon | `profile` / `ok` | `401/403/400` |
| `POST /api/transport/book` | `pickup`, `dropoff`, `fare`, `jobKind`, koordinat, `routePoints` | `taskId`, detail trip | `401/403/400` |
| `GET /api/transport/history` | tanpa parameter | `jobs[]` | `401/403` |
| `GET /api/transport/map` | `kind`, `stage`, `taskId`, `activeOnly` | `tasks[]`, `busLastId` | `401/403`; akun tanpa koloni ditolak |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: partner driver dengan profil kendaraan, izin lokasi perangkat, serta task/project trip di koloni aktif.
- Parameter `ir.config_parameter`: tidak ada yang perlu disetel khusus untuk pencarian alamat/ rute publik.
- Layanan eksternal: Nominatim & OSRM publik dengan `User-Agent` tetap (`discuss_keranjang_transport.dart:185,201`). Tidak ada API key yang disimpan di klien.
- Mutasi API wajib membawa header `X-Namlah-Client` (`_decorators.py:95`).

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `ojek_screen.dart:209,228-255,270-273,588,620,695,935-943`; `book_trip_screen.dart:106,188,226` |
| Klien | `discuss_keranjang_transport.dart:138-253,257-359` |
| Route backend | `transport_app.py:133,143,171,198,243,351`; `task_map.py:16` |
| Commit terakhir terkait | `39ce073` |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: tidak ada route yang hilang untuk alur utama; perilaku bergantung role driver, izin GPS, dan ketersediaan layanan publik eksternal.
- Risiko: Nominatim/OSRM dapat membatasi permintaan; fallback OSRM hanya garis lurus. Tarif diisi manual sehingga perlu kesepakatan pemesan-driver. `TaskMapView` tetap memerlukan sesi/koloni.
- Perlu keputusan owner: kebijakan tarif, batas penggunaan Nominatim/OSRM, dan apakah driver wajib mengisi profil kendaraan sebelum tampil online.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua role` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (cari alamat, hitung rute, pesan trip).
- [ ] Origin/role jahat ditolak (`403`).
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../peta-trip.md`](peta-trip.md)
- [`../API-BASE-URL.md`](../API-BASE-URL.md)
- `namlah-odoo-addons/README.md`
