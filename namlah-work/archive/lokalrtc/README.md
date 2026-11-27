# LokalRTC — webapp panggilan Namlah / LokalMart

Webapp panggilan (voice/video/chat) berbasis **Flutter web standar** + **LiveKit**.
Sengaja **tanpa backend Odoo** — identitas cukup nama + room. Untuk mode produksi,
token diterbitkan oleh token endpoint (mis. `POST /api/livekit/token` di `namlah_api`,
atau layanan token kecil lainnya) atau ditempel manual.

- Server call: LiveKit **self-hosted** di `rtc.lokal.or.id` (media tidak keluar infra Namlah — lihat `Docs/RTC-DISCUSS-PROPOSAL.md`).
- Tidak memakai SFU Odoo Discuss. Discuss native di app (`namlah_app`) tidak terpengaruh.

## Mode token (auto-pilih)

Urutan: `LK_TOKEN` (tempel token jadi) → `LK_TOKEN_URL` (HTTP endpoint) → `LK_DEV=true` (dev lokal).

| Mode | `--dart-define` | Catatan |
|---|---|---|
| Token jadi | `LK_TOKEN=<JWT>` + `LK_URL=wss://rtc.lokal.or.id` | Uji cepat tanpa backend |
| Endpoint | `LK_TOKEN_URL=https://lokal.or.id/api/livekit/token` | Kontrak: POST `{"room":"namlah-<slug>"}` → `{"token","url"?}` (kompatibel `namlah_api`) |
| Dev lokal | `LK_DEV=true` | **Jangan untuk produksi.** Token dimint di app dgn devkey/secret PUBLIK `livekit-server --dev` |

## Coba di localhost

1. Jalankan LiveKit dev server (pilih salah satu):
   - Go binary: unduh `livekit-server` dari https://github.com/livekit/livekit/releases → `livekit-server --dev`
   - atau Docker: `docker run --rm -p 7880:7880 -p 7881:7881 -p 50000-50100:50000-50100/udp livekit/livekit-server --dev`
2. Jalankan app:
   ```bash
   cd apps/lokalrtc
   flutter run -d chrome --dart-define=LK_DEV=true
   ```
3. Buka 2 tab Chrome → isi nama + room yang sama (mis. `rapat-ratu`) → masuk.

## Build produksi (internel)

```bash
flutter build web --release --base-href=/rtc/ \
  --dart-define=LK_TOKEN_URL=https://lokal.or.id/api/livekit/token \
  --dart-define=LK_URL=wss://rtc.lokal.or.id
```

Deploy `build/web` ke rtc.lokal.or.id lewat tunnel yang sama dengan Odoo.

## Kontrak token endpoint (kompatibel `/api/livekit/token`)

Request: `POST {room, identity?, name?}` → Response `200 {"token": "<JWT HS256>", "url"?: "wss://…"}`,
atau `{"ok": false, "error": "…"}` untuk gagal. JWT grant LiveKit: `video: {room, roomJoin, roomCreate, canPublish, canSubscribe, canPublishData}`.

## Catatan keamanan

- Jangan pernah memasukkan api_secret produksi ke app/repo.
- `LK_DEV=true` hanya untuk `localhost` — build produksi tidak boleh set flag ini.
- Penerbit token **harus** memvalidasi peserta (di Odoo: sesi + membership channel).
