# `StatusPermintaanScreen` — Doc Layar

> Menu induk: [`../menus/akun-saya.md`](../menus/akun-saya.md)
> File UI: `apps/namlah_app/lib/screens/status_permintaan_screen.dart`
> Status: teruji sebagian
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `StatusPermintaanScreen` |
| File | `apps/namlah_app/lib/screens/status_permintaan_screen.dart` |
| Menu induk | `Akun Saya` (lanjutan alur "Ajukan Role Tambahan") |
| Dipanggil dari | `onboarding_screen.dart:566` (`PilihRoleScreen._pick` setelah `applyRole` berhasil) |
| Argumen routed | `roleCode: String?` — dipakai hanya sebagai teks subtitle "Pengajuan role <roleCode>" (`:137`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppHeroBanner` "Status Pengajuan"; emoji ⏳/✅/❌ dan judul `Menunggu Validasi` / `Role Aktif` / `Pengajuan Ditolak` (`:100-116`); kartu tiga langkah `Dibuat`, `Divalidasi Ratu`, `Role aktif` dengan ikon mengikuti status (`:132-151`); tombol `Kembali ke Beranda` (`:153-158`).
- **Aksi pengguna:** tidak ada tombol persetujuan di layar ini — status dipolling otomatis tiap 5 detik via `Timer.periodic` (`:29-33`). Bila `approved`, timer dibatalkan, `checkSession()` dipanggil, SnackBar "Role baru aktif. Mode aplikasi berubah.", lalu `pushReplacement` ke `HomeShell` (`:65-70`). Bila `rejected`, timer dibatalkan dan pesan penolakan ditampilkan (`:71-74`).
- **Empty/error state:** teks penjelas menyebut task koloni dan pengecekan tiap 5 detik (`:113`); setelah 3 kali gagal, banner `wifi_off` "Belum bisa memeriksa status ($_failures kali gagal)…" muncul (`:118-131`). `_status` awal `pending`.

## 3. Alur data

```text
_StatusPermintaanScreenState._poll (Tiap 5 detik)
  → ApiClient.fetchMyRoleRequests
  → GET /api/roles
  → NamlahRoles.roles_list (roles.py:158)
  → project.task (x_namlah_template_code = role, x_namlah_proof_status)
  → status = approved | rejected | pending

_StatusPermintaanScreenState._poll (status approved)
  → ApiClient.checkSession
  → GET /api/auth/session
  → NamlahAuthApi.session_info (auth.py:189)
  → identity/role baru → HomeShell

Keputusan Ratu (DI LUAR layar ini):
  → POST /api/roles/task/<task_id>/decide
  → roles.py:345 → project.task.namlah_submit_proof
  → x_namlah_proof_status = approved/rejected
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/status_permintaan_screen.dart:28-80,95-166` | Polling 5 detik; tidak memanggil endpoint keputusan |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:201-220`; `namlah_api.dart:163` | `fetchMyRoleRequests`, `checkSession` |
| Route | `GET /api/roles`, `GET /api/auth/session` | Parallel dengan `POST /api/roles/apply` dari layar sebelumnya |
| Controller | `namlah-odoo-addons/namlah_api/controllers/roles.py:158-181,345-390`; `auth.py:189` | `roles_list(mine)` membatasi ke `x_namlah_semut_id` actor |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `roleCode` | argumen dari `onboarding_screen.dart:566` | tidak | Hanya label tampilan; tidak menentukan filter API |
| `result.tasks` | `GET /api/roles` | ya | Dicari `x_namlah_proof_status` `approved`/`rejected`/`pending` (`:46-53`) |
| `result.memory` | `GET /api/roles` | tidak | Fallback status dari entri lokal; route saat ini mengembalikan `memory: []` (`roles.py:180`) |
| `_status` | state lokal, awal `pending` (`:24`) | ya | Menentukan emoji, judul, dan aksi approved/rejected |
| `_failures` | penghitung kegagalan `_poll` (`:26,75-79`) | ya | Banner muncul setelah `>= 3` |
| `_timer` | `Timer.periodic(Duration(seconds: 5))` (`:32`) | ya | Dibatalkan di `dispose` dan saat status final |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/status_permintaan_screen.dart:13-80,95-166` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/roles.py:158`; `auth.py:189` |
| Smoke test | `2026-11-27 (read-only, teruji sebagian)` — `GET /api/roles` dan `auth/session` OK; alur `applyRole` → persetujuan Ratu → `checkSession` belum diuji |

## 6. Gap & referensi

- Gap/risiko: fallback `result.memory` saat ini tidak pernah terisi oleh backend (`roles.py:158-181` mengembalikan `memory: []`), sehingga status bergantung penuh pada task Odoo. Tidak ada tombol batal/ajukan ulang di layar; pengguna harus kembali ke beranda. Setiap 5 detik layar melakukan request tanpa backoff selain penghitung `_failures`, sehingga kegagalan jaringan terus mencoba. Status `approved` mengganti seluruh halaman dengan `HomeShell`, bukan pop kembali ke alur sebelumnya.
- Referensi: [`../menus/akun-saya.md`](../menus/akun-saya.md), [`onboarding-screen.md`](onboarding-screen.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
