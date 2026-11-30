# `CreateKoloniScreen` — Doc Layar

> Menu induk: [`../menus/akun-saya.md`](../menus/akun-saya.md) / [`../menus/koloni.md`](../menus/koloni.md)
> File UI: `apps/namlah_app/lib/screens/create_koloni_screen.dart`
> Status: `API pending + validasi admin Namlah (ADR-002 D5), belum diuji live`
> Review terakhir: 2026-11-30

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `CreateKoloniScreen` |
| File | `apps/namlah_app/lib/screens/create_koloni_screen.dart` |
| Menu induk | Akun Saya / Koloni |
| Dipanggil dari | `akun_screen.dart:272`; `koloni_admin_screen.dart:446` (mode normal); `toko_screen.dart:168`, `network_screen.dart:154`, `pustaka_screen.dart:1152`, `iot_screen.dart:1088`, dan lain-lain dengan `selectionMode: true` |
| Argumen routed | `selectionMode: bool` (default `false`) — `create_koloni_screen.dart:11-15` |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppHeroBanner` “Buat Koloni Baru”; judul + keterangan “menunggu validasi admin Namlah. Akses Ratu aktif setelah persetujuan.”; form enam field: nama founder, nomor WhatsApp, nama koloni, kecamatan/wilayah, email founder (opsional), dan password portal; tombol “Ajukan Koloni →” (`create_koloni_screen.dart:110,161-165`).
- **Aksi pengguna:** validasi form (nama ≥ 2, WA ≥ 8 digit, koloni/kecamatan ≥ 3, password ≥ 8); kirim; bila `selectionMode`, kembali dengan `koloniCode` ke dropdown asal; bila normal, tampilkan SnackBar sukses **menunggu validasi** lalu kembali — **tidak ada auto-login / HomeShell**, karena founder masih member dan membership masih pending (`create_koloni_screen.dart:45-90`).
- **Empty/error state:** validasi inline `TextFormField.validator`; teks error merah bila `result.ok == false`; tombol dinonaktifkan saat `_busy`. Response dibaca dari `api.createKoloni(...)` yang bertipe (`status`, `approvalRequired`, `message`, `membershipId`, `departmentId`) agar pesan sukses sesuai status (`create_koloni_screen.dart:52-81`).

## 3. Alur data

```text
CreateKoloniScreen._submit (create_koloni_screen.dart:45-90)
  → api.createKoloni(...) — kontrak bertipe di namlah_shared (create_koloni_screen.dart:52)
  → POST /api/koloni/create
  → semut.koloni_create (semut.py:372-534)
  → res.partner koloni (role 'koloni') + res.partner founder (role 'member', belum Ratu) (semut.py:459-490)
  → hr.department draft + active=False bila tersedia (semut.py:492-507)
  → res.users dengan base.group_portal saja; belum ada grup member/Ratu Namlah (semut.py:509-514)
  → membership pending: request_koloni dinamis atau fallback pending (semut.py:516-567)
  → response status='pending', approvalRequired=true (semut.py:587-600)
  → (normal) SnackBar menunggu validasi + maybePop(); TANPA login otomatis
  → admin Namlah approve → department aktif, role/QR founder diterbitkan
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/create_koloni_screen.dart:10-175` | `_formKey`, enam `TextEditingController`, `_busy`, `_error` |
| Klien | `apps/namlah_app/lib/screens/create_koloni_screen.dart:52`; `packages/namlah_shared/lib/src/namlah_api_parts/fase2_validasi_kurasi.dart:455-520` | `ApiClient.createKoloni(...)` bertipe; `api_contract.dart:711-737` dan implementasi shared sudah mengekspos `status`, `approvalRequired`, `membershipId`, `departmentId`, `message` |
| Route | `POST /api/koloni/create` | `peran=['ratu','admin']`, `scope=['koloni']`; tidak ada lagi login lanjutan di layar ini |
| Controller | `namlah-odoo-addons/namlah_api/controllers/semut.py:372-534` | rate limit 2/jam (`:378-380`); validasi 400; OTP email opsional/non-fatal |
| Model | `res.partner`, `hr.department`, `res.users`, `x_namlah.membership` (`semut.py:459-578`) | user portal tanpa grup peran Namlah; membership `pending`; department `draft`; role Ratu/QR hanya setelah approve admin |
| Eksternal | tidak ada (OTP email opsional) | kredensial tidak disimpan di dokumen |

### Kontrak response `POST /api/koloni/create`

| Field | Nilai/contoh | Catatan |
| --- | --- | --- |
| `ok` | `true` | dari `json_ok` |
| `status` | `'pending'` | status pengajuan koloni |
| `approvalRequired` | `true` | wajib validasi admin Namlah |
| `message` | “Pengajuan koloni diterima. Admin Namlah akan memvalidasi; …” | dipakai SnackBar di UI |
| `membershipId` | int / `false` | id membership `pending` |
| `departmentId` | int / `false` | `hr.department` draft; `false` bila model/field belum tersedia |
| `koloniCode` | `koloni_<slug>` | kode unik koloni |
| `partnerId` | int | partner founder |
| `userId` | int | user portal (`base.group_portal`); belum ada grup member/Ratu Namlah sampai approve |
| `semutId` | `SMT-XXXX1234` | Semut-ID founder (belum memberi role) |
| `emailSent` | bool | OTP verifikasi email; `false` bila email kosong/gagal |
| `koloniPartnerId` | int | partner koloni (kompatibilitas) |
| `portalLogin` | string | kompatibilitas; tidak dipakai auto-login |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `founderName` | `_founder` | ya | 2–80 karakter di server |
| `founderPhone` | `_phone` | ya | minimal 8 digit setelah digit non-angka dibuang |
| `founderEmail` | `_email` | tidak | dikirim null bila kosong |
| `koloniName` | `_koloni` | ya | 3–90 karakter di server |
| `kecamatan` | `_kecamatan` | ya | 3–80 karakter di server |
| `password` | `_password` | ya | 8–72 karakter di server; disimpan untuk user member terbatas |
| `latitude` / `longitude` | klien lain / default server | tidak | diteruskan ke `request_koloni`; default `-8.173` / `113.697` |
| `selectionMode` | argumen konstruktor | tidak | `true` → `Navigator.pop(koloniCode)` tanpa mengganti sesi |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/create_koloni_screen.dart:45-90,110,161-165` |
| Klien | `apps/namlah_app/lib/screens/create_koloni_screen.dart:52`; `packages/namlah_shared/lib/src/namlah_api_parts/fase2_validasi_kurasi.dart:455-520`; `dart analyze` 3 file → No issues found |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/semut.py:370`; `auth.py:95`; `scripts/api_route_inventory.json` → keduanya ada |
| Ujian statis | `namlah-odoo-addons/namlah_api/tests/test_koloni_create.py` — uji tanpa DB live: tidak ada `x_status='active'`/group ratu di `koloni_create`, kontrak pending, copy UI tanpa “disetujui otomatis”, UI memakai `api.createKoloni` (bukan `api.dio`), kontrak shared lengkap. Copy launcher `Akun Saya` juga tidak lagi menyatakan founder otomatis menjadi Ratu. |
| Smoke test | `belum ada` — `POST /api/koloni/create` tidak termasuk 46 endpoint read-only 2026-11-27 (`Docs/MENU-SMOKE-2026-11-27.md:23-74`) |

## 6. Gap & referensi

- Gap/risiko: launcher Akun Saya menampilkan submenu ini tanpa pemeriksaan role di UI (`akun_screen.dart:272`), sementara backend membatasi create ke `ratu`/`admin` (`semut.py:370-371`); pengguna biasa akan menerima `403`. `429` dapat muncul bila pembuatan terlalu sering; jangan klaim email founder terkirim karena OTP bersifat non-fatal.
- Auto-login dan portal role Ratu **sengaja dihapus** dari layar ini (ADR-002 D5). Kontrak `ApiClient.createKoloni` di `namlah_shared` sudah disinkronkan: `status`, `approvalRequired`, `membershipId`, `departmentId`, `message` ikut dikembalikan, sehingga layar tidak lagi membaca `ApiClient.dio` langsung.
- `request_koloni` dipanggil secara dinamis (`getattr`) agar tidak menambah depend modul; bila belum tersedia, controller memakai fallback membership `pending`. Test statis di atas dijalankan dengan `python -m unittest discover -s namlah-odoo-addons/namlah_api/tests -p 'test_koloni_create.py'`; tidak menyentuh Odoo/DB live.
- Referensi: [`../menus/akun-saya.md`](../menus/akun-saya.md), [`../menus/koloni.md`](../menus/koloni.md), [`auth-gate.md`](auth-gate.md), `packages/namlah_shared/lib/src/namlah_api_parts/api_contract.dart:711-737`.
