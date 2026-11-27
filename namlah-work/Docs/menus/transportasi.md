# `Transportasi` — Arsitektur & Review

> Status: API lengkap, teruji live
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
| Label launcher | `Transportasi` |
| Kategori | `Niaga` |
| Role yang melihat | `ojek`, `becak`, `taxi`, `angkot`, `buskota`, `kereta`, `shuttle`, `antarkota`, `angkutan` |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/transportasi_screen.dart` |
| Layar turunan | `MapScreen` — menerima satu `AngkotRoute` lewat argumen route dari sheet detail |
| Akses API | `peran=['member'], scope=['koloni']` pada kelima endpoint Fase 1 |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → daftar 12 rute angkot/DAMRI dari Odoo → ketuk rute → detail memuat polyline dan atribusi → buka peta koloni dengan rute terpilih.
- **Filter:** `all | kota (angkot) | akdp (DAMRI/AKDP)` dilakukan lokal dari field `mode` respons; angka jarak, durasi, dan tarif berasal dari API, bukan dihitung ulang di klien.
- **Empty state:** EmptyState tampil bila daftar kosong dengan tombol muat ulang.
- **Error state:** Bila API gagal dan cache `namlah_transport_routes_cache_v1` ada, data terakhir ditampilkan dengan penanda **"data tersimpan — bukan data terbaru"** + waktu cache; bila tidak ada cache, error ditampilkan.
- **Batas kewenangan:** Informasi saja. Tidak ada pemesanan, pembayaran, atau penulisan data Odoo dari layar ini.

## 3. Arsitektur (alur data)

```text
TransportasiScreen
  → NamlahApi.fetchTransportRoutes / fetchTransportRoute / fetchTransportSources
  → GET /api/transport/routes | /api/transport/routes/<int:route_id> | /api/transport/reference/sources
  → @namlah_route(peran=['member'], scope=['koloni'])
  → model x_namlah.transport.* (data global + filter koloni server-side)
  → SharedPreferences (fallback baca saja)
  → MapScreen (argumen AngkotRoute, peta OSM/Leaflet tetap eksternal)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/transportasi_screen.dart` | daftar, filter, sheet, fallback cache |
| Klien | `transport_catalog_api.dart`, `models/transport_catalog.dart` | 5 method Fase 1; `fromJson` defensif |
| Route | `namlah_transport/controllers/catalog.py` | 3 endpoint milik menu ini |
| Model | `namlah_transport/models/transport_catalog.py` | `x_namlah.transport.route`, `x_namlah.transport.fare.rule` |
| Eksternal | Wikimedia Commons/ODbL-1.0, OSM/Leaflet, Nominatim/OSRM | atribusi dari API; peta tidak diubah |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `fetchTransportRoutes` | `GET /api/transport/routes?mode=all&q=` | `routes[]`: `id`, `code`, `relation`, `mode`, `distanceKm`, `durationMin`, `fareEstimate`, `source`, `license` | 401 tanpa sesi, 403 di luar koloni |
| `fetchTransportRoute` | `GET /api/transport/routes/<int:route_id>` | `route`, `lines: [[lat,lng],…]` (datar), `attribution` | 404 bila tidak ada / koloni lain |
| `fetchTransportSources` | `GET /api/transport/reference/sources` | `sources[]`: `label`, `license`, `url`, `effectiveFrom`, `effectiveTo` | 401/403 |

Tarif rute tetap berlabel **estimasi**; bukan tarif operator realtime.

## 5. Prasyarat & konfigurasi

- Modul Odoo `namlah_transport` terpasang di DB `nml`; seed: `scripts/seed_transport_catalog.py` (`SEED_MODE=dry-run|write`, idempoten).
- Data global: `company_id=False`, `x_koloni_code` kosong; pembatasan koloni di controller.
- Parameter `ir.config_parameter`: tidak ada khusus menu ini; guard memakai flag keamanan umum `namlah_api`.
- Layanan eksternal: peta OSM/Leaflet, Nominatim/OSRM; tidak ada kredensial disimpan di repo.
- Atribusi footer berasal dari `/api/transport/reference/sources`, bukan hardcode.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `transportasi_screen.dart` (API + cache + peta) |
| Klien | `fetchTransportRoutes`, `fetchTransportRoute`, `fetchTransportSources` |
| Route backend | 3 endpoint `namlah_transport/controllers/catalog.py` |
| Model/seed | 5 model; 12 rute + 12 aturan tarif terse-seed di `nml` |
| Commit terakhir terkait | belum di-commit (Fase 1, menunggu push) |
| Smoke test | [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md) — 26/26 cek OK untuk 5 endpoint Fase 1 |
| Analisis Dart | `flutter analyze --no-pub lib` → 0 error, 0 warning |

## 7. Gap, risiko & keputusan owner

- Gap: `/api/qris/create-invoice` dan `/api/qris/check-status` masih tanpa route backend (di luar menu ini).
- Risiko: data rute bersifat referensi; polyline dan tarif perlu diverifikasi bila sumber berubah.
- Perlu keputusan owner: integrasi armada/GPS realtime bila diperlukan; tidak termasuk Fase 1.

## 8. Checklist smoke test

- [x] Buka menu sebagai `member` → daftar dari API tampil.
- [x] Filter `kota`/`akdp` bekerja; detail memuat polyline dan atribusi.
- [x] Peta menerima rute terpilih dari argumen.
- [x] Tanpa sesi → 401; actor tanpa koloni → 403; rute koloni lain → 404.
- [x] Fallback cache menampilkan penanda "data tersimpan — bukan data terbaru".
- [ ] Uji perangkat nyata untuk tampilan peta offline (belum tersedia di lingkungan ini).

## 9. Referensi

- [`../TRANSPORTASI-TIKET-OODO-DESIGN.md`](../TRANSPORTASI-TIKET-OODO-DESIGN.md) — keputusan 2026-11-27: data dipindah ke Odoo (Fase 1 read + seed); peta/OSRM tetap eksternal.
- [`../TRANSPORT-FASE1-IMPLEMENTASI.md`](../TRANSPORT-FASE1-IMPLEMENTASI.md) — pasang modul, seed, uji, asumsi GAPEKA.
- [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md)
- `packages/namlah_shared/lib/src/transport_routes.dart`
- [`../REVIEW-KONDISI-WORKSPACE.md`](../REVIEW-KONDISI-WORKSPACE.md)
