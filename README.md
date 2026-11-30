# Lokalmart / Namlah — Workspace (monorepo)

Monorepo untuk **Namlah** (superapp koperasi koloni) dan **LokalMart** (marketplace
milik PT Lokal Karya Bakti). Detail rancangan & keputusan produk ada di
**`Docs/Perencanaan-Lokalmart.md`** dan **`Docs/Perencanaan-Namlah.md`**.

Backend memakai **Odoo 20 Community** (instance pengembangan/produksi; see
`namlah-odoo-addons/README.md`). Template quotation PDF di
`odoo-quotation-lokalmart/` adalah produk terpisah untuk instance SaaS **Odoo 18.0** —
tidak sama dengan instance ini.

## Struktur folder (14 Nov 2026)

```
apps/
  namlah_app/            — SATU-SATUNYA app Flutter aktif, satu codebase dua aplikasi
                           (flavors Android): Namlah (superapp) & LokalMart (customer
                           portal pelanggan; entry lib/main_customer.dart)
  namlah_app/lib/...     — kode (dulu di namlah-mobile, dipindah via subtree 14 Nov 2026)
packages/
  namlah_shared/         — paket Dart bersama (API client NamlahApi + semua model;
                           dulu repo privat muhjadkaf/namlah-shared, kini path dependency)
namlah-odoo-addons/      — modul Odoo 20 (namlah_* + lokalmart_company)
archive/                 — 4 app Flutter yang dikonsolidasi (customer, driver, agen,
                           umkm) — JANGAN dibangun; lihat archive/README.md
odoo-quotation-lokalmart/ — template PDF quotation (produk terpisah, instance 18.0 SaaS)
Template-Quotation-Lokalmart/ — data produk untuk template quotation di atas
scripts/one-off/         — arsip skrip impor/backfill 1x (bukan runtime)
scripts/check_deny_by_default.py — CI guard route /v0 anti-default-deny
Docs/                    — perencanaan + dokumentasi (lihat Docs/README.md;
                           versi modul: Docs/VERSIONS.md; runbook: Docs/RUNBOOK-*.md)
melos.yaml               — orkestrasi monorepo (melos bootstrap / run analyze / run test)
```

> **Catatan migrasi (14 Nov 2026).** Sebelumnya ada 5 app Flutter + 1 submodule +
> 1 git-dependency private — semuanya dikonsolidasi: `namlah-mobile` dilipat ke
> `apps/namlah_app/` (subtree, histori terjaga), app customer/driver/agen/umkm
> diarsipkan ke `archive/`, `namlah_shared` kini path dependency. Submodule & git-dep
> privat tidak dipakai lagi; **clone cukup `git clone` tanpa `--recurse-submodules`**.

## Aplikasi

- **`apps/namlah_app/`** (dulu `namlah-mobile`) — satu codebase, **dua aplikasi** (Android
  flavors): **Namlah** (superapp koloni, `app.lokalmart.namlah`) dan **LokalMart** —
  customer portal pelanggan (`app.lokalmart.lokalmart`, entry `lib/main_customer.dart`,
  tab Katalog/Pesanan/Akun; keranjang + checkout + pesanan saya). APK v0.4.0+5;
  Didistribusikan ke tester / Play Store internal testing. **Web live:**
  https://namlah.lokal.or.id/app/ (Namlah) dan https://mart.lokal.or.id (LokalMart) —
  keduanya Flutter web yang disajikan Odoo same-origin (modul `namlah_web` / `lokalmart_web`).
  Build: lihat `apps/namlah_app/README.md`.
- **Arabiyyun** (**repo terpisah**: [`muhjadkaf/arabiyyun`](https://github.com/muhjadkaf/arabiyyun)) —
  web app **publik belajar bahasa Arab** (Flutter web; 3 jenjang, 6 mata pelajaran, 24 pelajaran
  + kuis), disajikan di **https://arabiyyun.lokal.or.id/** sebagai website ke-5 Odoo (modul
  `namlah-odoo-addons/arabiyyun_web`, pola `lokalmart_web`). Publik tanpa login; progres tersimpan
  di perangkat pengunjung. Deploy: `Docs/DEPLOY-ARABIYYUN.md`.
- **`apps/lokal_scent_theater/`** — teater parfum 3D berbasis Three.js untuk TikTok LIVE /
  OBS dengan alur ala Alkaff (komentar → rekomendasi → pilih `1/2/3` → mixing → quotation →
  DM oleh viewer). Dijadwalkan di **https://scent.lokal.or.id/**; lihat
  `apps/lokal_scent_theater/README.md` dan `ASSETS.md`.
- Customer ("LokalMart"), kurir, kasir/agen, UMKM — digabung ke `namlah_app` sebagai
  modul peran (bertahap; fitur terbaik `namlah-customer` — register PIN/Telegram tanpa
  password + antrean pesanan offline — dijadwalkan digabung; lihat
  `Docs/Perencanaan-Namlah.md` §4.7).

## Clone & setup

```bash
git clone https://github.com/muhjadkaf/nuamlah.git
cd nuamlah
# Bootstrap melos (opsional): dart pub global activate melos && melos bootstrap
# Atau langsung:
cd apps/namlah_app && flutter pub get && flutter analyze && flutter test
cd ../../packages/namlah_shared && flutter pub get && flutter test
```

Untuk Odoo: instance sendiri + PostgreSQL 17; lihat `namlah-odoo-addons/README.md`.

## Status & panduan operasional

- **Versi modul Odoo:** sumber kebenaran adalah `__manifest__.py` tiap modul;
  tabel turunannya (43 modul) ada di `Docs/VERSIONS.md`. Ringkasan di README ini
  dan di `namlah-odoo-addons/README.md` tidak memuat angka versi bebas. Versi rilis
  Flutter (`v0.4.0+5`) adalah label terpisah, bukan versi modul Odoo.
- Deploy self-host Linux (satu-satunya panduan instalasi aktif):
  `Docs/DEPLOY-LINUX-SELFHOST.md`
- Runbook: `Docs/RUNBOOK-LOKAL.md` · `Docs/RUNBOOK-PRODUKSI.md`
- Diagnosa: `Docs/TROUBLESHOOTING.md`
- Arsitektur API/sesi/tenant & flag keamanan: `Docs/API-SESSION-TENANT.md`
- Rilis: `Docs/RELEASE-CHECKLIST.md` · `Docs/CHANGELOG.md`
- Catatan migrasi API Odoo 20 (`ir.config_parameter`): `Docs/ODOO20-API-NOTES.md`
- Guard deny-by-default: `python scripts/check_deny_by_default.py --enforce --check-inventory`
  (dari root repo); CI sudah menjalankan perintah yang sama dalam mode enforce.
- **Status (26 Nov 2026):** tujuh modul (`namlah_api`, `namlah_catalog`,
  `namlah_jastip`, `namlah_pinjam`, `namlah_security`, `namlah_telegram`,
  `namlah_whatsapp`) terverifikasi di uji lokal (DB `nml`: 72 tes, 0 failed/0
  error, Wave 3); modul lain belum diverifikasi di sesi ini. Ini **bukan** klaim produksi.
  Item `[isi]` / keputusan owner tetap terbuka — `Docs/PRODUCTION-CUTOVER.md`.

## Menjalankan test

- **Flutter** — `cd apps/namlah_app && flutter test` (atau `melos run test`)
- **Odoo addons** — perlu instance Odoo + PostgreSQL; lihat `namlah-odoo-addons/README.md`

## CI

`.github/workflows/ci.yml` — `flutter analyze` + `flutter test` untuk `namlah_app` dan
`namlah_shared`, compile `__manifest__.py`, deny-by-default `/v0` guard, syntax check
skrip Node. Tanpa secret eksternal (semua kode privat ada di repo ini).

## Lisensi

Tidak ada lisensi publik — repo ini private. (Tentukan lisensi sebelum open-source.)
