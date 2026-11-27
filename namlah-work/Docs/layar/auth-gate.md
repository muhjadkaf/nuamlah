# `AuthGate` — Doc Layar

> Menu induk: [`../menus/akun-saya.md`](../menus/akun-saya.md)
> File UI: `apps/namlah_app/lib/screens/auth_gate.dart`
> Status: `teruji sebagian`
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `AuthGate` |
| File | `apps/namlah_app/lib/screens/auth_gate.dart` |
| Menu induk | Akun Saya (gerbang sesi, bukan submenu) |
| Dipanggil dari | `main.dart:58` (`home: const AuthGate()`); `akun_screen.dart:353` (setelah aksi akun) |
| Argumen routed | tidak ada |

## 2. Tampilan & interaksi

- **Tampilan utama:** splash/logo `bug_report_rounded` + `CircularProgressIndicator` selagi sesi dicek (`auth_gate.dart:31-56`); setelah selesai, layar dialihkan ke `HomeShell`, `CompleteProfileScreen`, atau `LoginScreen` (`auth_gate.dart:57-71`).
- **Aksi pengguna:** tidak ada tombol pada gate; interaksi terjadi di layar tujuan.
- **Empty/error state:** `checkSession()` gagal/`authenticated != true` → `LoginScreen`. Sesi valid tetapi `semutId` atau `koloniCode` kosong untuk role non-istimewa → `CompleteProfileScreen`; role `ratu`/`admin` dibebaskan dari kewajiban tersebut (`auth_gate.dart:59-68`).

## 3. Alur data

```text
AuthGate.initState (auth_gate.dart:20-24)
  → ApiClient.checkSession() (namlah_api.dart:163-235)
  → GET /api/auth/session
  → GET /api/auth/identity
  → NamlahAuth.session_info / identity (auth.py:189,206)
  → res.users + x_namlah.membership (melalui get_actor/list_active_memberships)
  → ApiClient.identity → keputusan HomeShell / CompleteProfileScreen / LoginScreen
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/auth_gate.dart:20-24,28-72` | `FutureBuilder<bool>`; identitas dibaca dari `context.read<ApiClient>().identity` |
| Klien | `packages/namlah_shared/lib/src/namlah_api.dart:163-235` | `checkSession` mengisi field `identity` (semutId, koloniCode, roleCode, roleCodes) |
| Route | `GET /api/auth/session`, `GET /api/auth/identity` | keduanya `peran=['public'], scope=['public']`; identitas dapat `403` bila sesi tidak terhubung ke partner |
| Controller | `namlah-odoo-addons/namlah_api/controllers/auth.py:189-203,206-228` | `session_info` tidak pernah 401; `identity` memakai actor + membership aktif |
| Model | `res.users`, `res.partner`, `x_namlah.membership` (`auth.py:209-227`) | ACL/company scope: `perlu verifikasi` |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `_future` | `ApiClient.checkSession()` di `initState` | ya | `Future<bool>` yang dipakai `FutureBuilder` |
| `identity.roleCode` / `roleCodes` | `ApiClient.identity` | ya | dinormalisasi ke lowercase; `ratu`/`admin` dianggap privileged |
| `identity.semutId` | `ApiClient.identity` | ya | kosong → `CompleteProfileScreen` untuk non-privileged |
| `identity.koloniCode` | `ApiClient.identity` | ya | kosong → `CompleteProfileScreen` untuk non-privileged |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/auth_gate.dart:10-24,28-72` |
| Klien | `packages/namlah_shared/lib/src/namlah_api.dart:163-235` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/auth.py:189,206`; `scripts/api_route_inventory.json` → keduanya ada |
| Smoke test | `2026-11-27 (read-only)` — `GET /api/auth/session` dan `GET /api/auth/identity` OK (`Docs/MENU-SMOKE-2026-11-27.md:26-27`) |

## 6. Gap & referensi

- Gap/risiko: keputusan privileged hanya berdasarkan string role di klien (`auth_gate.dart:61-63`); server tetap menjadi penentu kewenangan. Bila `GET /api/auth/identity` gagal namun sesi valid, `checkSession` masih mengembalikan `true` dengan `semutId` kosong (`namlah_api.dart:216-230`), sehingga pengguna non-istimewa diarahkan ke `CompleteProfileScreen`. Tidak ada alur write pada layar ini dan smoke hanya read-only akun admin; role lain belum teruji.
- Referensi: [`../menus/akun-saya.md`](../menus/akun-saya.md), [`complete-profile-screen.md`](complete-profile-screen.md), [`../API-SESSION-TENANT.md`](../API-SESSION-TENANT.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
