
> **Catatan versi (26 Nov 2026):** angka versi modul di dokumen ini adalah catatan historis pada saat penulisan, **bukan sumber kebenaran**. Versi aktual: [`VERSIONS.md`](VERSIONS.md) (turunan `__manifest__.py`).


> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).

﻿# Perencanaan LokalMart — Company Branches, PIC vs Customer, Harga & Operasional

> ⚠️ **SUPERSEDED — 15 November 2026.** Dokumen ini digantikan oleh
> **`Docs/Spesifikasi-Namlah-Yayasan.md`** (spec tunggal: Yayasan Namlah Institute +
> Koperasi; **company hierarchy dihapus — semuanya koloni**; kata "company" hanya
> tersisa sebagai detail teknis `res.company`). Isi di sini dipertahankan sebagai
> **histori status implementasi 14–15 Nov 2026** (company tree produksi, modul
> `lokalmart_company`, harga siang/malam, keputusan 14–15 Nov 2026) dan **bukan lagi
> acuan**. Lihat spec baru §4 (pohon entitas), §5–§6 (akun/grup), §11 (migrasi PT →
> Koperasi), §12 (keputusan terkunci Y1–Y17).
>
> **ADR-002 §11.1 (30 Nov 2026) menggantikan pohon company/scope `company_ids` di
> bawah ini:** satu `res.company` pembukuan untuk seluruh Namlah; koloni =
> `hr.department` + `x_namlah_koloni_code` + membership `active`; `company_ids`
> hanya transitional (§7.5, sunset 2026-12-31), bukan company per koloni.

Dokumen kerja internal. Berpasangan dengan **`Perencanaan-Namlah.md`** (jangan dicampur).
Keputusan terkunci dari diskusi 14 Nov 2026 sudah masuk (lihat §2). Tujuan: marketplace
LokalMart milik **PT Lokal Karya Bakti** berjalan di Odoo dengan struktur company yang
jelas, akun PIC internal, dan customer portal — **tanpa** mencampur istilah Namlah.

## 0a. Status implementasi (14 Nov 2026)

> **Odoo project:** `LokalMart — Rencana & Milestones` (id 6, company PT Lokal Karya Bakti)
> memuat 18 task rencana ini (UTF-8 bersih, ASCII only). Project `Namlah Institute —
> Rencana & Milestones` (id 1) kini 60 task (38 task pilot asli + 22 task baru dari
> `Perencanaan-Namlah.md` + `Perencanaan-Lokalmart.md`). Seed: `scripts/one-off/seed_odoo_projects.py` (idempotent).


Dibaca bersama `Perencanaan-Namlah.md` §0 (sisi Namlah).

**Sudah terpasang & terverifikasi di production `namlah` (smoke test saja — BUKAN bukti isolasi):**
- ✅ Modul **`lokalmart_company` terpasang** (110/110 modul loaded): company tree
  **Namlah Institute** (root, repurposed dari main company) → **PT Lokal Karya Bakti**
  → **Jawa Timur** → **Kabupaten Jember** → **Kecamatan Kaliwates** (branch wilayah,
  nama polos); koloni **Koloni Local Pilot** & **Koloni Kaliwates** siblings di bawah
  root (`x_lokalmart_kind` = institute/pt/wilayah/koloni; `x_lokalmart_level` 1–4).
- ✅ **Rename field** `x_namlah_wilayah_code` → **`x_lokal_wilayah_code`** (7 kolom DB +
  seluruh kode + `namlah_views` + `verify_local_odoo.cjs`; `namlah_core` 20.0.7.0.0).
- ✅ **Add `company_id`** ke 10 model `x_namlah.*` + backfill (membership 5, submission
  17.523 baris, partners 9); `project_task`: 38 baris `namlah_institute` ter-backfill ke
  Institute (company 1), sisa 3 baris (kode kosong) dibiarkan `company_id=NULL` (terlihat
  semua internal). **sale.order & account.move kosong** — root tidak memuat transaksi.
- ✅ **Grup PIC LokalMart** terbuat (`group_lokalmart_pic` CRU, `group_lokalmart_pic_wilayah`
  read-only, `group_lokalmart_pic_nasional`); ACLs di `ir.access.csv` (format Odoo 20).
- ✅ **3 akun pilot**: Admin Institute (root), **PIC Nasional PT Lokal Karya Bakti**
  (uid 10, CRU + `group_lokalmart_pic_nasional`; scope PT LKB→Kecamatan Kaliwates + 2
  koloni), **PIC Kecamatan Kaliwates** (read-only; scope Kecamatan Kaliwates + Koloni
  Kaliwates). Passwords sementara di `odoo.log` — **rotasi segera**.
- ✅ Staging `namlah_stage` (DB tersisa di mesin); **smoke test production**:
  login backend kedua PIC, `/discuss` 200, `/api/odoo/health` OK.
- ✅ **Modul `lokalmart_company` terupdate di production** (14 Nov 2026 10:00 WIB):
  - `mail.template` "LokalMart: Undangan PIC (PT LKB)" (ID; untuk PT LKB) +
    `ir.actions.server` "LokalMart: Kirim Undangan PIC" (bulk send) — tampil di form user.
  - **21 pricelists ter-seed**: 2 global PT LKB defaults (Siang/Malam, company_id NULL)
    + 12 per company (Siang+Malam, company_id set, kind='siang'/'malam', currency=IDR).
  - Field baru `res_company.x_lokalmart_kind` / `x_lokalmart_level` + `x_lokal_wilayah_code` aktif.
  - `res_users.x_lokalmart_pic_role` (computed) untuk label peran di undangan.
  - Fresh install membawa schema sepenuhnya (uji pada `namlah_fresh` 14 Nov 2026,
    `exit=0`, 7 companies + 14 pricelists + template benar).
- ✅ **Backup 14 Nov 2026**: `namlah.dump` (12 MB) + filestore 1,13 GB (59.290 file) →
  `<backup_dir>/`; drill restore ke `namlah_stage` OK.
  `pgdata-rusak-20261113` kosong — tidak ada yang dipulihkan.
- ✅ **Pengendali data = PT Lokal Karya Bakti** (keputusan 22) — DPIA berjalan di bawah
  ketentuan PT LKB.
- ✅ **Domain produksi = lokal.or.id** (keputusan 23); API disarankan `api.lokal.or.id`.
- ✅ **DPIA dimulai** — draf `Docs/DPIA-ROPA-draf.md` (butuh review hukum).
- ✅ **Target rekrutmen 500 PIC per company branch** (keputusan 24) — implikasi: onboarding
  PIC harus massal; `PIC itu sedikit` tidak lagi berlaku; pilot tetap 3 akun.
- ✅ **Repo restruktur** (otomatis berlaku untuk LokalMart juga): `apps/namlah_app`
  (satu app), `packages/namlah_shared` path dependency, 4 app di `archive/`; CI tanpa
  secret. Aplikasi Flutter LokalMart (pelanggan) memakai `namlah.lokal.or.id` sebagai
  default host.

**Belum / sedang / menunggu:**
- ⏸️ **Fase E** — `namlah_api` keluar dari uid 2 (`with_user` + `svc_*` + audit). Belum.
- ⏸️ **Harga siang/malam** — belum dikode (keputusan `price_for()` murni, bukan cron
  pricelist; lihat §10).
- ⏸️ **PIC operasional** (kasir/kurir/umkm/surveyor/koperasi) — belum dibuat akun; akun
  pilot lama masih aktif.
- ⏸️ **PIC Nasional & Admin Institute** belum dipakai sehari-hari — belum ada tugas
  operasional yang diamanahkan ke PIC (kutipan produk, closing harian, dst.).
- ⏸️ **Env/secret store** — pepper masih di `ir.config_parameter` (pindah ke secret file
  saat Fase 1 auth).
- 🔒 **Vercel proxy** — dihentikan (keputusan), tapi **deployment masih hidup** —
  action owner: matikan `namlah-lokalmart.vercel.app`; kode sudah bersih.
- 🔒 **Backup terenkripsi + restore drill** — sebagian: backup DB + filestore ada
  (14 Nov 2026), tapi penyimpanan luar PC & enkripsi belum (Fase 0 rencana); `wal` belum jalan.
- 🔒 **Portal SSR** — freeze; pensiun setelah pilot stabil (keputusan 18).
- ⏳ **`namlah-customer` digabung ke `namlah_app`** — belum dimulai (Fase 2).
- ⏳ **Akun pilot lama dinonaktifkan** — setelah cutover pilot stabil.
- ⏳ **DPIA + privacy policy** — belum; wajib sebelum member nyata di production
  (UU PDP berlaku sejak 17 Okt 2024).

### 0a.1 Pembaruan 15 Nov 2026 — LokalMart Web live (`lokalmart_web`) + keterkaitan dengan backend terbatas (`namlah_web_backend`)

> Periode: sesi 14–15 Nov 2026. Backup pra-kerja: `namlah-pre-namlah_web_backend-20261114.dump`
> (13 MB, format custom, `<backup_dir>/`).

**Sudah terpasang & terverifikasi (15 Nov 2026):**

- ? **LokalMart Web live** (`lokalmart_web` 20.0.1.0.0): website **kedua** di Odoo 20 yang
  menyajikan portal pelanggan LokalMart (Flutter web, target `lib/main_customer.dart`,
  kode sama dengan aplikasi Android) di **`https://mart.lokal.or.id`**, terpisah dari
  website Namlah (`/app/`). `homepage_url` website LokalMart → `/lokalmart-app`; asset
  statis lewat controller `/lokalmart/<path>` `auth='public'` dengan **allow-list host
  (`mart.lokal.or.id` saja)**, anti path-traversal, cache `no-store` untuk
  `index.html`/`manifest.json`/`flutter_bootstrap.js` dan `max-age=3600` sisanya, header
  `X-Content-Type-Options: nosniff` + `Referrer-Policy`. Same-origin dengan `/api/*` →
  **cookie sesi Portal terkirim (tanpa CORS)**. Halaman web = **frontend statis** saja.
  Build: `flutter build web --target lib/main_customer.dart --base-href /lokalmart/`,
  disalin ke `build/lokalmart_web` (override via `LOKALMART_WEB_ROOT`).
- ? **Bagaimana webapp dipakai sebagai backend Odoo (model arsitektur)**: Flutter web disajikan
  Odoo same-origin; pengguna tidak menjadi internal user — **customer tetap
  `base.group_portal`** (self-register, HP + PIN, tidak bisa `/web`, tidak Discuss); operasi ORM
  API berjalan `su=True` (uid 2); otorisasi di controller (`namlah_api`, identitas dari sesi,
  `x_namlah.membership`/`roleCode`), bukan ACL Odoo. Webapp = frontend statis saja.
- ? **Backend `/web` dibatasi oleh `namlah_web_backend`** (detail lengkap di
  `Perencanaan-Namlah.md` §0.1): global restriction `company_id in company_ids` pada 10 model
  `x_namlah.*` + `project.project`/`project.task`/`project.milestone`; **tidak ada
  `company_id = NULL`**; record tanpa kode koloni milik root (Institute). Berdampak pada LokalMart
  juga (DB berbagi): **PIC internal ter-scope ke `company_ids`** mereka —
  PIC Nasional PT LKB memegang seluruh company pilot (root **bukan** bagiannya — record
  "Institute-owned" tidak terlihat olehnya), PIC Kecamatan Kaliwates = wilayahnya + Koloni Kaliwates;
  Administrator Namlah Institute (`base.group_system`, `namlah@g.com`) **satu-satunya** yang
  mengakses di luar kode koloni — keputusan owner 15 Nov 2026. PIC Nasional & PIC Kecamatan
  **tidak** termasuk admin Institute → keduanya tidak melihat record Institute-owned.
- ? **Menu lintas-koloni disembunyikan dari non-Institute** (Koloni Link, Kurasi Mega,
  Kurasi Katalog, WhatsApp Log, Telegram Log) — sama berlaku untuk LokalMart.
- ? **17.523 submission berkode `mega_lokalkaryabakti` (company PT LKB)**: terlihat admin
  Institute + **PIC Nasional** (PT LKB ada di `company_ids`-nya), **tidak terlihat
  PIC Kecamatan / Ratu koloni** (PT LKB tidak ada di `company_ids`-nya). Untuk LokalMart:
  bila alur kurasi/marketplace butuh mereka terlihat lebih luas, mapping kode sumber harus
  disesuaikan (menunggu keputusan owner — lihat §0a terbuka di bawah).
- ? PIC Wilayah/Koloni pilot (3 akun `pic.nasional@lokal.or.id`, `pic.kaliwates@…`) kini bekerja
  di bawah restriction: PIC Nasional melihat seluruh company pilot (semuanya di `company_ids`-nya),
  PIC Kecamatan hanya wilayahnya + koloni-nya. PIC Kecamatan (dan pilot user lain) **kehilangan
  company root "Namlah Institute"** pada 15 Nov 2026.

**Keputusan owner 15 Nov 2026 (terkunci):**
- Webapp LokalMart disajikan Odoo (bukan hosting statis terpisah); customer tetap portal
  class; backend `/web` dibatasi; Administrator Namlah Institute satu-satunya yang bisa
  akses lintas koloni; tidak ada record `company_id = NULL` di scope — global = milik Institute.
- LokalMart Web dan Namlah Web = **dua website/two host yang berbeda, satu codebase
  `namlah_app`**, dua flavor (`main.dart` Namlah, `main_customer.dart` LokalMart).

**Catatan/pertimbangan terbuka:**
- ? **Restart Odoo diperlukan** agar cache access-rights memuat baru (belum dilakukan 15 Nov 2026).
- Menunggu jawaban owner: (1) mapping 17.523 submission mega_lokalkaryabakti — Institute-only
  atau terlihat PIC Nasional (pilot) / koloni sumber?; (2) apakah PIC LokalMart perlu menu
  bantuan/teknis? (sekarang kabarnya menu lintas-koloni disembunyikan saja, menu standar
  biarkan); (3) apakah kasir/kurir/surveyor LokalMart dipromosikan internal (sekarang tetap
  portal seperti keputusan "hanya non-customer = internal", tetap berlaku — sama untuk Namlah).

## 1. TL;DR


- LokalMart = marketplace milik **PT Lokal Karya Bakti (PT LKB)** — hierarki company
  branches: **PT LKB (Nasional) → Jawa Timur → Kabupaten Jember → Kecamatan Kaliwates**.
- Root semua = **Namlah Institute** (akun admin; administratif, tanpa transaksi).
- **Default akun = portal** (self-register app/web, HP ternormalisasi + PIN via Telegram).
  **Internal = hanya PIC LokalMart** — aktor target rekrutmen 500 PIC per branch
  (±3.500 akun) — onboarding massal (bulk provisioning), bukan manual satu-satu.
- Role pengawas = **PIC LokalMart**; dua grup teknis: `group_lokalmart_pic` (PIC koloni,
  CRU) dan `group_lokalmart_pic_wilayah` (PIC wilayah L1–L4, **read-only**).
- **Setiap role selain customer = internal** (kasir/kurir/umkm/surveyor/koperasi/PIC/admin).
- Koloni = company **siblings di bawah root** (lepas dari wilayah); branch pilot lengkap
  dibuat sekarang. Pengendali data = **PT LKB**; domain produksi = **lokal.or.id**; DPIA
  sedang berjalan (`Docs/DPIA-ROPA-draf.md`).

## 2. Keputusan terkunci (14 Nov 2026)

1. **LokalMart punya hierarki & company branches sendiri.** Namanya:
   ```
   Namlah Institute                    ← root company (parent semuanya; akun admin di DB Odoo; tanpa transaksi)
   └── PT Lokal Karya Bakti            ← LEVEL 1 (Nasional / Pusat — induk operasi LokalMart)
       ├── Jawa Timur                  ← LEVEL 2 (Provinsi)
       │   └── Kabupaten Jember        ← LEVEL 3 (Kabupaten/Kota)
       │       └── Kecamatan Kaliwates ← LEVEL 4 (Kecamatan)
       └── ... (provinsi lain, menyusul)
   ├── Koloni Kaliwates                ← KOLONI (child ROOT, LEPAS dari hierarki wilayah)
   ├── Koloni LokalPilot               ← KOLONI
   └── ...                             ← koloni baru = child ROOT, BUKAN child kecamatan
   ```
2. **Nama company branches = nama wilayah saja** ("Jawa Timur", "Kabupaten Jember",
   "Kecamatan Kaliwates") — tanpa awalan brand; root & level 1 memakai nama hukum.
3. **Root = Namlah Institute** — jangkar administratif & pemilik akun admin DB. Tidak ada
   transaksi yang diposting ke root. (Konteks Institute sebagai penjaga spec Namlah:
   lihat `Perencanaan-Namlah.md` — jangan dicampur ke rancangan ini.)
4. **PIC LokalMart** (bukan "Ratu Semut") = satu nama keluarga untuk pengawas/operator
   internal LokalMart. Cakupan via `company_ids`, bukan grup per level.
5. **Default LokalMart = portal user.** Self-register → portal; internal hanya PIC.
6. **Satu akun per orang** (PIC yang belanja memakai akun internalnya).
7. **Koloni** = company `kind=koloni` di bawah root, selalu; tanpa `level`.
8. Customer LokalMart (role `member`) = **portal, tidak pernah internal by default**.
9. ✅ **PIC dipecah DUA grup sekarang** (bukan nanti): `group_lokalmart_pic` (PIC koloni —
   CRU) vs `group_lokalmart_pic_wilayah` (PIC wilayah L1–L4 — **read-only**).
10. ✅ **Setiap role selain customer = internal** — surveyor, kurir, kasir, umkm, koperasi,
    PIC, admin. Hanya `member` (customer) yang portal.
11. ✅ **Pilot membuat branch lengkap sekarang** (bukan lazy): Namlah Institute →
    PT Lokal Karya Bakti → Jawa Timur → Kabupaten Jember → Kecamatan Kaliwates.
12. ✅ **Customer LokalMart tetap portal.** Tidak ada perubahan untuk pembeli.
13. ✅ **Rename permanen** field wilayah → **`x_lokal_wilayah_code`** (dari `x_namlah_wilayah_code`).
14. ✅ **PIC Nasional = PIC di PT Lokal Karya Bakti** — satu akun (level 1), bukan dua
    akun terpisah. Nama tampilan: **"PIC Nasional PT Lokal Karya Bakti"** (ikuti pola
    "PIC <Level> <Nama Wilayah>", mis. "PIC Provinsi Jawa Timur", "PIC Kecamatan Kaliwates").
15. ✅ **Module baru `lokalmart_company`** (bukan extend `namlah_core`).
16. ✅ **Customer (portal): 2FA tidak wajib dulu; OTP/PIN customer hanya via Telegram** —
     WA/email OTP untuk customer tidak dibangun dulu. (2FA PIC/admin — tidak wajib dulu, keputusan 19.)
17. ✅ **Vercel proxy dihentikan 14 Nov 2026** — semua klien langsung ke Odoo (pilot:
    `namlah.lokal.or.id` / LAN `192.168.3.6:8069`; produksi: domain produksi saat cutover).
    Portal SSR `/namlah/*` ≠ Vercel — freeze sekarang, pensiun setelah pilot (keputusan 18).
18. ✅ **Portal SSR `/namlah/*` di-freeze sekarang; dipensiunkan setelah pilot stabil**
    (target Fase 3, minggu 12–13). Tidak ada fitur baru di portal; transaksi hanya via
    app; website publik dipertahankan. Customer yang masih butuh web katalog/checkout
    sementara tidak punya pengganti — disadari.
19. ✅ **2FA tidak wajib dulu — termasuk PIC Nasional & admin root.** Password kuat +
    akun internal manual + audit login sebagai pembatas; evaluasi lagi saat pilot stabil.
20. ✅ **Aliansi & Mega-catalog**: dibaca semua PIC wilayah (lintas) + PIC koloni;
    **ditulis hanya PIC Nasional** (buat/approve/cabut aliansi, pilih mega).
21. ✅ **Pilot cukup 3 akun** — tidak lebih. Seluruh populasi akun internal pilot:
    1. **Admin Namlah Institute** (1 akun; root company; `group_system`) — akun admin DB.
    2. **PIC Nasional PT Lokal Karya Bakti** (1 akun; level 1) — `group_lokalmart_pic`
       (CRU), `company_ids` = PT LKB + Jawa Timur + Kabupaten Jember + Kecamatan Kaliwates
       + Koloni Kaliwates (+ Koloni LokalPilot selama pilot).
    3. **PIC Kecamatan Kaliwates** (1 akun; level 4) — `group_lokalmart_pic_wilayah`
       (read-only), `company_ids` = Kecamatan Kaliwates + Koloni Kaliwates.
    - Konsekuensi keputusan 9+20: **PIC Nasional masuk grup CRU** (satu-satunya PIC wilayah
      di pilot + satu-satunya penulis aliansi/mega); `group_lokalmart_pic_wilayah` (read-only)
      berlaku untuk L2–L4. PIC Kecamatan Kaliwates read-only di Kaliwates.
    - Akun operasional (kasir/kurir/umkm/surveyor/koperasi) dibuat saat perlu — tidak
      dibuat sekarang. Member = portal seperti biasa.
    - Akun pilot lama (member.pilot, ratu.pilot, kurir.pilot, kasir.pilot, surveyor.pilot,
      budi, wati, pedagang.pilot) **dinonaktifkan** atau jadi portal — keputusan final
      setelah staging terverifikasi.

## 3. Pohon company & metadata

Field baru di `res.company` (module baru **`lokalmart_company`** — keputusan 15; field
ber-prefiks LokalMart untuk domain ini):

| Field | Tipe | Isi |
|---|---|---|
| `x_lokalmart_kind` | selection | `institute` (root) \| `pt` (level 1) \| `wilayah` (level 2–4) \| `koloni` |
| `x_lokalmart_level` | integer | 1 = PT LKB · 2 = provinsi · 3 = kab/kota · 4 = kecamatan (bukan untuk kind=koloni) |
| `x_lokal_wilayah_code` | char | Kode wilayah (rename dari `x_namlah_wilayah_code`; bisa dipakai untuk Opsi B) |

Aturan:
- Root `Namlah Institute` = satu-satunya `kind=institute`.
- `PT Lokal Karya Bakti` = `kind=pt`, parent = root, `x_lokalmart_level=1`.
- `kind=wilayah`: parent = wilayah atasnya (provinsi→PT, kota→provinsi, kecamatan→kota);
  nama = nama wilayah polos.
- `kind=koloni`: parent = **root**; `x_lokalmart_level` kosong. `x_lokal_wilayah_code`
  terisi untuk nanti (Opsi B).

## 4. Dua jenis akun LokalMart

| | **Customer LokalMart** (default) | **PIC LokalMart** (internal, manual) |
|---|---|---|
| Cara dapat akun | Self-register app/web (HP + PIN via Telegram) | Dibuat via onboarding massal (bulk script/undangan — lihat keputusan 24; **bukan** manual satu-satu di skala 500/branch) |
| Grup | `base.group_portal` | PIC: `group_lokalmart_pic` / `group_lokalmart_pic_wilayah`; operasional: `group_lokalmart_kasir` dst. (§5) |
| Bisa `/web` | Tidak | Ya |
| Akses data | Hanya miliknya (katalog, keranjang, pesanan) | Sesuai `company_ids` + ACL grup |
| Bisa belanja | Ya (as portal) | Ya (as dirinya — satu akun) |
| Bisa Discuss | Tidak | Ya |
| Skala target (12 bulan) | 500 PIC per company branch (±3.500 akun internal, keputusan 24) | Basis pilot tetap 3 akun; onboarding massal wajib |

Populasi PIC (semua manual, semua internal — keputusan 10: semua non-customer internal):

| PIC LokalMart | Grup teknis | Scope (`company_ids`) |
|---|---|---|
| PIC Nasional (L1) — **"PIC Nasional PT Lokal Karya Bakti"** | `group_lokalmart_pic` (CRU) | PT LKB + **semua koloni** + semua wilayah (eksplisit; admin) |
| PIC Provinsi (L2) | `group_lokalmart_pic_wilayah` (read-only) | provinsi ybs + semua koloni di provinsi itu |
| PIC Kab/Kota (L3) | `group_lokalmart_pic_wilayah` (read-only) | kab/kota ybs + semua koloni di wilayah itu |
| PIC Kecamatan (L4) | `group_lokalmart_pic_wilayah` (read-only) | kecamatan ybs + koloni di kecamatan itu |
| PIC Koloni | `group_lokalmart_pic` | koloni miliknya |
| PIC Kasir | `group_lokalmart_kasir` | koloni posko |
| PIC Kurir | `group_lokalmart_kurir` | koloni |
| PIC UMKM | `group_lokalmart_umkm` | koloni |
| PIC Surveyor | `group_lokalmart_surveyor` | koloni |
| PIC Koperasi | `group_lokalmart_koperasi` | koloni |

PIC wilayah = **read-only** (keputusan 9): melihat laporan/kanban/dashboard lintas koloni,
tidak bisa menulis/approve. PIC koloni = CRU penuh di koloni yang ditugaskan. Grup
operasional = ACL sempit per fungsi. Satu nama keluarga tampilan "PIC LokalMart",
tapi ACL dibedakan per grup. Semuanya internal.

## 5. Grup & ACL (dua sumbu)

> **Status: historical/superseded (ADR-002 §11.1, 30 Nov 2026).** "Sumbu company"
> (§5–§8) dan Opsi A `company_ids` per PIC adalah desain 14–15 Nov 2026. Kini satu
> `res.company` pembukuan; batas koloni aktif = `hr.department` +
> `x_namlah_koloni_code` + membership `active`; `company_ids` transitional
> (§7.5, sunset 2026-12-31) dan tidak boleh menambah company per koloni.

Sumbu 1 — **company** (`company_ids` / `company_id` aktif): batas baris. Record rule
standar multi-company `['|', ('company_id','=',False), ('company_id','in',company_ids)]`
untuk semua model bisnis + `x_*` (tambah kolom `company_id` required+index). Master
bersama lintas-koloni eksplisit `company_id=False` (mega catalog, aliansi).

Sumbu 2 — **grup**: tingkat operasi. Default deny; Settings/Apps hanya `group_system`.

| Grup | Hak | Menu /web |
|---|---|---|
| `base.group_portal` (Customer) | baca miliknya | — (tidak `/web`) |
| `group_lokalmart_kasir` | CRUD SO/POS koloni | Kasir + Discuss |
| `group_lokalmart_kurir` | baca+update proof/status misi sendiri | Misi + Discuss |
| `group_lokalmart_umkm` | CRU submission miliknya | Toko Saya + Discuss |
| `group_lokalmart_surveyor` | CRU foto-tugas miliknya | Misi Foto + Discuss |
| `group_lokalmart_koperasi` | baca laporan koloni | Laporan + Discuss |
| `group_lokalmart_pic` | CRU + approve **di koloninya** | Kurasi/Pantau koloni + Discuss |
| `group_lokalmart_pic_wilayah` | **read-only** lintas koloni di wilayahnya | Pantau wilayah + Discuss |
| `group_system` (admin root) | CRUD | penuh |

> Read-only PIC wilayah di-enforce di `ir.model.access` — bukan sekadar menu disembunyikan.
> Konsekuensi: PIC wilayah tidak bisa menulis apa pun (approve, edit produk, dst.) di koloni
> manapun, walau koloni itu ada di `company_ids`-nya.
>
> **Aliansi & Mega-catalog** (lintas-koloni, `company_id=False`): dibaca semua internal
> (PIC apapun + member koloni terkait); **ditulis hanya PIC Nasional** — buat/approve/cabut
> aliansi & pilih mega (keputusan 20).

## 6. Menjangkau lintas koloni dari wilayah (inti masalah)

Koloni tidak child-of wilayah → tidak ada aturan otomatis. Dua opsi:

**Opsi A — `company_ids` eksplisit per PIC wilayah (pilot & jangka pendek — dipakai)**
Admin menambahkan koloni relevan ke `company_ids` setiap PIC wilayah saat (a) membuat
akun PIC, (b) membuat koloni baru. Checklist wajib di alur "buat koloni".
- Plus: nol custom code; rules standar bekerja; revoke = lepas company_ids.
- Minus: pemeliharaan manual per koloni baru; masih murah (PIC sedikit).

**Opsi B — record rule berbasis `x_lokal_wilayah_code` (jangka panjang)**
Rule/kueri custom "koloni dengan kode pada subtree wilayah saya" (field sudah ada setelah
rename). Plus: nol perawatan per koloni baru. Minus: custom code + test + kompleksitas
domain (operator LIKE/subtree di domain rule tidak native). Evaluasi setelah ≥ 2 koloni
per kota atau ≥ 20 koloni total.

Rekomendasi: mulai Opsi A; Opsi B dikaji nanti.

## 7. Discuss & modul backend (semua internal)

- Internal login `/web` → landing **"Aktivitas Saya"** (tugas ditugaskan padanya) atau Discuss.
- Menu terlihat per grup (§5); sisanya disembunyikan via `groups_id`.
- Discuss = **semua internal** (PIC + OP); **kanal privat per koloni** dibuat PIC koloni;
  DM antar-semut boleh lintas koloni (fitur, bukan data); tidak ada kanal publik koloni;
  Discuss tidak dipakai untuk data transaksi. Perhatian: internal punya akses baca bawaan
  yang lebih luas daripada portal — seluruh ACL `base.group_user` perlu diaudit (§12).
- Customer portal: **tidak** ada Discuss — komunitas tetap jalur custom (`x_namlah.chat.message`,
  forum publik, dst.) — tidak berubah.
- Portal SSR `/namlah/*`: **freeze sekarang** → pensiunkan setelah pilot stabil (lihat
  `Perencanaan-Namlah.md` §4.10 & keputusan 18).

## 8. Pembuatan & offboarding akun PIC (checklist admin root)

1. Buat `res.users` + `res.partner`; login = Semut-ID/HP; email terverifikasi.
2. Grup sesuai jabatan (§4) + `company_ids` = scope (§6 Opsi A): untuk PIC wilayah, semua
   koloni di wilayahnya + company wilayah/PT-nya.
3. `company_id` aktif = company tugas utama (mis. Jawa Timur untuk L2; koloni asal untuk
   PIC Koloni).
4. Password kuat + wajib ganti saat login pertama; **2FA TOTP tidak wajib dulu — termasuk
   PIC Nasional & admin root; OTP/PIN customer hanya via Telegram** (keputusan 16 & 19).
5. Kirim kredensial via kanal aman; catat di register PIC (nama, jabatan, scope, tanggal,
   pembuat) — register disimpan di company root.
6. **Checklist wajib "buat koloni baru"**: buat company koloni (child root) → propagate ke
   `company_ids` PIC Nasional + PIC wilayah terkait → umumkan/onboard koloni.
7. Offboarding: `active=False` (jangan dihapus); sesi mati otomatis; `company_ids`
   dibersihkan; register diarsipkan.

## 9. Migrasi dari kondisi sekarang

1. **Buat branch pilot lengkap** (keputusan 11): `Namlah Institute` (root) → `PT Lokal
   Karya Bakti` (L1) → `Jawa Timur` (L2) → `Kabupaten Jember` (L3) → `Kecamatan Kaliwates`
   (L4). Plus koloni eksisting (koloni_localpilot, Koloni Kaliwates) sebagai company
   `kind=koloni` di bawah root.
2. `x_namlah.*` + `x_lokal_wilayah_code` backfill: `company_id` dari `x_namlah_koloni_code`;
   `company_id=False` untuk master global.
3. `res.users` (keputusan 21): buat **3 akun** — Admin Namlah Institute (root, `group_system`,
   company_ids = semua pilot), PIC Nasional PT Lokal Karya Bakti (`group_lokalmart_pic`,
   scope semua pilot), PIC Kecamatan Kaliwates (`group_lokalmart_pic_wilayah`, scope
   Kaliwates). Akun pilot lama dinonaktifkan/dijadikan portal **setelah staging terverifikasi**.
   `member` tetap portal.
4. **Vercel proxy dihentikan** (keputusan 17): semua klien langsung ke Odoo; default
   `api_client` di 4 app lain dibersihkan dari Vercel; smoke test per app; dokumentasi
   base URL (`Docs/API-BASE-URL.md`) diperbarui (Vercel mati, semua klien → Odoo).
5. Rules multi-company + helper; **suite isolasi tenant** hijau di CI (2 koloni fixture).
6. `namlah_api`: token → `with_user(user internal)`; hapus uid 2; tes 44/44 hijau.
7. Portal tetap untuk customer (freeze); `namlah_theme` dipakai PIC; Discuss per koloni
   (privat).
8. Dump dulu + dry-run 2× + **restore drill** sebelum migrasi data pilot.

## 10. Harga siang/malam (**diimplementasikan sebagian, 14 Nov 2026**; review di Perencanaan-Namlah section 4.9)

Tanggal: 2026-11-14 Â· Estimasi: **beberapa hari** desain + implementasi + tes (bukan 1-2 jam) Â·
Status: **parsial â€” mesin native dikode & teruji (odoo shell, tanpa commit); formula final tetap menunggu owner**.

> **Update 14 Nov 2026 (adendum checkout):** pendekatan diubah dari `price_for()` murni +
> "pricelist tinggal untuk tampilan" menjadi **pricelist native + pemilihan otomatis di AWAL SO**:
> - `x_namlah_price_kind` (`siang`/`malam`) kini ada di baris SO & baris Invoice
>   (`namlah_core` 20.0.8.0.0; ikut ke Invoice via `_prepare_invoice_line`).
> - `namlah_api` (20.0.7.0.0): `/api/checkout` di-rewrite penuh â€” harga dibaca server-side dari
>   pricelist `x_lokalmart_pricelist_kind` milik **company order** (company partner koloni;
>   fallback global PT LKB, lalu list_price). Aturan pemilihan siang/malam = jam buka toko server-side
>   (semantik sama dengan `/api/store/status`; jam klien tidak dipercaya).
> - Pricelist siang/malam (21 record, di-seed `lokalmart_company`) masih kosong (0 item), jadi harga
>   siang saat ini = list_price. **Formula final belum diputuskan owner** (lihat krisis markup di
>   bawah); admin mengisi item pricelist sendiri di backend (itulah keuntungan native) â€” ceil bertingkat
>   (500/1.000/5.000/10.000) **tidak ekspresibel** di pricelist formula Odoo, jadi pilihannya: (a) satu
>   aturan flat (mis. markup % + ceil 500/1.000), atau (b) tetap `price_for()` custom (merevisi
>   keputusan ini). Putusan akhir menunggu owner + saran hukum (label harga siang, UU Perlindungan
>   Konsumen) dan akuntan (PPN siang/malam).
> - SO dibuat company-konsisten (aturan `_check_company` Odoo): company order = company partner koloni
>   (mis. Koloni Local Pilot); gudang per company dibuat untuk 6 company (PT LKB, Jawa Timur, Jember,
>   Kaliwates, Koloni Local Pilot, Koloni Kaliwates) â€” sebelumnya `action_confirm` gagal:
>   `RedirectWarning: Please create a warehouse for company ...`.
> - Produk dari "Terbitkan Master" masih `consu` (non-storable), jadi belum ada `stock.picking`.
>   Aktivasi stok penuh (`is_storable=True` pada 17.523 produk terbit) via
>   `scripts/one-off/backfill_products_storable.py` (dry-run default; `NAMLAH_APPLY=1` untuk tulis) â€”
>   menunggu persetujuan owner.
> - Bukti uji (odoo shell, tanpa commit): SO -> `action_confirm` -> `state=sale`; pricelist
>   "LokalMart Siang - Koloni Local Pilot" terpilih otomatis (jam 19:07 WIB = jam buka); total 6.000;
>   `x_namlah_price_kind` tersimpan di baris.
> - Restart `NamlahOdoo` diperlukan agar kode baru aktif (servis butuh elevasi; admin:
>   `sc.exe stop/start NamlahOdoo`).

### Latar
LokalMart butuh **harga siang** (saat toko buka — harga di-markup, pembulatan ke atas)
dan **harga malam** (di luar jam buka — default). Semua harga diatur lewat pricelist.

### Keputusan yang sudah diambil
- Formula siang (markup = pembulatan ke atas, tanpa % per produk):

  | Harga malam | Harga siang |
  |---|---|
  | < Rp5.000 | ceil ke 500 terdekat (3.100→3.500; 4.900→5.000) |
  | < Rp10.000 | ceil ke 1.000 (5.200→6.000; 7.500→8.000) |
  | < Rp50.000 | ceil ke 5.000 (12.300→15.000) |
  | ≥ Rp50.000 | ceil ke 10.000 (58.400→60.000) |

  ⚠️ **Krisis markup tidak proporsional** (bukan pembulatan wajar):
  Rp9.900→Rp10.000 (**+1%**), Rp10.000→Rp10.000 (**0%**), tapi Rp10.100→Rp15.000
  (**+48,5%**); Rp1.100→Rp1.500 (**+36%**). Pelanggan akan merasakan lonjakan acak.
  Keputusan final formula **harus** menyertakan batas persen maksimum (mis. +10%) atau
  satu aturan pembulatan bertingkat yang dievaluasi varian persentasenya — **belum
  diputuskan**.
- Jendela harga siang = **selama toko buka** (`x_namlah_open_hour` → `close_hour`, `isOpen`
  dari `/api/store/status`); selebihnya = malam. **Parameter waktu dari klien tidak boleh
  dipercaya** — `kind` harus dikunci server saat penawaran dibuat (anti jam dimanipulasi);
  `client_created_at` hanya diterima dalam batas wajar.
- **Penawaran harga dengan token + masa berlaku** (15–30 menit): harga keranjang dikunci
  saat penawaran dibuat, tidak berubah di ujung checkout — mencegah race di peralihan
  jam/hari.
- Semua harga diatur dari pricelist (katalog, UMKM, POS).
- Docs di `Docs/` — dibuat terpisah; isi & struktur menyusul.

### Rencana implementasi (FINAL — cron ditolak)
- Fungsi murni **`price_for(product, kind, at)`** di helper server (`namlah_api` /
  `namlah_core`): hitung harga siang/malam dari `list_price` + tier di atas.
- Baris order dibuat dengan `price_unit` terisi eksplisit dari `price_for(...)` +
  **field baru `x_namlah_price_kind`** (`siang`/`malam`) di baris SO/Invoice — historis
  harga aman tersimpan di baris, tidak pernah dihitung ulang setelah konfirmasi.
- Pricelist tinggal untuk tampilan katalog (malam = `list_price`; siang = `price_for`).
- **Pricelist formula Odoo belum terverifikasi** tidak bisa mengekspresikan ceil bertingkat
  — jangan andalkan (markup tetap lewat fungsi). Pengujian formula murni di unit test.
- `store_mode` + `open/close_hour` (`auto | always_open | always_closed | maintenance`)
  tetap dipakai untuk isOpen.
- **Siapa menerima selisih?** (platform / koperasi / UMKM) — belum diputuskan; menentukan
  pembukuan, pajak, dan transparansi harga WAJIB jelas di label untuk konsumen (UU
  Perlindungan Konsumen). Konsultasikan ke ahli hukum soal kewajiban label harga siang.
- Bila tim tetap ingin tampilan pricelist siang di katalog: snapshot on-demand (bukan
  cron harian) — generate saat dibutuhkan, bukan otomatis tiap 04:00.

### C. Docs (`Docs/`)
`README.md` index + `01-marketing-lokalmart.md`, `02-server-architecture.md`,
`03-workflow-operasional.md`, `04-pricing-siang-malam.md`, `05-decisions.md` (ADR),
`06-roadmap.md`.

### D. Risiko & rollback
- `price_for` testable di unit test; gagal = malam tetap dipakai (fail-open).
- Toko tutup → malam selalu; app offline tetap pesan normal (cache harga + flag).
- **Detail pajak (PPN)** — harga siang/markup harus didesain jujur di struk & laporan;
  skema PPN siang/malam dikonfirmasi dengan akuntan.

### E. Yang sudah ada (fondasi)
- PostgreSQL 17 lokal + service `NamlahOdoo` (di PC Windows; target pindah VPS sesuai
  rencana Fase 0).
- Modul `namlah_*` terpasang; `namlah_core` 20.0.7.0.0.
- `/api/store/status` live (mode `always_open/always_closed/maintenance/auto` diuji).
- Tunnel Cloudflare aktif (`namlah.lokal.or.id`; kredensial dan config **tidak** di repo).

### F. Langkah eksekusi
1. `-u namlah_core` (fungsi `price_for` + helper `store_time.py` + `x_namlah_price_kind`).
2. `-u namlah_views` (bila tombol/catatan UI tetap dipakai).
3. Restart service (1× konfirmasi UAC) — atau `sc.exe stop/start NamlahOdoo`.
4. Test: `/api/store/status`; harga katalog 06:00 vs 22:00; unit test `price_for`.
5. Formula final (harga + batas persen maksimum) + label transparansi — persetujuan
   owner + saran hukum.
6. Docs (bagian C).
## 11. Keputusan owner

**Sudah diambil (14 Nov 2026):**
1. ✅ **PIC Nasional = PIC di PT Lokal Karya Bakti** — satu akun level 1, bukan dua akun;
   nama tampilan **"PIC Nasional PT Lokal Karya Bakti"**.
2. ✅ **Module baru `lokalmart_company`** (bukan extend `namlah_core`) — keputusan 15.
3. ✅ **Customer (portal): 2FA tidak wajib dulu; OTP/PIN hanya via Telegram** — keputusan 16.
4. ✅ **Vercel proxy dihentikan 14 Nov 2026** — keputusan 17; semua klien langsung ke Odoo.
5. ✅ **Portal SSR `/namlah/*`: freeze sekarang; pensiun beberapa minggu setelah go-live** — keputusan 18.
6. ✅ **2FA tidak wajib dulu — termasuk PIC Nasional & admin root** — keputusan 19.
7. ✅ **Aliansi & Mega-catalog: baca semua internal; tulis hanya PIC Nasional** — keputusan 20.
8. ✅ **Pilot cukup 3 akun** (Admin Institute + PIC Nasional + PIC Kecamatan Kaliwates) — keputusan 21.
9. ✅ **Pengendali data: PT Lokal Karya Bakti** (satuan, bukan joint) — keputusan 22.
10. ✅ **Domain produksi = lokal.or.id** (`api.lokal.or.id` disarankan untuk API; website
    publik di `lokal.or.id`) — keputusan 23.
11. ✅ **Target rekrutmen 500 PIC per company branch** — keputusan 24. Implikasi: onboarding
    PIC harus massal (bulk provisioning), bukan manual satu-satu; Odoo Community unlimited
    user bukan masalah; desain onboarding massal (script CSV oleh admin PT LKB? atau PIC
    Nasional dapat generate undangan?) — **menunggu keputusan owner**.
12. ✅ **DPIA dimulai**: draf `Docs/DPIA-ROPA-draf.md` — butuh review penasihat hukum/DPO
    sebelum go-live.
13. ✅ **Onboarding massal = undangan email/Telegram** (keputusan owner 14 Nov 2026) — bukan
    script CSV/generator undangan. Template `LokalMart: Undangan PIC (PT LKB)` sudah ada;
    server action "LokalMart: Kirim Undangan PIC" mengirim ke beberapa user sekaligus
    (bulk send dari form user di Odoo).
14. ✅ **Password sementara PIC di `odoo.log` dibiarkan** (keputusan owner 14 Nov 2026) —
    tidak dirotasi sekarang; rotasi terencana setelah pilot stabil. Jangan dipakai sebagai
    alasan menunda backup terenkripsi.
15. ✅ **Vercel shutdown = action owner** (keputusan owner 14 Nov 2026) — semua referensi
    kode sudah bersih dari Vercel; deployment dimatikan manual oleh owner melalui dashboard
    (bukan oleh agent). Apps sudah menunjuk Odoo sebelum shutdown terjadi.
16. ✅ **Domain final = lokal.or.id** (keputusan owner 14 Nov 2026) — `lokalmart.id` dihapus
    dari semua referensi kode & dokumen; satu-satunya domain produksi = **lokal.or.id**
    (API: `api.lokal.or.id`; website publik: `lokal.or.id`). Akun pilot PIC masih memakai
    login `@lokalmart.id` — tidak diubah sekarang (eksplorasi ulang saat cutover produksi).
17. ✅ **Akses agent ke Odoo ditutup** (keputusan owner 14 Nov 2026) — agent tidak lagi
    membaca `odoo.conf`, menjalankan `psql`/`odoo` shell, atau me-restart service. Semua
    perubahan Odoo setelah ini dilakukan owner (manual) atau lewat repo + dokumentasi
    (agent hanya baca & tulis repo, tidak live Odoo).
13. ✅ **Tidak ada VPS — semua di PC Windows** (keputusan owner 14 Nov 2026). Server mati
    terjadwal malam → **aplikasi WAJIB bekerja tanpa server** (offline-first wajib:
    customer/kurir/kasir/UMKM menyimpan outbox lokal, sync saat server hidup). VPS =
    keputusan tertulis di masa depan, bukan sekarang.
14. ✅ **Onboarding PIC wajib eLearning dulu** (tanpa keluar dari aplikasi; masuk sebagai
    task di menu **Aktivitas**; tugas PIC terkunci sampai lulus kursus onboarding).
    Berlaku SEMUA peran internal — kursus onboarding mengikat sejak akun aktif.
15. ✅ **Pricelist per company branch/koloni** (module `lokalmart_company`): tiap company
    punya pricelist editable oleh PIC-nya (ACL per-company); PT LKB memiliki pricelist
    global **Siang** & **Malam** (tidak dihapus/dirubah oleh PIC cabang) yang dapat
    dipakai PIC di bawahnya. Multi-company restriction aktif untuk model pricelist.
    ✅ **14 pricelist** (2 global PT LKB + 12 per company) ter-seed di fresh install.
16. ✅ **Template undangan PIC** (Bahasa Indonesia untuk PT Lokal Karya Bakti):
    `mail.template` "LokalMart: Undangan PIC (PT LKB)" + server action "LokalMart: Kirim
    Undangan PIC" (bulk kirim dari form user) — module `lokalmart_company`, terpasang &
    terverifikasi di staging.
17. ✅ **DPIA = kerangka saja** — `Docs/DPIA-ROPA-draf.md`; butuh review penasihat
    hukum/DPO; tidak berlaku sebelum ditandatangani.
18. ✅ **Semua target legal siap 1 Januari 2027**: DPIA final, consent, privacy policy
    (`/privasi`), ROPA final, DPA dengan pemroses (Telegram, Meta/WA, Cloudflare, storage
    backup), SOP pelanggaran, DP Register — semua terdokumentasi & beres sebelum
    **2027-01-01** (PP 33/2026 berlaku 16 Jan 2027; target lebih ketat).
    Pilot go-live Kaliwates ditargetkan sebelum 31 Des 2026.

**19. Checkout tetap dari app; mesinnya alur eCommerce native Odoo** (keputusan owner 14 Nov 2026, adendum §10) - `/api/checkout` di-rewrite: harga dibaca server-side dari pricelist siang/malam milik company order, idempotensi `client_order_ref`, konfirmasi `sale.order` (picking menunggu aktivasi stok). Portal SSR member `/namlah/keranjang` tetap beku; app tetap satu-satunya jalur beli. Kasir POS-lite dulu; **POS native (point_of_sale) dengan modifikasi tipis menyusul di Fase 3** — payment methods Tunai/QRIS/Transfer/Kartu ke jurnal, buyer = `res.partner` bawaan, below-cost warning via ekstensi kecil.

**20. Pembayaran checkout: COD/Tunai ke Kurir, Bayar di Kasir, Transfer (manual) + Xendit** (keputusan owner 14 Nov 2026) - Xendit (QRIS/e-wallet/VA/VA bank) via modul Odoo `payment_xendit` (acquirer resmi; webhook resmi Odoo); install + API key + webhook token = tindakan owner (bukan agent). QRIS via halaman Xendit = "QRIS interactive". InterActive (eradah gateway superapp lama) tidak dipakai.

**21. Stok diaktifkan bertahap** (keputusan owner 14 Nov 2026) - 6 warehouse dibuat untuk company yang belum punya (PT LKB, Jawa Timur, Kabupaten Jember, Kecamatan Kaliwates, Koloni Local Pilot, Koloni Kaliwates). Aktivasi `is_storable=True` untuk 17.523 produk terbit via `scripts/one-off/backfill_products_storable.py` — **menunggu persetujuan owner** (menyentuh seluruh katalog di DB pilot; dry-run tersedia). Pricelist siang/malam: pemilihan otomatis di awal SO berdasarkan jam buka; formula final tetap terbuka (§10).

**Masih terbuka:**
1. **PIC Provinsi/Kab/Kota** - satu akun per level (jajaran wilayah) atau satu orang
   beberapa level (mis. Jember sekaligus Kaliwates)?
2b. **Formula harga siang final** (adendum 14 Nov 2026): pricelist native tidak bisa mengekspresikan ceil bertingkat → pilih (a) satu aturan flat (markup % + ceil 500/1.000) di-set admin di backend, atau (b) tetap fungsi `price_for()` custom (merevisi §10). Menentukan pembukuan, PPN, dan label harga (UU Perlindungan Konsumen).
2. **Mekanisme onboarding 500 PIC per company branch** — bulk script CSV per branch oleh
   admin PT LKB? atau PIC Nasional dapat generate undangan (invite link + auto-create
   akun internal saat dibuka)? Implikasi: admin bottleneck vs delegasi; eskalasi hak.
3. **Siapa yang menerima selisih harga siang** (platform / koperasi / UMKM)? — menentukan
   pembukuan, PPN, dan transparansi harga kepada konsumen.

**Keputusan owner 15 Nov 2026 (sesi webapp backend & LokalMart Web live)** — adendum dari
keputusan 14 Nov 2026 (termasuk #17 "akses agent ke Odoo ditutup": sesi ini menyentuh live
Odoo atas perintah eksplisit owner untuk membangun webapp; restart server tetap tindakan owner):

22. ✓ **Web app di-hosting Odoo same-origin** — Namlah (`namlah.lokal.or.id/app/`) dan LokalMart
    (`mart.lokal.or.id`) keduanya Flutter web satu codebase `apps/namlah_app`, dua flavor
    (`main.dart` / `main_customer.dart`), disajikan Odoo (`namlah_web` / `lokalmart_web`),
    bukan hosting statis terpisah. Pembatasan akses & keamanan diatur **di Odoo**, bukan di klien.
23. ✓ **Customer/member = Portal, tidak internal** (berlaku juga di webapp) — konsisten dengan
    keputusan 6/12; operasi ORM API tetap `su=True` (uid 2); otorisasi di controller.
    Ratu = **internal** (di DB-nya sempat portal — dikoreksi 15 Nov 2026).
24. ✓ **Administrator Namlah Institute satu-satunya yang bisa akses di luar kode koloni** —
    termasuk record "global" (dimiliki root). PIC LokalMart / Admin aplikasi TIDAK lintas
    koloni; mereka ter-scope `company_ids` masing-masing (PIC Nasional semua company pilot,
    PIC Kecamatan hanya wilayah + koloni). Kebijakan ini berlaku **bersama** untuk
    LokalMart & Namlah (satu DB).
25. ✓ **Kebijakan tanpa `company_id = NULL` di scope** (10 model `x_namlah.*` + Project) —
    record tanpa kode koloni milik root Namlah Institute. Sebab: Odoo 20 tidak punya
    `ir.rule`; restriction tidak bisa dikecualikan per grup.
26. ✓ **Milestone project ikut scope project** — `project.milestone` tidak punya `company_id`;
    restriction pakai `project_id.company_id`. Semua milestone pilot saat ini Institute-owned.
27. ✓ **Akun pilot kehilangan company root** (15 Nov 2026) — `ratu.pilot`, `kurir.pilot`,
    `member.pilot`, `kasir.pilot`, `surveyor.pilot` sekarang hanya `Koloni Local Pilot`;
    aturan di-enforce `post_init` `namlah_web_backend` untuk install bersih.
28. ✓ **17.523 submission `mega_lokalkaryabakti` (company PT LKB)** — terlihat admin
    Institute + PIC Nasional; **tidak terlihat PIC Kecamatan / Ratu**. Mapping kode sumber
    untuk kurasi/marketplace — **menunggu keputusan owner** (Institute-only vs tampilkan ke
    PIC Nasional saja, atau mapping ke koloni sumber).
29. ✓ **Backup pra-kerja `namlah-pre-namlah_web_backend-20261114.dump`** (13 MB) — di samping
    `namlah.dump` 14 Nov 2026; dua backup terpisah untuk rollback opsional.
30. ✓ **`namlah_web_backend` harus di-restart di server** (15 Nov 2026; tindakan owner, bukan
    agent — selaras #17) — cache access-rights worker lama bisa memegang data lama sampai
    proses Odoo di-restart; rules aktif di DB namun penegakan penuh menunggu restart.

## 12. Risiko & mitigasi (LokalMart)

| Risiko | Mitigasi |
|---|---|
| Koloni baru lupa masuk `company_ids` PIC wilayah | Checklist §8.6 + audit mingguan |
| PIC Nasional scope salah (terlalu sempit/luas) | Register PIC + review berkala; revoke = lepas company_ids |
| Data pilot rusak saat jadi company | Dump + dry-run 2× + restore drill **sebelum** migrasi; backup tersedia (14 Nov 2026) |
| Sales historis berubah saat harga siang aktif | `x_namlah_price_kind` + `price_unit` tersimpan di baris SO/Invoice; tidak dihitung ulang |
| PIC wilayah tetap bisa tulis (salah ACL) | Read-only di `ir.model.access`; suite isolasi tenant test di CI (belum ada — wajib sebelum Fase 1 selesai) |
| **Isolasi belum teruji** (klaim ACL/restriction hanya "terpasang & terkonfigurasi", belum terbukti) | Suite isolasi 2 koloni fixture; tes negatif per endpoint; sebelum Fase 1 selesai |
| Internal punya permukaan serangan lebih luas daripada portal (`base.group_user`) | Audit ACL `base.group_user` untuk grup LokalMart (dalam Fase 1); Discuss hanya internal |
| Root dipakai transaksi | Root dilarang transaksi; sale.order & account.move = 0 (terverifikasi 14 Nov 2026); audit rutin |
| Task/milestone `company_id=NULL` tidak terbatas lingkup (3 task global) | Backfill sisa; perkenalkan konvensi: `company_id=False` = eksplisit global/read-only |
| Migrasi lintas-koloni server dan metadata campur | Satu sumber per keputusan; ADR; README dijaga; rename `x_` hanya sebelum open |
| Customer self-register bocor jadi internal | Internal hanya dibuat admin (tidak self-service); offboarding `active=False` |
| PIC/rotasi password lemah (password di-log sekali) | Rotasi segera setelah dibuat; jurnal tidak boleh menyimpan sandi (mask atau delete) |

## 13. Glosarium LokalMart

| Istilah | Arti |
|---|---|
| LokalMart | Marketplace milik PT LKB; customer-facing (app + web pembeli) |
| PT LKB | **PT Lokal Karya Bakti** — level 1 company; operator LokalMart |
| Company branch | Cabang company LokalMart; level 2–4 = nama wilayah polos |
| Koloni | Unit bisnis otonom; company `kind=koloni`, child **root** |
| PIC LokalMart | Pengawas/operator internal LokalMart; dibuat manual; satu akun per orang |
| PIC wilayah | Level 1–4; `group_lokalmart_pic_wilayah`; read-only lintas koloni |
| PIC Koloni | PIC sebuah koloni; `group_lokalmart_pic`; CRU di koloninya |
| Customer | Pembeli LokalMart; portal default; role `member` |
| Namlah Institute | Root administratif; akun admin DB; tanpa transaksi; bukan operator |
| `x_lokal_wilayah_code` | Kode wilayah (untuk Opsi B aturan pengawasan) |
| Harga siang/malam | Markup otomatis berdasarkan jam toko buka/tutup (bukan diskon) |

## 14. Referensi

- `Perencanaan-Namlah.md` (konteks Namlah, arsitektur, 90 hari, harga review §4.9)
- `Docs/RENCANA-ARSITEKTUR-NAMLAH.md` (jawaban review Claude — sumber keputusan teknis)
- `Docs/PLAN-harga-siang-malam.md` (sumber §10 — digabung ke dokumen ini)
- `Docs/LOKALMART-COMPANY-BRANCHES.md` (sumber §2–§9 — digabung ke dokumen ini)
- `Docs/NAMLAH-LOKALMART-BRIEF-UNTUK-CLAUDE.md` (brief asli)
- `Docs/PRODUCTION-CUTOVER.md`, `Docs/API-BASE-URL.md`, `Docs/REVIEW-KONDISI-WORKSPACE.md`
- `namlah-odoo-addons/NAMLAH_ODOO_ONLY_ROADMAP.md`, `NAMLAH_CUTOVER_CHECKLIST.md`
