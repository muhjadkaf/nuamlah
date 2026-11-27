# `Paket` — Arsitektur & Review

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
| Label launcher | `Paket` |
| Kategori | `Niaga` |
| Role yang melihat | `kurir`, `ojek`, `angkutan`, `becak`, `taxi`, `angkot`, `buskota`, `kereta`, `shuttle`, `antarkota` |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/paket_screen.dart` |
| Layar turunan | `trip_route_screen.dart` (render rute dari argumen job; tanpa panggilan API), `task_map_screen.dart` via tab peta bila tersedia |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → daftar job + ringkasan dimuat → pilih order "Menunggu" → konfirmasi ambil (boleh isi fare) → jalankan antaran → tandai selesai (opsional catatan) → buka rute trip bila tersedia.
- **Empty state:** "Tidak ada order" dengan petunjuk tarik ke bawah untuk muat ulang.
- **Error state:** Role angkutan yang belum lulus onboarding ditolak `403` dengan pesan kursus `/slides/4`; job yang sudah diambil pelo driver lain gagal dengan pesan server.
- **Batas kewenangan:** Driver hanya mengambil/menyelesaikan task yang terlihat untuk koloninya; tidak boleh membuat task baru dari menu ini atau mengubah data pelanggan.

## 3. Arsitektur (alur data)

```text
UI widget (PaketScreen)
  → ApiClient.fetchDriverJobsAndSummary
  → GET /api/driver/jobs
  → NamlahDriverApi.driver_jobs + driver.py
  → project.task + project.task.type + res.users
  → tidak ada layanan eksternal

UI widget (PaketScreen → Ambil)
  → ApiClient.acceptJob(taskId, fare)
  → POST /api/driver/jobs/:id/accept
  → NamlahDriverApi.accept_job + driver.py
  → project.task (assignee, stage, fare)

UI widget (PaketScreen → Selesai)
  → ApiClient.completeJob(taskId, note)
  → POST /api/driver/jobs/:id/complete
  → NamlahDriverApi.complete_job + driver.py
  → project.task + account.move (bila prepaid/-tagihan)

UI widget (TripRouteScreen)
  → tanpa ApiClient
  → argumen job dari navigator
  → peta lokal
  → tidak ada layanan eksternal
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `paket_screen.dart:54,120,159,232,387` | daftar, ambil, selesai, empty state, rute |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/driver_umkm.dart:40-84` | `fetchDriverJobsAndSummary`, `acceptJob`, `completeJob` |
| Route | `GET /api/driver/jobs`, `POST /api/driver/jobs/:id/accept`, `POST /api/driver/jobs/:id/complete` | `peran=['member']`, `scope=['koloni']` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/driver.py:60,128,179` | guard onboarding di `:68-69,136-137,185-186` |
| Model | `project.task`, `project.task.type`, `res.users`, `account.move` | `driver.py:20-39,77-87,236` |
| Eksternal | tidak ada | — |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/driver/jobs` | tanpa parameter | `jobs[]`, `summary` | `401/403` + pesan onboarding |
| `POST /api/driver/jobs/:id/accept` | `fare` opsional | `ok: true` | `403` onboarding; `400/409` job tidak tersedia |
| `POST /api/driver/jobs/:id/complete` | `note` opsional | `ok: true` | `409` bila pembayaran prepaid belum lunas (`driver.py:236`) |
| `POST /api/transport/book` (dipakai Ojek, bukan tombol utama Paket) | `pickup`, `dropoff`, `fare`, `jobKind`, koordinat | `taskId` | `401/403/400` |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: project + stage driver, task dengan `x_namlah_job_kind` (`kurir`/`ojek_lokal`/`jastip`) dan partner driver aktif di koloni.
- Parameter `ir.config_parameter`: tidak ada yang perlu disetel khusus untuk daftar job.
- Layanan eksternal: tidak ada. Mutasi API wajib membawa header `X-Namlah-Client` (`_decorators.py:95`).
- Onboarding: role angkutan wajib lulus kursus `/slides/4` (`driver.py:68-69`); ratu/admin dibypass.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `paket_screen.dart:54,120,159,232,387` |
| Klien | `driver_umkm.dart:40-84` |
| Route backend | `driver.py:60,128,179` |
| Commit terakhir terkait | `39ce073` |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: tidak ada ketidaksesuaian route pada alur ambil/selesai; hasil sangat bergantung seed task, stage, dan role driver.
- Risiko: driver tanpa kuis `/slides/4` mendapat `403`; task tanpa koordinat membuat `TripRouteScreen` hanya menampilkan data tekstual. Prepaid belum lunas memblokir penyelesaian.
- Perlu keputusan owner: pastikan project/stage driver dan kebijakan fare (driver boleh menimpa rekomendasi) sesuai SOP koloni.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `kurir`/driver → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (ambil job, tandai selesai, buka rute).
- [ ] Origin/role jahat ditolak (`403`).
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- `namlah-odoo-addons/namlah_project/README.md`
