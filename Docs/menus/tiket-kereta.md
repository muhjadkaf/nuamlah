# `Tiket Kereta` — Arsitektur & Review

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
| Label launcher | `Tiket Kereta` |
| Kategori | `Niaga` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/tiket_kereta_screen.dart` |
| Layar turunan | tidak ada; `kai/kai_timetable.dart` dan aset `kai_stations.json`/`kai_trains.json` adalah sumber data lokal, bukan layar |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → `KaiTimetable.load()` membaca GAPEKA 2025 dari aset → pilih stasiun asal/tujuan, tanggal berangkat, dan maksimal 2 transit → `searchKaiJourneys` menampilkan jadwal + estimasi harga → pengguna diarahkan mengecek ketersediaan/kursi di Access by KAI.
- **Empty state:** Tidak ada jadwal yang cocok → daftar hasil kosong; teks error muncul bila aset GAPEKA gagal dimuat.
- **Error state:** "GAPEKA 2025 tidak bisa dimuat: ..." bila `rootBundle` gagal; tidak ada error jaringan/Odoo karena tidak memakai API.
- **Batas kewenangan:** Menu adalah simulasi informasi. TIDAK ada pemesanan, pembayaran, penerbitan tiket, atau perubahan data Odoo. Harga adalah estimasi, bukan tarif resmi KAI.

## 3. Arsitektur (alur data)

```text
UI widget (TiketKeretaScreen)
  → KaiTimetable.load()
  → rootBundle: assets/data/kai_stations.json + kai_trains.json (GAPEKA 2025)
  → data lokal (stasiun, KA, perhentian)
  → searchKaiJourneys(maxTransfers: 2)
  → hasil pencarian di layar
  → TIDAK ADA ApiClient / TIDAK ADA route Odoo / TIDAK ADA pembelian tiket
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `tiket_kereta_screen.dart:13-15,47-77,120-235,405,444` | pencarian, hasil, disclaimer |
| Klien | tidak ada | 0 method `ApiClient` |
| Route | tidak ada | bukan endpoint Odoo |
| Controller | tidak ada | — |
| Model | tidak ada di Odoo | `KaiStation`, `KaiTrain`, `KaiTimetable` adalah kelas Dart lokal |
| Eksternal | tidak ada | teks mengarahkan ke Access by KAI / kai.id, tanpa integrasi |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `KaiTimetable.load()` | tanpa parameter | `stations[]`, `trains[]` dari aset | `error` bila aset tidak ada |
| `searchKaiJourneys(...)` | stasiun asal/tujuan, `start`, `maxTransfers: 2` | daftar perjalanan + leg | hasil kosong bila tidak ada kombinasi |
| `formatKaiMs(ms)` | waktu ms sejak 00:00 | `HH:MM` (+ offset hari) | — |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: tidak ada seed Odoo; aset `kai_stations.json` dan `kai_trains.json` harus ikut terbundel.
- Parameter `ir.config_parameter`: tidak ada.
- Layanan eksternal: tidak ada. Sumber data GAPEKA 2025 tercatat di `KAI-RESEARCH.md:1-4`; posisi KA bila ditampilkan adalah interpolasi jadwal, bukan GPS.
- Disclaimer wajib tampil: "Harga estimasi — BUKAN tarif resmi KAI" (`tiket_kereta_screen.dart:444`).

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `tiket_kereta_screen.dart:13-15,50-76,120-235,405,444` |
| Klien | tidak ada (0 panggilan `ApiClient`) |
| Route backend | tidak ada; data lokal statis |
| Commit terakhir terkait | `39ce073` |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: tidak ada gap API. Menu ini lokal/statik sesuai matriks dan tidak menjanjikan pembelian tiket.
- Risiko: data GAPEKA 2025 dapat kedaluwarsa; hasil pencarian hanya estimasi jadwal/harga dan maksimal 2 transit. Kursi kosong serta tarif final harus dicek di kanal resmi KAI.
- Perlu keputusan owner: tidak ada untuk saat ini; bila ingin transaksi tiket, itu fitur baru dengan kontrak/integrasi terpisah.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua role` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (pilih stasiun, cari jadwal, lihat estimasi).
- [ ] Origin/role jahat ditolak (`403`) — tidak relevan, tanpa API.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../TRANSPORTASI-TIKET-OODO-DESIGN.md`](../TRANSPORTASI-TIKET-OODO-DESIGN.md) — desain pemindahan data jadwal ke Odoo; pemesanan tiket nyata masih menunggu keputusan owner.
- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../KAI-RESEARCH.md`](../KAI-RESEARCH.md)
- `apps/namlah_app/lib/kai/kai_timetable.dart`
