# `Transportasi` — Arsitektur & Review

> Status: Statis/simulasi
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
| Layar turunan | `MapScreen` (dibuka dari sheet rute, menampilkan peta koloni); `transport_routes.dart` bukan layar, melainkan sumber data/perhitungan lokal |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → daftar rute angkot/DAMRI Jember tampil → lihat kode, relasi, estimasi km, durasi, dan tarif → ketuk rute → sheet detail → opsi buka `MapScreen`.
- **Empty state:** Tidak ada empty state khusus; daftar berasal dari konstanta `kAngkotRoutes` yang selalu tersedia di bundle.
- **Error state:** Tidak ada panggilan API yang bisa gagal. bila data bundle tidak termuat, layar tidak menampilkan daftar (perlu verifikasi saat runtime).
- **Batas kewenangan:** Menu hanya informasi. Tidak ada pemesanan, pembayaran, aktualisasi posisi armada, atau perubahan data Odoo dari layar ini.

## 3. Arsitektur (alur data)

```text
UI widget (TransportasiScreen)
  → kAngkotRoutes (konstanta lokal, Wikimedia ODbL-1.0)
  → angkotRouteDistanceKm / angkotRouteDurationMin / angkotRouteFare
  → daftar rute + sheet detail
  → MapScreen (opsional)
  → TIDAK ADA ApiClient / TIDAK ADA route Odoo / TIDAK ADA layanan eksternal
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `transportasi_screen.dart:13,109-137,159-215` | daftar, sheet, tautan peta |
| Klien | tidak ada | 0 method `ApiClient` dipakai layar ini |
| Route | tidak ada | tidak ada `@namlah_route` untuk menu ini |
| Controller | tidak ada | — |
| Model | tidak ada | — |
| Eksternal | tidak ada | data statis `packages/namlah_shared/lib/src/transport_routes.dart:3-4` |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `angkotRouteDistanceKm(route)` | objek `AngkotRoute` | jarak rata-rata satu arah (km) | `0` bila `lines` kosong |
| `angkotRouteDurationMin(km, isAkdp)` | jarak + jenis | durasi menit | dibatasi 1–600 menit |
| `angkotRouteFare(route)` | kode rute | tarif referensi Rp 4.000/Rp 15.000 | tidak ada validasi tarif operator live |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: tidak ada seed Odoo; berkas `transport_routes.dart` sudah dibundel.
- Parameter `ir.config_parameter`: tidak ada.
- Layanan eksternal: tidak ada. Sumber data adalah Wikimedia Commons/ODbL-1.0 yang sudah di-generate ke konstanta Dart (`transport_routes.dart:3-4`).
- Atribusi ditampilkan di UI (`transportasi_screen.dart:215`).

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `transportasi_screen.dart:11-13,109-137,159-215` |
| Klien | tidak ada (0 panggilan `ApiClient`) |
| Route backend | tidak ada; bukan endpoint Odoo |
| Commit terakhir terkait | `39ce073` |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: tidak ada gap API. Menu ini memang lokal/statik sesuai matriks.
- Risiko: tarif dan durasi adalah estimasi referensi (`transport_routes.dart:90-101`), bukan data operator realtime; perubahan rute perlu regenerate berkas, bukan edit manual.
- Perlu keputusan owner: tidak ada, kecuali ingin menghubungkan ke data armada/GPS sungguhan di kemudian hari.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `driver angkutan` → layar tidak error.
- [ ] Empty state tampil bila data kosong (tidak ada; daftar lokal).
- [ ] Aksi utama berhasil (pilih rute, buka detail, buka peta).
- [ ] Origin/role jahat ditolak (`403`) — tidak relevan, tanpa API.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../TRANSPORTASI-TIKET-OODO-DESIGN.md`](../TRANSPORTASI-TIKET-OODO-DESIGN.md) — keputusan 2026-11-27: data jadwal/tarif dipindah ke Odoo (Fase 1 read + seed); peta/OSRM tetap eksternal.
- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- `packages/namlah_shared/lib/src/transport_routes.dart`
- [`../REVIEW-KONDISI-WORKSPACE.md`](../REVIEW-KONDISI-WORKSPACE.md)
