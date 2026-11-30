# ADR-002 — Satu ledger, koloni berbasis `hr.employee`, aktivasi lewat membership

- **Status:** Accepted (disetujui owner 30 Nov 2026; mengamandemen Y4)
- **Tanggal:** 30 Nov 2026
- **Diajukan oleh:** owner (4 arsitektur kunci, 30 Nov 2026)
- **Terhubung dengan:** [`Spesifikasi-Namlah-Yayasan.md`](Spesifikasi-Namlah-Yayasan.md) (Y1–Y17, Y4),
  [`AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md`](AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md) (Y-1),
  [`ADR-001-pemilik-modul-project.md`](ADR-001-pemilik-modul-project.md),
  [`GATE-MATRIX.md`](GATE-MATRIX.md), [`QR-IDENTITY-MANAGER-RENCANA.md`](QR-IDENTITY-MANAGER-RENCANA.md)

## 1. Konteks — 4 keputusan owner

1. **Satu ledger** untuk seluruh pembukuan Namlah.
2. **`hr.employee` sebagai sumber struktur koloni**; `res.partner` memiliki field yang berelasi ke
   `hr.employee`; **`x_namlah.membership` menjadi activation gate + reminder bulanan** untuk
   memperbarui status Semut-ID dan role-ID. Membership dipakai template koloni (`x_namlah.work.template`)
   dengan opsi: free / berbayar, wajib course e-learning, validasi Ratu/admin.
3. **Pembuatan koloni baru lewat jalur membership yang sama** dan **wajib validasi admin Namlah**.
4. **Warehouse/fields wajib tampil dan terintegrasi penuh dengan ACL Namlah.**
5. **Koloni sebatas record field yang diatur `hr.employee`**; sumber datanya dari struktur `hr.employee`.

## 2. Kondisi saat baseline (historis, sebelum ADR-002 30 Nov 2026)

> **Catatan 30 Nov 2026:** tabel di bawah adalah **snapshot historis** sebelum
> ADR-002 diimplementasikan. Pernyataan "auto-approve", "company = koloni", dan
> "belum ada" sudah diselesaikan oleh §4, §10, dan §11.1 (Accepted). Jangan
> membaca tabel ini sebagai status saat ini.

| Area | Fakta (saat baseline) |
|------|-------|
| Akuntansi | Y-1 hybrid: 1 `res.company` pembukuan + analytic account per koloni; `analytic_distribution` wajib di `account.move.line` (`AKUNTANSI…`, §2/§12). |
| Spesifikasi | Y4 menyatakan "koloni tetap `res.company` (mesin scoping internal)" (`Spesifikasi…`, §4.1/§4.2). |
| HR | `namlah_hr` hanya menambah 3 Char di `hr.employee` (`x_namlah_semut_id`, `x_namlah_koloni_code`, `x_namlah_role_code`); `hr.department` hanya `x_namlah_koloni_code`. Modul berstatus belum diverifikasi. |
| Partner | `res.partner` menyimpan `x_namlah_semut_id`, `x_namlah_role_code`, `x_namlah_koloni_code`, `x_namlah_is_koloni` — sumber identitas de facto. Belum ada relasi ke `hr.employee`. |
| Membership | `x_namlah.membership`: `x_partner_id`, `x_user_id`, `x_koloni_partner_id`, `x_koloni_code`, `x_semut_id`, `x_role_code`, `x_status` (pending/active/rejected/blocked), `x_joined_at`, `x_left_at`, `x_active`. Belum ada mode bayar, course, approval, expiry, reminder. |
| Template | `x_namlah.work.template` adalah katalog pusat (milik Sarang Semut, ADR-001), bukan model `project.*`. Belum ada konfigurasi membership. |
| Koloni baru | `POST /api/koloni/create` membuat partner koloni + founder + portal user + membership `active` **auto-approve**, founder langsung `ratu`. UI: `create-koloni-screen.md:20` menyatakan "disetujui otomatis". |
| Warehouse | `namlah_catalog` membuat `Namlah Virtual → Virtual — <koloni> → Titipan — <Partner>` + `Dalam Kurir — <koloni>` (view locations). `stock.location` **belum punya** field koloni/department. ACL masih bertumpu pada `company_ids` (`lokalmart_company/security/ir.access.csv`, `namlah_catalog/models/koloni_dashboard.py`). |
| QR | `x_namlah.qr` punya `unique(x_identity_type, x_identity_key)`; tipe identitas hanya `semut|product|serial|activity|custom`. Belum ada tipe `role`. Revoke permanen. |

## 3. Pemetaan keputusan vs rencana yang ada

> Status di bawah adalah **hasil keputusan ADR-002 (30 Nov 2026)**, bukan
> kondisi baseline historis di §2.

| Keputusan | Status | Catatan |
|-----------|--------|---------|
| Satu ledger | **Diterima (D1)** | Mengunci Y-1 hybrid; menolak "satu `res.company` per koloni" untuk akuntansi. |
| HR sebagai struktur + membership activation | **Diterima (D2/D3)** | Sumber struktur = `hr.employee`/`hr.department`; `res.partner` mirror; membership gate aktif. Y4/§4 diamandemenkan lewat ADR ini. |
| Koloni baru via membership + validasi admin | **Diterima (D4/D5)** | Endpoint tidak auto-approve; `status='pending'` + `approvalRequired=true`; founder tidak langsung ratu. UI dan kontrak API sudah diselaraskan. |
| Warehouse + ACL penuh | **Diterima (D6)** | `stock.*` membawa kode koloni/department; scope dari membership aktif + ACL Namlah, bukan `company_ids`. |
| Koloni = record `hr.department` | **Diterima (§11.1)** | Y4 diputuskan diamandemenkan: koloni = `hr.department` + `x_namlah_koloni_code`; bukan `res.company`. |

## 4. Keputusan

**D1 — Satu ledger.** Seluruh transaksi menggunakan **satu `res.company` pembukuan** (Yayasan Namlah Institute).
Koloni **bukan** `res.company` untuk akuntansi dan **tidak** punya buku besar sendiri. Setiap koloni
mempunyai `account.analytic.account` (plan `Namlah Koloni`); `analytic_distribution` wajib di
setiap `account.move.line`. Koperasi/alias koloni tetap `res.partner` + `hr.department`, bukan company.

**D2 — HR sebagai sumber struktur.** `hr.department` = **unit koloni**; `hr.employee` = **anggota Semut**.
`res.partner` tetap dipakai untuk identitas komersial/kontak dan menambah
`x_namlah_employee_id = Many2one('hr.employee')` yang disinkronkan dengan `hr.employee.partner_id`
(field bawaan Odoo). `x_namlah_semut_id`, `x_namlah_role_code`, `x_namlah_koloni_code` di `hr.employee`
menjadi **nilai kanonik**; field sama di `res.partner` menjadi **mirror** (compute/store atau
dual-write via service) agar endpoint lama tidak putus.

**D3 — Membership sebagai activation gate + reminder bulanan.** `x_namlah.membership` diperluas
menjadi record aktivasi role/Semut-ID dengan mode: `free`/`paid`, course wajib (memakai gate
`course_completed()` + `ROLE_COURSE_MAP` yang sudah ada di `GATE-MATRIX.md`), approval `ratu`/`admin`,
masa berlaku, dan cron reminder bulanan. Status aktif membership = syarat Semut-ID dan role-ID
diakui; bukan sekadar flag `x_active`.

**D4 — Template koloni memakai membership.** Katalog pusat `x_namlah.work.template` (milik Sarang
Semut, ADR-001) mendapat konfigurasi membership: mode biaya, course, approval, lama berlaku, dan
penanda `x_creates_department` untuk template pendaftaran koloni. Template menentukan alur
pendaftaran anggota **dan** koloni; koperasi bersifat read-only.

**D5 — Koloni baru butuh validasi admin Namlah.** `POST /api/koloni/create` tidak lagi auto-approve:
membuat `hr.department` status draft + `res.partner` koloni + membership `pending` bertipe `koloni`.
Founder **belum** berstatus `ratu` dan belum mendapat portal role sebelum admin Namlah menyetujui.
Persetujuan mengaktifkan department, membership, role founder, dan penerbitan QR.

**D6 — Warehouse & fields tunduk ACL Namlah penuh.** Lokasi virtual dan semua pergerakan stok
membawa `x_namlah_department_id` + `x_namlah_koloni_code`; record rule dibuat dari ACL Namlah
(department yang ditugaskan + role), bukan hanya `company_id`. Karena D1 menyisakan satu company,
`company_ids` tidak lagi cukup memisahkan koloni.

**D7 — QR role.** Registry QR menambah `identity_type='role'` dengan kunci kanonik
`<roleCode>@<koloniCode>`, terikat ke `x_namlah.membership`. Scan role memeriksa status membership
saat itu (Odoo tetap source of truth); QR dicabut permanen; payload publik tidak menampilkan Semut-ID.

## 5. Skema yang diusulkan

### `x_namlah.membership` (tambahan)
| Field | Tipe | Catatan |
|-------|------|---------|
| `x_employee_id` | Many2one `hr.employee` | Sumber data anggota (D2). |
| `x_kind` | Selection `semut`, `koloni` | Membedakan pendaftaran anggota vs unit koloni. |
| `x_template_id` | Many2one `x_namlah.work.template` | Template yang mengaktifkan membership. |
| `x_fee_mode` | Selection `free`, `paid` | Default mengikuti template. |
| `x_fee_product_id` / `x_fee_amount` | Many2one / Monetary | Ditagihkan di **satu ledger**, analytic = koloni. |
| `x_course_required` / `x_course_code` | Boolean / Char | Gate e-learning; pakai `ROLE_COURSE_MAP`. |
| `x_course_completed` | Boolean | Hasil `course_completed()`, bukan input manual. |
| `x_approval_mode` | Selection `none`, `ratu`, `admin`, `ratu_or_admin` | Koloni baru = `admin`. |
| `x_approved_by_id` / `x_approved_at` / `x_decision_note` | Many2one / Datetime / Text | Audit trail persetujuan. |
| `x_department_id` | Many2one `hr.department` | Koloni hasil pendaftaran. |
| `x_valid_until` | Date | Berlaku s.d. tanggal ini. |
| `x_renewal_state` | Selection `valid`, `due`, `expired` | Dihitung cron harian. |
| `x_next_reminder_at` / `x_last_reminder_at` / `x_reminder_count` | Datetime / Datetime / Integer | Reminder bulanan (WA/Telegram/email). |
| `x_semut_id_confirmed_at` / `x_role_id_confirmed_at` | Datetime | Bukti konfirmasi pembaruan identitas. |

Status Existing `pending|active|rejected|blocked` dipertahankan; `active` hanya boleh setelah
fee/course/approval terpenuhi.

### `x_namlah.work.template` (tambahan)
`x_membership_required` (Boolean), `x_membership_fee_mode` (`free|paid`), `x_course_code`,
`x_approval_mode`, `x_membership_months` (Integer), `x_creates_department` (Boolean),
`x_koloni_role_code` (Char, default `ratu`).

### `hr.employee` / `hr.department` / `res.partner`
- `hr.department`: `x_namlah_status` (`draft|active|archived`), `x_namlah_analytic_account_id`,
  `x_namlah_parent_department_id` opsional (bukan company hierarchy).
- `hr.employee`: `x_membership_id` (Many2one ke membership aktif), `x_role_valid_until`.
- `res.partner`: `x_namlah_employee_id` (Many2one), mirror field + constraint konsistensi.

### `stock.location` / `stock.move` / `stock.picking`
`x_namlah_department_id` (Many2one), `x_namlah_koloni_code` (Char, index). Diisi otomatis saat
membuat lokasi virtual dan saat alokasi stok; dipakai `ir.rule` ACL.

### `x_namlah.qr`
`x_role_code` (Char), `x_membership_id` (Many2one),
`x_identity_type` ditambah `('role', 'Role ID')`, `x_ref` ditambah `('x_namlah.membership', 'Membership')`.

## 6. Alur

**Pendaftaran anggota:** pilih template → buat/ambil `hr.employee` → membership `pending` →
cek fee (jika paid → invoice satu ledger + analytic koloni) → cek course → approval sesuai template →
`active` → mirror ke `res.partner`, terbitkan QR Semut-ID + QR role → reminder bulanan.

**Pendaftaran koloni baru:** founder isi form → membership `x_kind='koloni'`, department `draft`,
partner koloni dibuat → **admin Namlah** approve → department `active`, analytic account dibuat,
founder jadi `ratu` lewat membership, QR role diterbitkan. sebelum approve tidak ada portal role aktif.

**Reminder bulanan:** cron harian menghitung `x_renewal_state`; cron bulanan mengirim pengingat
untuk konfirmasi/perbarui Semut-ID & role-ID, serta memperpanjang membership. Membership `expired`
mencabut akses role (QR role tidak berlaku) sampai diperbarui.

## 7. Migrasi (ringkas)

1. Backup DB + `dump` sebelum perubahan schema (lihat prosedur `DEPLOY-LINUX-SELFHOST.md`).
2. Backfill `hr.department` dari `res.partner` `x_namlah_is_koloni=True`; isi
   `x_namlah_koloni_code`, analytic account, dan `x_namlah_employee_id` di partner.
3. Backfill `x_namlah.membership` Existing → `x_kind='semut'`, `x_fee_mode='free'`,
   `x_approval_mode='none'`, `x_valid_until` + 1 tahun, `x_renewal_state` sesuai tanggal.
4. Backfill `x_namlah_department_id`/`x_namlah_koloni_code` ke lokasi virtual Existing.
5. Dual-write `company_id` (one ledger) + kode koloni/department selama transisi; record rule
   lama `company_ids` dipertahankan sementara, lalu diganti bertahap.
6. Update UI copy `create-koloni-screen.dart` / `create-koloni-screen.md` (hapus "disetujui otomatis"),
   kontrak `POST /api/koloni/create`, dan docs menu `Membership` (bukan alias AkunScreen saja).

### 7.5 Transisi `company_ids` (ADR-002 §7.5 transitional)

Sesuai §11.1, `res.company` tetap **satu** company pembukuan yayasan. Field
`company_id` / `company_ids` pada rule lama, field mirror, dan hook bootstrap
boleh bertahan hanya sebagai **ADR-002 §7.5 transitional compatibility**,
bukan pembeda koloni aktif. Setiap penggunaan yang tersisa wajib memenuhi:

- berlabel eksplisit `ADR-002 §7.5 transitional` di kode/komentar atau nama rule;
- tidak menjadi satu-satunya filter koloni — filter aktif memakai
  `hr.department` + `x_namlah_koloni_code` + membership `active`;
- tidak menambah `res.company` baru per koloni;
- memiliki target sunset **2026-12-31** setelah verifikasi/staging; penghapusan
  rule mirror dan backfill final tetap memerlukan jendela `-u` + backup yang
  disetujui owner (Y12).

## 8. Alternatif yang ditolak

| Alternatif | Alasan |
|------------|--------|
| Satu `res.company` per koloni | Melanggar D1/Y-1; memecah buku besar. |
| Koloni tetap `res.company` internal untuk ACL | Bertentangan dengan D2/D5 (sumber = `hr.employee`); ACL harus bergerak ke department. |
| Membership hanya reminder, bukan activation gate | Tidak bisa menjamin role/Semut-ID hanya aktif setelah fee/course/approval. |
| QR role menyimpan dataasen identity sebagai source of truth | Odoo tetap source of truth; QR hanya kunci akses yang bisa dicabut. |

## 9. Konsekuensi

**Positif:** satu angka keuangan; struktur organisasi jelas; alur pendaftaran seragam; audit
persetujuan ada; akses gudang mengikuti koloni nyata.

**Biaya/risiko:** amandemen Y4; migrasi ACL dari `company_ids` ke department di banyak modul
(`namlah_catalog`, `lokalmart_company`, `namlah_security`, service API); perubahan kontrak API +
UI; pelatihan Ratu/admin; risiko privacy pada QR role.

## 10. Status implementasi (30 Nov 2026)

Implementasi ADR-001/ADR-002 di repo dikerjakan lintas jalur dengan **file ownership
terpisah**. Commit `fd62b6e` di branch `manggar` merekam baseline awal; seluruh
penguatan berikut masih berupa perubahan **uncommitted** di working tree branch
`manggar`. **Tidak ada install/update, migrasi, `odoo --test-enable`, atau perubahan
DB/live Odoo** yang dilakukan. `namlah-work/` (stale, untracked) tidak dipakai sebagai
sumber implementasi maupun deployment.

**D1 / §11.1 — satu ledger, koloni = department.** `tenant_env()`, `koloni_scope.py`,
checkout, accounting, catalog, Project, LocalMart, QR Trace, dan aturan keamanan tidak
lagi memetakan koloni ke `res.company`. Ruang lingkup aktif memakai
`hr.department` + `x_namlah_koloni_code` + membership `active`. Field
`company_id`/`company_ids` yang tersisa hanya mirror satu company pembukuan dan wajib
beranotasi **ADR-002 §7.5 transitional** dengan sunset **2026-12-31**; tidak ada
`res.company` baru per koloni.

**D2/D3 — employee kanonik + activation gate.** `res.partner` ↔ `hr.employee`
menggunakan constraint dan mirror turunan; `hr.employee.x_membership_id` hanya boleh
menautkan membership `active` (helper `ensure_namlah_employee()` memvalidasi status,
penautan akhir dilakukan ulang setelah keputusan aktif). Semua jalur pendaftaran dan
keputusan memakai `request_semut`/`request_koloni` serta
`action_approve`/`action_reject`/`action_block`; **tidak ada fallback write langsung**
`x_status='active'|'rejected'|'blocked'`. Pending memakai `x_active=False`;
`decide_membership()` gagal tertutup bila aksi model tidak tersedia. Migrasi
`namlah_core` 20.0.10.0.0 menormalkan record lama `pending|rejected|blocked` yang
flag `x_active`-nya masih `True`. Satu-satunya pengecualian tertulis adalah seed
bootstrap `base.user_admin`/root Institute di `lokalmart_company/hooks.py`,
berlabel **`ADR-002 D3 BYPASS`**, hanya bila `namlah_membership` benar-benar tidak
terpasang (status modul dicek lewat `ir.module.module`). Bila modul terpasang,
jalur tetap `request_semut()` + `action_approve()`; bila aksi model tidak tersedia,
seed ditolak (fail closed), bukan jatuh ke bypass.

**D4/D5 — template dan kontrak API.** `AKT-SEMUT-BARU-01` dan
`AKT-KOLONI-BARU-01` mengatur fee/course/approval. `POST /api/koloni/create`
menghasilkan `status='pending'`, `approvalRequired=true`, `membershipId`,
`departmentId` dan menunggu persetujuan admin; founder tidak menjadi Ratu dan tidak
mendapat grup member sebelum aktif. `/api/semut/register`, join koloni, UMKM store,
role revoke, dan tool `register_member` Telegram memakai gate yang sama; seed/fixture
lokal diberi anotasi bypass eksplisit. Role actor (API, portal kasir, transport)
hanya berasal dari membership aktif — `roleCode` dari body atau mirror partner
tidak boleh menaikkan role, dan mirror partner bukan discriminator akses.

**D6/D7 — ACL gudang dan QR role/Semut-ID.** ACL `stock.*`, dashboard, dan rule
project/`x_namlah.*` memakai kode koloni/department dari membership aktif.
`namlah_qr` menerbitkan QR role **dan QR Semut-ID** hanya lewat approval dan
kini menolak `POST/PATCH /api/qr` untuk `identityType='role'|'semut'` dengan
membership tidak aktif memakai `membership_role_access()`; `_ensure_identity_qr()`
juga fail-closed tanpa membership aktif. `roleCode`/`koloniCode` QR dan payload
scan **hanya** bersumber dari membership aktif; body klien, mirror QR, dan
`identityKey` tidak boleh mengganti role. Cabang role global pada domain gudang
juga dihapus: scope tetap koloni/department tervalidasi. Payload publik QR tidak
memuat Semut-ID atau data pribadi; scan menurunkan tier **dan daftar aksi** bila status berubah —
QR role maupun Semut-ID tidak aktif hanya menawarkan `open_landing`, walau actor
admin (backend tetap menolak transaksi/edit/revoke).

**Dokumen/UI/CI.** Kontrak `ApiClient.createKoloni` di `namlah_shared` mengembalikan
`status`, `approvalRequired`, `membershipId`, `departmentId`, `message`; UI sudah
memakainya (bukan `ApiClient.dio`). Copy `create_koloni_screen`, `akun_screen`,
`GATE-MATRIX`, `MENU-MATRIX`, `menus/membership.md`, doc layar, dan
`QR-IDENTITY-MANAGER-RENCANA.md` diselaraskan. `Docs/VERSIONS.md` disinkronkan dengan
manifest (`lokalmart_company` 20.0.1.1.0, `namlah_qr_trace` 20.0.2.0.0). Runner
`scripts/run_adr_static_tests.py` dan langkah CI `adr-static-tests`,
`deny-by-default` (termasuk `--check-inventory --enforce-adr002`, dengan langkah
`project-owner` `--enforce-runtime=write --enforce-adr002` di dalamnya), serta
`node-scripts` tetap aktif.

### Verifikasi yang sudah dijalankan

- `python3 scripts/run_adr_static_tests.py`: **183 tes statis, 0 berkas gagal**;
  guard AST `x_status`, `template`, `company_scope`: **0 temuan**. Cakupan
  mencakup gate actor role API/portal kasir/transport, mirror role/koloni,
  QR Semut-ID, role QR kanonik dari membership, dan scope gudang/jastip/pinjam
  bermembership aktif.
- `python3 scripts/check_project_owner.py --enforce --enforce-runtime=write --enforce-adr002`:
  **0 violation** (85 warning bukan pelanggaran).
- `python3 -m compileall -q namlah-odoo-addons`, `py_compile` file yang diubah,
  manifest sanity (43 modul), XML (133 file), CSV (20 file), dan `node --check`
  seluruh skrip `.cjs`/`.js` yang ter-track: **lolos**. `git diff --check`: bersih.
- `python3 scripts/check_deny_by_default.py --enforce --check-inventory --enforce-adr002`:
  **0 violation** pada 281 route / 102 file; baseline inventory sudah disinkronkan
  dengan source saat ini.
- `dart analyze` tidak dijalankan di sesi ini karena biner Flutter/Dart tidak tersedia;
  job CI `flutter-app` dan `namlah-shared` tetap menjadi pemeriksa resmi.
- Test Odoo berbasis DB (`odoo --test-enable`) **belum** dijalankan sesuai Y12.

### Blocker yang perlu keputusan owner / jendela deploy

1. Owner menyetujui backup + jendela `-u`/install untuk `namlah_core`, `namlah_hr`,
   `namlah_membership`, `namlah_project`, `namlah_catalog`, `namlah_api`, `namlah_qr`,
   dan modul turunan, lalu menjalankan `odoo --test-enable` pada staging.
2. Owner mengonfirmasi satu company ledger (`res.company` id 1 / Institute), kode
   default `namlah_institute` + `hr.department` pendamping, dan backfill live mirror
   QR Trace/pricelist ke kode koloni/department.
3. Owner menyetujui kontrak API QR Trace yang diperluas (`toDepartmentId`,
   `toKoloniCode`, `firstOwnerDepartmentId`, `firstOwnerKoloniCode`) dan sunset
   2026-12-31 untuk field/rule mirror company.
4. Checklist produksi ADR-001 (`backup`, jendela `-u`) dan item `[isi]` kredensial
   smoke di `Docs/PRODUCTION-CUTOVER.md` masih harus dicentang/isi owner.
5. Branch `manggar` belum di-commit/di-push/di-merge; keputusan rilis ada di owner.

## 11. Keputusan pendamping (dikonfirmasi owner 30 Nov 2026)

1. **§11.1 — Y4 diamandemen:** koloni = `hr.department`; `res.company` hanya satu (yayasan) untuk
   pembukuan dan ACL. `company_ids` tidak lagi menjadi pembeda koloni; ACL memakai department +
   `x_namlah_koloni_code`.
2. **§11.2 — relasi partner ↔ employee:** `res.partner.x_namlah_employee_id` Many2one ke
   `hr.employee`, disinkronkan dengan `hr.employee.partner_id` bawaan Odoo (D2).
3. **§11.3 — QR role melengkapi QR Semut-ID:** dua QR per anggota — Semut-ID untuk identitas
   publik, role-ID untuk akses (D7).
4. **§11.4 — membership berbayar:** invoice `product` di satu ledger dengan
   `analytic_distribution` = koloni (D3).
