# `DiscussChannelScreen` — Doc Layar

> Menu induk: [`../menus/komunitas.md`](../menus/komunitas.md)
> File UI: `apps/namlah_app/lib/screens/discuss_channel_screen.dart`
> Status: API lengkap, belum diuji live
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `DiscussChannelScreen` |
| File | `apps/namlah_app/lib/screens/discuss_channel_screen.dart` |
| Menu induk | `Komunitas` |
| Dipanggil dari | `apps/namlah_app/lib/screens/discuss_channel_list_screen.dart:80` (ketuk kartu channel) |
| Argumen routed | `channel` bertipe `DiscussChannel` (berisi `id`, `name`, `canPost`, `unread`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppHeroBanner` dengan judul nama channel, daftar pesan `ListView.builder` terbalik berupa bubble (milik sendiri di kanan), pemisah tanggal "Hari ini"/"Kemarin"/tanggal, dan bilang input di bawah (`discuss_channel_screen.dart:158-190,228-250,261-331,334-428`).
- **Aksi pengguna:** menulis pesan + tombol kirim; scroll untuk memuat pesan lebih lama; polling pesan baru tiap 5 detik; tombol telepon membuka `CallScreen`; tombol salin tautan tamu menyalin `inviteUrl` ke clipboard. Bila `channel.canPost == false`, input diganti pesan "Channel read-only — hanya admin/owner (Ratu) yang bisa menulis" (`discuss_channel_screen.dart:264-282`).
- **Empty/error state:** spinner saat pesan belum termuat; gagal memuat menampilkan "Gagal memuat percakapan" + tombol "Coba lagi"; kegagalan polling ditelan agar tampilan tidak terganggu; kegagalan kirim memunculkan SnackBar; `markDiscussChannelSeen` gagal ditelan di klien (`discuss_keranjang_transport.dart:40-42`).

## 3. Alur data

```text
DiscussChannelScreen._loadInitial / _pollNewest / _loadMore
  → ApiClient.fetchDiscussMessages(channelId, before?, limit=40)
  → GET /api/discuss/channel/<id>/messages?before=<id>&limit=40
  → NamlahDiscussApi.channel_messages (api.py:181)
  → mail.message (model='discuss.channel', res_id=channel.id) + discuss.channel (guard koloni)

DiscussChannelScreen._send
  → ApiClient.postDiscussMessage(channelId, body)
  → POST /api/discuss/channel/<id>/message
  → NamlahDiscussApi.channel_post (api.py:227)
  → mail.message lewat channel.message_post

DiscussChannelScreen._loadInitial / _pollNewest (setelah ada pesan baru)
  → ApiClient.markDiscussChannelSeen(channelId)
  → POST /api/discuss/channel/<id>/seen
  → NamlahDiscussApi.channel_seen (api.py:265)
  → discuss.channel.member (last seen)

DiscussChannelScreen._shareGuestLink
  → ApiClient.fetchGuestCallLink(channelId)
  → POST /api/livekit/invite
  → NamlahLivekitApi.invite (livekit.py:286)
  → discuss.channel + konfigurasi LiveKit; tautan tamu disalin, bukan token
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/discuss_channel_screen.dart:58-73,75-111,127-156` | muat, polling, kirim, tautan tamu |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:15-24,27-34,37-43,82-107` | method & payload |
| Route | `GET /api/discuss/channel/<id>/messages` · `POST /api/discuss/channel/<id>/message` · `POST /api/discuss/channel/<id>/seen` · `POST /api/livekit/invite` | `peran=['member'], scope=['koloni']` |
| Controller | `namlah-odoo-addons/namlah_discuss/controllers/api.py:181,227,265`; `namlah-odoo-addons/namlah_api/controllers/livekit.py:286` | guard akses channel/koloni |
| Model | `mail.message`, `discuss.channel`, `discuss.channel.member` | keanggotaan channel menentukan akses |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `channel.id` | argumen `channel` | ya | dipakai pada keempat route di atas |
| `channel.canPost` | argumen `channel` | ya | menentukan input aktif atau pesan read-only |
| `before` | id pesan paling awal di `_messages` | tidak | untuk memuat pesan lama; server membatasi `limit` maksimal 50 |
| `limit` | default klien `40` | tidak | dikirim sebagai query parameter |
| `body` | `_text.text.trim()` | ya | ditolak bila kosong; batas server 4000 karakter |
| `_messages`, `_hasMore`, `_loadingMore`, `_sending`, `_error` | state lokal | — | `_messages == null` berarti belum selesai muat awal |
| `_timer` | `Timer.periodic` 5 detik | — | dibatalkan di `dispose()` |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/discuss_channel_screen.dart:19-45,58-156,193-331` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:15-43,82-107` |
| Route backend | `namlah-odoo-addons/namlah_discuss/controllers/api.py:181,227,265`; `namlah-odoo-addons/namlah_api/controllers/livekit.py:286` (cross-check `scripts/api_route_inventory.json`) |
| Smoke test | `belum ada` — `GET /api/discuss/channels` OK pada 2026-11-27 (route induk di daftar channel), tetapi route pesan/kirim/seen/invite pada layar ini belum masuk smoke; write belum diuji |

## 6. Gap & referensi

- Gap/risiko: pembaruan memakai polling 5 detik, bukan push/websocket; perlu verifikasi arah gesture `_onScroll` pada `ListView.reverse` (`discuss_channel_screen.dart:113-125`). Route induk Komunitas masih punya dua jalur UI; arah yang dicatat di doc induk adalah native Discuss, sementara keputusan final owner masih terbuka (`../menus/komunitas.md:88-94`). Token LiveKit tidak pernah ditulis ke doc/log.
- Referensi: [`../menus/komunitas.md`](../menus/komunitas.md), [`../RTC-DISCUSS-PROPOSAL.md`](../RTC-DISCUSS-PROPOSAL.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md), [`discuss-channel-list-screen.md`](discuss-channel-list-screen.md) (perlu verifikasi keberadaan doc turunan lain).
