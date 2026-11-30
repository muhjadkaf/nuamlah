# Scent Theater — teater parfum 3D untuk TikTok LIVE (LOKAL + ALKAFF)

**Satu engine Three.js untuk dua brand.** Kode yang sama melayani:

| Brand | Host | Brand dipilih dari |
| --- | --- | --- |
| LOKAL | **https://scent.lokal.or.id/** | default (tanpa `?brand`) |
| ALKAFF | **https://alkaff.lokal.or.id/** (alias lama **https://alkaf.lokal.or.id/**) | hostname `alkaff.*`/`alkaf.*` atau `?brand=alkaff` |

Alur interaksinya sama persis untuk kedua brand: komentar viewer → rekomendasi →
pilih `1/2/3` → animasi mixing → quotation → CTA DM. Teater ini ditujukan untuk
**OBS / TikTok Live Studio**. Konsol sutradaranya tersedia di `/console.html` pada host
masing-masing **dan** di menu Sarang Semut **Beranda → Scent Live Console**
(`https://namlah.lokal.or.id/app/`). Menu universal ini menggantikan label lama
**Alkaff Live Console** dan bisa memilih target **LOKAL** atau **ALKAFF**; konsol
Flutter tidak memanggil kedua host theater secara langsung, melainkan memakai gateway
same-origin `/scent/console/v1/` di host `namlah.lokal.or.id`. Detail ada di bawah.

Tidak ada **API TikTok resmi** dan **tidak ada auto-DM**. Secara opsional, brand LOKAL bisa
membaca event LIVE lewat paket pihak ketiga `tiktok-live-connector` (tidak resmi,
reverse-engineering, lisensi AGPL-3.0-only). Brand ALKAFF tetap memakai konsol simulasi
dan tidak mengaktifkan connector. Viewer yang memulai DM dengan kata kunci; ini mengikuti
pagar platform seperti yang tercatat di
[`DOKUMENTASI-LIVE-TIKTOK-ALKAFF.md`](../../toko-alkaf/docs/DOKUMENTASI-LIVE-TIKTOK-ALKAFF.md).

## Alur

```text
Viewer: "kopi dingin"
  → matcher (tema → alias → nama → fuzzy) → 3 kandidat dari katalog brand aktif
  → teater: babak scan (tiga botol di podium)
Viewer: "2"
  → state machine: WaitingChoice → Mixing
  → teater: tetesan bahan → cincin mixer berputar → cairan naik rata + gelembung
  → stiker botol: foto + @username penonton (bisa di-zoom untuk OBS)
  → quotation dibuat (/api/quote) → babak result
Teater: "DM KATA KUNCI COFFEE"
  → viewer mengirim DM sendiri → DMCaptured
```

State machine: `Idle → ProductShown → WaitingChoice → Mixing → QuoteReady → DMCaptured`,
TTL 60 detik dan +15 detik per interaksi, satu sesi per `userId`.

### SOP peracikan pabrik/atelier (tampil otomatis)

Babak `Mixing` kini memutar enam tahap yang seluruhnya berupa benda fisik di frame,
bukan teks mengambang:

| # | Tahap | Yang terlihat |
|---:|---|---|
| 1 | `formula` | Lembar batch record: kode batch, produk, variant, target 50,00 g, standar IFRA · GMP · ISO 22716 |
| 2 | `dose` | Empat ampul esensial terangkat, tetesan berwarna jatuh, timbangan digital menghitung gram |
| 3 | `blend` | Cincin berputar cepat, cairan menyatu di dalam botol |
| 4 | `macerate` | Cahaya hangat, gelembung halus, cairan stabil |
| 5 | `filter` | Corong + kertas filter + labu takar; endapan dipisah |
| 6 | `qc` | Lampu UV menyapu, percikan, cap **QC PASS** di lembar formula |

Formula memakai piramida atelier Prancis top/heart/base **22/38/35%** plus **5%**
fixatif/ethanol untuk batch 50 g; material diambil dari `notes` produk katalog.
Untuk brand Alkaff, katalog dibangun dari file export Odoo
`toko-alkaf/data/katalog-alkaff-odoo/katalog_parfum_alkaff_odoo.csv` melalui
`tools/build_alkaff_catalog.py`. Setiap produk membawa provenansi
`odoo.defaultCode` (`Internal Reference` / `default_code`), model
`product.product` / `product.template`, kategori, dan penanda bahwa notes adalah
gambaran keluarga wewangian, bukan komposisi pabrik. Lembar formula menampilkan
baris `ODOO product.product · <defaultCode>`, dan `GET /alkaff/api/catalog`
mengumumkan sumber serta tanggal generate katalog. Data murni dan fungsi gambar
ada di `src/perfume-process.js`, rig ada di `src/world.js`.
Perintah `process` memutar SOP secara manual; `processStage` menampilkan satu tahap.
Keduanya tersedia di `/console.html` dan di kontrak `/api/capabilities`.
Tombol lama `inject`, `shake`, dan `showcase` tetap berfungsi.

Progres enam tahap memakai jam nyata (`performance.now()` + interval ringan), jadi
status dan angka timbangan tetap tepat walau WebGL lambat di mesin OBS. Untuk bukti
visual 9:16 (390×844), jalankan `node tools/capture-sop.mjs`; hasilnya enam PNG di
`/tmp/opencode/sop-01-formula.png` … `sop-06-qc.png` beserta status DOM tiap tahap.
Pakai `BASE_URL=https://scent.lokal.or.id` untuk memverifikasi host publik dan
`CAPTURE_DIR` untuk mengubah folder keluaran.

### Papan paket koin (penonton baru)

Papan fisik di sisi kiri teater tampil pada adegan `boot`/`scan`. Isinya:

| Koin | Yang dijelaskan di papan | Efek di teater |
|---:|---|---|
| 1 | 1 botol parfum spray · merk `@username` | sparkle, kembali ke `boot`; jika ada `number` → preview botol 1–100 dengan zoom |
| 2 | Foto `@username` jadi logo di dalam botol | sparkle, adegan `scan` |
| 5 | Dilayani pilih bentuk botol · puluhan varian | adegan `scan` untuk memilih |
| 10 | 100 tipe botol kostum · logo + nama custom | `premium reveal` |
| 20 | Konsultasi & aroma khusus dari katalog + pengetahuan robot | adegan `analyze` |

Ini adalah **simulasi bus kontrol**, bukan pembayaran. Saat connector LIVE diaktifkan,
gift asli muncul di papan antrian dengan username, foto profil, nama gift, dan jumlah
diamonds; pemetaan diamonds → label koin di `server/gift-queue.js` adalah **simulasi,
bukan konversi resmi TikTok**. Koin tidak pernah menjadi syarat melihat harga; harga dan
transaksi tetap dikonfirmasi lewat DM yang dimulai viewer.

### Membaca komentar & saweran LIVE (opsional)

Paket `tiktok-live-connector` sudah terpasang. Untuk menghubungkan ke LIVE asli, set
environment variable sebelum `npm start`:

| Variable | Wajib | Fungsi |
|---|---|---|
| `TIKTOK_LIVE_ENABLED` | Ya | Harus `1`; tanpa ini connector tidak berjalan |
| `TIKTOK_USERNAME` | Ya | Username akun yang sedang LIVE, tanpa `@` juga boleh |
| `TIKTOK_SIGN_API_KEY` | Tidak | API key Euler Stream untuk signing; kosong memakai default paket |
| `TIKTOK_CHANNEL` | Tidak | Channel bus/antrian, default `live` |

Contoh:

```bash
TIKTOK_LIVE_ENABLED=1 TIKTOK_USERNAME=lokal_official TIKTOK_SIGN_API_KEY=xxx npm start
```

Connector membaca event `CHAT` dan `GIFT`. Comment masuk ke monitor chat 3D bersama
`@username` dan foto profil. Gift masuk ke papan antrian di sisi kanan teater **dan**
konsol (`#gift-queue-list`); baris 3D bisa diklik, tombol **Layani** di konsol melakukan
hal yang sama, lalu papan 3D menampilkan konfirmasi `DILAYANI` atau `GAGAL` beberapa detik.
Event streak `giftType: 1` hanya dihitung saat `repeatEnd` agar tidak double count.

Panel **Event LIVE terbaru** di konsol menampilkan chat/gift dari connector maupun
simulasi, lengkap dengan sumber, username, foto, isi/gift, diamonds, dan statistik
(`diterima`, `chat`, `gift`, `diamonds`, event terakhir). Endpoint `GET /api/live-events`
mendukung `?channel=...&since=<cursor>` untuk polling inkremental. Event dengan `msgId`
sama, atau chat/gift identik dari sumber yang sama dalam jendela 750 ms, dianggap
duplikat dan tidak masuk antrian maupun log. Teater juga menampilkan indikator koneksi
kecil (hijau = tersambung, emas = menunggu LIVE, abu = simulasi) yang aman untuk OBS.

### Stiker penonton, zoom botol, dan cairan mixing

Stiker botol memakai kanvas 1024×768 yang dipetakan ke plane 0.50×0.375 di bagian depan
kaca (body dibuat lebih datar supaya stiker tidak melayang di pinggiran lengkung). Foto
profil dan `@username` penonton ditulis besar dengan font yang otomatis mengecil sampai
muat, sehingga nama panjang tetap terbaca. Identitas diambil dari komentar yang masuk,
dari perintah `viewer`, atau dari gift yang dilayani di antrian; foto lewat proxy
same-origin `/api/avatar?url=...`.

Adegan `bottle` (perintah `bottle`/`zoom`, tombol **Zoom botol**, atau klik langsung pada
botol) membawa kamera ke jarak ~2.65, menghentikan putaran botol, dan menyembunyikan
papan lain agar stiker memenuhi layar OBS. Klik botol lagi, tombol **Kembali**, tombol
`bottleExit`/`zoomOut`, atau `Esc` kembali ke adegan sebelumnya. Status konsol menampilkan
`Label` dan `Isi botol`.

Adegan `racks` (perintah `racks`, tombol **semua botol**, atau tombol `R`) menyembunyikan
hero/papan lain dan menampilkan kedua rak penuh dalam satu frame. Di HP vertikal rak
ditumpuk di tengah dan diskalai 0.78; di desktop tetap kiri/kanan. Mouse wheel,
tombol **Perbesar/Perkecil**, atau `+`/`−` melakukan dolly halus (`cameraZoomIn` /
`cameraZoomOut`) tanpa mengganti adegan. Klik botol di rak saat `racks` langsung memilih
nomor itu dan zoom ke stiker penonton.

Saat `mix`, cairan tidak lagi diskalakan sebagai kotak: geometri penuh dipotong bidang
datar (`localClippingEnabled`) sehingga permukaannya tetap rata saat volume naik dari
35% ke 100%. Ada permukaan meniskus, gelembung yang naik, dan tetesan bahan dari nozzle;
progressnya ikut dipublish ke konsol lewat field `mixFill`.

Botol hero kini berdiri di atas kaki berujung cincin kuningan dengan bayangan kontak di
permukaan podium (`y≈1.065`), jadi bawahnya tidak tampak tajam terpotong. Geometri botol
dibuat prosedural dari 10 keluarga bentuk × 10 varian (modul `src/bottle-shapes.js`),
bukan 100 aset GLTF.

### Rak botol kosong / terisi dan nomor 1–100

Dua rak tampil di latar teater (disembunyikan hanya saat zoom `bottle`):

- **Rak kosong — 50 botol bernomor 1–50.** Setiap botol bisa diklik atau dipilih lewat
  komentar angka. Nomor yang dipilih berdenyut dan langsung mengganti bentuk botol hero
  beserta label `@username` penonton.
- **Rak terisi — botol pesanan.** Saat mixing selesai atau gift di antrian dilayani, satu
  botol beranimasi terangkat dari rak kosong, berputar, lalu mendarat di rak terisi dan
  namanya ditulis di papan rak. Animasi memakai posisi dan skala rak yang aktif, jadi
  tetap pas saat layout vertikal.

Model pipa industri besar sudah dihapus; satu mikroskop kecil saja yang tersisa sebagai
prop. Adegan `racks` menumpuk kedua rak untuk frame 9:16 dan menyediakan zoom dolly agar
nomor pada botol tetap terbaca.

Precedence angka sengaja dijaga: `1`/`2`/`3` tetap memilih kandidat parfum **hanya jika**
sesi viewer berada di `CHOICE` dan kandidatnya tersedia. Di luar konteks itu, angka
`1–100` dibaca sebagai nomor desain botol. Koin `1` juga boleh membawa payload
`number` (lewat `/control` atau tombol **Preview botol** di konsol) untuk langsung
menampilkan botol itu dalam adegan zoom `bottle`. Konsol menampilkan nomor aktif di field
**Bentuk botol**, dan overlay zoom menampilkan `DESAIN #NN/100`.

Perintah bus baru: `shape`, `previewBottle`, `fillBottle` (payload `number`, `username`,
`avatar`, `zoom`, `fill`). Semua tetap simulasi: bukan pembayaran, bukan API resmi,
bukan auto-DM.

Pagar penting:

- Ini **bukan API TikTok resmi** dan bukan dukungan TikTok. Protokol bisa berubah kapan saja.
- `tiktok-live-connector` berlisensi **AGPL-3.0-only**; tinjau kewajiban lisensinya sebelum
  dipakai untuk layanan tertutup/komersial.
- Connector **hanya membaca** event. Tidak ada pembayaran, tidak ada auto-DM, tidak ada
  pengiriman pesan ke viewer. Harga dan transaksi tetap dikonfirmasi lewat DM yang
  dimulai viewer.
- Tanpa env di atas, aplikasi memakai konsol simulasi dan tetap tampil normal.

## Halaman

| Path | Fungsi |
|---|---|
| `/` | Theater 3D untuk OBS / Live Studio |
| `/console.html` | Konsol sutradara: chat, `1/2/3`, paket koin, variant, antrian saweran, zoom botol, status & cara kerja |
| `/quote/<id>` | Halaman quotation publik (link dikirim manual oleh viewer/host) |
| `/api/health` | Health check layanan (LOKAL; termasuk status connector) |
| `GET /api/capabilities` | Deskripsi statis feature/command/limit theater LOKAL (dipakai gateway konsol) |
| `GET /api/catalog` | Katalog lengkap + provenansi sumber (LOKAL/ALKAFF via prefix) |
| `/api/recommendations?keyword=...` | Rekomendasi dari katalog LOKAL |
| `/api/quote` (POST) | Membuat quotation LOKAL (`LOK-...`) |
| `/api/gift-queue` (GET/POST) | Membaca antrian / menambah gift simulasi dari konsol (LOKAL) |
| `/api/gift-queue/serve` (POST) | Menandai satu antrean sebagai `Layani` (LOKAL) |
| `/api/live-events?channel=live&since=0` | Log chat/gift LIVE + statistik, dengan dedupe (LOKAL) |
| `/api/avatar?url=...` | Proxy avatar dengan allowlist host TikTok/ByteDance (LOKAL) |
| `/control`, `/control/state` | Bus kontrol LOKAL: theater ↔ konsol |
| `/alkaff/api/quote` (POST) | Membuat quotation ALKAFF (`ALK-...`) di host `alkaff.lokal.or.id` (alias `alkaf.*`) |
| `/alkaff/api/quote/<id>` | Membaca quotation ALKAFF |
| `/alkaff/control`, `/alkaff/control/state` | Bus kontrol ALKAFF; dipakai theater (dulu juga dipanggil langsung oleh menu Sarang Semut; sekarang konsol universal lewat gateway di bawah) |
| `GET /alkaff/api/capabilities` | Deskripsi statis feature/command/limit theater ALKAFF (dipakai gateway konsol) |

Semua path di atas melayani halaman yang sama; `?brand=alkaff` mengubah katalog,
label, prefix quote, dan kontrak bus. Endpoint gift queue/avatar hanya tersedia di
lapisan Node untuk LOKAL; host ALKAFF memakai `deploy/serve.py` dan konsol simulasi.
Halaman quotation tanpa API juga punya fallback `localStorage` lewat `?local=1`.

### Endpoint `/api/capabilities` dan konsol universal di `/app`

`GET /api/capabilities` (LOKAL) dan `GET /alkaff/api/capabilities` (ALKAFF)
mengembalikan deskripsi statis: `service`, `brand`, `features`, `commands`, `scenes`,
`coinTiers`, `shapeCount`, `limits`, dan kontrak state. Konsol memakainya untuk
menampilkan fitur yang tersedia; fitur yang tidak didukung tetap tampil sebagai
kartu abu-abu, bukan error. Contoh ringkas untuk LOKAL:

```json
{
  "ok": true,
  "service": "lokal-scent-theater",
  "contract": {"state": "nested", "cursorStart": 0, "controlPath": "/control", "statePath": "/control/state"},
  "features": {"giftQueue": true, "liveEvents": true, "avatarProxy": true, "liveConnector": true},
  "commands": ["chat", "racks", "previewBottle", "cameraZoomIn", "serveGift", "variant"]
}
```

Untuk ALKAFF, `contract.state="flat"`, `cursorStart=-1`, dan
`giftQueue/liveEvents/avatarProxy/liveConnector` bernilai `false` (sesuai keputusan
`brand.liveQueue=false`). Nama command theater tetap sama di kedua target.

Di Sarang Semut, menu **Scent Live Console** di `https://namlah.lokal.or.id/app/`
memiliki segmented control `LOKAL` / `ALKAFF`. Flutter **hanya** memanggil gateway
same-origin berikut (host lain `404`):

```text
GET  /scent/console/v1/targets
GET  /scent/console/v1/capabilities?target=lokal|alkaff
GET  /scent/console/v1/control?target=&channel=&since=&limit=
POST /scent/console/v1/control?target=&channel=
POST /scent/console/v1/control/batch?target=&channel=
GET  /scent/console/v1/state?target=&channel=
GET  /scent/console/v1/gift-queue?target=&channel=   → supported:false untuk ALKAFF
GET  /scent/console/v1/presets
POST /scent/console/v1/presets/<id>/apply?target=&channel=
GET  /scent/console/v1/theater-url?target=&channel=&orientation=&quality=
```

Gateway `namlah_web` menerjemahkan `/scent/console/v1/...` ke
`SCENT_CONSOLE_LOKAL_UPSTREAM=http://127.0.0.1:8089` (`/control`) atau
`SCENT_CONSOLE_ALKAFF_UPSTREAM=http://127.0.0.1:8088` (`/alkaff/control`).
Kontrak lengkap gateway ada di
[`Docs/menus/scent-live-console-api.md`](../../Docs/menus/scent-live-console-api.md).

## Query string theater

| Parameter | Default | Fungsi |
|---|---|---|
| `brand` | `lokal` | `alkaff` memakai katalog/host bus Alkaff; hostname `alkaf.*` juga otomatis |
| `keyword` | `kopi dingin` (LOKAL) / `kopi` (ALKAFF) | Keyword awal saat halaman dibuka |
| `controls` | `0` | `1` menampilkan panel kontrol host saat persiapan |
| `mode` | `full` | `split` menyediakan 40% atas untuk kamera host |
| `orientation` | `auto` | `vertical` memaksa layout 9:16 (rak ditumpuk) walau jendela OBS landscape; `horizontal` memaksa rak kiri/kanan |
| `channel` | `live` | Channel bus; harus sama dengan konsol |
| `transparent` | `0` | `1` membuat background transparan untuk Browser Source OBS |
| `api` | `/api` | Override URL API untuk pengujian |
| `control` | `/control` | Override URL bus kontrol |
| `quality` | `auto` | `low` / `medium` / `high` / `ultra`; `auto` memakai `high` pada PC mampu |

Contoh:

```text
https://scent.lokal.or.id/?controls=1&keyword=kopi%20dingin
https://scent.lokal.or.id/?channel=live&keyword=marbella&orientation=vertical
https://scent.lokal.or.id/?mode=split&channel=live&orientation=vertical
https://scent.lokal.or.id/console.html?channel=live
https://alkaf.lokal.or.id/?brand=alkaff&channel=live&keyword=kopi
https://alkaf.lokal.or.id/console.html?brand=alkaff&channel=live
```

### Kualitas & kompatibilitas browser

Tampilan default tetap penuh (`high`: kaca transmisi, HDRI, bayangan 1024, 60 fps).
Aset berat (HDRI + 3 model glTF) dimuat saat browser idle, sehingga frame pertama
muncul lebih cepat tanpa mengubah tampilan. Jika GPU benar-benar lemah, pixel ratio
diturunkan otomatis hanya sebagai pengaman; profil bisa dipaksa lewat `?quality=...`.
Mode `ultra` tersedia untuk PC dengan GPU diskrit.

Jika browser tidak menyediakan WebGL (mis. Opera dengan akselerasi hardware mati),
halaman tidak blank: papan koin versi teks tampil dan alur konsol tetap berjalan.
Aktifkan **Use hardware acceleration when available** di browser, atau pakai
Chrome/Edge (Windows) / Chromium (Linux) untuk mesin LIVE. Android sebaiknya hanya
jadi penonton, bukan mesin OBS.

Port Godot 4 (viewer native, web + APK) ada di `godot/`. Lihat
`godot/README.md` untuk export web ke `/godot/` dan export APK Android.

## Menjalankan

```bash
cd apps/lokal_scent_theater
npm ci
npm run dev        # http://localhost:5173 (API + bus ikut aktif via plugin Vite)
npm test           # unit test brand, katalog, kualitas, matcher, state machine & antrian gift
npm run build
npm start          # http://localhost:8089 (dist + API)
npm run smoke      # uji browser brand LOKAL (butuh Chrome)
BRAND=alkaff npm run smoke   # uji browser brand ALKAFF (hostname/query & bus)
```

Di PowerShell, set env sebelum perintah: `$env:BRAND='alkaff'; npm run smoke`.

Aset sudah disimpan di repo dan **tidak perlu internet saat LIVE**. Untuk mengunduh ulang
aset CC0 dari sumber aslinya: `npm run assets` (butuh Python 3).

## Pakai di OBS / TikTok Live Studio

1. Buka theater brand yang dipakai di Chrome/Edge —
   `https://scent.lokal.or.id/?channel=live&keyword=kopi%20dingin&orientation=vertical`
   atau `https://alkaf.lokal.or.id/?brand=alkaff&channel=live&keyword=kopi&orientation=vertical`
   untuk TikTok LIVE dari HP — tekan `F11` untuk full-screen, lalu klik sekali halaman
   bila browser meminta gesture audio.
2. Di OBS tambahkan **Window Capture** pada jendela browser tersebut. Alternatif:
   **Browser Source** dengan URL yang sama dan `transparent background` bila memakai
   `?transparent=1`.
3. Untuk mode `split`, isi 40% atas dengan kamera host lewat overlay OBS.
4. Buka konsol di perangkat/host lain: `/console.html?channel=live` pada host brand yang
   sama, atau menu **Beranda → Scent Live Console** di Sarang Semut (pilih target
   LOKAL atau ALKAFF). Kirim komentar simulasi, `1/2/3`, paket koin, variant, atau
   tekan tombol adegan; theater akan mengikuti bus yang sama. Untuk LOKAL dengan
   connector aktif, antrian saweran tampil di papan kanan teater dan di konsol;
   pada ALKAFF kartu antrian ditampilkan sebagai tidak tersedia.
5. Saat quotation muncul, salin link `/quote/<id>` dan bagikan manual/DM sesuai jalur resmi.

Perintah manual menghentikan auto-sequence, seperti perilaku Alkaff. Tekan **Auto** atau
ubah keyword untuk kembali ke urutan otomatis.

## Arsitektur singkat

```text
src/brand.js      konfigurasi dua brand: katalog, bus, prefix quote, label, keyword
src/world.js      Three.js: podium, botol kaca, cairan, mixer, partikel,
                  rak botol prosedural + mikroskop CC0 (tanpa pipa besar),
                  panel teks diegetik, papan koin + papan antrian gift interaktif,
                  adegan `racks` + zoom dolly + layout 9:16
src/bottle-shapes.js  katalog 100 bentuk prosedural + parser nomor 1–100
src/matcher.js    normalisasi → theme alias → product alias → fuzzy ringan
src/session.js    state machine per viewer + TTL + variant
src/bus.js        polling /control atau /alkaff/control; nested vs flat state
server/api.js     bus in-memory, rekomendasi, quotation, antrian gift + alias /alkaff/*
server/tiktok-live.js  jembatan opsional ke event CHAT/GIFT (LOKAL, pihak ketiga)
server/gift-queue.js   mapping diamonds→koin + normalisasi user + store antrian (LOKAL)
server/live-events.js  log chat/gift terbaru + dedupe event replay (LOKAL)
deploy/serve.py   host statis `dist`, bus Alkaff, dan quotation Alkaff di port 8088
tools/build_alkaff_catalog.py  generator katalog Alkaff dari CSV Odoo yang sudah ada
data/*.json       katalog LOKAL; data/alkaff/*.json katalog ALKAFF (generated)
```

Katalog LOKAL berasal dari `toko-alkaf/data/katalog-alkaff-odoo/katalog_parfum_alkaff_odoo.csv`
hanya untuk nama, keluarga aroma, notes, dan varian. Katalog ALKAFF (164 produk, 41 tema) dibuat
dari CSV yang sama plus `toko-alkaf/data/pengetahuan-parfum/05_tema_layanan.csv` memakai
`python tools/build_alkaff_catalog.py`; hasilnya disimpan di `data/alkaff/` dan diuji oleh
`tests/alkaff-catalog.test.js`. Tema ke-41 adalah `Retro Alkaff` (CTA `RETRO`, notes `vanilla · amber · oud`) dan bisa dipilih dari dropdown **Tema live** di `/app` maupun chip `retro` di konsol web. **Data supplier, harga beli, dan kontak tidak ikut disalin.**
Harga pada quotation adalah angka referensi demo dan wajib diverifikasi sebelum transaksi.

## Deploy ke scent.lokal.or.id

1. Di server: `git pull`, lalu `npm ci && npm run build` dari direktori aplikasi.
2. Jalankan sebagai service. Contoh unit: `deploy/lokal-scent-theater.service`.

   ```ini
   [Service]
   WorkingDirectory=/path/to/nuamlah/apps/lokal_scent_theater
   ExecStart=/usr/bin/node server/index.js
   Environment=PORT=8089
   Restart=always
   ```

   Connector kini bisa dinyalakan dari konsol lewat `POST /api/live/start`
   tanpa restart. Env lama `TIKTOK_LIVE_ENABLED=1`, `TIKTOK_USERNAME`, dan
   opsional `TIKTOK_SIGN_API_KEY` tetap didukung saat boot. Jangan simpan
   `signApiKey` di repo.

3. Cloudflare Tunnel: petakan hostname `scent.lokal.or.id` ke `http://127.0.0.1:8089`:

   ```yaml
   ingress:
     - hostname: scent.lokal.or.id
       service: http://127.0.0.1:8089
     - service: http_status:404
   ```

4. Pastikan `PORT`, token tunnel, dan kredensial lain disimpan di secret manager, bukan repo.
5. Setelah deploy, uji `https://scent.lokal.or.id/api/health` lalu buka theater dan konsol
   dengan `channel` yang sama.

## Deploy ke alkaf.lokal.or.id (ALKAFF)

Build yang sama dipakai di sini; tidak ada engine Flutter/web terpisah untuk theater.

1. Salin hasil `npm run build` (`apps/lokal_scent_theater/dist/`) ke host Alkaff, lalu aktifkan
   `deploy/alkaff-web.service`. Contoh unit sudah mengarahkan
   `ALKAFF_WEB_WWW=/path/to/nuamlah/apps/lokal_scent_theater/dist` dan port `8088`.
2. `deploy/serve.py` menyajikan file statis, bus `/alkaff/control*`, dan quotation
   `/alkaff/api/quote*`. State bus disimpan di `ALKAFF_CONTROL_STATE` di luar repo.
3. Cloudflare Tunnel:

   ```yaml
   ingress:
     - hostname: alkaf.lokal.or.id
       service: http://127.0.0.1:8088
   ```

4. Menu Sarang Semut **Scent Live Console** memanggil gateway same-origin
   `/scent/console/v1/...` dengan `?target=alkaff`; modul `namlah_web` mem-proxy ke
   port `8088` hanya untuk host `namlah.lokal.or.id` (target `lokal` ke port `8089`).
   Buka `https://namlah.lokal.or.id/app/` → Beranda → **Scent Live Console**, pilih
   target ALKAFF, lalu samakan `channel` dengan theater. Jalur lama
   `/alkaff/control` langsung tetap didokumentasikan untuk host Alkaff, tetapi bukan
   jalur yang dipakai Flutter universal.
5. Uji cepat: `npm run smoke` dengan `BASE_URL=https://alkaf.lokal.or.id` dan `BRAND=alkaff`,
   lalu pastikan panel konsol menampilkan `quoteUrl` dan tombol **Pilih 1/2/3**, **koin**,
   serta **variant**.

Endpoint `/control` sengaja terbuka untuk simulasi lokal. Sebelum produksi dengan data nyata,
terapkan autentikasi/otorisasi dan proteksi CSRF/CORS seperti yang diwajibkan dokumen LIVE
untuk endpoint `/internal/*`, serta batasi akses ke bus kontrol.

## Pagar konten

- Notes adalah gambaran keluarga wewangian, bukan komposisi resmi pabrik.
- Tidak ada klaim tahan 24 jam, bebas alergi, afrodisiak, menghangatkan tubuh, halal,
  atau kesehatan tanpa bukti/sertifikasi.
- Harga tidak disembunyikan di balik gift.
- DM selalu dimulai oleh viewer; tidak ada auto-DM.

Rincian sumber aset, lisensi, dan inspirasi visual ada di [`ASSETS.md`](ASSETS.md).
