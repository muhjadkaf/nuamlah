# `Tiket Kereta` — Arsitektur & Review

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
| Label launcher | `Tiket Kereta` |
| Kategori | `Niaga` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| File UI utama | `apps/namlah_app/lib/screens/tiket_kereta_screen.dart` |
| Akses API | `peran=['member'], scope=['koloni']` |
| Fase | 1 — read + seed; booking/pemesanan tidak aktif |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → 465 stasiun GAPEKA 2025 dimuat → pilih asal/tujuan (default `JR` → `GMR`) → cari jadwal → tampilkan perjalanan beserta estimasi tarif.
- **Filter/sort:** `startMs`, `maxTransfers` (≤3), `maxResults` (≤50); sorting transfer, tarif, dan durasi tetap di klien.
- **Empty state:** Tampil bila tidak ada jadwal; disclaimer **"Harga estimasi — BUKAN tarif resmi KAI"** dan rujukan **Access by KAI** tetap tampil.
- **Error state:** Bila API gagal dan cache ada (`namlah_rail_stations_cache_v1`, `namlah_rail_journeys_cache_v1:<from>:<to>`), data terakhir dipakai dengan penanda **"data tersimpan — bukan data terbaru"** + waktu cache.
- **Batas kewenangan:** Tidak ada tombol pesan, bayar, atau pilih kursi.

## 3. Arsitektur (alur data)

```text
TiketKeretaScreen
  → NamlahApi.fetchRailStations / searchRailJourneys
  → GET /api/rail/stations | /api/rail/journeys/search
  → @namlah_route(peran=['member'], scope=['koloni'])
  → model x_namlah.rail.station / train / stop (GAPEKA 2025)
  → SharedPreferences (fallback baca saja)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/tiket_kereta_screen.dart` | picker, pencarian, sorting, disclaimer, cache |
| Klien | `transport_catalog_api.dart`, `models/transport_catalog.dart` | `fetchRailStations`, `searchRailJourneys` |
| Route | `namlah_transport/controllers/catalog.py` | DFS jadwal dengan batas 48 jam dan maksimal transit |
| Model | `namlah_transport/models/transport_catalog.py` | 465 stasiun, 1.934 kereta, 45.304 perhentian |
| Eksternal | Access by KAI untuk tarif/kursi final | bukan integrasi transaksi |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `fetchRailStations` | `GET /api/rail/stations?q=&limit=500` | `stations[]`: `code`, `name`, `lat`, `lng` | 400 bila `q` < 2 karakter; 401/403 |
| `searchRailJourneys` | `GET /api/rail/journeys/search?from=&to=&startMs=&maxTransfers=&maxResults=` | `journeys[]`: `legs[]`, `departMs`, `arriveMs`, `durationMs`, `transfers`, `totalFareEstimate`; `disclaimer='ESTIMASI'` | 400 kode stasiun invalid; 401/403 |

Tarif dihitung server mengikuti model `kai_route.dart` (per-kelas + km) dan **selalu estimasi**, bukan tarif resmi KAI.

## 5. Prasyarat & konfigurasi

- Modul `namlah_transport` terpasang di DB `nml`; seed idempoten dari `scripts/seed_transport_catalog.py`.
- GAPEKA 2025 dipakai dengan `x_effective_to=2026-11-30`; **GAPEKA 2026 belum diverifikasi**, jadi tidak dipakai.
- `limit` stasiun maksimal 500 agar seluruh 465 stasiun bisa dipilih UI.
- Parameter `ir.config_parameter`: tidak ada khusus menu ini.
- Tidak ada kredensial/acquirer pembayaran pada menu ini.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `tiket_kereta_screen.dart` (API + cache + disclaimer) |
| Klien | `fetchRailStations`, `searchRailJourneys` |
| Route backend | 2 endpoint `namlah_transport/controllers/catalog.py` |
| Model/seed | 465 stasiun + 1.934 kereta + 45.304 perhentian di `nml`; seed ulang `0 perubahan` |
| Commit terakhir terkait | belum di-commit (Fase 1, menunggu push) |
| Smoke test | [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md) — 26/26 cek OK untuk 5 endpoint Fase 1 |
| Analisis Dart | `flutter analyze --no-pub lib` → 0 error, 0 warning |

## 7. Gap, risiko & keputusan owner

- Gap: tidak ada endpoint bookingaktif di Fase 1 (`POST /api/rail/bookings` sengaja tidak dibuat).
- Risiko: jadwal GAPEKA 2025 berakhir 2026-11-30; hasil pencarian adalah estimasi jadwal/harga dan maksimal 2 transit di UI. Kursi dan tarif final wajib dicek di Access by KAI.
- Perlu keputusan owner: Fase 2 — booking tiket nyata atau hanya jadwal terkelola; belum disetujui, tetap tidak aktif.

## 8. Checklist smoke test

- [x] Picker 465 stasiun dimuat; default `JR` → `GMR` valid.
- [x] Pencarian mengembalikan 16 jadwal dengan `disclaimer='ESTIMASI'`.
- [x] Sorting transfer/tarif/durasi dan empty state dipertahankan.
- [x] Tanpa sesi → 401; actor tanpa koloni → 403; kode invalid → 400.
- [x] Tidak ada tombol pesan/bayar/kursi.
- [ ] GAPEKA 2026 diverifikasi setelah tersedia (belum ada sumber resmi terverifikasi).

## 9. Referensi

- [`../TRANSPORTASI-TIKET-OODO-DESIGN.md`](../TRANSPORTASI-TIKET-OODO-DESIGN.md) — kontrak endpoint dan keputusan pemesanan ditunda.
- [`../TRANSPORT-FASE1-IMPLEMENTASI.md`](../TRANSPORT-FASE1-IMPLEMENTASI.md) — pasang modul, seed, uji, asumsi GAPEKA.
- [`../KAI-RESEARCH.md`](../KAI-RESEARCH.md) — dasar estimasi tarif dan batas DFS.
- [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md)
