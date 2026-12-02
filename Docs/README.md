# Docs — Lokalmart / Namlah

Indeks dokumentasi repo. Untuk status operasional backend, lihat juga
`namlah-odoo-addons/NAMLAH_ODOO_ONLY_ROADMAP.md` dan
`namlah-odoo-addons/NAMLAH_CUTOVER_CHECKLIST.md`.

## Catatan struktur (baca dulu) — diperbarui 26 Nov 2026

> ⚠️ **SUPERSEDED — 26 Nov 2026.** Narasi lama yang sebelumnya ada di bagian ini
> (kini diganti di bawah) menyebut `namlah_shared` sebagai git dependency repo privat,
> `namlah-mobile/` sebagai submodule, `git clone --recurse-submodules`, dan
> kebutuhan PAT/secret CI untuk repo privat. **Semua klaim itu sudah tidak
> berlaku.** Pengganti: `../README.md` (struktur konsolidasi 14 Nov 2026),
> `Spesifikasi-Namlah-Yayasan.md` (keputusan produk/entitas), dan
> `DEPLOY-LINUX-SELFHOST.md` (setup lingkungan). Tidak ada token yang perlu
> disiapkan untuk clone/checkout monorepo ini.

Struktur aktif: `apps/namlah_app/` adalah satu-satunya app Flutter aktif (dua
flavor: Namlah & LokalMart); `packages/namlah_shared/` adalah **path dependency**
lokal; `archive/` berisi app lama yang dikonsolidasi; backend ada di
`../namlah-odoo-addons/`. **Clone cukup `git clone` biasa — tanpa
`--recurse-submodules`.**

> **Riwayat (28 Nov 2026):** direktori `namlah-work/` sudah **dihapus dari repo**
> pada commit `24f3c7a`. Penyebutan path itu di dokumen lain adalah **riwayat**
> (mirror lama), bukan path aktif dan bukan sumber kebenaran. Sumber kebenaran
> sekarang: `namlah-odoo-addons/`, `apps/`, `packages/`, `Docs/`, `scripts/`,
> `deploy/`.

| File | Isi |
|------|-----|
| **`ARSITEKTUR-NAMLAH-PROJECT.md`** | Arsitektur & konsolidasi modifikasi **Project Odoo** oleh Namlah: inventarisasi 6 addon yang menyentuh `project.*`, prinsip pemilik tunggal `namlah_project`, kontrak Service API + event/hook, diagram Mermaid, dan rencana migrasi Fase 0–4. **Fase 0–4 selesai dan terverifikasi di DB (25 Nov 2026): schema/view/record rule Project dimiliki `namlah_project`, CI guard kepemilikan aktif — baca sebelum mengubah modul Project.** |
| **`ADR-001-pemilik-modul-project.md`** | Keputusan desain: `namlah_project` sebagai pemilik tunggal domain Project — konteks, alternatif, konsekuensi, dan checklist ratifikasi (status **Accepted**, 22 Nov 2026). |
| **`ADR-003-namlah-webapp-theater-editor-console.md`** | Keputusan arah Theater Editor Console untuk Namlah webapp: editor 3D web-first (Three.js), host/orchestrator di Flutter, Scene Config versioned draft/publish, reuse `lokal_scent_theater` + `bottle-editor` (status **Proposed**, 2026-12-01). |
| **`ADR-004-theater-product-search-picker.md`** | Keputusan Product Search Picker untuk binding Theater Editor: bridge postMessage host Flutter <-> editor web, pencarian produk Odoo via `search_read` Flutter-side, fallback input manual ID. Audit 2026-12-01: MVP picker terimplementasi di codebase; status ADR **Proposed** (belum ditutup, ada gap test/E2E/filter/total). |
| **`ADR-005-komunitas-scope-koloni-pusat.md`** | Keputusan scope Komunitas: gate membership aktif, scope koloni+aliansi approved untuk non-pusat, dan bypass lintas koloni untuk `base.group_system` / membership aktif `namlah_institute`. Status **Accepted** (2026-12-02). |
| **`ADR-006-beranda-adaptif-per-peran.md`** | Perencanaan beranda adaptif per peran: `RoleHomeProfile` per `roleCode` aktif, tema runtime seluruh aplikasi, layout/menu/quick actions khusus per peran, fallback aman, dan rollout bertahap; **Admin/Ratu tetap baseline default saat ini**. Status **Proposed**, belum diimplementasikan (2026-12-02). |
| **`PERENCANAAN-NAMLAH-WEBAPP-THEATER-EDITOR-2026-12-01.md`** | Rencana implementasi Theater Editor Console: baseline, arsitektur, SceneConfig v1 draft, fase MVP, kebutuhan backend/Odoo, risiko, dan pertanyaan keputusan owner. |
| **`Spesifikasi-Namlah-Yayasan.md`** | **★ SUMBER KEBENARAN (15 Nov 2026)** — Spec & rancangan Namlah dari sudut pandang **Yayasan Namlah Institute** + **Koperasi** (badan usaha milik/dibina yayasan; bukan PT): struktur hukum & tata kelola, HAKI, pohon entitas Odoo **tanpa company hierarchy — semuanya koloni**, rename "company"→"koloni", akun/peran (PIC Koperasi + PIC Koloni), harga siang/malam entitas baru, migrasi M0–M3 (PT→Koperasi), legal readiness checklist (target 1 Jan 2027), keputusan terkunci Y1–Y17 (termasuk arah aplikasi 16 Nov 2026: Namlah app tunggal dulu, LokalMart app menyusul, LokalMart Web tetap hidup). Menggantikan 3 dokumen di bawah |
| `Perencanaan-Namlah.md` | ⚠️ **SUPERSEDED** — dipertahankan sebagai histori status 14–15 Nov 2026 (modul, webapp backend, restriksi Odoo). Baca spec baru untuk entitas & keputusan legal |
| `Perencanaan-Lokalmart.md` | ⚠️ **SUPERSEDED** — dipertahankan sebagai histori status 14–15 Nov 2026 (company tree PT, `lokalmart_company`, harga siang/malam). Baca spec baru untuk pohon entitas & migrasi |
| `Ide-Namlah-Pengembangan.md` | ⚠️ **SUPERSEDED** — diserap ke spec baru §9 (opsi infra PG cloud, belum diputuskan) |
| `REVIEW-KONDISI-WORKSPACE.md` | ⚠️ **SUPERSEDED — 26 Nov 2026** untuk narasi struktur & kredensial: review historis commit `3356472` (14 Nov 2026) menyebut submodule/`--recurse-submodules` dan kredensial pilot lama. Nilai kredensial sudah diredaksi; gunakan `../README.md`, `Spesifikasi-Namlah-Yayasan.md`, dan `API-SESSION-TENANT.md` |
| `DASHBOARD-RATU.md` | Rancangan + implementasi **Dashboard Koloni Saya** (Ratu/Admin) di `namlah_catalog`: model `x_namlah.koloni.dashboard`, scope server-side dari `company_ids` (**desain 15 Nov; ADR-002 §11.1: `company_ids` transitional, scope koloni aktif = `hr.department` + kode + membership `active`**), aksi Terbitkan/Tolak/Edit/toggle jual-di-LokalMart |
| `PRODUK-KATALOG-2026-11-16.md` | Audit katalog (17.5k produk impor): perbaikan spasi ganda (16 Nov), temuan barcode/gambar/UoM/duplikat, usulan pipeline impor tervalidasi + tata kelola katalog sebagai Namlah, keputusan owner yang pending |
| `JASTIP-NAMLAH-2026-11-17.md` | **Jastip — Toko Eksternal (Mr DIY/Indomaret), Fase 0–2**: Q&A + rancangan & bila sudah jalan (belitip + tugas kurir); gerbang izin toko (lisan/tertulis/MOU + bukti), fee/batas/model transaksi (COD default, prepaid via Xendit), menu **Toko** di web + halaman `/jastip`, API `/api/jastip/*`, job `driver_jobs` kind `jastip` (foto struk), data DEMO non-aktif, keputusan owner yang pending |
| `API-BASE-URL.md` | Keputusan 14 Nov 2026: proxy Vercel dipensiunkan, semua klien langsung ke Odoo (host produksi final `[isi]`). Rekap: `API-SESSION-TENANT.md` |
| **`VERSIONS.md`** | **Sumber ringkasan versi/status modul (turunan 41 `__manifest__.py`, tanggal generasi). Jangan menganggap angka versi di narasi docs sebagai kebenaran.** |
| **`API-SESSION-TENANT.md`** | Rekap keputusan base URL, sesi/PIN, actor/service identity, scope tenant & flag keamanan; item `[isi]` tetap terbuka. Tidak menciptakan keputusan owner baru |
| **`RUNBOOK-LOKAL.md`** | Bootstrap, seed, update modul, verifikasi & reset DB uji |
| **`RUNBOOK-PRODUKSI.md`** | Preflight, deploy, smoke/observasi 30 menit, rollback & eskalasi; konfirmasi owner wajib |
| **`TROUBLESHOOTING.md`** | Gejala → diagnosa → tindakan: 401/403, health, migrasi, attachment, tenant, guard |
| **`RELEASE-CHECKLIST.md`** | Aturan bump versi, guard enforce, migrasi, backup, smoke & bukti uji rilis |
| **`CHANGELOG.md`** | Catatan perubahan bergaya Keep a Changelog per komponen |
| **`MODULE-README-TEMPLATE.md`** | Template + prioritas backfill README per modul (tanpa angka versi bebas) |
| `ODOO20-API-NOTES.md` | Catatan migrasi API Odoo 20 untuk `ir.config_parameter` (`get_str`/`set_str`, `get_bool` tetap ada), 3 call site lama, dan cara verifikasi (`py_compile` + tes Odoo) |
| `DEPLOY-LINUX-SELFHOST.md` | Panduan self-host Linux ringkas: prasyarat, venv, `odoo.conf` placeholder, systemd, health check, backup — menggantikan path absolut mesin tertentu |
| `PRODUCTION-CUTOVER.md` | Status cutover pilot → produksi pasca-Wave 2: apa yang sudah diuji, apa yang masih menunggu owner/infra, dan rollback. Bersama `RUNBOOK-PRODUKSI.md` |
| `DEPLOY-ARABIYYUN.md` | Runbook deploy **Arabiyyun** (`arabiyyun.lokal.or.id`, modul `arabiyyun_web` — website ke-5): web app publik belajar bahasa Arab; sumber app di repo terpisah [`muhjadkaf/arabiyyun`](https://github.com/muhjadkaf/arabiyyun) (Flutter web) — pola `DEPLOY-IOT-PUSTAKA.md` |
| `DEPLOY-IOT-PUSTAKA.md` | Deploy **Namlah IoT** (`iot.lokal.or.id`, modul `namlah_cctv`: pantau CCTV kios, wajib login, per-koloni) dan **Namlah Pustaka** (`pustaka.lokal.or.id`, modul `namlah_ebook`: katalog + pembaca ebook PDF/EPUB, progres baca per anggota) — website ke-3 & ke-4 di instance Odoo yang sama, pola `lokalmart_web`, + go2rtc untuk stream |
| `CODING-GUIDE.md` | Panduan menulis & memperbaiki kode (Odoo service vs filestore, diagnosa attachment 0-byte, aturan CSS tema `namlah_theme`, verifikasi di browser, keamanan) |
| `blockchain.html` | Materi edukasi tidak terkait proyek (pindahan dari root) |
| `RTC-DISCUSS-PROPOSAL.md` | **Keputusan owner 15 Nov 2026: LiveKit self-hosted untuk semua call.** Endpoint `/api/livekit/token`; panggilan terintegrasi di `apps/namlah_app`; arsip lokalrtc; restyle Komunitas. **Deploy**: installer di `<livekit_dir>/install_livekit_service.ps1` (service `NamlahLiveKit` AUTO_START) — lihat `DEPLOY-LIVEKIT-2026-11-15.md`. Versi modul: `VERSIONS.md`; uji 2-device belum selesai |
| `DEPLOY-LIVEKIT-2026-11-15.md` | Runbook deploy LiveKit ke server lokal (`rtc.lokal.or.id`): status komponen, cara install service (elevated), aktivasi public hostname di Zero Trust, System Parameters Odoo, batasan media UDP vs tunnel, operasional/rollback, DPIA note |
| **`QR-NAMLAH.md`** | Fitur **QR Namlah**: menu/tile "QR Namlah" khusus Admin Institute di beranda web app; QR unik `/q/<kode>` + landing publik bertema Namlah; CRUD + kategori + batch export PNG/PDF (label diatur admin) — modul `namlah_qr` (19 Nov 2026) |
| **`QR-TRACE.md`** | **Namlah QR Trace**: serialisasi produk per unit (`NAM-<pabrik>-<YYMM>-<seq>`) + kardus manifest + ledger perpindahan append-only + dashboard Tracing + publik `/trace/<serial>` + bulk edit/print; modul `namlah_qr_trace` (19 Nov 2026) |
| **`BERANDA-KPI-NOTIFIKASI-2026-11-20.md`** | Rancangan + implementasi + uji per role + review: kartu KPI detail (`/api/kpi/detail`) dan lonceng notifikasi beranda (`/api/beranda/notifications`) — kontrak API, matriks role, status baca, runbook deploy/rollback, temuan kualitas data, activity otomatis & backfill koloni SO (§11) |
| **`AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md`** | **Draf usulan** akuntansi keuangan: CoA 1xxx–5xxx, jurnal per transaksi (checkout, kasir, supplier, ojek, kurir, jastip, donasi, e-wallet), mapping akun per role, field/analytic yang dibutuhkan, 7 keputusan owner (Y-1…Y-7), roadmap F0–F4 |
| `SECURITY-AUDIT-2026-11-15.md` | ⚠️ **SUPERSEDED — 26 Nov 2026** untuk status keamanan terkini; audit historis dengan topologi host diredaksi. Pengganti: `API-SESSION-TENANT.md`, `PRODUCTION-CUTOVER.md` |
| `DPIA-ROPA-draf.md` | ⚠️ **SUPERSEDED — 26 Nov 2026** untuk pernyataan teknis PIN/secret (masih menyebut pepper lama); draf hukum belum final. Pengganti teknis: `API-SESSION-TENANT.md` §2–4 |

Lain-lain: `scripts/one-off/README.md` — arsip skrip impor/backfill katalog sekali pakai.

**Repo publik [`muhjadkaf/namlah-spec`](https://github.com/muhjadkaf/namlah-spec)** —
Spesifikasi API Namlah (draf eksperimental `v0.1.0-draft`, CC BY 4.0). Sengaja **tidak
disalin** ke monorepo ini agar tidak divergen; tautkan ke sana. Isinya: spesifikasi
normatif (§10 skema normatif + `schemas/v0/task.json`/`event.json`), keputusan terbuka
agar ditutup (domain resmi, token, federasi, dst.). Implementasi acuan: LokalMart/Odoo
(pemetaan informatif §11). Tetap **bukan kontrak produksi** sampai diratifikasi Namlah
Institute.
