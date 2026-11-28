# Scent Theater — teater parfum 3D untuk TikTok LIVE (LOKAL + ALKAFF)

**Satu engine Three.js untuk dua brand.** Kode yang sama melayani:

| Brand | Host | Brand dipilih dari |
| --- | --- | --- |
| LOKAL | **https://scent.lokal.or.id/** | default (tanpa `?brand`) |
| ALKAFF | **https://alkaf.lokal.or.id/** | hostname `alkaf.*` atau `?brand=alkaff` |

Alur interaksinya sama persis untuk kedua brand: komentar viewer → rekomendasi →
pilih `1/2/3` → animasi mixing → quotation → produk + QR Namlah otomatis →
penonton screenshot QR untuk memesan. Teater ini ditujukan untuk
**OBS / TikTok Live Studio**. Konsol sutradaranya tersedia di `/console.html` pada host
masing-masing **dan** di menu Sarang Semut **Beranda → Live Console**
(`https://app.lokal.or.id/` atau `https://namlah.lokal.or.id/app/`). Konsol Sarang Semut
memiliki pemilih tema **ALKAFF** dan **SCENT**; keduanya memakai bus kontrol yang sama
dengan theater, masing-masing lewat `/alkaff/control` dan `/scent/control`.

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
  → teater: tetesan bahan → cincin mixer berputar → botol terisi
  → quotation dibuat (/api/quote) → babak result
Server: POST /api/recipe
  → login internal Namlah → submission produk → publish → QR aktif
  → panel "NAMLAH QR" muncul di teater (default 15 detik) + status di konsol
Penonton: screenshot QR → buka /q/<kode> → pesan lewat CTA resmi Namlah
Teater: "DM KATA KUNCI COFFEE"
  → viewer mengirim DM sendiri → DMCaptured
```

State machine: `Idle → ProductShown → WaitingChoice → Mixing → QuoteReady → DMCaptured`,
TTL 60 detik dan +15 detik per interaksi, satu sesi per `userId`. QR tidak menggantikan
DM; QR hanya mempercepat jalur pemesanan resmi dan hilang setelah jendela konsultasi.

### Papan paket koin (penonton baru)

Papan fisik di sisi kiri teater tampil pada adegan `boot`/`scan`. Isinya:

| Koin | Yang dijelaskan di papan | Efek di teater |
|---:|---|---|
| 1 | 1 botol parfum spray · merk `@username` | sparkle, kembali ke `boot` |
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
hal yang sama. Event streak `giftType: 1` hanya dihitung saat `repeatEnd` agar tidak
double count.

Pagar penting:

- Ini **bukan API TikTok resmi** dan bukan dukungan TikTok. Protokol bisa berubah kapan saja.
- `tiktok-live-connector` berlisensi **AGPL-3.0-only**; tinjau kewajiban lisensinya sebelum
  dipakai untuk layanan tertutup/komersial.
- Connector **hanya membaca** event. Tidak ada pembayaran, tidak ada auto-DM, tidak ada
  pengiriman pesan ke viewer. Harga dan transaksi tetap dikonfirmasi lewat DM yang
  dimulai viewer.
- Tanpa env di atas, aplikasi memakai konsol simulasi dan tetap tampil normal.

### Resep → produk Odoo → QR Namlah

Setelah mixing selesai, theater memanggil `POST /api/recipe` di server Node. Server
kemudian memanggil **endpoint internal Namlah** (`/api/auth/login`,
`/api/products/submissions`, `PATCH .../publish`, `/api/qr`) — **bukan XML-RPC**.
Produk langsung terbit dan QR langsung berstatus `active` tanpa antrean tinjauan admin.
QR mengarah ke landing resmi Odoo `/q/<kode>` dan dirender di browser oleh pustaka
lokal `qrcode-generator` (MIT), tanpa layanan QR pihak ketiga.

| Variable | Wajib | Fungsi |
|---|---|---|
| `NAMLAH_BASE_URL` | Tidak | Base endpoint internal Namlah; default `https://namlah.lokal.or.id` |
| `NAMLAH_PUBLIC_BASE_URL` | Tidak | Host publik untuk `/q/<kode>`; default mengikuti `NAMLAH_BASE_URL`. Set ke `https://app.lokal.or.id` bila endpoint internal memakai `127.0.0.1:8071` |
| `NAMLAH_LOGIN` | Ya | Login akun Namlah yang dipakai server (sebaiknya Admin Institute) |
| `NAMLAH_PASSWORD` | Ya | Password akun tersebut; **jangan** disimpan di repo |
| `NAMLAH_STORE_PARTNER_ID` | Ya | `partnerId` UMKM/toko tujuan submission produk |
| `NAMLAH_ORDER_URL` | Ya | URL pemesanan resmi yang sudah diverifikasi admin untuk CTA QR |
| `NAMLAH_QR_CATEGORY_ID` | Tidak | Id kategori QR Namlah yang sudah dibuat di Odoo |

Tanpa env wajib, endpoint mengembalikan `503 NOT_CONFIGURED` dan teater tetap tampil
normal (hanya QR yang tidak muncul). Akun server harus memiliki role **Admin Institute**
karena `POST /api/qr` dan `publish` produk ditolak untuk role lain. Request keluar dari
Node tanpa header `Origin`/`Referer` agar sesuai guard CSRF allowlist Namlah untuk
klien non-browser.

QR dibuat dengan `kind: "custom"` dan **tanpa `productId`**: `publish` mengembalikan id
`product.product`, sementara `/api/qr` memvalidasi `productId` sebagai `product.template`.
Submission produk memakai kategori **`Custom`**. Username TikTok pencipta resep ditulis
ke `notes` submission (menjadi deskripsi internal Odoo) sebagai referensi operasional;
username itu **tidak** ditampilkan di teks QR publik. Nama label penonton baru ikut bila
ada `consentOptIn: true` eksplisit.

## Halaman

| Path | Fungsi |
|---|---|
| `/` | Theater 3D untuk OBS / Live Studio |
| `/console.html` | Konsol sutradara: chat, `1/2/3`, paket koin, variant, antrian saweran, pindah adegan, status |
| `/quote/<id>` | Halaman quotation publik (link dikirim manual oleh viewer/host) |
| `/api/health` | Health check layanan (LOKAL; termasuk status connector) |
| `/api/recommendations?keyword=...` | Rekomendasi dari katalog LOKAL |
| `/api/quote` (POST) | Membuat quotation LOKAL (`LOK-...`) |
| `/api/recipe` (POST) | Membuat produk + QR Namlah aktif dari resep hasil konsultasi |
| `/api/gift-queue` (GET/POST) | Membaca antrian / menambah gift simulasi dari konsol (LOKAL) |
| `/api/gift-queue/serve` (POST) | Menandai satu antrean sebagai `Layani` (LOKAL) |
| `/api/avatar?url=...` | Proxy avatar dengan allowlist host TikTok/ByteDance (LOKAL) |
| `/control`, `/control/state` | Bus kontrol LOKAL: theater ↔ konsol |
| `/alkaff/api/quote` (POST) | Membuat quotation ALKAFF (`ALK-...`) di host `alkaf.*` |
| `/alkaff/api/quote/<id>` | Membaca quotation ALKAFF |
| `/alkaff/api/recipe` (POST) | Alias `/api/recipe` untuk brand ALKAFF (katalog tetap sesuai brand) |
| `/alkaff/control`, `/alkaff/control/state` | Bus kontrol ALKAFF; dipakai menu Sarang Semut dan theater |

Semua path di atas melayani halaman yang sama; `?brand=alkaff` mengubah katalog,
label, prefix quote, dan kontrak bus. Endpoint gift queue/avatar hanya tersedia di
lapisan Node untuk LOKAL; host ALKAFF memakai `deploy/serve.py` dan konsol simulasi.
Halaman quotation tanpa API juga punya fallback `localStorage` lewat `?local=1`.

## Query string theater

| Parameter | Default | Fungsi |
|---|---|---|
| `brand` | `lokal` | `alkaff` memakai katalog/host bus Alkaff; hostname `alkaf.*` juga otomatis |
| `keyword` | `kopi dingin` (LOKAL) / `kopi` (ALKAFF) | Keyword awal saat halaman dibuka |
| `controls` | `0` | `1` menampilkan panel kontrol host saat persiapan |
| `mode` | `portrait` (LOKAL) / `full` (ALKAFF) | `portrait` mengunci panggung 9:16; `split` menyediakan 40% atas untuk kamera host; `full` memakai landscape penuh |
| `channel` | `live` | Channel bus; harus sama dengan konsol |
| `transparent` | `0` | `1` membuat background transparan untuk Browser Source OBS |
| `api` | `/api` | Override URL API untuk pengujian |
| `control` | `/control` | Override URL bus kontrol |
| `quality` | `auto` | `low` / `medium` / `high` / `ultra`; `auto` memakai `high` pada PC mampu |
| `qrWindow` | `15000` | Lama QR Namlah tampil (ms); `0` membuat QR tetap tampil |

Contoh:

```text
https://scent.lokal.or.id/?controls=1&keyword=kopi%20dingin
https://scent.lokal.or.id/?channel=live&keyword=marbella
https://scent.lokal.or.id/?mode=portrait&channel=live
https://scent.lokal.or.id/?mode=full&channel=live
https://scent.lokal.or.id/?mode=split&channel=live
https://scent.lokal.or.id/console.html?channel=live
https://alkaf.lokal.or.id/?brand=alkaff&channel=live&keyword=kopi
https://alkaf.lokal.or.id/console.html?brand=alkaff&channel=live
```

### Kualitas & kompatibilitas browser

Tampilan LOKAL default portrait 9:16; gunakan `?mode=full` bila ingin landscape penuh
atau `?mode=split` untuk kamera host 40% atas. Profil kualitas default `high`
(kaca transmisi, HDRI, bayangan 1024, 60 fps).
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
npm test           # unit test brand, katalog, kualitas, matcher, state machine, gift, resep & klien Namlah
npm run build
npm start          # http://localhost:8089 (dist + API)
npm run smoke      # uji browser brand LOKAL (butuh Chrome)
BRAND=alkaff npm run smoke   # uji browser brand ALKAFF (hostname/query & bus)
```

Dari root repo, jalankan `python3 -m unittest scripts.tests.test_alkaff_recipe` untuk
menguji resep Namlah pada host Alkaff (`deploy/serve.py`).

Di PowerShell, set env sebelum perintah: `$env:BRAND='alkaff'; npm run smoke`.

Aset sudah disimpan di repo dan **tidak perlu internet saat LIVE**. Untuk mengunduh ulang
aset CC0 dari sumber aslinya: `npm run assets` (butuh Python 3).

## Pakai di OBS / TikTok Live Studio

1. Buka theater brand yang dipakai di Chrome/Edge —
   `https://scent.lokal.or.id/?channel=live&keyword=kopi%20dingin` atau
   `https://alkaf.lokal.or.id/?brand=alkaff&channel=live&keyword=kopi` —
   tekan `F11` untuk full-screen, lalu klik sekali halaman bila browser meminta gesture audio.
2. Di OBS tambahkan **Window Capture** pada jendela browser tersebut. Alternatif:
   **Browser Source** dengan URL yang sama dan `transparent background` bila memakai
   `?transparent=1`.
3. Untuk mode `split`, isi 40% atas dengan kamera host lewat overlay OBS.
4. Buka konsol di perangkat/host lain: `/console.html?channel=live` pada host brand yang
   sama, atau menu **Beranda → Live Console** di Sarang Semut lalu pilih tema **ALKAFF**
   atau **SCENT**. Kirim komentar simulasi, `1/2/3`, paket koin, variant, atau tekan tombol adegan;
   theater akan mengikuti bus yang sama. Untuk LOKAL dengan connector aktif, antrian
   saweran tampil di papan kanan teater dan di konsol.
5. Saat quotation muncul, salin link `/quote/<id>` dan bagikan manual/DM sesuai jalur resmi.

Perintah manual menghentikan auto-sequence, seperti perilaku Alkaff. Tekan **Auto** atau
ubah keyword untuk kembali ke urutan otomatis.

## Arsitektur singkat

```text
src/brand.js      konfigurasi dua brand: katalog, bus, prefix quote, label, keyword
src/world.js      Three.js: podium, botol kaca, cairan, mixer, partikel,
                  rak botol + mikroskop + pipa dari model CC0, panel teks diegetik,
                  papan koin + papan antrian gift (avatar,username,tier) interaktif
src/matcher.js    normalisasi → theme alias → product alias → fuzzy ringan
src/session.js    state machine per viewer + TTL + variant
src/bus.js        polling /control atau /alkaff/control; nested vs flat state
server/api.js     bus in-memory, rekomendasi, quotation, /api/recipe, gift + alias /alkaff/*
server/recipe.js  normalisasi resep LIVE: alias, opt-in nama, dan pagar klaim
server/namlah.js  klien endpoint internal Namlah: login/cache cookie → produk → QR
server/tiktok-live.js  jembatan opsional ke event CHAT/GIFT (LOKAL, pihak ketiga)
server/gift-queue.js   mapping diamonds→koin + normalisasi user + store antrian (LOKAL)
deploy/serve.py   host statis `dist`, bus Alkaff, quotation, dan resep Namlah di port 8088
tools/build_alkaff_catalog.py  generator katalog Alkaff dari CSV Odoo yang sudah ada
data/*.json       katalog LOKAL; data/alkaff/*.json katalog ALKAFF (generated)
```

Katalog LOKAL berasal dari `toko-alkaf/data/katalog-alkaff-odoo/katalog_parfum_alkaff_odoo.csv`
hanya untuk nama, keluarga aroma, notes, dan varian. Katalog ALKAFF (164 produk, 40 tema) dibuat
dari CSV yang sama plus `toko-alkaf/data/pengetahuan-parfum/05_tema_layanan.csv` memakai
`python tools/build_alkaff_catalog.py`; hasilnya disimpan di `data/alkaff/` dan diuji oleh
`tests/alkaff-catalog.test.js`. **Data supplier, harga beli, dan kontak tidak ikut disalin.**
Harga pada quotation adalah angka referensi demo dan wajib diverifikasi sebelum transaksi.

## Deploy ke scent.lokal.or.id

Host ini dilayani oleh `node server/index.js` (bukan `deploy/serve.py`) yang menyajikan
`dist/` dan endpoint `/api/*`, `/control/*`, termasuk `/api/recipe`.

1. Di server: `npm ci && npm run build`.
2. Simpan konfigurasi Namlah di file di luar working copy, mode `600`, misalnya
   `/home/mintbag/.config/lokal-scent-theater/namlah.env`:

   ```ini
   NAMLAH_BASE_URL=http://127.0.0.1:8071
   NAMLAH_PUBLIC_BASE_URL=https://app.lokal.or.id
   NAMLAH_LOGIN=admin
   NAMLAH_PASSWORD=<password-odoo>
   NAMLAH_STORE_PARTNER_ID=689
   NAMLAH_ORDER_URL=https://app.lokal.or.id/
   ```

3. Jalankan sebagai service user systemd:

   ```ini
   [Unit]
   Description=scent.lokal.or.id - Lokal Scent Theater (Node)
   After=network.target odoo-nml.service

   [Service]
   Type=simple
   WorkingDirectory=/home/mintbag/Desktop/NUAMLAH/apps/lokal_scent_theater
   Environment=PORT=8089
   EnvironmentFile=/home/mintbag/.config/lokal-scent-theater/namlah.env
   ExecStart=/home/mintbag/.local/bin/node server/index.js
   Restart=on-failure
   RestartSec=3

   [Install]
   WantedBy=default.target
   ```

   Unit lama `scent-web.service` yang menyajikan mirror statis lewat `deploy/serve.py`
   harus di-stop dan di-disable agar port `8089` tidak bentrok.

4. Cloudflare Tunnel: petakan hostname `scent.lokal.or.id` ke `http://127.0.0.1:8089`.
5. Setelah deploy, uji `https://scent.lokal.or.id/api/health`, lalu buka theater dan
   konsol dengan `channel` yang sama. Uji alur penuh dengan `POST /api/recipe`; respons
   `qrUrl` harus memakai host `NAMLAH_PUBLIC_BASE_URL`, bukan host internal Odoo.

## Deploy ke alkaf.lokal.or.id (ALKAFF)

Build yang sama dipakai di sini; tidak ada engine Flutter/web terpisah untuk theater.

1. Salin hasil `npm run build` (`apps/lokal_scent_theater/dist/`) ke host Alkaff, lalu aktifkan
   `deploy/alkaff-web.service`. Contoh unit sudah mengarahkan
   `ALKAFF_WEB_WWW=/path/to/nuamlah/apps/lokal_scent_theater/dist` dan port `8088`.
2. `deploy/serve.py` menyajikan file statis, bus `/alkaff/control*`, quotation
   `/alkaff/api/quote*`, dan resep `/alkaff/api/recipe*`. State bus disimpan di
   `ALKAFF_CONTROL_STATE` di luar repo. Variabel `NAMLAH_*` pada tabel sebelumnya
   juga harus diset di service Alkaff agar produk/QR bisa dibuat dari host ini.
3. Cloudflare Tunnel:

   ```yaml
   ingress:
     - hostname: alkaf.lokal.or.id
       service: http://127.0.0.1:8088
   ```

4. Menu Sarang Semut **Live Console** menyediakan dua tema. Tema **ALKAFF** memanggil
   `/alkaff/control` same-origin; tema **SCENT** memanggil `/scent/control` yang diproksikan
   ke `/control` di port `8089` oleh `namlah_web` / `namlah-web.service` pada host
   `app.lokal.or.id` dan `namlah.lokal.or.id`. `deploy/serve.py` juga membawa proxy
   yang sama agar salinan kanonik sesuai dengan file live. Buka Beranda →
   **Live Console**, pilih tema, lalu samakan `channel` dengan theater.
5. Uji cepat: `npm run smoke` dengan `BASE_URL=https://alkaf.lokal.or.id` dan `BRAND=alkaff`,
   lalu pastikan panel konsol menampilkan `quoteUrl` dan tombol **Pilih 1/2/3**, **koin**,
   serta **variant**.

Endpoint `/control` sengaja terbuka untuk simulasi lokal. Sebelum produksi dengan data nyata,
terapkan autentikasi/otorisasi dan proteksi CSRF/CORS seperti yang diwajibkan dokumen LIVE
untuk endpoint `/internal/*`, serta batasi akses ke bus kontrol. `/api/recipe` juga perlu
dibatasi di edge (mis. hanya host Sarang Semut/konsol yang diizinkan atau rate limit) karena
memiliki efek samping nyata ke Odoo.

## Pagar konten

- Notes adalah gambaran keluarga wewangian, bukan komposisi resmi pabrik.
- Tidak ada klaim tahan 24 jam, bebas alergi, afrodisiak, menghangatkan tubuh, halal,
  atau kesehatan tanpa bukti/sertifikasi.
- Harga tidak disembunyikan di balik gift.
- DM selalu dimulai oleh viewer; tidak ada auto-DM.
- QR mengarah ke landing resmi Namlah `/q/<kode>` dan CTA pemesanan memakai URL
  terverifikasi dari admin; tidak ada pembayaran otomatis.
- Nama label penonton tidak disimpan tanpa opt-in eksplisit; username TikTok hanya
  menjadi catatan internal produk, bukan teks QR publik.

Rincian sumber aset, lisensi, dan inspirasi visual ada di [`ASSETS.md`](ASSETS.md).
