# `Scent Live Console` — Arsitektur & Review

> Status: simulasi manual dengan **engine teater 3D bersama** dan **konsol universal dua target**
> Review terakhir: 2026-11-28 · penyesuaian konsol universal: 2026-11-30
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
> Kontrak API (sumber kebenaran): [`scent-live-console-api.md`](scent-live-console-api.md)
> README engine: [`../../apps/lokal_scent_theater/README.md`](../../apps/lokal_scent_theater/README.md)
> Nama file ini dan `x_menu_code` tetap `alkaff-live-console` untuk kompatibilitas; label yang tampil adalah **Scent Live Console**.

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Scent Live Console` (alias lama: `Alkaff Live Console`) |
| Kategori | `Kurasi` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| File UI aktif | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` (perubahan label/target menjadi tanggung jawab pemilik screen; dokumen ini tidak mengubah kode) |
| Konsol universal | `https://namlah.lokal.or.id/app/` → Beranda → **Scent Live Console** |
| Gateway same-origin | `/scent/console/v1/` pada host `namlah.lokal.or.id` (host lain `404`) |
| Target LOKAL | `https://scent.lokal.or.id/` · upstream `http://127.0.0.1:8089` · bus nested, cursor `0`, quote `LOK-` |
| Target ALKAFF | `https://alkaff.lokal.or.id/` (alias `alkaf.`) · upstream `http://127.0.0.1:8088` · bus flat, cursor `-1`, quote `ALK-` |
| Konsol web alternatif (legacy) | `https://alkaf.lokal.or.id/console.html?brand=alkaff&channel=<channel>` |
| Theater ALKAFF | `https://alkaff.lokal.or.id/?brand=alkaff&controls=0&channel=<channel>` |
| Engine | `apps/lokal_scent_theater/dist` (Three.js), disajikan server Node di `8089` atau `deploy/serve.py` di `8088` |
| Bus / API | Gateway `/scent/console/v1/{targets,capabilities,control,state,gift-queue,live-events,quote,catalog,presets,theater-url}`; upstream `/control*` (LOKAL) dan `/alkaff/control*` (ALKAFF). Bukan route `/api/...` Odoo; tidak ada di inventory route. |
| Brand id | `lokal` atau `alkaff` (`?brand=alkaff` **atau** hostname `alkaff.*`/`alkaf.*`) |

Salinan lama di `namlah-work/` sudah dihapus 28 Nov 2026; sumber aktif ada di root.

## 2. Perilaku

Konsol **tidak memuat iframe/pratinjau**. Flutter memakai `Dio` same-origin ke gateway
`/scent/console/v1/` di host `namlah.lokal.or.id`; gateway yang memilih upstream theater.
Theater 3D di perangkat/host lain melakukan polling bus sesuai target aktif.

- **Pemilih target:** segmented control `LOKAL` / `ALKAFF`. Saat target berubah, konsol
  mengreset channel ke `live`, mereset status, memuat ulang `capabilities`, memulai lagi
  polling state, dan memperbarui URL theater dari `/theater-url`.
- **API mendeskripsikan diri:** `GET /scent/console/v1/capabilities?target=...` menentukan
  feature/command/limit yang ditampilkan. Command theater memakai nama yang sama di dua
  target; gateway menerjemahkan path dan kontrak state.
- **Fitur tidak tersedia:** gift queue, live events, avatar proxy, dan live connector hanya
  aktif pada LOKAL. Untuk ALKAFF, endpoint gateway tetap menjawab `200` dengan
  `supported:false` dan alasan `brand.liveQueue=false`; UI merender kartu abu-abu, bukan error.
- **Happy path:** operator memilih target + channel → mengirim keyword/komentar → theater
  mencocokkan 3 kandidat dari katalog target → operator menekan **Pilih 1/2/3** → adegan
  `mixing` → quotation dibuat → `quoteUrl` muncul di panel → operator menyalin keyword DM.
- **Auto/manual:** tombol **Auto sequence** menjalankan `boot → scan → mix → analyze → result`.
  Perintah manual (termasuk `chat`, `scene`, `gift`) menghentikan auto; **Reset** kembali ke
  `boot` dan menghapus state sesi. Batch dan preset memakai jalur yang sama.
- **Empty state:** sebelum state ada, panel memakai `boot` / `MENYIAPKAN` / `—`.
- **Error state:** kegagalan jaringan menampilkan `_error` merah; polling 1,5 detik tetap berjalan.
  `since=-1` dipakai ALKAFF untuk mencegah replay perintah lama; LOKAL mulai dari `0`.
  Bila upstream tidak merespons, `capabilities` tetap dikembalikan gateway dengan
  `upstream.ok=false` dan `upstream.error`.
- **Batas kewenangan:** simulasi manual. Tidak ada API TikTok, tidak ada auto-DM, tidak ada
  klaim harga/supplier/pembayaran. Viewer yang memulai DM dengan keyword dari quotation.

## 3. Paritas fitur untuk dua target

Nama command theater **sama** untuk LOKAL dan ALKAFF. Yang berbeda adalah kontrak bus,
cursor awal, prefix quote, katalog, dan empat fitur LOKAL-only yang ditandai
`supported:false` pada ALKAFF.

| Fitur | Implementasi di `Scent Live Console` | Kontrak / dukungan |
| --- | --- | --- |
| Pemilih target | Segmented `LOKAL` / `ALKAFF`; header menampilkan target, brand, kontrak bus, status upstream | `GET /targets`, `GET /capabilities?target=` |
| Chat/keyword viewer | Input komentar + chip keyword (ALK: `kopi`, `vanilla`, `marbella`, `retro`, `office`, `attar`, `floral`, `gift`, `oud`) | `chat` / `keyword` (dua target) |
| Preset tema live | Dropdown **Tema live** di panel alur: `Scent · Kopi Dingin`, `Scent · Marbella`, `Alkaff · Marbella`, `Alkaff · Oud`, `Retro Alkaff`; otomatis ganti target bila perlu lalu kirim keyword | `chat` lewat gateway, SOP 6 tahap tetap sama |
| Rekomendasi 3 produk | Katalog target; katalog ALKAFF generated 164 produk + 41 tema; matcher tema → alias → nama → fuzzy | sisi theater |
| Pilih `1/2/3` | Tombol **Pilih 1/2/3** saat status `waiting-choice` | `chat` dengan comment `1`, `2`, atau `3` |
| Mixing + quotation | `waiting-choice → mixing → quote-ready`; link `/quote/<id>?brand=<target>` | state `quoteUrl`; prefix `LOK-` / `ALK-` |
| Paket koin | Tombol `1/2/5/10/20 koin` | `gift` dengan payload `tier` (simulasi) |
| Variant quotation | Dropdown `EDT / EDP / EXTRAIT` | `variant` dengan `userId`, `variant` |
| Sutradara adegan | `boot`, `scan`, `mix`, `analyze`, `result`, Auto, Reset, Split, Hapus chat | `scene`, `play`, `reset`, `split`, `clearChat` |
| Theater 3D | `viewer`, `bottle`, `zoom`, `bottleExit`, `zoomOut`, `racks`, `cameraZoomIn`, `cameraZoomOut`, `shape`, `previewBottle`, `fillBottle`, `serveGift` | diterima **kedua** upstream lewat gateway |
| Batch & preset | Maks. 20 command sekali kirim; preset `obs-vertical`, `showcase-12`, `quote-mode`, `clean-start` | `/control/batch`, `/presets/<id>/apply` |
| CTA DM | **Salin keyword DM**; teater menampilkan `DM <CTA>` | `DMCaptured` setelah viewer memulai DM; tanpa auto-DM |
| Tautan theater | Field URL dari `/theater-url`, `?brand=<target>&channel=...` | dibuka di perangkat/host lain |
| Quotation fallback | Jika API tidak tersedia, quote disimpan di `localStorage` dan dibaca via `?local=1` | `scent-quote:alkaff:<id>` untuk ALKAFF |
| Gift queue / live event / avatar / connector | Panel aktif di LOKAL; placeholder abu-abu di ALKAFF | `/gift-queue`, `/live-events`, `/health`; ALKAFF `supported:false` |

## 4. Arsitektur (alur data)

```text
Flutter /app → Beranda → Scent Live Console (pilih target lokal | alkaff)
  → GET /scent/console/v1/targets + /capabilities?target=...   [same-origin namlah.lokal.or.id]
  → POST /scent/console/v1/control?target=&channel=...         [body universal]
  → namlah_web (host-gated, gateway /scent/console/v1/)
      ├─ target=lokal  → SCENT_CONSOLE_LOKAL_UPSTREAM  = http://127.0.0.1:8089/control
      └─ target=alkaff → SCENT_CONSOLE_ALKAFF_UPSTREAM = http://127.0.0.1:8088/alkaff/control
  → theater Three.js polling bus upstream yang sesuai
  → theater mempublikasikan state (nested di 8089 / flat di 8088)
  → konsol polling GET /scent/console/v1/state?target=&channel=... setiap 1,5 detik
  → quotation lewat /scent/console/v1/quote?target=... atau /quote/<id>?target=...
    → /api/quote* (LOKAL) atau /alkaff/api/quote* (ALKAFF)
```

Flutter **tidak** memanggil `scent.lokal.or.id` atau `alkaff.lokal.or.id` secara langsung,
dan tidak lagi memanggil `/alkaff/control` langsung. Path lama `/alkaff/control`
tetap dipakai theater/host Alkaff, bukan jalur Flutter universal.

Konsol web alternatif yang disajikan engine yang sama tetap berfungsi:

```text
https://scent.lokal.or.id/console.html?channel=live
  → /control + /control/state (state nested)
https://alkaff.lokal.or.id/console.html?brand=alkaff&channel=live
  → /alkaff/control + /alkaff/control/state (state flat, brand dari query/hostname)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI konsol | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` | `Dio` same-origin ke gateway, bukan `dart:html`/iframe |
| Gateway konsol | `namlah-odoo-addons/namlah_web/controllers/main.py` | prefix `/scent/console/v1/`; host-gated `namlah.lokal.or.id` saja; `auth='public'`, `csrf=False` |
| Upstream LOKAL | server Node `apps/lokal_scent_theater/server` | port `8089`; `/control`, `/control/state`, `/api/capabilities`, gift queue/live event/avatar |
| Upstream ALKAFF | `deploy/serve.py` via `deploy/alkaff-web.service` | port `8088`; `/alkaff/control*`, `/alkaff/api/capabilities`, quote; melayani `dist` yang sama |
| Env gateway | `SCENT_CONSOLE_LOKAL_UPSTREAM` / `SCENT_CONSOLE_ALKAFF_UPSTREAM` | `8089` / `8088`; contoh komentar di `deploy/namlah-web.service` |
| File state ALKAFF | `ALKAFF_CONTROL_STATE` | default `deploy/runtime/alkaff-control.json`; di service contoh `/path/to/odoo-data/alkaff-control.json` |
| Engine theater | `apps/lokal_scent_theater/` | `src/brand.js`, `src/world.js`, `src/bus.js`, `src/main.js` |
| Katalog LOKAL/ALKAFF | `apps/lokal_scent_theater/data/*.json`, `data/alkaff/*.json` | ALKAFF generated oleh `tools/build_alkaff_catalog.py` |

## 5. Kontrak singkat (gateway)

Ringkasan berikut mengikuti kontrak
[`scent-live-console-api.md`](scent-live-console-api.md); detail error, limit, dan
normalisasi ada di dokumen itu.

| Method | Path gateway | Mapping upstream |
| --- | --- | --- |
| `GET` | `/targets` | dua target: `lokal`, `alkaff` |
| `GET` | `/capabilities?target=` | `/api/capabilities` atau `/alkaff/api/capabilities` |
| `GET` | `/control?target=&channel=&since=&limit=` | `/control?...` atau `/alkaff/control?...` |
| `POST` | `/control?target=&channel=` | `/control` atau `/alkaff/control` |
| `POST` | `/control/batch?target=&channel=` | beberapa POST berurutan (maks. 20) |
| `GET/POST` | `/state?target=&channel=` | `/control/state` (nested) atau `/alkaff/control/state` (flat) |
| `GET/POST` | `/gift-queue?target=&channel=` dan `/gift-queue/serve` | `supported:false` untuk `alkaff` |
| `GET` | `/live-events?target=&channel=&since=`, `/health?target=` | `supported:false` untuk `alkaff` |
| `GET/POST` | `/quote/<id>?target=`, `/quote?target=`, `/catalog?target=&keyword=&limit=` | `/api/quote*`/`/api/recommendations` atau `/alkaff/api/quote*`/`/alkaff/api/recommendations` |
| `GET` | `/presets`, `/theater-url?target=&channel=&orientation=&quality=` | preset batch + URL theater |

Body `POST /scent/console/v1/control?target=lokal&channel=live` (universal):

```json
{"source": "namlah-scent-console", "command": "chat", "payload": {"username": "viewer_demo", "comment": "2"}}
```

Balasan: `{"ok": true, "target": "lokal", "channel": "live", "command": {"id": 12}}`.
Pada level upstream, ALKAFF masih menerima body lama
`{source, channel, command, payload}` di `/alkaff/control`; gateway yang menambahkan
`channel` dari query dan menerjemahkan path.

Perintah yang dipakai alur 3D baru (nama sama di kedua target):

| Command | Payload | Efek |
| --- | --- | --- |
| `chat` | `{username, comment}` | keyword → rekomendasi; `1/2/3` → mixing; keyword DM → `dm-captured` |
| `keyword` | `{keyword}` | ganti keyword awal dan aktifkan auto |
| `scene` | `{scene}` | pindah ke `boot/scan/mix/analyze/result` (juga `bottle`, `racks`), mode manual |
| `play` | `{keyword?}` | jalankan urutan otomatis dari `boot` |
| `reset` | `{}` | kembali ke `boot`, hapus sesi/quote |
| `split` | `{enabled}` | sisihkan 40% atas untuk kamera host |
| `clearChat` | `{}` | hapus chat di panel teater |
| `gift` | `{tier}` | efek koin `1/2/5/10/20` (atau `sparkle`, `mix`, `premium`), simulasi |
| `variant` | `{userId, variant}` | ubah varian sebelum quotation |
| `viewer`, `bottle`, `zoom`, `bottleExit`, `zoomOut`, `racks`, `cameraZoomIn`, `cameraZoomOut`, `shape`, `previewBottle`, `fillBottle`, `serveGift` | sesuai command | wajib diterima **kedua** upstream; sebelumnya sebagian ditolak ALKAFF |

Batch memakai
`{"channel":"live","source":"namlah-scent-console","commands":[...]}` dan balasan
memuat `results` per command serta `cursor`; command gagal tidak menghentikan batch.

State: `GET` selalu mengembalikan `{ok, target, channel, contract, state}`.
`POST` dari konsol selalu `{state:{...}}`; gateway mengonversi menjadi
`{channel, state:{...}}` untuk LOKAL dan `{channel, ...field}` untuk ALKAFF.
Field state ALKAFF yang wajib tersedia agar status konsol setara LOKAL:
`mixFill`, `labelUser`, `bottleShape`, `layout`, `cameraZoom`, `auto`, `quality`,
`webgl`, `giftQueue` — di samping field lama. Flag capability
`liveConnector`, `giftQueue`, `liveEvents`, `avatarProxy` tetap `false` untuk ALKAFF.

Contoh respons tidak didukung (HTTP 200):
`{"ok": true, "supported": false, "target": "alkaff", "reason": "brand.liveQueue=false", "queue": [], "served": []}`.

Preset bawaan: `obs-vertical`, `showcase-12`, `quote-mode`, `clean-start`.
`orientation` default `vertical`, `quality` default `auto`.

Perintah lama yang masih diterima bus dan disimpan di state: `presenter`, `speak`, `robot`,
`reward`, `rewardReplay`, `rewardClear`, `rewardRevoke`, `customDraft`. Perintah ini berasal
dari panel legacy di UI Flutter/decision engine; **engine 3D bersama belum mengonsumsinya**
sebagai aksi adegan. Jangan mengira panel robot/reward menggerakkan teater 3D tanpa implementasi
lanjutan.

State ALKAFF yang dipublikasikan theater tetap flat: `scene`, `status`, `theme`, `cta`,
`products`, `quoteUrl`, `brand`, `split`, `updatedAt`, plus field konsol baru
`mixFill`, `labelUser`, `bottleShape`, `layout`, `cameraZoom`, `auto`, `quality`,
`webgl`, `giftQueue`. LOKAL memakai state nested dengan field yang setara. Status yang
dipakai konsol: `idle`, `scan`, `waiting-choice`, `mixing`, `quote-ready`,
`dm-captured`, dan `koin-<n>`. Field legacy `presenterMode`, `robotAction`, `speaking`,
`reward*` tetap ada di default state untuk kompatibilitas panel lama.

### Mode presenter (legacy)

| Mode | Perilaku di panel lama |
| --- | --- |
| `host` | Narasi/robot dimatikan; audio host dari mic/OBS. |
| `robot` | Operator mengirim `speak` dan `robot` untuk bicara/gerak. |
| `autopilot` | Robot mengikuti script lima adegan (default). |

Aksi robot lama: `idle`, `scan`, `mix`, `qc`, `pour`, `point`. Teks `speak` memakai Web Speech
`id-ID` bila tersedia. Tidak ada subtitle di layar. Detail alur reward/decision/QR dan pagar
klaim tetap dirujuk di
[`../alkaff-reward-qr-custom-draft.md`](../alkaff-reward-qr-custom-draft.md); backend tersebut
masih di luar repo ini dan **belum ter-porting ke engine 3D**.

## 6. Katalog, quotation, dan pagar konten

- Katalog dibuat dari `toko-alkaf/data/katalog-alkaff-odoo/katalog_parfum_alkaff_odoo.csv`
  dan `toko-alkaf/data/pengetahuan-parfum/05_tema_layanan.csv` lewat
  `apps/lokal_scent_theater/tools/build_alkaff_catalog.py`. Hasil: 164 produk, 41 tema.
- Tidak ada data supplier, harga beli, atau kontak yang disalin. Harga quote bersifat referensi
  demo dan wajib diverifikasi sebelum transaksi.
- Quote ID memakai prefix `ALK-` untuk ALKAFF dan `LOK-` untuk LOKAL; root path
  `/quote/<id>?brand=<target>`. Konsol membuat quote lewat
  `/scent/console/v1/quote?target=...` (gateway menerjemahkan ke
  `/alkaff/api/quote` atau `/api/quote`).
- Jika API quote tidak tersedia, theater menyimpan quote ke `localStorage` dan halaman
  quotation membacanya dengan `?brand=alkaff&local=1`. Katalog lewat
  `/scent/console/v1/catalog?target=&keyword=&limit=`.
- Notes hanya gambaran keluarga wewangian. Tidak ada klaim tahan 24 jam, bebas alergi,
  afrodisiak, menghangatkan tubuh, halal, atau kesehatan tanpa bukti.
- Harga tidak disembunyikan di balik gift. DM selalu dimulai viewer; **tidak ada auto-DM**.

## 7. Prasyarat & konfigurasi

- Upstream LOKAL: server Node `apps/lokal_scent_theater` aktif di port `8089`, melayani
  `/api/capabilities`, `/control`, `/control/state`, `/api/health`, gift queue, live event,
  dan avatar. Host publik: `scent.lokal.or.id`.
- Upstream ALKAFF: `alkaff-web.service` aktif di port `8088` dengan
  `ALKAFF_WEB_WWW=.../apps/lokal_scent_theater/dist`, melayani
  `/alkaff/api/capabilities`, `/alkaff/control*`, dan quote. Host publik:
  `alkaff.lokal.or.id` (alias `alkaf.lokal.or.id`).
- Modul `namlah_web` terpasang di DB `nml` dan menyajikan gateway `/scent/console/v1/`
  **hanya** untuk host `namlah.lokal.or.id`. Gateway memakai
  `SCENT_CONSOLE_LOKAL_UPSTREAM=http://127.0.0.1:8089` dan
  `SCENT_CONSOLE_ALKAFF_UPSTREAM=http://127.0.0.1:8088`; kedua env tercantum dengan
  komentar di `deploy/namlah-web.service` dan wajib disamakan pada unit Odoo yang
  menjalankan gateway. Jangan mengarahkan keduanya ke port yang sama.
- Channel konsol dan theater harus identik untuk target aktif; saat target berganti,
  konsol kembali ke channel `live` dan cursor (`0` LOKAL / `-1` ALKAFF).
- Browser theater perlu satu kali interaksi jika autoplay audio diblokir.
- `ALKAFF_CONTROL_STATE` harus berada di path yang bisa ditulis service dan di luar git.
- Token review admin (`NAMLAH_WEB_ADMIN_TOKEN`) dibaca dari environment, bukan repo.
- Smoke gateway memakai header `Host: namlah.lokal.or.id`; langkah verifikasi dan contoh
  `curl` ada di [`../../deploy/README.md`](../../deploy/README.md). Angka uji belum
  dijalankan untuk penyesuaian ini.

## 8. Status implementasi & bukti

Bukti di bawah adalah **snapshot 2026-11-28** dan tidak berubah pada sesi docs ini.
Angka tersebut belum mencakup konsol universal/gateway; jangan dianggap sebagai bukti
untuk kontrak baru.

| Item | Bukti |
| --- | --- |
| UI konsol + paritas fitur | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` |
| Engine satu build dua brand | `apps/lokal_scent_theater/src/brand.js`, `src/world.js`, `src/main.js` |
| Kontrak bus Alkaff | `deploy/serve.py`; `scripts/tests/test_alkaff_control_bus.py` → 6 test lulus |
| Katalog generated | `tools/build_alkaff_catalog.py`; `tests/alkaff-catalog.test.js` → 5 test lulus |
| Unit test JS | `npm test` → 53 test, 53 lulus, 0 gagal (termasuk connector + coin drive) |
| Analisis Flutter | `flutter analyze` → No issues found |
| Test Flutter | `flutter test` → 33 test lulus (termasuk 5 test LIVE/Coin Drive) |
| Build produksi | `npm run build` (Vite 8.4) → berhasil; chunk Three.js >500 kB (warning, bukan error) |
| Smoke browser | `npm run smoke` LOKAL (host Node) dan `BRAND=alkaff npm run smoke` pada host Node **serta** `deploy/serve.py` → WebGL aktif, konsol & quote HTTP 200 |
| Panel reward/decision | masih legacy; endpoint backend di luar repo, belum ter-porting ke 3D |

### Hasil verifikasi konsol universal (2026-11-30)

| Item | Hasil |
| --- | --- |
| Daftar target | Diuji via mock gateway: dua target; host lain `404` (runtime Odoo tidak hidup di workstation ini) |
| Capabilities | Upstream LOKAL (`/api/capabilities`) dan ALKAFF (`/alkaff/api/capabilities`) diuji; gateway fallback statis diuji via mock |
| Command theater | Command baru diterima bus ALKAFF dan gateway; mapping lokal/alkaff diuji via mock |
| State | GET/POST dan konversi nested/flat diuji; field state ALKAFF lengkap diuji di bus |
| Batch & preset | `results` per command dan preset apply diuji via mock gateway |
| Fitur LOKAL-only | ALKAFF → `200 supported:false` diuji via mock gateway |
| `theater-url` | URL sesuai target/channel/`orientation`/`quality` (mock gateway) |
| Regresi | Vite build OK; Node **53/53**; Python bus + gateway **27/27**; Flutter analyze bersih; Flutter **33/33**; smoke LOKAL dan ALKAFF OK. Smoke publik menunggu deploy build baru. |

Contoh `curl` lengkap ada di [`../../deploy/README.md`](../../deploy/README.md). Runtime
gateway dengan Odoo hidup masih perlu dicek operator di host `namlah.lokal.or.id`.

## 9. Risiko & keputusan owner

- Ini simulasi; jangan mengira ada integrasi TikTok, auto-DM, pembayaran, atau gift konversi resmi.
- Bus kontrol dan gateway sengaja `auth='public'`, `csrf=False` mengikuti pola `/app`.
  Sebelum produksi dengan data nyata, tambahkan `X-Console-Token`/sesi Odoo, origin check, dan
  rate limit per pengguna; jangan jadikan endpoint ini pembayaran atau pengirim DM.
- Konfigurasi gateway dua env harus berbeda port. Jika `SCENT_CONSOLE_ALKAFF_UPSTREAM`
  salah arah ke `8089`, UI akan menampilkan capabilities/state LOKAL untuk label ALKAFF.
- Bila upstream mati, gateway tetap mengembalikan capability statis dengan
  `upstream.ok=false`; operator harus memeriksa status upstream di header, bukan mengira feature aktif.
- Fitur LOKAL-only pada ALKAFF sengaja `supported:false`. Jangan menambah `liveQueue` ALKAFF
  hanya untuk menyamakan panel; keputusan `brand.liveQueue=false` tetap dipertahankan.
- State nested/flat dan cursor awal (`0` vs `-1`) berbeda; salah konversi bisa memutar ulang
  perintah lama atau menghilangkan field state baru pada ALKAFF.
- `postMessage` di theater hanya fallback lokal; jalur utama adalah bus kontrol lewat gateway.
- Panel robot/reward masih tampil di menu Flutter, tetapi belum menggerakkan engine 3D bersama.
- Build superapp `nuamlah` bisa terhambat perubahan pihak lain; edit sumber konsol tidak otomatis
  berarti build sukses.
- Perubahan `pubspec.lock` akibat resolver SDK lokal dibatalkan agar tidak menyentuh dependency
  di luar lingkup fitur ini.
- Perubahan label tidak mengganti `x_menu_code`/`x_code` template agar guard template dan
  metadata klien lama tetap kompatibel.

## 10. Checklist smoke test

Centang berikut hanya untuk item yang benar-benar teruji di workstation ini; item yang
membutuhkan Odoo/browser langsung sengaja dibiarkan kosong untuk operator.

- [ ] Buka **Scent Live Console** → dua target tampil, panel status tanpa iframe.
- [ ] `GET /scent/console/v1/targets` dengan `Host: namlah.lokal.or.id` → `lokal` + `alkaff`; host lain `404`.
- [ ] `capabilities` LOKAL: `nested`, cursor `0`, gift queue/live event aktif; ALKAFF: `flat`, cursor `-1`, empat flag `false`.
- [ ] Ganti target `LOKAL ↔ ALKAFF` tanpa reload: channel kembali `live`, status reset, capabilities dimuat ulang, URL theater ikut target.
- [ ] Ganti channel → status mengikuti channel theater yang sama pada target aktif.
- [ ] Theater LOKAL terbuka di `scent.lokal.or.id`; theater ALKAFF di `alkaff.lokal.or.id` (alias `alkaf.`) dengan judul/wordmark `ALKAFF`.
- [ ] Command `racks`, `bottle`, `previewBottle`, `cameraZoomIn` diterima kedua target lewat gateway.
- [ ] Keyword/chip menghasilkan 3 kandidat dari katalog target (ALK: 164 produk/41 tema).
- [ ] Tombol **Pilih 1/2/3** mengubah status menjadi `mixing`, lalu `quote-ready`.
- [ ] `quoteUrl` tampil; `/quote/<id>?brand=lokal` atau `?brand=alkaff` terbaca (atau fallback `local=1`), prefix `LOK-`/`ALK-`.
- [ ] **Salin keyword DM** menghasilkan `DM <CTA>`; tidak ada pengiriman otomatis.
- [ ] Tombol koin `1/2/5/10/20` dan variant `EDT/EDP/EXTRAIT` mengubah state.
- [ ] Auto/manual scene, Reset, Split, Hapus chat, dan preset (`clean-start`, dll.) bekerja.
- [ ] Batch beberapa command mengembalikan `results`; command gagal tidak menghentikan batch.
- [ ] Gift queue/live event pada ALKAFF menampilkan kartu abu-abu `supported:false`, bukan error merah.
- [ ] State ALKAFF memuat `mixFill`, `labelUser`, `bottleShape`, `layout`, `cameraZoom`, `auto`, `quality`, `webgl`, `giftQueue`.
- [ ] Tidak ada teks yang menyiratkan DM otomatis, pembayaran, harga tersembunyi, atau supplier.
- [ ] Tidak ada error baru di console browser.

## 11. Catatan operasional

- Bus kontrol berada di repo (`apps/lokal_scent_theater/server` untuk LOKAL, `deploy/serve.py`
  + `deploy/alkaff-web.service` untuk ALKAFF). File state ALKAFF tetap di luar git lewat
  `ALKAFF_CONTROL_STATE`.
- Gateway berada di `namlah_web` dengan prefix `/scent/console/v1/`; bukan route `/api/...`
  baru, sehingga tidak mengubah angka inventory route. Dua upstream dibedakan oleh
  `SCENT_CONSOLE_LOKAL_UPSTREAM` (8089) dan `SCENT_CONSOLE_ALKAFF_UPSTREAM` (8088).
- Backend reward/decision/QR dan addon `alkaff_custom_request` masih di luar repo; panel reward
  baru penuh setelah keduanya dipindah atau ditulis ulang dan perintahnya dikonsumsi engine 3D.
- Token admin review dibaca dari environment `NAMLAH_WEB_ADMIN_TOKEN`; rotasi token = tindakan operator.
- Menu ini sengaja berstatus simulasi manual: tidak ada integrasi TikTok/DM otomatis dan tidak
  ada endpoint pembayaran. Label launcher berubah, tetapi `x_menu_code=alkaff-live-console`
  dipertahankan di katalog template.
