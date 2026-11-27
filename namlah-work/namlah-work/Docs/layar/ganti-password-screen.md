# `GantiPasswordScreen` — Doc Layar

> Menu induk: [`../menus/akun-saya.md`](../menus/akun-saya.md)
> File UI: `apps/namlah_app/lib/screens/ganti_password_screen.dart`
> Status: API lengkap, belum diuji live
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `GantiPasswordScreen` |
| File | `apps/namlah_app/lib/screens/ganti_password_screen.dart` |
| Menu induk | `Akun Saya` |
| Dipanggil dari | `apps/namlah_app/lib/screens/akun_screen.dart:208` (submenu "Ganti Password") |
| Argumen routed | tidak ada |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppHeroBanner` "Ganti Password" dengan tombol kembali dan satu kartu berisi tiga `TextFormField`: password saat ini, password baru, konfirmasi password baru; masing-masing punya ikon tampil/sembunyikan (`ganti_password_screen.dart:66-169`).
- **Aksi pengguna:** mengetik password, menekan "SIMPAN PASSWORD" atau `TextInputAction.done`; validasi klien: current wajib, baru minimal 8 karakter dan berbeda dari lama, konfirmasi harus sama.
- **Empty/error state:** pesan error dari server tampil dalam kotak merah; tombol berubah spinner saat `_saving`; sukses menampilkan SnackBar "Password berhasil diganti." lalu `Navigator.pop()`. Kredensial tidak pernah ditampilkan atau dicatat di doc ini.

## 3. Alur data

```text
GantiPasswordScreen._save
  → ApiClient.changePassword(currentPassword, newPassword)
  → POST /api/auth/change-password
  → NamlahAuth2.change_password (auth2.py:125)
  → res.users.password (verifikasi password lama di server)

setelah error == null
  → SavedAccountsService.updatePasswordFor(login, newPassword)
  → tanpa API/Odoo: penyimpanan lokal akun (Keystore) pada perangkat
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/ganti_password_screen.dart:38-63,91-155` | validasi & submit |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/auth_pin.dart:117-131`; `packages/namlah_shared/lib/src/api_contract.dart:195` | mengembalikan pesan error atau `null` |
| Route | `POST /api/auth/change-password` | deklarasi `peran=['public'], scope=['public']`, tetapi handler mewajibkan sesi aktif |
| Controller | `namlah-odoo-addons/namlah_api/controllers/auth2.py:125` | validasi panjang 8-72, password lama benar |
| Model | `res.users` | `write({'password': new})`; akun tersimpan disinkronkan lokal |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `currentPassword` | `_current.text` | ya | diverifikasi server; salah → `401` |
| `newPassword` | `_baru.text` | ya | 8-72 karakter, berbeda dari yang lama |
| konfirmasi | `_konfirmasi.text` | ya | hanya divalidasi klien, tidak dikirim |
| `login` | `context.read<ApiClient>().identity?.login` | tidak | dipakai untuk memperbarui akun tersimpan lokal |
| `_saving`, `_error`, `_obscureCurrent`, `_obscureBaru`, `_obscureKonfirmasi` | state lokal | — | `_saving` menonaktifkan tombol |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/ganti_password_screen.dart:10-27,38-63,65-169` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/auth_pin.dart:117-131`; sinkronisasi lokal `apps/namlah_app/lib/saved_accounts.dart:140` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/auth2.py:125` (cross-check `scripts/api_route_inventory.json`) |
| Smoke test | `belum ada` — `POST /api/auth/change-password` tidak masuk smoke read-only 2026-11-27; write belum diuji |

## 6. Gap & referensi

- Gap/risiko: deklarasi route memakai `peran=['public'], scope=['public']` sementara handler menolak tanpa sesi (`auth2.py:125-128`); perlu verifikasi apakah deklarasi guard perlu dirapikan. Perubahan password mengubah juga akun tersimpan di perangkat; bila sinkronisasi lokal gagal, `SnackBar`/`pop()` tetap berjalan (`ganti_password_screen.dart:47-57`) — perlu verifikasi penanganannya. 2FA/authenticator adalah menu terpisah.
- Referensi: [`../menus/akun-saya.md`](../menus/akun-saya.md), [`../menus/authenticator.md`](../menus/authenticator.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
