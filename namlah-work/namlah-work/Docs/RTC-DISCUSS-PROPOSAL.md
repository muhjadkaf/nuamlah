
> **Catatan versi (26 Nov 2026):** angka versi modul di dokumen ini adalah catatan historis pada saat penulisan, **bukan sumber kebenaran**. Versi aktual: [`VERSIONS.md`](VERSIONS.md) (turunan `__manifest__.py`).

﻿# Proposal — Telepon / Video Call (RTC) di App Flutter — Namlah / LokalMart

Status: **KEPUTUSAN FINAL (owner, 15 Nov 2026): LiveKit self-hosted dipakai untuk semua call — Flutter maupun Discuss.** Dokumen dipertahankan sebagai catatan keputusan & rencana; lihat §0.
Terkait: `Perencanaan-Namlah.md`, `Perencanaan-Lokalmart.md`, `API-BASE-URL.md`, `DPIA-ROPA-draf.md`, `namlah-odoo-addons/namlah_discuss`, `apps/namlah_app`

---

## 0. KEPUTUSAN FINAL & STATUS IMPLEMENTASI (15 Nov 2026)

**Keputusan owner**: *“Gunakan LiveKit, bahkan untuk Discuss.”* Self-host di `rtc.lokal.or.id` (subdomain lokal.or.id), media tetap di infra sendiri (sesuai DPIA).

**Kenyataan teknis yang harus diketahui semua orang**:

1. Odoo web Discuss **tidak bisa diarahkan** ke LiveKit lewat setting *RTC Server URL / KEY* — setting itu milik **Odoo SFU** (`odoo/sfu`, Node/mediasoup — atau `o-sfu` Rust di versi terbaru), protokolnya berbeda total dengan LiveKit. “LiveKit untuk Discuss” di web diselesaikan dengan **UI call custom berbasis LiveKit JS di dalam halaman Discuss** (mis. tombol/panel “Telepon (LiveKit)” via asset `namlah_discuss`), bukan sekadar config. Mengganti alur RTC bawaan Discuss (OWL + `discuss.channel.rtc.session`) adalah R&D tersendiri; bila gagal/tidak ekonomis, fallback: Discuss web sementara pakai SFU Odoo, call LiveKit tersedia di app Flutter + halaman dedicated.
2. App Flutter bisa langsung pakai LiveKit (`livekit_client`) — tidak ada hambatan protokol.
3. Token untuk join room diterbitkan Odoo (`namlah_api`), identitas dari session server-side (bukan body klien).

**Status per 15 Nov 2026**:

| Item | Status |
|---|---|
| Keputusan arsitektur (LiveKit untuk semua) | ✅ Diputuskan owner |
| `POST /api/livekit/token` di `namlah_api` (v20.0.9.0.0) | ✅ Deployed & terverifikasi live 15 Nov 2026 (401 tanpa sesi = JSON asli namlah_api; module = 20.0.9.0.0) |
| `apps/lokalrtc` — prototipe standalone (JS & Wasm build sukses) | ⚠️ Diarsipkan ke `archive/lokalrtc/` (keputusan owner: satu app) |
| Panggilan LiveKit di **`apps/namlah_app`** — Komunitas › channel › tombol Telepon | ✅ Diintegrasikan 15 Nov 2026: `fetchLivekitToken` di `namlah_shared`, `screens/call_screen.dart`, `widgets/participant_tile.dart`; `analyze` bersih, test lolos, `flutter build web --base-href=/app/` sukses. **livekit_client dibatasi ke ^2.3.1+hotfix.1** (hindari konflik connectivity_plus ↔ flutter_secure_storage) |
| Deploy LiveKit server di lokal.or.id (`rtc.lokal.or.id`) | ✅ 15 Nov 2026: service `NamlahLiveKit` RUNNING (AUTO_START), `rtc.lokal.or.id` → 200 OK via tunnel; System Parameters `namlah.livekit.*` aktif; `namlah_api` = 20.0.9.0.0; `/app` redeploy (backup `namlah_web.bak-20261115-194644`). TURN belum (LAN saja); uji 2-device belum |
| Discuss web (Odoo OWL + SFU bawaan) | ⏳ Tidak diganti — keputusan owner: panggilan tinggal di app Flutter; Odoo web tetap apa adanya |
| Izin `RECORD_AUDIO`/`CAMERA`/`MODIFY_AUDIO_SETTINGS` Android (web tidak perlu — izin browser) | ✅ Ditambahkan ke `AndroidManifest.xml` 15 Nov 2026 |
| Sistem parameters `namlah.livekit.*` | ⏳ Belum diset di server |

**Fase selanjutnya**: (1) operator deploy LiveKit + coturn (`rtc.lokal.or.id`); (2) deploy/upgrade modul `namlah_api` 20.0.9.0.0 + set `namlah.livekit.url/api_key/api_secret` di System Parameters; (3) smoke test `/api/livekit/token`; (4) rebuild & redeploy `/app` agar tombol Telepon live; (5) uji call 2-device nyata; (6) iOS Info.plist (mic/cam) saat target iOS dikerjakan.

---

## 1. Latar belakang

Owner bertanya: *“Apakah semua modul Odoo bisa dijadikan API lalu dibuatkan Flutter-nya? Termasuk telepon RTC ala Discuss — bisa dibuat API-nya?”*

Fakta posisi saat ini (per 15 Nov 2026):

| Komponen | Status |
|---|---|
| Instance Odoo | Odoo **20.0** (modul `namlah_*` versi `20.0.x`), self-hosted (`lokal.or.id`) |
| Discuss **chat text** di app | ✅ Sudah jalan native: `/api/discuss/channels`, `/messages`, `/message`, `/seen` (`namlah_discuss/controllers/api.py`), layar `discuss_channel_list_screen.dart` + `discuss_channel_screen.dart` (polling 5 detik) |
| Discuss utuh (termasuk call) | Embed WebView/iframe (`discuss_embed_web.dart`, `discuss_embed_mobile.dart`) dengan cookie sesi disuntik; iframe web sudah `allow="camera; microphone; fullscreen; …"` |
| Call di Flutter native | ❌ Belum ada implementasi |
| **AndroidManifest** app | ⚠️ **Belum ada `RECORD_AUDIO` / `CAMERA`** — embed call di Android *hampir pasti gagal* sampai izin + handler ditambah (belum diverifikasi di device) |
| Target skala | ±500 PIC/branch; offline-first; DPIA draf sudah ada |

---

## 2. Cara kerja RTC Discuss di Odoo (kenapa bukan “API biasa”)

Discuss **tidak** memakai REST API untuk call. Arsitekturnya:

1. **Signaling** lewat **bus** Odoo (longpolling `/longpolling/poll`, atau websocket di belakang proxy; butuh `gevent` di self-hosted) + endpoint **internal** klien JS (bukan public API), mis.:
   - `POST /mail/rtc/channel/join_call`
   - `POST /mail/rtc/channel/leave_call`
   - `POST /mail/rtc/session/notify_call_members`
   - `POST /mail/rtc/session/update_and_broadcast`
   - (pada ≥18 ada `…/upgrade_connection` untuk SFU/meeting besar)
2. **State** disimpan di model `discuss.channel.rtc.session` (+ invite via bus). Skema payload memakai format `Store` internal OWL.
3. **Media** WebRTC peer-to-peer. Di belakang symmetric NAT wajib **STUN/TURN** — Odoo sendiri menyarankan Twilio ICE atau ICE custom (Settings → Discuss → ICE servers). STUN publik saja tidak cukup.

Konsekuensinya:

- Tidak ada **public API** untuk call yang stabil; endpoint di atas adalah *private protocol* klien web. Bisa berubah antarversi Odoo.
- Men-“REST-kan” RTC berarti membangun **klien WebRTC + replika protokol signaling**, bukan sekadar membungkus endpoint.
- Pada Odoo 20 detail internal perlu diverifikasi langsung ke source server (pola di atas akurat untuk 16–19).

---

## 3. Opsi implementasi di Flutter

### Opsi A — Embed Discuss (status quo yang diperbaiki)
Dipakai apa adanya; app membuka Discuss (web/WebView) khusus untuk call, UI chat tetap native.

- **Pro**: call jalan dengan backend Odoo yang ada; effort kecil; tidak ada protokol yang direplikasi.
- **Kontra**: bukan native (UX, performa, theming terbatas); bergantung versi OWL Discuss — upgrade Odoo bisa mengubah perilaku; WebView Android butuh izin mic/kamera (manifest + runtime + `onPermissionRequest`/WebView permission handler — saat ini **belum ada**); risiko review Play Store untuk izin sensitif harus dijustifikasi.
- **Effort**: ±0,5–2 hari (izin + handler + tes 2 device) — **Fase 0**.
- **Risiko upgrade Odoo**: rendah–sedang (embed selalu “versi terbaru Discuss”, termasuk desain baru).

### Opsi B — Native WebRTC replika protokol Discuss
`flutter_webrtc` + ikutan bus Odoo + replikasi invite/session/Store/ack.

- **Pro**: UX native penuh; tanpa iframe.
- **Kontra**: protokol internal tidak stabil & tak terdokumentasi publik; testing lintas Android/iOS/jaringan (NAT) berat; setiap upgrade Odoo berpotensi merusak diam-diam; dua basis kode signaling (web OWL vs Dart) yang harus dijaga paralel.
- **Effort**: ±2–6 minggu + beban maintenance permanen. **Tidak direkomendasikan** kecuali ada alasan strategis yang eksplisit dari owner.
- **Risiko upgrade Odoo**: tinggi.

### Opsi C — Mesin RTC pihak ketiga + Odoo sebagai direktori/scheduler
LiveKit (self-hosted, open source, Apache-2.0) / Jitsi self-hosted / Twilio / Agora / Stream. Odoo hanya menyimpan metadata (model baru `x_namlah.meeting` atau reuse `calendar.event` + link join).

- **Pro**: stabil, fitur lengkap (grup, screen share, recording bila perlu), sdk resmi Flutter, TURN/SFU terkelola, lepas dari siklus upgrade Odoo.
- **Kontra**: infra baru (SFU + TURN) atau biaya lisensi; keluar sedikit dari filosofi “Odoo-only”; integrasi auth/ACL harus didesain (mis. token join dari controller Odoo → peserta terverifikasi).
- **Effort**: sedang (±1–3 minggu termasuk pilot), plus operasional SFU.
- **Kesesuaian DPIA/data lokal**: self-hosted (LiveKit/Jitsi + coturn di lokal.or.id) menjaga suara/wajah tetap di infra sendiri — lebih mudah dibenarkan daripada Twilio/Agora (media lewat server luar negeri).
- **Risiko upgrade Odoo**: nihil (hanya simpan metadata).

### Opsi D — Hybrid (direkomendasikan)
Fase 0/A dulu (embed diperbaiki) untuk membuka call secepatnya → desain & pilot Opsi C (LiveKit self-hosted) → bila lolos pilot, call native pindah ke LiveKit; Discuss tetap sebagai cadangan/as-is.

---

## 4. Matriks ringkas

| Kriteria | A Embed | B Native clone | C RTC 3rd party |
|---|---|---|---|
| Effort ke call jalan | ★ kecil | sangat besar | sedang |
| UX native | ✕ | ✓ | ✓ |
| Tahan upgrade Odoo | ✓ | ✕ | ✓ |
| Grup/meeting besar | terbatas (P2P/SFU Odoo) | kompleks | ✓ baik |
| Biaya infrastruktur | nihil (sudah ada) | nihil (P2P) | SFU + TURN (self-host) atau lisensi |
| Cocok offline-first/lokal | ~ (butuh online utk call, wajar) | sama | ✓ bila self-hosted |
| Risiko DPIA (media data lintas batas) | rendah (tetap di server sendiri) | rendah | rendah **bila self-hosted**; tinggi bila Twilio/Agora |

---

## 5. Rencana bertahap (usulan)

**Fase 0 — Minggu ini (±0,5–2 hari)**
1. Tambah `RECORD_AUDIO` + `CAMERA` (+ `MODIFY_AUDIO_SETTINGS` untuk speaker/earpiece bila perlu) di `AndroidManifest.xml`; set `usesCleartextTraffic` tetap `false`.
2. `discuss_embed_mobile.dart`: tangani permission request WebView (Android: `WebViewPermissionRequest` → `grant()` setelah cek manifest/runtime), plus runtime permission flow; iOS: `NSMicrophoneUsageDescription` / `NSCameraUsageDescription` di `Info.plist`.
3. Web: sudah ok (`allow=…` di iframe); verifikasi mic/camera prompt browser.
4. Tes call 2 device (WiFi + data seluler/symmetric NAT). Jika gagal, evaluasi TURN (coturn di server yang sama).

**Fase 1 — Polish chat native** (paralel, opsional)
- Pertegas seen/unread; ganti polling 5 dtk → bus/websocket/SSE bila layak; pertimbangkan FCM untuk notifikasi call masuk/undangan.

**Fase 2 — Keputusan + pilot Opsi C** (setelah Fase 0 terbukti)
- Pilot LiveKit self-hosted (1 VM, docker) atau Jitsi; tombol “Telepon/Meeting” di Komunitas membuka join URL dengan token dari controller Odoo (peserta = user sesi, scope koloni/channel).
- Simpan metadata di Odoo (model `x_namlah.meeting`: judul, jadwal, peserta, link/room) — reuse pola `namlah_api` (json_ok/json_error, get_actor/service_env).
- Ukur: kualitas media di jaringan 500 PIC/branch, beban server, kepuasan pengguna.

**Fase 3 — Adopsi penuh atau kembali ke A**
- Bila pilot bagus → call native di semua app; Discuss Fase 0 tetap cadangan.
- Bila tidak → pertahankan embed; dokumentasikan keterbatasan.

---

## 6. Kebutuhan infrastruktur & kepatuhan

- **TURN server** (coturn) wajib untuk produksi — STUN saja tidak cukup di belakang NAT simetris (UMKM/POSKO, jaringan seluler).
- **Bus Odoo**: untuk beban notifikasi besar, pastikan longpolling gevent atau websocket diproxy dengan benar di lokal.or.id.
- **DPIA addendum** (`DPIA-ROPA-draf.md`): suara & wajah = data pribadi — tambahkan tujuan, dasar pemrosesan, retensi (recording on/off default **off**), akses (scope koloni), dan lokasi server. Self-hosted LiveKit/Jitsi + coturn menjaga media tetap di Indonesia.
- **Enkripsi**: WebRTC (DTLS-SRTP) bawaan; TLS untuk signaling; jangan ekspos port SFU media selain UDP yang diperlukan.
- **Izin app**: minta runtime permission dengan konteks yang jelas (“diperlukan untuk telepon/video call”) — penting untuk review Play Store.

---

## 7. Risiko & mitigasi

| Risiko | Mitigasi |
|---|---|
| Embed call tidak jalan di Android (manifest/permission) | Fase 0 + tes device nyata sebelum janji ke owner |
| Upgrade Odoo mengubah UI/protokol Discuss | Fase 0 tetap valid (iframe), B dihindari, C immune |
| NAT simetris → call putus | coturn TURN wajib; uji di jaringan seluler |
| Biaya/kompleksitas SFU self-hosted | Pilot kecil dulu; fallback keembed |
| Data suara/video (DPIA) | Recording default off; server lokal; kebijakan akses scope koloni |
| Ketergantungan pada satu vendor open source | LiveKit/Jitsi aktif; community edition cukup untuk scope internal |

---

## 8. Keputusan terbuka untuk owner (DITUTUP 15 Nov 2026 — jawaban di §0)

1. Call ini fitur **MVP** atau fase setelah core order/kasir stabil?
2. **1-on-1** saja, atau butuh **grup/meeting** (multi-peserta)?
3. Preferensi: embed cepat jadi (A) vs investasi native (C, LiveKit self-hosted)?
4. Anggaran/VM untuk SFU + TURN (bisa gabung dengan server Odoo lokal.or.id?)
5. Recording: matikan total (rekomendasi DPIA) atau opsional per-channel?

Usulan tim: **putuskan D (Hybrid)** — kerjakan Fase 0 sekarang, jadwalkan keputusan C setelah pilot.

---

## Lampiran — file & referensi

- Implementasi terkait: `apps/namlah_app/lib/widgets/discuss_embed_web.dart`, `discuss_embed_mobile.dart` (`allow=` iframe sudah berisi `camera; microphone; …`; mobile belum ada permission flow), `discuss_cookie.dart`, `screens/discuss_channel_screen.dart` (native, polling), `android/app/src/main/AndroidManifest.xml` (❌ belum ada `RECORD_AUDIO`/`CAMERA`), `web/index.html`.
- Backend: `namlah-odoo-addons/namlah_discuss/controllers/api.py` (chat native), `komunitas.py`.
- Dokumentasi Odoo: *Conﬁgure ICE servers with Twilio* (19.0), *Discuss* (19.0) — https://www.odoo.com/documentation/19.0/applications/productivity/discuss/ice_servers.html
- Endpoint signaling internal (referensi, **bukan API publik**): `/mail/rtc/channel/join_call`, `/mail/rtc/channel/leave_call`, `/mail/rtc/session/notify_call_members`, `/mail/rtc/session/update_and_broadcast`, `/mail/rtc/channel/upgrade_connection` (sumber 18.0; belum diverifikasi di 20.0).
- Dokumen terkait repo: `API-BASE-URL.md`, `DPIA-ROPA-draf.md`, `DEPLOY-IOT-PUSTAKA.md` (pola deploy website Odoo + tunnel).

---

## 9. Kontrak `/api/livekit/token` (diimplementasikan 15 Nov 2026)

File: `namlah-odoo-addons/namlah_api/controllers/livekit.py` (modul `namlah_api` 20.0.9.0.0).

```
POST /api/livekit/token
Content-Type: application/json   (session cookie Odoo, sama dengan /api/discuss/*)

{"channelId": 123}              → room "namlah-discuss-123" (cek member/visibility channel)
{"room": "namlah-rapat-ratu"}  → room bebas, regex ^namlah-[a-z0-9][a-z0-9-]{0,63}$

200 {"ok": true, "url": "wss://rtc.lokal.or.id", "token": "<JWT HS256>",
     "room": "namlah-discuss-123", "identity": "semut-42-a1b2c3", "expiresAt": "<ISO-8601 UTC>"}
400 body tidak valid · 401 sesi tidak ada · 403 bukan member channel · 404 channel tidak ada
503 namlah.livekit.* belum diset
```

Klaim JWT (HS256, diverifikasi formatnya — kompatibel go-livekit): `iss`=api_key, `sub`=identity (unit `semut-<partnerId>-<rand>` bila partner Semut, else `user-<uid>-<rand>`), `name`=nama partner, `metadata`=JSON `{kind, channelId?, semutId?, koloniCode?}`, `video`=grant `{room, roomJoin, roomCreate, canPublish, canSubscribe, canPublishData}`.

**System Parameters (Settings → Technical → System Parameters) — JANGAN commit ke repo:**

| Key | Contoh | Catatan |
|---|---|---|
| `namlah.livekit.url` | `wss://rtc.lokal.or.id` | wss URL endpoint publik LiveKit |
| `namlah.livekit.api_key` | `AP...` | dari `livekit.yaml` |
| `namlah.livekit.api_secret` | `...` | **RAHASIA** — hanya di server |
| `namlah.livekit.ttl_seconds` | `3600` | opsional (default 3600, clamp 300–21600) |

Smoke test (dari server, setelah deploy + set parameter + restart Odoo):

```bash
curl -s -c/-b cookie.txt -X POST https://lokal.or.id/api/livekit/token \
  -H 'Content-Type: application/json' -d '{"channelId": 1}'
```

Belum diuji di server (modul belum di-update di instance berjalan). Test unit/controller belum ditulis — lihat §0; prioritas berikutnya setelah deploy & smoke test.
