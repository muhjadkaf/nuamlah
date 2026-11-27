# `CompleteProfileScreen` — Doc Layar

> Menu induk: [`../menus/akun-saya.md`](../menus/akun-saya.md)
> File UI: `apps/namlah_app/lib/screens/complete_profile_screen.dart`
> Status: `teruji sebagian`
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `CompleteProfileScreen` |
| File | `apps/namlah_app/lib/screens/complete_profile_screen.dart` |
| Menu induk | Akun Saya (onboarding sesi) |
| Dipanggil dari | `auth_gate.dart:66-68` (sesi valid, bukan `ratu`/`admin`, tanpa `semutId` atau `koloniCode`) |
| Argumen routed | tidak ada; nama/koloni dibaca dari `ApiClient.identity` (`complete_profile_screen.dart:32-34`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** `Scaffold` bermain `bug_report_rounded`, judul “Akun Anda belum jadi Semut”, penjelasan singkat, kartu tiga langkah (hubungi Ratu Koloni → terima Semut-ID/Koloni → tekan Segarkan), tombol “Saya sudah jadi Semut — Segarkan”, tombol “Keluar (login dengan akun yang benar)”, serta baris koloni/nama terdaftar (`complete_profile_screen.dart:35-128`).
- **Aksi pengguna:** “Segarkan” memanggil ulang `checkSession()` dan, bila berhasil, membuka `AuthGate` dengan `pushAndRemoveUntil`; “Keluar” memanggil `logout()` lalu membuka `LoginScreen`.
- **Empty/error state:** bukan halaman error; bila sesi tidak valid saat refresh, SnackBar “Sesi Anda belum valid. Login ulang dulu.” dan layar tetap tampil. Baris koloni menampilkan “Semoga segera mendapat Semut-ID!” bila `koloniCode` kosong (`complete_profile_screen.dart:14-27,108-120`).

## 3. Alur data

```text
AuthGate → CompleteProfileScreen (auth_gate.dart:66-68)

CompleteProfileScreen._refresh (complete_profile_screen.dart:14-22)
  → ApiClient.checkSession() (namlah_api.dart:163-235)
  → GET /api/auth/session → GET /api/auth/identity
  → NamlahAuth.session_info / identity (auth.py:189,206)
  → res.users + x_namlah.membership
  → AuthGate → HomeShell / layar ini lagi

CompleteProfileScreen._logout (complete_profile_screen.dart:24-28)
  → ApiClient.logout() (api_client_base.dart:212-223)
  → POST /api/auth/logout + clearLocalSessionData() [lokal]
  → LoginScreen
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/complete_profile_screen.dart:9-34,35-128` | tidak ada form input Semut-ID |
| Klien | `packages/namlah_shared/lib/src/namlah_api.dart:163-235`; `api_client_base.dart:180-190,212-223` | `login()` juga dipakai di layar login, bukan di sini |
| Route | `GET /api/auth/session`, `GET /api/auth/identity`, `POST /api/auth/logout` | logout `peran=['public']`; session/identity tidak pernah/terkadang 403 sesuai handler |
| Controller | `namlah-odoo-addons/namlah_api/controllers/auth.py:179-186,189-228` | `logout_route` memanggil `logout(request.session)` |
| Model | `res.users`, `res.partner`, `x_namlah.membership` (`auth.py:209-227`) | perubahan keanggotaan dilakukan Ratu/admin di sisi server |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `identity.name` | `ApiClient.identity` | tidak | ditampilkan bila tidak kosong |
| `identity.koloniCode` | `ApiClient.identity` | tidak | ditampilkan bila sudah terpasang |
| hasil `checkSession()` | tombol Segarkan | ya | `true` → `AuthGate`, `false` → SnackBar |
| hasil `logout()` | tombol Keluar | ya | dipanggil sebelum navigasi ke `LoginScreen` |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/complete_profile_screen.dart:11-28,35-128` |
| Klien | `packages/namlah_shared/lib/src/namlah_api.dart:163-235`; `packages/namlah_shared/lib/src/api_client_base.dart:212-223` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/auth.py:189,206,179`; `scripts/api_route_inventory.json` → ketiganya ada |
| Smoke test | `2026-11-27 (read-only)` — session/identity OK (`Docs/MENU-SMOKE-2026-11-27.md:26-27`); `POST /api/auth/logout` belum diuji |

## 6. Gap & referensi

- Gap/risiko: layar hanya memberi instruksi; tidak ada endpoint untuk mengajukan atau mengisi Semut-ID. Jika Ratu belum memperbarui membership, tombol Segarkan akan mengembalikan layar yang sama. Status `teruji sebagian` hanya mencakup pembacaan sesi/identitas, bukan logout maupun perubahan keanggotaan.
- Referensi: [`../menus/akun-saya.md`](../menus/akun-saya.md), [`auth-gate.md`](auth-gate.md), [`../menus/membership.md`](../menus/membership.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
