# Audit Field Odoo Namlah — Skema & Pemetaan Workflow (17 Nov 2026)

Inventaris & analisis **seluruh field kustom Namlah** di instance Odoo 20 (`namlah-odoo-addons`,

`lokalmart_company`): **~410 field definisi (±399 field + 11 override) di 24 model kustom**,
mapping ke workflow Namlah, dan daftar field yang tidak/hampir tidak berguna.

> Bahan mentah (tidak di-commit): `%TEMP%\opencode\inventory_fields.md` (per modul/model + tipe)
> dan `%TEMP%\opencode\usage_python_xml.md` (pemakaian per field, bucket views/controllers/
> services/models/scripts/dart/js/csv). Hitungan usage di dokumen ini = **upper bound** untuk
> nama generik (`name`, `state`, dst.), presisi untuk prefix `x_namlah_*`/`x_lokal*`.
> Definisi tidak dihitung sebagai pemakaian. Script `verify_local_odoo.cjs` & `seed_*.cjs`
> dihitung terpisah (harness pilot) — field yang hanya muncul di sana ditandai tersendiri.

> **Addendum 2026-11-28 (status terkini, menggantikan catatan historis di bawah):**
> `x_namlah.event` **tidak lagi rusak senyap**. Perbaikan Fase 1 `namlah_project`
> memakai `x_namlah_source_app`, `_now_utc()`, `_logger.exception()`, dan
> `company_id = task.company_id`; event `misi.*` dan `membership.*` kini bisa
> dibaca lewat `GET /api/activity/templates/<id>/audit`. Selain itu ada model
> baru **`x_namlah.data_access`** untuk grant akses record (detail §Addendum).
> Angka "0 baris/RUSAK" di bagian 2–7 adalah **snapshot 17 Nov 2026**, bukan
> keadaan root saat ini. **ADR-002 §11.1 (30 Nov 2026)** juga menggantikan
> pemetaan lama "koloni = `company_id`": satu company pembukuan; koloni =
> `hr.department` + `x_namlah_koloni_code` + membership `active`; `x_active`
> saja bukan activation gate.

---

## 0. Addendum status (28 Nov 2026)

### 0.1 `x_namlah.event` — dari rusak senyap menjadi audit aktif

| Aspek | Status 17 Nov (historis) | Status terkini di root |
| --- | --- | --- |
| Publish `misi.*` | gagal senyap (`x_namlah_asal` phantom, `x_waktu` ISO string) | diperbaiki: `x_namlah_source_app`, `_now_utc()`, `_logger.exception()` |
| Visibilitas event | tersembunyi oleh restriction multi-company | `company_id` event mengikuti `task.company_id` |
| Endpoint pembaca | tidak ada | `GET /api/activity/templates/<id>/audit` (`x_type like membership.%`, `x_asal='template:<kode>'`) |
| Audit akses record | tidak ada | `data_access.requested\|granted\|rejected\|revoked\|cancelled` (plus `access.denied`) ditulis ke event yang sama |

Backfill lama masih menjadi catatan terbuka: event yang tersimpan sebelum
perbaikan perlu `company_id = x_task_id.company_id` bila ingin langsung terlihat
oleh user koloni. Lihat
[`ARSITEKTUR-NAMLAH-PROJECT.md`](ARSITEKTUR-NAMLAH-PROJECT.md) Fase 1.

### 0.2 Model baru `x_namlah.data_access`

Model ini menyimpan **grant akses record** yang menjadi dasar kedua (selain
tugas aktif) untuk mengakses data di luar scope koloni actor. Bukan field di
`project.task`; pemiliknya `namlah_project`, ditulis melalui
`/api/activity/access*`.

| Field | Fungsi |
| --- | --- |
| `x_code`, `x_partner_id` | kode pengajuan unik (`ACC-…`) dan pemohon/penerima akses |
| `x_template_id`, `x_task_id`, `x_role_code` | SOP/misi yang menautkan permintaan (bila ada) dan peran pemohon |
| `x_model`, `x_res_id`, `x_operation` | target record (`res.partner`, `sale.order`, dll.) + operasi `read\|write\|create\|unlink\|export` |
| `x_koloni_code` | scope koloni record yang diakses |
| `x_state` | `requested \| granted \| rejected \| revoked \| expired` |
| `x_reason`, `x_note` | alasan pengajuan/penolakan/cabut (wajib) dan catatan Ratu/admin |
| `x_granted_by_id`, `x_granted_at`, `x_expires_at` | Ratu/admin yang memutus, waktu persetujuan, batas berlaku grant |

Status akhir `revoked` dihasilkan dua jalur: `action_revoke()` untuk **Cabut**
Ratu/admin pada `granted` (event `data_access.revoked`) dan `action_cancel()`
untuk **Batalkan** member pada `requested` milik sendiri (event
`data_access.cancelled`). Keduanya memakai `POST /api/activity/access/<id>/revoke`
dan mewajibkan alasan; pengajuan `requested` yang akan diputus Ratu/admin lewat
`/grant` atau `/reject`. Payload `access` memuat `partnerId`, `requestedBy`,
`grantedBy`, dan `roleCode`—bukan hanya `grantedById`. Lihat
[`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md).

`x_state='expired'` tersedia sebagai nilai selection; pengecekan berlaku memakai
`x_expires_at > now()` di guard. **Catatan terbuka:** belum ada cron yang
mengubah otomatis status menjadi `expired`. Kontrak endpoint dan alur tombol ada
di [`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md).

---

## 1. Ringkasan eksekutif

| Hal | Jumlah |
|---|---|
| Field kustom (baru/inherit/override) | ~410 (399 + 11 override `company_id`) |
| Model kustom baru | 24 (10 core, 2 CCTV, 2 discuss, 3 ebook, 1 email OTP, 1 Jastip, 3 Telegram, 1 WhatsApp, 1 dashboard transient) |
| Model Odoo yang di-inherit | ±25 (res.partner, res.users, sale.order, project.*, dll.) |
| Field **benar-benar mati** (0 referensi, tidak dibaca kode) | 2 + 1 phantom |
| Field **tidak apa-apa tapi tidak dipakai** (inverse O2m) | 2 |
| Field **hanya di form/verify harness** (admin-only, tidak pernah diolah workflow) | 8 |
| Field **false alarm** (config `namlah_tg_*/wa_*`, dibaca via `ir.config_parameter`, bukan nama field) | 16 |
| Model/fitur **ter-wire tapi belum ada data** (bukan "tidak berguna") | 8 |
| Bug nyata di sekitar field | 2 (event pipeline `x_namlah_asal`; `is_admin` UnboundLocalError) |

**Kesimpulan satu kalimat:** dari ±410 field kustom, hanya **±12 field + 1 pipeline event**
yang benar-benar tidak membawa fungsi di workflow; korpus Namlah 80% ter-wire ke aplikasi/backend,
tapi ada **sampah struktural** (field verify-harness di form backend, field inverse tanpa pembaca,
satu model event yang gagal senyap sejak selamanya).

---

## 2. Skema Global Workflow Namlah

```mermaid
flowchart TB
    subgraph App["Aplikasi (Flutter: namlah.lokal.or.id/app/ + Android)"]
        direction TB
        Guest[Pengunjung/Publik] --> Login["/api/auth/login<br/>(password / PIN icp namlah.pin.*)"]
        Login --> Member{Akun terhubung<br/>Semut + Koloni?}
        Member -- tidak --> Onboard[Onboarding Semut] --> Login
        Member -- ya --> Shell[Beranda Shell]
    end

    Shell --> Belanja[Belanja & Cart] --> Checkout
    Shell --> Jastip[Jastip] --> Checkout
    Shell --> Ojek[Ojek/Antar] --> DriverJobs
    Shell --> Kasir[Kasir/POS] --> Checkout
    Shell --> Komunitas[Komunitas 5 tab] --> Discuss
    Shell --> Misi[Misi/Tasks] --> Tasks
    Shell --> Pesan[Pesan/DM] --> DM
    Shell --> Settings[Akun/Pengaturan]

    subgraph Odoo["Odoo 20 (instance namlah.lokal.or.id / DB namlah)"]
        direction TB
        Checkout["/api/checkout /api/cashier/orders<br/>sale.order + sale.order.line"]
        SOQuery["sale.order ── account.move<br/>x_namlah_mobile_status/proof_status"]
        Checkout --> SOQuery
        Jobs["/api/driver/jobs (Kurir/Ojek)<br/>project.task + x_namlah_* driver fields"] --> Tasks

        subgraph Kurasi["Kurasi Katalog (Institute)"]
            Sub[(x_namlah.product.submission)] --> Review["/api/products/submissions<br/>Ratu validasi"]
            Review -- terbit --> Pub[product.product]
            Review -- tolak --> Reject[x_rejection_reason]
            Pub --> MegaPick[(x_namlah.mega.catalog.pick)]
        end

        subgraph KomunitasArea["Komunitas (namlah_discuss + website_blog)"]
            Discuss["/api/discuss/*<br/>discuss.channel (+x_namlah_koloni_code)"]
            Kabar[Kabar: Kabar Koloni-* per koloni,<br/>readonly, x_namlah_koloni_code]
            Forum[Forum Q&A-* per koloni]
            Semua[Semua Koloni + CS Namlah (AI) global]
            Channel --> Kabar & Forum & Semua
            Article[Artikel: website x_namlah.article / blog.post]
            DM[DM: x_namlah.chat.message]
        end

        subgraph MisiArea["Misi & Proof (namlah_project)"]
            Tasks[project.task x_namlah_semut_id/proof_status<br/>+ project.task.type SOP] --> Event[(x_namlah.event<br/>APPEND-ONLY — 0 baris/RUSAK pada 17 Nov;<br/>lihat Addendum 2026-11-28)]
        end

        subgraph NotifikasiArea["Notifikasi"]
            WA[namlah_whatsapp<br/>x_namlah.whatsapp.message]
            TG[namlah_telegram<br/>x_namlah.telegram.message]
            Mail[mail module / namlah_email namlah.email.otp]
        end

        subgraph EbookArea["Pustaka (namlah_ebook)"]
            Ebook[x_namlah.ebook + category + progress]
        end

        subgraph CctvArea["CCTV Kios (namlah_cctv)"]
            Cctv[x_namlah.cctv.site/camera]
        end
    end

    DriverJobs --> Odoo
    Checkout --> Odoo
    Jastip --> Checkout
```

### Posisi setiap model dalam workflow

| Workflow / tahap | Model (baru atau di-inherit) | Field utama | Modul |
|---|---|---|---|
| **Identitas & Login** (password/PIN) | `res.users` (+), `res.partner` (+), `namlah.email.otp` | `x_namlah_semut_id`, `x_namlah_active_koloni_code`, `x_namlah_koloni_ids`, `x_namlah_is_assignable`, `x_namlah_telegram_chat_id`, `x_namlah_wa_phone`, `x_namlah_wa_opt_in`, `x_namlah_pin_hash` | namlah_core, namlah_email, namlah_telegram, namlah_whatsapp |
| **Koloni & Membership** (semut↔koloni) | `x_namlah.membership`, `x_namlah.koloni.link` | `x_koloni_code`, `x_role_code`, `x_status`, `x_semut_id`, `x_joined_at`, `x_left_at`, `x_reviewed_by_partner_id` | namlah_core |
| **Katalog & Kurasi** (UMKM → terbit) | `x_namlah.product.submission`, `x_namlah.product.image` | `x_kind`, `x_status`, `x_category_id`, `x_sell_on_lokalmart`, `x_submission_id`, `x_koloni_code` | namlah_core/catalog |
| | `x_namlah.product.review` (+`x_namlah.product.review.image`) | `x_rating`, `x_comment`, `x_status`, `x_submission_id` | namlah_core |
| | `x_namlah.mega.catalog.pick` | `x_product_id`, `x_source_koloni_code`, `x_source_submission_id`, `x_active`, `x_picked_by_partner_id` | namlah_core |
| | `product.category` (+) | `x_namlah_status`, `x_namlah_koloni_code`, `x_namlah_proposed_by_partner_id` | namlah_catalog |
| | `project.project` (+), `project.task` (+) | `x_namlah_is_kurasi`, `x_submission_id` | namlah_catalog |
| **Belanja/POS/Pesanan & Invoice** | `sale.order` (+), `sale.order.line` (+) | `x_namlah_semut_id`, `x_namlah_mobile_status`, `x_namlah_proof_status`, `x_namlah_project_id`, `x_namlah_task_id`, `x_namlah_outlet_code`, `x_namlah_cashier_partner_id`, `x_namlah_price_kind` | namlah_core |
| | `account.move` (+), `account.move.line` (+) | `x_namlah_koloni_code`, `x_lokal_wilayah_code`, `x_namlah_source_app`, `x_namlah_template_code`, `x_namlah_plan_code`, `x_namlah_price_kind` (line) | namlah_core |

> **Pola audit-trail (wajib ingat):** `x_namlah_koloni_code` + `x_lokal_wilayah_code`
> + `x_namlah_source_app` + `x_namlah_template_code` + `x_namlah_plan_code` **di-ulang identik di
> 6 model** (account.move, account.move.line, project.project, project.milestone, project.task,
> sale.order) — dihitung sekali sebagai **1 konsep "konteks pekerjaan Namlah"** (bukan 30 field).
> Field-field itu NYATA dipakai (controllers 15–168×) untuk scoping & laporan.

| Workflow / tahap | Model | Field utama | Modul |
|---|---|---|---|
| **Jastip** (toko eksternal) | `x_namlah.jastip.config` (singleton) | `x_active`, `mr_diy_enabled`, `indomaret_enabled`, `other_chain_enabled`, `transaction_model`, `fee_jastip`, `fee_jastip_percent`, `fee_antar`, `max_order_total`, `require_store_permit`, `terms_text` | namlah_jastip |
| | `res.partner` (+) | `x_jastip_chain`, `x_jastip_store_code`, `x_jastip_active`, `x_jastip_permit_*` (permit gate) | namlah_jastip |
| | `sale.order` (+) | `x_is_jastip`, `x_jastip_store_id`, `x_jastip_fee_jastip`, `x_jastip_fee_antar`, `x_jastip_price_model`, `x_jastip_prepaid` | namlah_jastip |
| **Misi/Task & Kurir** (drive/photo) | `project.task` (+) | `x_namlah_semut_id`, `x_namlah_role_code`, `x_namlah_actor_partner_id`, `x_namlah_actor_user_id`, `x_namlah_mobile_status`, `x_namlah_proof_status`, `x_namlah_sale_order_id`, `x_namlah_sop_article_id`, `x_namlah_product_id`, `x_namlah_photo_kind`, `x_namlah_surveyor_partner_id`, `x_namlah_surveyor_semut_id`, `x_namlah_store_partner_id`, `x_namlah_product_name`, `x_namlah_barcode`, `x_namlah_category`, `x_namlah_price`, `x_namlah_uom`, `x_namlah_photo_notes`, `x_namlah_job_kind`, `x_namlah_fare`, `x_namlah_pickup`, `x_namlah_dropoff`, `x_namlah_passenger`, `x_namlah_assignee_ids`, `x_namlah_plan_code` | namlah_core |
| | `project.task.type` (+) | `x_namlah_sop_article_id`, `x_namlah_sop_step_code`, `x_namlah_required_proof`, `x_namlah_checklist_json`, `x_namlah_mobile_hint` | namlah_core |
| | `project.milestone` (+), `project.project` (+) | audit-trail 5 field | namlah_core |
| **HR / Karyawan** | `hr.employee` (+), `hr.department` (+) | `x_namlah_semut_id`, `x_namlah_koloni_code`, `x_namlah_role_code` | namlah_hr |
| **Komunitas — obrolan** | `discuss.channel` (+) | `x_namlah_is_ai_cs`, `x_namlah_koloni_code` | namlah_discuss |
| | `x_namlah.article` (+`mail.thread`), `x_namlah.article.like`, `x_namlah.article.comment` | `x_title`, `x_body`, `x_channel_id`, `x_author_id`, `x_like_*`, `x_koloni_code`, `x_post_id` | namlah_discuss |
| | `x_namlah.chat.message` | `x_from_partner_id`, `x_to_partner_id`, `x_from/to_semut_id`, `x_body`, `x_koloni_code` | namlah_core |
| **Kabar/Artikel (blog)** | `blog.post` (inti Odoo) via `/api/blog/posts` | — | (tanpa field kustom) |
| **Notifikasi** | `x_namlah.whatsapp.message` (+`mail.thread`) | `state`, `error`, `res_model/res_id`, `koloni_code`, `x_namlah_wa_*` settings | namlah_whatsapp |
| | `x_namlah.telegram.message` (+`mail.thread`), `x_namlah.telegram.link`, `x_namlah.telegram.faq` | `direction`, `purpose`, `state`, `error`, `koloni_code` | namlah_telegram |
| | `res.config.settings` (+) | `namlah_tg_*`, `namlah_wa_*` (16 field config) | namlah_telegram/whatsapp |
| **Profile partner toko** (open hours & GPS) | `res.partner` (+) | `x_namlah_is_koloni`, `x_namlah_partner_kind`, `x_namlah_semut_id`, `x_namlah_role_code`, `x_namlah_vehicle_type/plate/color`, `x_namlah_latitude/longitude`, `x_namlah_lokasi_gps`, `x_namlah_location_source`, `x_namlah_location_updated_at`, `x_namlah_open_hours`, `x_namlah_store_description`, `x_namlah_nama_sapaan`, `x_namlah_store_mode`, `x_namlah_open_hour/close_hour`, `x_namlah_maintenance_start/end`, `x_namlah_store_note`, `x_namlah_transport_route`, `x_namlah_transport_active` | namlah_core |
| | `res.company` (+) | `x_namlah_gl_store_mode`, `x_namlah_gl_open_hour/close_hour`, `x_namlah_gl_maintenance_start/end`, `x_namlah_gl_store_note` (level Global/Institusi) | namlah_core |
| **Pustaka ebook** | `x_namlah.ebook`, `x_namlah.ebook.category`, `x_namlah.ebook.progress` | `x_koloni_code`, `x_access`, `x_published`, `x_progress_ids`, dll. | namlah_ebook |
| **CCTV kios** | `x_namlah.cctv.site`, `x_namlah.cctv.camera` | `x_koloni_code`, `x_stream_url`, `x_status`, `x_snapshot_at` | namlah_cctv |
| **Struktur perusahaan** | `res.company` (+ lokalmart_company), `res.users` (+), `product.pricelist` (+) | `x_lokalmart_kind`, `x_lokalmart_level`, `x_lokal_wilayah_code`, `x_lokalmart_pic_role`, `x_lokalmart_company_id`, `x_lokalmart_pricelist_kind` | lokalmart_company |
| **Event log / integrasi** | `x_namlah.event` | `x_type`, `x_koloni`, `x_aktor`, `x_payload`, `x_consumed_at` | namlah_core |
| **cs/AI & theme** | `namlah_theme` (`action_id` redefine) | — | namlah_theme |

---

## 3. Model Kustom — relasi (ER ringkas)

```mermaid
erDiagram
    RES_PARTNER ||--o{ X_NAMLAH_MEMBERSHIP : ""
    RES_PARTNER ||--o{ X_NAMLAH_KOLONI_LINK : "x_from/x_to_partner_id"
    X_NAMLAH_MEMBERSHIP }o--|| RES_PARTNER : "x_koloni_partner_id"
    X_NAMLAH_PRODUCT_SUBMISSION ||--o{ X_NAMLAH_PRODUCT_IMAGE : "x_submission_id"
    X_NAMLAH_PRODUCT_SUBMISSION ||--o{ X_NAMLAH_PRODUCT_REVIEW : "x_submission_id"
    X_NAMLAH_PRODUCT_REVIEW ||--o{ X_NAMLAH_PRODUCT_REVIEW_IMAGE : "x_review_id"
    X_NAMLAH_PRODUCT_SUBMISSION ||--o{ X_NAMLAH_MEGA_CATALOG_PICK : "x_source_submission_id"
    X_NAMLAH_PRODUCT_SUBMISSION ||--o{ PROJECT_TASK : "x_submission_id (namlah_catalog)"
    X_NAMLAH_KOLONI_DASHBOARD }o..|| X_NAMLAH_PRODUCT_SUBMISSION : "Transient (scope Ratu)"
    X_NAMLAH_ARTICLE ||--o{ X_NAMLAH_ARTICLE_LIKE : "x_article_id"
    X_NAMLAH_ARTICLE }o--|| DISCUSS_CHANNEL : "x_channel_id"
    X_NAMLAH_ARTICLE_COMMENT }o--|| BLOG_POST : "x_post_id"
    X_NAMLAH_CHAT_MESSAGE }o--|| RES_PARTNER : "from/to"
    X_NAMLAH_EVENT }o..|| PROJECT_TASK : "x_task_id"
    X_NAMLAH_WHATSAPP_MESSAGE }o..|| RES_PARTNER : "partner_id"
    X_NAMLAH_TELEGRAM_MESSAGE }o..|| RES_PARTNER : "partner_id"
    X_NAMLAH_TELEGRAM_LINK }o--|| RES_PARTNER : "partner_id"
    X_NAMLAH_EBOOK_CATEGORY ||--o{ X_NAMLAH_EBOOK : "x_category_id"
    X_NAMLAH_EBOOK ||--o{ X_NAMLAH_EBOOK_PROGRESS : "x_progress_ids"
    X_NAMLAH_CCTV_SITE ||--|{ X_NAMLAH_CCTV_CAMERA : "camera_ids"
    X_NAMLAH_JASTIP_CONFIG }o..|| RES_PARTNER : "permit via partner"
```

Catatan relasi penting (snapshot 17 Nov; status terkini lihat §0):
- `x_namlah.event` adalah **satu-satunya model yang dipublish otomatis** dari write `project.task`
  (misi.dibuat/misi.diambil/misi.selesai) — pada audit 17 Nov **tidak pernah berhasil**
  (lihat §4.A). Perbaikan dan endpoint audit ada di §0.1.
- `x_namlah.membership` = sumber kebenaran **siapa Semut di koloni mana + peran** (dipakai
  `is_ratu_or_admin`, `koloni.members`, scope toko/kurir/assign).
- `x_namlah.koloni.link` = aliansi Ratu (approved/proposed/rejected/revoked) — dipakai untuk
  scope Discuss & jejaring koloni (0 baris saat audit; fitur hidup tapi belum dipakai data).

---

## 4. Kumpulan field yang TIDAK berguna

### A. Mati total (0 referensi di mana pun, tidak dibaca kode/view/seed/script)

| Field | Model | Bukti |
|---|---|---|
| `x_sale_order_id` | `x_namlah.event` | 0 kemunculan di seluruh repo (usage_python_xml.md: TIDAK DITEMUKAN). Seluruh pipeline event ikut lumpuh — lihat B. |
| `x_namlah_pin_hash` | `res.users` | Hanya definisi + view `res_users_views.xml` + `verify_local_odoo.cjs`. PIN aplikasi disimpan di `ir.config_parameter` (`namlah.pin.{uid}` via `hash_pin()`); field ini **tidak pernah dibaca/ditulis aplikasi**. |

### B. Phantom / pipeline rusak (snapshot 17 Nov — **sudah diperbaiki**, lihat §0.1)

- **`project.task.x_namlah_asal`** (namlah_project/project_task.py:64) — **field tidak ada** di
  `project.task` (tidak di definisikan di namlah_core: tidak ada `x_namlah_asal`).
  `_namlah_publish_event` membungkus `env['x_namlah.event'].create(...)` dengan `except Exception: pass`
  → **setiap publish event gagal diam-diam** → tabel `x_namlah.event` = **0 baris** (dikonfirmasi SQL).
  Model/append-only log misi (misi.dibuat/diambil/selesai) **tidak pernah terisi**.
  Dampak: field-field `x_type`, `x_aktor`, `x_asal`, `x_koloni`, `x_kunci_idempoten`, `x_payload`,
  `x_consumed_at`, `x_task_id`, `x_event_id` (model `x_namlah.event`) semuanya **tidak pernah terisi**
  walau sudah didesain — "fungsi" mereka belum pernah ada.
  Perbaikan: ganti `task.x_namlah_asal` → string konstanta `'lokal.or.id'` (atau hapus field dari payload),
  atau tambahkan field `x_namlah_asal` (Char, default 'lokal.or.id') bila memang diinginkan.

### C. Hanya di form backend + harness verify (tidak pernah diproses workflow)

| Field | Model | Sifat |
|---|---|---|
| `x_namlah_koloni_ids` | `res.users` (M2m koloni) | View users backend + `verify_local_odoo.cjs`. Runtime konversi koloni memakai `x_namlah_active_koloni_code` (bukan relasi). **DB: 1 baris** — mubazir. |
| `x_namlah_checklist_json` | `project.task.type` | Hanya view `project_views.xml:140` + verify harness. Mobile tidak pernah membaca — checklist mobile dibangun dari `x_namlah_required_proof`/`x_namlah_mobile_hint` (atau belum ada). |
| `x_namlah_outlet_code` | `sale.order` | View `sale_views.xml:17` + verify harness; tidak dibaca Kasir/POS flow (`x_namlah_cashier_partner_id` pun demikian). |
| `x_namlah_cashier_partner_id` | `sale.order` | View `sale_views.xml:23` + verify harness; Kasir flow memakai actor dari session, bukan field ini. |
| `x_left_at` | `x_namlah.membership` | Form + verify harness; status membership lewat `x_active`/`x_status`. |
| `x_namlah_proposed_by_partner_id` | `product.category` | View `product_category_views.xml:12`; alur usulan kategori memakai `x_namlah_proposed_by_partner_id` hanya untuk tampilan. |
| `x_jastip_permit_date` | `res.partner` | Form `partner_jastip_views.xml`; gerbang izin memakai `x_jastip_permit_status`; tanggal manual, tanpa logika. |
| `x_jastip_permit_ref` | `res.partner` | Form saja; tanpa pemakaian di gate. |
| `x_jastip_permit_file` | `res.partner` | Form saja (upload bukti izin); tanpa pemakaian di gate. |

### D. Inverse One2many tanpa pembaca

| Field | Model | Catatan |
|---|---|---|
| `x_progress_ids` | `x_namlah.ebook` | Inverse M2o; tidak ada referensi di mana pun; ORM tidak butuh ini untuk baca. Boleh dihapus (opsional). |
| `x_ebook_ids` | `x_namlah.ebook.category` | Idem. |
| `x_like_ids` | `x_namlah.article` | Hanya compute internal (`_compute_like_count`) — aman, dipakai compute. **Bukan** kandidat hapus. |

### E. Opsional/suplemen CCTV (bisa dikosongkan tanpa efek)

`x_username`, `x_password`, `x_snapshot_at`, `x_note` (+ `x_snapshot_at`) — hanya form config kamera;
stream tidak memakai kredensial ini (diembed langsung dari `x_stream_url`). Bila diinginkan,
biarkan (form-only). Tidak ada di API publik.

### F. False alarm — JANGAN DIHAPUS (terlihat 1–2 kemunculan tapi dipakai via config)

`namlah_tg_enabled`, `namlah_tg_dry_run`, `namlah_tg_bot_token`, `namlah_tg_bot_username`,
`namlah_tg_webhook_secret`, `namlah_tg_ollama_url`, `namlah_tg_ollama_model`, `namlah_tg_cs_context`,
`namlah_wa_enabled`, `namlah_wa_dry_run`, `namlah_wa_send_mode`, `namlah_wa_base_url`,
`namlah_wa_api_version`, `namlah_wa_phone_number_id`, `namlah_wa_access_token`,
`namlah_wa_template_name`, `namlah_wa_template_lang`, `namlah_inbound_*` — semua dibaca lewat
`ir.config_parameter.get_param('namlah_telegram.bot_token')` dll. (nama config berparameter,
mengandung nama **config_parameter**, bukan nama field res.config.settings). Tetap fungsi penuh.
`x_namlah_wa_phone` dibaca whatsapp_sender (1 ref + view) → tetap.

### G. Ter-wire tapi belum ada data (bukan "tidak berguna")

`x_namlah.event` (rusak — §B), `x_namlah.article`/`article.like` (0 baris), `x_namlah.product.review`/
`product.review.image` (0 baris), `x_namlah.product.image` (0 baris — survey photo lewat task?),
`x_namlah.mega.catalog.pick` (0 baris), `x_namlah.koloni.link` (0 baris; Jejaring Koloni backend jalan
tanpa data), `x_namlah.cctv.site/camera` (baru, belum install?), `x_namlah.ebook.*` (modul baru),
`namlah_email OTP` (berhasil dipakai verifikasi/renew PIN), `x_namlah.jastip.config` (baru).

---

## 5. Temuan bug terkait (bukan field, tapi konsekuensi)

1. **Event pipeline misi rusak senyap** — lihat §4.B (`x_namlah_asal` phantom, 0 baris).
2. **`UnboundLocalError: is_admin`** (HTTP 16:44, `odoo.http`) — traceback dari request handler;
   kemungkinan besar di kode `namlah_api/controllers/products.py` (diubah worker lain sore ini) —
   perlu ditelusuri; menandai bahwa namlah_api baru ini bisa 500 untuk endpoint tertentu.
3. **PermissionError filestore upload** (`Local\OpenERP S.A.\...\filestore\namlah\upload\...`) —
   service SYSTEM tidak bisa membaca file yang diupload user (`semua`); attachment image CMS bisa gagal.
4. **namlah_theme** mengubah default `action_id` users ke dashboard Namlah — bukan field, tetapi
   satu-satunya "hack" berbasis default field; aman, dicatat.

---

## 6. Lampiran — daftar ringkas SEMUA field kustom → fungsi workflow

> Status: historical/superseded (ADR-002 §11.1, 30 Nov 2026). Inventaris
> `company_id`/`res.company` dan catatan `x_active` di lampiran ini adalah
> snapshot 17 Nov; lihat addendum di atas untuk status terkini.

> Spesifikasi lengkap tipe/selection/default ada di `%TEMP%\opencode\inventory_fields.md`.
> Di bawah: field → fungsi di workflow (kelompok audit-trail ditulis sekali).

### namlah_core — `account.move`, `account.move.line` (+ mirip di 4 model lain)
`x_namlah_koloni_code`, `x_lokal_wilayah_code`, `x_namlah_source_app`, `x_namlah_template_code`,
`x_namlah_plan_code` — kontingsi audit lintas workflow (order → invoice → task). line:
`x_namlah_price_kind` (harga siang/malam) — dipakai `checkout`/`cashier` untuk re-price.

### namlah_core — `project.project`, `project.milestone`
Audit-trail 5 field di atas — scoping misi & laporan agregat per koloni.

### namlah_core — `project.task` (Misi/Kurir/Foto-Survey)
Identitas/pelaksana: `x_namlah_semut_id`, `x_namlah_role_code`, `x_namlah_actor_partner_id`,
`x_namlah_actor_user_id`, `x_namlah_assignee_ids`, `x_namlah_sale_order_id`, `x_namlah_product_id`.
Status mobile: `x_namlah_mobile_status`, `x_namlah_proof_status`. SOP/Checklist:
`x_namlah_sop_article_id`. Foto-survey: `x_namlah_photo_kind`, `x_namlah_surveyor_*`, `x_namlah_store_partner_id`,
`x_namlah_product_name`, `x_namlah_barcode`, `x_namlah_category`, `x_namlah_price`, `x_namlah_uom`,
`x_namlah_photo_notes`. Kurir: `x_namlah_job_kind`, `x_namlah_fare`, `x_namlah_pickup`, `x_namlah_dropoff`,
`x_namlah_passenger`. Audit: 5 field. (`x_namlah_plan_code` index=True.)

### namlah_core — `project.task.type` (kolom/stage SOP)
`x_namlah_sop_article_id`, `x_namlah_sop_step_code`, `x_namlah_required_proof`,
`x_namlah_checklist_json`, `x_namlah_mobile_hint` — metadata kolom untuk SOP mobile (proof gate).

### namlah_core — `res.company` & `lokalmart_company` (pohon Institute→Wilayah→Koloni)
`x_namlah_gl_store_mode`, `x_namlah_gl_open_hour`, `x_namlah_gl_close_hour`,
`x_namlah_gl_maintenance_start/end`, `x_namlah_gl_store_note` — gate jam buka di level global;
`x_lokalmart_kind`, `x_lokalmart_level`, `x_lokal_wilayah_code` (lokalmart_company) — pohon company;
`x_lokalmart_pic_role` (users, compute dari grup), `x_lokalmart_company_id`,
`x_lokalmart_pricelist_kind` (pricelist) — struktur LokalMart.

### namlah_core — `res.partner` (semut & toko)
Semut/koloni: `x_namlah_koloni_code`, `x_lokal_wilayah_code`, `x_namlah_is_koloni`,
`x_namlah_partner_kind`, `x_namlah_semut_id`, `x_namlah_role_code`.
Toko/open-hours/maintenance: `x_namlah_open_hours`, `x_namlah_store_description`, `x_namlah_nama_sapaan`,
`x_namlah_store_mode`, `x_namlah_open_hour`, `x_namlah_close_hour`, `x_namlah_maintenance_start/end`,
`x_namlah_store_note` — dipakai `/api/store/*` (status buka/tutup).
Lokasi GPS/vehicles: `x_namlah_latitude`, `x_namlah_longitude`, `x_namlah_lokasi_gps`,
`x_namlah_location_source`, `x_namlah_location_updated_at`, `x_namlah_vehicle_type/plate/color`,
`x_namlah_transport_route`, `x_namlah_transport_active` — Peta Koloni & Ojek/Antar.

### namlah_core — `res.users`
`x_namlah_semut_id`, `x_namlah_active_koloni_code`, `x_namlah_koloni_ids` (§4.C),
`x_namlah_pin_hash` (§4.A), `x_namlah_is_assignable` — assignment domain.

### namlah_core — `sale.order`
Identitas pelaksana: `x_namlah_semut_id`, `x_namlah_role_code`, `x_namlah_actor_partner_id`.
Status/tugas mobile: `x_namlah_mobile_status`, `x_namlah_proof_status`.
Relasi: `x_namlah_project_id`, `x_namlah_task_id`. Kasir/POS: `x_namlah_outlet_code`,
`x_namlah_cashier_partner_id` (§4.C). Audit 5 field. Jastip fields (§ jastip).

### namlah_core — model-model `x_namlah.*`
- `x_namlah.article.comment` — komentar artikel Komunitas (blog).
- `x_namlah.chat.message` — DM 1:1 Komunitas (Pesan tab).
- `x_namlah.event` — append-only log misi (§4.B historis; status terkini §0.1).
- `x_namlah.data_access` — permintaan/grant akses record lintas koloni (model baru; field lihat §0.2).
- `x_namlah.koloni.link` — aliansi koloni (Jejaring).
- `x_namlah.mega.catalog.pick` — usulan produk koloni → Mega Catalog PT.
- `x_namlah.membership` — semut↔koloni + peran (sumber kebenaran scoping).
- `x_namlah.product.image` — foto produk (submission/survey).
- `x_namlah.product.review(+_image)` — ulasan produk (pasca purchase flow, belum ada data).
- `x_namlah.product.submission` — usulan UMKM/survey/jastip (semua masuk kurasi).
- `x_namlah.koloni.dashboard` (transient) — dashboard Ratu scoped (modal/wizard, tanpa field).

### namlah_catalog (7 field)
`x_namlah_status`, `x_namlah_koloni_code`, `x_namlah_proposed_by_partner_id` (product.category —
usulan kategori), `x_namlah_is_kurasi` (project), `x_submission_id` (task),
`x_task_id` (submission), `x_status='revoked'` (selection_add koloni.link).

### namlah_cctv (24 field) — Pustaka kamera
Site: `name`, `x_koloni_code`, `partner_id`, `x_address`, `x_note`, `active`, `sequence`,
`camera_ids`, `x_camera_count`, `x_online_count`. Camera: `name`, `site_id`, `x_koloni_code`,
`sequence`, `x_stream_type`, `x_stream_url`, `x_username/x_password`, `x_status`, `x_last_seen`,
`x_note`, `x_snapshot`, `x_snapshot_at`, `active`.

### namlah_discuss (13 field) — Komunitas
`x_namlah_is_ai_cs`, `x_namlah_koloni_code` (discuss.channel), `x_title`, `x_body`,
`x_channel_id`, `x_author_id`, `x_like_ids/count`, `x_comment_count` (x_namlah.article),
`x_article_id`, `x_partner_id` (article.like).

### namlah_ebook (30 field) — Pustaka
Category: `name`, `sequence`, `active`, `x_description`, `x_ebook_ids` (§4.D).
Book: `name`, `x_author`, `x_publisher`, `x_year`, `x_isbn`, `x_language`, `x_category_id`,
`x_koloni_code`, `x_description`, `x_cover`, `x_access`, `x_published`, `x_file_pdf(_name)`,
`x_file_epub(_name)`, `x_page_count`, `x_read_count`, `x_progress_ids` (§4.D).
Progress: `x_ebook_id`, `x_user_id`, `x_percent`, `x_page`, `x_updated`.

### namlah_email (9 field) — OTP
`namlah.email.otp`: `user_id`, `email`, `purpose`, `code_hash`, `expires_at`, `attempts`, `consumed`.
`res.users`: `x_namlah_email_verified`, `x_namlah_email_verified_at`.

### namlah_hr (4 field)
`hr.employee`: `x_namlah_semut_id`, `x_namlah_koloni_code`, `x_namlah_role_code`. `hr.department`: `x_namlah_koloni_code`.

### namlah_jastip (31 field)
Config: `name`, `x_active`, `mr_diy_enabled`, `indomaret_enabled`, `other_chain_enabled`,
`transaction_model`, `fee_jastip`, `fee_jastip_percent`, `fee_antar`, `max_order_total`,
`require_store_permit`, `terms_text`, `note`, `company_id`.
Partner: `x_jastip_chain`, `x_jastip_store_code`, `x_jastip_active`, `x_jastip_permit_status`
(gate), `x_jastip_permit_date/ref/note/file/filename`, `x_jastip_permit_noted_by/noted_at`.
Order: `x_is_jastip`, `x_jastip_store_id`, `x_jastip_fee_jastip`, `x_jastip_fee_antar`,
`x_jastip_price_model`, `x_jastip_prepaid`.

### namlah_project (1 field)
`project.task.x_namlah_needs_validation` — compute gate untuk stage fold (proof gate).

### namlah_telegram (34 field)
FAQ: `sequence`, `question`, `answer`, `keyword`, `active`.
Link: `code`, `partner_id`, `user_id`, `expires_at`, `consumed`.
Message: `name`, `partner_id`, `chat_id`, `direction`, `purpose`, `body`, `state`, `error`,
`message_id`, `res_model`, `res_id`, `koloni_code`, `sent_by_user_id`.
Settings: 8 `namlah_tg_*` (§4.F). Partner: `x_namlah_telegram_chat_id/username/linked_at`.

### namlah_whatsapp (22 field)
`x_namlah.whatsapp.message`: `name`, `partner_id`, `phone`, `body`, `state`, `error`,
`message_id`, `res_model`, `res_id`, `koloni_code`, `sent_by_user_id`.
Settings: 10 `namlah_wa_*` (§4.F). Partner: `x_namlah_wa_phone`, `x_namlah_wa_opt_in`.

### namlah_web_backend (override, bukan field baru)
Override `_compute_company_id` 10 model `x_namlah.*` + `project.project` — `company_id` selalu
mengikuti koloni (konsolidasi per company struct).

### lokalmart_company (6 field) — pohon perusahaan
`res.company`: `x_lokalmart_kind`, `x_lokalmart_level`, `x_lokal_wilayah_code`.
`res.users`: `x_lokalmart_pic_role` (compute label untuk email undangan).
`product.pricelist`: `x_lokalmart_company_id`, `x_lokalmart_pricelist_kind`.

### namlah_theme (1)
`res.users.action_id` (redefine default → `namlah_theme.action_namlah_dashboard`).

---

## 7. Rekomendasi

**Segera (fix kecil, no migration):**
1. ~~Perbaiki `x_namlah_asal` di `namlah_project/project_task.py:64` → konstanta `'lokal.or.id'`~~
   — **SELESAI di root** (§0.1): publish event memakai `x_namlah_source_app`, bukan phantom field.
2. Hapus/pindahkan `x_namlah_pin_hash` view yang menyesatkan (§4.A) — PIN sudah di-icp;
   biar tidak ada admin salah isi.
3. Rapikan `x_namlah_koloni_ids` & `x_namlah_outlet_code`/`x_namlah_cashier_partner_id` — beri
   komentar `# DEPRECATED` di manifest atau hapus di cleanup berikutnya (§4.C).

**Cleanup terjadwal (satu PR, jangan campur dengan fitur):**
4. Drop 2 field mati total (§4.A) + 2 inverse O2m (§4.D) + 2–4 field §4.C — semua kandidat aman
   karena 0 referensi kode; sertakan migration `ALTER TABLE ... DROP COLUMN IF EXISTS` agar `-u` bersih.
5. ~~`x_namlah.event`: putuskan — perbaiki `awal` (isi `x_asal`) dan verifikasi `x_consumed_at`
   terisi, atau drop modelnya. **Jangan dibiarkan 0 baris & ter-wire** selamanya.~~ —
   **SELESAI di root** (§0.1): event aktif dan bisa dibaca lewat
   `GET /api/activity/templates/<id>/audit`. Backfill event lama masih catatan terbuka.
6. Selidiki `is_admin` UnboundLocalError (§5.2) — request tertentu 500; bukan field tapi terkait.

**Kebijakan/kebiasaan:**
7. Larang field baru tanpa (a) satu konsumen nyata (controller/view/mobile), (b) terdata di dokumen
   ini. Field definisi tanpa konsumen = bug. Pengecualian terdokumentasi: `x_namlah.data_access`
   (§0.2) sudah punya konsumen nyata di `/api/activity/access*`.
8. Audit ulang setelah event pipeline diperbaiki (§0.1) — `x_namlah.event` + `koloni.dashboard`
   bisa jadi sumber telemetry misi; field `x_namlah.event.*` baru layak kempes bila diputuskan dibuang.

---

*Disusun 17 Nov 2026 dari inventaris repo (namlah-odoo-addons, apps/namlah_app, packages/namlah_shared)
dan instance DB `namlah` (host lokal). Tidak ada file instance/kode yang diubah oleh audit ini.*
