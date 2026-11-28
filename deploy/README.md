# Deploy Namlah (self-hosted)

Topologi repo untuk server target dengan DB **`nml`**. Path di bawah adalah
placeholder; operator menggantinya di server. Jangan simpan token Cloudflare,
password DB, atau token admin di repo.

## Arsitektur

| Host | Tujuan | Upstream |
| --- | --- | --- |
| `nml.lokal.or.id` | Odoo DB `nml` (web + API) | `127.0.0.1:8071` |
| `namlah.lokal.or.id` | Webapp superapp Namlah di `/app` (modul `namlah_web`, host-gated) + proxy bus Live Console (`/alkaff/control`, `/scent/control`) | `127.0.0.1:8071` |
| `app.lokal.or.id` | Flutter web superapp Namlah + **Live Console** dua tema (proxy `/api/`, `/alkaff/control`, `/scent/control`) | `127.0.0.1:8085` → `8071` (+ `8089` untuk SCENT) |
| `alkaff.lokal.or.id`, `alkaf.lokal.or.id` | Theater **engine Three.js bersama** `apps/lokal_scent_theater/dist` (bukan Flutter), quote, proxy `/alkaff/api/` + bus `/alkaff/control` | `127.0.0.1:8088` → `8071` |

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
Output default `/home/mintbag/namlah-web/www` dan bisa diubah lewat
`NAMLAH_WEB_WWW`. Jangan mengekspor `NAMLAH_WEB_ORIGIN` secara global saat
membangun kedua host: `build-namlah-web.sh` memakai variabel yang sama dengan
default `https://namlah.lokal.or.id`, sehingga override tidak sengaja bisa
mengarahkan API build ke host lain.

Setelah build, skrip menambahkan query versi hash pada `flutter_bootstrap.js`
dan `main.dart.js`. Ini mencegah CDN/proxy menyajikan bundle Flutter lama
setelah deploy; jangan dihapus saat menyalin aset ke host lain.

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

## Service

```bash
systemctl --user daemon-reload
systemctl --user enable --now namlah-web.service alkaff-web.service
```

| Unit | Port | Fungsi |
| --- | --- | --- |
| `odoo-nml.service` | 8071 | Odoo DB `nml` |
| `namlah-web.service` | 8085 | Build Namlah + Live Console untuk `app.lokal.or.id`; live menjalankan `/home/mintbag/namlah-web/serve.py` |
| `alkaff-web.service` | 8088 | Build Three.js bersama + `/quote/<id>` + quote API + `/alkaff/api/` proxy + bus kontrol |

`deploy/serve.py` adalah salinan kanonik di repo untuk deployment. Di host yang
aktif, `namlah-web.service` menjalankan `/home/mintbag/namlah-web/serve.py`
(bus `/alkaff/control` + proxy `/scent/control`), bukan file di repo;
`alkaff-web.service` menjalankan `deploy/serve.py` dengan bus diaktifkan untuk
engine Three.js bersama.

Untuk host `namlah.lokal.or.id`, webapp disajikan langsung oleh Odoo lewat
`namlah_web`, jadi tidak perlu service port 8085 untuk host itu.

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

## Bus kontrol Alkaff

Konsol Namlah (`/app`) dan theater (`alkaff/...`) memakai endpoint yang sama:

| Metode | Path | Fungsi |
| --- | --- | --- |
| `POST` | `/alkaff/control` | antrekan perintah |
| `GET` | `/alkaff/control?channel=...&since=...&limit=40` | theater mengambil perintah baru |
| `POST` | `/alkaff/control/state?channel=...` | theater mempublikasikan state |
| `GET` | `/alkaff/control/state?channel=...` | konsol membaca state |
| `POST` / `GET` | `/scent/control` | proxy ke `/control` di service Node SCENT |
| `POST` / `GET` | `/scent/control/state` | proxy ke `/control/state` di service Node SCENT |

Pada host `namlah.lokal.or.id`, `namlah_web` mem-proxy `/alkaff/control*` ke
`http://127.0.0.1:8088`. Pada host `alkaff`/`alkaf`, `deploy/serve.py`
menyajikannya langsung. State disimpan bersama di `ALKAFF_CONTROL_STATE` (default
`deploy/runtime/alkaff-control.json`; di service contoh memakai
`/path/to/odoo-data/alkaff-control.json`) dengan lock file. `since=-1` berarti
bootstrap tanpa replay.

Untuk tema SCENT, `namlah_web` (host `namlah.lokal.or.id`) dan `namlah-web.service`
(host `app.lokal.or.id`) mem-proxy `/scent/control*` ke service Node theater di
`127.0.0.1:8089`. Prefix `/scent` dibuang sehingga tujuan akhirnya `/control*`;
proxy ini ada karena engine SCENT berjalan sebagai service Node terpisah, bukan
di Odoo. `deploy/serve.py` juga memuat proxy yang sama agar salinan kanonik
tidak menyimpang dari file live.

Perintah yang diterima bus: `keyword`, `scene`, `play`, `reset`, `split`,
`chat`, `clearChat`, `gift`, `variant`, `presenter`, `speak`, `robot`, `reward`,
`rewardReplay`, `rewardClear`, `rewardRevoke`, `customDraft`.

Catatan: `gift` dan `variant` dipakai alur baru (paket koin + varian quotation).
Perintah `presenter`/`speak`/`robot`/`reward*` masih diterima dan disimpan di
state untuk panel legacy, tetapi belum menggerakkan engine 3D bersama.

> Bus belum punya HMAC/sesi wajib. Jangan dipakai untuk kanal `live` publik
> sebelum pagar akses ditambahkan.

### Yang belum ikut ter-porting

Backend reward/decision/QR (`/alkaff/reward/*`, `/a/<token>`) dan addon
`alkaff_custom_request` belum ada di repo ini. Endpoint tersebut sebelumnya
hidup di `/home/mintbag/namlah-web/serve.py` di host lama. Build Flutter di
`app.lokal.or.id` masih menampilkan panel reward, tetapi endpoint publiknya
belum diverifikasi dan belum ada di repo: anggap legacy/perlu backend. Theater
dan perintah kontrol dasar sudah bisa jalan dari repo; panel reward/custom draft
baru penuh setelah backend itu dipindah atau ditulis ulang.

## Verifikasi cepat

Dari server target:

```bash
curl -fsS -H 'Host: nml.lokal.or.id' http://127.0.0.1:8071/api/odoo/health
curl -fsS -H 'Host: namlah.lokal.or.id' -o /dev/null -w '%{http_code}\n' \
  http://127.0.0.1:8071/app/
curl -fsS http://127.0.0.1:8088/alkaff/api/health
curl -fsS 'http://127.0.0.1:8088/alkaff/control/state?channel=live'
curl -fsS -o /dev/null -w '%{http_code}\n' 'http://127.0.0.1:8088/quote/ALK-TEST?brand=alkaff'
```

Setelah tunnel dipindah, ulangi lewat HTTPS untuk keempat host dan uji:
`/app/` 200 hanya di host `namlah`, host lain 404, bus control berbalas,
theater menerima perintah, dan login Flutter lolos allowlist origin.

> Jangan simpan token Cloudflare/GitHub di repo. Token aktif tersimpan di luar
> working copy dengan izin `600`.
