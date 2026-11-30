# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) (Added / Changed /
Fixed / Removed / Security). Komponen diberi label. Versi modul Odoo selalu
dirujuk dari `VERSIONS.md` (turunan manifest), bukan ditulis bebas di narasi.
Status produksi tetap bersumber dari `PRODUCTION-CUTOVER.md` dan checklist cutover
milik owner.

## [Unreleased]

### Docs
- Added: `VERSIONS.md` (43 modul, turunan manifest), `API-SESSION-TENANT.md`,
  `RUNBOOK-LOKAL.md`, `RUNBOOK-PRODUKSI.md`, `TROUBLESHOOTING.md`,
  `RELEASE-CHECKLIST.md`, `MODULE-README-TEMPLATE.md`.
- Changed: indeks `Docs/README.md`, README root & addons diselaraskan dengan
  manifest; path absolut host tertentu diganti placeholder relatif + tautan ke
  `DEPLOY-LINUX-SELFHOST.md`; `.gitignore` memperjelas artefak sesi lokal.
- Superseded: dokumen lama yang masih menyebut submodule/`--recurse-submodules`
  atau proxy aktif diberi penanda tanggal + pengganti; tidak ada file dihapus.
- Changed: komponen Docs diselaraskan dengan ADR-002 §11.1 (30 Nov 2026) —
  anotasi `company`=koloni / `company_ids` sebagai scope / auto-approve dan
  role aktif sebelum approval ditandai historis atau diperbaiki minimum;
  arsip sejarah dipertahankan.

### Security (ADR-002 final audit, 30 Nov 2026)
- Role actor (API, portal kasir, transport, QR Semut-ID/role) hanya diakui dari
  membership aktif; `roleCode` dari body dan mirror `res.partner` tidak lagi
  menaikkan role. Pending memakai `x_active=False` dan tidak memberi grup/QR.
- Fallback bootstrap root admin berlabel `ADR-002 D3 BYPASS`, hanya bila
  `namlah_membership` tidak terpasang; bila terpasang tetap
  `request_semut()` + `action_approve()`, dan fail closed bila aksi tidak ada.

### Fixed
- Company-scope, template, employee/partner mirror, migration, QR Trace,
  LocalMart, Project, kasir, pinjam, dan jastip diselaraskan dengan
  `hr.department` + `x_namlah_koloni_code` + membership aktif; sisa
  `company_id`/`company_ids` beranotasi ADR-002 §7.5 dengan sunset
  2026-12-31.
- CI menjalankan runner uji statis ADR serta guard deny-by-default dan
  project-owner dengan `--enforce-adr002`; inventory route disinkronkan.

## [2026-11-26] — Wave 1–3 (perbaikan & dokumentasi)

### Security
- KDF PIN memakai scrypt + salt acak per user; fallback kredensial legacy
  di-upgrade sekali saat verifikasi berhasil. Pembersihan legacy hanya lewat flag
  eksplisit.
- Rate limit login/PIN di database (bukan hanya di proxy) dengan `429` +
  `Retry-After`.
- Flag baru: `namlah.security.allowed_origins`, `origin_check_enabled` (default
  aktif), `require_client_header` (default nonaktif), `tenant_shadow` (default
  aktif), `tenant_enforce` (default nonaktif), `namlah.auth.totp.allow_server_code`
  (default nonaktif), `namlah.auth.totp.stepup_enabled` (default aktif), dan
  `namlah.pin.legacy_cleanup` (default nonaktif). Rincian & default:
  `API-SESSION-TENANT.md` §4.
- Endpoint `/api/admin/authenticator/code` tetap `410` kecuali flag enrollment;
  `setup`/`enable`/`disable`/`activate` kini wajib step-up login ≤5 menit.
- ACL multi-company diperketat; scope koloni server-side; route `/api/*` wajib
  mendeklarasikan `peran` + `scope` lewat `@namlah_route` (deny-by-default).

  > ADR-002 §11.1 (30 Nov 2026): entri 26 Nov di atas merangkum ACL lama.
  > `company_ids` kini hanya transitional (§7.5, sunset 2026-12-31), bukan scope
  > koloni; scope aktif = `hr.department` + `x_namlah_koloni_code` + membership
  > `active`.

### Fixed
- `namlah_discuss` tidak bisa di-install karena ACL `slide.channel.partner`
  merujuk model eLearning tanpa dependensi. `website_slides` ditambahkan ke
  manifest agar CSV ACL valid dan tab Kelas berfungsi.
- Drift API Odoo 20: `get_str`/`set_str` untuk `ir.config_parameter`, pemakaian
  `group_ids`, dan `ir.cron` tanpa argumen/`numbercall`. Detail:
  `ODOO20-API-NOTES.md`.
- Guard deny-by-default dimigrasikan ke 0 pelanggaran; CI menjalankan
  `--enforce --check-inventory` tanpa `continue-on-error`. Angka pelanggaran
  tidak dicatat karena dapat berubah.

### Changed
- Status modul dinyatakan dengan label netral; hanya tujuh modul yang masuk
  cakupan tes Wave 1–3: `namlah_api`, `namlah_catalog`, `namlah_jastip`,
  `namlah_pinjam`, `namlah_security`, `namlah_telegram`, `namlah_whatsapp`.
- Modul hasil migrasi route juga dipasang di DB uji `nml` tanpa klaim tes
  otomatis khusus: `namlah_discuss`, `namlah_qr`, `namlah_ebook`,
  `namlah_cctv`, `semut_academy_bridge`.

### Docs
- `Docs/DEPLOY-LINUX-SELFHOST.md` diperbarui sebagai satu-satunya panduan
  instalasi aktif (path relatif, placeholder, backup/restore).

### Hasil uji (bukan klaim produksi)
- Tes Odoo pada database uji `nml`: 72 tes, 0 failed / 0 error (Wave 3,
  26 Nov 2026).
- Migrasi yang dijalankan pada sesi ini: tidak ada migrasi data produksi baru;
  folder `migrations/` yang ada tetap `namlah_api` dan `namlah_project`.
- Smoke produksi & keputusan owner dengan status `[isi]` **masih menunggu** —
  lihat `PRODUCTION-CUTOVER.md`.

---

## Penulisan entri baru

```markdown
## [YYYY-MM-DD] — <komponen / rilis>

### Added / Changed / Fixed / Removed / Security
- <perubahan>; <modul atau file>; <alasan singkat>; tautan bukti uji.

### Migrasi
- Urutan, DB staging, hasil verifikasi (atau "tidak ada migrasi baru").

### Smoke
- Hasil health/auth/role/scope & observasi; pemilik keputusan.
```

Setiap bump manifest wajib memiliki entri di atas dan diperbaruinya
`VERSIONS.md` + `RELEASE-CHECKLIST.md` sebelum rilis.
