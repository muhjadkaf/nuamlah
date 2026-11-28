# `Alkaff Live Console` — Arsitektur & Review

> Status: simulasi manual
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Alkaff Live Console` |
| Kategori | `Kurasi` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| File UI aktif | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` |
| Salinan lama (**riwayat; sudah dihapus 28 Nov 2026**) | `namlah-work/apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` (dulu tidak dipakai build utama; sumber sekarang `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart`) |
| Theater | `https://alkaf.lokal.or.id/?controls=0&channel=<channel>` |

## 2. Perilaku

Konsol **tidak memuat iframe/pratinjau**. Ia memakai `Dio` same-origin ke bus
kontrol bersama, lalu theater di perangkat lain yang melakukan polling.

- **Happy path:** operator memilih channel → menekan tombol mode/perintah →
  `POST /alkaff/control` → theater menerima lewat `GET /alkaff/control?since=...`
  → theater mempublikasikan state ke `/alkaff/control/state` → panel membacanya
  setiap 1,5 detik.
- **Empty state:** sebelum state ada, panel memakai `boot` / `MENYIAPKAN` / `—`.
- **Error state:** kegagalan jaringan menampilkan `_error` merah; polling tetap
  berjalan. `since=-1` mencegah replay perintah lama ke theater yang baru dibuka.
- **Batas kewenangan:** simulasi manual. Tidak ada API TikTok, tidak ada auto-DM,
  tidak ada harga/supplier, CTA tetap dimulai dari penonton.

## 3. Arsitektur (alur data)

```text
Konsol (apps/namlah_app/.../alkaff_live_console_screen.dart di /app)
  → Dio POST /alkaff/control (host namlah.lokal.or.id)
  → namlah_web → http://127.0.0.1:8088/alkaff/control
  → deploy/serve.py pada alkaff-web.service (file state bersama, lock)
  → theater Flutter web polling GET /alkaff/control (host alkaff/alkaf)
  → theater POST /alkaff/control/state
  → konsol polling GET /alkaff/control/state
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI konsol | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` | `Dio`; bukan `dart:html`/iframe |
| Proxy konsol | `namlah-odoo-addons/namlah_web/controllers/main.py` | host-gated; hanya `namlah.lokal.or.id` |
| Bus kontrol | `deploy/serve.py` via `deploy/alkaff-web.service` | port `8088`; satu file state untuk console + theater |
| File state | `ALKAFF_CONTROL_STATE` | default `deploy/runtime/alkaff-control.json`; di service contoh `/path/to/odoo-data/alkaff-control.json` |
| Theater | `toko-alkaf/webapp/alkaff_scent_lab/lib/main.dart` | `_pollControl`, `_applyCommand`, `_postState` |
| Robot | `toko-alkaf/webapp/alkaff_scent_lab/lib/robot_presenter.dart` | presenter mesin, bukan manusia |

## 4. Kontrak perintah

Body `POST /alkaff/control`:

```json
{
  "source": "namlah-alkaff-console",
  "channel": "live",
  "command": "scene",
  "payload": {"scene": "analyze"}
}
```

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

## 5. Prasyarat & konfigurasi

- `alkaff-web.service` aktif di port `8088`; `namlah_web` terpasang di DB `nml`.
- Modul `alkaff_catalog` terpasang agar `/alkaff/api/*` tersedia di theater.
- Channel konsol dan theater harus identik.
- Browser theater perlu satu kali interaksi jika autoplay audio diblokir.
- Mode `host` mengandaikan mic host diambil dari OBS/TikTok Live Studio.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI konsol | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` |
| Klien | `Dio` ke `/alkaff/control` dan `/alkaff/control/state` |
| Route backend | `namlah_web` mem-proxy `/alkaff/control*` ke `alkaff-web.service` |
| Robot & lip-sync | `lib/robot_presenter.dart` + `_startSpeaking()` di `main.dart` |
| Smoke test | manual lewat channel uji (`uitest`) |
| Panel reward/decision | `alkaff_live_console_screen.dart` → `/alkaff/reward/decide` (**belum ter-porting**) |
| Draft Odoo | addon `alkaff_custom_request` **belum ada di repo** (dulu hanya di host lama) |
| QA reward CDP | 3002/3016/3010 ms, replay, revoke, tanpa error console |
| QA custom draft | opt-in, pagar klaim 422, approve/reject, kartu tanpa QR |

## 7. Risiko & keputusan owner

- Jangan mengira ini integrasi TikTok; teks simulasi sudah ada di UI.
- `postMessage` di theater hanya fallback lokal; jalur utama adalah bus kontrol.
- Perubahan build superapp `nuamlah` masih bisa terhambat oleh perubahan pihak lain
  di luar konsol ini; edit sumber konsol tidak otomatis berarti build sukses.

## 8. Checklist smoke test

- [ ] Buka menu → panel status tampil tanpa iframe.
- [ ] Ganti channel → status mengikuti channel theater yang sama.
- [ ] Mode `autopilot`: scene berganti dan robot bergerak sesuai script.
- [ ] Mode `robot`: tombol Bicara + dropdown gerak mengubah theater.
- [ ] Mode `host`: robot hilang, narasi berhenti, CG tetap jadi latar.
- [ ] Tidak ada teks yang menyiratkan DM otomatis atau harga/supplier.
- [ ] Panel reward: Analisis → keputusan `existing_product` atau `custom_draft`.
- [ ] Terapkan `existing_product`: botol tampil, QR hilang setelah ~3 detik.
- [ ] Terapkan `custom_draft`: kartu draft tampil tanpa QR/harga.
- [ ] Klaim `tahan 24 jam` ditolak 422.
- [ ] Token admin benar → draft bisa dimuat/disetujui; salah → 403.
- [ ] Tidak ada error baru di console browser.

## 9. Catatan Operasional

- Bus kontrol sekarang berada di repo (`deploy/serve.py`, unit
  `deploy/alkaff-web.service`). File state tetap di luar git lewat
  `ALKAFF_CONTROL_STATE`.
- Backend reward/decision/QR dan addon `alkaff_custom_request` masih di luar
  repo; panel reward baru penuh setelah keduanya dipindah atau ditulis ulang.
- Token admin review dibaca dari environment `NAMLAH_WEB_ADMIN_TOKEN`, bukan
  dari kode atau dokumentasi; rotasi token = tindakan operator.
- Menu ini sengaja berstatus simulasi manual: tidak ada route Odoo dan tidak ada
  integrasi TikTok/DM otomatis. Rujuk
  [`../alkaff-reward-qr-custom-draft.md`](../alkaff-reward-qr-custom-draft.md)
  untuk pagar klaim dan alur draft custom.
