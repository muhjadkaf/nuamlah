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
| Salinan lama | `namlah-work/apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` (tidak dipakai build utama) |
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
Konsol (apps/namlah_app/.../alkaff_live_console_screen.dart)
  → Dio POST /alkaff/control
  → /home/mintbag/namlah-web/serve.py (file state bersama, lock)
  → theater Flutter web polling GET /alkaff/control
  → theater POST /alkaff/control/state
  → konsol polling GET /alkaff/control/state
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI konsol | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` | `Dio`; bukan `dart:html`/iframe |
| Bus kontrol | `/home/mintbag/namlah-web/serve.py` | dipakai bersama oleh `alkaff-web.service` dan `namlah-web.service` |
| File state | `/home/mintbag/namlah-web/state/alkaff-control.json` | `channels.<channel>.head/commands/state` |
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
`presenter`, `speak`, `robot`.

State yang dipublikasikan theater: `scene`, `status`, `theme`, `cta`, `products`,
`split`, `chat`, `presenterMode`, `robotAction`, `speaking`.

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

## 5. Prasyarat & konfigurasi

- `alkaff-web.service` dan `namlah-web.service` aktif dan memakai `serve.py` yang sama.
- Channel konsol dan theater harus identik.
- Browser theater perlu satu kali interaksi jika autoplay audio diblokir.
- Mode `host` mengandaikan mic host diambil dari OBS/TikTok Live Studio.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI konsol | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` |
| Klien | `Dio` ke `/alkaff/control` dan `/alkaff/control/state` |
| Route backend | tidak ada route Odoo; endpoint disediakan `serve.py` |
| Robot & lip-sync | `lib/robot_presenter.dart` + `_startSpeaking()` di `main.dart` |
| Smoke test | manual lewat channel uji (`uitest`) |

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
- [ ] Tidak ada error baru di console browser.
