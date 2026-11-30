# LIVE TikTok aktif + Coin Drive — kontrak v1

Dokumen ini melanjutkan `Docs/menus/scent-live-console-api.md`. Tujuannya: connector TikTok LIVE bisa dinyalakan/dimatikan dari konsol tanpa restart proses, dan penonton baru mendapat sapaan + ajakan koin yang jelas, tanpa auto-DM dan tanpa pembayaran.

Batasan tetap:

- `tiktok-live-connector` v2.5.0 adalah paket tidak resmi / reverse-engineering, AGPL-3.0-only. Hanya membaca chat & gift.
- Koin/diamonds adalah label simulasi. Bukan konversi TikTok resmi, bukan pembayaran.
- Tidak ada auto-DM. CTA tetap dimulai viewer.
- ALKAFF tetap `brand.liveQueue=false`; endpoint LIVE/koin mengembalikan `supported:false`.

---

## 1. Connector LIVE (upstream Node LOKAL)

Status saat ini: connector bisa start/stop dinamis dari konsol lewat `/api/live/start` dan
`/api/live/stop` tanpa restart proses. Env `TIKTOK_LIVE_ENABLED=1` + `TIKTOK_USERNAME`
tetap didukung sebagai auto-start saat boot (kompatibilitas).

### Endpoint baru

| Method | Path | Body / query | Response |
|---|---|---|---|
| `GET` | `/api/live/status?channel=` | — | `{ok:true, live:{enabled,connected,username,roomId,reason,lastEventAt,eventCount}, supported:true}` |
| `POST` | `/api/live/start` | `{username, channel?, signApiKey?}` | `{ok:true, live:{...}, message}` |
| `POST` | `/api/live/stop` | `{}` | `{ok:true, live:{...}, message}` |

- Username: 1–32 karakter `[A-Za-z0-9_.]`, `@` depan dibuang.
- `signApiKey` opsional, **tidak pernah dikembalikan** di response/health/log.
- Juga menerima `/alkaff/api/live/*` tetapi harus `200 {ok:true,supported:false,target:'alkaff',reason:'brand.liveQueue=false'}`.
- Jika koneksi gagal (username offline), status `enabled:true, connected:false, reason:<pesan>` dan retry dengan exponential backoff 5s → 10s → 20s → maks 30s + jitter kecil.
- `GET /api/health` tetap memakai `getLiveStatus()` dan boleh ditambah `lastEventAt`, `eventCount`.
- `eventId` harus membaca `event.msgId ?? event.common?.msgId ?? event.eventId ?? event.id` agar protobuf v3 tidak kehilangan dedupe.

Perilaku boot: env lama tetap didukung (backward compatible). `server/index.js` menyimpan handle manager agar `stop()` bisa dipanggil saat restart dinamis.

---

## 2. Coin Drive (akuisisi penonton baru)

Modul baru `server/coin-drive.js`, in-memory per channel.

### Konsep

- `goal`: target koin simulasi untuk mengisi rak, default `50`.
- `progress`: akumulasi tier koin dari gift LIVE maupun simulasi konsol, dibatasi `goal`.
- `leaderboard`: 5 kontributor teratas `{username, coins, rank}`.
- `newViewers`: jumlah username unik yang pernah mengirim chat di channel.
- Prompt koin punya cooldown 45 detik per username; sapaan viewer baru cukup sekali.
- Cooldown hanya membatasi **prompt**, bukan menghitung koin.

### Endpoint

| Method | Path | Response |
|---|---|---|
| `GET` | `/api/coin-drive/state?channel=` | `{ok:true, channel, goal, progress, percent, leaderboard, newViewers, prompt, updatedAt}` |
| `POST` | `/api/coin-drive/prompt` | `{ok:true, command, prompt, allowed, reason?}` |

Body `/api/coin-drive/prompt`: `{channel?, username?, kind?}` dengan `kind` salah satu `welcome`, `coinPrompt`, `thankYou`, `goal`. Jika `allowed=false`, `command=null` dan `reason='cooldown'`.

Contoh `prompt`:

- `welcome`: `Halo @viewer! Kirim 1/2/5/10/20 koin untuk bantu isi rak parfum.`
- `coinPrompt`: `Rak 18/50 terisi. Kirim koin 1 untuk preview botol #12, atau 5 koin untuk pilih bentuk.`
- `thankYou`: `Makasih @viewer! 5 koin masuk. Botol kamu masuk rak terisi.`
- `goal`: `Rak penuh! 50 koin terkumpul. Koin berikutnya jadi mode showcase.`

AlkaFF: `supported:false` seperti endpoint LOKAL-only lain.

### Event & command baru

- Live feed menerima `type: 'viewer-new'` dengan stat `newViewers`.
- Command baru `engagement` masuk allowlist Node, gateway Odoo, Python ALKAFF, dan Flutter:

```json
{
  "command": "engagement",
  "payload": {
    "kind": "welcome",
    "username": "viewer_baru",
    "text": "Halo @viewer_baru! Kirim 1/2/5/10/20 koin untuk bantu isi rak parfum.",
    "tier": 1,
    "progress": 5,
    "goal": 50
  }
}
```

- Saat chat dari username baru: feed `viewer-new` + command `engagement` welcome.
- Saat gift (LIVE atau simulasi): `progress` bertambah, leaderboard diperbarui, command `engagement` kind `thankYou` hanya bila cooldown per user mengizinkan.
- Host bisa memicu prompt manual lewat `/api/coin-drive/prompt`.

---

## 3. Theater & konsol web

### Theater (`index.html`, `styles.css`, `src/main.js`)

- Overlay `#engagement-banner` (atas tengah, di bawah zona kamera) menampilkan `text` dari command `engagement` selama ~6 detik, dengan tag kind.
- Panel `#coin-goal` (kanan atas) menampilkan `progress/goal`, persen, dan 5 leaderboard; di-refresh dari `/api/coin-drive/state` tiap 3 detik hanya untuk brand LOKAL.
- Keduanya tidak menghalangi interaksi (`pointer-events:none` kecuali tombol).
- Fallback WebGL tetap memuat contoh prompt koin.

### Konsol web (`console.html`, `src/console.js`)

- Kartu baru “Akuisisi koin LIVE”:
  - input username TikTok + tombol **Hubungkan LIVE** / **Putuskan**;
  - status connector dari `/api/live/status` (atau `/api/health` kompatibel);
  - progress goal + leaderboard;
  - tombol **Salin prompt koin**, **Sapa viewer baru**, **Prompt terima kasih** yang memanggil `/api/coin-drive/prompt` lalu menyalin teks ke clipboard;
  - penjelasan: simulasi, bukan pembayaran, viewer yang memulai DM.
- Untuk ALKAFF kartu disembunyikan atau menampilkan placeholder `supported:false`.

---

## 4. Gateway Sarang Semut

Prefix tetap `/scent/console/v1/`. Tambah:

| Method | Path |
|---|---|
| `GET` | `/live/status?target=&channel=` |
| `POST` | `/live/start?target=&channel=` body `{username, signApiKey?}` |
| `POST` | `/live/stop?target=&channel=` |
| `GET` | `/coin-drive/state?target=&channel=` |
| `POST` | `/coin-drive/prompt?target=&channel=` body `{username?, kind?}` |

- Target ALKAFF → `200 {ok:true,supported:false,target:'alkaff',reason:'brand.liveQueue=false'}`.
- Whitelist path downstream; `signApiKey` diteruskan ke upstream tetapi tidak dikembalikan ke klien.
- Command `engagement` ditambahkan ke `_SCENT_COMMANDS`.

---

## 5. Flutter Sarang Semut

- `gatewayScentCommands` ditambah `engagement`.
- Helper baru di `contracts.dart`: `ScentLiveStatus.fromJson`, `CoinDriveState.fromJson`, `coinPromptKinds`, `formatCoinPrompt`.
- `api.dart`: `fetchLiveStatus`, `startLive`, `stopLive`, `fetchCoinDrive`, `requestCoinPrompt`.
- Layar konsol: panel “Akuisisi koin LIVE” hanya aktif saat `liveConnector=true`; input username, tombol Hubungkan/Putuskan, progress goal, leaderboard, tombol salin prompt.
- Tetap ada disclaimer simulasi & tidak auto-DM.

---

## 6. Acceptance criteria

1. `POST /api/live/start {username:'akun_live'}` mengubah status menjadi `enabled:true`; saat connector tersambung `connected:true` dan event chat/gift masuk tanpa restart.
2. `POST /api/live/stop` menghentikan reconnect dan status `enabled:false, reason:'dihentikan'`.
3. Chat pertama dari username baru memunculkan `viewer-new` dan command `engagement` welcome.
4. Gift naikkan `progress` dan leaderboard; cooldown mencegah prompt berulang tetapi tidak memotong koin.
5. Theater menampilkan banner sapaan/prompt dan panel goal.
6. Konsol web & Flutter bisa start/stop dan menyalin prompt koin.
7. Gateway meneruskan endpoint baru; ALKAFF `supported:false`.
8. Test: semua test Node lulus, Python gateway lulus, Flutter analyze & test lulus, build & smoke LOKAL/ALKAFF lulus.

### Bukti verifikasi 2026-11-30

Server lokal `http://127.0.0.1:8089` dipakai untuk uji runtime (bukan API TikTok resmi):

| Uji | Hasil |
| --- | --- |
| `npm test` | 53/53 lulus, 0 gagal |
| `python -m unittest scripts.tests.test_namlah_web_scent_console scripts.tests.test_alkaff_control_bus` | 27 test OK |
| `flutter analyze` | No issues found |
| `flutter test` | 33/33 lulus |
| `npm run build` | Vite OK |
| `npm run smoke` (LOKAL) | `engagementBanner:true`, `coinGoal:true`, kontrol koin lengkap |
| `BRAND=alkaff npm run smoke` | `coinGoalHidden:true`, kartu LIVE `supported:false` |
| `POST /api/live/start` | `200`, `enabled:true`, username dibersihkan; akun belum LIVE → `connected:false` dengan alasan dari connector |
| `POST /api/live/stop` | `200`, `enabled:false`, `reason:'dihentikan'` |
| `POST /control` chat + `/api/gift-queue` | `viewer-new`, `engagement/welcome`, `engagement/thankYou`, `progress:5`, `newViewers:1`, leaderboard 1 |
| Gift kedua dari user sama | `progress:7`, koin tetap dihitung; prompt `allowed:false reason:'cooldown'` |
| `/alkaff/api/live/status`, `/alkaff/api/coin-drive/state` | `200 {"ok":true,"supported":false,"reason":"brand.liveQueue=false"}` |

### Deploy publik 2026-11-30

Build terbaru sudah live di `https://scent.lokal.or.id/` dari `dist/` hasil `npm run build`:

| Uji publik | Hasil |
| --- | --- |
| `GET /` | `200`, HTML memuat `engagement-banner` dan `coin-goal` |
| `GET /api/health` | `200`, brand `lokal`, `live.enabled:false` |
| `GET /api/live/status` | `200 {"ok":true,"supported":true,"live":{...}}` |
| `GET /api/coin-drive/state` | `200` |
| `BASE_URL=https://scent.lokal.or.id npm run smoke` | `SMOKE OK` (theater, konsol, quotation) |

Catatan infra: CNAME `scent.lokal.or.id` diarahkan ke tunnel khusus
`scent-pc-linux` (`193732ec-4f6a-4c55-8704-77a7ae4677b9`) yang hanya dijalankan
di PC Linux tempat theater berjalan. Ingress hostname yang sama pada tunnel
`namlah` dan `nml-app` sudah dihapus agar tidak ada dua origin yang melayani
hostname yang sama (dulu connector Windows yang tanpa layanan `8089` menyebabkan
`502`). Aset statis kini dikirim dengan `Cache-Control: no-store` untuk mencegah
CDN menyimpan `404` lama. `Cache-Control` ini ditambahkan di `server/index.js`
bersama hash aset baru.

Yang **belum** bisa dibuktikan dari workstation: koneksi `connected:true` ke akun
TikTok yang sedang LIVE dan event nyata masuk, karena username LIVE serta opsional
`signApiKey` harus diberi operator. Gateway `namlah.lokal.or.id/scent/console/v1/`
juga masih `502` karena Odoo `namlah_web` belum tersedia di origin publik; konsol
web di `scent.lokal.or.id/console.html` sudah bisa memakai API upstream langsung.

---

## 7. Keamanan

- Endpoint start/stop masih `auth='public'` mengikuti gateway existing; sebelum data nyata tambahkan token/sesi & rate limit.
- Jangan log `signApiKey`, jangan kembalikan ke response.
- Rate limit prompt hanya untuk UX; jangan menjadikan ini pembatas gift nyata.
