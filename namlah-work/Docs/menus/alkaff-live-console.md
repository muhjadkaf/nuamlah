# `Alkaff Live Console` — Arsitektur & Review

> Status: Statis/simulasi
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
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` |
| Layar turunan | tidak ada; menampilkan iframe theater Alkaff + panel kontrol manual |

## 2. Perilaku semestinya

- **Happy path:** Pengguna (web) membuka menu → iframe `https://alkaff.lokal.or.id/?controls=0` tampil → panel menerima state dari theater lewat `postMessage` (`scene`, `status`, `theme`, `cta`, `products`, `split`) → operator mengirim perintah simulasi (`chat`, keyword cepat, kontrol scene) → state di panel berubah sesuai balasan theater.
- **Empty state:** Belum ada state theater → nilai default `boot` / `MENYIAPKAN` / `—` dipakai (`alkaff_live_console_screen.dart:36-42`).
- **Error state:** Pesan dari origin lain atau `source` bukan `alkaff-app` diabaikan (`alkaff_live_console_screen.dart:69-85`); ada teks `_error` merah bila diterima (`alkaff_live_console_screen.dart:373-376`). Tidak ada penanganan jaringan/Odoo karena memang tidak memakai API.
- **Batas kewenangan:** Ini konsol simulasi manual. Tidak terhubung ke API TikTok, tidak mengirim DM otomatis, dan tidak menampilkan harga/supplier (`alkaff_live_console_screen.dart:367-371`). CTA tetap dimulai dari penonton.

## 3. Arsitektur (alur data)

```text
UI widget (AlkaffLiveConsoleScreen, dart:html + dart:ui_web)
  → html.IFrameElement(src: theaterUrl)
  → window.addEventListener('message')  ← postMessage dari origin alkaff.lokal.or.id
  → setState() → panel status/scene/chat lokal
  → _send(command, payload) → frame.contentWindow.postMessage(..., theaterOrigin)

TIDAK ADA: ApiClient.<method> → /api/... → controller Odoo → model Odoo
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart:1-4,14-25,44-59,69-118,367-371` | memakai `dart:html` & `dart:ui_web` (web-only) |
| Klien | tidak ada | tidak ada import `ApiClient` di file ini |
| Route | tidak ada | 0 route; tidak ada entri di `scripts/api_route_inventory.json` |
| Controller | tidak ada | tidak memakai Odoo |
| Model | hanya state lokal (`_ChatLine`, field status) | tidak ada model Odoo |
| Eksternal | iframe `https://alkaff.lokal.or.id` via `postMessage` | origin diverifikasi; bukan TikTok API, bukan DM |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `window.addEventListener('message')` | event dari `alkaff.lokal.or.id`, `source='alkaff-app'` | state panel diperbarui | event diabaikan bila origin/source salah atau JSON invalid |
| `postMessage('chat', payload)` | `username`, `comment` (lokal) | chat muncul di panel; perintah diteruskan ke iframe | tidak ada balasan bila iframe belum siap |
| `postMessage(<command>, payload)` | perintah kontrol scene | iframe mengirim state balasan | diabaikan bila theater tidak merespons |

> Username/komentar adalah contoh simulasi (`viewer_demo`, teks di UI); jangan mengirim data pelanggan nyata ke theater.

## 5. Prasyarat & konfigurasi

- Seed/data minimum: tidak ada seed Odoo; cukup akses browser/web ke origin theater.
- Parameter `ir.config_parameter`: tidak ada.
- Layanan eksternal: halaman Alkaff Scent Theater di origin tetap; perlu izin iframe/`postMessage`. Karena memakai `dart:html`, layar ini hanya cocok untuk target web (mobile native perlu fallback atau pengecualian build).

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart:10-13,22-25,69-105,107-118,367-371` |
| Klien | tidak ada (0 method ApiClient) |
| Route backend | tidak ada (0 route) |
| Commit terakhir terkait | tidak tersedia (workspace bukan git repo) |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: Tidak ada dokumentasi sebelumnya untuk menu ini (`../MENU-MATRIX.md:51,74`); doc ini adalah yang pertama.
- Gap platform: File mengimpor `dart:html` dan `dart:ui_web` secara langsung (`alkaff_live_console_screen.dart:2-4`). Perlu keputusan apakah menu tersedia hanya di web atau dibuatkan fallback native.
- Risiko: `postMessage` hanya aman bila pemeriksaan `event.origin` dan `source` tetap dipertahankan (`alkaff_live_console_screen.dart:71,85`); jangan melonggarkan tanpa review.
- Risiko: Operator dapat mengira ini integrasi TikTok live; teks simulasi sudah ada di UI (`alkaff_live_console_screen.dart:367-371`) tetapi perlu disosialisasikan.
- Perlu keputusan owner: Apakah simulasi ini akan dipromosikan menjadi integrasi nyata (dengan kontrak & API terpisah), atau dibiarkan sebagai konsol demo web-only.

## 8. Checklist smoke test

- [ ] Buka menu di web sebagai `semua` role → iframe & panel kontrol tampil tanpa error.
- [ ] Empty state tampil dengan nilai default sebelum state theater diterima.
- [ ] Aksi utama berhasil: kirim komentar simulasi → chat lokal muncul & theater merespons.
- [ ] Pesan dari origin jahat / `source` berbeda diabaikan (panel tidak berubah).
- [ ] Tidak ada teks yang menyiratkan DM otomatis atau harga/supplier.
- [ ] Tidak ada error baru di console browser.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md) — status `Statis/simulasi` & catatan 0 doc sebelumnya.
- [`../VERSIONS.md`](../VERSIONS.md) — bila perlu mengetahui versi build; angka tidak disalin ke doc ini.
- `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart` — satu-satunya sumber kontrak simulasi ini.
