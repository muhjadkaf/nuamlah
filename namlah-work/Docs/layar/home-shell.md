# `HomeShell` — Doc Layar

> Menu induk: [`../menus/beranda.md`](../menus/beranda.md)
> File UI: `apps/namlah_app/lib/screens/home_shell.dart`
> Status: Bergantung data/role
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `HomeShell` |
| File | `apps/namlah_app/lib/screens/home_shell.dart` |
| Menu induk | `Beranda` (shell navigasi, bukan entri `_allActions()`) |
| Dipanggil dari | `apps/namlah_app/lib/main.dart:60` (route `/home`); `screens/auth_gate.dart:69`; `screens/login_screen.dart:104,128`; `screens/onboarding_screen.dart:537`; `screens/status_permintaan_screen.dart:70,154`; `screens/create_koloni_screen.dart:83` |
| Argumen routed | tidak ada; deep link web `?trip=<id>&t=<token>` ditangkap `TripLink.captureFromWeb()` sebelum shell (`services/trip_link.dart:24-30`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** `HomeShellScope` yang menyediakan state `collapsed`, `unread`, `title`, `subtitle` (kode koloni dari identitas), serta callback buka Notifikasi/Komunitas/Aktivitas/Akun; child berupa `BerandaScreen` di dalam `NotificationListener<ScrollNotification>` (`home_shell.dart:95-120`; `home_shell_scope.dart:3-37`).
- **Aksi pengguna:** scroll vertikal menciutkan/memperluas banner (ambang +80/-40 dengan akumulasi clamp); ikon lonceng membuka `NotifikasiScreen` lalu menyegar badge; tautan notifikasi mengganti halaman ke Komunitas/Aktivitas; deep link trip membuka struk/peta trip setelah shell mount.
- **Empty/error state:** bila `lastReadTimes()`/`fetchUnread()` gagal, badge lama dipertahankan dan kegagalan hanya dicatat via `debugPrint` — tidak pernah klaim "semua terbaca" (`home_shell.dart:45-48`). Kegagalan deep link membiarkan niat tetap `pending` agar bisa dibuka ulang (`services/trip_link.dart:50-96`).

## 3. Alur data

```text
HomeShell.initState / _refreshUnread
  → ApiClient.lastReadTimes()
  → tanpa API/Odoo: SharedPreferences (lastRead_chat/forum/article/beranda)
  → ApiClient.fetchUnread(chatSince, forumSince, articleSince)
  → GET /api/social/unread?chat=...&forum=...&article=...
  → NamlahSocial.unread (social.py:296)
  → x_namlah.chat.message, forum.post, x_namlah.article.comment, x_namlah.koloni.link

HomeShell.build / _openNotifikasi (tanpa API/Odoo untuk navigasi)
  → sumber data: HomeShellScope (state lokal) + ApiClient.identity.koloniCode
  → BerandaScreen / NotifikasiScreen / KomunitasScreen / AktivitasScreen / AkunScreen

HomeShell.initState → TripLink.openPendingIfAny
  → ApiClient.fetchTripReceipt(taskId, token) / ApiClient.resolveTripShare(taskId, token)
  → GET /api/transport/share/resolve?trip=<id>&t=<token>
  → NamlahTransportShare.transport_share_resolve (transport_share.py:164)
  → project.task + receipt turunan → TripReceiptScreen / TripRouteScreen
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/home_shell.dart:25-49,51-68,70-93,95-120` | state badge, scroll, navigasi |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:46-77`; `discuss_keranjang_transport.dart:289-320`; `packages/namlah_shared/lib/src/api_contract.dart:302,307` | `fetchUnread`, `lastReadTimes`, deep-link trip |
| Route | `GET /api/social/unread` · `GET /api/transport/share/resolve` (hanya bila ada deep link) | `peran=['member'], scope=['koloni']` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/social.py:296`; `transport_share.py:164` | deep link memakai token HMAC atau sesi internal |
| Model | `x_namlah.chat.message`, `forum.post`, `x_namlah.article.comment`, `x_namlah.koloni.link`, `project.task` | penanda dibaca tetap lokal |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `chatSince`, `forumSince`, `articleSince` | `lastReadTimes()` dari SharedPreferences | tidak | string kosong diteruskan sebagai `null` |
| `_unread` | `counts.total` dari `fetchUnread` | — | badge; nilai lama dipertahankan saat gagal |
| `_collapsed`, `_scrollAccum` | state lokal + `ScrollNotification` | — | akumulasi delta dibatasi -120..120 |
| `api.identity?.koloniCode` | `ApiClient.identity` | tidak | fallback tampilan `'Koloni'` |
| `trip`, `t` | query URL web (deep link) | tidak | ditangkap `TripLink`, bukan argumen widget |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/home_shell.dart:13-49,51-120`; scope `apps/namlah_app/lib/home_shell_scope.dart:3-58` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:46-77`; `discuss_keranjang_transport.dart:289-320` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/social.py:296`; `transport_share.py:164` (cross-check `scripts/api_route_inventory.json`) |
| Smoke test | `2026-11-27 (read-only)` — `GET /api/social/unread` OK, `GET /api/auth/session`/`auth/identity` OK; `GET /api/transport/share/resolve` belum masuk smoke. Teruji sebagian: badge dan navigasi dasar; penanda dibaca lokal serta deep link belum diuji live. |

## 6. Gap & referensi

- Gap/risiko: `onSelectTab` sengaja no-op karena semua navigasi lewat Beranda (`home_shell.dart:108`); `title`/`selectedTab` masih dikirim ke scope untuk kompatibilitas. Penanda "sudah dibaca" tidak tersinkron ke server. Subtitle bergantung pada koloni aktif, sehingga tampilan berbeda per role/seed.
- Referensi: [`../menus/beranda.md`](../menus/beranda.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md), [`../API-SESSION-TENANT.md`](../API-SESSION-TENANT.md), [`../menus/transportasi.md`](../menus/transportasi.md).
