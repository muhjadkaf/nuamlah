# `CreateKoloniScreen` — Doc Layar

> Menu induk: [`../menus/akun-saya.md`](../menus/akun-saya.md) / [`../menus/koloni.md`](../menus/koloni.md)
> File UI: `apps/namlah_app/lib/screens/create_koloni_screen.dart`
> Status: `API lengkap, belum diuji live`
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `CreateKoloniScreen` |
| File | `apps/namlah_app/lib/screens/create_koloni_screen.dart` |
| Menu induk | Akun Saya / Koloni |
| Dipanggil dari | `akun_screen.dart:272`; `koloni_admin_screen.dart:446` (mode normal); `toko_screen.dart:168`, `network_screen.dart:154`, `pustaka_screen.dart:1152`, `iot_screen.dart:1088`, dan lain-lain dengan `selectionMode: true` |
| Argumen routed | `selectionMode: bool` (default `false`) — `create_koloni_screen.dart:10-15` |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppHeroBanner` “Buat Koloni Baru”; judul + keterangan “disetujui otomatis. Anda menjadi Ratu Semut koloni baru.”; form enam field: nama founder, nomor WhatsApp, nama koloni, kecamatan/wilayah, email founder (opsional), dan password portal; tombol “Buat Koloni →” (`create_koloni_screen.dart:87-167`).
- **Aksi pengguna:** validasi form (nama ≥ 2, WA ≥ 8 digit, koloni/kecamatan ≥ 3, password ≥ 8); kirim; bila `selectionMode`, kembali dengan `koloniCode` ke dropdown asal; bila normal, login otomatis lalu masuk `HomeShell`.
- **Empty/error state:** validasi inline `TextFormField.validator`; teks error merah bila `result.ok == false`; bila koloni berhasil dibuat tetapi login awal gagal, pesan menyertakan `koloniCode` yang sudah dibuat; tombol dinonaktifkan saat `_busy` (`create_koloni_screen.dart:45-84,149-159`).

## 3. Alur data

```text
CreateKoloniScreen._submit (create_koloni_screen.dart:45-84)
  → ApiClient.createKoloni(...) (fase2_validasi_kurasi.dart:464-504)
  → POST /api/koloni/create
  → semut.koloni_create (semut.py:370-395)
  → res.partner koloni + res.partner founder (semut.py:419-450)
  → res.users portal + x_namlah.membership role 'ratu' (semut.py:452-466)
  → (mode normal) ApiClient.login(portalLogin/semutId, password) (api_client_base.dart:180-190)
  → POST /api/auth/login → checkSession → HomeShell
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/create_koloni_screen.dart:21-84,87-167` | `_formKey`, enam `TextEditingController`, `_busy`, `_error` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase2_validasi_kurasi.dart:464-504` | `DioException` → `(ok: false, error: ...)` |
| Route | `POST /api/koloni/create`; lanjutan `POST /api/auth/login` | create `peran=['ratu','admin'], scope=['koloni']`; login `peran=['public']` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/semut.py:370-466` | rate limit 2 per jam (`:373-375`); validasi 400; OTP email opsional/non-fatal |
| Model | `res.partner`, `res.users`, `x_namlah.membership` (`semut.py:419-466`) | founder diberi `x_role_code='ratu'` dan membership aktif |
| Eksternal | tidak ada (OTP email opsional) | kredensial tidak disimpan di dokumen |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `founderName` | `_founder` | ya | 2–80 karakter di server |
| `founderPhone` | `_phone` | ya | minimal 8 digit setelah digit non-angka dibuang |
| `founderEmail` | `_email` | tidak | dikirim null bila kosong |
| `koloniName` | `_koloni` | ya | 3–90 karakter di server |
| `kecamatan` | `_kecamatan` | ya | 3–80 karakter di server |
| `password` | `_password` | ya | 8–72 karakter di server; dipakai lagi untuk login awal |
| `selectionMode` | argumen konstruktor | tidak | `true` → `Navigator.pop(koloniCode)` tanpa mengganti sesi |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/create_koloni_screen.dart:10-15,45-84,105-159` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase2_validasi_kurasi.dart:455-504`; `api_client_base.dart:180-190` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/semut.py:370`; `auth.py:95`; `scripts/api_route_inventory.json` → keduanya ada |
| Smoke test | `belum ada` — `POST /api/koloni/create` dan `POST /api/auth/login` (selain uji origin jahat) tidak termasuk 46 endpoint read-only 2026-11-27 (`Docs/MENU-SMOKE-2026-11-27.md:23-74`) |

## 6. Gap & referensi

- Gap/risiko: launcher Akun Saya menampilkan submenu ini tanpa pemeriksaan role di UI (`akun_screen.dart:272`), sementara backend membatasi create ke `ratu`/`admin` (`semut.py:370-371`); pengguna biasa akan menerima `403`. Auto-login setelah pembuatan dan pembuatan portal user belum diuji live. `429` dapat muncul bila pembuatan terlalu sering; jangan klaim email founder terkirim karena OTP bersifat non-fatal.
- Referensi: [`../menus/akun-saya.md`](../menus/akun-saya.md), [`../menus/koloni.md`](../menus/koloni.md), [`auth-gate.md`](auth-gate.md), `packages/namlah_shared/lib/src/namlah_api_parts/api_contract.dart:600-616`.
