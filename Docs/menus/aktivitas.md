# `Aktivitas` — Arsitektur & Review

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
| Label launcher | `Aktivitas` |
| Kategori | `Koloni` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | tidak ada — `Misi Namlah` memakai `MisiScreen()` tersendiri di root |
| File UI utama | `apps/namlah_app/lib/screens/aktivitas_screen.dart` |
| Layar turunan | `widgets/chatter_sheet.dart` (diskusi task), `koloni_admin_screen.dart` (kelola anggota dari Kanban), `create_koloni_screen.dart`, `trip_route_screen.dart` (rute trip dari task) |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → Kanban task koloni dimuat bersama milestone e-learning → pengguna memilih koloni bila sesi admin tidak terikat koloni → kartu task dapat dipindah stage, dibuat, diubah, diarsipkan, dan dikomentari → perubahan stage ditulis via Service API Odoo sehingga event `misi.*` dan audit tetap tercatat.
- **Aksi SOP dari template:** Kartu template dengan `actionCode` menampilkan tombol
  **Jalankan SOP** untuk undang Semut ID baru atau beri/blokir peran `kasir`/`agen`.
  Aksi memakai `/api/activity/templates/<id>/membership`, menautkan misi, dan
  menulis audit `membership.*` yang bisa dibaca di dialog yang sama.
- **Empty state:** Tidak ada task → tiap fase menampilkan daftar kosong; milestone e-learning kosong → strip milestone tidak menampilkan entri; daftar koloni kosong → pilih koloni tidak tersedia dan pesan sesuai ditampilkan.
- **Error state:** Fetch gagal → `friendlyError(e)` + opsi muat ulang; `setTaskStage`, `createTask`, `updateTask`, `deleteTask` mengembalikan `error` klien dan ditampilkan sebagai SnackBar; perubahan stage ditolak bila role/koloni tidak berhak (`403`), bila template/SOP menu tidak aktif (`403 TEMPLATE_MISSING`), atau bila proof wajib belum terpenuhi (`409 PROOF_REQUIRED`/`PROOF_PENDING`).
- **Batas kewenangan:** UI hanya menampilkan tombol Buat/Ubah/Hapus untuk `admin`/`ratu` (`aktivitas_screen.dart:237-239,819,825,880`); backend menolak create/update/delete bukan Ratu/admin (`task.py:214-215,288-289,357-358`). Perpindahan stage oleh anggota tetap tunduk scope koloni, tugas aktif, dan proof stage (`task.py:376-409`). Aturan proof per stage **sudah diimplementasikan di `namlah_project`** lewat `x_namlah_required_proof` pada `project.task.type` dan guard fold `namlah_set_stage`; bukan lagi keputusan owner yang tertunda. Klien tidak menentukan koloni secara bebas: server memeriksa `_koloni_scope_ok`/`_task_scope_ok`.

## 3. Arsitektur (alur data)

```text
UI widget (AktivitasScreen._load)
  → ApiClient.fetchKanban(koloni) + ApiClient.fetchElearningMilestones(koloni)
  → GET /api/koloni/kanban · GET /api/activity/koloni
  → NamlahKoloni.kanban (koloni.py:10) + dashboard.activity_koloni (dashboard.py:502)
  → project.task (jobKind/stage/assignee) + milestone e-learning
  → tidak ada

UI widget (form task Buat/Ubah)
  → ApiClient.createTask / updateTask
  → POST /api/tasks · PATCH /api/tasks/:id
  → task.task_create / task_update (task.py:211,285)
  → project.task via namlah_create_mission / namlah_set_stage
  → audit + event misi

UI widget (hapus task)
  → ApiClient.deleteTask
  → POST atau DELETE /api/tasks/:id/delete
  → task.task_delete (task.py:354)
  → project.task.active = False (arsip, bukan hard delete)
  → audit misi.diarsipkan

UI widget (geser kartu ke fase lain)
  → ApiClient.setTaskStage
  → PATCH /api/tasks/:id/status
  → task.update_status (task.py:376)
  → project.task + x_namlah.qr.ledger bila proof tersedia
  → tidak ada

UI widget (pilih koloni saat sesi admin)
  → ApiClient.fetchColonies
  → GET /api/colonies
  → colonies.colonies (colonies.py:747)
  → res.partner dengan x_namlah_is_koloni
  → tidak ada
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `aktivitas_screen.dart:25-30,237-239,265-355,401-402,576,1745` | Kanban, form, hapus, filter koloni, milestone |
| Klien | `katalog_lanjutan_komunitas.dart:293,307,341,381,414,428,447` | 7 method task/Kanban/e-learning |
| Route | `GET /api/koloni/kanban`; `GET /api/activity/koloni`; `GET /api/tasks/stages`; `POST /api/tasks`; `PATCH /api/tasks/:id`; `POST,DELETE /api/tasks/:id/delete`; `PATCH /api/tasks/:id/status`; `GET /api/colonies` | deklarasi `peran=['member'], scope=['koloni']` (`task.py:149,211,285,354,376`; `koloni.py:10`; `colonies.py:747`) |
| Controller | `task.py:149-409`; `koloni.py:10`; `dashboard.py:502`; `colonies.py:747-789` | `namlah_route` deny-by-default + guard `_can_manage` di handler |
| Model | `project.task`, `project.task.type`, `project.project`, `res.partner`, `x_namlah.membership`, `x_namlah.violin.elearning.*` (milestone) | `project.task` menyimpan kode koloni, actor, job kind, template, proof; rincian ACL: `perlu verifikasi` |
| Eksternal | tidak ada | Audit/event tetap di Odoo, bukan layanan luar |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/koloni/kanban` | `koloniCode` via klien | fase berisi `tasks[]` | `401/403` sesi/koloni |
| `GET /api/activity/koloni` | koloni dari actor/query | `events[]`/milestone | `401/403` |
| `GET /api/tasks/stages` | `koloniCode` opsional | `stages[]` berisi `stageCode` | `401/403` |
| `POST /api/tasks` | `title`, `koloniCode`, `projectId`, `assigneePartnerId`, `dueDate`, `stageCode`, `kind`, `templateCode` | `id` task | `400` validasi; `403` bukan ratu/admin atau lintas koloni |
| `PATCH /api/tasks/:id` | field yang diubah + `stageCode` opsional | `ok: true` | `403` role/scope; `404` task tidak ada |
| `POST,DELETE /api/tasks/:id/delete` | tanpa body | `ok: true` | `403` role/scope; `404` task tidak ada |
| `PATCH /api/tasks/:id/status` | `stageCode`, `proofStatus` opsional | status stage terbaru | `400` stage invalid; `403` scope; `409` proof belum terpenuhi (`perlu verifikasi` pesan pasti) |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: partner koloni dengan `x_namlah_is_koloni=True`, project beserta `project.task.type`, task dengan `x_namlah_koloni_code`, dan actor yang memiliki membership aktif untuk scope koloni.
- Parameter `ir.config_parameter`: tidak ada yang perlu disetel khusus untuk Kanban; flag keamanan mutasi `namlah.security.origin_check_enabled` dan `namlah.security.require_client_header` berlaku umum (`_decorators.py:91-95`).
- Layanan eksternal: tidak ada. Milestone e-learning dibaca dari Odoo; rute trip dibuka di `TripRouteScreen` dari data task yang sama.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `aktivitas_screen.dart:25-30,237-239,265-355,401-402,576,819-825,880,1745` |
| Klien | `katalog_lanjutan_komunitas.dart:293-447`; `api_contract.dart:243-270` |
| Route backend | `koloni.py:10`; `dashboard.py:502`; `task.py:149,211,285,354,376`; `colonies.py:747` |
| Model | `task.py:253-277` (penulisan `project.task` via `namlah_create_mission`), `task.py:404-409` (`namlah_set_stage`) |
| Commit terakhir terkait | `4b7a144` (commit terakhir yang menyentuh grup berkas Aktivitas) |
| Status | teruji sebagian |
| Smoke test | 2026-11-27 (read-only, akun admin; lihat [MENU-SMOKE](../MENU-SMOKE-2026-11-27.md)) — endpoint `activity/koloni` dan `tasks/stages` OK; aksi tulis task belum diuji. |

## 7. Gap, risiko & keputusan owner

- Selesai: alias lama `Misi Namlah` → layar ini sudah dihapus di root; `Misi Namlah`
  memakai `MisiScreen()` dan endpoint `/api/missions*` sendiri. Dokumentasi keduanya
  tidak lagi saling mewakili.
- Selesai: proof per stage sudah diimplementasikan di `namlah_project` dan diikat
  ke `project.task.type.x_namlah_required_proof` + `namlah_set_stage`. Stage `fold`
  ditolak selama proof `required`/`pending`; anggota tidak boleh memindah stage
  tanpa tugas aktif dan proof yang sah. Rujuk
  [`../SOP-GERAK-DATA.md`](../SOP-GERAK-DATA.md).
- Risiko yang tersisa: admin tanpa koloni perlu memilih koloni secara eksplisit;
  bila tidak, data Kanban dapat kosong. Stage bergantung pada task type Odoo;
  task yang tidak lagi ada menghasilkan `404`. Hapus bersifat arsip agar riwayat tetap ada.
- Catatan terbuka: pesan `409` dari `namlah_set_stage` perlu diverifikasi lagi saat
  smoke test write per role di root. Ini bukan lagi keputusan desain—aturannya sudah
  ditetapkan—melainkan verifikasi kontrak respons.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua role` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (buat, ubah, pindah stage, arsipkan, buka diskusi task).
- [ ] Origin/role jahat ditolak (`403`), termasuk admin yang mencoba scope koloni lain.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../SOP-GERAK-DATA.md`](../SOP-GERAK-DATA.md) — aturan mutasi, proof, dan akses record
- [`../GATE-MATRIX.md`](../GATE-MATRIX.md) — lapisan gate yang berlaku
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../NAMLAH-FIELDS-AUDIT-2026-11-17.md`](../NAMLAH-FIELDS-AUDIT-2026-11-17.md)
- [`misi-namlah.md`](misi-namlah.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/README.md`
