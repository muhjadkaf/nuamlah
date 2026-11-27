# `EditProfilScreen` — Doc Layar

> Menu induk: [`../menus/akun-saya.md`](../menus/akun-saya.md)
> File UI: `apps/namlah_app/lib/screens/edit_profil_screen.dart`
> Status: API lengkap, belum diuji live
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `EditProfilScreen` |
| File | `apps/namlah_app/lib/screens/edit_profil_screen.dart` |
| Menu induk | `Akun Saya` |
| Dipanggil dari | `apps/namlah_app/lib/screens/akun_screen.dart:90,200`; `apps/namlah_app/lib/customer/customer_account_screen.dart:80` |
| Argumen routed | tidak ada |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppHeroBanner` "Edit Profil", avatar (initials atau foto dari data URI), tombol "Ganti Foto", field nama lengkap, nama sapaan, email (nonaktif), nomor HP/WhatsApp, serta tombol "Simpan Perubahan" (`edit_profil_screen.dart:147-399`).
- **Aksi pengguna:** memilih foto dari galeri (`image_picker`, maks. 1024 px, kualitas 70, batas 400 KB) lalu dikodekan sebagai `data:image/jpeg;base64,...`; mengubah field; menekan Simpan; ikon "Akun" kembali ke akun via `HomeShellScope`.
- **Empty/error state:** spinner saat memuat; `_loadFailed` menampilkan "Profil gagal dimuat" + "Coba lagi" dan menyimpan diblokir; error validasi/respons ditampilkan merah di dalam form; sukses memunculkan SnackBar lalu `pop()`.

## 3. Alur data

```text
EditProfilScreen._load
  → ApiClient.fetchProfile()
  → GET /api/account/profile
  → NamlahMisc.profile_get (misc.py:318)
  → res.partner (name, x_namlah_nama_sapaan, phone, image_128)

EditProfilScreen._save
  → ApiClient.updateProfile(displayName, namaSapaan, phone, image)
  → PATCH /api/account/profile
  → NamlahMisc.profile_update (misc.py:337)
  → res.partner (name, x_namlah_nama_sapaan, phone, image_1920)

setelah ok == true
  → ApiClient.checkSession()
  → GET /api/auth/session + GET /api/auth/identity
  → NamlahAuth.session_info / identity (auth.py:189,206)
  → res.users + res.partner + membership (identity lokal diperbarui)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/edit_profil_screen.dart:50-68,70-102,104-144` | muat, pilih foto, simpan |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:8-20,22-44`; `packages/namlah_shared/lib/src/namlah_api.dart:163-187` | `fetchProfile`, `updateProfile`, `checkSession` |
| Route | `GET /api/account/profile` · `PATCH /api/account/profile` · `GET /api/auth/session` · `GET /api/auth/identity` | `peran=['member'], scope=['koloni']` untuk profil |
| Controller | `namlah-odoo-addons/namlah_api/controllers/misc.py:318,337`; `auth.py:189,206` | validasi nama/telepon/foto di handler |
| Model | `res.partner`, `res.users` | foto disimpan sebagai data URI pada `image_1920` |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `displayName` | `_name.text.trim()` | ya | minimal 2 karakter (validasi klien & server 2-80) |
| `namaSapaan` | `_sapaan.text.trim()` | tidak | maksimal 80 karakter |
| `phone` | `_phone.text.trim()` | tidak | server memerlukan 8-16 digit bila dikirim |
| `image` | `_imageDataUri` | tidak | `null` bila tidak ada foto baru; batas klien 400 KB |
| `email` | `api.identity?.login` | tidak | field tampilan saja, `enabled: false`, tidak dikirim |
| `_loading`, `_loadFailed`, `_saving`, `_error`, `_imageDataUri` | state lokal | — | Simpan diblokir bila profil gagal dimuat |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/edit_profil_screen.dart:14-19,50-144,215-394` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:8-44`; `packages/namlah_shared/lib/src/api_contract.dart:295` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/misc.py:318,337`; `auth.py:189,206` (cross-check `scripts/api_route_inventory.json`) |
| Smoke test | `belum ada` — `GET /api/account/profile` dan `PATCH /api/account/profile` tidak tercantum dalam smoke read-only 2026-11-27; write belum diuji |

## 6. Gap & referensi

- Gap/risiko: `fetchProfile()` mengembalikan `null` untuk semua kegagalan sehingga klien tidak membedakan `401/403` dari gangguan jaringan (`fase1_parity.dart:17-19`). Data URI foto berukuran besar dikirim utuh lewat `PATCH`; perlu verifikasi batas payload proxy. Doc induk `Akun Saya` berstatus `API lengkap, teruji live` berdasarkan route sesi, bukan profil; jangan menurunkan status smoke profil dari situ.
- Referensi: [`../menus/akun-saya.md`](../menus/akun-saya.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md), [`../API-SESSION-TENANT.md`](../API-SESSION-TENANT.md).
