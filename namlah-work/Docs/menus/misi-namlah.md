# `Misi Namlah` — Arsitektur & Review

> Status: Alias menu lain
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
| Label launcher | `Misi Namlah` |
| Kategori | `Koloni` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | `Aktivitas` → `AktivitasScreen` |
| File UI utama | `apps/namlah_app/lib/screens/aktivitas_screen.dart` (layar tujuan) |
| Layar turunan | `widgets/chatter_sheet.dart` (diskusi task), `koloni_admin_screen.dart` (kelola anggota), `create_koloni_screen.dart`, `trip_route_screen.dart` (rute dari task) |

## 2. Perilaku semestinya

- **Happy path:** Pengguna mengetuk launcher `Misi Namlah` → `BerandaScreen._open()` menjatuhkan kasus ke `AktivitasScreen()` → Kanban task koloni dan milestone e-learning dimuat seperti pada menu `Aktivitas`. Tidak ada layar, state, atau route khusus "Misi Namlah".
- **Empty state:** Mengikuti layar tujuan: tidak ada task → tiap fase Kanban kosong; milestone kosong → strip milestone tidak tampil; daftar koloni kosong → pemilih koloni tidak tersedia.
- **Error state:** Mengikuti layar tujuan: fetch gagal → `friendlyError(e)` dengan opsi muat ulang; aksi task gagal → SnackBar; perubahan yang ditolak backend → `401/403/409` sesuai aturan `task.py`.
- **Batas kewenangan:** Sama dengan `Aktivitas`: tombol Buat/Ubah/Hapus task hanya untuk `admin`/`ratu` (`aktivitas_screen.dart:237-239`), backend menolak create/update/delete bukan Ratu/admin (`task.py:214-215,288-289,357-358`). Alias tidak menambah kewenangan baru.

## 3. Arsitektur (alur data)

```text
UI launcher (BerandaScreen._open('Misi Namlah'))
  → Navigator.push(const AktivitasScreen())      (beranda_screen.dart:580-582)
  → ApiClient.fetchKanban(koloni) + ApiClient.fetchElearningMilestones(koloni)
  → GET /api/koloni/kanban · GET /api/activity/koloni
  → NamlahKoloni.kanban (koloni.py:10) + dashboard.activity_koloni (dashboard.py:502)
  → project.task + milestone e-learning
  → tidak ada layanan eksternal

UI form task di layar tujuan
  → ApiClient.createTask / updateTask
  → POST /api/tasks · PATCH /api/tasks/:id
  → task.task_create / task_update (task.py:211,285)
  → project.task via namlah_create_mission / namlah_set_stage
  → audit + event misi di Odoo

UI hapus / pindah stage di layar tujuan
  → ApiClient.deleteTask / ApiClient.setTaskStage
  → POST,DELETE /api/tasks/:id/delete · PATCH /api/tasks/:id/status
  → task.task_delete / task.update_status (task.py:354,376)
  → project.task (arsip + stage), x_namlah.qr.ledger bila proof tersedia
  → tidak ada
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `beranda_screen.dart:260-265,580-582`; `aktivitas_screen.dart:25-30,237-239,265-355` | Launcher hanya memilih layar; seluruh logika ada di `AktivitasScreen` |
| Klien | `katalog_lanjutan_komunitas.dart:293-447` | Method Kanban, e-learning, stage, task, hapus, status |
| Route | `GET /api/koloni/kanban`; `GET /api/activity/koloni`; `GET /api/tasks/stages`; `POST /api/tasks`; `PATCH /api/tasks/:id`; `POST,DELETE /api/tasks/:id/delete`; `PATCH /api/tasks/:id/status` | `peran=['member'], scope=['koloni']` di decorator; guard role di handler |
| Controller | `koloni.py:10`; `dashboard.py:502`; `task.py:149,211,285,354,376` | `namlah_route` deny-by-default + `_can_manage` |
| Model | `project.task`, `project.task.type`, `project.project`, `res.partner`, `x_namlah.membership`, `x_namlah.violin.elearning.*` | ACL/company scope rinci: `perlu verifikasi` |
| Eksternal | tidak ada | Tidak ada endpoint unik untuk alias ini |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/koloni/kanban` | `koloniCode` dari klien | fase berisi `tasks[]` | `401/403` sesi/koloni |
| `GET /api/activity/koloni` | koloni dari actor/query | `events[]`/milestone | `401/403` |
| `GET /api/tasks/stages` | `koloniCode` opsional | `stages[]` berisi `stageCode` | `401/403` |
| `POST /api/tasks` | `title`, `koloniCode`, `projectId`, `assigneePartnerId`, `dueDate`, `stageCode`, `kind`, `templateCode` | `id` task | `400` validasi; `403` bukan ratu/admin atau lintas koloni |
| `PATCH /api/tasks/:id` | field yang diubah + `stageCode` opsional | `ok: true` | `403` role/scope; `404` task tidak ada |
| `POST,DELETE /api/tasks/:id/delete` | tanpa body | `ok: true` | `403` role/scope; `404` task tidak ada |
| `PATCH /api/tasks/:id/status` | `stageCode`, `proofStatus` opsional | status stage terbaru | `400` stage invalid; `403` scope; `409` proof belum terpenuhi (`perlu verifikasi` pesan pasti) |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: partner koloni dengan `x_namlah_is_koloni=True`, project beserta `project.task.type`, task dengan `x_namlah_koloni_code`, dan actor dengan membership aktif. Karena ini alias, prasyarat identik dengan menu `Aktivitas`.
- Parameter `ir.config_parameter`: tidak ada yang khusus untuk alias; flag keamanan mutasi `namlah.security.origin_check_enabled` dan `namlah.security.require_client_header` berlaku umum (`_decorators.py:91-95`).
- Layanan eksternal: tidak ada.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| Alias | `beranda_screen.dart:260-265` (launcher), `beranda_screen.dart:580-582` (case `Aktivitas`/`Misi Namlah` → `AktivitasScreen`) |
| UI tujuan | `aktivitas_screen.dart:25-30,237-239,265-355` |
| Klien | `katalog_lanjutan_komunitas.dart:293-447` |
| Route backend | `koloni.py:10`; `dashboard.py:502`; `task.py:149,211,285,354,376` |
| Commit terakhir terkait | `4b7a144` (commit terakhir yang menyentuh grup berkas Aktivitas) |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: dua label launcher (`Aktivitas`, `Misi Namlah`) membuka layar yang sama; tidak ada perbedaan data, filter, atau izin antar keduanya.
- Risiko: perubahan pada `AktivitasScreen` otomatis mengubah perilaku `Misi Namlah`, sehingga dokumentasi/pengujian harus selalu mencakup kedua label.
- Perlu keputusan owner: apakah `Misi Namlah` perlu dipisah menjadi layar misi khusus dengan filter sendiri, atau tetap dipertahankan sebagai alias.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua role` melalui launcher `Misi Namlah` → layar `AktivitasScreen` tampil tanpa error.
- [ ] Empty state Kanban/milestone tampil bila data kosong.
- [ ] Aksi utama berhasil (buat task untuk `ratu`/`admin`, pindah stage, hapus task).
- [ ] Origin/role jahat ditolak (`403`), termasuk aksi task lintas koloni.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`aktivitas.md`](aktivitas.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../DASHBOARD-RATU.md`](../DASHBOARD-RATU.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/README.md`
