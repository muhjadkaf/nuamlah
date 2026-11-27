# `Peta Trip` — Arsitektur & Review

> Status: teruji sebagian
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
| Label launcher | `Peta Trip` |
| Kategori | `Niaga` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/task_map_screen.dart` |
| Layar turunan | `TaskMapView` (widget peta + kartu task di file yang sama), `call_screen.dart` (panggilan trip), Google Maps/Waze via `url_launcher` |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → snapshot task difilter server sesuai role/koloni → peta menampilkan pickup, dropoff,_driver live → langganan Odoo Bus memberi badge Live dan memicu refetch → driver mengambil/menyelesaikan task, pelanggan menilai setelah selesai → navigasi eksternal bisa dibuka.
- **Empty state:** Tidak ada task yang terlihat → peta tanpa marker; filter `kind`/`stage` dapat diubah.
- **Error state:** Akun tanpa koloni → `403` "Akun belum terhubung ke koloni"; fetch gagal → pesan `friendlyError(e)` + opsi muat ulang; koordinat belum ada → SnackBar "Koordinat titik ini belum tersedia."
- **Batas kewenangan:** Server yang menentukan task terlihat (`visible_task_domain`), bukan klien. Aksi `accept` hanya untuk driver yang berhak; `complete` dan `rate` mengikuti status task. Klien tidak pernah menerima koordinat dari Bus — Bus hanya memicu refetch `/api/transport/map`.

## 3. Arsitektur (alur data)

```text
UI widget (TaskMapScreen / TaskMapView)
  → ApiClient.fetchTaskMap(kind, stage)
  → GET /api/transport/map
  → NamlahTaskMap.transport_map + task_map.py
  → project.task (visible_task_domain, serialize_task_for_map)
  → Odoo Bus long-poll → refetch /api/transport/map

UI widget (TaskMapView → Ambil / Selesai)
  → ApiClient.acceptJob / completeJob
  → POST /api/driver/jobs/:id/accept · POST /api/driver/jobs/:id/complete
  → driver.py
  → project.task (stage & assignee)

UI widget (TaskMapView → Nilai)
  → ApiClient.rateTrip(taskId, score, role)
  → POST /api/transport/rate
  → transport_app.py
  → rating pada project.task / partner

UI widget (TaskMapView → Navigasi)
  → url_launcher
  → https://www.google.com/maps/dir/... atau https://waze.com/ul?...
  → aplikasi peta eksternal (bukan Odoo)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `task_map_screen.dart:62,72-85,161-179,210-238,299-317` | peta, filter, navigasi, aksi |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:325-349` | `fetchTaskMap`, `rateTrip`; `driver_umkm.dart:58-84` untuk accept/complete |
| Route | `GET /api/transport/map`, `POST /api/driver/jobs/:id/accept`, `POST /api/driver/jobs/:id/complete`, `POST /api/transport/rate` | `peran=['member']`, `scope=['koloni']` |
| Controller | `task_map.py:16-83`; `driver.py:128,179`; `transport_app.py:424` | deny-by-default + `require_api_session()` |
| Model | `project.task`, `bus.bus`, `res.users`, `res.partner` | `task_map.py:55-83` |
| Eksternal | Odoo Bus long-poll; Google Maps/Waze via `url_launcher` | `apps/namlah_app/lib/services/task_map_bus.dart:39-40,128` |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/transport/map` | `kind`, `template`, `stage`, `taskId`, `activeOnly` | `tasks[]`, `role`, `koloniCode`, `rev`, `busLastId` | `401/403` + pesan; `400` taskId invalid |
| `POST /api/driver/jobs/:id/accept` | `fare` opsional | `ok: true` | `403` onboarding; `409` sudah diambil |
| `POST /api/driver/jobs/:id/complete` | `note` opsional | `ok: true` | `409` pra-bayar belum lunas |
| `POST /api/transport/rate` | `taskId`, `score` 1–5, `role` | `ok: true` | `400/403` role atau status tidak valid |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: `project.task` dengan koordinat pickup/dropoff, stage mobile (`waiting`, `enroute`, `done`), dan actor dengan koloni aktif.
- Parameter `ir.config_parameter`: tidak ada yang perlu disetel khusus untuk snapshot peta.
- Layanan eksternal: Odoo Bus untuk sinyal perubahan; navigasi Google Maps/Waze dibuka di aplikasi eksternal. Tidak ada API key di klien.
- Mutasi API wajib membawa header `X-Namlah-Client` (`_decorators.py:95`).

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `task_map_screen.dart:62,161,210-238,299-317`; `ojek_screen.dart:935-943` (embed `TaskMapView`) |
| Klien | `discuss_keranjang_transport.dart:325-349`; `driver_umkm.dart:58-84` |
| Route backend | `task_map.py:16-83`; `driver.py:128,179`; `transport_app.py:424` |
| Commit terakhir terkait | `39ce073` |
| Status | teruji sebagian |
| Smoke test | 2026-11-27 (read-only, akun admin; lihat [MENU-SMOKE](../MENU-SMOKE-2026-11-27.md)) — smoke parsial: endpoint read-only terkait (`transport/profile`, `transport/history`, `umkm/map-points`) OK; `transport/map` serta `acceptJob`/`completeJob`/`rateTrip` belum diuji. |

## 7. Gap, risiko & keputusan owner

- Gap: **menu ini sebelumnya tidak memiliki dokumentasi sama sekali** — belum disebut dalam doc lama mana pun; matriks 2026-11-27 baru mencatatnya sebagai `Peta Trip`.
- Catatan smoke 2026-11-27: baru parsial read-only (akun admin) pada endpoint read-only terkait; `transport/map` dan aksi `acceptJob`/`completeJob`/`rateTrip` belum diuji, sehingga status `teruji sebagian`.
- Risiko: snapshot dibatasi 100 task terbaru; koordinat bisa belum tersedia; Odoo Bus perlu koneksi stabil agar badge Live tidak terus reconnect.
- Perlu keputusan owner: tidak ada gap route; tentukan hanya SLA jumlah task dan kebijakan ratingDriver/ratingCustomer bila belum ada aturan resmi.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua role` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (filter, ambil/selesai, nilai trip, buka navigasi).
- [ ] Origin/role jahat ditolak (`403`).
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-WRITE-2026-11-27.md`](../MENU-WRITE-2026-11-27.md) — bukti 2026-11-27: akun `uji_driver` berhasil simpan profil, baca peta, dan matikan GPS; aksi trip nyata belum diuji.
- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`ojek.md`](ojek.md)
- `namlah-odoo-addons/README.md`
