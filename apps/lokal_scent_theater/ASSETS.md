# Aset & inspirasi — LOKAL Scent Theater

Semua aset yang **dipakai aplikasi** sudah disimpan lokal di `public/assets/`, sehingga
tayangan LIVE di **https://scent.lokal.or.id/** tidak bergantung pada internet saat
berjalan. Tanggal akses sumber: **2026-11-28**. Unduh ulang dengan `npm run assets`.

## Aset yang dipakai

| Aset | File lokal | Sumber | Lisensi | Kegunaan di teater |
|---|---|---|---|---|
| HDRI `studio_small_09` (1k) | `public/assets/polyhaven/hdri/studio_small_09_1k.hdr` | [Poly Haven](https://polyhaven.com/a/studio_small_09) · [API](https://api.polyhaven.com/files/studio_small_09) | [CC0](https://polyhaven.com/license) | Refleksi kaca botol & logam (PMREM `scene.environment`) |
| Tekstur `concrete_floor_02` (1k: diffuse, rough, normal GL) | `public/assets/polyhaven/textures/concrete_floor_02_*.jpg` | [Poly Haven](https://polyhaven.com/a/concrete_floor_02) · [API](https://api.polyhaven.com/files/concrete_floor_02) | [CC0](https://polyhaven.com/license) | Lantai studio |
| Model `wine_bottles_01` (glTF 1k + tekstur) | `public/assets/polyhaven/models/wine_bottles_01/` | [Poly Haven](https://polyhaven.com/a/wine_bottles_01) · [API](https://api.polyhaven.com/files/wine_bottles_01) | [CC0](https://polyhaven.com/license) | Rak botol di kiri belakang |
| Model `industrial_microscope` (glTF 1k + tekstur) | `public/assets/polyhaven/models/industrial_microscope/` | [Poly Haven](https://polyhaven.com/a/industrial_microscope) · [API](https://api.polyhaven.com/files/industrial_microscope) | [CC0](https://polyhaven.com/license) | Meja QC sebelah kanan |
| Model `modular_industrial_pipes_01` (glTF 1k + tekstur) | `public/assets/polyhaven/models/modular_industrial_pipes_01/` | [Poly Haven](https://polyhaven.com/a/modular_industrial_pipes_01) · [API](https://api.polyhaven.com/files/modular_industrial_pipes_01) | [CC0](https://polyhaven.com/license) | Instalasi pipa pada dinding belakang |
| Font `Plus Jakarta Sans` (latin, WOFF2) | `public/assets/fonts/plus-jakarta-sans-latin.woff2` | [Google Fonts](https://fonts.google.com/specimen/Plus+Jakarta+Sans) | [SIL Open Font License 1.1](https://openfontlicense.org/) | Seluruh UI, plakat, label botol, monitor, panel quote |

Aset prosedural (dibuat dengan kode, bukan diunduh): botol kaca hero, cairan, podium,
cincin mixer, tetesan, partikel aroma, plakat, label botol, monitor chat, dan panel quote.
Semua dibuat di `src/world.js` memakai geometri/material Three.js dan kanvas 2D untuk teks.
Teks selalu menempel pada benda fisik — tidak ada teks mengambang di layar LIVE.

## Kit 3D / dependensi

| Paket | Versi | Lisensi | Sumber |
|---|---|---|---|
| `three` | `^0.187.0` | MIT | https://github.com/mrdoob/three.js |
| `vite` | `^8.4.0` | MIT | https://github.com/vitejs/vite |
| `puppeteer-core` (dev, smoke test) | terpasang lokal | Apache-2.0 | https://github.com/puppeteer/puppeteer |
| `qrcode-generator` (vendored, `public/vendor/`) | `1.4.4` | MIT | https://github.com/kazuhikoarase/qrcode-generator |

## Inspirasi (dilihat, tidak disalin sebagai aset)

| Referensi | Yang dijadikan inspirasi | Catatan lisensi |
|---|---|---|
| [Luxury Perfume Product Showcase — Blendkit](https://blendkit.com/asset-gallery-detail/d3230b05-ab7f-4205-a028-c42f6849625c) | Podium silindris, cahaya studio dramatis, latar merah gelap → diadaptasi jadi podium kuningan + key light hangat | Hanya referensi visual; tidak diunduh |
| [Oriental perfume bottle — Polyzon / Sketchfab](https://polyzon.org/en/model/sketchfab/sf-3c659d071d7e4bb39e3a745eaf3bc98f) | Bentuk botol parfum klasik sebagai acuan botol prosedural | CC0, tetapi **tidak diunduh**; botol dibuat ulang dengan kode |
| [Kenney Factory Kit](https://kenney.nl/assets/factory-kit) | Ide perlengkapan bengkel/industri untuk area QC | CC0; tidak dipakai langsung — teater memakai model Poly Haven |
| [Dokumentasi LIVE TikTok Alkaff](../../toko-alkaf/docs/DOKUMENTASI-LIVE-TIKTOK-ALKAFF.md) | Alur komentar → rekomendasi → pilih `1/2/3` → mixing → quotation, state machine, TTL, dan pagar platform | Dokumentasi internal repo |
| [Katalog parfum Alkaff (CSV)](../../toko-alkaf/data/katalog-alkaff-odoo/katalog_parfum_alkaff_odoo.csv) | Nama parfum lokal, keluarga aroma, notes, dan varian untuk `data/products.json` | Data internal; hanya field aman yang disalin |

Katalog aset CC0 lain yang sempat ditinjau tapi tidak dipakai: [Poly Haven Models API](https://api.polyhaven.com/assets?t=models)
(`spray_paint_bottles`, `bleach_bottle`, `plastic_bottle_gallon`, `hanging_industrial_lamp`).

## Catatan penggunaan

- Poly Haven CC0 dan font OFL mengizinkan penggunaan komersial tanpa atribusi; kredit di sini
  diberikan sebagai praktik baik, bukan kewajiban.
- Jangan menaruh aset berlisensi "free"/"personal use" dari marketplace ke dalam proyek ini
  tanpa mengecek ketentuan komersialnya.
- Bila mengganti aset, perbarui tabel di atas **dan** `tools/fetch_assets.py` agar unduhan
  ulang tetap reproducible.
