# `Akun Saya` — Arsitektur & Review

> Status: teruji sebagian
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

> ADR-002 §11.1 (30 Nov 2026): "koloni aktif" = `hr.department` +
> `x_namlah_koloni_code` + membership `active`. Buat koloni baru menunggu
> approval admin; founder belum mendapat role `ratu` aktif sebelum approve.
> `company`/`company_ids` hanya transitional (§7.5, sunset 2026-12-31).

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Akun Saya` (beranda memakai entri akun/membership → `AkunScreen()`, `beranda_screen.dart:641-644`) |
| Kategori | `Akun` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | tidak ada (`Membership` membuka layar yang sama) |
| File UI utama | `apps/namlah_app/lib/screens/akun_screen.dart` |
| Layar turunan | `edit_profil_screen.dart`, `ganti_password_screen.dart`, `notifikasi_screen.dart`, `pilih_role_screen.dart`, `ratu_screen.dart`, `network_screen.dart`, `create_koloni_screen.dart`, `mega_screen.dart`, `cart_screen.dart` |

## 2. Perilaku semestinya

- **Happy path:** Pengguna membuka `Akun Saya` → kartu identitas + daftar ±13 submenu tampil → memilih aksi (profil, password, notifikasi, role, koloni, validasi, jejaring, koloni baru, keranjang, privasi) → layar/-dialog terkait terbuka; `Kurasi Mega` hanya tampil bila `identity?.koloniCode == 'mega_lokalkaryabakti'` (`akun_screen.dart:274-283`).
- **Empty state:** Belum ada role tambahan → `_openRoleSwitcher` memberi snackbar “Anda hanya punya role ini” (`akun_screen.dart:445-448`); keranjang kosong menampilkan “Kosong” (`akun_screen.dart:302`).
- **Error state:** `switchRole`/`joinKoloni` mengembalikan `(ok, error)` dan ditampilkan sebagai snackbar (`akun_screen.dart:478-503`); sesi tidak terverifikasi menampilkan status + tombol periksa ulang via `checkSession()` (`akun_screen.dart:286-296`).
- **Batas kewenangan:** Submenu ratu/admin (Validasi Ratu, Jejaring Koloni) tetap dilindungi server; menyembunyikan/menampilkan entri UI bukan pengganti guard. `Hapus data lokal` hanya menghapus cookie sesi, keranjang, dan akun tersimpan di perangkat — bukan data server.

### Daftar submenu (urutan di UI, `akun_screen.dart:195-339`)

| # | Submenu | Tujuan | Doc terkait |
| --- | --- | --- | --- |
| 1 | Edit Profil | `EditProfilScreen` → `fetchProfile` / `updateProfile` | [`membership.md`](membership.md) |
| 2 | Ganti Password | `GantiPasswordScreen` | [`authenticator.md`](authenticator.md) (2FA terpisah) |
| 3 | Notifikasi | `NotifikasiScreen` → komunitas/aktivitas | [`komunitas.md`](komunitas.md), [`aktivitas.md`](aktivitas.md) |
| 4 | Ganti Role Aktif | `switchRole` → `POST /api/auth/identity` | [`membership.md`](membership.md) |
| 5 | Ajukan Role Tambahan | `PilihRoleScreen` tanpa logout | [`membership.md`](membership.md) |
| 6 | Ganti Koloni | `joinKoloni` → butuh persetujuan ratu tujuan | [`koloni.md`](koloni.md) |
| 7 | Validasi Ratu | `RatuScreen` → antrean produk | [`validasi-produk.md`](validasi-produk.md) |
| 8 | Jejaring Koloni | `NetworkScreen` | [`jejaring-koloni.md`](jejaring-koloni.md) |
| 9 | Buat Koloni Baru | `CreateKoloniScreen`; membership `pending`, founder menjadi `ratu` hanya setelah approval admin (ADR-002 §11.1) | [`koloni.md`](koloni.md) |
| 10 | Kurasi Mega | **Bersyarat** koloni `mega_lokalkaryabakti` → `MegaScreen` | [`kurasi-mega.md`](kurasi-mega.md) |
| 11 | Sesi terverifikasi Odoo | `checkSession()` → `GET /api/auth/session` | [`../API-SESSION-TENANT.md`](../API-SESSION-TENANT.md) |
| 12 | Isi keranjang | `CartScreen` | [`katalog-koloni.md`](katalog-koloni.md), [`katalog-jastip.md`](katalog-jastip.md) |
| 13 | Namlah Web | Baris informasi (bukan tombol); versi build mengikuti [`../VERSIONS.md`](../VERSIONS.md) | [`../VERSIONS.md`](../VERSIONS.md) |
| 14 | Data & privasi | Dialog penjelasan cookie/Keystore | [`../API-SESSION-TENANT.md`](../API-SESSION-TENANT.md) |
| 15 | Hapus data lokal | `cart.clear()` + `clearLocalSessionData()` + `SavedAccountsService().clear()` | — |

## 3. Arsitektur (alur data)

```text
UI widget (AkunScreen)
  → ApiClient.fetchProfile / updateProfile → GET|PATCH /api/account/profile
  → ApiClient.checkSession                 → GET /api/auth/session + GET /api/auth/identity
  → ApiClient.switchRole                   → POST /api/auth/identity
  → ApiClient.joinKoloni                   → POST /api/colonies/<code>/join
  → ApiClient.clearLocalSessionData        → (lokal: cookie/keranjang, bukan route)
  → namlah_api/controllers/{misc,auth,colonies}.py
  → res.users / res.partner + membership role & koloni
  → tidak ada layanan eksternal
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/akun_screen.dart:195-339,440-504` | daftar submenu + switcher |
| Klien profil | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:8-39` | `fetchProfile`, `updateProfile` |
| Klien sesi/role/koloni | `fase1_parity.dart:281-294,298-319,335-354`; `namlah_api.dart:163-187` | `switchRole`, `joinKoloni`, `checkSession` |
| Klien lokal | `packages/namlah_shared/lib/src/api_client_base.dart:75` | `clearLocalSessionData` |
| Route | `GET /api/account/profile` | `peran=['member'], scope=['koloni']`, `misc.py:318` |
| Route | `PATCH /api/account/profile` | `misc.py:337` |
| Route | `GET /api/auth/session` | `auth.py:189` (tidak pernah 401) |
| Route | `GET /api/auth/identity` | `auth.py:206` |
| Route | `POST /api/auth/identity` | `auth.py:230`, ganti role aktif |
| Route | `POST /api/colonies/<string:koloni_code>/join` | `colonies.py:792`, statuses `pending` sampai disetujui ratu |
| Controller | `namlah_api/controllers/{misc,auth,colonies}.py` | guard deny-by-default + scope koloni |
| Model | `res.users`, `res.partner`, membership role/koloni | ACL berbasis koloni aktif (`hr.department` + kode + membership `active`); `company` hanya transitional (ADR-002 §11.1) |
| Eksternal | tidak ada | — |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/account/profile` | sesi | `ok`, `profile` | `401/403` |
| `PATCH /api/account/profile` | `displayName`, `namaSapaan`, `phone`, `image` | `ok` | `403`, validasi field |
| `GET /api/auth/session` | sesi | `authenticated`, `user`, `verified`, `expiresAt` | selalu `200` (bukan 401) |
| `GET /api/auth/identity` | sesi | `ok`, `name`, `login`, `uid`, `roleCodes`, memberships | `403` |
| `POST /api/auth/identity` | `roleCode` | `ok`, lalu `checkSession()` | `403` role tanpa membership |
| `POST /api/colonies/<code>/join` | `koloniCode` di path | `ok`, `pending`, `request` | `403`, koloni tidak ditemukan |
| `clearLocalSessionData()` | lokal | cookie/keranjang/akun tersimpan dihapus | tidak ada (lokal) |

> Angka versi build yang tampil di UI (`akun_screen.dart:316`) tidak disalin ke doc ini; rujuk [`../VERSIONS.md`](../VERSIONS.md).

## 5. Prasyarat & konfigurasi

- Seed/data minimum: akun dengan minimal satu membership `active` (fee/course/approval terpenuhi) & koloni aktif; untuk `Kurasi Mega` perlu `koloniCode='mega_lokalkaryabakti'`.
- Parameter `ir.config_parameter`: konfigurasi sesi/tenant umum (nama saja; nilai tidak dicantumkan di sini).
- Layanan eksternal: tidak ada. Kredensial “Ingat saya” disimpan terenkripsi di Keystore perangkat (`akun_screen.dart:322`).

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/akun_screen.dart:195-339,440-504` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:8-39,281-354`; `namlah_api.dart:163-187` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/misc.py:318,337`; `auth.py:189,206,230`; `colonies.py:792` |
| Commit terakhir terkait | tidak tersedia (workspace bukan git repo) |
| Status | teruji sebagian |
| Smoke test | 2026-11-27 (read-only, akun admin; lihat [MENU-SMOKE](../MENU-SMOKE-2026-11-27.md)) — `auth/session`, `auth/identity`, `roles` OK; ubah role/profil dan join koloni belum diuji. |

## 7. Gap, risiko & keputusan owner

- Gap: `Kurasi Mega` muncul hanya berdasarkan `koloniCode` di identitas (`akun_screen.dart:274-283`), sementara handler `colonies.py:1118,1151` hanya memakai guard `is_ratu_or_admin` tanpa memeriksa koloni Mega. `../Perencanaan-Lokalmart.md:220` menyatakan tulisan mega hanya PIC Nasional — perlu verifikasi kewenangan.
- Gap: Submenu `Namlah Web` adalah baris informasi statis, bukan tombol; jangan dianggap sebagai route/plugin tersendiri.
- Risiko: `Ganti Koloni` membuat permintaan menunggu persetujuan ratu (`akun_screen.dart:498-503`); pengguna tetap di koloni lama sampai disetujui.
- Risiko: `Hapus data lokal` tidak menghapus data server; teks dialog sudah menjelaskan cakupan (`akun_screen.dart:331`).
- Perlu keputusan owner: Apakah syarat `Kurasi Mega` cukup berupa koloni aktif atau harus difaktorkan juga peran PIC Nasional? Selaraskan dengan [`kurasi-mega.md`](kurasi-mega.md).

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua` role → kartu identitas & daftar submenu tampil tanpa error.
- [ ] Empty state tampil bila hanya satu role / keranjang kosong.
- [ ] Aksi utama berhasil: edit profil tersimpan; ganti role aktif → mode aplikasi berubah; ajukan pindah koloni → status `pending`.
- [ ] `Kurasi Mega` hanya tampil di koloni `mega_lokalkaryabakti` dan tidak tampil di koloni lain.
- [ ] Sesi terverifikasi dapat dicek ulang; hapus data lokal menghapus cookie/keranjang/akun tersimpan.
- [ ] Origin/role jahat ditolak (`403`) saat mencoba ganti role/validasi/profil orang lain.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md) — status `Akun Saya` & catatan ±13 submenu.
- [`../API-SESSION-TENANT.md`](../API-SESSION-TENANT.md) — sesi, tenant, dan batas 2FA.
- [`../VERSIONS.md`](../VERSIONS.md) — versi build (angka tidak disalin ke doc ini).
- [`../Perencanaan-Lokalmart.md`](../Perencanaan-Lokalmart.md) — keputusan PIC Nasional untuk mega-katalog.
- [`authenticator.md`](authenticator.md), [`kurasi-mega.md`](kurasi-mega.md), [`validasi-produk.md`](validasi-produk.md), [`membership.md`](membership.md).
