# `Alkaff Live Console` — Arsitektur & Review

> Status: simulasi manual, dengan **engine teater 3D bersama** (satu build untuk LOKAL dan ALKAFF)
> Review terakhir: 2026-11-28
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
> README engine: [`../../apps/lokal_scent_theater/README.md`](../../apps/lokal_scent_theater/README.md)

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Alkaff Live Console` |
| Kategori | `Kurasi` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| File UI aktif | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` |
| Konsol web alternatif | `https://alkaf.lokal.or.id/console.html?brand=alkaff&channel=<channel>` |
| Theater | `https://alkaf.lokal.or.id/?brand=alkaff&controls=0&channel=<channel>` |
| Engine | `apps/lokal_scent_theater/dist` (Three.js), disajikan `deploy/serve.py` |
| Bus / API | `/alkaff/control`, `/alkaff/control/state`, `/alkaff/api/quote*` (bukan route Odoo; tidak ada di inventory) |
| Brand id | `alkaff` (`?brand=alkaff` **atau** hostname `alkaf.*`) |

Salinan lama di `namlah-work/` sudah dihapus 28 Nov 2026; sumber aktif ada di root.

## 2. Perilaku

Konsol **tidak memuat iframe/pratinjau**. Ia memakai `Dio` same-origin ke bus kontrol
lewat proxy `namlah_web`, lalu theater 3D di perangkat lain yang melakukan polling.

- **Happy path:** operator memilih channel → mengirim keyword/komentar → theater mencocokkan
  3 kandidat dari katalog Alkaff → operator menekan **Pilih 1/2/3** → adegan `mixing` →
  quotation dibuat → `quoteUrl` muncul di panel → operator menyalin keyword DM.
- **Auto/manual:** tombol **Auto sequence** menjalankan `boot → scan → mix → analyze → result`.
  Perintah manual (termasuk `chat`, `scene`, `gift`) menghentikan auto; **Reset** kembali ke
  `boot` dan menghapus state sesi.
- **Empty state:** sebelum state ada, panel memakai `boot` / `MENYIAPKAN` / `—`.
- **Error state:** kegagalan jaringan menampilkan `_error` merah; polling 1,5 detik tetap berjalan.
  `since=-1` mencegah replay perintah lama ke theater yang baru dibuka.
- **Batas kewenangan:** simulasi manual. Tidak ada API TikTok, tidak ada auto-DM, tidak ada
  klaim harga/supplier. Viewer yang memulai DM dengan keyword dari quotation.

## 3. Paritas fitur Lokal Scent di menu Alkaff

| Fitur di Lokal Scent | Implementasi di `Alkaff Live Console` | Kontrak |
| --- | --- | --- |
| Chat/keyword viewer | Input komentar + chip keyword Alkaff (`kopi`, `vanilla`, `marbella`, `office`, `attar`, `floral`, `gift`, `oud`) | `chat` / `keyword` |
| Rekomendasi 3 produk | Katalog Alkaff generated: 164 produk + 40 tema; matcher tema → alias → nama → fuzzy | sisi theater |
| Pilih `1/2/3` | Tombol **Pilih 1/2/3** saat status `waiting-choice` | `chat` dengan comment `1`, `2`, atau `3` |
| Mixing + quotation | `waiting-choice → mixing → quote-ready`; link `/quote/<id>?brand=alkaff` | state `quoteUrl` |
| Paket koin | Tombol `1/2/5/10/20 koin` | `gift` dengan payload `tier` |
| Variant quotation | Dropdown `EDT / EDP / EXTRAIT` | `variant` dengan `userId`, `variant` |
| Sutradara adegan | `boot`, `scan`, `mix`, `analyze`, `result`, Auto, Reset, Split, Hapus chat | `scene`, `play`, `reset`, `split`, `clearChat` |
| CTA DM | **Salin keyword DM**; teater menampilkan `DM <CTA>` | `DMCaptured` setelah viewer memulai DM |
| Tautan theater | Field URL dengan `?brand=alkaff&channel=...` | dibuka di perangkat/host lain |
| Quotation fallback | Jika API tidak tersedia, quote disimpan di `localStorage` dan dibaca via `?local=1` | `scent-quote:alkaff:<id>` |

## 4. Arsitektur (alur data)

```text
Konsol Sarang Semut (Flutter, /app → Alkaff Live Console)
  → Dio POST /alkaff/control (host namlah.lokal.or.id)
  → namlah_web → http://127.0.0.1:8088/alkaff/control (host-gated)
  → deploy/serve.py (deploy/alkaff-web.service; file state bersama + lock)
  → theater Three.js polling GET /alkaff/control?since=... (host alkaf.lokal.or.id)
  → theater POST /alkaff/control/state (state "flat")
  → konsol polling GET /alkaff/control/state setiap 1,5 detik
  → quotation: POST /alkaff/api/quote → GET /alkaff/api/quote/<id> (bukan route Odoo; tidak ada di inventory)
```

Atau memakai konsol web yang disajikan engine yang sama:

```text
https://alkaf.lokal.or.id/console.html?brand=alkaff&channel=live
  → /alkaff/control + /alkaff/control/state (brand dari query/hostname)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI konsol | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` | `Dio`, bukan `dart:html`/iframe |
| Proxy konsol | `namlah-odoo-addons/namlah_web/controllers/main.py` | host-gated; `namlah.lokal.or.id` saja |
| Bus + static host | `deploy/serve.py` via `deploy/alkaff-web.service` | port `8088`; melayani `apps/lokal_scent_theater/dist` |
| File state | `ALKAFF_CONTROL_STATE` | default `deploy/runtime/alkaff-control.json`; di service contoh `/path/to/odoo-data/alkaff-control.json` |
| Engine theater | `apps/lokal_scent_theater/` | `src/brand.js`, `src/world.js`, `src/bus.js`, `src/main.js` |
| Katalog Alkaff | `apps/lokal_scent_theater/data/alkaff/*.json` | generated oleh `tools/build_alkaff_catalog.py` |

## 5. Kontrak perintah

Body `POST /alkaff/control`:

```json
{
  "source": "namlah-alkaff-console",
  "channel": "live",
  "command": "chat",
  "payload": {"username": "viewer_demo", "comment": "2"}
}
```

Perintah yang dipakai alur 3D baru:

| Command | Payload | Efek |
| --- | --- | --- |
| `chat` | `{username, comment}` | keyword → rekomendasi; `1/2/3` → mixing; keyword DM → `dm-captured` |
| `keyword` | `{keyword}` | ganti keyword awal dan aktifkan auto |
| `scene` | `{scene}` | pindah ke `boot/scan/mix/analyze/result`, mode manual |
| `play` | `{keyword?}` | jalankan urutan otomatis dari `boot` |
| `reset` | `{}` | kembali ke `boot`, hapus sesi/quote |
| `split` | `{enabled}` | sisihkan 40% atas untuk kamera host |
| `clearChat` | `{}` | hapus chat di panel teater |
| `gift` | `{tier}` | efek koin `1/2/5/10/20` (atau `sparkle`, `mix`, `premium`) |
| `variant` | `{userId, variant}` | ubah varian sebelum quotation |

Perintah lama yang masih diterima bus dan disimpan di state: `presenter`, `speak`, `robot`,
`reward`, `rewardReplay`, `rewardClear`, `rewardRevoke`, `customDraft`. Perintah ini berasal
dari panel legacy di UI Flutter/decision engine; **engine 3D bersama belum mengonsumsinya**
sebagai aksi adegan. Jangan mengira panel robot/reward menggerakkan teater 3D tanpa implementasi
lanjutan.

State flat yang dipublikasikan theater: `scene`, `status`, `theme`, `cta`, `products`,
`quoteUrl`, `brand`, `split`, `updatedAt`. Status yang dipakai konsol: `idle`, `scan`,
`waiting-choice`, `mixing`, `quote-ready`, `dm-captured`, dan `koin-<n>`. Field legacy
`presenterMode`, `robotAction`, `speaking`, `reward*` tetap ada di default state untuk
kompatibilitas panel lama.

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
  `apps/lokal_scent_theater/tools/build_alkaff_catalog.py`. Hasil: 164 produk, 40 tema.
- Tidak ada data supplier, harga beli, atau kontak yang disalin. Harga quote bersifat referensi
  demo dan wajib diverifikasi sebelum transaksi.
- Quote ID Alkaff memakai prefix `ALK-`; root path `/quote/<id>?brand=alkaff`.
- Jika `/alkaff/api/quote` tidak tersedia, theater menyimpan quote ke `localStorage` dan
  halaman quotation membacanya dengan `?brand=alkaff&local=1`.
- Notes hanya gambaran keluarga wewangian. Tidak ada klaim tahan 24 jam, bebas alergi,
  afrodisiak, menghangatkan tubuh, halal, atau kesehatan tanpa bukti.
- Harga tidak disembunyikan di balik gift. DM selalu dimulai viewer; **tidak ada auto-DM**.

## 7. Prasyarat & konfigurasi

- `alkaff-web.service` aktif di port `8088` dengan
  `ALKAFF_WEB_WWW=.../apps/lokal_scent_theater/dist`.
- Modul `namlah_web` terpasang di DB `nml` dan meng-proxy `/alkaff/control*` hanya untuk host
  `namlah.lokal.or.id`.
- Channel konsol dan theater harus identik.
- Browser theater perlu satu kali interaksi jika autoplay audio diblokir.
- `ALKAFF_CONTROL_STATE` harus berada di path yang bisa ditulis service dan di luar git.
- Token review admin (`NAMLAH_WEB_ADMIN_TOKEN`) dibaca dari environment, bukan repo.

## 8. Status implementasi & bukti (2026-11-28)

| Item | Bukti |
| --- | --- |
| UI konsol + paritas fitur | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` |
| Engine satu build dua brand | `apps/lokal_scent_theater/src/brand.js`, `src/world.js`, `src/main.js` |
| Kontrak bus Alkaff | `deploy/serve.py`; `scripts/tests/test_alkaff_control_bus.py` → 6 test lulus |
| Katalog generated | `tools/build_alkaff_catalog.py`; `tests/alkaff-catalog.test.js` → 5 test lulus |
| Unit test JS | `npm test` → 30 test, 30 lulus, 0 gagal |
| Analisis Flutter | `flutter analyze` → No issues found |
| Test Flutter | `flutter test` → 14 test lulus |
| Build produksi | `npm run build` (Vite 8.4) → berhasil; chunk Three.js >500 kB (warning, bukan error) |
| Smoke browser | `npm run smoke` LOKAL (host Node) dan `BRAND=alkaff npm run smoke` pada host Node **serta** `deploy/serve.py` → WebGL aktif, konsol & quote HTTP 200 |
| Panel reward/decision | masih legacy; endpoint backend di luar repo, belum ter-porting ke 3D |

## 9. Risiko & keputusan owner

- Ini simulasi; jangan mengira ada integrasi TikTok atau auto-DM.
- Bus kontrol sengaja terbuka untuk simulasi. Sebelum produksi dengan data nyata, tambahkan
  autentikasi/otorisasi serta proteksi CSRF/CORS dan batasi akses.
- `postMessage` di theater hanya fallback lokal; jalur utama adalah bus kontrol.
- Panel robot/reward masih tampil di menu Flutter, tetapi belum menggerakkan engine 3D bersama.
- Build superapp `nuamlah` bisa terhambat perubahan pihak lain; edit sumber konsol tidak otomatis
  berarti build sukses.
- Perubahan `pubspec.lock` akibat resolver SDK lokal dibatalkan agar tidak menyentuh dependency
  di luar lingkup fitur ini.

## 10. Checklist smoke test

- [ ] Buka menu → panel status tampil tanpa iframe.
- [ ] Ganti channel → status mengikuti channel theater yang sama.
- [ ] Theater terbuka dengan `?brand=alkaff` dan judul/wordmark `ALKAFF`.
- [ ] Keyword/chip menghasilkan 3 kandidat dari katalog Alkaff.
- [ ] Tombol **Pilih 1/2/3** mengubah status menjadi `mixing`, lalu `quote-ready`.
- [ ] `quoteUrl` tampil dan halaman `/quote/<id>?brand=alkaff` terbaca (atau fallback `local=1`).
- [ ] **Salin keyword DM** menghasilkan `DM <CTA>`; tidak ada pengiriman otomatis.
- [ ] Tombol koin `1/2/5/10/20` dan variant `EDT/EDP/EXTRAIT` mengubah state.
- [ ] Auto/manual scene, Reset, Split, dan Hapus chat bekerja.
- [ ] Tidak ada teks yang menyiratkan DM otomatis, harga tersembunyi, atau supplier.
- [ ] Tidak ada error baru di console browser.

## 11. Catatan operasional

- Bus kontrol berada di repo (`deploy/serve.py`, unit `deploy/alkaff-web.service`). File state
  tetap di luar git lewat `ALKAFF_CONTROL_STATE`.
- Backend reward/decision/QR dan addon `alkaff_custom_request` masih di luar repo; panel reward
  baru penuh setelah keduanya dipindah atau ditulis ulang dan perintahnya dikonsumsi engine 3D.
- Token admin review dibaca dari environment `NAMLAH_WEB_ADMIN_TOKEN`; rotasi token = tindakan operator.
- Menu ini sengaja berstatus simulasi manual: tidak ada route Odoo baru dan tidak ada integrasi
  TikTok/DM otomatis.
