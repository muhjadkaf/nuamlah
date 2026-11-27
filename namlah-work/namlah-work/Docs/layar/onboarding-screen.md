# `DaftarScreen` / `LengkapiScreen` / `PilihRoleScreen` — Doc Layar

> Menu induk: [`../menus/akun-saya.md`](../menus/akun-saya.md)
> File UI: `apps/namlah_app/lib/screens/onboarding_screen.dart`
> Status: teruji sebagian
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `DaftarScreen`, `LengkapiScreen`, `PilihRoleScreen` (tiga layar dalam satu file) |
| File | `apps/namlah_app/lib/screens/onboarding_screen.dart` |
| Menu induk | `Akun Saya` (submenu "Ajukan Role Tambahan"); `DaftarScreen` juga dipanggil dari login |
| Dipanggil dari | `login_screen.dart:292` → `DaftarScreen`; `onboarding_screen.dart:99` → `LengkapiScreen`; `:364` → `PilihRoleScreen`; `akun_screen.dart:240` → `PilihRoleScreen`; `:566` → `StatusPermintaanScreen` |
| Argumen routed | Tidak ada; `roleCode` diteruskan ke `StatusPermintaanScreen(roleCode: code)` (`:566`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** alur tiga langkah — (1) `DaftarScreen`: form nama, nomor WhatsApp/HP, dropdown koloni, password, dan catatan bahwa PIN dikirim lewat Telegram (`:113-304`); (2) `LengkapiScreen`: nomor telepon, alamat, email opsional, plus penguncian komunitas sampai profil lengkap (`:393-481`); (3) `PilihRoleScreen`: grid 16 kartu role dari `member` sampai `admin`/`koperasi` (`:510-527,587-649`).
- **Aksi pengguna:** validasi form → `Daftar →` (registrasi dan login awal otomatis, `:64-101`); `Simpan & lanjut →` menyimpan alamat/email lokal lalu `updateProfile` (`:345-372`); kartu role memilih `member` langsung masuk `HomeShell`, selain itu memanggil `applyRole` lalu membuka status pengajuan (`:529-568`).
- **Empty/error state:** dropdown koloni menampilkan hint "Memuat daftar koloni…" sebelum `_loadKolonis` selesai; bila endpoint gagal, klien memakai daftar koloni statis (`fase1_parity.dart:170-176`). Error registrasi/login/update/apply tampil sebagai teks merah atau `SnackBar` (`onboarding_screen.dart:77-96,450-460,543-563`). Sesi belum siap (`semutId`/`koloniCode` null) menampilkan "Sesi belum siap — coba lagi setelah terhubung."

## 3. Alur data

```text
DaftarScreen._loadKolonis
  → ApiClient.fetchJoinableKolonis
  → GET /api/koloni/joinable
  → NamlahColonies.joinable (colonies.py:929)
  → res.partner dengan x_namlah_is_koloni
  → fallback: daftar statis di klien, bukan route

DaftarScreen._submit
  → ApiClient.registerSemut
  → POST /api/semut/register
  → NamlahSemut.register (semut.py:177)
  → res.partner + res.users
  → ApiClient.login → POST /api/auth/login → auth.py:95 → sesi Odoo

LengkapiScreen._submit
  → SharedPreferences profile_address / profile_email (TANPA ROUTE)
  → ApiClient.updateProfile
  → PATCH /api/account/profile
  → NamlahApiMisc.profile_update (misc.py:337)
  → res.partner

PilihRoleScreen._pick
  → ApiClient.applyRole
  → POST /api/roles/apply
  → NamlahRoles.roles_apply (roles.py:183)
  → project.task ber-template pengajuan role (x_namlah_proof_status)
  → StatusPermintaanScreen → GET /api/roles (roles.py:158)
  → bila approved: ApiClient.checkSession → GET /api/auth/session (auth.py:189)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/onboarding_screen.dart:40-101,330-372,529-568` | Tiga layar; `member` tanpa panggilan API |
| Klien | `fase1_parity.dart:117,152,180,205`; `api_client_base.dart:180`; `namlah_api.dart:163` | `registerSemut`, `fetchJoinableKolonis`, `applyRole`, `login`, `checkSession` |
| Route | `GET /api/koloni/joinable`, `POST /api/semut/register`, `POST /api/auth/login`, `PATCH /api/account/profile`, `POST /api/roles/apply`, `GET /api/roles`, `GET /api/auth/session` | Alamat/email tidak punya route |
| Controller | `colonies.py:929`, `semut.py:177`, `auth.py:95,189`, `misc.py:337`, `roles.py:158,183` | Semua di `namlah-odoo-addons/namlah_api/controllers/` |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `displayName`, `phone`, `password` | form `DaftarScreen` (`:173-253`) | ya | Minimal 2 karakter nama, 8 digit nomor, 8 karakter password |
| `koloniCode` | dropdown hasil `fetchJoinableKolonis`; default `mega_lokalkaryabakti` atau entri pertama (`:44-52`) | ya | Fallback klien `koloni_kaliwates` bila null (`:75`) |
| `profile_address`, `profile_email` | form `LengkapiScreen` (`:356-359`) | tidak | Hanya `SharedPreferences`; alamat/email belum punya kolom server |
| `semutId`, `koloniCode` | `ApiClient.identity` (`:540-554`) | ya untuk apply | Bila null, pengajuan role dibatalkan dengan SnackBar |
| `roleCode` | konstanta `_roles` (`:510-527`) | ya | `member` bypass API; kode lain membuat task Odoo |
| `_busy`, `_error`, `_loadingKolonis` | state lokal tiap layar | ya | Mengontrol spinner dan pesan galat |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/onboarding_screen.dart:40-101,330-372,529-568`; `apps/namlah_app/lib/screens/akun_screen.dart:240` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/colonies.py:929`; `semut.py:177`; `auth.py:95,189`; `misc.py:337`; `roles.py:158,183` |
| Smoke test | `2026-11-27 (read-only, teruji sebagian)` — `auth/session` dan `roles` OK; registrasi, login sukses, profile update, dan `roles/apply` belum diuji |

## 6. Gap & referensi

- Gap/risiko: `PilihRoleScreen` menawarkan `kasir` tanpa menampilkan prasyarat kursus. `KASIR_COURSE_NAME` = `Onboarding Wajib Kasir` didefinisikan di `namlah-odoo-addons/namlah_api/controllers/helpers.py:666` dan dipetakan ke role `kasir` di `ROLE_COURSE_MAP` (`:690`); gate aktif ada di `cashier.py:121,162,206` dengan pesan "/slides/5", bukan di `/api/roles/apply` (`roles.py:183`). Dengan demikian pengajuan role kasir bisa dibuat sebelum kursus selesai, tetapi pemakaian transaksi kasir ditolak `403`. Alamat/email hanya tersimpan di perangkat. Daftar koloni fallback bersifat statis bila endpoint tidak terjangkau.
- Referensi: [`../menus/akun-saya.md`](../menus/akun-saya.md), [`../menus/membership.md`](../menus/membership.md), [`../menus/kasir.md`](../menus/kasir.md), [`status-permintaan-screen.md`](status-permintaan-screen.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
