# `CallScreen` — Doc Layar

> Menu induk: [`../menus/ojek.md`](../menus/ojek.md)
> File UI: `apps/namlah_app/lib/screens/call_screen.dart`
> Status: `API lengkap, belum diuji live`
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `CallScreen` |
| File | `apps/namlah_app/lib/screens/call_screen.dart` |
| Menu induk | Ojek (juga dipakai Komunitas untuk channel Discuss) |
| Dipanggil dari | `discuss_channel_screen.dart:172-177` (`channelId`); `task_map_screen.dart:288-296` (`taskId`) |
| Argumen routed | `channelId: int?`, `taskId: int?`, `room: String?`, `channelName: String` (wajib) — `call_screen.dart:25-37` |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppHeroBanner` bertajuk “Panggilan”; grid `ParticipantTile` untuk peserta lokal/remote; bilah atas nama room + jumlah peserta; panel obrolan kanan; empat tombol bawah: Mic/Bisu, Kamera/Kamera off, Chat, Keluar (`call_screen.dart:203-499`).
- **Aksi pengguna:** izin mic/kamera saat `initState`; toggle mic/kamera; kirim pesan `topic: 'chat'`; buka/tutup panel chat; keluar room (`_leave` memutus dan membuang `Room`).
- **Empty/error state:** “Menghubungkan ke room…” saat `_connecting`; “Belum ada peserta…” bila grid kosong; state error menampilkan ikon, pesan, dan tombol “Kembali” bila izin mic ditolak, token gagal, atau `room.connect` gagal (`call_screen.dart:62-111,204-238,279-310`).

## 3. Alur data

```text
CallScreen._connect (call_screen.dart:62-111)
  → Permission.microphone/camera.request()
  → ApiClient.fetchLivekitToken(channelId, taskId, room) (discuss_keranjang_transport.dart:49-76)
  → POST /api/livekit/token
  → NamlahLiveKit.token (livekit.py:445-495)
  → discuss.channel (via channelId, livekit.py:467-473) / LiveKit
  → Room.connect(url, token) → publish mic & camera

Chat room (call_screen.dart:164-176,117-134)
  → room.localParticipant.publishData(..., topic: 'chat')   [LiveKit data channel]
  → DataReceivedEvent → _messages → UI   (tanpa route /api tambahan)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/call_screen.dart:25-37,62-111,117-187,203-499` | state `_room`, `_connecting`, `_micOn`, `_camOn`, `_chatOpen`, `_messages` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:45-76` | validasi salah satu `channelId`/`taskId`/`room`; token hanya dipakai di memori |
| Route | `POST /api/livekit/token` | `peran=['member'], scope=['koloni']`; butuh `url`, `token`, `room` dari server |
| Controller | `namlah-odoo-addons/namlah_api/controllers/livekit.py:445-495` | cek sesi (`:447-449`), konfigurasi (`:451-453`), keanggotaan channel (`:470-471`) |
| Model | `discuss.channel` (`livekit.py:467`) | metadata `semutId`/`koloniCode` dari actor (`:482-485`) |
| Eksternal | LiveKit self-hosted via `Room.connect` (`call_screen.dart:88`) | pesan chat memakai data channel, bukan Odoo |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `channelId` | `discuss_channel_screen.dart:174` | salah satu | room `namlah-discuss-<id>` (`discuss_keranjang_transport.dart:46`) |
| `taskId` | `task_map_screen.dart:292` | salah satu | room trip; **perlu verifikasi** dukungan server |
| `room` | argumen opsional | salah satu | pola `namlah-<slug>` di server (`livekit.py:474-478`) |
| `channelName` | argumen pemanggil | ya | hanya label UI |
| `_room`, `_connecting`, `_error` | state lokal | ya | siklus hidup room di `dispose` (`call_screen.dart:189-200`) |
| `_messages`, `_chatOpen`, `_chatInput` | state lokal | tidak | chat disimpan di memori, bukan riwayat Odoo |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/call_screen.dart:25-37,62-111,164-187,203-499` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:45-76` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/livekit.py:445`; `scripts/api_route_inventory.json` → `POST /api/livekit/token` ada |
| Smoke test | `belum ada`; `POST /api/livekit/token` tidak termasuk 46 endpoint read-only 2026-11-27 (`Docs/MENU-SMOKE-2026-11-27.md:23-70`) |

## 6. Gap & referensi

- Gap/risiko: klien mengirim `taskId` (`call_screen.dart:77-81`, `discuss_keranjang_transport.dart:54-58`), tetapi handler server hanya membaca `channelId` atau `room` dan mengembalikan `400` bila keduanya kosong (`livekit.py:455-480`). Dengan demikian panggilan trip dari `task_map_screen.dart:291-294` berisiko gagal — `perlu verifikasi`/perbaikan kontrak. Token LiveKit bersifat rahasia: jangan dicetak ke log atau disimpan. Tidak ada bukti join room/audio-video teruji live.
- Referensi: [`../menus/ojek.md`](../menus/ojek.md), [`../menus/komunitas.md`](../menus/komunitas.md), [`../RTC-DISCUSS-PROPOSAL.md`](../RTC-DISCUSS-PROPOSAL.md), [`book-trip-screen.md`](book-trip-screen.md).
