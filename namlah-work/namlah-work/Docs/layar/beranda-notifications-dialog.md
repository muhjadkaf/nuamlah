# `_BerandaNotificationsDialog` — Doc Layar

> Menu induk: [`../menus/beranda.md`](../menus/beranda.md)
> File UI: `apps/namlah_app/lib/screens/beranda_notifications_dialog.dart`
> Status: `teruji sebagian`
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `_BerandaNotificationsDialog` (dibuka lewat `showBerandaNotifications`) |
| File | `apps/namlah_app/lib/screens/beranda_notifications_dialog.dart` |
| Menu induk | Beranda (pop-up lonceng) |
| Dipanggil dari | `beranda_screen.dart:102-105` (`_showNotifications` → `showBerandaNotifications`) |
| Argumen routed | `onOpenTarget(String target, int? taskId)` callback navigasi (`beranda_notifications_dialog.dart:11-16,41-42`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** `Dialog` transparan dengan kotak `kCream` border ink, header lonceng + judul “Notifikasi”, tombol “Tandai semua dibaca”, daftar seksi bertema (`_SectionBlock` dengan ikon, label, badge jumlah, dan item), serta footer penjelas sumber kabar (`beranda_notifications_dialog.dart:127-254,257-344`).
- **Aksi pengguna:** ketuk item → `Navigator.pop()` lalu `onOpenTarget(target, taskId)`; tombol “Tandai semua dibaca”; tombol “Tutup”/ikon close.
- **Empty/error state:** spinner + teks “Memuat notifikasi…” saat future belum selesai; bila `sections` kosong tampil ikon `notifications_off_rounded` dan “Semua kabar sudah terbaca.” (`beranda_notifications_dialog.dart:190-228`). Bila `fetchBerandaNotifications` gagal, klien jatuh ke `/api/social/unread`; bila fallback juga kosong, dialog tetap menampilkan state kosong (`beranda_notifications_dialog.dart:52-81`).

## 3. Alur data

```text
showBerandaNotifications → _BerandaNotificationsDialogState._load (dialog:53-81)
  → ApiClient.lastReadTimes()                    [SharedPreferences, bukan route]
  → ApiClient.fetchBerandaNotifications(since, chat, forum, article) (fase1_parity.dart:90-111)
  → GET /api/beranda/notifications
  → NamlahBerandaNotifications.notifications (beranda_notifications.py:283-322)
  → x_namlah.chat.message / forum.post / x_namlah.article.comment / project.task / sale.order / account.move.line
  → BerandaNotifications.fromJson → sections[] → UI

fallback bila gagal:
  → ApiClient.fetchUnread (fase1_parity.dart:48-66)
  → GET /api/social/unread → social.unread (social.py:296-304)
  → BerandaNotifSection(key: 'community')

lokal:
  → CartStore (cart.dart:27-33) → seksi 'cart' untuk role selain kasir/agen (dialog:83-104)
  → ApiClient.markAllRead() (fase1_parity.dart:80-87) → SharedPreferences
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/beranda_notifications_dialog.dart:11-16,48-125,127-344` | seksi server digabung seksi keranjang lokal |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:48-111` | `fetchUnread`, `lastReadTimes`, `markAllRead`, `fetchBerandaNotifications` |
| Route | `GET /api/beranda/notifications`; fallback `GET /api/social/unread` | keduanya `peran=['member'], scope=['koloni']`; `markAllRead` bukan route |
| Controller | `namlah-odoo-addons/namlah_api/controllers/beranda_notifications.py:283-322`; `social.py:296-304` | builder seksi dibungkus `try/except`; gagal satu seksi tidak menggagalkan dialog |
| Model | `BerandaNotifications`/`BerandaNotifSection` (`models/notifications.dart`); `UnreadCounts`; model Odoo di atas | penanda dibaca disimpan di perangkat |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `since` | `lastReadTimes()['beranda']` | tidak | dikirim hanya bila tidak kosong |
| `chat`, `forum`, `article` | `lastReadTimes()` | tidak | dipakai utama dan fallback |
| `onOpenTarget` | argumen fungsi `showBerandaNotifications` | ya | menerima `target` dan `taskId` dari item notifikasi |
| `_future` | `_load()` | ya | `Future<BerandaNotifications>` untuk `FutureBuilder` |
| `_marking` | state lokal | ya | menonaktifkan tombol saat `markAllRead` berjalan |
| `localCart` | `context.watch<CartStore>()` | tidak | null untuk role `kasir`/`agen` atau keranjang kosong |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/beranda_notifications_dialog.dart:11-16,53-125,190-228,257-344` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:48-111`; `apps/namlah_app/lib/cart.dart:27-33` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/beranda_notifications.py:283`; `social.py:296`; `scripts/api_route_inventory.json` → keduanya ada |
| Smoke test | `2026-11-27 (read-only)` — `GET /api/beranda/notifications` (`Docs/MENU-SMOKE-2026-11-27.md:29`) dan `GET /api/social/unread` (`:67`) OK |

## 6. Gap & referensi

- Gap/risiko: “Tandai semua dibaca” hanya menulis `SharedPreferences` (`fase1_parity.dart:80-87`), tidak ada sinkronisasi ke Odoo; status server tidak berubah. Seksi keranjang untuk role biasa berasal dari lokal, sedangkan `kasir`/`agen` mengandalkan seksi `cart` dari server (`beranda_notifications_dialog.dart:83-104`). Fallback ke `/api/social/unread` menyembunyikan kegagalan endpoint utama; navigasi `target` ditangani di `beranda_screen.dart:109+`, bukan di dialog. Smoke hanya read-only; tidak ada bukti mutasi/penandaan dibaca teruji.
- Referensi: [`../menus/beranda.md`](../menus/beranda.md), [`cart-screen.md`](cart-screen.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
