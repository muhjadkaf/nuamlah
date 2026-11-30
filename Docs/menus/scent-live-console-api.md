# Scent Live Console API v1 — kontrak konsol universal Sarang Semut

Dokumen ini adalah **sumber kebenaran** untuk mengubah menu “Alkaff Live Console” di
Sarang Semut menjadi konsol yang bisa memilih dan mengatur **dua target**:

| Target | Brand | Host publik | Upstream internal | Kontrak bus |
|---|---|---|---|---|
| `lokal` | `lokal` | `https://scent.lokal.or.id` | `http://127.0.0.1:8089` | nested, cursor awal `0`, prefix quote `LOK` |
| `alkaff` | `alkaff` | `https://alkaff.lokal.or.id` (alias `alkaf.`) | `http://127.0.0.1:8088` | flat, cursor awal `-1`, prefix quote `ALK` |

Konsol Flutter di `/app` **tidak boleh memanggil dua host publik secara langsung**.
Semua request lewat gateway same-origin Odoo `namlah_web` di host
`namlah.lokal.or.id`, prefix `/scent/console/v1/`.

Prinsip:

1. **Satu UI, dua target.** UI menampilkan kemampuan (capabilities) dari target aktif;
   fitur yang tidak didukung tetap terlihat sebagai “tidak tersedia”, bukan error.
2. **API mendeskripsikan diri.** Setiap upstream menyediakan endpoint
   `capabilities`; gateway menormalkannya.
3. **Perintah theater sama.** Nama command tidak berubah antar target. Gateway yang
   menerjemahkan path/kontrak state.
4. **Simulasi tetap simulasi.** Tidak ada pembayaran, auto-DM, atau API TikTok resmi.
   Koin/diamonds/gift queue adalah label simulasi.

---

## 1. Endpoint upstream yang harus tersedia

### 1.1 Node LOKAL (`scent.lokal.or.id`)

Tambahan:

| Method | Path | Fungsi |
|---|---|---|
| `GET` | `/api/capabilities` | Deskripsi statis feature/command/limit theater LOKAL |

Endpoint yang sudah ada dan dipakai gateway:

`GET /api/health`, `GET|POST /control`, `GET|POST /control/state`,
`GET|POST /api/gift-queue`, `POST /api/gift-queue/serve`,
`GET /api/live-events`, `GET|POST /api/quote`, `GET /api/quote/<id>`,
`GET /api/recommendations`, `GET /api/avatar`.

Endpoint LIVE + Coin Drive yang dipakai gateway (detail kontrak ada di
`Docs/live-tiktok-coin-drive.md`):

| Method | Path | Fungsi |
|---|---|---|
| `GET` | `/api/live/status?channel=` | Status connector LIVE |
| `POST` | `/api/live/start` | Hubungkan akun TikTok (`username`, opsional `signApiKey`) |
| `POST` | `/api/live/stop` | Putuskan connector |
| `GET` | `/api/coin-drive/state?channel=` | Goal, progress, leaderboard, viewer baru |
| `POST` | `/api/coin-drive/prompt` | Prompt manual `welcome`/`coinPrompt`/`thankYou`/`goal` |

Alias `/alkaff/api/live/*` pada Node LOKAL tidak dipakai gateway; target
`alkaff` langsung dijawab `supported:false` oleh gateway.

### 1.2 Python ALKAFF (`alkaff.lokal.or.id`)

Tambahan/perubahan:

| Method | Path | Fungsi |
|---|---|---|
| `GET` | `/alkaff/api/capabilities` | Deskripsi statis feature/command/limit theater ALKAFF |
| `POST` | `/alkaff/control` | Tambah command theater yang sebelumnya ditolak |
| `GET` | `/alkaff/control?channel=&since=&limit=` | Tetap |
| `GET|POST` | `/alkaff/control/state?channel=` | Tetap flat, tapi tambah field state theater |
| `GET|POST` | `/alkaff/api/quote` | Tetap |
| `GET` | `/alkaff/api/recommendations?keyword=&limit=` | Proxy katalog Odoo, tetap |

Command yang **wajib** diterima bus ALKAFF (selain yang sudah ada):

```text
viewer, bottle, zoom, bottleExit, zoomOut, racks,
cameraZoomIn, cameraZoomOut, shape, previewBottle, fillBottle,
serveGift, engagement, inject, shake, dye, cap, aroma, showcase,
process, processStage
```

Command mekanisme botol (`inject`, `shake`, `dye`, `cap`, `aroma`, `showcase`)
dan adegan `inject`/`shake` diterima oleh kedua brand sebagai efek theater.
SOP peracikan (`process`, `processStage`) juga diterima kedua brand; eksekusinya
memakai rig yang sama, jadi tidak ada endpoint tambahan.
Semua tetap simulasi; menerima command tidak mengaktifkan connector,
`liveQueue`, atau pembayaran untuk ALKAFF.

Payload yang dikenal theater (semua opsional bila memakai botol aktif):

| Command | Payload | Efek |
|---|---|---|
| `dye` | `{dye, number?}` | Pilih salah satu `dyePresets`; warna cairan bertransisi. |
| `cap` | `{cap, number?}` | Ganti salah satu `capTypes`; animasi buka tutup mengikuti `style`. |
| `aroma` | `{text}` | Tulis kalimat aroma khusus ke papan LED. |
| `inject` | `{dye?, number?, username?}` | Buka tutup, turunkan jarum, suntik pewarna. |
| `shake` | `{dye?, number?}` | Kocok botol; `dye` opsional ikut mengubah warna saat diguncang, warna hasil injeksi tidak di-reset. |
| `showcase` | `{dye?, number?}` | Ganti model, suntik, lalu kocok. |
| `process` | `{number?, username?}` | Putar SOP lengkap: formula → dosing → blending → macerate → filter → QC (≈12,8 detik). |
| `processStage` | `{stage: 0..5}` | Tampilkan satu tahap SOP tanpa menjalankan urutan. |

Katalog hanya berisi turunan dari sepuluh botol fisik asli (`realBottleBaseCount=10`):
Diamond Slim, Kotak Lembut bening, Silinder Panjang, Silinder bening, Silinder
matte, Kotak Lembut matte, Persegi Bevel, **Frame Kotak**, **Frame Tinggi**, dan
**Facet Hitam**. Frame Kotak/Tinggi memakai bingkai timbul bertingkat di depan
botol; Facet Hitam memakai badan gelap berfacet. Ketiganya memakai tutup hitam
bertekstur dengan rim logam di atas dan bawah (`blackRim`). Botol Frame tersedia
dalam kuning, merah, biru, coklat, hijau, dan hitam sesuai foto. `bottleFinishes`
berisi `clear`/`matte`; `capFinishes` berisi `black`, `silver`, `silverRing`, dan
`blackRim`. `bottleModelCount=50` adalah 50 SKU ukuran/warna/aroma yang
**seluruhnya** diturunkan dari kesepuluh botol itu; tidak ada silhouette fiktif.
Nomor `1–50` menjadi isi rak, `51–100` kostum warna/aroma dari model yang sama.
`capTypes` tetap delapan gaya animasi buka sebagai efek simulasi, dan
`dyePresets` berisi sepuluh warna. Papan LED menampilkan model, finishing, tutup,
aroma, warna, dan petunjuk membuka tutup.

Command `engagement` hanya diterima supaya perintah yang dikirim tidak sengaja
tidak ditolak. Penerimaan command ini **tidak** mengaktifkan `liveQueue`,
connector, atau antrean gift untuk ALKAFF.

Field state ALKAFF yang **wajib** ditambahkan ke `_DEFAULT_STATE` agar status konsol
sama dengan LOKAL:

```text
mixFill, labelUser, bottleShape, layout, cameraZoom, auto, quality, webgl, giftQueue
```

`liveConnector`, `giftQueue`, `liveEvents`, dan `avatarProxy` tetap `false` untuk
ALKAFF. Jangan mengubah keputusan `brand.liveQueue = false`.

---

## 2. Gateway Sarang Semut

Base: `/scent/console/v1/`. Host gate sama seperti `/app`: hanya
`namlah.lokal.or.id`. Response JSON selalu `Cache-Control: no-store` dan
`X-Content-Type-Options: nosniff`.

### 2.1 Format error

Semua error memakai bentuk:

```json
{
  "ok": false,
  "error": {"code": "INVALID_TARGET", "message": "Target tidak dikenal"},
  "target": "alkaff"
}
```

Kode: `INVALID_TARGET`, `INVALID_CHANNEL`, `INVALID_BODY`, `UPSTREAM_ERROR`,
`UNSUPPORTED`, `METHOD_NOT_ALLOWED`, `RATE_LIMITED`.

### 2.2 `GET /scent/console/v1/targets`

```json
{
  "ok": true,
  "targets": [
    {
      "id": "lokal",
      "label": "LOKAL · scent.lokal.or.id",
      "brand": "lokal",
      "theaterUrl": "https://scent.lokal.or.id/",
      "defaultChannel": "live"
    },
    {
      "id": "alkaff",
      "label": "ALKAFF · alkaff.lokal.or.id",
      "brand": "alkaff",
      "theaterUrl": "https://alkaff.lokal.or.id/",
      "defaultChannel": "live"
    }
  ]
}
```

### 2.3 `GET /scent/console/v1/capabilities?target=lokal`

Response dinormalisasi:

```json
{
  "ok": true,
  "target": "lokal",
  "brand": "lokal",
  "service": "lokal-scent-theater",
  "contract": {
    "state": "nested",
    "cursorStart": 0,
    "controlPath": "/control",
    "statePath": "/control/state"
  },
  "features": {
    "chat": true,
    "scene": true,
    "coinTiers": true,
    "bottleShapes": true,
    "bottlePreview": true,
    "racks": true,
    "zoom": true,
    "quote": true,
    "variant": true,
    "giftQueue": true,
    "liveEvents": true,
    "avatarProxy": true,
    "liveConnector": true,
    "catalog": true,
    "batch": true,
    "presets": true,
    "injection": true,
    "shaking": true,
    "dyeing": true,
    "aromaBoard": true,
    "capMechanisms": true,
    "bottleModels50": true,
    "perfumeryProcess": true
  },
  "commands": ["chat", "keyword", "scene", "viewer", "bottle", "bottleExit",
               "zoom", "zoomOut", "racks", "cameraZoomIn", "cameraZoomOut",
               "shape", "previewBottle", "fillBottle", "play", "reset",
               "split", "clearChat", "gift", "serveGift", "variant",
               "engagement", "inject", "shake", "dye", "cap", "aroma",
               "showcase", "process", "processStage"],
  "scenes": ["boot", "scan", "mix", "analyze", "result", "bottle", "racks",
             "inject", "shake", "process"],
  "coinTiers": [1, 2, 5, 10, 20],
  "capTypes": [{"id": "screw", "label": "Ulir", "style": "spinLift", "hint": "diputar lalu diangkat"}],
  "capFinishes": [{"id": "black", "label": "Hitam"}, {"id": "silver", "label": "Silver"}, {"id": "silverRing", "label": "Silver + cincin"}, {"id": "blackRim", "label": "Hitam tekstur + rim"}],
  "bottleFinishes": [{"id": "clear", "label": "Bening"}, {"id": "matte", "label": "Matte"}],
  "realBottleBaseCount": 10,
  "dyePresets": [{"id": "bening", "label": "Bening Kristal", "hex": "#a9dbe4"}],
  "bottleModelCount": 50,
  "shapeCount": 100,
  "emptyRackCount": 50,
  "quality": ["auto", "low", "medium", "high", "ultra"],
  "orientations": ["auto", "vertical", "horizontal"],
  "limits": {
    "commandsPerChannel": 200,
    "liveEventsPerChannel": 80,
    "giftQueue": 100,
    "avatarBytes": 2000000,
    "bodyBytes": 262144
  },
  "upstream": {"ok": true, "health": {"ok": true}}
}
```

Untuk `target=alkaff`, `features.giftQueue/liveEvents/avatarProxy/liveConnector`
bernilai `false`, `contract.state = "flat"`, `cursorStart = -1`, dan command tetap
mencakup daftar theater di atas. Bila upstream tidak merespons, gateway tetap
mengembalikan capability statis dengan `upstream.ok = false` dan `upstream.error`.

### 2.4 Bus

| Method | Path gateway | Mapping upstream |
|---|---|---|
| `GET` | `/control?target=&channel=&since=&limit=` | `GET /control?...` atau `/alkaff/control?...` |
| `POST` | `/control?target=&channel=` | `POST /control` atau `/alkaff/control` |
| `POST` | `/control/batch?target=&channel=` | beberapa POST bus berurutan |

Body POST universal:

```json
{"source": "namlah-scent-console", "command": "scene", "payload": {"scene": "racks"}}
```

Response POST:

```json
{"ok": true, "target": "lokal", "channel": "live", "command": {"id": 12}}
```

Batch:

```json
{
  "channel": "live",
  "source": "namlah-scent-console",
  "commands": [
    {"command": "reset", "payload": {}},
    {"command": "scene", "payload": {"scene": "racks"}},
    {"command": "previewBottle", "payload": {"number": 12, "zoom": true}}
  ]
}
```

```json
{
  "ok": true,
  "results": [
    {"index": 0, "command": "reset", "ok": true, "id": 13},
    {"index": 1, "command": "scene", "ok": true, "id": 14}
  ],
  "cursor": 14
}
```

Maksimal 20 command per batch. Command gagal tidak menghentikan batch.

### 2.5 State

| Method | Path | Mapping |
|---|---|---|
| `GET` | `/state?target=&channel=` | `GET /control/state` atau `/alkaff/control/state` |
| `POST` | `/state?target=&channel=` | `POST /control/state` (nested) atau flat untuk ALKAFF |

Response GET selalu:

```json
{"ok": true, "target": "alkaff", "channel": "live", "contract": "flat", "state": {}}
```

Request POST universal selalu memakai `{state:{...}}`. Gateway melakukan konversi:

- `lokal` → `{channel, state:{...}}`
- `alkaff` → `{channel, ...field yang diizinkan _DEFAULT_STATE}`

### 2.6 Fitur LOKAL-only

Gateway tetap menyediakan endpoint ini untuk dua target, tetapi mengembalikan
`supported:false` (HTTP 200) saat target ALKAFF supaya UI bisa menampilkan placeholder.

| Method | Path gateway |
|---|---|
| `GET` | `/gift-queue?target=&channel=` |
| `POST` | `/gift-queue?target=&channel=` |
| `POST` | `/gift-queue/serve?target=&channel=` |
| `GET` | `/live-events?target=&channel=&since=` |
| `GET` | `/health?target=` |
| `GET` | `/live/status?target=&channel=` |
| `POST` | `/live/start?target=&channel=` body `{username, signApiKey?}` |
| `POST` | `/live/stop?target=&channel=` |
| `GET` | `/coin-drive/state?target=&channel=` |
| `POST` | `/coin-drive/prompt?target=&channel=` body `{username?, kind?}` |

Contoh response tidak didukung:

```json
{"ok": true, "supported": false, "target": "alkaff", "reason": "brand.liveQueue=false", "queue": [], "served": []}
```

Untuk kelima endpoint LIVE/Coin Drive di atas, target `alkaff` juga selalu
`200 {ok:true,supported:false,target:'alkaff',reason:'brand.liveQueue=false'}`
tanpa proxy ke upstream. Untuk `lokal`, gateway memetakan ke path yang
di-whitelist: `/api/live/status`, `/api/live/start`, `/api/live/stop`,
`/api/coin-drive/state`, `/api/coin-drive/prompt` (query `channel` dibangun
ulang, bukan diteruskan mentah).

Validasi gateway:
`username` cocok `/^@?[A-Za-z0-9_.]{1,32}$/` (karakter `@` depan dibuang sebelum
dikirim ke upstream), `kind` salah satu `welcome`, `coinPrompt`, `thankYou`,
`goal`, `channel` memakai regex channel yang sudah ada, dan body dibatasi 256 KiB
seperti endpoint lain. `signApiKey` diteruskan ke upstream tetapi dihapus dari
payload sebelum response dikembalikan; jangan pernah menuliskannya ke log.

### 2.7 Quotation & katalog

| Method | Path | Mapping |
|---|---|---|
| `GET` | `/quote/<id>?target=` | `/api/quote/<id>` atau `/alkaff/api/quote/<id>` |
| `POST` | `/quote?target=` | `/api/quote` atau `/alkaff/api/quote` |
| `GET` | `/catalog?target=&keyword=&limit=` | `/api/recommendations` atau `/alkaff/api/recommendations` |

Response `/catalog` dinormalisasi:

```json
{"ok": true, "target": "lokal", "keyword": "kopi", "theme": {}, "products": [], "limit": 3}
```

### 2.8 Presets & theater URL

| Method | Path | Fungsi |
|---|---|---|
| `GET` | `/presets` | Daftar preset bawaan |
| `POST` | `/presets/<id>/apply?target=&channel=` | Menjalankan preset lewat batch |
| `GET` | `/theater-url?target=&channel=&orientation=&quality=` | URL theater siap pakai |

Preset bawaan:

| ID | Command |
|---|---|
| `obs-vertical` | `reset`, `scene racks`, `scene bottle` |
| `showcase-12` | `reset`, `previewBottle #12`, `cameraZoomOut` |
| `quote-mode` | `scene result`, `variant EDP` |
| `clean-start` | `reset`, `clearChat` |

`orientation` default `vertical`; `quality` default `auto`.

---

## 3. Perubahan UI konsol Sarang Semut

- Label menu: **“Scent Live Console”** (deskripsi: “Kontrol theater LOKAL & ALKAFF”).
- Header menampilkan target aktif, brand, kontrak bus, dan status upstream.
- Segmented control target: `LOKAL` / `ALKAFF`.
- Saat target berubah: reset channel ke `live`, reset status, muat ulang
  capabilities, mulai polling state, dan perbarui URL theater.
- Panel tetap urut: alur chat, koin, sutradara adegan, bentuk botol, quotation,
  gift/live event, preset, status, disclaimer.
- Fitur `supported:false` dirender sebagai kartu abu-abu dengan alasan, bukan error.
- Tombol buka theater memakai `url_launcher` dengan URL dari `/theater-url`.
- Tetap ada tombol salin DM manual; **tidak ada auto-DM**.
- Kartu “Akuisisi koin LIVE” (detail di `Docs/live-tiktok-coin-drive.md`)
  memakai `/live/status`, `/live/start`, `/live/stop`, `/coin-drive/state`, dan
  `/coin-drive/prompt`. Untuk `alkaff` kartu menampilkan placeholder
  `supported:false`, bukan error.

---

## 4. Acceptance criteria

1. `GET /scent/console/v1/targets` mengembalikan dua target pada host
   `namlah.lokal.or.id`; host lain `404`.
2. `capabilities` untuk `lokal` dan `alkaff` berbeda sesuai tabel di atas.
3. Command `racks`, `bottle`, `previewBottle`, `cameraZoomIn` diterima oleh
   **kedua** upstream.
4. State ALKAFF memuat `bottleShape`, `layout`, `cameraZoom`, `labelUser`, dll.
5. Batch menjalankan banyak command tanpa race dan mengembalikan `results`.
6. Gift queue/live events hanya aktif untuk `lokal`; ALKAFF menampilkan
   `supported:false`.
7. UI Flutter bisa berganti target tanpa reload aplikasi dan tidak menampilkan
   error saat fitur LOKAL-only tidak tersedia di ALKAFF.
8. Test: Node test, Python bus test, Python gateway test, Flutter test,
   `flutter analyze`, Vite build, dan smoke browser tetap lulus.
9. Gateway meneruskan endpoint LIVE/Coin Drive untuk `lokal`, tidak
   mengembalikan `signApiKey`, dan mengembalikan `supported:false` untuk
   `alkaff`. Command `engagement` diterima gateway dan bus Alkaff tanpa
   mengaktifkan `liveQueue`/connector/antrian gift.

---

## 5. Catatan keamanan

Gateway `auth='public'`, `csrf=False` mengikuti pola `/app` karena konsol adalah
alat simulasi internal. Sebelum dipakai dengan data nyata, tambahkan
`X-Console-Token` atau sesi Odoo, origin check, dan rate limit per pengguna.
Jangan pernah menjadikan endpoint ini sebagai pembayaran atau pengirim DM.
`signApiKey` hanya boleh dikirim ke upstream LOKAL, tidak boleh muncul di
response gateway maupun log. Koin/diamonds tetap label simulasi.
