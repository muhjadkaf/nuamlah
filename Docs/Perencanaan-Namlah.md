# Perencanaan Namlah — Status, Keputusan & Rencana 90 Hari

> **Catatan versi (26 Nov 2026):** angka versi modul di dokumen ini adalah catatan historis pada saat penulisan, **bukan sumber kebenaran**. Versi aktual: [`VERSIONS.md`](VERSIONS.md) (turunan `__manifest__.py`).

> **Addendum status teknis (28 Nov 2026 — tetap `SUPERSEDED`):** dokumen ini
> tidak berubah menjadi acuan baru. Rujukan teknis terkini ada di
> [`Spesifikasi-Namlah-Yayasan.md`](Spesifikasi-Namlah-Yayasan.md) §18,
> [`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md), dan
> [`GATE-MATRIX.md`](GATE-MATRIX.md). Ringkasnya: root adalah sumber kebenaran
> deploy; gate eLearning, template/SOP dua level, proof sebelum stage `fold`,
> dan akses record (tugas aktif / grant / **Batalkan** member / **Cabut**
> Ratu-admin) aktif di root. Catatan terbuka: angka inventory root final
> pasca-port dan smoke write per role belum diverifikasi ulang.
>
> **ADR-002 §11.1 (30 Nov 2026) menggantikan "koloni = `res.company`" dan scope
> `company_ids` di seluruh dokumen historis ini:** satu company pembukuan;
> koloni = `hr.department` + `x_namlah_koloni_code` + membership `active`;
> `company_id`/`company_ids` hanya transitional (§7.5, sunset 2026-12-31).


> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


> ⚠️ **SUPERSEDED — 15 November 2026.** Dokumen ini digantikan oleh
> **`Docs/Spesifikasi-Namlah-Yayasan.md`** (spec tunggal sisi Yayasan Namlah Institute
> + Koperasi; tidak ada company hierarchy — semuanya koloni). Isi di sini dipertahankan
> sebagai **histori status implementasi 14–15 Nov 2026** (modul, keputusan teknis,
> status produksi) dan **bukan lagi acuan** untuk entitas hukum, branding, struktur
> pohon, atau nama peran. Keputusan terkunci (termasuk arah aplikasi 16 Nov 2026)
> tercatat di spec baru §12 (Y1–Y17).

Dokumen kerja internal. Berpasangan dengan **`Perencanaan-Lokalmart.md`** (jangan dicampur).
Konteks sumber: brief review (Claude) atas produk Namlah/LokalMart, diskusi 14 Nov 2026.

> **Ringkas**: Namlah = sisi koperasi/komunitas (superapp anggota koloni: semut,
> membership, eLearning, misi, komunitas) + spec publik `namlah-protocol` (draf,
> eksperimental). LokalMart = sisi dagang (marketplace PT LKB). Satu Odoo DB, dua domain.
> Dokumen ini **hanya Namlah**.

## 0. Status implementasi (14 Nov 2026)

> **Odoo project:** `Namlah Institute — Rencana & Milestones` (id 1, company Namlah
> Institute): 60 task (38 task pilot asli + 22 task baru dari `Perencanaan-Namlah.md`).
> `LokalMart — Rencana & Milestones` (id 6, company PT Lokal Karya Bakti): 18 task.
> Seed: `scripts/one-off/seed_odoo_projects.py` (idempotent).

Dibaca bersama `Perencanaan-Lokalmart.md` §0a (sisi LokalMart).

**Sudah terpasang & terverifikasi:**
- ✅ **Monorepo satu app** (Fase 2, parsial): `namlah-mobile` dilipat ke `apps/namlah_app/`
  via `git subtree` (histori terjaga); 4 app (customer/driver/agen/umkm) diarsipkan ke
  `archive/`; `namlah_shared` kini **path dependency** di `packages/namlah_shared`
  (dari repo privat v0.4.4, tidak ada lagi git-dep/submodule); `melos.yaml` dibuat;
  CI disederhanakan tanpa secret (`.github/workflows/ci.yml`).
- ✅ Verifikasi lokal: `flutter analyze` (1 info pre-existing), `flutter test` lulus
  (namlah_app 7/7, namlah_shared 7/7).
- ✅ **Rename `x_namlah_wilayah_code` → `x_lokal_wilayah_code`** permanen (7 kolom DB
  production + seluruh kode namlah-odoo-addons; `namlah_core` 20.0.7.0.0).
- ✅ **Company tree LokalMart di production** (module `lokalmart_company`): Namlah
  Institute (root) → PT Lokal Karya Bakti → Jawa Timur → Kabupaten Jember → Kecamatan
  Kaliwates; koloni siblings di bawah root; `x_lokalmart_kind`/`x_lokalmart_level`.
- ✅ **ACLs & restriction records multi-company** terpasang (grup PIC + restriction
  `company_id` untuk 7 model `x_namlah.*`; read-only untuk PIC wilayah L2–L4).
- ✅ **3 akun PIC pilot** dibuat di production (Admin Institute / PIC Nasional CRU /
  PIC Kecamatan Kaliwates read-only); login backend + Discuss terverifikasi 200.
- ✅ **Vercel proxy dihentikan** (keputusan owner 14 Nov 2026) — semua klien langsung
  ke Odoo; default `api_client` sudah bersih dari kode; sisa: **matikan deployment
  Vercel** (owner action).
- ✅ **Modul `lokalmart_company` terupdate di production** — pricelist 21 baris (2 PT LKB
  default global + 12 per company, IDR) + template undangan PIC (`mail.template` ID,
  auto-send bulk via server action) + `res_users.x_lokalmart_pic_role` (computed,
  untuk label di undangan). Verifikasi 14 Nov 2026 10:05 WIB: `/api/odoo/health` OK,
  backend login PIC Nasional 303, `/discuss` 200.
- ✅ **Keputusan produk terkunci** (14 Nov 2026): PIC vs Customer; dua grup PIC; 3 akun
  pilot; branch pilot lengkap; customer portal default; portal SSR freeze → pensiun
  setelah pilot; aliansi/mega hanya PIC Nasional; 2FA tidak wajib dulu; company = single
  company (default); **offline-first wajib** (server mati terjadwal malam — app harus
  tetap bekerja tanpa server); **onboarding PIC wajib eLearning** (tasks di Aktivitas);
  **pricelist per company branch/koloni** (PIC branch edits sendiri, PT LKB default).

**Belum / sedang / menunggu:**
- ⏸️ **Fase E — `namlah_api` keluar dari uid 2** (`with_user` + `svc_*` per fungsi +
  mixin audit). Belum dimulai.
- ⏸️ **Merge fitur `namlah-customer`** (register tanpa password PIN/Telegram, antrean
  offline) ke `apps/namlah_app` — belum dimulai.
- ⏸️ **Rules PIC wilayah otomatis (Opsi B)** — selesai menunggu evaluasi `x_lokal_wilayah_code`
  setelah ≥2 koloni/kota atau ≥20 koloni.
- ⏸️ **OpenAPI ±25 endpoint kritis + schemathesis CI** — belum.
- ⏸️ **Suite isolasi tenant** (2 koloni fixture; CI + tes Odoo via docker compose) — belum.
- ⏸️ **Outbox WA/Telegram** (migrasi `x_namlah.event` + tabel outbox + cron SKIP LOCKED) — belum.
- ⏸️ **Harga siang/malam** — belum diimplementasi (lihat Perencanaan-Lokalmart §10).
- ⏸️ **Portal SSR freeze/pensiun** — freeze hari ini (keputusan), pensiun setelah pilot
  stabil (target minggu 12–13).
- 🔒 **`namlah-protocol`** — tetap eksperimental, tidak jadi kontrak produksi.
- 🔒 **Harga siang/malam, aliansi/mega write** — keputusan PIC Nasional; dibatasi.
- ⏳ **Perbaikan `namlah-customer` FCM?** (Fase push) — ditunda.
- ? **Perbaikan `namlah-customer` FCM?** (Fase push) � ditunda.
- ? **Akun pilot lama dinonaktifkan** � setelah cutover pilot stabil (menunggu izin
  owner).

**Keputusan owner 14 Nov 2026 (lanjutan):**
- ? **Backup lengkap (14 Nov 2026)**: `namlah.dump` (12 MB, format custom) +
  filestore 1,13 GB (59.290 file) di `<backup_dir>/`;
  restore drill ke `namlah_stage` OK (17.523 submission, 71.584 attachment, 110 modul).
  `pgdata-rusak-20261113` kosong (folders `base/log/pg_wal` tanpa konten) � tidak ada
  yang dipulihkan; salinan terarsip.
- ? **Repo privat terverifikasi** (4 repo PRIVATE, `namlah-protocol` PUBLIC by design);
  riwayat git bersih dari keystore/private key/`.env`.
- ? **Pengendali data: PT Lokal Karya Bakti** (satuan, bukan joint) � keputusan final
  untuk DPIA/consent/Play Console.
- ? **Domain produksi = lokal.or.id** (API disarankan di `api.lokal.or.id`).
- ? **DPIA dimulai** (`Docs/DPIA-ROPA-draf.md`) � butuh review penasihat hukum/DPO
  sebelum pilot go-live.
- ? **Target rekrutmen: 500 PIC per company branch** (�3.500 akun internal saat 12
  bulan) � implikasi: onboarding PIC harus massal (bulk provisioning), bukan manual;
  target pilot tetap 3 akun. Desain onboarding massal menunggu keputusan owner �
  lihat `Perencanaan-Lokalmart.md` �8 & �11.
- ?? **DPIA final + consent + privacy policy** � menunggu review penasihat hukum;
  target sebelum pilot go-live.
- ?? **Backup di luar PC + enkripsi + object storage (region ID?)** + RPO/RTO tertulis �
  belum (Fase 0 rencana).
- ?? **Domain `api.lokal.or.id` + VPS + TLS + backup harian** � belum.
- ?? **Privacy policy publik** (halaman `/privasi` di website Sarang Semut) � draf,
  menunggu review hukum.
- ?? **Android Developer Verification** (Indonesia 30 Sep 2026 � 7 toko + Play) � daftar
  sebelum test build; `namlah-v0.4.0+5` harus terdaftar di Play Console + Android
  Developer Console.
- ?? **Keputusan mekanisme onboarding 500 PIC/branch**: bulk script oleh admin PT LKB
  (CSV per branch) vs PIC Nasional dapat generate undangan � **menunggu keputusan owner**.
### 0.1 Pembaruan 15 Nov 2026 — Webapp backend Namlah (`namlah_web_backend`) + Namlah Web live (`namlah_web`)

> Periode: sesi 14–15 Nov 2026. Backup pra-kerja: `namlah-pre-namlah_web_backend-20261114.dump`
> (13 MB, format custom, `<backup_dir>/`).

**Sudah terpasang & terverifikasi (15 Nov 2026):**

- ? **Namlah Web live** (`namlah_web` 20.0.1.0.0): Flutter web Namlah (target `lib/main.dart`,
  kode sama dengan aplikasi Android) disajikan Odoo same-origin di
  `https://namlah.lokal.or.id/app/` — terpisah dari website pemasaran `/`.
  Halaman `website.page` global `is_published=True` (`website_indexed=False`); asset statis
  lewat controller `/app/<path>` `auth='public'` dengan allow-list host (`namlah.lokal.or.id`),
  anti path-traversal, cache `no-store` untuk `index.html`/`manifest.json`/`flutter_bootstrap.js`
  dan `max-age=3600` untuk sisanya, header `X-Content-Type-Options: nosniff` +
  `Referrer-Policy: strict-origin-when-cross-origin`. Bagian webapp = **frontend statis**;
  data tetap via `/api/*` same-origin (cookie sesi Portal terkirim; tanpa CORS).
- ? **Aturan tampilan & isolasi backend** (`namlah_web_backend` 20.0.1.0.0) sesuai keputusan
  owner 15 Nov 2026: **ratu hanya bisa mengatur koloninya; administrator Namlah Institute
  SATU-SATUNYA yang bisa akses di luar kode koloni**:
  - **Odoo 20 tidak punya `ir.rule`** — akses terpadu di `ir.access` (access **dengan grup** =
    permission, di-OR; access **tanpa grup** = restriction, di-AND ke semua user). Karena
    restriction tidak bisa dikecualikan per grup, kebijakan dicapai dengan:
    **global restriction `company_id in company_ids`** (meniru `project_comp_rule`, tapi
    tanpa `+ [False]`) dan **kebijakan "tidak ada `company_id = NULL` di scope"** —
    record tanpa kode koloni **dimiliki root Namlah Institute** → hanya Institute yang melihat.
  - **10 model `x_namlah.*` + `project.project`/`project.task`/`project.milestone`** dicakup:
    `company_id` kini **stored computed** (membership/submission/image/review/review_image/chat/
    comment/koloni.link/mega.pick/event) diturunkan dari kode koloni; record yang dibuat API
    (user 2, su) pun selalu terpetakan automatis. `koloni.link` ← `x_from_koloni_code`;
    `mega.catalog.pick` ← `x_source_koloni_code`; `event` → root Institute; `project.task`
    ikut `project.company_id`; `project.milestone` pakai `project_id.company_id`.
  - Backfill + `post_init` (idempotent, additive): mapping kode→company dari partner
    (`koloni_localpilot` → Koloni Local Pilot, `koloni_kaliwates` → Koloni Kaliwates,
    `mega_lokalkaryabakti` → PT LKB; alias `namlah_institute` → root Institute); `project_task`
    disinkronkan dari project; company koloni **ditambah** ke `company_ids` user ber-partner
    berkode koloni; **root Institute dicabut** dari user koloni non-`group_system`;
    anggota `namlah_security.group_namlah_ratu`/`group_namlah_admin` **dipromosikan internal**
    (`base.group_user`; `base.group_portal` dihapus, disjoint); `ratu.pilot@namlah.local`
    dipromosikan internal + grup Ratu; **ke-5 akun pilot kehilangan root** → `[Koloni Local Pilot]`.
  - Built-in multi-company restrictions Project (`project_comp_rule`, `task_comp_rule`,
    `milestone_comp_rule`) di-deactivate & digantikan versi ketat (tanpa `+ False`).
    Stage rules bawaan tidak disentuh (stages tetap dishare lintas koloni).
  - **Menu per peran** (defense in depth; restriction tetap yang utama): menu lintas-koloni
    (Koloni Link, Kurasi Mega, Kurasi Katalog, WhatsApp Log, Telegram Log) dipindah ke
    `base.group_system`; `Namlah Role Ratu`/`Namlah Role Admin` mendapat implied
    `project.group_project_user` (menu *Misi Namlah* tampil). Versi per-peran lanjutan
    (daftar putih menu) = fase berikut.
  - **Data pilot dikoreksi manual** (bukan di hook): project koloni `Ojek & Kurir Koloni
    LocalPilot` & `Onboarding Koloni` `privacy_visibility` `portal` → `employees`;
    milestones semuanya Institute-owned (Ratu tidak melihat).
  - **Verifikasi** (`namlah_web_backend/verify_namlah_web_backend.py`, 15 Nov 2026):
    ratu `[Koloni Local Pilot]`; submission ratu **0/17.523**; membership 5/5; project 2/4;
    task 3/85; milestone 0/7; `has_access('write')` membership koloninya **True**; Menu
    lintas-koloni = `Role / Administrator`; API (su) **tidak berubah**; admin Institute
    (`namlah@g.com`) melihat semuanya.
  - **17.523 submission berkode `mega_lokalkaryabakti`** (PT LKB, company 2): terlihat admin
    Institute + **PIC Nasional** (PT LKB di `company_ids`-nya); tidak terlihat PIC Kecamatan /
    Ratu koloni. Alias `namlah_institute` (data Institute) dipetakan ke root.
  - Dokumentasi lengkap: `namlah-odoo-addons/namlah_web_backend/README.md` (kebijakan,
    langkah verifikasi, keterbatasan).

**Keputusan owner 15 Nov 2026 (terkunci):**
- **Web app = satu codebase Flutter web disajikan Odoo same-origin** (bukan app terpisah yang
  di-hosting statis). Webapp Backend Namlah; pembatasan akses backend diatur di Odoo, bukan
  di klien. User web tetap dibagi kelas: **customer/member = Portal; peran internal = PIC/Ratu**;
  operasi ORM API tetap `su=True` (uid 2) — otorisasi tetap di kode controller (fase E tetap ada).
- **Administrator Namlah Institute satu-satunya yang bisa akses di luar kode koloni** (termasuk
  data "global" yang dimiliki root). Grup `namlah_security.group_namlah_admin` (Admin aplikasi)
  **bukan** lintas koloni — bila nanti diinginkan, beri dia company root.
- **Ratu = internal** (sesuai dokumen; di DB ternyata masih portal — dikoreksi di sesi ini).

**Catatan penting / pertimbangan terbuka:**
- ? **Restart Odoo diperlukan** (belum dilakukan sampai 15 Nov 2026) — cache access-rights
  di worker lama masih data lama sampai server di-restart.
- `res.partner` sengaja TIDAK disaring (master referensi; pola standar Odoo) — visibilitas
  partner antar-koloni tetap apa adanya.
- PIC LokalMart internal ikut ter-scope `company_ids` mereka (PIC Nasional semua company
  pilot; PIC Kecamatan hanya wilayah + Koloni Kaliwates) — konsisten dengan "cakupan via
  `company_ids`". Ratu/Admin Namlah juga ter-scope root/koloni masing-masing.
- Menunggu jawaban owner: (1) apakah 17.523 submission berkode mega_lokalkaryabakti boleh
  terlihat Ratu/Nasional (mapping ke koloni sumber); (2) apakah milestones Institute perlu
  tampak ke Ratu; (3) apakah kasir/kurir/surveyor juga dipromosikan internal (sekarang tetap
  portal).

## 1. TL;DR


- Backend: **Odoo 20 Community** self-hosted (instance production-lokal PC Windows +
  PostgreSQL 17 — data LokalMart nyata masuk di sini; `namlah_stage` = salinan untuk uji),
  target: VPS Linux + Docker Compose + Caddy di belakang Cloudflare (Caddy hanya TLS
  terminator — rate limiting lewat aturan Cloudflare + throttling gateway di DB, bukan
  in-memory per worker).
- Akses klien: **satu app Flutter** (`apps/namlah_app`, modul peran bertahap) via paket
  `packages/namlah_shared` (path dependency, dari repo `namlah-shared` v0.4.4 yang kini
  dikonsumsi langsung). Portal SSR dibekukan.
- Masalah utama (dari review): 112 route `auth='none'` tanpa pintu tunggal; seluruh tulis
  sebagai **uid 2** (ACL tidak berfungsi); duplikasi app selesai (arsip di `archive/`).
- Arah: satu gateway decorator untuk semua route, stop uid 2 (`with_user` + `svc_*` sempit),
  satu app modular, satu DB + record rules + **suite isolasi tenant**, freeze `/api/*`,
  OpenAPI untuk ±25 endpoint kritis, outbox tabel + cron (bukan broker).
- Status: **pilot feature-complete, bukan produksi** — data nyata pilot memang sudah masuk
  ini ("production" = instance Odoo di PC ini). Jangan buat migrasi skema lagi tanpa dump
  terverifikasi (dump 14 Nov 2026 ada; restore drill OK).

## 2. Identitas & batas Namlah ↔ LokalMart

| | **Namlah** | **LokalMart** |
|---|---|---|
| Entitas | Koperasi koloni (anggota) | PT Lokal Karya Bakti (operator marketplace) |
| Produk | Superapp Namlah (customer-facing koperasi) | Marketplace LokalMart + hierarki company branches |
| Peran | member … ratu semut (8 grup `namlah_security`) | Customer (portal) vs **PIC LokalMart** (internal) |
| Company tree | Koloni = company siblings di bawah root | PT LKB → provinsi → kab/kota → kecamatan |
| Root | **Namlah Institute** (administratif, akun admin, tanpa transaksi) — induk PT LKB & koloni | — |
| Namespace kode | `namlah_*`, `x_namlah_*` | `lokalmart_*`, `x_lokalmart_*`, field `x_lokal_wilayah_code` |

- **Semut-ID** (`SMT-...`) = identitas manusia di dunia Namlah; `x_namlah.membership`
  (koloni, role, status) adalah sumber kebenaran peran aplikasinya.
- **Gerbang eLearning** wajib per peran (Ratu/Kurir/Kasir/UMKM): 403 sampai lulus kuis
  onboarding (`website_slides`; `slide.channel.partner.member_status == 'completed'`).
- **`x_namlah.event`** = event log append-only (ULID, idempoten); baru dipakai misi
  (`misi.dibuat/diambil/selesai`); WA/Telegram belum membaca outbox.
- **`namlah-protocol`** (publik, draf v0.1, 20/20 conformance): spesifikasi "event pekerja"
  + Institute governance. ⚠️ **Eksperimental** — bukan kontrak produksi; ADR #1 (event
  sebagai source of truth) **ditolak**: Odoo state tetap otoritatif, event = audit/feed.
- **Namlah Institute** = penjaga spec Namlah + jangkar administratif company tree LokalMart.
  Bukan operator PT LKB, tidak tampil di UI/copywriting LokalMart.

## 3. Kondisi repo & produk (neraca, diperbarui 14 Nov 2026)

> Status pra-restruktur (5 app terpisah, submodule, git-dep) disimpan di riwayat git;
> bagian ini adalah kondisi sekarang.
- Repo privat `github.com/muhjadkaf/lokalmart` — restruktur 14 Nov 2026: `apps/namlah_app`
  (satu app), `packages/namlah_shared` (path dependency), 4 app di `archive/` (tidak
  dibangun), `melos.yaml`, CI bersih dari secret eksternal. Head restruktur: commit
  `95ea6d3` (monorepo) + `e573a9f` (modul `lokalmart_company`).
- **Odoo 20 Community** + 21 modul `namlah_*` + `lokalmart_company` (20.0.1.0.0) —
  production-lokal PC Windows, `<odoo_dir>`, DB `namlah`, Cloudflare Tunnel
  (`namlah.lokal.or.id`) + LAN pilot `192.168.3.6:8069`. `namlah_stage` = salinan staging.
- **112 route `/api/*`** `namlah_api` (kontrak `{ok, error?}` kompatibel gateway Next.js
  lama; semua 79 route Next.js terport; verify 43/43 skenario) + ~54 route portal
  `/namlah/*` (freeze) + website publik Sarang Semut.
- **1 app Flutter** `apps/namlah_app` (kode `namlah-mobile`, v0.4.0+5, terverifikasi
  `flutter analyze` + `flutter test` 7/7). APK `namlah-v0.4.0+5-release.apk` (draf release).
- **Fitur live (pilot)**: katalog **17.523 submission (kind koloni) + 17.531 produk** hasil
  impor 1× (Alfagift-style dump di `scripts/one-off/`, sumber & lisensi data **belum
  diaudit** — lihat §7/§9), checkout → `sale.order` Odoo, kasir POS-lite, kurir misi,
  kurasi UMKM, komunitas, eLearning gerbang, PIN via Telegram (`lokalmartbot`), WA
  notifikasi (dry-run).
- **Kualitas**: CI (analyze/test + manifest + deny-by-default); tests 7/7. Test Odoo
  hampir tidak ada → CI belum menjalankan `test-tags` (perlu instance).
- **Keamanan P0–P2** (Sprint 4 minggu) selesai: kredensial env-var, PIN rate-limit
  5×/15 menit, endpoint publik ditutup sesi, `xmlrpc/` dihapus dari tracking, protokol
  dipublikasikan. **P0 Fase sekarang**: dump + restore drill (14 Nov 2026, OK); rotasi
  PIC baru; TOTP belum.

## 4. Keputusan teknis dari review (Claude) — yang diterima

### 4.1 Pintu tunggal: `namlah_gateway`
> **Koreksi (14 Nov 2026):** review menyebut Caddy punya rate limiting native — itu
> salah; Caddy hanya TLS terminator (dan itupun tidak diperlukan sekarang: **tidak ada VPS,
> semua di PC Windows**; tunnel Cloudflare di PC cukup untuk production nyata, LAN HTTP untuk pilot).
> Rate limit = **aturan Cloudflare** di depan + **throttling di database/gateway**
> (mis. helper `ir.config_parameter` + tabel counter, atau `pg` + `SELECT ... FOR UPDATE`
> di gateway), bukan in-memory per worker.
- Odoo tetap inti + **Cloudflare di depan** (WAF + rate limit; LAN pilot: HTTP langsung).
  Satu dekorator untuk **semua** `/api/*` (dan `/v0/*` yang sudah ada `namlah_route`):
  request-id → token → scope koloni → guard peran deklaratif → validasi → audit.
  CI menolak route tanpa dekorator (perluas `check_deny_by_default.py`).
- Ekstrak service terpisah **hanya** untuk beban non-ERP (chat/realtime) bila Odoo worker
  terbukti terganggu. Inti commerce tetap di Odoo.
- **Sebelum Fase 1**: 1 orang berpengalaman Odoo mengaudit desain `device_session` +
  record rules (review menilai tanpa kode; anggaplah semua usulan hipotesis).

### 4.2 Auth: token opak + device_session (bukan JWT)
- `device_session`: token opak; access ±15 menit; refresh rotate; terikat perangkat;
  bisa dicabut. Tanpa pustaka JWT. API = token → `with_user(uid)` (satu query per request,
  cukup di skala ini). **Sesi cookie manual Odoo dihapus** dari jalur API (sumber bug
  403 massal). Portal SSR boleh tetap cookie Odoo (tapi portal akan dipensiunkan).
- PIN = kunci app lokal & konfirmasi saja. Registrasi/perangkat baru = OTP — untuk customer
  **hanya via Telegram** (keputusan owner 14 Nov 2026: tidak wajib lagi; WA/email OTP
  customer tidak dibangun dulu). **SOP pemulihan akun via PIC wajib ada** (customer tanpa
  Telegram/email tidak punya jalur lain). Sebelum mengunci final: **ukur 20 calon user
  pilot** tentang kepemilikan Telegram; kalau penetrasi rendah, buka jalur WA/email.
  **Pepper PIN pindah dari DB ke
  env/secret file** (`namlah.pin_pepper` sekarang tersimpan di DB yang sama — PIN bisa
  di-brute-force instan bila DB bocor). Andalkan rate limit + lockout + device binding.

### 4.3 Hentikan service-account (uid 2)
- Tulis = `with_user(user_asli)` bila ACL mengizinkan. Yang tidak bisa (mis. `sale.order`
  untuk member) memakai **service user sempit per fungsi** (`svc_checkout`, `svc_kurasi`,
  …) dengan ACL minimum — **bukan** satu service super, bukan per koloni.
- **Audit**: mixin menulis `x_namlah.event` dalam transaksi yang sama (actor semut-id, svc
  user, request-id) → satu audit trail terpercaya tanpa rewrite Odoo.
- Tes isolasi tenant = jaring terpenting: 2 koloni fixture; tiap endpoint dipanggil sebagai
  koloni A; hasil tidak boleh memuat data B — jadi syarat CI.

### 4.4 Eventing: tabel + cron, TANPA broker
- `x_namlah.outbox(event_id, consumer, status, attempts, next_attempt_at)` + worker
  `FOR UPDATE SKIP LOCKED`, urutan per koloni via ULID, idempotensi `(consumer, event_id)`,
  replay = re-enqueue rentang. WA/Telegram jadi konsumen outbox. Latensi detik — OK.
- **Tolak ADR #1** (event = source of truth). event = audit/feed; Odoo otoritatif.
- Backup `pg_dump -Fc` malam + **filestore** (Odoo menyimpan lampiran di luar DB;
  tanpa filestore hasil restore rusak) ke object storage (**pertimbangkan region
  Indonesia** — Cloudflare/Telegram/Meta itu pemroses LN; catat di ROPA). **RPO/RTO
  tertulis** + **latihan restore < 60 menit** (terbukti 14 Nov 2026 untuk DB) sebagai
  kontrol utama.
- **Jangan migrasi skema lagi tanpa dump terverifikasi** (dump 14 Nov 2026 tersedia &
  restore drill OK — untungnya, karena pekerjaan itu sudah terjadi; jangan diulangi tanpa
  backup).

### 4.5 Multi-tenant: satu DB + record rules
- **TOLAK multi-DB/schema-per-koloni**: sesi, upgrade, backup berlipat N; aliansi &
  Mega catalog butuh lintas-koloni. Puluhan koloni × ribuan member masih wajar satu DB.
- Record rule standar multi-company (`company_ids`) untuk semua model bisnis + `x_namlah.*`
  (kolom `company_id` terisi dari backfill 14 Nov 2026, dua tahap). Helper scope tunggal
  (`x_namlah.koloni_scope`).
- **Diterapkan 15 Nov 2026 (lihat §0.1 — sesi webapp backend):** di Odoo 20 tidak ada
  `ir.rule`; isolasi ditegakkan dengan **global restriction `ir.access`** (`company_id in
  company_ids`, ketatkan bawaan Project; built-in project restrictions dideactivate &
  diganti) pada 10 model `x_namlah.*` + `project.project`/`project.task`/`project.milestone`.
  **Tidak ada `company_id = NULL` di scope** — record tanpa kode koloni milik root Namlah
  Institute; `res.company` = scope akses tetap berlaku. `namlah_api` tetap `su=True`
  (uid 2) — isolasi hanya untuk sesi `/web`; enforcement di API tetap di kode controller.
  > **Status: historical/superseded (ADR-002 §11.1, 30 Nov 2026).** Paragraf
  > "koloni = `res.company`"/"single company per koloni" di bawah adalah
  > keputusan 14–15 Nov 2026, bukan desain aktif.
- **Koloni = `res.company` kind=koloni (anak root, BUKAN anak wilayah) — keputusan owner,
  tertulis.** Catatan desain: wilayah adalah otorisasi (bukan badan hukum), Odoo company
  membawa CoA/jurnal/switcher — jadi sadari bahwa skema ini memaksa setiap koloni punya
  pembukuan sendiri; kaji ulang bersama akuntan/hukum sebelum ada transaksi nyata.
  Alternatif yang lebih ringan: koloni hanya `res.partner` + rule `child_of` di atas
  `x_lokal_wilayah_code` — belum dipilih, dicatat untuk evaluasi bila skema company tidak
  jalan. Satu sumber kebenaran per hal: **`res.company` = scope akses**; `koloni_code`
  (`x_lokal_wilayah_code`) = kunci relasi; `x_namlah.membership` = peran per koloni.
  Single company per koloni (bukan multi-company produk-visible) — standar.

### 4.6 Kontrak API: freeze + strangler
- Freeze `/api/*` (bugfix only). **OpenAPI ±25 endpoint kritis** (auth, checkout, kasir,
  misi, role) di `api/openapi.yaml`; contract test CI (schemathesis vs **docker compose
  lokal**, bukan staging publik); codegen Dart opsional; header `min_supported_version`;
  log pemakaian per versi app; matikan route lama saat pemakaian nol. Rename `/v0`→`/v1`
  nanti saja. `namlah-protocol` spec **tetap eksperimental**, bukan kontrak produksi.

### 4.7 Klien: monorepo melos, SATU app
- Satu repo (`namlah-app` modul peran) + `namlah_shared` jadi **path dependency** di
  `packages/`; **hapus submodule `namlah-mobile` & git-deps privat** (histori via `git
  subtree`); versioning = API `/v1` + min app version, bukan shared.
- **Arsipkan** customer/driver/agen/umkm (5 app = 5 review Play Store = pemborosan untuk
  satu koloni). **Gabungkan dulu** fitur terbaik `namlah-customer` (register tanpa password
  + PIN/Telegram, antrean pesanan offline) ke basis `namlah-mobile`. Satu rilis menyentuh
  semua peran → staged rollout 20→50→100% + feature flag. Flavors (Konsumen/Staf) hanya
  bila listing menuntut.

### 4.8 Offline-first kurir & kasir
- **Drift/SQLite** di klien; outbox lokal berisi command: `client_id` (ULID), jenis,
  payload, `depends_on`, status, attempts. `client_id` = kunci idempotensi yang sudah ada
  (`client_order_ref` / `kunci_idempoten`). FIFO per agregat + backoff; picu: koneksi
  balik, foreground, WorkManager periodik. Konflik = **409 + alasan** (mis. "misi sudah
  diambil"), tanpa CRDT. Prioritas status > order > foto; batas ±200 item; **foto multipart
  terpisah setelah command** (bukan base64 di JSON). Kasir offline = snapshot katalog
  terversi (`price_version`/ETag di baris order); server menandai ketidakcocokan harga.

### 4.9 Harga siang/malam → lihat Perencanaan-Lokalmart.md §10
Update 14 Nov 2026: arah berubah → **pricelist native + pemilihan otomatis di AWAL SO** (bukan fungsi murni `price_for` sebagai satu-satunya jalur). `x_namlah_price_kind` tersimpan di baris SO & Invoice; pricelist siang/malam ter-seed (kosong; formula final menunggu owner); `/api/checkout` (`namlah_api` 20.0.7.0.0) memakai aturan jam buka server-side (semantik `/api/store/status`). Ceil bertingkat tidak ekspresibel di pricelist native → putusan formula menunggu owner.
Jangan cron menulis ulang item pricelist. Fungsi murni `price_for(product, kind, at)` (bila tetap dipakai) hanya di saat baris order dibuat; simpan `x_namlah_price_kind` di baris.

### 4.10 Portal SSR: freeze, lalu pensiunkan
- Transaksi (checkout/kasir/UMKM/kurir) hanya via app. Ratu & admin sudah internal →
  pakai backend Odoo + `namlah_theme`, bukan `/namlah/ratu`. Website publik (katalog SEO,
  kursus, forum) dipertahankan. Portal `/namlah/*` (±54 route) dibekukan sekarang dan
  **dipensiunkan beberapa minggu setelah go-live** — bukan di tengah 14 hari monitoring.
- **Vercel proxy `namlah-lokalmart.vercel.app` dihentikan 14 Nov 2026** (keputusan owner);
  semua klien langsung ke Odoo (`namlah.lokal.or.id` / LAN pilot) — lihat
  `Docs/API-BASE-URL.md`. Portal SSR ≠ Vercel; portal adalah halaman Odoo — dibekukan
  sekarang, pensiun setelah pilot stabil.
- **Domain permanen** (catat sebelum build closed testing): **`api.lokal.or.id`** untuk
  API; `lokal.or.id` untuk website publik (keputusan owner 14 Nov 2026).
  agar APK test tidak perlu di-rebuild.
- **Android Developer Verification**: Indonesia termasuk fase awal (30 Sep 2026, 7 toko +
  Google Play); apps Play wajib terdaftar; APK sideload belum terblokir tapi harus
  register di Android Developer Console (verifikasi identitas) — lakukan sebelum closed
  testing / distribusi APK.

### 4.11 Backup & DR (yang TIDAK bisa ditawar)
- VPS Linux + **backup terenkripsi terjadwal** (`pg_dump -Fc` malam + WAL via wal-g/restic +
  **filestore**) ke object storage (region ID bila memungkinkan; catat R2/B2/Cloudflare
  sebagai pemroses di ROPA) + **restore drill < 60 menit** (DB terbukti 14 Nov; filestore
  tersalin penuh 1,13 GB). PC Windows production-lokal tetap posisi transisi sampai
  VPS siap; jangan diparalelkan selamanya.

## 5. Rencana 90 hari (1 developer penuh)

> Buffer 30–40% disarankan untuk semua estimasi per fase. Bila molor, potong lebih dulu:
> OpenAPI & contract tests → formalitas spec `namlah-protocol` → fitur baru (portal
> tambahan) → Sentry (tetap nice-to-have). Yang TIDAK dipotong: backup, isolasi, auth,
> cutover reversible.

**Fase 0 — Tutup lubang & dasar (minggu 1–2)**
- ✅ **Backup lengkap DB + filestore (14 Nov 2026)** — restore drill ke `namlah_stage`
  tercatat (17.523 submission, 71.584 attachment, 110 modul). Akan ditingkatkan ke WAL +
  object storage terenkripsi + drill terjadwal.
- **TIDAK ADA VPS (keputusan owner 14 Nov 2026)** — semua di PC Windows saat ini;
  server mati terjadwal malam → **aplikasi WAJIB bekerja tanpa server** (offline-first
  wajib; customer/kurir/kasir/UMKM menyimpan outbox lokal, sync saat server hidup);
  backup tetap harian ke disk terpisah. VPS = keputusan tertulis terpisah, tidak sekarang.
- Rotasi semua kredensial pilot; audit riwayat git (`server.key.org` self-signed test
  cert masih di history pra-d683780 — rotasi/opsional rewrite, bukan wajib; keystore
  tidak ada di riwayat; `.env` bersih; repo privat terverifikasi).
- `namlah_gateway`: dekorator universal + perluas CI deny-by-default ke `/api/*`.
- Satu sumber base URL (env/`--dart-define`); hapus default Vercel; update CF/Tunnel.
- **DPIA + consent + ROPA** — pindahkan dari Fase 3 ke **sebelum pilot go-live**
  (target: semua legal siap **1 Januari 2027**, lebih ketat dari PP 33/2026 yang
  berlaku 16 Jan 2027). Draf `Docs/DPIA-ROPA-draf.md` (kerangka — butuh review
  penasihat hukum/DPO).
  Fase 0–1; pengendali data diputuskan **minggu pertama** (sudah: PT LKB); SOP pemulihan
  akun PIC; rencana pemberitahuan pelanggaran tertulis.
- **Verifikasi Google Play Console + Android Developer Console** (package registration
  wajib Indonesia sejak 30 Sep 2026) — **sebelum 31 Des 2026** (sudah: setelah keputusan
  entitas hukum; sekarang: PT LKB final — langsung daftar).
- *Exit*: 0 kredensial di repo; backup + drill tercatat; DPIA ditandatangani;
  akun Play/Developer Console terdaftar; CI deny-by-default penuh hijau;
  legal readiness checklist **diselesaikan sebelum 1 Januari 2027**.

**Fase 1 — Auth & isolasi (minggu 3–4)**
- Pra-kerja: 1 Odoo-berpengalaman mengaudit `device_session` + record rules.
- `device_session` (token opak 15 mnt + refresh rotate + revoke); sesi cookie manual
  dihapus dari API; portal tetap cookie; pepper PIN ke env/secret; lockout akun.
- Stop uid 2 untuk 10 endpoint tulis teratas (checkout, kasir, misi, role, kurasi);
  `svc_*` sempit; mixin audit `x_namlah.event` (+ request-id).
- Record rules multi-company + helper scope; **suite isolasi tenant** hijau (2 koloni fixture;
  endpoint dipanggil sebagai koloni A → hasil tidak boleh memuat data koloni B).
- Tes Odoo di CI (docker compose + `odoo -i namlah_* --test-enable --stop-after-init`).
- *Exit*: suite isolasi hijau; 0 route tulis uid 2; tes Odoo di CI.
- *Bila molor >30%*: potong OpenAPI & schemathesis (tahan Fase 2).

**Fase 2 — Konsolidasi (minggu 5–8)** — *sudah dimulai lebih awal (monorepo jadi 14 Nov 2026)*
- Melos monorepo → `apps/` (satu app peran-modular), `packages/namlah_shared` path dep;
  lipat `namlah-mobile`; arsipkan 4 app; gabungkan register PIN/Telegram + antrean offline.
- **Satu antrean offline** (drift/SQLite) — **WAJIB** (bukan nice-to-have): server mati
  terjadwal malam, `apps/namlah_app` harus tetap berfungsi penuh (katalog cache, keranjang,
  antrean order/command, sync saat server kembali). FIFO per agregat, prioritas
  status > order > foto, conflict=409, `client_id` ULID, limit ±200, ETag price snapshot.
- Outbox WA/Telegram (migrasi `x_namlah.event` + tabel outbox + cron SKIP LOCKED).
- **Onboarding PIC**: setiap PIC baru (internal) **wajib** menyelesaikan kursus onboarding
  (implementasi eLearning sebagai task di menu Aktivitas — tanpa keluar dari app); tugas
  internal terkunci sampai lulus kursus onboarding. Berlaku semua peran — onboarding PIC
  adalah satu flow yang sama, bukan per peran terpisah.
- OpenAPI ±25 + schemathesis CI; Sentry; **mulai closed testing minggu 6–7** (≥12 tester ×
  14 hari; Play Console + Android Developer Console terdaftar).
- *Exit*: 1 app signed; closed testing berjalan; outbox live; offline-first berfungsi di
  mode server mati.

**Fase 3 — Pilot Kaliwates & cutover (minggu 9–13)** — **TARGET: semua legal beres 31 Des 2026**
- Pilot nyata Kaliwates; uji beban (termasuk simulasi server mati); runbook + insiden.
- **DPIA FINAL + consent + ROPA + privacy policy FINAL** — **SELESAI sebelum data member
  nyata masuk** (PP 33/2026 berlaku 16 Jan 2027; UU PDP 27/2022 mengikat sejak 17 Okt 2024).
  Semua dokumen hukum harus final & terdokumentasi sebelum **2027-01-01**.
- Dry-run cutover; **go/no-go = kualitas, bukan hanya gerbang**, mis:
  - suite isolasi tenant: 0 gagal;
  - crash-free sessions ≥99% (14 hari pilot);
  - selisih kas kasir = 0 selama 14 hari pilot;
  - restore < 60 menit tercatat (bukan hanya dekrit);
  - 0 P0 terbuka; closed testing selesai;
  - **semua item checklist legal ready** (DPIA, DPA, ROPA, policy, retensi, SOP pelanggaran, DP Register) — **SEBELUM pilot members nyata mendaftar**.
- *Exit*: go-live pilot; 14 hari monitoring hijau; pensiun portal SSR dijadwalkan +4–8 minggu.

**Legal readiness checklist — target semua ✅ sebelum 1 Januari 2027**
- [ ] DPIA final (ditandatangani penasihat hukum/DPO + PT LKB)
- [ ] Consent + persetujuan (wording unambiguous)
- [ ] Privacy Policy publik (`/privasi` di website Sarang Semut)
- [ ] ROPA final (PT LKB sebagai pengendali data tunggal)
- [ ] DPA dengan pemroses: Telegram, WhatsApp (Meta), Cloudflare, storage backup (R2/B2)
- [ ] SOP notifikasi pelanggaran (1 jam deteksi → 3×24 jam notifikasi)
- [ ] Retensi data + hapus data (SOP + otomatisasi jika mungkin)
- [ ] DP Register (jika PPDP diwajibkan — skala belum besar, tapi siap)
- [ ] Nomor kontak data protection officer / help email
- [ ] Audit access log (implementasi `x_namlah.event` lebih dulu dari planner audit-logging lalu penuh)
- **Belum dikerjakan**: FastAPI/NestJS terpisah, multi-DB, broker, JWT asimetris, dynamic
  feature modules, federasi/Institute, payment gateway, background geolocation, fitur baru
  portal SSR, FCM (opsional setelah pilot), event-as-source-of-truth, migrasi
  `x_namlah_*`→`x_lokalmart_*` (cosmetic, tidak mendesak).

## 6. Risiko & mitigasi

| Risiko | Mitigasi |
|---|---|
| VPS mati / restore gagal | Backup R2/B2 + restore drill; healthcheck + auto-restart |
| Kebocoran lintas koloni | Stop uid 2 + record rules + suite isolasi tenant + review per endpoint |
| Migrasi data pilot rusak | Dry-run 2× + row count/checksum; pilot beku selama Fase A; dump dulu |
| Protokol/spec jadi publik prematur | `namlah-protocol` ditandai eksperimental; tidak jadi kontrak produksi |
| Portal SSR dipaksa terus jalan | Freeze + pensiun bertahap; app jadi satu-satunya jalur transaksi |
| Identitas & entitas hukum salah | Putuskan PT LKB vs koperasi SEBELUM daftar Play Console (akun developer mengikat) |
| Single point of failure: pengembang tunggal | Dokumentasi kuat + `scripts/one-off` + runbook + latihan restore; pertimbangkan co-admin / akses darurat (break-glass) tertulis |
| Salah mengira repo sudah public/leak | Repo private terverifikasi 14 Nov 2026 (semua 4 repo; `namlah-protocol` publik by design) |
| Satu app merusak semua peran | Staged rollout 20→50→100% + feature flag |
| Dokumen drift lagi | Satu sumber per keputusan (ADR checklist di PR); README index dijaga |

## 7. Keputusan owner yang terbuka (Namlah)

1. ~~Entitas hukum pengendali data~~ → **keputusan (14 Nov 2026): PT LKB sebagai
   pengendali data tunggal** — DPIA/consent/Play Console/Developer Console di bawah PT LKB.
2. Koloni = **single company** (keputusan 14 Nov; **superseded** oleh ADR-002 §11.1,
   30 Nov 2026: koloni = `hr.department` + kode koloni + membership `active`, satu
   company pembukuan) — dokumentasikan di MoU/MoA bila ada; akuntan koloni review
   sebelum transaksi nyata.
3. Satu app vs dua flavor (Konsumen/Staf) — default: satu app, staged rollout.
4. Domain utama: **lokal.or.id** (keputusan owner 14 Nov 2026) + pilihan VPS (region,
   spek, budget); API disarankan `api.lokal.or.id`; website publik `lokal.or.id` —
   tentukan sebelum test build.
5. ~~Pensiun portal SSR~~ → **keputusan (14 Nov 2026)**: freeze sekarang; pensiun beberapa
   minggu setelah go-live (bukan di tengah 14 hari monitoring) — lihat
   `Perencanaan-Lokalmart.md` keputusan 18.
6. ~~Kanal OTP primer~~ → **keputusan (14 Nov 2026)**: customer = Telegram saja; 2FA tidak
   wajib untuk siapa pun dulu; SOP pemulihan akun via PIC wajib; **ukur 20 calon user
   pilot** sebelum mengunci Telegram-only — lihat `Perencanaan-Lokalmart.md` keputusan 16 & 19.
7. Go/no-go cutover **kriteria kualitas** (Fase 3): suite isolasi 0 gagal, crash-free ≥99%,
   selisih kas 0 selama 14 hari, restore tercatat; approved tertulis.
8. Nasib `namlah_violin_elearning` (arsip atau tetap dipakai).
9. ~~Lipat histori `namlah-mobile`~~ → **selesai (14 Nov 2026), pakai subtree** (histori
   terjaga); squash dibatalkan.
10. Kapan `namlah-protocol` ditutup sementara vs dibiarkan publik eksperimental.
11. Awalan penamaan field LokalMart: `x_lokal_` (bukan `x_lokalmart_`/`x_lokalmart_*`),
    supaya tidak bertambah varian — selanjutnya semua field baru mengikuti pola ini.

## 8. Gap operasional & fakta penting dari review (terverifikasi 14 Nov 2026)

- **Repo & histori**: semua 4 repo PRIVATE (lokalmart, namlah-mobile, namlah-shared;
  `namlah-protocol` publik by design). Riwayat bersih dari keystore/private key/`.env`;
  `server.key.org` (self-signed test cert) masih di history — rotasi diatasi lewat
  rotate secrets; rewrite opsional.
- **Backup IRL**: dump terenkripsi host + filestore 1,13 GB tersimpan (14 Nov 2026);
  restore drill OK (17.523 submission, 71.584 attachment).
- **PP 33/2026**: berlaku **16 Januari 2027** (6 bulan sejak 16 Jul 2026; 225 pasal;
  Pasal 225). DPIA/consent/ROPA/prosedur pelanggaran dipindah ke Fase 0–1.
- **Host drift** — **selesai (14 Nov 2026)**: Vercel proxy dihentikan; semua klien → Odoo.
- **Bug historis berulang**: sesi cookie manual → 403 massal; session in-place mutation →
  keranjang portal tidak tersimpan (harus deep-copy). Keduanya hilang dengan desain baru
  (§4.2, portal pensiun).
- Import katalog **17.523 submission, 17.531 products** (Alfagift-style dump) vs klaim
  lama "700+" — angka lama salah; sumber & lisensi
  data **belum diaudit** (periksa di `scripts/one-off/import_plan.json` & import_report.json).
- Cutover masih diblokir keputusan owner — daftar blocker: domain, VPS, TLS, backup luar
  PC, SMTP, monitoring (lihat `PRODUCTION-CUTOVER.md`).

## 9. Glosarium

| Istilah | Arti |
|---|---|
| Semut / Semut-ID | Anggota & identitasnya (`SMT-...`); satu orang bisa banyak peran per koloni |
| Koloni | Komunitas koperasi (unit); di DB jadi company sibling di bawah root (lihat LokalMart) |
| Ratu Semut | Peran pengawas koperasi (role `ratu`); di Konteks LokalMart diganti **PIC LokalMart** |
| Membership | `x_namlah.membership` — sumber peran per koloni (pending/active/rejected/blocked) |
| Gerbang eLearning | Wajib lulus kursus peran sebelum fitur peran terbuka (403) |
| Outbox | Tabel consumer-side `x_namlah.outbox` yang dibaca worker notifikasi |
| Mega catalog / Aliansi | Kurasi lintas-koloni; dua arah, bisa dicabut |
| IMC (Institute) | Penjaga `namlah-protocol` + root administratif company tree (bukan operator) |

## 10. Referensi

- **Akses agent ditutup (14 Nov 2026)**: agent tidak lagi membaca `odoo.conf`,
  menjalankan `psql`/`odoo shell`, atau me-restart service NamlahOdoo. Semua perubahan
  Odoo setelah 14 Nov 2026 dilakukan owner (manual) atau lewat repo + dokumentasi.
  Domain final: **lokal.or.id**. Password sementara PIC tetap di `odoo.log` (keputusan
  owner; dibiarkan sampai pilot stabil). Vercel shutdown = action owner.
- **Adendum 15 Nov 2026 (sesi webapp backend, perintah eksplisit owner)**: owner memerintahkan
  pembangunan webapp backend; agent menyentuh live Odoo (backup `namlah-pre-namlah_web_backend-
  20261114.dump`, install `namlah_web_backend`, backfill SQL, `post_init`, promote ratu.pilot
  internal, cabut root pilot). Keputusan terkunci baru (22-30) dicatat di
  `Perencanaan-Lokalmart.md` §11 (bagian "Keputusan owner 15 Nov 2026"). **Restart server
  Odoo = action owner** — belum dilakukan sampai 15 Nov 2026; cache access-rights worker lama
  bisa basi.


- `Docs/Perencanaan-Lokalmart.md` (sisi LokalMart — wajib baca bila menyentuh company/PIC)
- `namlah-odoo-addons/NAMLAH_ODOO_ONLY_ROADMAP.md`, `NAMLAH_CUTOVER_CHECKLIST.md`
- `Docs/API-BASE-URL.md`, `Docs/PRODUCTION-CUTOVER.md`, `Docs/REVIEW-KONDISI-WORKSPACE.md`
- Spec publik: `github.com/muhjadkaf/namlah-protocol` (eksperimental)

## Lampiran A — Inventori lengkap (**arsip — kondisi 13 Nov 2026**, dipertahankan untuk riwayat)

> ⚠️ **Status 14 Nov 2026**: semua 5 app sudah dikonsolidasi ke `apps/namlah_app/`;
> `namlah_shared` sekarang di `packages/namlah_shared` (path dependency); `namlah-mobile`
> dilipat via subtree (histori terjaga); 4 app lain di `archive/`; CI bersih dari secret.
> Lihat §3 untuk kondisi sekarang. Referensi di bawah hanya sebagai catatan review.

**Repo & aset (saat review, 13 Nov 2026)**
```
REPO ROOT (github.com/muhjadkaf/lokalmart, privat)
├── namlah-odoo-addons/     21 modul Odoo 20 'namlah_*' (~161 file .py)
├── namlah-mobile/          SUBMODULE → muhjadkaf/namlah-mobile (APK utama, v0.4.0+5)
├── namlah-customer/        Flutter "LokalMart" customer/apex v0.2.0+2
├── namlah-driver/          Flutter kurir v0.1.0+1
├── namlah-agen/            Flutter kasir/POS v0.1.0+1
├── namlah-umkm/            Flutter UMKM v0.1.0+1
├── packages/namlah_shared/ stub; isi → repo privat muhjadkaf/namlah-shared (v0.4.4)
├── odoo-quotation-lokalmart/  Template PDF quotation Odoo 18 SaaS (produk terpisah)
├── Template-Quotation-Lokalmart/  data produk template quotation
├── scripts/one-off/        Arsip skrip impor/backfill 1x (bukan runtime)
├── Docs/                   Dokumentasi
└── .github/workflows/ci.yml

REPO TERPISAH
├── muhjadkaf/namlah-shared    (privat) — paket Dart API client semua endpoint
├── muhjadkaf/namlah-mobile    (privat) — APK utama (submodule)
└── muhjadkaf/namlah-protocol  (PUBLIK) — draf spec v0.1 (iterator eksperimental)
```

**Model data** — field scope koloni + aktor disuntikkan ke `res.partner`, `res.users`,
`res.company`, `project.project/task/task.type/milestone`, `sale.order`, `account.move`.
Model custom `x_namlah.*`: `membership`, `product.submission`, `product.image`,
`product.review`, `product.review.image`, `chat.message`, `article.comment`,
`koloni.link`, `mega.catalog.pick`, `event` (append-only), `whatsapp.message`.
Status tersebar di: stage Kanban `project.task`, `x_namlah_proof_status`,
`x_namlah.product.submission.x_status`, `x_namlah.membership.x_status`,
`slide.channel.partner.member_status`; `x_namlah.event` belum otoritatif.

**API surface** — ±112 route `/api/*` (`auth`, `driver/jobs`, `tasks`, `cashier/orders`,
`checkout`, `catalog`, `umkm`, `kurasi`, `koloni`, `partners`, `dashboard`, `social`,
`forum`, `photo-tasks`, `recovery`, `store`, `roles`, `semut/register`, `odoo/*`), ~54
route portal `/namlah/*` (auth='user'), `/v0/*` deny-by-default (contoh `/v0/status`).
Kontrak JSON `{ok, error?}` kompatibel gateway Next.js lama (79 route, diverifikasi 43/43).

**Alur bisnis utama**
1. Beli: app → katalog (hanya `published` + `x_sell_on_lokalmart`) → keranjang → checkout
   → `sale.order` (`client_order_ref` idempoten; mesin = alur eCommerce native Odoo —
   harga server-side dari pricelist siang/malam company order; `action_confirm`)
   → struk + WA. COD/transfer atau Xendit (QRIS/e-wallet/VA).
2. Terbitkan produk: UMKM submit → `pending` + task kurasi di project
   `Kurasi Katalog — <koloni>` → Ratu approve → `product.product` → `published`.
3. Misi kurir: `driver_waiting` → `accept` (guard 409) → `enroute` → `complete`
   (proof required). Gerbang: lulus *Onboarding Wajib Kurir & Angkutan*.
4. Kasir POS-lite → `sale.order` idempoten → struk print + WA.
5. Registrasi customer: self-register → portal user + Semut-ID + membership pending →
   PIN 6 digit via Telegram → join koloni (GPS detect kota).
6. Peran: ajukan (`/api/roles/apply`) → auto-enroll kursus → lulus → approve → membership
   active → fitur peran terbuka (403 di portal & API).
7. Event: `x_namlah.event` (misi dibuat/diambil/selesai); WA/Telegram belum konsumsi outbox.

**Keputusan arsitektur (draf Institute, dari spec)** — event append-only = kebenaran
(**ditolak** untuk kode saat ini); Odoo = penyimpan & antarmuka, bukan protokol;
outbox transaksional + adapter; token pendek + kunci perangkat; satu app Flutter;
siap federasi tapi tidak federasi v0; akun layanan sempit.

## Lampiran B — Putusan per kritikan (detail, sumber: jawaban review Claude, **arsip**)

> ⚠️ Nilai "TERIMA" di bawah adalah penilaian BEBAS pada 14 Nov 2026 — beberapa usulan
> telah dibantah/ditolak/dikoreksi di sesi-sesi selanjutnya (mis. Caddy rate limiting,
> PDP timeline, kandidat harga siang/malam). Buku keputusan yang berlaku = badan dokumen ini.

| # | Kritik | Putusan (saat itu) |
|---|---|---|
| 1 | Odoo inti + Caddy/Cloudflare + gateway decorator di semua route, CI deny-by-default | TERIMA — perluas `namlah_route` ke /api/*; edge hanya TLS/rate-limit/body-size |
| 2 | Satu app Flutter, melos monorepo, arsipkan 4 app | TERIMA + gabung dulu fitur `namlah-customer` (register PIN/Telegram + antrean offline) |
| 3 | Token opak + device_session; tanpa JWT; PIN lokal; pepper ke secret | TERIMA — OTP primer **Telegram** (WA opsional); sesi cookie API dihapus |
| 4 | Outbox tabel + cron SKIP LOCKED; idempotensi (consumer, event_id) | TERIMA — tolak event sebagai source of truth; trigger/hash chain jadi P2 opsional |
| 5 | Satu DB + record rules + tes isolasi tenant | TERIMA — multi-DB/schema-per-koloni ditolak |
| 6 | Freeze /api/*, OpenAPI ±25 kritis, contract test CI | TERIMA — schemathesis vs docker compose lokal, bukan staging |
| 7 | Freeze portal SSR, pensiunkan bertahap | TERIMA — website publik dipertahankan; ratu/admin di backend |
| 8 | Stop uid 2; with_user; svc_* sempit; mixin audit event | TERIMA — urutan 10 endpoint tulis teratas |
| 9 | Offline: SQLite/drift, command outbox, 409 conflict, limit ±200 | TERIMA — foto multipart; price_version kasir |
| 10 | Harga siang/malam: fungsi murni, bukan cron rewrite | TERIMA dengan koreksi — pricelist formula tidak bisa ceil bertingkat; lihat Lokalmart §10 |
| 11 | Satu brand: LokalMart (member), Namlah (platform/staf), Sarang Semut = tagline | TERIMA — entitas hukum putuskan (PT LKB vs koperasi) |
| 12 | Melos monorepo, path-dep shared, hapus submodule/git-dep | TERIMA — histori via subtree; CI: Odoo docker + isolasi tenant + AAB signed saat tag |
| 13 | 90 hari, tutup lubang dulu | TERIMA + koreksi PDP: berlaku sejak 17 Okt 2024; VPS Linux, bukan PC Windows |
| 14 | Risiko mahal (protokol dini, uid 2, Windows, koloni=company) | TERIMA — + tolak mempertahankan portal "karena sudah jadi" |
