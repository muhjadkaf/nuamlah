# `Live Console` — Arsitektur & Review

> Status: simulasi manual, dua tema (`ALKAFF`, `SCENT`)
> Review terakhir: 2026-11-28
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Live Console` |
| Kategori | `Kurasi` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| File UI aktif | `apps/namlah_app/lib/screens/live_console_screen.dart` |
| Salinan lama | `namlah-work/apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` (tidak dipakai build utama) |
| Tema ALKAFF | `https://alkaf.lokal.or.id/?brand=alkaff&controls=0&channel=<channel>` · bus `/alkaff/control` |
| Tema SCENT | `https://scent.lokal.or.id/?brand=lokal&controls=0&channel=<channel>` · bus `/scent/control` → `/control` di port `8089` |

## 2. Perilaku

Konsol **tidak memuat iframe/pratinjau**. Ia memakai `Dio` same-origin ke bus
kontrol tema, lalu theater di perangkat lain yang melakukan polling. Pemilih tema
di bagian atas layar mengganti URL theater, prefix bus, keyword, dan sumber perintah.

- **Happy path:** operator memilih tema + channel → menekan tombol mode/perintah →
  `POST /alkaff/control` atau `/scent/control` → theater menerima lewat `GET` pada
  prefix yang sama → theater mempublikasikan state ke `<prefix>/state` → panel membacanya
  setiap 1,5 detik.
- **Empty state:** sebelum state ada, panel memakai `boot` / `MENYIAPKAN` / `—`.
- **Error state:** kegagalan jaringan menampilkan `_error` merah; polling tetap
  berjalan. `since=-1` mencegah replay perintah lama ke theater yang baru dibuka.
- **Batas kewenangan:** simulasi manual. Tidak ada API TikTok, tidak ada auto-DM,
  tidak ada harga/supplier, CTA tetap dimulai dari penonton.

## 3. Arsitektur (alur data)

```text
Konsol (apps/namlah_app/.../live_console_screen.dart)
  → tema ALKAFF: Dio POST /alkaff/control
      → /home/mintbag/namlah-web/serve.py (file state bersama, lock)
      → theater ALKAFF polling GET /alkaff/control
  → tema SCENT: Dio POST /scent/control
      → proxy same-origin (/home/mintbag/namlah-web/serve.py atau namlah_web)
      → node server/index.js di 127.0.0.1:8089, /control
      → theater scent.lokal.or.id polling GET /control
  → theater mempublikasikan state ke <prefix>/state
  → konsol polling GET <prefix>/state
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI konsol | `apps/namlah_app/lib/screens/live_console_screen.dart` | `Dio`; bukan `dart:html`/iframe; pemilih tema |
| Bus ALKAFF | `/home/mintbag/namlah-web/serve.py` (live), `deploy/serve.py` (kanonik untuk `alkaff-web.service`) | dipakai bersama oleh konsol dan theater |
| Bus SCENT | `apps/lokal_scent_theater/server/index.js` | `/control`, state in-memory per channel |
| Proxy SCENT | `namlah_web/controllers/main.py`, `/home/mintbag/namlah-web/serve.py`, `deploy/serve.py` (salinan kanonik) | `/scent/control` → `/control` di port `8089` |
| Theater ALKAFF | `toko-alkaf/webapp/alkaff_scent_lab/lib/main.dart` | `_pollControl`, `_applyCommand`, `_postState` |
| Theater SCENT | `apps/lokal_scent_theater/` | engine Three.js yang sama, brand `lokal` |

## 4. Kontrak perintah

Body `POST /alkaff/control` (tema ALKAFF) atau `POST /scent/control` (tema SCENT):

```json
{
  "source": "namlah-alkaff-console",
  "channel": "live",
  "command": "scene",
  "payload": {"scene": "analyze"}
}
```

`source` untuk tema SCENT adalah `lokal-live-console`. State tema ALKAFF
membungkus field di `state`; state tema SCENT dikembalikan langsung di top-level.

Perintah: `keyword`, `scene`, `play`, `reset`, `split`, `chat`, `clearChat`,
`presenter`, `speak`, `robot`, `reward`, `rewardReplay`, `rewardClear`,
`rewardRevoke`, `customDraft`.

State yang dipublikasikan theater: `scene`, `status`, `theme`, `cta`, `products`,
`split`, `chat`, `presenterMode`, `robotAction`, `speaking`, `rewardId`,
`rewardTier`, `rewardDelivery`, `rewardPoints`, `rewardName`, `rewardRecipe`,
`rewardStatus`, `rewardDecision`, `draftRef`, `draftNoticeVisible`, `qrVisible`,
`qrWindowMs`, `qrCodeMasked`, `qrStartedAt`, `qrEndedAt`, `bottleType`,
`bottlePhoto`, `bottleName`.

### Mode presenter

| Mode | Perilaku |
| --- | --- |
| `host` | CG pabrik tetap jadi latar; narasi dan robot dimatikan. Audio host dari mic/OBS. |
| `robot` | Operator mengirim `speak` dan `robot` untuk bicara/gerak. |
| `autopilot` | Robot mengikuti script lima adegan otomatis (default). |

Contoh mode robot:

```json
{"command":"presenter","payload":{"mode":"robot"}}
{"command":"speak","payload":{"text":"Selamat datang di Alkaff Scent Lab"}}
{"command":"robot","payload":{"action":"qc"}}
```

Aksi robot: `idle`, `scan`, `mix`, `qc`, `pour`, `point`. Teks `speak` memakai
Web Speech `id-ID` bila tersedia; rahang tetap digerakkan dari perkiraan suku kata
sebagai fallback. Tidak ada subtitle di layar.

### Panel reward → produk / draft custom (legacy — butuh backend)

> **Catatan status:** panel ini masih ada di build Flutter `app.lokal.or.id`,
> tetapi `POST /alkaff/reward/decide` belum terverifikasi di host publik dan
> backend/addon `alkaff_custom_request` belum masuk repo. Anggap **legacy**,
> bukan alur produksi yang berfungsi; lihat §10.

Panel ini memakai `POST /alkaff/reward/decide` (bukan API TikTok). Operator
mengisi alias, keyword/tema, poin 1 atau 5, format (`rollon`/`spray`/`usap`),
intent (`auto`/`existing`/`custom`), notes aman, dan checkbox opt-in nama.
Tombol **Analisis** memanggil decision engine; **Terapkan** mengirim perintah
`reward` (`existing_product`) atau `customDraft` (`custom_draft`) ke bus.

- `existing_product`: produk harus ada di allowlist dengan URL terverifikasi;
  QR `/a/<token>` muncul ≈3 detik, token opaque TTL 24 jam, replay maks 2.
- `custom_draft`: kartu “permintaan dicatat” tanpa QR/harga/janji produk jadi.
  Nama penonton dipakai sebagai label hanya dengan opt-in + approval admin.
- Klaim terlarang ditolak 422; lihat
  [`../alkaff-reward-qr-custom-draft.md`](../alkaff-reward-qr-custom-draft.md).
- Tombol **Ulangi QR**, **Hapus**, **Cabut** memakai `rewardId` dari state.
- Sinkron Odoo opsional via JSON-RPC `auth="user"`; gagal bila belum ada sesi
  login. Draft lokal tetap tersimpan.
- Review admin memakai token dari `NAMLAH_WEB_ADMIN_TOKEN` (environment, bukan
  repo). Tanpa token → 503; token salah → 403. Kontrak lengkap ada di dokumen
  reward di atas.

## 5. Prasyarat & konfigurasi

- `alkaff-web.service` dan `namlah-web.service` aktif dan memakai `serve.py` yang sama.
- Channel konsol dan theater harus identik.
- Browser theater perlu satu kali interaksi jika autoplay audio diblokir.
- Mode `host` mengandaikan mic host diambil dari OBS/TikTok Live Studio.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI konsol | `apps/namlah_app/lib/screens/live_console_screen.dart` |
| Klien | `Dio` ke `/alkaff/control*` atau `/scent/control*` sesuai tema |
| Route backend | `namlah_web` mem-proxy `/scent/control*` ke port `8089`; bus ALKAFF tetap di `serve.py` (live) / `deploy/serve.py` (kanonik) |
| Robot & lip-sync | `lib/robot_presenter.dart` + `_startSpeaking()` di `main.dart` |
| Smoke test | manual lewat channel uji (`uitest`) |
| Panel reward/decision | **Legacy/perlu backend**: UI ada di `live_console_screen.dart` → `/alkaff/reward/decide`, tetapi endpoint belum terverifikasi dan backend belum di repo; tema SCENT memakai alur resep pada service theater (lihat `apps/lokal_scent_theater/README.md`) |
| Draft Odoo | addon `alkaff_custom_request` **belum ada di repo** (klaim terpasang di `nml` tidak berlaku untuk deployment ini); lihat §10 |
| QA reward CDP | Hasil lama/host lama (3002/3016/3010 ms, replay, revoke), bukan verifikasi build saat ini |
| QA custom draft | Hasil lama/host lama (opt-in, pagar klaim 422, approve/reject, kartu tanpa QR), bukan verifikasi build saat ini |

## 7. Risiko & keputusan owner

- Jangan mengira ini integrasi TikTok; teks simulasi sudah ada di UI.
- `postMessage` di theater hanya fallback lokal; jalur utama adalah bus kontrol.
- Perubahan build superapp `nuamlah` masih bisa terhambat oleh perubahan pihak lain
  di luar konsol ini; edit sumber konsol tidak otomatis berarti build sukses.

## 8. Checklist smoke test

> Item reward di bawah bersifat **legacy/perlu backend**; hanya bisa diuji setelah
> backend `/alkaff/reward/*` dan addon `alkaff_custom_request` tersedia di repo.

- [ ] Buka menu → panel status tampil tanpa iframe.
- [ ] Ganti channel → status mengikuti channel theater yang sama.
- [ ] Mode `autopilot`: scene berganti dan robot bergerak sesuai script.
- [ ] Mode `robot`: tombol Bicara + dropdown gerak mengubah theater.
- [ ] Mode `host`: robot hilang, narasi berhenti, CG tetap jadi latar.
- [ ] Tidak ada teks yang menyiratkan DM otomatis atau harga/supplier.
- [ ] (legacy) Panel reward: Analisis → keputusan `existing_product` atau `custom_draft`.
- [ ] (legacy) Terapkan `existing_product`: botol tampil, QR hilang setelah ~3 detik.
- [ ] (legacy) Terapkan `custom_draft`: kartu draft tampil tanpa QR/harga.
- [ ] (legacy) Klaim `tahan 24 jam` ditolak 422.
- [ ] (legacy) Token admin benar → draft bisa dimuat/disetujui; salah → 403.
- [ ] Tidak ada error baru di console browser.


## 10. Panel reward/decision (legacy, tetap dipertahankan di working tree)

Bagian ini dipertahankan dari versi `main`. Backend reward/decision dan addon
`alkaff_custom_request` belum masuk ke repo ini, endpoint `/alkaff/reward/decide`
belum diverifikasi di host publik, dan engine 3D bersama belum mengonsumsi
perintah `reward*`/`customDraft` sebagai aksi adegan. Panel Flutter masih tampil
di build `app.lokal.or.id`, tetapi kontrak di bawah ini **legacy/perlu backend**,
bukan bukti alur berfungsi.

### Panel reward → produk / draft custom

Panel ini memakai `POST /alkaff/reward/decide` (bukan API TikTok). Operator
mengisi alias, keyword/tema, poin 1 atau 5, format (`rollon`/`spray`/`usap`),
intent (`auto`/`existing`/`custom`), notes aman, dan checkbox opt-in nama.
Tombol **Analisis** memanggil decision engine; **Terapkan** mengirim perintah
`reward` (`existing_product`) atau `customDraft` (`custom_draft`) ke bus.

- `existing_product`: produk harus ada di allowlist dengan URL terverifikasi;
  QR `/a/<token>` muncul ≈3 detik, token opaque TTL 24 jam, replay maks 2.
- `custom_draft`: kartu “permintaan dicatat” tanpa QR/harga/janji produk jadi.
  Nama penonton dipakai sebagai label hanya dengan opt-in + approval admin.
- Klaim terlarang ditolak 422; lihat
  [`../alkaff-reward-qr-custom-draft.md`](../alkaff-reward-qr-custom-draft.md).
- Tombol **Ulangi QR**, **Hapus**, **Cabut** memakai `rewardId` dari state.
- Sinkron Odoo opsional via JSON-RPC `auth="user"`; gagal bila belum ada sesi
  login. Draft lokal tetap tersimpan.
- Review admin memakai token dari `NAMLAH_WEB_ADMIN_TOKEN` (environment, bukan
  repo). Tanpa token → 503; token salah → 403. Kontrak lengkap ada di dokumen
  reward di atas.
