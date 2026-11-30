# `namlah_project` — Pemilik Domain Project Namlah

> Versi manifest aktual: `20.0.5.0.0` · License LGPL-3 · Author Lokalmart
> Depends: `namlah_core`, `project`

Modul ini mengubah aplikasi **Project Odoo** menjadi *mission workflow layer*
Namlah. Satu `project.task` = satu **misi** (role request, gabung koloni, foto
produk, antar ojek/jastip, kasir, kurasi katalog).

**Posisi dalam arsitektur:** modul ini adalah **pemilik** seluruh modifikasi
Namlah terhadap `project.project`, `project.task`, `project.task.type`, dan
`project.milestone`. Lihat
[`Docs/ARSITEKTUR-NAMLAH-PROJECT.md`](../../Docs/ARSITEKTUR-NAMLAH-PROJECT.md)
dan [`ADR-001`](../../Docs/ADR-001-pemilik-modul-project.md).

---

## Status implementasi

| Bagian | Kondisi |
|--------|---------|
| Guard stage lipat | ✅ Aktif |
| `x_namlah_needs_validation` | ✅ Aktif |
| Event `misi.*` + `x_namlah.event` | ✅ Aktif — perbaikan Fase 1 (belum dikonsumsi API) |
| Menu **Misi Namlah** + badge list | ✅ Aktif |
| Service API `namlah_*` | ✅ Aktif (Fase 1) — `models/mission_service.py` |
| Hook `_namlah_on_mission_event()` | ✅ Aktif (Fase 1) — default `return True` |
| Field Project pindah dari `namlah_core` | ✅ Aktif (Fase 3, 25 Nov 2026) |
| View Project pindah dari `namlah_views` | ✅ Aktif (Fase 3, 25 Nov 2026) |
| Record rule Project pindah dari `namlah_web_backend` | ✅ Aktif (Fase 4, 25 Nov 2026) |
| Konfigurasi membership template (ADR-002) | ✅ Aktif (20.0.5.0.0, 30 Nov 2026) |

---

## ADR-002 — katalog template sebagai konfigurasi membership

`x_namlah.work.template` (katalog pusat Sarang Semut, ADR-001) kini menentukan
alur aktivasi anggota/koloni lewat `x_membership_required`,
`x_membership_fee_mode`, `x_course_code`, `x_approval_mode`,
`x_membership_months` (default 12), `x_creates_department`, dan
`x_koloni_role_code` (default `ratu`). Empat template alur keanggotaan
(`AKT-SEMUT-BARU-01`, `MIS-SEMUT-BARU-01`, `MIS-KASIR-ID-01`,
`MIS-AGEN-ID-01`) sudah diisi nilainya tanpa mengubah kode lama.

Relasi `x_namlah.membership.x_template_id` didefinisikan di modul ini
(`models/x_namlah_membership.py`) supaya `namlah_core` tidak bergantung pada
modul project. Migration `20.0.5.0.0` mengisi nilai template yang sudah ada
dan bisa dijalankan ulang dengan aman.

---

## Apa yang dilakukan modul ini (aktif hari ini)

### 1. Guard stage terminal

Task **tidak bisa** masuk stage dengan `fold=True` selama
`x_namlah_proof_status == 'required'`. Berlaku di `create()` dan `write()`.

```python
# Diblokir
task.write({'stage_id': stage_selesai.id})   # proof masih required

# Diperbolehkan
task.with_context(namlah_force_fold=True).write({'stage_id': stage_selesai.id})
```

Context `namlah_force_fold=True` hanya untuk aksi khusus Ratu/Admin dan
sebaiknya dicatat alasannya.

### 2. Badge "Perlu Validasi"

`x_namlah_needs_validation` (computed, tidak stored) bernilai `True` bila nama
stage mengandung `validasi`, `review`, `laporan`, atau `approval`.
Ditampilkan sebagai kolom opsional `Validasi?` di list view task.

Daftar kata kunci ada di konstanta `_VALIDATION_STAGE_HINTS` — **jangan**
duplikasi di modul lain.

### 3. Event log `misi.*`

Ditulis ke `x_namlah.event` (append-only, service env `uid=2`, fail-silent):

| Event | Pemicu | Kunci idempoten |
|-------|--------|-----------------|
| `misi.dibuat` | `create()` dengan `x_namlah_koloni_code` | `create_<id>` |
| `misi.diambil` | `user_ids` kosong → terisi | `assign_<id>_<uid>` |
| `misi.selesai` | masuk stage `fold=True` | `stage_fold_<id>_<stage>` |

> ✅ **Perbaikan Fase 1.** Dulu event selalu gagal dibuat secara senyap karena
> dua bug: `x_asal` membaca `task.x_namlah_asal` (field tidak ada) dan `x_waktu`
> memakai string ISO `'2026-11-22T00:00:00Z'` yang ditolak `fields.Datetime`
> Odoo 20. Sekarang memakai `task.x_namlah_source_app` dan `_now_utc()` (naive
> UTC), serta `_logger.exception()` menggantikan `except: pass`.
>
> Bug ketiga: `company_id` event dulu memakai default user service (`uid=2` →
> PT Lokal Karya Bakti), sehingga event misi koloni tidak terlihat oleh Ratu/user
> koloni lewat restriction multi-company. Sekarang event mewarisi
> `task.company_id`. Event lama masih perlu backfill `company_id` dari misinya.

### 4. Menu & view

- **Project ▸ Misi Namlah** — semua task dengan `x_namlah_plan_code != False`,
  `view_mode = kanban,list,form`, `group_by = stage_id`, untuk `project.group_project_user`.
- Kolom `Validasi?` ditambahkan ke `project.project_task_view_tree_main_base`.

### 5. Service API & hook (Fase 1)

Semua modul konsumen wajib memanggil method di `models/mission_service.py`,
bukan `write()` langsung:

| Method | Fungsi |
|--------|--------|
| `namlah_create_mission(vals)` | Buat misi + validasi proof + event `misi.dibuat` |
| `namlah_assign(user_ids, actor=None)` | Set assignee; event `misi.diambil` hanya sekali (idempoten) |
| `namlah_set_stage(stage_code, actor=None, proof_status=None, force=False)` | Resolve step_code → stage, guard fold, event `misi.selesai` |
| `namlah_submit_proof(status, note=None, actor=None)` | Update proof + catatan chatter |
| `namlah_decide_proof(approve, actor=None, approve_stage_code=None, reject_stage_code=None)` | Approve/reject + stage terminal |
| `namlah_stage_for(step_code, project=None)` | Resolver `step_code` → `project.task.type` |

Service layer **mendelegasikan** ke `create()`/`write()` milik owner, jadi guard
dan event publish terjadi tepat satu kali. Efek samping (WA/Telegram/dashboard)
cukup override `_namlah_on_mission_event(event_type, payload)`; hook dipanggil
owner setelah event berhasil ditulis dan berada di dalam blok fail-silent, jadi
exception konsumen tidak membatalkan `write()`.

---

## Kontrak untuk modul lain (wajib dibaca sebelum menambah kode)

### ✅ Lakukan

- Tambahkan `'namlah_project'` ke `depends` modul Anda.
- Panggil Service API milik owner (`models/mission_service.py`).
- Untuk notifikasi, override `_namlah_on_mission_event()`.
- Gunakan konstanta `step_code` dari `namlah_project`, bukan string literal.

### ❌ Jangan

- Menimpa `_compute_x_namlah_needs_validation()` atau guard fold.
- Menulis `stage_id` + `x_namlah_proof_status` langsung dari controller
  (nanti dipindahkan ke `namlah_set_stage()` / `namlah_decide_proof()`).
- Menambah `_inherit = 'project.task'` dengan override `write()` baru.
- Menambah `ir.ui.view` dengan `inherit_id = project.view_task_form2` tanpa
  koordinasi — ada 5 view yang saat ini menimpa form task.
- Menonaktifkan/menambah record rule `project.*` di modul lain — deaktivasi rule
  bawaan dan rule ketat kini menjadi tanggung jawab modul ini (Fase 4).

---

## Referensi field yang dipakai lintas modul

Didefinisikan di modul ini (`models/project_task.py`, `project_project.py`,
`project_task_type.py`, `project_milestone.py`) sejak Fase 3 — bukan lagi di
`namlah_core`:

| Kelompok | Field |
|----------|-------|
| Scope | `x_namlah_koloni_code`, `x_lokal_wilayah_code`, `x_namlah_source_app`, `x_namlah_template_code`, `x_namlah_plan_code` |
| Aktor | `x_namlah_semut_id`, `x_namlah_role_code`, `x_namlah_actor_partner_id`, `x_namlah_actor_user_id` |
| Status | `x_namlah_mobile_status` (default `draft`), `x_namlah_proof_status` (default `none`) |
| Relasi | `x_namlah_sale_order_id`, `x_namlah_sop_article_id`, `x_namlah_assignee_ids` |
| Foto produk | `x_namlah_product_id`, `x_namlah_photo_kind`, `x_namlah_surveyor_*`, `x_namlah_store_partner_id`, `x_namlah_barcode`, `x_namlah_price`, `x_namlah_photo_notes` |
| Driver | `x_namlah_job_kind`, `x_namlah_fare`, `x_namlah_pickup`, `x_namlah_dropoff`, `x_namlah_passenger`, `x_namlah_*_lat/lng`, `x_namlah_distance_m`, `x_namlah_duration_s`, `x_namlah_payment_method`, `x_namlah_earnings`, `x_namlah_*_rating` |

Stage (`project.task.type`): `x_namlah_sop_step_code`, `x_namlah_required_proof`,
`x_namlah_sop_article_id`, `x_namlah_checklist_json`, `x_namlah_mobile_hint`.

---

## Cara menguji

```powershell
# Uji guard + compute (butuh Odoo jalan + ODOO_PASSWORD)
cd apps\namlah_app
$env:ODOO_PASSWORD = "<password xmlrpc>"
node ..\..\namlah-odoo-addons\test_namlah_project.cjs

# Uji Service API Fase 1 (guard, event, idempotensi, force, decide_proof)
node ..\..\namlah-odoo-addons\test_namlah_project_service.cjs

# Uji scope/keamanan endpoint Project
python ..\..\namlah-odoo-addons\verify_project_api.py
```

`test_namlah_project.cjs` membuat project + task uji, memastikan task dengan
`proof='required'` ditolak masuk stage fold, lalu membersihkan data uji.
`test_namlah_project_service.cjs` menguji 12 skenario Service API (sudah
divalidasi lewat `odoo shell` dengan SAVEPOINT + rollback sebelum script
XML-RPC dibuat).

---

## Daftar file

```
namlah_project/
├── __manifest__.py
├── __init__.py
├── migrations/
│   ├── 20.0.4.0.0/post-migration.py  # hapus rule lama namlah_web_backend (Fase 4)
│   └── 20.0.5.0.0/post-migration.py  # backfill konfigurasi membership template (ADR-002)
├── models/
│   ├── __init__.py
│   ├── project_task.py          # guard, compute, event publish + hook call (aktif)
│   ├── project_project.py       # field x_namlah_* / x_lokal_wilayah_code (Fase 3)
│   ├── project_task_type.py     # field SOP/checklist stage (Fase 3)
│   ├── project_milestone.py     # field x_namlah_* milestone (Fase 3)
│   ├── mission_service.py       # Service API Fase 1 + hook default
│   ├── work_template.py         # katalog + konfigurasi membership (ADR-002)
│   └── x_namlah_membership.py   # x_template_id tanpa circular dependency
├── data/
│   └── work_templates.xml       # seed katalog + view/action Template Membership
├── security/
│   └── project_rules.xml        # rule multi-company project.* (Fase 4)
└── views/
    ├── project_views.xml        # inherit view Project form/list/kanban (Fase 3)
    └── menu_views.xml           # action Misi Namlah + kolom badge
```

Status migrasi: **Fase 0–4 selesai** (Fase 3–4 di-`-u` dan diverifikasi di DB
pada 25 Nov 2026). CI guard `scripts/check_project_owner.py` menjaga agar tidak
ada modul baru yang menyentuh `project.*` tanpa terdaftar — lihat
`Docs/ARSITEKTUR-NAMLAH-PROJECT.md` §6.
