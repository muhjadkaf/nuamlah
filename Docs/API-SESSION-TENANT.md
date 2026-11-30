# API, sesi & tenant — rekap keputusan yang sudah ada

Disusun 26 Nov 2026. **Dokumen ini hanya merangkum keputusan yang sudah bersumber;
tidak menciptakan keputusan owner baru.** Untuk status produksi, sumbernya tetap
`../namlah-odoo-addons/NAMLAH_CUTOVER_CHECKLIST.md` dan
`../namlah-odoo-addons/NAMLAH_ODOO_ONLY_ROADMAP.md` (milik owner). Item yang belum
diputuskan ditandai eksplisit `[isi]` / **belum diputuskan**.

## 1. Base URL & asal permintaan — KEPUTUSAN 14 Nov 2026

- Proxy Vercel `namlah-lokalmart.vercel.app` **dipensiunkan**; semua klien langsung
  ke Odoo. Sumber: `API-BASE-URL.md`.
- Web superapp (`/app/`, modul `namlah_web`) dan portal LokalMart (modul
  `lokalmart_web`) memakai permintaan **same-origin** terhadap host Odoo yang sama;
  cookie sesi tidak perlu dikirim lintas host. Sumber: `API-BASE-URL.md`.
- Pilot LAN, tunnel, dan produksi dibedakan oleh **environment/base URL**, bukan
  oleh aplikasi yang berbeda. Sumber: `API-BASE-URL.md`.
- Belum selesai (action owner): mematikan deployment proxy lama; base URL final
  produksi `[isi]` — lihat `PRODUCTION-CUTOVER.md`.

## 2. Sesi & autentikasi — KEPUTUSAN yang sudah tercatat

- **Sesi Odoo native** (cookie `session_id`, atribut `HttpOnly`/`Secure` diatur
  melalui konfigurasi dan reverse proxy) dipakai untuk web dan endpoint `/api/*`.
  Sumber: `NAMLAH_ODOO_ONLY_ROADMAP.md`, `NAMLAH_CUTOVER_CHECKLIST.md`.
- **PIN adalah fallback API-only**, bukan sesi web Odoo penuh. Sumber: manifest
  `namlah_api` dan `NAMLAH_ODOO_ONLY_ROADMAP.md`.
- PIN kini disimpan dengan **scrypt + salt acak per user** pada model
  `namlah.pin.credential`; kredensial legacy SHA-256 + pepper hanya dipakai sebagai
  fallback sekali pakai dan ditulis ulang setelah verifikasi berhasil. Pembersihan
  legacy ICP hanya terjadi lewat flag eksplisit `namlah.pin.legacy_cleanup`.
  Sumber: `namlah_api/controllers/helpers.py`, `auth2.py`,
  `tests/test_security_pin_kdf.py`.
- Rate limit login/PIN berada di **database** (bukan hanya di proxy): batas
  5 percobaan gagal / 15 menit per `(identifier, IP)` dengan `429` + `Retry-After`.
  Sumber: `namlah_security/models/namlah_rate_limit.py`,
  `namlah_api/controllers/auth.py`, `SECURITY-AUDIT-2026-11-15.md`.
- 2FA TOTP hanya untuk Ratu/Admin dan tidak mengubah alur login password/PIN.
  Endpoint `/api/admin/authenticator/code` sengaja **default aman**: mengembalikan
  410 kecuali flag `namlah.auth.totp.allow_server_code` (default `False`) aktif dan
  TOTP belum selesai diaktifkan; setelah aktif, kode server tidak dipakai lagi.
  Sumber: `namlah_api/controllers/authenticator.py`.
- Semua nilai rahasia (pepper, kunci HMAC rate limit, kunci integrasi, cookie)
  berasal dari secret store / variabel lingkungan; **nama** parameter konfigurasi
  boleh didokumentasikan, nilainya tidak. Sumber: `ODOO20-API-NOTES.md`.

## 3. Identitas actor, service identity & tenant/koloni — KEPUTUSAN yang sudah ada

- Identitas asal (Semut-ID, kode koloni, peran) disimpan di field `x_namlah_*`
  dan/atau chatter; penulisan data dapat dilakukan lewat **service identity**.
  Ini **tidak** berarti actor bebas mengakses data lintas koloni. Sumber:
  `NAMLAH_ODOO_ONLY_ROADMAP.md`.
- Baris `ir.access` bersifat **memberikan** akses (OR), bukan membatasi (AND).
  Karena itu ACL portal yang luas sengaja tidak dipasang pada model bisnis;
  pembatasan scope dilakukan server-side. Sumber: catatan desain
  `../namlah-odoo-addons/README.md`, `ADR-001-pemilik-modul-project.md`.
- Helper scope: `koloni_domain()` menghasilkan domain mustahil (deny-by-default)
  bila actor tanpa koloni bukan admin; `assert_koloni_scope()` menolak koloni lain;
  `tenant_env()` memakai user sesi tanpa `su` dengan company pembukuan tunggal
  (bukan company per koloni). Sumber: `namlah_api/controllers/helpers.py`.
- ACL multi-company diperketat: `company_ids` / `group_ids` mengikuti Odoo 20 dan
  akses ditolak bila koloni tidak tersedia bagi akun. Sumber: komentar dan tes
  pada `namlah_api/controllers/helpers.py` serta modul `namlah_security`.

  > ADR-002 §11.1 (30 Nov 2026) menggantikan narasi company-scope di atas:
  > satu `res.company` pembukuan untuk seluruh Namlah; koloni = `hr.department`
  > + `x_namlah_koloni_code` + membership `active`. `company_id`/`company_ids`
  > hanya ADR-002 §7.5 transitional compatibility (sunset 2026-12-31), bukan
  > discriminator koloni.
- Record rule domain Project dimiliki tunggal oleh `namlah_project`
  (ADR-001, Fase 0–4). Sumber: `ADR-001-pemilik-modul-project.md`,
  `ARSITEKTUR-NAMLAH-PROJECT.md`.

## 4. Flag keamanan baru (nama & default, tanpa nilai rahasia)

Flag dibaca dari `ir.config_parameter` dengan `get_bool`/`get_str` Odoo 20.
Mengubah default atau mengaktifkan mode enforce **bukan** keputusan dokumentasi;
butuh konfirmasi owner dan prosedur insiden yang tercatat.

| Parameter | Default | Fungsi | Sumber implementasi |
|---|---|---|---|
| `namlah.security.allowed_origins` | daftar kosong; same-origin + `namlah.web_base_url` selalu diizinkan | Daftar Origin/Referer (comma/newline) yang diperbolehkan untuk mutasi API. Wildcard `cors='*'` ditolak. | `namlah_api/controllers/helpers.py`, `_decorators.py` |
| `namlah.security.origin_check_enabled` | `True` | Memeriksa Origin/Referer pada method mutasi; gagal ⇒ 403. | `namlah_api/controllers/_decorators.py` |
| `namlah.security.require_client_header` | `False` | Bila aktif, mutasi API wajib membawa header `X-Namlah-Client` (klien native). | `namlah_api/controllers/_decorators.py` |
| `namlah.security.tenant_shadow` | `True` | Log sekali per `(uid, koloni)` bila actor masih melewati `service_env()` teknis; **hanya observasi**. | `namlah_api/controllers/helpers.py` |
| `namlah.security.tenant_enforce` | `False` | Bila aktif, actor berkode koloni benar-benar memakai `tenant_env()` (tanpa `su`); ACL menolak ⇒ fail closed. | `namlah_api/controllers/helpers.py` |
| `namlah.auth.totp.allow_server_code` | `False` | Mengizinkan kode 2FA dari server **hanya saat enrollment**; bukan authenticator permanen. | `namlah_api/controllers/authenticator.py` |
| `namlah.auth.totp.stepup_enabled` | `True` | `setup`/`enable`/`disable`/`activate` wajib login ulang ≤5 menit via `/api/auth/login`; matikan hanya break-glass. | `namlah_api/controllers/authenticator.py`, `auth.py` |
| `namlah.pin.legacy_cleanup` | `False` | Menghapus ICP PIN lama `namlah.pin.<uid>` hanya pada cutoff; `clear_pin()` tetap menghapus eksplisit. | `namlah_api/controllers/helpers.py` |

Kontrak inventory saat runtime opsional via variabel `NAMLAH_API_INVENTORY_ENFORCE=1`
atau opsi Odoo `--namlah_api_inventory_enforce`; default nonaktif agar instalasi
yang hanya menyalin folder addon tetap dimuat. Saat aktif, registry route
`/api/` milik `namlah_api` harus sama dengan `scripts/api_route_inventory.json`.

Request tanpa Origin/Referer (mis. klien native) tidak ditolak oleh primitive
allowlist; kewajiban header klien diatur terpisah oleh
`namlah.security.require_client_header`. Bila pemeriksaan asal sendiri gagal,
dekorator bersifat **fail closed** (503), bukan mengizinkan permintaan.

## 5. Guard deny-by-default (cara menjalankan, tanpa angka yang berubah)

Semua route `/api/...` dan `/v0/...` wajib memakai `@namlah_route` dengan `peran`
dan `scope` tidak kosong. Guard AST memeriksa hal itu dan menolak `cors='*'`.

```bash
# Dari root repo; tidak perlu menjalankan Odoo/PostgreSQL.
python scripts/check_deny_by_default.py --enforce --check-inventory  # CI & rilis
python scripts/check_deny_by_default.py             # mode warn (laporan saja)
python scripts/tests/test_guard_deny_by_default.py  # selftest positif/negatif
```

CI menjalankan perintah `--enforce --check-inventory` (tanpa `continue-on-error`).
Guard juga menolak `cors='*'` pada **semua** route, termasuk webhook/publik di
luar `/api/`. Aturan guard dan daftar route adalah milik pemilik `scripts/`;
dokumen ini hanya menjelaskan cara menjalankannya.

## 6. Masih terbuka — **belum diputuskan / `[isi]`**

Tidak ada satu pun item di bawah yang boleh ditulis sebagai selesai di dokumen ini:

- Apex domain produksi & registrar, skema `apex`/`www` vs subdomain: `[isi]`
  (`PRODUCTION-CUTOVER.md`, `NAMLAH_CUTOVER_CHECKLIST.md`).
- Hosting produksi (VPS/bare metal/cloud, OS, kapasitas) dan terminasi TLS/proxy:
  `[isi]` (owner/infra).
- Pemilik backup, frekuensi, retensi, enkripsi, dan uji restore: `[isi]`.
- SMTP transaksional untuk OTP/email, monitoring & alerting: `[isi]`.
- Nilai produksi `namlah.security.allowed_origins` dan penonaktifan deployment
  proxy lama: **belum diputuskan** (action owner).
- Waktu mengaktifkan `namlah.security.require_client_header` dan
  `namlah.security.tenant_enforce`, serta kriteria keluar shadow mode: **belum
  diputuskan** (butuh uji ACL per peran dan konfirmasi owner).
- Reseed produk/jasa lama setelah reset katalog: **belum diputuskan**
  (`CATATAN-PASCA-RESET-2026-11-26.md`).
- Ratifikasi spesifikasi API publik `namlah-spec` sebagai kontrak produksi:
  **belum diputuskan** (`README.md`).

## Dokumen terkait

`API-BASE-URL.md` · `ADR-001-pemilik-modul-project.md` ·
`ARSITEKTUR-NAMLAH-PROJECT.md` · `SECURITY-AUDIT-2026-11-15.md` ·
`PRODUCTION-CUTOVER.md` · `RUNBOOK-PRODUKSI.md` · `TROUBLESHOOTING.md` ·
`VERSIONS.md`
