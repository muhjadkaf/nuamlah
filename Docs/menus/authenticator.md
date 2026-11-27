# `Authenticator` — Arsitektur & Review

> Status: API lengkap, teruji live
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Authenticator` |
| Kategori | `Kurasi` |
| Role yang melihat | `ratu`, `admin` |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/authenticator_screen.dart` |
| Layar turunan | tidak ada (satu layar status + wizard setup/enable/disable) |

## 2. Perilaku semestinya

- **Happy path:** Ratu/admin membuka menu → status 2FA tampil (`enabled`, `login`, `setupPending`) → pengguna memilih pendaftaran via aplikasi authenticator (setup → QR/secret → verifikasi kode → enable) atau mode standalone (`activate`) → status berubah menjadi aktif; kode dapat dilihat hanya saat enrollment diizinkan; disable meminta kode TOTP yang valid.
- **Empty state:** Belum ada 2FA → status `enabled=false`, `setupPending=false`, tombol/setup wizard tampil.
- **Error state:** Setiap method mengembalikan `(ok, error)`; error ditampilkan dari field `error` server. Endpoint `/code` kembali `410` dengan pesan netral setelah TOTP aktif atau bila flag server tidak diizinkan (`authenticator.py:14-15,22-26`).
- **Batas kewenangan:** Hanya actor `ratu`/`admin` dengan sesi Odoo (`is_ratu_or_admin`, `authenticator.py:6-7`). Pengguna tidak boleh melihat secret orang lain, dan kode tidak boleh dipakai sebagai authenticator permanen lewat sesi web.

## 3. Arsitektur (alur data)

```text
UI widget (AuthenticatorScreen)
  → ApiClient.fetchAuthenticatorStatus / setupAuthenticator / enableAuthenticator
  → ApiClient.disableAuthenticator / fetchAuthenticatorCode / activateAuthenticator
  → GET  /api/admin/authenticator/status
  → POST /api/admin/authenticator/setup
  → POST /api/admin/authenticator/enable
  → POST /api/admin/authenticator/disable
  → GET  /api/admin/authenticator/code
  → POST /api/admin/authenticator/activate
  → namlah_api/controllers/authenticator.py
  → auth_totp.wizard (secret pending), auth.totp.rate.limit.log, res.users
  → aplikasi authenticator eksternal (opsional) / sesi web (mode standalone)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/authenticator_screen.dart:63,102,141,154,175,215` | status & 5 aksi |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/chatter_auth_qr_trace.dart:63-147` | 6 method TOTP |
| Route | `GET /api/admin/authenticator/status` | `ratu/admin`, `authenticator.py:135` |
| Route | `POST /api/admin/authenticator/setup` | `authenticator.py:174` |
| Route | `POST /api/admin/authenticator/enable` | `authenticator.py:218` |
| Route | `POST /api/admin/authenticator/disable` | `authenticator.py:234` |
| Route | `GET /api/admin/authenticator/code` | `authenticator.py:273`, dibatasi flag + enrollment |
| Route | `POST /api/admin/authenticator/activate` | `authenticator.py:316`, mode standalone |
| Controller | `namlah-odoo-addons/namlah_api/controllers/authenticator.py:1-30,135-316` | guard `is_ratu_or_admin` |
| Model | `auth_totp.wizard` (TransientModel, GC otomatis), `auth.totp.rate.limit.log` | secret tidak masuk `ir.config_parameter`/log |
| Eksternal | aplikasi TOTP opsional; tidak ada pengiriman SMS/WA | — |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/admin/authenticator/status` | sesi | `ok`, `enabled`, `login`, `setupPending` | `401/403` |
| `POST /api/admin/authenticator/setup` | sesi | `ok`, `secret`, `otpauthUrl`, `qrPngBase64` | `403`, gagal create wizard |
| `POST /api/admin/authenticator/enable` | `code` | `ok` | `403`, kode salah/kedaluwarsa, rate limit |
| `POST /api/admin/authenticator/disable` | `code` | `ok` | `403`, kode salah, rate limit |
| `GET /api/admin/authenticator/code` | sesi | `ok`, `code`, `period`, `secondsRemaining` | `410` setelah aktif / flag mati, `403` |
| `POST /api/admin/authenticator/activate` | sesi | `ok` | `403`, TOTP sudah aktif |

> Secret, `otpauthUrl`, QR, dan kode TOTP bersifat rahasia. Dokumen ini tidak memuat nilai contohnya; jangan mencetaknya ke log.

## 5. Prasyarat & konfigurasi

- Seed/data minimum: akun `ratu`/`admin` dengan sesi Odoo aktif; untuk mode aplikasi eksternal perlu aplikasi TOTP di perangkat pengguna.
- Parameter `ir.config_parameter`: `namlah.auth.totp.allow_server_code` (nama saja; nilai tidak dicantumkan di sini). Flag ini hanya mengizinkan `/code` saat enrollment, bukan untuk pemakaian permanen.
- Layanan eksternal: aplikasi authenticator TOTP opsional; mode `activate` memakai sesi web sebagai faktor kedua dengan konsekuensi yang telah disetujui owner (`authenticator.py:18-20`).

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/authenticator_screen.dart:63,102,141,154,175,215` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/chatter_auth_qr_trace.dart:63-147` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/authenticator.py:135,174,218,234,273,316` |
| Keputusan | `namlah-odoo-addons/namlah_api/controllers/authenticator.py:1-4`; [`../API-SESSION-TENANT.md`](../API-SESSION-TENANT.md) |
| Commit terakhir terkait | tidak tersedia (workspace bukan git repo) |
| Status | API lengkap, teruji live |
| Smoke test | 2026-11-27 (read-only, akun admin; lihat [MENU-SMOKE](../MENU-SMOKE-2026-11-27.md)) — endpoint `admin/authenticator/status` OK; alur TOTP write (setup/enable/disable/activate) belum diuji. |

## 7. Gap, risiko & keputusan owner

- Catatan smoke 2026-11-27: bukti live hanya untuk endpoint status; **alur TOTP write belum diuji**, sehingga status `API lengkap, teruji live` mencakup status 2FA saja. Keputusan owner di bawah tetap terbuka.
- Gap alur login: menu ini **hanya mendaftarkan dan mengelola TOTP 2FA**. Alur login masih memakai password/PIN seperti biasa dan **belum memakai 2FA** (`authenticator.py:3-4`; `login_screen.dart:85-88` memanggil `api.login`/`api.loginAuto` tanpa langkah TOTP). Lihat juga `../API-SESSION-TENANT.md:38`.
- Risiko: Mode `activate` membuat faktor kedua melebur ke sesi web; siapa pun yang memegang sesi admin dapat melihat kode (`authenticator.py:18-20`). Ini sudah menjadi keputusan owner, tetapi perlu dicatat dalam pelatihan operator.
- Risiko: Endpoint `/code` dapat disalahgunakan bila flag dibiarkan aktif setelah enrollment; pastikan `410` kembali aktif begitu TOTP aktif.
- Perlu keputusan owner: Apakah login akan diwajibkan memakai TOTP? bila ya, ini perubahan kontrak login dan harus direncanakan terpisah (bukan sekadar doc ini).

## 8. Checklist smoke test

- [ ] Buka menu sebagai `ratu`/`admin` → status 2FA tampil tanpa error.
- [ ] Empty state tampil bila 2FA belum didaftarkan.
- [ ] Aksi utama berhasil: setup → scan QR/entri kode → enable → status `enabled=true`; disable dengan kode valid → status aktif kembali.
- [ ] Mode `activate` berhasil dan kode hanya tampil saat enrollment diizinkan.
- [ ] Setelah 2FA aktif, `GET /code` ditolak `410`.
- [ ] Origin/role jahat ditolak (`403`) saat mencoba status/setup/enable/disable sebagai anggota biasa.
- [ ] Tidak ada secret/kode tertulis di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md) — status Authenticator & catatan login belum 2FA.
- [`../API-SESSION-TENANT.md`](../API-SESSION-TENANT.md) — keputusan sesi/tenant & flag TOTP.
- `namlah-odoo-addons/namlah_api/controllers/authenticator.py` — kontrak & catatan keamanan endpoint.
- `apps/namlah_app/lib/screens/login_screen.dart` — bukti alur login masih password/PIN.
