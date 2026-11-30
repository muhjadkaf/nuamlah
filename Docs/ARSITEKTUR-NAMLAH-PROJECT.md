# Arsitektur Modul Namlah Project — Konsolidasi Modifikasi Project Odoo

> **Catatan versi (26 Nov 2026):** angka versi modul di dokumen ini adalah catatan historis pada saat penulisan, **bukan sumber kebenaran**. Versi aktual: [`VERSIONS.md`](VERSIONS.md) (turunan `__manifest__.py`).


> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


> **Status: ADR-001 Accepted (22 Nov 2026); Fase 0–4 selesai & terverifikasi di DB (25 Nov 2026).**
> Dibuat 22 Nov 2026. Dokumen ini sengaja didahulukan sebelum refactor agar
> keputusan kepemilikan, kontrak, dan urutan migrasi disetujui dulu. Fase 1
> (Service API + hook + perbaikan bug event) sudah diimplementasikan, divalidasi,
> dan branch `feat/namlah-project-fase1` sudah digabung ke `master`. Fase 2–4
> sudah dieksekusi dan di-deploy (25 Nov 2026, `-u` sukses), termasuk
> pemindahan record rule Project dan CI guard kepemilikan.
> Lihat juga [`ADR-001-pemilik-modul-project.md`](ADR-001-pemilik-modul-project.md)
> dan README implementasi di `namlah-odoo-addons/namlah_project/README.md`.
>
> **Pembaruan alur kerja (2026-11-28):** pemisahan `Aktivitas`/`Misi Namlah`,
> katalog template, guard template/SOP, proof gate, dan kontrol akses record
> (`x_namlah.data_access`) berada di **checkout utama (root)** sebagai sumber
> kebenaran. Kontrak operasionalnya ada di
> [`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md) dan
> [`GATE-MATRIX.md`](GATE-MATRIX.md). Salinan mirror `namlah-work/` sudah
> **dihapus 28 Nov 2026** (commit `24f3c7a`; riwayat) — sumber sekarang root
> (`namlah-odoo-addons/`, `apps/`, `packages/`, `Docs/`, `scripts/`, `deploy/`),
> bukan mirror lama.

## Daftar isi

1. [Tujuan & ruang lingkup](#1-tujuan--ruang-lingkup)
2. [Prinsip desain](#2-prinsip-desain)
3. [Riwayat (kondisi awal sebelum Fase 1–4)](#3-riwayat-kondisi-awal-sebelum-fase-14)
4. [Arsitektur target (usulan)](#4-arsitektur-target-usulan)
5. [Alur misi end-to-end](#5-alur-misi-end-to-end)
6. [Rencana migrasi](#6-rencana-migrasi)
7. [Risiko & mitigasi](#7-risiko--mitigasi)
8. [Glosarium](#8-glosarium)
9. [Referensi](#9-referensi)

---

## 1. Tujuan & ruang lingkup

Namlah memakai `project` Odoo 20 sebagai **mission workflow layer**: setiap "misi"
(role request, gabung koloni, foto produk, antar ojek/jastip, transaksi kasir,
kurasi katalog) direpresentasikan sebagai `project.task`, dikelompokkan dalam
`project.project` per koloni/fungsi, dan bergerak lewat `project.task.type`.

Masalahnya: pengetahuan tentang "bagaimana misi bekerja" **tersebar** di banyak
addon. Perubahan kecil (misal menambah aturan proof) harus disentuh di beberapa
tempat, dan tiap modul punya cara sendiri mengubah stage/proof.

**Tujuan dokumen ini:**

- Memetakan secara lengkap di mana Namlah memodifikasi Project hari ini.
- Menetapkan **`namlah_project` sebagai pemilik tunggal** domain Project.
- Mendefinisikan **kontrak** (Service API + event + hook) yang dipakai semua konsumen.
- Memberikan **rencana migrasi bertahap** yang bisa dieksekusi tanpa downtime data.

**Ruang lingkup:** `project.project`, `project.task`, `project.task.type`,
`project.milestone`, menu/action Project, record rule Project, dan event
`misi.*`. Tidak mencakup desain ulang API Flutter, skema SOP bisnis, atau
perubahan pada model di luar domain Project.

---

## 2. Prinsip desain

| # | Prinsip | Artinya dalam praktik |
|---|---------|-----------------------|
| P1 | **Satu pemilik** | Semua schema, view, behavior, event, dan aturan akses Project tinggal di `namlah_project`. Modul lain hanya konsumen. |
| P2 | **Service API, bukan override tersebar** | Konsumen tidak boleh `write()` langsung ke `stage_id`/`x_namlah_proof_status`. Mereka memanggil method `namlah_*` yang disediakan pemilik. |
| P3 | **Efek samping lewat hook** | WhatsApp/Telegram tidak override `write()` lagi; mereka berlangganan `_namlah_on_mission_event()`. |
| P4 | **Konfigurasi lifecycle di satu tempat** | Daftar `step_code`, `required_proof`, stage terminal, dan pemetaan status ada di satu file/data milik `namlah_project`. |
| P5 | **Versi kontrak** | Menambah field/method boleh; mengubah atau menghapus field/event/method wajib lewat ADR baru. |

---

## 3. Riwayat (kondisi awal sebelum Fase 1–4)

> **Riwayat, bukan kondisi aktual.** Bagian ini adalah snapshot kondisi awal
> (22 Nov 2026) yang sengaja dipertahankan sebagai jejak keputusan dan alasan
> refactor. Status aktual ada di ringkasan di atas (ayat 9–24) dan hasil Fase 2–4
> di [§6 Rencana migrasi](#6-rencana-migrasi): `write()` langsung serta context
> `namlah_force_fold` di luar owner sudah dipindah ke Service API; **baca** lintas
> modul diizinkan, penulisan field domain konsumen tercatat di allowlist.

### 3.1 Peta ketergantungan & titik modifikasi (riwayat)

```mermaid
flowchart TB
    ODOO["Odoo project / mail / sale"]

    subgraph CORE["namlah_core — field bersama"]
        CF["project_* fields<br/>x_namlah.event"]
    end

    subgraph OWNER["namlah_project — perilaku inti"]
        NP["guard fold + compute validation<br/>event misi.* + menu Misi Namlah"]
    end

    subgraph SCATTER["Modifikasi Project di modul lain"]
        NV["namlah_views<br/>6 view inheritance"]
        WB["namlah_web_backend<br/>company_id + record rule"]
        WA["namlah_whatsapp<br/>write() override + view"]
        TG["namlah_telegram<br/>write() override + view"]
        CT["namlah_catalog<br/>project/task kurasi + view"]
        API["namlah_api + portal_*<br/>create/write langsung"]
        JS["namlah_jastip<br/>create task driver"]
    end

    ODOO --> CORE
    CORE --> OWNER
    CORE --> SCATTER
    OWNER --> SCATTER
    SCATTER -.->|"write()/field/view Project"| ODOO
```

**Angka kondisi awal (riwayat):**

- **10** deklarasi `_inherit = 'project.*'` tersebar di **6 modul**.
- **10** `ir.ui.view` dengan `inherit_id` ke view `project.*` tersebar di **5 modul**.
- **3** override `write()` pada `project.task` yang saling berurutan:
  `namlah_project` → `namlah_whatsapp` → `namlah_telegram` (urutan bergantung urutan install).
- **3** record rule Project dimatikan dan diganti di `namlah_web_backend`.

### 3.2 Inventarisasi titik modifikasi

| Kepentingan | Modul | File | Bentuk modifikasi |
|-------------|-------|------|-------------------|
| Field scope/aktor/proof/foto/driver | `namlah_core` | `models/project_task.py`, `project_project.py`, `project_task_type.py`, `project_milestone.py` | `_inherit` + field `x_namlah_*` |
| Event log | `namlah_core` | `models/x_namlah_event.py` | Model `x_namlah.event` + `_sync_outbox()` |
| Tampilan Namlah | `namlah_views` | `views/project_views.xml` | 6 view inheritance (project/task/type/milestone) |
| Perilaku misi | `namlah_project` | `models/project_task.py`, `views/menu_views.xml` | guard fold, compute, event publish, menu, badge |
| Scope multi-company | `namlah_web_backend` | `models/project_project.py`, `security/restrictions.xml` | override `_compute_company_id`, ganti 3 record rule |
| Notifikasi WA | `namlah_whatsapp` | `models/project_task.py`, `views/project_task_views.xml` | override `write()`, tombol "Kabari WA" |
| Notifikasi Telegram | `namlah_telegram` | `models/project_task.py`, `views/sale_order_views.xml` | override `write()`, tombol "Kabari Telegram" |
| Alur role & gabung koloni | `namlah_api` | `controllers/roles.py`, `kolonies.py` | create task + write stage/proof di controller |
| Alur foto produk | `namlah_api` | `controllers/phototasks.py` | create task + submit/approve proof |
| Alur driver/ojek | `namlah_api` | `controllers/driver.py`, `transport_app.py` | create task + stage step + proof |
| Alur kasir | `namlah_api` | `controllers/cashier.py` | task tetap per kasir + relasi SO |
| Update status generik | `namlah_api` | `controllers/task.py` | `PATCH /api/tasks/<id>/status`, `POST .../proof` |
| Portal Ratu/Driver/Kasir | `namlah_portal_ratu`, `namlah_portal_driver`, `namlah_portal_kasir` | `controllers/main.py` | Write stage/proof langsung versi server-render |
| Kurasi katalog | `namlah_catalog` | `models/project_project.py`, `project_task.py`, `product_submission.py`, `views/project_task_views.xml` | project+stage otomatis, tombol Terbit/Tolak, view |
| Jastip | `namlah_jastip` | `models/jastip_config.py` | create SO + task driver dengan proof wajib |

### 3.3 Masalah yang ditemukan

1. **Tidak ada satu titik untuk aturan lifecycle.** Logika "stage berubah → proof
   jadi required / submitted / approved" ditulis ulang di
   `namlah_api/controllers/task.py:80-93`, `driver.py:202-206`, `roles.py:254-257`,
   `phototasks.py:398-402`, dan portal counterpart-nya.
2. **Override `write()` bertumpuk.** `namlah_project`, `namlah_whatsapp`, dan
   `namlah_telegram` masing-masing menyimpan snapshot `stage_id`/`user_ids`
   lama dan membandingkannya sendiri. Biaya perubahan aturan = 3 file.
3. **Field Project tinggal di `namlah_core`.** Akibatnya modul yang hanya butuh
   field Project tetap menarik `namlah_core`, dan `namlah_core` sendiri tetap
   depends `project` (`__manifest__.py:23`).
4. **Dependensi konsumen ke Odoo, bukan ke pemilik.** `namlah_api`,
   `namlah_whatsapp`, `namlah_portal_driver`, `namlah_portal_ratu` langsung
   `depends: ['project']`, bukan `namlah_project` — sehingga kontrak Namlah tidak
   dijamin terpasang.
5. **View form task ditimpa 5 modul** (`namlah_views`, `namlah_whatsapp`,
   `namlah_telegram`, `namlah_catalog`, dan `namlah_project` untuk list).
   Urutan `inherit_id` menentukan posisi tombol; mudah konflik saat ada update.
6. **Aturan akses Project di luar pemilik.** Record rule ada di
   `namlah_web_backend/security/restrictions.xml:16-44`, padahal itu bagian dari
   kontrak domain Project.
7. **Bug senyap (✅ diperbaiki Fase 1):** `namlah_project/models/project_task.py`
   dulu membaca `task.x_namlah_asal` (field tidak ada) **dan** menulis `x_waktu`
   dengan string ISO `'2026-11-22T00:00:00Z'` yang ditolak `fields.Datetime`
   Odoo 20. Karena `_namlah_publish_event()` dulu `except: pass`, **semua event
   `misi.*` gagal dibuat tanpa jejak error**. Sekarang memakai
   `task.x_namlah_source_app`, `_now_utc()` (naive UTC), dan
   `_logger.exception()`.
   Bug ketiga yang ditemukan saat uji XML-RPC: event memakai `company_id` default
   user service (`uid=2` → PT Lokal Karya Bakti), sehingga **tidak terlihat**
   oleh user koloni/Ratu yang company-nya berbeda lewat restriction
   `Namlah: multi-company (event)`. Sekarang event mewarisi `task.company_id`.
8. **Event dulu belum dikonsumsi (✅ RESOLVED).** `x_namlah.event` kini dibaca
   lewat `GET /api/activity/templates/<id>/audit` untuk `membership.*` dan
   lewat `GET /api/activity/access`/`check` untuk jejak akses; feed
   `/api/activity` tetap memakai cache. Catatan historis dibiarkan agar jelas
   bahwa endpoint audit adalah penutup gap ini, bukan desain baru.

---

## 4. Arsitektur target (usulan)

> Fase 1–4 sudah dieksekusi dan terverifikasi (lihat ringkasan status di atas
> dan [§6](#6-rencana-migrasi)); tabel "target" di bawah dibaca sebagai kontrak
> yang berlaku sekarang, bukan rencana yang masih menunggu implementasi.
>
> **ADR-002 §11.1 (30 Nov 2026):** `company_id`/restriction multi-company yang
> disebut di bawah adalah satu-ledger/transitional (§7.5, sunset 2026-12-31),
> bukan definisi koloni. Koloni aktif = `hr.department` + `x_namlah_koloni_code`
> + membership `active`; tidak ada company per koloni.

### 4.1 Layer & kepemilikan

```mermaid
flowchart TB
    L0["L0 — Odoo: project, mail, sale, account"]

    L1["L1 — namlah_core<br/>vocab non-Project (partner/user/sale)<br/>+ model x_namlah.event (audit outbox)"]

    L2["L2 — namlah_project (OWNER)<br/>schema Project · views Project · lifecycle<br/>Service API · event misi.* · hook · record rule · menu"]

    L3["L3 — Konsumen<br/>namlah_api · namlah_portal_* · namlah_catalog<br/>namlah_jastip · namlah_whatsapp · namlah_telegram · namlah_web_backend"]

    L0 --> L1 --> L2 --> L3
    L3 -.->|"WAJIB lewat Service API + hook"| L2
```

**Perubahan struktural terhadap kondisi awal (Riwayat §3):**

| Pindah dari | Ke | Catatan |
|-------------|----|---------|
| `namlah_core/models/project_*.py` (4 file field) | `namlah_project/models/` | Nama field & kolom DB tetap sama |
| `namlah_views/views/project_views.xml` | `namlah_project/views/project_views.xml` | XML ID baru; lama dijadiakan alias `noupdate` |
| `namlah_web_backend/models/project_project.py` | `namlah_project/models/project_project.py` | `_compute_company_id` jadi milik owner |
| `namlah_web_backend/security/restrictions.xml` (3 rule Project) | `namlah_project/security/project_rules.xml` | Rule model `x_namlah.*` tetap di web_backend |
| 3 override `write()` WA/TG | `namlah_project` hook `_namlah_on_mission_event()` | WA/TG tinggal override hook |
| Menu `Aktivitas` dan `Misi Namlah` | `namlah_project/views/menu_views.xml` | Dua action/menu berbeda; lihat [`RENCANA-PEMISAHAN-AKTIVITAS-MISI.md`](RENCANA-PEMISAHAN-AKTIVITAS-MISI.md) |

`namlah_core` **tetap** bergantung ke `project` karena `x_namlah.event` punya
`x_task_id = Many2one('project.task')`. Itu tidak masalah: yang dipindahkan adalah
*kepemilikan field Project*, bukan referensi ke model Project.

### 4.2 Matriks kepemilikan

| Artefak | Pemilik | Konsumen boleh |
|---------|---------|----------------|
| Field `x_namlah_*` di `project.*` | `namlah_project` | Membaca, mengirim nilai lewat Service API |
| View `project.*` | `namlah_project` | Menambah tombol via **satu** `project_task_form2_namlah_<modul>` dengan `priority` terurut |
| Guard stage fold | `namlah_project` | Tidak boleh menimpa; lewat `namlah_set_stage(force=True, reason=...)` saja. `namlah_force_fold` dilarang di luar owner |
| Event `misi.*` | `namlah_project` | Publish hanya lewat method owner; konsumsi lewat hook |
| Record rule Project | `namlah_project` | Tidak boleh menimpa |
| Konstanta `step_code`/`required_proof` | `namlah_project/models/mission_lifecycle.py` | Import konstanta, jangan hardcode string |

**Pemisahan menu (hasil wawancara owner 2026-11-27, diterapkan di root):**
`Aktivitas` dan `Misi Namlah` adalah dua menu dengan fungsi dan domain berbeda,
bukan alias. `Aktivitas` = penugasan yang dibuat dan ditetapkan Ratu/admin;
`Misi Namlah` = penugasan berbasis `x_namlah_role_code` (kurir/surveyor/driver/
kasir), dengan `x_namlah_plan_code` sebagai metadata opsional. Action
`action_namlah_missions` sudah memakai domain `roleCode`, bukan `plan_code`.
Keduanya tetap dimiliki `namlah_project`. Alias klien `Misi Namlah` →
`AktivitasScreen` **sudah dihapus**; launcher membuka `MisiScreen()` dan route
`/api/missions*` aktif di root. Katalog template program kerja dimiliki platform
pusat dan diakses Ratu lewat tab di `Aktivitas`; jenis template menentukan hasil
(aktivitas atau misi per role). Guard template level 1 (semua mutasi) dan level 2
(tugas aktif untuk pelaksanaan lapangan) aktif di root; proof per stage diikat di
`namlah_project`; akses record harus berasal dari tugas aktif atau grant
`x_namlah.data_access`, dengan jalur ketiga berupa pembatalan pengajuan
`requested` milik sendiri oleh member. Detail dan bukti ada di
[`RENCANA-PEMISAHAN-AKTIVITAS-MISI.md`](RENCANA-PEMISAHAN-AKTIVITAS-MISI.md),
[`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md), dan
[`GATE-MATRIX.md`](GATE-MATRIX.md).

### 4.3 Kontrak Service API (✅ diimplementasikan Fase 1)

```python
# namlah_project/models/mission_service.py — milik owner

@api.model
def namlah_create_mission(self, vals):
    """Buat task dengan default scope (koloni/template/plan), validasi, + event misi.dibuat."""

def namlah_assign(self, user_ids, actor=None):
    """Set assignee (user_ids + x_namlah_assignee_ids) + event misi.diambil."""

def namlah_set_stage(self, stage_code, actor=None, proof_status=None,
                     force=False, reason=None):
    """Resolve stage dari x_namlah_sop_step_code, terapkan required_proof,
    jalankan guard fold, tulis event misi.selesai bila terminal.
    `force=True` wajib disertai `reason`."""

def namlah_submit_proof(self, status, note=None, actor=None):
    """Status proof valid: none|required|submitted|approved|rejected + catatan chatter."""

def namlah_decide_proof(self, approve, actor=None,
                        approve_stage_code=None, reject_stage_code=None):
    """Wrapper approve/reject: proof + mobile_status + stage terminal sekaligus."""

@api.model
def namlah_stage_for(self, step_code, project=None):
    """Satu-satunya resolver step_code -> project.task.type."""
```

Tujuh method struktural tambahan (`namlah_ensure_project`,
`namlah_patch_project`, `namlah_ensure_stage`, `namlah_patch_stage`,
`namlah_set_active`, `namlah_ensure_milestone`, dan penguatan
`namlah_set_stage(force=True, reason=...)`) didaftarkan sebagai daftar utama di
[`ADR-001`](ADR-001-pemilik-modul-project.md), amandemen 2026-11-28.

**Aturan pemakaian:**

- Semua controller API/portal memanggil Service API di atas untuk **mutasi inti
  misi** (create/stage/proof/assign/archive), bukan `write()` langsung.
  **Baca** lintas modul diizinkan; penulisan **field domain konsumen** (sale
  order, invoice, rating, akuntansi) dicatat sebagai pengecualian di allowlist
  checker per field + alasan.
- `namlah_set_stage(..., force=True, reason=...)` adalah **satu-satunya jalan
  resmi** menggantikan context `namlah_force_fold`; argumen `reason` wajib dan
  alasannya ditulis ke event. `namlah_force_fold` dilarang di luar
  `namlah_project` dan sekarang dijaga runtime scan + enforce oleh
  `scripts/check_project_owner.py` (CI `project-owner`). Rincian mode `warn`/
  `enforce` ada di [`GATE-MATRIX.md`](GATE-MATRIX.md).
- Method mengembalikan `self` agar bisa dirangkai, dan menaikkan `UserError`
  yang sama seperti guard saat ini.
- `namlah_set_stage()` **tidak menimpa** proof `submitted/approved/rejected`
  menjadi `required` (perbaikan Fase 1); stage ber-`required_proof` hanya
  menaikkan `none → required`. Tanpa ini, task yang sudah kirim proof akan
  diblokir guard saat dipindah ke stage terminal.
- **Gate yang mengapit Service API:** mutasi API lebih dulu lolos guard template
  level 1/2 di `namlah_api`, lalu proof di `namlah_project`, lalu akses record
  dari tugas aktif atau `x_namlah.data_access`. Ratu/admin boleh bypass hanya
  dengan alasan yang ditulis ke `x_namlah.event`. Rincian urutan ada di
  [`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md).

### 4.4 Kontrak event & hook

Event tetap ditulis ke `x_namlah.event` (append-only, `uid=2`, fail-silent),
tetapi field `x_asal` harus diambil dari sumber yang benar:

```python
'x_asal': (task.x_namlah_source_app or 'lokal.or.id')
```

| Event | Dipicu oleh | Kunci idempoten |
|-------|-------------|-----------------|
| `misi.dibuat` | `namlah_create_mission()` | `create_<task_id>` |
| `misi.diambil` | `namlah_assign()` saat assignee kosong → terisi | `assign_<task_id>_<uid>` |
| `misi.selesai` | `namlah_set_stage()` masuk stage `fold=True` | `stage_fold_<task_id>_<stage_id>` |

> **Fase 1:** ketiga event di atas sudah terbit dan terverifikasi. Hook sudah
> dipanggil owner setelah event berhasil ditulis, di dalam blok fail-silent
> `_namlah_publish_event()` — jadi exception di konsumen tidak membatalkan
> `write()` task.

Efek samping (WA/TG/dashboard) memakai **satu hook**:

```python
def _namlah_on_mission_event(self, event_type, payload):
    """Override di modul konsumen. Dipanggil owner AFTER commit-safe write."""
    return True
```

Dengan begitu `namlah_whatsapp` dan `namlah_telegram` tidak perlu lagi menyimpan
snapshot `old_stages`/`old_assignees` sendiri.

### 4.5 Aturan dependency

```python
# konsumen (contoh namlah_api)
'depends': ['namlah_project', ...]      # ✅ benar
'depends': ['namlah_core', 'project']   # ❌ lama, tidak menjamin kontrak misi
```

Daftar manifest yang perlu disesuaikan saat fase migrasi:
`namlah_api`, `namlah_whatsapp`, `namlah_telegram`, `namlah_portal_driver`,
`namlah_portal_ratu`, `namlah_web_backend`, `namlah_jastip`.

---

## 5. Alur misi end-to-end

> Urutan lengkap yang mengikat setiap mutasi (Login → AuthGate → dekorator
> peran/scope/CSRF → eLearning → template level 1 → tugas aktif level 2 → proof
> → akses record → audit → notifikasi) ada di
> [`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md). Diagram di bawah memfokuskan
> kepemilikan Service API dan event, bukan seluruh lapisan gate.

```mermaid
sequenceDiagram
    participant App as Flutter / Portal
    participant Ctrl as namlah_api / portal controller
    participant Owner as namlah_project (project.task)
    participant Ev as x_namlah.event
    participant Hook as Hook WA / Telegram

    App->>Ctrl: create misi / assign / proof / stage
    Ctrl->>Owner: namlah_create_mission(vals)
    Owner->>Owner: default scope + validasi + guard
    Owner->>Ev: misi.dibuat (append-only)
    Owner->>Hook: _namlah_on_mission_event("misi.dibuat", payload)

    App->>Ctrl: terima misi
    Ctrl->>Owner: namlah_assign(user_ids)
    Owner->>Ev: misi.diambil
    Owner->>Hook: notifikasi ke assignee baru

    App->>Ctrl: kirim proof
    Ctrl->>Owner: namlah_submit_proof("submitted")
    Owner->>Hook: update status ke Ratu

    App->>Ctrl: Ratu setujukan /Complete
    Ctrl->>Owner: namlah_set_stage("driver_done", force=False)
    Owner->>Owner: guard: proof_required? → tolak bila belum submitted
    Owner->>Ev: misi.selesai
    Owner->>Hook: notifikasi selesai
```

Contoh konkret yang sudah ada hari ini dan akan memakai kontrak ini:

- **Ojek/jastip:** `driver_waiting → driver_enroute → driver_done`
  (`proof='required'` sejak dibuat; `complete` mengirim proof + stage sekaligus).
- **Kurasi katalog:** `Diusulkan → Validasi Ratu → Terbit|Ditolak`
  (`Terbit` membuat/link `product.product`).
- **Role request:** stage pertama → stage terakhir + `proof='approved'|'rejected'`.
- **Foto produk:** `pending → submitted → approved|rejected` + 5 attachment gambar.

---

## 6. Rencana migrasi

> Prinsip: **tambah dulu, pindah belakangan**. Setiap fase bisa di-`-u` dan
> diuji sendiri; tidak ada fase yang mengubah kolom DB secara destruktif.

### Fase 0 — Dokumentasi & keputusan *(dokumen ini)*

- [x] Inventarisasi titik modifikasi.
- [x] Tetapkan pemilik & kontrak.
- [x] Review & setujui ADR-001 oleh owner teknis (Accepted 22 Nov 2026).

**Acceptance:** ✅ Terpenuhi — ADR berstatus `Accepted` sejak 22 Nov 2026.

### Fase 1 — Perkenalkan Service API di `namlah_project` ✅ SELESAI

- [x] Tambah `models/mission_service.py` berisi method `namlah_*` di atas.
- [x] Delegasi ke `create()`/`write()` owner — guard & event publish tetap
      terjadi tepat satu kali (tidak ada duplikasi di service layer).
- [x] Perbaiki bug `x_namlah_asal` → `x_namlah_source_app`.
- [x] Perbaiki bug `x_waktu`: string ISO `'...Z'` → `_now_utc()` (naive UTC).
      Ini akar masalah mengapa **semua** event dulu gagal dibuat.
- [x] Perbaiki bug `namlah_set_stage()` yang menimpa proof `submitted` → `required`.
- [x] Ganti `except: pass` dengan `_logger.exception()` agar kegagalan event
      terlihat di log.
- [x] Perbaiki `company_id` event → `task.company_id` (event koloni tidak lagi
      tersembunyi dari user koloni/Ratu oleh restriction multi-company).
- [x] Tambah hook `_namlah_on_mission_event()` (default `return True`).
- [x] Test XML-RPC `test_namlah_project_service.cjs` (butuh Odoo jalan + `ODOO_PASSWORD`).
- [x] Validasi `odoo shell` (SAVEPOINT + rollback): **12/12 pemeriksaan lulus**,
      tidak ada data tersimpan.

**Acceptance:** ✅ Terpenuhi tiga kali: validasi shell 12/12, XML-RPC 12/12
dengan akun admin `namlah@lokal.or.id`, dan XML-RPC 12/12 dengan akun bot
`bot@namlah.lokal.or.id` — semua setelah perbaikan `company_id` di-deploy dan
Odoo di-restart. Sebelum perbaikan itu akun bot hanya mendapat 7/12: event
terbukti dibuat, tetapi tersembunyi oleh restriction multi-company karena
`company_id`-nya PT Lokal Karya Bakti.

Catatan data lama: event yang sudah tersimpan sebelum perbaikan masih bertanda
PT Lokal Karya Bakti dan perlu backfill `company_id` dari
`x_task_id.company_id` bila ingin langsung terlihat oleh user koloni.

**Catatan deployment:** Odoo yang berjalan membaca addons dari
`<workspace>/namlah-odoo-addons`, sedangkan kode Fase 1 ada
di worktree ini. Perlu menyalin kode ke path aktif lalu restart Odoo (perubahan
Python saja cukup restart; tidak ada perubahan XML di Fase 1). Opsi lain:
`-u namlah_project` setelah kode disalin.

### Fase 2 — Pindahkan konsumen ke Service API & hook — ✅ SELESAI

- [x] `namlah_api/controllers/{task,roles,kolonies,phototasks,driver,transport_app,cashier}.py`
      memanggil method owner.
- [x] `namlah_portal_{ratu,driver,kasir}/controllers/main.py` mengikuti.
- [x] `namlah_whatsapp` & `namlah_telegram`: hapus override `write()`, override hook saja.
- [x] `namlah_catalog`, `namlah_jastip`, dan `namlah_telegram/services/cs_ai.py`:
      `namlah_create_mission()` / `namlah_set_stage()` / `namlah_decide_proof()`.
- [x] Update `depends` konsumen ke `namlah_project`.

**Acceptance:** ✅ Terpenuhi 22 Nov 2026 (branch `feat/namlah-project-fase2`).
Tidak ada lagi `write({'stage_id': ...})` / `write({'x_namlah_proof_status': ...})`
di luar `namlah_project` (diverifikasi grep). Status proof `pending` diresmikan
di Service API sebagai state "menunggu keputusan Ratu" (guard fold
memperlakukan `required`/`pending` sama-sama tidak boleh ditutup). Event
`misi.diambil` sekarang terbit untuk setiap assignee baru (bukan hanya kosong→terisi),
tetap idempoten. Validasi DB sementara worktree: instal modul Fase 2 `installed`,
API Service tersedia, guard fold pending OK, force butuh reason OK, hook WA/TG
terpicu pada event, `py_compile` lulus.

### Fase 3 — Pindahkan schema & view ke pemilik — ✅ SELESAI

- [x] Pindah 4 file field dari `namlah_core/models/` ke `namlah_project/models/`.
- [x] Pindah `namlah_views/views/project_views.xml` ke `namlah_project/views/`.
- [x] Gabungkan tombol WA/TG/Kurasi ke view task dengan `priority` eksplisit
      (project=16, WhatsApp=20, kurasi=30).
- [x] `-u namlah_core,namlah_project,namlah_views` (bukan uninstall/reinstall) —
      sukses 25 Nov 2026.

**Acceptance:** ✅ Terpenuhi 25 Nov 2026 setelah backup DB
(`<backup_dir>/backup-pre-fase3-20261125-090558.dump`) dan
`-u namlah_core,namlah_project,namlah_views --stop-after-init` lewat service
(exit 0, tanpa ERROR/CRITICAL; service kembali `Running`).

- `ir.model.fields`: seluruh field `x_namlah_*` **dan** `x_lokal_wilayah_code`
  pada `project.project`, `project.task`, `project.task.type`, dan
  `project.milestone` ber-module **`namlah_project`** (61 field).
- Field domain lain tetap di pemiliknya: `x_namlah_is_kurasi` →
  `namlah_catalog`; `x_namlah_is_pinjam` + `x_namlah_pinjam_*` →
  `namlah_pinjam`; field akuntansi (`x_namlah_accrual_move_id`,
  `x_namlah_rekap_date`, `x_namlah_revenue_move_id`) → `namlah_accounting`.
- Kolom fisik utuh: `project_project` 6, `project_task` 44,
  `project_task_type` 5, `project_milestone` 4.
- Tidak ada sisa xmlid `ir.ui.view` model Project milik `namlah_views`;
  semua view Project aktif dimiliki `namlah_project` (tanpa duplikasi tab/tombol).

### Fase 4 — Pindahkan aturan akses & bersihkan — ✅ SELESAI

- [x] Pindah 3 record rule Project ke `namlah_project/security/project_rules.xml`
      (termasuk deaktivasi rule bawaan `project.*_comp_rule`), 25 Nov 2026.
- [x] Biarkan rule `x_namlah.*` di `namlah_web_backend`.
- [x] Hapus `namlah_views/views/project_views.xml` (25 Nov 2026, setelah `-u`
      Fase 3 sukses dan dipastikan tidak ada xmlid Project tersisa di modul itu).
- [x] Hapus stub kosong `namlah_core/models/project_*.py` + import-nya.
- [x] Perbarui README modul (`namlah_project/README.md`) & indeks `Docs/`
      (25 Nov 2026).
- [x] Tambah CI guard `scripts/check_project_owner.py` (job `project-owner` di
      `.github/workflows/ci.yml`): modul di luar `namlah_project` yang
      `_inherit` `project.*` harus terdaftar di `ALLOWLIST` beserta alasan.
      Allowlist awal: `namlah_catalog`, `namlah_pinjam`, `namlah_accounting`,
      `namlah_api`, `namlah_web_backend`, `namlah_whatsapp`, `namlah_telegram`,
      `pandu_abi_prokercab`.

**Acceptance:** ✅ Terpenuhi 25 Nov 2026 — rule Project dimiliki
`namlah_project` (rule lama `namlah_web_backend.restrict_project_*` dihapus
lewat `migrations/20.0.4.0.0/post-migration.py`); CI guard lulus dan gagal pada
uji negatif modul baru; `_inherit = 'project.*'` di luar owner hanya pada modul
yang terdaftar. Field domain khusus konsumen (`x_namlah_pinjam_*` di
`namlah_pinjam`, field akuntansi di `namlah_accounting`, `x_namlah_is_kurasi` di
`namlah_catalog`) tetap di modulnya karena itu domain masing-masing, bukan
schema inti Project.

---

## 7. Risiko & mitigasi

| Risiko | Dampak | Mitigasi |
|--------|--------|----------|
| Urutan override `write()` berubah saat migrasi | Notifikasi dobel/hilang | Fase 2 memindahkan WA/TG ke hook sebelum field dipindah |
| `ir.model.fields` berpindah modul | Field hilang saat modul lama di-uninstall | Migrasi dengan `-u`, bukan reinstall; jangan uninstall `namlah_core` di environment produksi |
| View `inherit_id` lama tidak lagi ditemukan | Error saat update modul | Simpan XML ID lama sebagai record `noupdate='1'` yang me-ref view baru |
| Controller lupa pakai Service API | Aturan lifecycle kembali tercerber | CI grep + runtime scan `env['project.*']` (warn untuk baca, enforce untuk tulis) + code review checklist |
| Event gagal karena field/format salah | Audit log kosong | ✅ Fase 1: `x_namlah_source_app` + `_now_utc()` + `_logger.exception()` + test eksplisit |
| `namlah_force_fold` dipakai sembarangan | Proof wajib bisa dilewati | Dilarang di luar owner; satu-satunya jalan `namlah_set_stage(force=True, reason=...)`; enforce CI `project-owner` |

---

## 8. Glosarium

| Istilah | Arti |
|---------|------|
| **Misi** | Satu `project.task` yang mewakili pekerjaan Namlah (bukan sekadar todo) |
| **Koloni** | Unit organisasi = `hr.department` + `x_namlah_koloni_code` + membership `active` (ADR-002 §11.1; **bukan** `company_id`/company per koloni) |
| **Semut-ID** | Identitas aktor (`x_namlah_semut_id`), bukan user Odoo |
| **Plan code** | `x_namlah_plan_code`, ID misi yang dipakai sebagai kunci lookup/idempotensi |
| **Template code** | `x_namlah_template_code`, jenis alur kerja (role-request, driver_jobs, dll.) |
| **Step code** | `x_namlah_sop_step_code` di stage, dipakai API sebagai `stageCode` |
| **Proof** | Bukti (foto/catatan); `required` memblokir stage terminal sampai `submitted` |
| **Fold** | `stage_id.fold = True` = stage akhir/terminal |
| **Needs validation** | Computed flag dari nama stage (validasi/review/laporan/approval) |

---

## 9. Referensi

- Implementasi saat ini: `namlah-odoo-addons/namlah_project/models/project_task.py`
- Service API Fase 1: `namlah-odoo-addons/namlah_project/models/mission_service.py`
- README modul: `namlah-odoo-addons/namlah_project/README.md`
- Keputusan: [`ADR-001-pemilik-modul-project.md`](ADR-001-pemilik-modul-project.md)
- Pemisahan menu: [`RENCANA-PEMISAHAN-AKTIVITAS-MISI.md`](RENCANA-PEMISAHAN-AKTIVITAS-MISI.md)
- SOP gerak data: [`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md)
- Matriks gate: [`GATE-MATRIX.md`](GATE-MATRIX.md)
- Field vocabulary: `namlah-odoo-addons/namlah_project/models/project_task.py`
  (definisi field juga di `project_project.py`, `project_task_type.py`,
  `project_milestone.py` dalam modul yang sama)
- Tampilan: `namlah-odoo-addons/namlah_project/views/project_views.xml`
- Scope: `namlah-odoo-addons/namlah_project/security/project_rules.xml`
  (rule `x_namlah.*` tetap di `namlah_web_backend/security/restrictions.xml`)
- Kontrak API aktual: `namlah-odoo-addons/namlah_api/controllers/task.py`
- Smoke test: `namlah-odoo-addons/test_namlah_project.cjs`,
  `namlah-odoo-addons/test_namlah_project_service.cjs` (Fase 1),
  `namlah-odoo-addons/verify_project_api.py`
- Spesifikasi API publik (bukan kontrak produksi): repo `muhjadkaf/namlah-spec`
