# Migrasi `Transportasi` & `Tiket Kereta` ke Odoo — Desain Arsitektur

> Status: desain; menunggu beberapa keputusan owner lanjutan.
> Tanggal: 2026-11-27.
> Dokumen ini tidak mengubah kode, tidak menambah route, tidak commit/push, dan tidak memuat kredensial.

## 1. Keputusan & ruang lingkup

### 1.1 Keputusan owner

Pada 2026-11-27 owner memutuskan menu **Transportasi** dan **Tiket Kereta** keluar dari mode simulasi lokal dan memakai Odoo sebagai sumber data/respon API. Kondisi sebelumnya tercatat eksplisit sebagai `Statis/simulasi` pada `Docs/menus/transportasi.md:3` dan `Docs/menus/tiket-kereta.md:3`.

Keputusan ini **bukan** keputusan untuk menjual atau memesan tiket KAI nyata. Menu Tiket Kereta saat ini hanya informasi jadwal + estimasi harga dan mengarahkan pengguna ke Access by KAI (`Docs/menus/tiket-kereta.md:33-36`; `apps/namlah_app/lib/screens/tiket_kereta_screen.dart:444`). Transaksi tiket masih disebut sebagai fitur baru yang memerlukan kontrak terpisah (`Docs/menus/tiket-kereta.md:88`).

### 1.2 Ruang lingkup Fase 1 — read + seed

- Sumber kebenaran untuk daftar rute, tarif referensi, stasiun, kereta, jadwal, dan hasil pencarian berpindah ke model `x_namlah.*` di Odoo.
- Data existing di-bundle tetap dipakai **hanya sebagai bahan seed** dan, setelah rilis, sebagai cache fallback bertanda waktu — bukan sebagai sumber kebenaran.
- UI membaca lewat `NamlahApi`/`ApiClient`; tidak ada pemesanan, pembayaran, penerbitan tiket, atau tulisan ke Odoo dari dua menu ini.

### 1.3 Ruang lingkup Fase 2 — write/pemesanan (belum aktif)

- Endpoint tulis, model booking, status, pembatalan, dan integrasi eksternal baru didesain/diaktifkan setelah owner memutuskan model transaksi, mitra/integrasi, pembayaran, refund, dan kebijakan data.
- Selama keputusan itu belum ada, UI **tidak boleh** menampilkan ajakan “pesan tiket”, “bayar”, atau klaim kursi tersedia.

### 1.4 Yang tetap di luar Odoo/eksternal

| Komponen | Keputusan sementara | Bukti |
| --- | --- | --- |
| Tile peta & Leaflet | Tetap memakai OpenStreetMap/Leaflet; Odoo hanya menyediakan data referensi, bukan tile. | `namlah-odoo-addons/namlah_angkot/views/angkot.xml:34,90-91` |
| Geokoding & rute on-demand | Nominatim/OSRM tetap dipakai layar ojek/kurir; bukan digantikan API migrasi ini. | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:176-209` |
| Rujukan pembelian tiket | Teks “cek Access by KAI / kai.id” tetap tampil. | `apps/namlah_app/lib/screens/tiket_kereta_screen.dart:444`; `Docs/KAI-RESEARCH.md:95,132` |
| Atribusi data | OSM ODbL, Wikimedia ODbL, dan foto CC BY-SA tetap wajib tampil. | `namlah-odoo-addons/namlah_angkot/views/angkot.xml:34`; `apps/namlah_app/lib/screens/transportasi_screen.dart:215` |

## 2. Kondisi saat ini (audit statis)

| Aspek | Transportasi | Tiket Kereta |
| --- | --- | --- |
| UI | `TransportasiScreen` menyimpan `_filter`/`_visible` dan memilih dari `kAngkotRoutes` (`apps/namlah_app/lib/screens/transportasi_screen.dart:20-36`). Detail rute menghitung jarak/durasi/tarif lalu membuka `MapScreen` (`:159-215`). | `TiketKeretaScreen` menyimpan `_timetable`, `_from`, `_to`, `_start`, `_sort`, `_results`, `_searching` (`apps/namlah_app/lib/screens/tiket_kereta_screen.dart:31-39`). `_load()` memakai `KaiTimetable.load()`, `_search()` memakai `searchKaiJourneys(...)` (`:47-77`). |
| Data | `kAngkotRoutes` adalah konstanta Dart dari Wikimedia/ODbL-1.0 dan ditandai “jangan edit manual” (`packages/namlah_shared/lib/src/transport_routes.dart:3-4,14`). Estimasi jarak, durasi 20/40 km/jam, dan tarif referensi ada di `:76-101`. | `KaiTimetable.load()` membaca `assets/data/kai_stations.json` + `kai_trains.json` lewat `rootBundle` (`apps/namlah_app/lib/kai/kai_timetable.dart:40-60`). Estimasi tarif dan pencarian maksimal 2 transit ada di `apps/namlah_app/lib/kai/kai_route.dart:31-43,86-95`. |
| Klien | Tidak ada pemanggilan `ApiClient`; dokumen menu mencatat 0 method klien (`Docs/menus/transportasi.md:52`). | Tidak ada pemanggilan `ApiClient`; dokumen menu mencatat 0 method klien (`Docs/menus/tiket-kereta.md:53`). |
| Backend | Tidak ada route khusus daftar rute/tarif angkot. Yang ada adalah API ojek/kurir/trip: `/api/transport/profile` (`namlah-odoo-addons/namlah_api/controllers/transport_app.py:133,143`), `/api/transport/online` (`:171`), `/api/transport/gps` (`:198`), `/api/transport/book` (`:243`), `/api/transport/history` (`:351`), `/api/transport/rate` (`:424`), `/api/transport/share` dan `/api/transport/share/resolve` (`namlah-odoo-addons/namlah_api/controllers/transport_share.py:141,164`), `/api/transport/map` (`task_map.py:16`), serta `/api/transport/service` (`misc.py:384`). | Tidak ditemukan route `/api/...` untuk tiket, kereta, rail, atau KAI pada inventory; yang tercantum di segmen transport hanya entri di `scripts/api_route_inventory.json:1510-1607` (**perlu verifikasi** ulang setelah implementasi). |
| Model Odoo | Belum ada model rute angkot/rail khusus. Field transport yang ada menempel di `project.task`: `x_namlah_job_kind`, `x_namlah_fare`, pickup/dropoff, koordinat, jarak, durasi, rating (`namlah-odoo-addons/namlah_project/models/project_task.py:74-90`). Modul `namlah_angkot` hanya mendaftarkan view + CSS (`namlah-odoo-addons/namlah_angkot/__manifest__.py:17-25`); tidak ada folder `models/` dalam daftar berkas addon (**perlu verifikasi** saat implementasi). | Sama: tidak ada model stasiun/kereta/jadwal/tiket (**perlu verifikasi**). |

Alur saat ini:

```text
TransportasiScreen / TiketKeretaScreen
  → kAngkotRoutes / KaiTimetable.load()
  → rootBundle + estimator Dart
  → daftar rute / hasil pencarian di layar
  → TIDAK ADA ApiClient / TIDAK ADA route Odoo / TIDAK ADA pemesanan
```

Bukti alur: `Docs/menus/transportasi.md:40-47` dan `Docs/menus/tiket-kereta.md:40-48`.

### 2.1 Guard yang sudah berlaku

- `@namlah_route` mewajibkan `peran` dan `scope`, menolak `cors='*'`, dan mewajibkan `justification` bila `scope='public'` (`namlah-odoo-addons/namlah_api/controllers/_decorators.py:102-133`).
- Pemeriksaan Origin/Referer untuk mutasi bersifat fail-closed (`_decorators.py:85-99`).
- ACL bersifat OR (memberikan akses), bukan pembatas; pembatasan company/koloni harus server-side (`Docs/API-SESSION-TENANT.md:53-60`; `namlah_api/controllers/helpers.py:177-204`).
- Inventory baseline saat ini `252` route (`scripts/api_route_inventory.json:4`). Guard mendukung `--write-inventory` dan `--check-inventory` (`scripts/check_deny_by_default.py:291-321`), dengan perintah CI `--enforce --check-inventory` (`Docs/API-SESSION-TENANT.md:97-104`).

## 3. Model Odoo yang diusulkan (`x_namlah.*`)

### 3.1 Kepemilikan modul

Rekomendasi: buat addon baru **`namlah_transport`** untuk model + controller + ACL, dan biarkan `namlah_angkot` tetap sebagai halaman website/statik. Dasar: manifest `namlah_angkot` hanya memuat `views/angkot.xml` dan CSS (`namlah-odoo-addons/namlah_angkot/__manifest__.py:17-25`). Keputusan owner masih diperlukan (**perlu verifikasi**): modul baru versus memperluas `namlah_angkot`.

### 3.2 Definisi model

> ADR-002 §11.1 (30 Nov 2026): `company_id` pada tabel di bawah adalah field
> company pembukuan tunggal / transitional (§7.5, sunset 2026-12-31), **bukan**
> discriminator koloni; scope koloni aktif = `hr.department` +
> `x_namlah_koloni_code` + membership `active`.

| Model | Field utama | Constraint / catatan | Sumber data lama |
| --- | --- | --- | --- |
| `x_namlah.transport.route` | `x_code`, `x_relation`, `x_mode` (`angkot`/`akdp`/`rail`), `x_color`, `x_lines_json`, `x_distance_km_cache`, `x_duration_min_cache`, `x_source`, `x_license`, `x_source_url`, `x_active`, `x_effective_from`, `x_effective_to`, `company_id`, `x_koloni_code` | Unik `(x_source, x_code, x_mode)`. `x_lines_json` wajib array koordinat valid. `x_license` wajib diisi untuk jejak atribusi. Polyline jangan dikirim di endpoint list; kirim di endpoint detail. | `packages/namlah_shared/lib/src/transport_routes.dart:3-4,14,76-101`; rel OSM di `namlah_angkot/views/angkot.xml:34,67`. |
| `x_namlah.transport.fare.rule` | `x_route_id`, `x_kind`, `x_base`, `x_per_km`, `x_min`, `x_max`, `x_currency`, `x_estimate_only` (default benar), `x_source`, `x_effective_from`, `x_effective_to`, `company_id`, `x_koloni_code` | Selalu kembalikan label `ESTIMASI`. Jangan simpan angka sebagai “tarif resmi”. | Estimasi angkot/damri di `transport_routes.dart:90-101`; estimasi KA di `apps/namlah_app/lib/kai/kai_route.dart:31-43`; kebijakan label di `Docs/KAI-RESEARCH.md:95,132`. |
| `x_namlah.rail.station` | `x_code`, `x_name`, `x_lat`, `x_lng`, `x_source`, `x_active`, `company_id`, `x_koloni_code` | Unik `(x_source, x_code)`. Dipakai dropdown asal/tujuan. | `apps/namlah_app/lib/kai/kai_timetable.dart:11-16,40-48`; `Docs/KAI-RESEARCH.md:208-210`. |
| `x_namlah.rail.train` | `x_code`, `x_name`, `x_from_station_id`, `x_to_station_id`, `x_class`, `x_source`, `x_active`, `company_id`, `x_koloni_code` | Unik `(x_source, x_code)`. `x_class` mengikuti klasifikasi yang sudah ada: commuter/bandara/ekonomi/eksekutif (`kai_route.dart:25-29`). | `apps/namlah_app/lib/kai/kai_timetable.dart:19-31,49-57`. |
| `x_namlah.rail.stop` | `x_train_id`, `x_sequence`, `x_station_id`, `x_arrival_ms`, `x_departure_ms`, `x_day_offset`, `x_source` | Unik `(x_train_id, x_sequence)`. `*_ms` adalah ms sejak 00:00 dan tetap monoton saat lewat tengah malam. | `apps/namlah_app/lib/kai/kai_timetable.dart:25-27,52-55`; `apps/namlah_app/lib/kai/kai_route.dart:86-95`. |
| `x_namlah.rail.booking` (**Fase 2 saja**) | `x_partner_id`, `x_journey_snapshot_json`, `x_fare_snapshot`, `x_state`, `x_idempotency_key`, `x_external_reference`, `x_source`, `company_id`, `x_koloni_code` | Tidak dibuat/dipakai sebelum keputusan owner. Jangan menyimpan kredensial mitra di field biasa. | Kebutuhan transaksi tercatat sebagai fitur baru di `Docs/menus/tiket-kereta.md:88`. |

Trip on-demand (ojek/kurir) **tidak** dibuat model baru; terus pakai field `project.task` yang sudah ada (`namlah_project/models/project_task.py:74-90`).

### 3.3 ACL dan scope

- Pola ACL: portal `r` pada katalog/stasiun/kereta/stop/fare; ratu `cru`; admin `crud`, mengikuti pola `ir.access.csv:2-30`.
- Untuk `x_namlah.rail.booking`, member hanya `c` + `r` atas datanya sendiri; ratu/admin sesuai kebijakan koloni.
- **Jangan** menganggap ACL sebagai pembatas. Endpoint wajib membangun domain dengan helper scope: actor tanpa koloni dan bukan admin mendapat domain mustahil; koloni lain ditolak (`namlah_api/controllers/helpers.py:177-204`; `Docs/API-SESSION-TENANT.md:53-60`).
- Data referensi bersifat global tetapi akses API tetap memakai `peran=['member'], scope=['koloni']` agar actor harus memiliki koloni aktif. Sesuai ADR-002 §11.1, "koloni aktif" = `hr.department` + `x_namlah_koloni_code` + membership `active`; `company_id`/`company_ids` hanya transitional (§7.5, sunset 2026-12-31), bukan pembeda koloni — jangan menambah company per koloni.

## 4. Kontrak API baru & alur target

### 4.1 Aturan wajib

Setiap route `/api/...` baru harus memakai `@namlah_route(..., peran=[...], scope=[...])`, tanpa `cors='*'` (`namlah-odoo-addons/namlah_api/controllers/_decorators.py:110-129`). `scope='public'` tidak dipakai di desain ini; bila nanti diperlukan, harus ada `justification` (`_decorators.py:130-133`). Setelah controller ditambahkan, inventory **harus diregenerasi** dengan `--write-inventory` lalu diverifikasi dengan `--enforce --check-inventory` (`scripts/check_deny_by_default.py:291-321`; `Docs/API-SESSION-TENANT.md:97-104`).

### 4.2 Diagram alur teks

```text
Widget TransportasiScreen / TiketKeretaScreen
  → NamlahApi / ApiClient (method baru di namlah_shared/namlah_api_parts)
  → Dio GET /api/transport/routes | /api/rail/journeys/search
  → @namlah_route(peran=['member'], scope=['koloni']) → guard deny-by-default
  → Controller NamlahTransportCatalog / NamlahRailTimetable
  → Model x_namlah.transport.* / x_namlah.rail.*
  → Eksternal (opsional): tile OSM/Leaflet, OSRM/Nominatim, teks Access by KAI
```

Guard dan helper yang dipakai bersama: `namlah_api/controllers/_decorators.py:102-136`, `namlah_api/controllers/helpers.py:177-204`. Konvensi `ok`/`error` mengikuti klien existing (`packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:139-142,247-250,258-265`).

### 4.3 Endpoint Fase 1 (read-only)

| Method & path | Query | `peran` / `scope` | Respons sukses | Gagal umum |
| --- | --- | --- | --- | --- |
| `GET /api/transport/routes` | `mode=angkot\|akdp\|rail`, `q` opsional | `['member']` / `['koloni']` | `routes[]` berisi `{id, code, relation, mode, color, distanceKm, durationMin, fareEstimate, source, license}` tanpa polyline penuh. | `403` tanpa koloni; `400` `mode` invalid; `500` DB gagal. |
| `GET /api/transport/routes/<int:route_id>` | — | `['member']` / `['koloni']` | `{route: {...}, lines: [[lat,lng], ...], attribution: {...}}`. | `404` bila di luar domain actor. |
| `GET /api/rail/stations` | `q`, `limit` opsional | `['member']` / `['koloni']` | `stations[]` berisi `{code, name, lat, lng}`. | `403` tanpa koloni; `400` query terlalu pendek. |
| `GET /api/rail/journeys/search` | `from`, `to`, `startMs`, `maxTransfers=2`, `maxResults=16` | `['member']` / `['koloni']` | `journeys[]` berisi `legs[]`, `totalFareEstimate`, `departMs`, `arriveMs`, `durationMs`, `transfers`, `disclaimer='ESTIMASI'`. | `400` stasiun invalid; `200` dengan `journeys: []` bila tidak ada kombinasi. |
| `GET /api/transport/reference/sources` | — | `['member']` / `['koloni']` | `sources[]` berisi `label`, `license`, `url`, `effectiveFrom`, `effectiveTo` untuk footer atribusi UI. | `403` tanpa koloni. |

Parameter dan bentuk hasil mengikuti perilaku lama: filter kota/AKDP (`apps/namlah_app/lib/screens/transportasi_screen.dart:28-36`), `startMs`/`maxTransfers`/`maxResults` (`apps/namlah_app/lib/screens/tiket_kereta_screen.dart:60-76`), dan batas DFS 48 jam + maksimal transit (`apps/namlah_app/lib/kai/kai_route.dart:86-95`). Semua kalkulasi tarif di server tetap diberi label estimasi (`Docs/KAI-RESEARCH.md:95,132`).

### 4.4 Endpoint Fase 2 — hanya setelah persetujuan owner

| Method & path | Tujuan | Status |
| --- | --- | --- |
| `POST /api/rail/bookings` | Membuat booking dari snapshot jadwal + snapshot tarif; butuh `idempotencyKey`. | **Tidak aktif di Fase 1.** Aktif hanya jika owner menyetujui transaksi/integrasi (`Docs/menus/tiket-kereta.md:88`). |
| `GET /api/rail/bookings/<int:booking_id>` | Melihat status booking milik actor. | **Tidak aktif di Fase 1.** |
| `POST /api/rail/bookings/<int:booking_id>/cancel` | Pembatalan dengan aturan refund yang disetujui. | **Tidak aktif di Fase 1.** |

## 5. Perubahan klien/UI

1. **Kontrak klien.** Tambahkan method ke `NamlahApiContract` (`packages/namlah_shared/lib/src/namlah_api_parts/api_contract.dart:5-59`), misalnya `fetchTransportRoutes`, `fetchTransportRoute`, `fetchRailStations`, `searchRailJourneys`. Pola implementasi mengikuti method transport existing: `fetchTransportProfile` (`:137-143`), `fetchTripHistory` (`:256-265`), dan `fetchTaskMap` (`:325-337`) dalam `discuss_keranjang_transport.dart`.
2. **`TransportasiScreen`.** Hentikan import langsung `kAngkotRoutes`/estimator Dart (`apps/namlah_app/lib/screens/transportasi_screen.dart:3-4`); panggil API di `initState`, isi `_filter`/`_visible` dari respons, dan render detail dari endpoint detail. Tombol `MapScreen` tetap (`:205-213`). Atribusi diambil dari `sources[]` agar tidak hardcode (`:215`).
3. **`TiketKeretaScreen`.** Pertahankan state `_timetable`, `_from`, `_to`, `_start`, `_sort`, `_results`, `_searching` (`apps/namlah_app/lib/screens/tiket_kereta_screen.dart:31-39`), tetapi `_load()` memanggil `fetchRailStations` + `searchRailJourneys` dan `_search()` mengirim `startMs`/`maxTransfers` ke server (`:47-77`). Sortir tetap didukung (`:80-84`). Disclaimer estimasi dan rujukan Access by KAI wajib tetap (`:405,444`).
4. **Fallback.** Jika API gagal, tampilkan cache terakhir yang berhasil dengan penanda “data tersimpan — bukan data terbaru” dan timestamp. Jika cache tidak ada, tampilkan error/empty state. Jangan diam-diam menghitung ulang dari konstanta lama seolah data live; kondisi empty/error lama memang belum ada (`Docs/menus/transportasi.md:34-35`; `Docs/menus/tiket-kereta.md:34-35`).
5. **Eksternal tak berubah.** Tile Leaflet/OSM tetap (`namlah_angkot/views/angkot.xml:90-91`); Nominatim/OSRM untuk ojek/kurir tetap memakai fallback garis lurus bila gagal (`discuss_keranjang_transport.dart:176-209`). Migrasi ini tidak mengganti perilaku tersebut.
6. **Tidak ada CTA transaksi di Fase 1.** Tidak ada tombol pesan/bayar/kursi kosong; teks tetap mengarahkan ke Access by KAI (`apps/namlah_app/lib/screens/tiket_kereta_screen.dart:444`).

## 6. Migrasi & seed data

| Sumber lama | Target | Transformasi & jejak |
| --- | --- | --- |
| `packages/namlah_shared/lib/src/transport_routes.dart:3-4,14` + estimator `:76-101` | `x_namlah.transport.route`, `x_namlah.transport.fare.rule` | Natural key `(source, code, mode)`. Simpan `source='Wikimedia Commons/ODbL-1.0'`, `license`, dan `source_url`. Jangan edit konstanta Dart manual (`:4`). |
| `apps/namlah_app/lib/kai/kai_timetable.dart:40-60` + aset JSON (`Docs/KAI-RESEARCH.md:208-210`) | `x_namlah.rail.station`, `x_namlah.rail.train`, `x_namlah.rail.stop` | Natural key `(source, code)` untuk stasiun/kereta; `(train_code, sequence)` untuk stop. Pertahankan ms monoton lewat tengah malam (`kai_timetable.dart:25-27`). |
| Rel PF Jawa & atribusi (`Docs/KAI-RESEARCH.md:205-206`; `namlah_angkot/views/angkot.xml:34,67`) | `x_namlah.transport.route` dengan `mode='rail'` atau tabel geometry terpisah (**perlu verifikasi**) | Simpan `license='ODbL-1.0'`; foto tetap CC BY-SA 4.0 (`namlah_angkot/static/data/rail_data.v2.js:1-3`; `angkot.xml:34`). |
| Estimasi tarif KA (`apps/namlah_app/lib/kai/kai_route.dart:31-43`) | `x_namlah.transport.fare.rule` | Simpan sebagai `x_estimate_only=True`, bukan tarif resmi (`Docs/KAI-RESEARCH.md:95,132`). |

### 6.1 Prosedur seed

1. Buat skrip seed baru yang idempotent dengan pola yang sama seperti `namlah-odoo-addons/seed_transport_pilot.cjs:1-6` (natural key, bisa dijalankan ulang).
2. Baca kredensial hanya dari environment variable; jangan menuliskan nilai ke dokumen, log, atau fixture. Pola env sudah ada di `seed_transport_pilot.cjs:8-12`.
3. Jalankan `dry-run`: hitung jumlah record, checksum sumber, dan daftar perubahan sebelum `write`.
4. Terapkan dalam satu transaksi per model; gagal ⇒ rollback, bukan data setengah jadi.
5. Jalankan ulang seed: harus `0 perubahan`. Bandingkan jumlah stasiun/kereta dengan sumber (`Docs/KAI-RESEARCH.md:209-210`).
6. Pasang ACL sesuai `namlah-odoo-addons/namlah_security/security/ir.access.csv:2-30`, lalu uji domain server-side (`Docs/API-SESSION-TENANT.md:53-60`).
7. Regenerasi inventory dan jalankan guard sebelum rilis (`scripts/check_deny_by_default.py:291-321`).

### 6.2 Kedaluwarsa GAPEKA

Data lama menyatakan GAPEKA 2025 berlaku sampai GAPEKA 2026 mulai 1 Des 2026 (`apps/namlah_app/lib/kai/kai_timetable.dart:1-4`; `namlah_angkot/static/data/rail_data.v2.js:2`; `namlah_angkot/views/angkot.xml:261,627`). Pada tanggal dokumen ini, 2026-11-27, jadwal baru akan berlaku dalam beberapa hari. Seed Fase 1 wajib memuat versi jadwal yang berlaku pada saat cutover atau menandai jadwal lama sebagai `x_active=False`; keputusan sumber resmi: **perlu verifikasi** owner.

## 7. Risiko & keputusan owner lanjutan

| Risiko / keputusan | Dampak | Mitigasi / status | Bukti |
| --- | --- | --- | --- |
| Owner belum memutuskan transaksi tiket nyata vs jadwal saja | Fase 2 bisa salah janji, melanggar ekspektasi harga/kursi. | Default Fase 1 read-only; tidak ada CTA beli. **Perlu verifikasi.** | `Docs/menus/tiket-kereta.md:36,88`; `Docs/KAI-RESEARCH.md:95`. |
| Modul baru `namlah_transport` vs perluasan `namlah_angkot` | Kepemilikan model/ACL menjadi kabur. | Rekomendasi modul baru; **perlu verifikasi** owner. | `namlah_angkot/__manifest__.py:17-25`. |
| Scope rail global vs per-company/koloni | Kebocoran data lintas koloni atau data ganda. | Pakai domain server-side; jangan hanya ACL. **Perlu verifikasi.** | `namlah_api/controllers/helpers.py:177-204`; `Docs/API-SESSION-TENANT.md:53-60`. |
| Lisensi & atribusi ODbL/CC BY-SA/GAPEKA | Pelanggaran atribusi bila polyline/foto dipindah ke Odoo tanpa kredit. | Simpan `x_source`/`x_license`; tampilkan footer atribusi dari API. **Perlu verifikasi** legal/owner. | `namlah_angkot/views/angkot.xml:34`; `namlah_angkot/static/data/rail_data.v2.js:1-3`; `Docs/KAI-RESEARCH.md:95,205`. |
| GAPEKA 2025 kedaluwarsa 1 Des 2026 | Jadwal/rute salah setelah cutover. | Seed ulang sebelum rilis; nonaktifkan jadwal lama. **Perlu verifikasi** sumber. | `namlah_angkot/views/angkot.xml:261,627`; `kai_timetable.dart:1-4`. |
| Tarif dianggap resmi | Kesalahan informasi harga. | Label `ESTIMASI` di API + UI; teks cek Access by KAI. | `apps/namlah_app/lib/kai/kai_route.dart:31`; `Docs/KAI-RESEARCH.md:132`; `tiket_kereta_screen.dart:444`. |
| Route baru di luar guard/inventory | CI gagal atau route tidak terdaftar saat runtime. | Regenerasi inventory + `--enforce --check-inventory`; tanpa `cors='*'`. | `scripts/check_deny_by_default.py:291-321`; `namlah_api/controllers/_decorators.py:115-129`; `Docs/API-SESSION-TENANT.md:100-104`. |
| Payload polyline besar | UI lambat/timeout. | List tanpa geometry; detail per route; `limit`/`q` pada endpoint. | `packages/namlah_shared/lib/src/transport_routes.dart:14-59` (polyline panjang); `transportasi_screen.dart:159-162`. |
| Ketergantungan OSRM publik | Fallback sudah ada, tetapi kebijakan pemakaian perlu disetujui. | Tidak mengubah perilaku; evaluasi terpisah. **Perlu verifikasi** owner. | `discuss_keranjang_transport.dart:194-209`. |

## 8. Rencana bertahap & checklist uji

### 8.1 Rencana

- **Fase 0 — Keputusan & pembekuan sumber.** Tandatangani keputusan: modul, scope data, versi GAPEKA, dan batas Fase 1/Fase 2. Tanpa ini tidak mulai coding.
- **Fase 1 — Read + seed (target rilis).** Buat model, ACL, skrip seed, controller read, method klien, dan UI read. Tetap di belakang flag/rollout bertahap. Tidak ada booking.
- **Fase 1.5 — Hardening.** Uji cache/fallback, performa polyline, atribusi, dan guard/inventory. Perbaiki sebelum mematikan sumber lokal sebagai kebenaran.
- **Fase 2 — Write/pemesanan.** Hanya setelah owner menyetujui model transaksi & integrasi. Tambah `x_namlah.rail.booking`, endpoint tulis, status, pembatalan, dan audit.
- **Cutover.** Nonaktifkan `kAngkotRoutes`/aset GAPEKA sebagai sumber utama; simpan hanya cache/attribution yang disetujui.

### 8.2 Checklist uji Fase 1

- [ ] Seed dijalankan dua kali; hasil kedua `0 perubahan`; checksum/jumlah record cocok dengan sumber (`Docs/KAI-RESEARCH.md:208-210`).
- [ ] `python scripts/check_deny_by_default.py --write-inventory` dijalankan setelah controller baru, lalu `python scripts/check_deny_by_default.py --enforce --check-inventory` lulus (`scripts/check_deny_by_default.py:291-321`; `Docs/API-SESSION-TENANT.md:100-104`).
- [ ] Semua route baru memakai `@namlah_route` dengan `peran` + `scope` dan tanpa `cors='*'` (`_decorators.py:115-129`).
- [ ] Member tanpa koloni ditolak `403`; koloni lain ditolak `403`/`404`; ratu hanya koloninya; admin lintas koloni sesuai kebijakan (`_decorators.py:85-99`; `helpers.py:189-204`).
- [ ] Origin/Referer jahat untuk mutasi ditolak `403` (uji menyiapkan endpoint mutasi Fase 2; Fase 1 read-only tetap tidak membuka celah) (`_decorators.py:85-99`).
- [ ] `GET /api/transport/routes` & detail: filter `angkot`/`akdp` benar, polyline hanya di detail, atribusi tampil (`transportasi_screen.dart:28-36,159-215`).
- [ ] `GET /api/rail/stations` & `GET /api/rail/journeys/search`: pencarian JR→GMR, `maxTransfers=2`, sortir transfers/fare/duration sesuai UI lama (`tiket_kereta_screen.dart:34-39,60-84`).
- [ ] Empty state muncul bila tidak ada perjalanan; error API tidak membuat layar crash (`Docs/menus/tiket-kereta.md:34-35`).
- [ ] Fallback menampilkan “data tersimpan — bukan data terbaru” + timestamp; tidak ada angka yang diklaim live.
- [ ] Disclaimer “Harga estimasi — BUKAN tarif resmi KAI” masih tampil (`apps/namlah_app/lib/screens/tiket_kereta_screen.dart:444`).
- [ ] Atribusi OSM/ODbL/CC BY-SA/GAPEKA tampil di UI (`namlah_angkot/views/angkot.xml:34`; `transportasi_screen.dart:215`).
- [ ] Tidak ada tombol pesan/bayar/kursi kosong di Fase 1 (`Docs/menus/tiket-kereta.md:36,88`).
- [ ] Tidak ada kredensial/nilai rahasia di dokumen, fixture, atau log (pola env: `seed_transport_pilot.cjs:8-12`).
- [ ] Tile OSM/Leaflet dan fallback OSRM/Nominatim tidak berubah (`namlah_angkot/views/angkot.xml:90-91`; `discuss_keranjang_transport.dart:176-209`).

### 8.3 Checklist uji Fase 2 (setelah disetujui)

- [ ] Keputusan owner untuk transaksi, integrasi eksternal, pembayaran, refund, dan kepemilikan data tercatat.
- [ ] `x_namlah.rail.booking` hanya menulis snapshot jadwal/tarif; tidak menyimpan kredensial mitra.
- [ ] Idempotency key mencegah double booking saat klien retry.
- [ ] Mutasi memakai `@namlah_route` + Origin/header guard yang fail-closed (`_decorators.py:85-99,115-129`).
- [ ] Inventory diregenerasi ulang dan guard lulus (`scripts/check_deny_by_default.py:291-321`).
- [ ] Audit trail/status booking dapat ditelusuri per actor/koloni (`Docs/API-SESSION-TENANT.md:53-60`).

## 9. Ringkasan asumsi

- Desain ini mengasumsikan sesi/koloni actor tersedia seperti pola transport existing (`namlah_api/controllers/transport_app.py:133-138`), bukan akses anonim.
- Desain ini tidak mengubah API ojek/kurir yang sudah ada (`/api/transport/book`, `/history`, `/rate`, `/share`, `/map`).
- Semua item bertanda **perlu verifikasi** belum dianggap disetujui; jangan dieksekusi sebagai keputusan teknis final.
- Tidak ada angka versi modul yang ditetapkan dalam dokumen ini; penomoran versi mengikuti proses rilis terpisah.
