# `DiscussChannelListScreen` — Doc Layar

> Menu induk: [`../menus/komunitas.md`](../menus/komunitas.md)
> File UI: `apps/namlah_app/lib/screens/discuss_channel_list_screen.dart`
> Status: `teruji sebagian`
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `DiscussChannelListScreen` |
| File | `apps/namlah_app/lib/screens/discuss_channel_list_screen.dart` |
| Menu induk | Komunitas (tab Channel) |
| Dipanggil dari | `komunitas_native_screen.dart:361-363` (tab daftar channel native) |
| Argumen routed | tidak ada; ketuk channel → `DiscussChannelScreen(channel: channels[index])` (`discuss_channel_list_screen.dart:78-81`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** `RefreshIndicator` + `ListView.builder` kartu gaya SARANG SEMUT (`nkCardDecoration`) berisi `NkAvatar` inisial, nama channel, ikon `campaign` untuk channel read-only, cuplikan `lastMessage` (atau deskripsi), serta badge unread dengan batas tampilan `99+` (`discuss_channel_list_screen.dart:71-84,87-168`).
- **Aksi pengguna:** pull-to-refresh; ketuk kartu untuk membuka channel; tombol “Coba lagi”/`Muat ulang` pada state gagal/kosong.
- **Empty/error state:** spinner saat `_channels == null && _error == null`; `_ErrorView` memakai `friendlyError(error)`; `_EmptyView` menampilkan “Belum ada channel” + “Channel koloni belum dibuat. Hubungi Ratu Koloni.” (`discuss_channel_list_screen.dart:59-84,170-243`). Polling tiap 8 detik dilewati bila `_refreshing` dan bukan initial load (`:28-57`).

## 3. Alur data

```text
DiscussChannelListScreen.initState (discuss_channel_list_screen.dart:28-33)
  → _load(initial: true) + Timer.periodic(8 detik)
  → ApiClient.fetchDiscussChannels() (discuss_keranjang_transport.dart:7-12)
  → GET /api/discuss/channels
  → NamlahDiscussApi.channels (api.py:126-154)
  → discuss.channel + mail.message + discuss.channel.member
  → List<DiscussChannel> → _ChannelTile → DiscussChannelScreen
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/discuss_channel_list_screen.dart:15-84,87-243` | timer dibatalkan di `dispose` (`:35-39`) |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:6-12` | melempar `Exception` bila `ok != true` |
| Route | `GET /api/discuss/channels` | `peran=['member'], scope=['koloni']` |
| Controller | `namlah-odoo-addons/namlah_discuss/controllers/api.py:126-154` | `_visible_channels` + query last message & membership |
| Model | `discuss.channel`, `mail.message`, `discuss.channel.member` (`api.py:132-152`) | keanggotaan menentukan channel yang terlihat |
| Eksternal | tidak ada | write pesan/call terjadi di `discuss_channel_screen.dart` |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `_channels` | hasil `fetchDiscussChannels()` | tidak | `null` sebelum fetch pertama |
| `_error` | exception klien | tidak | `null` bila fetch berhasil |
| `_refreshing` | state lokal | ya | mencegah polling bertumpuk |
| `_timer` | `Timer.periodic(8 detik)` | ya | dibatalkan saat widget dibuang |
| `channel.unread`, `channel.lastMessage`, `channel.isReadonly` | model `DiscussChannel` | tidak | mengontrol badge, cuplikan, dan ikon |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/discuss_channel_list_screen.dart:13-84,170-243` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:6-12` |
| Route backend | `namlah-odoo-addons/namlah_discuss/controllers/api.py:126`; `scripts/api_route_inventory.json` → `GET /api/discuss/channels` ada |
| Smoke test | `2026-11-27 (read-only)` — `GET /api/discuss/channels` OK, `channels=10` (`Docs/MENU-SMOKE-2026-11-27.md:58`) |

## 6. Gap & referensi

- Gap/risiko: layar ini hanya membaca daftar; mengirim pesan, tandai seen, dan panggilan LiveKit terjadi di layar channel dan belum diuji live. Induk Komunitas masih memiliki dua jalur UI (native/embed) plus fallback legacy; pastikan tab ini menjadi jalur kanonik sebelum status naik. `perlu verifikasi` apakah polling 8 detik tetap berjalan saat tab tidak aktif.
- Referensi: [`../menus/komunitas.md`](../menus/komunitas.md), [`discuss-channel-screen.md`](discuss-channel-screen.md), [`call-screen.md`](call-screen.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
