# Deploy Namlah (self-hosted)

Topologi repo untuk server target dengan DB **`nml`**. Path di bawah adalah
placeholder; operator menggantinya di server. Jangan simpan token Cloudflare,
password DB, atau token admin di repo.

## Arsitektur

| Host | Tujuan | Upstream |
| --- | --- | --- |
| `nml.lokal.or.id` | Odoo DB `nml` (web + API) | `127.0.0.1:8071` |
| `namlah.lokal.or.id` | Webapp superapp Namlah di `/app` (modul `namlah_web`, host-gated) + **gateway konsol universal** `/scent/console/v1/` | `127.0.0.1:8071` |
| `app.lokal.or.id` | Flutter web superapp Namlah (statis + proxy `/api/`) | `127.0.0.1:8085` → `8071` |
| `scent.lokal.or.id` | Theater LOKAL 3D (build bersama `apps/lokal_scent_theater/dist`), API + bus LOKAL | `127.0.0.1:8089` |
| `alkaff.lokal.or.id`, `alkaf.lokal.or.id` | Theater ALKAFF 3D (build bersama `apps/lokal_scent_theater/dist`), quote, proxy `/alkaff/api/` + bus kontrol | `127.0.0.1:8088` → `8071` |

Flutter di `/app` tidak memanggil `scent.lokal.or.id` / `alkaff.lokal.or.id` secara langsung.
Semua perintah konsol melewati gateway same-origin `/scent/console/v1/` pada host
`namlah.lokal.or.id`; gateway yang memilih upstream sesuai `?target=lokal|alkaff`.

`nml`/`app`/`namlah`/`alkaff` sebaiknya memakai satu tunnel Cloudflare yang
sama di server target. Unit contoh ada di `deploy/cloudflared-nml.service`;
token tunnel berada di luar repo. Pemindahan Public Hostname dilakukan operator
di Cloudflare Zero Trust, lalu CNAME proxied tetap di DNS.

> DB `namlah` lama tidak ikut dipindah. Ini cutover ke DB `nml`.

## Build Flutter web

### Namlah di `namlah.lokal.or.id/app/`

```bash
./deploy/build-namlah-web.sh
```

Script memakai `--base-href /app/` dan API base `https://namlah.lokal.or.id`.
Hasil copy ke `apps/namlah_app/build/namlah_web`, sesuai default
`NAMLAH_WEB_ROOT` di `namlah_web/controllers/main.py`. Build ini **tidak**
boleh memakai `base-href /` karena aset akan jatuh ke route Odoo lain.

Override yang tersedia: `FLUTTER`, `NAMLAH_WEB_ROOT`, `NAMLAH_WEB_ORIGIN`.

### Namlah di `app.lokal.or.id`

```bash
./deploy/build.sh
```

Script memakai `--base-href /` dan API base `https://app.lokal.or.id`.
Output default `deploy/www/` (diabaikan git) dan bisa diubah lewat
`NAMLAH_WEB_WWW`.

### Theater Alkaff (engine Three.js bersama)

```bash
cd apps/lokal_scent_theater
npm ci
npm run build
npm run smoke                       # brand LOKAL
BRAND=alkaff npm run smoke          # brand ALKAFF (PowerShell: $env:BRAND='alkaff')
```

Build ditulis ke `apps/lokal_scent_theater/dist` dan dipakai oleh dua host:
`scent.lokal.or.id` (layer Node, port `8089`) dan `alkaf.lokal.or.id`
(`deploy/alkaff-web.service`, port `8088`). Brand dipilih dari hostname `alkaf.*`
atau `?brand=alkaff`; katalog Alkaff ada di `data/alkaff/` (generated).

Path quotation `/quote/<id>` dilayani oleh `quote.html` pada build yang sama.

Routing publik `scent.lokal.or.id` kini memakai tunnel `nml-app`
(`f0bab5e8-6938-4d3e-94e0-de4e4e9dd509`) yang berjalan di PC Windows tempat node
theater berjalan, ke origin `127.0.0.1:8089`. Ingress `scent.lokal.or.id` ditambahkan
ke konfigurasi `nml-app` dan CNAME DNS-nya diubah ke
`f0bab5e8-6938-4d3e-94e0-de4e4e9dd509.cfargotunnel.com` (proxied). Tunnel khusus
`scent-pc-linux` (`193732ec-4f6a-4c55-8704-77a7ae4677b9`) tidak dipakai lagi;
contoh unitnya tersisa di `deploy/cloudflared-scent.service` sebagai referensi.
File statis dari `dist/` dikirim dengan `Cache-Control: no-store` supaya CDN tidak
menyimpan `404` dari build lama.

## Service

```bash
systemctl --user daemon-reload
systemctl --user enable --now namlah-web.service alkaff-web.service \
  lokal-scent-theater.service cloudflared-scent.service
```

| Unit | Port | Fungsi |
| --- | --- | --- |
| `odoo-nml.service` | 8071 | Odoo DB `nml` |
| `namlah-web.service` | 8085 | Build Namlah untuk `app.lokal.or.id` |
| `alkaff-web.service` | 8088 | Build Three.js bersama + `/quote/<id>` + quote API + `/alkaff/api/` proxy + bus kontrol |
| `lokal-scent-theater.service` | 8089 | Theater LOKAL + bus + connector TikTok LIVE |
| `cloudflared-scent.service` | — | Tunnel khusus `scent.lokal.or.id` → `127.0.0.1:8089` dari PC ini |

`deploy/serve.py` dipakai ulang oleh dua unit web. `namlah-web.service` mematikan
bus (`ALKAFF_CONTROL_ENABLED=0`); `alkaff-web.service` mengaktifkannya.

Untuk host `namlah.lokal.or.id`, webapp disajikan langsung oleh Odoo lewat
`namlah_web`, jadi tidak perlu service port 8085 untuk host itu. Modul yang sama
menyajikan gateway konsol di prefix `/scent/console/v1/` (host-gated: host lain `404`).

## Gateway konsol universal `/scent/console/v1/`

Menu **Scent Live Console** di `/app` memakai satu UI dengan pemilih target
`LOKAL` / `ALKAFF`. Kontrak sumber kebenaran ada di
[`Docs/menus/scent-live-console-api.md`](../Docs/menus/scent-live-console-api.md).

| Target | Host publik | Env gateway | Upstream internal | Kontrak bus |
| --- | --- | --- | --- | --- |
| `lokal` | `https://scent.lokal.or.id` | `SCENT_CONSOLE_LOKAL_UPSTREAM` | `http://127.0.0.1:8089` | nested, cursor awal `0`, prefix quote `LOK` |
| `alkaff` | `https://alkaff.lokal.or.id` (alias `alkaf.`) | `SCENT_CONSOLE_ALKAFF_UPSTREAM` | `http://127.0.0.1:8088` | flat, cursor awal `-1`, prefix quote `ALK` |

Kedua env tercantum dengan komentar di `deploy/namlah-web.service` sebagai rujukan
operator; sajikan nilai yang sama pada unit Odoo (`deploy/odoo-nml.service`) yang
menjalankan `namlah_web`. Jangan mengarahkan kedua env ke port yang sama.

Endpoint utama gateway:

| Method | Path | Fungsi |
| --- | --- | --- |
| `GET` | `/scent/console/v1/targets` | Daftar dua target + `theaterUrl` |
| `GET` | `/scent/console/v1/capabilities?target=...` | Feature/command/limit upstream yang dinormalkan |
| `GET/POST` | `/scent/console/v1/control?target=&channel=...` | Bus command (mapping `/control` atau `/alkaff/control`) |
| `POST` | `/scent/console/v1/control/batch?target=&channel=...` | Maks. 20 command, `results` + `cursor` |
| `GET/POST` | `/scent/console/v1/state?target=&channel=...` | State nested/flat; POST selalu `{state:{...}}` |
| `GET/POST` | `/scent/console/v1/gift-queue?target=&channel=...` | `supported:false` untuk `alkaff` |
| `POST` | `/scent/console/v1/gift-queue/serve?target=&channel=...` | `supported:false` untuk `alkaff` |
| `GET` | `/scent/console/v1/live-events?target=&channel=&since=...` | `supported:false` untuk `alkaff` |
| `GET` | `/scent/console/v1/health?target=...` | `supported:false` untuk `alkaff` |
| `GET` | `/scent/console/v1/live/status?target=&channel=...` | Status connector LIVE; `supported:false` untuk `alkaff` |
| `POST` | `/scent/console/v1/live/start?target=&channel=...` | Body `{username, signApiKey?}`; secret tidak dikembalikan |
| `POST` | `/scent/console/v1/live/stop?target=&channel=...` | Putuskan connector; `supported:false` untuk `alkaff` |
| `GET` | `/scent/console/v1/coin-drive/state?target=&channel=...` | Goal/progress/leaderboard; `supported:false` untuk `alkaff` |
| `POST` | `/scent/console/v1/coin-drive/prompt?target=&channel=...` | Body `{username?, kind?}`; `supported:false` untuk `alkaff` |
| `GET/POST` | `/scent/console/v1/quote[...]?target=...`, `/catalog?target=...` | Quote + katalog Odoo |
| `GET` | `/scent/console/v1/presets` | Daftar preset bawaan |
| `POST` | `/scent/console/v1/presets/<id>/apply?target=&channel=...` | Jalankan preset via batch |
| `GET` | `/scent/console/v1/theater-url?target=&channel=&orientation=&quality=` | URL theater siap pakai |

Response gateway selalu `Cache-Control: no-store` dan `X-Content-Type-Options: nosniff`.

### Connector LIVE LOKAL (opsional)

Cara utama: buka **Scent Live Console**, pilih target `LOKAL`, isi username TikTok,
lalu klik **Hubungkan LIVE**. Konsol memanggil `POST /scent/console/v1/live/start`;
connector bisa start/stop tanpa restart service. Jika akun belum LIVE, status menjadi
`enabled:true, connected:false` dan connector retry otomatis 5s→10s→20s→30s+jitter.

Cara lama (kompatibilitas boot) tetap didukung lewat env pada
`deploy/lokal-scent-theater.service`:

- `TIKTOK_LIVE_ENABLED=1` — aktifkan modul connector saat boot.
- `TIKTOK_USERNAME=akun_live` — akun default; `@` depan dibuang.
- `TIKTOK_SIGN_API_KEY=...` — opsional, rahasia; jangan simpan nilainya di repo.
  Gateway juga menerima `signApiKey` per request pada `/live/start`, meneruskannya
  ke upstream, dan membuangnya dari response.

Setelah `git pull`, jalankan `npm ci && npm run build` di
`apps/lokal_scent_theater`, lalu restart `lokal-scent-theater.service`. Pastikan
`https://scent.lokal.or.id/` memuat `engagement-banner` dan `coin-goal` sebelum
menguji koin dari penonton. Koin/diamonds adalah simulasi, bukan pembayaran, dan
tidak ada auto-DM.

## Odoo

Config contoh: `deploy/odoo-nml.conf.example` (tanpa kredensial). DB `nml`
memakai port `8071`; instance `8069` tidak tersentuh.

`addons_path` harus memuat:

- `namlah-odoo-addons` (repo ini)
- `toko-alkaf/odoo/addons` (addon `alkaff_catalog`)
- OCA `account-financial-tools` branch `20.0`

Pasang/upgrade `alkaff_catalog` di DB `nml` agar
`/alkaff/api/health|themes|recommendations` tersedia.

### Origin login Flutter

Endpoint `/api/auth/login` menolak POST dengan `Origin`/`Referer` di luar
daftar berikut (respons `403`):

```text
namlah.security.allowed_origins = https://app.lokal.or.id, https://nml.lokal.or.id, https://namlah.lokal.or.id, https://alkaff.lokal.or.id, https://alkaf.lokal.or.id
namlah.web_base_url             = https://namlah.lokal.or.id
```

Keduanya adalah `ir.config_parameter` di DB `nml` (bukan file di repo).

## Bus kontrol Alkaff dan LOKAL

Theater memakai endpoint upstream masing-masing; konsol Namlah (`/app`) memakai
gateway `/scent/console/v1/control` dan gateway yang menerjemahkan ke path di bawah.
Untuk target `lokal` upstreamnya `{SCENT_CONSOLE_LOKAL_UPSTREAM}/control`; untuk
`alkaff`, `{SCENT_CONSOLE_ALKAFF_UPSTREAM}/alkaff/control`. Endpoints upstream:

| Metode | Path | Fungsi |
| --- | --- | --- |
| `GET` | `/api/capabilities` (LOKAL) / `/alkaff/api/capabilities` (ALKAFF) | deskripsi feature/command/limit theater |
| `GET/POST` | `/control` (LOKAL) / `/alkaff/control` (ALKAFF) | baca/antrekan perintah |
| `GET` | `/control?channel=...&since=0` / `/alkaff/control?channel=...&since=-1` | theater mengambil perintah baru |
| `GET/POST` | `/control/state?channel=...` / `/alkaff/control/state?channel=...` | state nested (LOKAL) / flat (ALKAFF) |

Pada host `namlah.lokal.or.id`, `namlah_web` mem-proxy endpoint ini lewat gateway
`/scent/console/v1/` dengan `?target=` (bukan path `/alkaff/control` langsung).
Pada host `alkaff`/`alkaf`, `serve.py` menyajikan path `/alkaff/control*` langsung;
pada host `scent`, server Node menyajikan `/control*`. State ALKAFF disimpan bersama
di `ALKAFF_CONTROL_STATE` (default `deploy/runtime/alkaff-control.json`; di service
contoh memakai `/path/to/odoo-data/alkaff-control.json`) dengan lock file. `since=-1`
berarti bootstrap tanpa replay untuk ALKAFF; LOKAL memakai cursor awal `0`.

Perintah yang diterima bus: `keyword`, `scene`, `play`, `reset`, `split`,
`chat`, `clearChat`, `gift`, `variant`, `presenter`, `speak`, `robot`, `reward`,
`rewardReplay`, `rewardClear`, `rewardRevoke`, `customDraft`. Perintah teater yang
wajib diterima **kedua** target: `viewer`, `bottle`, `zoom`, `bottleExit`, `zoomOut`,
`racks`, `cameraZoomIn`, `cameraZoomOut`, `shape`, `previewBottle`, `fillBottle`,
`serveGift`, `engagement`. Nama command tidak berubah antar target. `engagement`
hanya diterima agar perintah yang dikirim tidak sengaja tidak ditolak; bus Alkaff
tetap `liveQueue=false` tanpa connector/antrian gift.

Catatan: `gift` dan `variant` dipakai alur baru (paket koin + varian quotation).
Perintah `presenter`/`speak`/`robot`/`reward*` masih diterima dan disimpan di
state untuk panel legacy, tetapi belum menggerakkan engine 3D bersama.

> Bus belum punya HMAC/sesi wajib. Jangan dipakai untuk kanal `live` publik
> sebelum pagar akses ditambahkan.

### Yang belum ikut ter-porting

Backend reward/decision/QR (`/alkaff/reward/*`, `/a/<token>`) dan addon
`alkaff_custom_request` belum ada di repo ini. Endpoint tersebut sebelumnya
hidup di `/home/mintbag/namlah-web/serve.py` di host lama. Theater dan perintah
kontrol dasar sudah bisa jalan dari repo; panel reward/custom draft baru penuh
setelah backend itu dipindah atau ditulis ulang.

## Verifikasi cepat

Dari server target:

```bash
curl -fsS -H 'Host: nml.lokal.or.id' http://127.0.0.1:8071/api/odoo/health
curl -fsS -H 'Host: namlah.lokal.or.id' -o /dev/null -w '%{http_code}\n' \
  http://127.0.0.1:8071/app/
curl -fsS http://127.0.0.1:8088/alkaff/api/health
curl -fsS 'http://127.0.0.1:8088/alkaff/control/state?channel=live'
curl -fsS -o /dev/null -w '%{http_code}\n' 'http://127.0.0.1:8088/quote/ALK-TEST?brand=alkaff'
curl -fsS http://127.0.0.1:8089/api/health
curl -fsS http://127.0.0.1:8089/api/capabilities
curl -fsS http://127.0.0.1:8088/alkaff/api/capabilities
```

### Smoke konsol universal (gateway)

Jalankan dari server dengan `Host: namlah.lokal.or.id`. Ini adalah **langkah
verifikasi**; belum dijalankan pada sesi dokumentasi, jangan menganggapnya sudah lulus.

```bash
# Daftar target (harus dua: lokal + alkaff)
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/targets'

# Capabilities dari kedua upstream (gateway menormalkan contract/features/commands)
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/capabilities?target=lokal'
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/capabilities?target=alkaff'

# Bus control: baca riwayat dan kirim command yang sama ke dua target
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/control?target=alkaff&channel=live&since=-1&limit=40'
curl -fsS -H 'Host: namlah.lokal.or.id' -H 'Content-Type: application/json' -X POST \
  -d '{"source":"namlah-scent-console","command":"racks","payload":{}}' \
  'http://127.0.0.1:8071/scent/console/v1/control?target=lokal&channel=live'
curl -fsS -H 'Host: namlah.lokal.or.id' -H 'Content-Type: application/json' -X POST \
  -d '{"source":"namlah-scent-console","command":"cameraZoomIn","payload":{}}' \
  'http://127.0.0.1:8071/scent/console/v1/control?target=alkaff&channel=live'

# State: GET selalu menyertakan "contract"; POST universal memakai {state:{...}}
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/state?target=lokal&channel=live'
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/state?target=alkaff&channel=live'
curl -fsS -H 'Host: namlah.lokal.or.id' -H 'Content-Type: application/json' -X POST \
  -d '{"state":{"scene":"boot"}}' \
  'http://127.0.0.1:8071/scent/console/v1/state?target=alkaff&channel=live'

# Batch (maks. 20 command; hasil ada di "results")
curl -fsS -H 'Host: namlah.lokal.or.id' -H 'Content-Type: application/json' -X POST \
  -d '{"channel":"live","source":"namlah-scent-console","commands":[{"command":"reset","payload":{}},{"command":"scene","payload":{"scene":"racks"}},{"command":"previewBottle","payload":{"number":12,"zoom":true}}]}' \
  'http://127.0.0.1:8071/scent/console/v1/control/batch?target=lokal&channel=live'

# Fitur LOKAL-only pada ALKAFF: HTTP 200 dengan "supported":false (bukan error)
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/gift-queue?target=alkaff&channel=live'
curl -fsS -H 'Host: namlah.lokal.or.id' -H 'Content-Type: application/json' -X POST \
  -d '{}' \
  'http://127.0.0.1:8071/scent/console/v1/gift-queue?target=alkaff&channel=live'
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/live-events?target=alkaff&channel=live&since=-1'

# LIVE + Coin Drive: LOKAL diproxy, ALKAFF wajib 200 supported:false
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/live/status?target=lokal&channel=live'
curl -fsS -H 'Host: namlah.lokal.or.id' -H 'Content-Type: application/json' -X POST \
  -d '{"username":"@akun_live"}' \
  'http://127.0.0.1:8071/scent/console/v1/live/start?target=lokal&channel=live'
curl -fsS -H 'Host: namlah.lokal.or.id' -H 'Content-Type: application/json' -X POST \
  -d '{}' \
  'http://127.0.0.1:8071/scent/console/v1/live/stop?target=lokal&channel=live'
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/coin-drive/state?target=lokal&channel=live'
curl -fsS -H 'Host: namlah.lokal.or.id' -H 'Content-Type: application/json' -X POST \
  -d '{"username":"viewer_baru","kind":"welcome"}' \
  'http://127.0.0.1:8071/scent/console/v1/coin-drive/prompt?target=lokal&channel=live'
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/live/status?target=alkaff&channel=live'
curl -fsS -H 'Host: namlah.lokal.or.id' -H 'Content-Type: application/json' -X POST \
  -d '{"username":"viewer_baru","kind":"welcome"}' \
  'http://127.0.0.1:8071/scent/console/v1/coin-drive/prompt?target=alkaff&channel=live'

# Preset dan URL theater
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/presets'
curl -fsS -H 'Host: namlah.lokal.or.id' -H 'Content-Type: application/json' -X POST \
  -d '{}' \
  'http://127.0.0.1:8071/scent/console/v1/presets/clean-start/apply?target=alkaff&channel=live'
curl -fsS -H 'Host: namlah.lokal.or.id' \
  'http://127.0.0.1:8071/scent/console/v1/theater-url?target=alkaff&channel=live&orientation=vertical&quality=auto'
```

Yang diharapkan: `targets` memuat dua entri; `capabilities.lokal` memakai
`contract.state="nested"` dengan gift queue aktif, `capabilities.alkaff` memakai
`"flat"` dengan `giftQueue/liveEvents/avatarProxy/liveConnector=false`; command
teater diterima kedua target; state ALKAFF memuat `bottleShape`, `layout`,
`cameraZoom`, `labelUser`, dll.; `gift-queue` ALKAFF mengembalikan
`{"ok":true,"supported":false,...}`; preset dan `theater-url` berbalas `200`.
Endpoint LIVE/Coin Drive LOKAL berbalas `ok:true` dan tidak boleh menampilkan
`signApiKey`; untuk `target=alkaff`, kelima endpoint LIVE/Coin Drive berbalas
`{"ok":true,"supported":false,...}` tanpa memanggil upstream.
Host selain `namlah.lokal.or.id` wajib `404`. Setelah tunnel dipindah, ulangi lewat
HTTPS untuk keempat host dan uji: `/app/` 200 hanya di host `namlah`, bus control
berbalas, theater menerima perintah, dan login Flutter lolos allowlist origin.

> Jangan simpan token Cloudflare/GitHub di repo. Token aktif tersimpan di luar
> working copy dengan izin `600`.
