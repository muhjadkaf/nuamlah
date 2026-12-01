# Rencana Master Theater Scent (Sarang Semut / Namlah)

Dokumen ini merangkum **kondisi saat ini**, **rencana awal**, dan **rencana target** untuk Live Console / Scent Theater agar akurat secara stok Odoo, visual 3D, alur mixing parfum, dan pembuatan produk custom.

> Prinsip utama: **yang tampil di teater harus merepresentasikan realita produk/stok Odoo** (botol, tutup, parfum/isi, stiker, harga, ketersediaan). Editor hanya mengatur konfigurasi yang valid atau menghasilkan produk custom baru yang tercatat.

## 1. Status Saat Ini (berdasarkan kode)

| Area | Status saat ini | Referensi kode | Gap terhadap target |
|---|---|---|---|
| Integrasi app | Live Console ada di `apps/namlah_app` (Sarang Semut), route Beranda "Live Console"; pakai `ApiClient extends NamlahApi` (`namlah_shared`). | `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart`, `apps/namlah_app/lib/api_client.dart` | Sudah satu paket. Perlu pemodelan data stok/botol/tutup/parfum yang lebih eksplisit. |
| Produk Odoo real | Live Console fetch `product.template` parfum (`sale_ok`, kategori parfum/cologne), kirim command `product` ke theater + quote/QR. | `apps/namlah_app/lib/api_client.dart` (`TheaterCatalogApi.fetchTheaterOdooProducts`), `alkaff_live_console_screen.dart` | Belum memodelkan botol fisik, tutup, stok botol/tutup/parfum cair, varian 3D sebagai entitas stok terpisah. |
| Native 3D web | Flutter web Native 3D memakai Three.js/WebGL `world.js` via iframe/platform view + overlay Flutter premium. | `apps/namlah_app/lib/widgets/scent_theater_native_web.dart`, `apps/lokal_scent_theater/src/world.js` | Visual 3D kuat di web, tapi belum "renderer native mandiri" lintas platform; kontrol scene/editor teater belum lengkap. |
| Native 3D non-web | Fallback Canvas prosedural. | `apps/namlah_app/lib/widgets/scent_theater_native_io.dart` | Belum paritas GLTF/PBR/postprocessing/physics/animasi skenario. |
| Katalog botol theater | 10 base fisik asli (`REAL_BOTTLE_BASES`), 50 model shape (`BOTTLE_MODELS`), cap types/finishes, dye presets, aroma presets. | `apps/lokal_scent_theater/src/bottle-shapes.js` | Model adalah katalog digital; belum terikat stok Odoo real-time per botol/tutup. |
| Snapshot botol Odoo | Ada `odoo-bottle-catalog.js` hasil generate untuk 50 shape (`product.template/product.product`, BTL-001..050). | `apps/lokal_scent_theater/src/odoo-bottle-catalog.js`, `tools/build_bottle_odoo.mjs` | Perlu sinkronisasi live stok/harga/gambar/aktif, dan relasi ke tutup/stiker/isi parfum. |
| Proses parfum | Ada SOP 6 tahap: FORMULA, DOSING, BLENDING, MACERATE, FILTER, QC; `buildFormula`, batch id, sheet/timbangan. | `apps/lokal_scent_theater/src/perfume-process.js`, `world.js` | Belum animasi fisik menuang cairan parfum ke botol, mixing/shake cairan multi-bahan, pemasangan tutup, stiker, rak->meja. |
| Editor botol console web | Editor console web sederhana: base, finish, capFinish, dye, fill, nama/deskripsi/notes/ukuran/harga/SKU, Quote/QR, kirim ke LIVE. | `apps/lokal_scent_theater/src/console-bottle-editor.js` | Belum edit tutup satu-per-satu sebagai entitas, stiker, background teater, rak/banner, animasi skenario. |
| Editor botol Flutter native | Sudah ada model/finish/cap/capType/capOpen/dye/custom hex/fill/material/rotasi/visibility/export-import JSON; payload `bottle` + `BOTTLE_CONFIG_JSON` di description. | `apps/namlah_app/lib/widgets/scent_bottle_editor_native.dart` | Preview masih Canvas; belum pilih dari stok Odoo real; belum stiker, background teater, rak, animasi skenario, custom product creation otomatis. |
| Penjualan | Quote/QR lokal/gateway, QR Namlah opsional; produk Odoo bisa dikirim ke theater. | `scent_console/api.dart`, `alkaff_live_console_screen.dart` | Belum flow "produk custom jadi" otomatis menjadi `product.template/product.product` atau quotation/order line dengan BOM/komponen. |

## 2. Rencana Awal vs Rencana Target

| Topik | Rencana awal/eksisting | Rencana target baru |
|---|---|---|
| Sumber produk | Produk parfum Odoo ditampilkan di theater. | Semua komponen yang tampil (botol, tutup, parfum cair, stiker, packaging) punya realita Odoo/stok; theater hanya menampilkan yang tersedia atau menandai "habis/preorder" dengan jelas. |
| Botol 3D | Katalog shape digital statis. | Varian 3D botol terikat ke produk/varian Odoo, punya harga, stok, dimensi, aset 3D/foto, kompatibilitas tutup. |
| Tutup | Cap finish/type sebagai properti botol. | Tutup adalah komponen stok sendiri (atau variant) dengan animasi pasang/lepas yang sesuai tipe fisik. |
| Isi parfum | Dye warna preset. | Parfum cair adalah produk/stok Odoo dengan `liquid_color`, `aroma_notes`, `volume_ml`, `stock`. Animasi menuang/mixing sesuai warna dan komposisi real. |
| Mixing | Stage proses SOP teks/visual. | Mixing multi-bahan: pilih parfum A/B/C, takar, tuang, aduk/kocok, warna campuran dihitung, riwayat batch tercatat. |
| Produk jadi | Quote/QR dari payload. | Setelah selesai, sistem membuat **Custom Parfum Product/Quotation** otomatis: nama pemesan sebagai merek/label, deskripsi botol+tutup+mixing+volume+harga, stok komponen berkurang/direncanakan. |
| Editor | Edit bentuk/warna/material dasar. | Editor satu-per-satu: botol, tutup, stiker (posisi/ukuran/rotasi/gambar), background/banner/rak/lighting; semua perubahan bisa disimpan sebagai preset scene atau custom product draft. |
| Animasi | Gift/racks/process sederhana. | Skenario animasi terarah: ambil dari rak, ke meja, buka tutup, tuang, mix, tutup, tempel stiker, QC, showcase, packing, handoff QR. |

## 3. Tujuan Produk

1. **Akurat stok**: botol/tutup/parfum yang ditampilkan = data Odoo yang valid.
2. **Visual meyakinkan**: 3D theater menampilkan model, warna cairan, tutup, stiker, dan animasi proses secara realistis dan menarik.
3. **Custom parfum end-to-end**: pemilihan komponen + mixing + produk jadi + merek pemesan + harga + QR/order.
4. **Editor profesional**: operator bisa mengatur komponen dan scene tanpa merusak integritas stok.
5. **Satu paket Sarang Semut**: webapp/APK sama, mekanisme `namlah_shared`/Odoo sama.

## 4. Arsitektur Target

```mermaid
flowchart LR
  Odoo[Odoo Product/Stock/BOM/Quotation] -->|namlah_shared / Dio session| ApiClient[ApiClient extends NamlahApi]
  ApiClient --> LiveConsole[AlkaffLiveConsoleScreen]
  LiveConsole --> Editor[Editor Botol/Tutup/Stiker/Scene]
  LiveConsole --> Theater[Native 3D Theater]
  Editor --> Draft[Custom Parfum Draft]
  Draft -->|create quote/order/product| Odoo
  Theater -->|command bus| World[Three.js world.js / future native renderer]
  World --> Assets[GLB textures HDR labels animations]
  Odoo --> AssetsMeta[asset URLs, SKU, stock, price, color, compatibility]
```

### Komponen

- **Odoo**: sumber kebenaran produk, stok, harga, gambar, atribut, BOM, quotation/order.
- **namlah_shared/ApiClient**: akses Odoo/API gateway dengan session yang sama.
- **Live Console**: orkestrasi mode LIVE, produk real, editor, command ke theater.
- **Theater Renderer**: web saat ini Three.js `world.js`; target jangka menengah port/hybrid native untuk mobile.
- **Asset Pipeline**: GLB/texture/stiker/banner/HDR/animasi, versioned, cache-busted.

## 5. Model Data yang Disarankan

### 5.1 Prinsip Odoo

Jangan menambah banyak field custom jika bisa dihindari. Gunakan kombinasi:
- `product.template` / `product.product` untuk komponen dan produk jadi.
- `product.attribute/value` untuk varian yang wajar.
- `product.category` / `product.tag` untuk klasifikasi.
- `description_sale` / `description` / `internal reference` untuk payload ringkas.
- `ir.attachment` / image fields untuk gambar/stiker/asset preview.
- `mrp.bom` (jika modul tersedia) atau quotation/order lines untuk komposisi custom.
- Metadata 3D/scene dalam JSON ringkas di description/payload atau model addon ringan terpisah bila benar-benar perlu.

### 5.2 Entitas Komponen

| Entitas | Sumber Odoo | Field minimum | Field 3D/payload |
|---|---|---|---|
| Botol | `product.template` kategori `Bottle` | SKU, nama, harga, stok, aktif, image, volume ml, dimensi | `baseId/silhouette/finish/glbUrl/labelZone/capCompatibility` |
| Tutup | `product.template` kategori `Cap` | SKU, nama, harga, stok, aktif, image, tipe | `capType/capFinish/fitDiameter/animationProfile/glbUrl` |
| Parfum Cair | `product.template` kategori `Perfume Liquid` | SKU, nama, harga/ml atau harga/unit, stok, aktif, image | `liquidColorHex/opacity/viscosity/aromaNotes/topHeartBase` |
| Stiker/Label | `product.template` atau attachment asset | SKU/nama, harga, stok, image PNG/SVG | `widthMm/heightMm/printArea/anchor/uvPreset` |
| Packaging opsional | `product.template` | SKU, stok, harga | `boxGlbUrl/insertType` |

### 5.3 Produk Custom Jadi

Produk custom jadi dibuat saat mixing selesai dan user konfirmasi:

- **Nama produk**: `Custom Parfum - {Nama Pemesan}` atau merek pilihan pemesan.
- **Brand/Label**: `brand_name = nama pemesan` (default) atau input merek.
- **SKU**: `CSTM-{YYYYMMDD}-{channel}-{seq}`.
- **Harga**: `botol + tutup + total parfum ml + stiker + packaging + jasa mixing/margin`.
- **Deskripsi**: ringkas manusia + blok JSON `CUSTOM_PERFUME_JSON:{...}`.
- **Komposisi**: daftar komponen, qty, warna cairan, rasio mixing, batch id, waktu.
- **Traceability**: `source=live_console`, channel, operator, customer name, quote/order id.

Contoh payload ringkas:

```json
{
  "type": "custom_perfume",
  "customerBrand": "Nadia",
  "bottle": {"odooId": 370, "sku": "BTL-001", "baseId": "diamond"},
  "cap": {"odooId": 501, "sku": "CAP-SCREW-BLK", "type": "screw"},
  "mix": [
    {"odooId": 18024, "sku": "A8321200002167", "name": "Aoera Prestige", "ml": 15, "color": "#C8792E"},
    {"odooId": 18030, "sku": "X...", "name": "Vanilla Base", "ml": 15, "color": "#D8A848"}
  ],
  "resultColor": "#CF8A3B",
  "volumeMl": 30,
  "sticker": {"assetId": "sticker-01", "text": "Nadia", "scale": 1.0},
  "batchId": "LOK-...",
  "price": 185000
}
```

## 6. Alur Bisnis Custom Parfum

### 6.1 Alur Utama

1. **Pilih botol** dari stok Odoo yang tersedia.
2. **Pilih tutup** yang kompatibel dengan botol.
3. **Pilih parfum cair** satu atau lebih (mix).
4. **Atur takaran** (ml/tetes/persen) dengan validasi volume botol.
5. **Preview 3D**: warna cairan, level isi, stiker, tutup.
6. **Animasi proses**: ambil botol, buka tutup, tuang bahan, aduk/kocok, diam/macerate opsional, pasang tutup, tempel stiker, QC, showcase.
7. **Konfirmasi**: nama pemesan/merek, harga, catatan.
8. **Buat produk jadi**: simpan draft -> buat quotation/order line atau product custom; generate QR.
9. **Kurangi/Reservasi stok**: komponen dipotong atau diresepkan sesuai kebijakan.

### 6.2 Aturan Validasi

- Tidak boleh menampilkan botol/tutup/parfum `qty_available <= 0` sebagai "siap pakai" tanpa label jelas.
- Tutup harus kompatibel dengan neck/fit botol.
- Total campuran tidak boleh melebihi volume botol.
- Warna hasil mixing dihitung dari rasio volume; simpan juga warna asli tiap bahan.
- Harga final harus bisa diaudit: komponen + margin + jasa.
- Produk custom jadi harus punya jejak ke komponen Odoo.

## 7. Rencana Animasi Skenario

| ID | Skenario | Trigger | Detail visual | Data yang dibutuhkan | Output |
|---|---|---|---|---|---|
| A1 | Ambil botol dari rak | pilih botol / scan / command | kamera rack -> botol highlight -> tangan/arm pickup -> pindah ke meja hero | posisi rak, slot, SKU botol, stok | `scene=bottle_pick` |
| A2 | Buka tutup | sebelum isi/mixing | animasi sesuai `capType` (screw/crown/cork/pump/dropper/magnetic/ball/flip) | capType, capFinish, kompatibilitas | `capOpen=1` |
| A3 | Tuang parfum | dosing/pour | nozzle/beaker/menuang cairan; warna sesuai bahan; level naik | liquidColor, ml, fillRatio | `fillRatio`, `pourEvent` |
| A4 | Mixing multi-bahan | tambah bahan ke-2+ | layer cairan/spiral blend; warna transisi ke hasil campuran | mix ratio, warna bahan | `mixState` |
| A5 | Kocok/shake | setelah blending | botol tertutup/tanpa tutup sesuai SOP; cairan berpusar, gelembung halus | viskositas, shake intensity | `shake` |
| A6 | Pasang tutup | setelah isi | animasi kebalikan cap open; bunyi klik/magnet opsional | capType | `capOpen=0` |
| A7 | Tempel stiker | setelah produk jadi | stiker melayang, align ke label zone, press animation | stiker PNG/SVG, posisi/scale/rotasi | `stickerApplied` |
| A8 | QC & showcase | final | putar botol, highlight label, kartu produk, QR | product card, QR, harga | `scene=result` |
| A9 | Kembali ke rak / packing | selesai | botol dipindah ke rak showcase atau box | slot tujuan, packaging | `scene=racks/pack` |

### Storyboard Default (Custom Parfum)

1. `rack_idle` - rak menampilkan botol stok nyata.
2. `pick_bottle` - botol terpilih bergerak ke meja.
3. `open_cap` - tutup dibuka.
4. `pour_1..n` - bahan parfum dituangkan satu per satu.
5. `mix_blend` - aduk/kocok, warna menyatu.
6. `close_cap` - tutup dipasang.
7. `apply_sticker` - stiker nama pemesan ditempel.
8. `qc_showcase` - glow, rotasi, QR, harga.
9. `handoff` - siap order/screenshot.

## 8. Rencana Editor

### 8.1 Editor Botol

- Pilih botol dari stok Odoo (bukan hanya shape statis).
- Tampilkan stok, harga, SKU, dimensi, kompatibilitas tutup.
- Edit: finish/variant/material jika varian diizinkan; atau pilih varian produk yang sudah ada.
- Preview 3D real-time.

### 8.2 Editor Tutup

- Pilih tutup kompatibel.
- Edit tipe/finish/animasi open-close.
- Simpan sebagai komponen produk, bukan sekadar string.

### 8.3 Editor Isi Parfum / Mixing

- Daftar parfum cair dari Odoo (stok, warna, aroma notes, harga/ml).
- Mixer: add/remove bahan, ml, persen, urutan tuang.
- Kalkulasi warna hasil, total ml, estimasi harga, sisa volume.
- Simpan resep mixing ke draft/custom product.

### 8.4 Editor Stiker

- Upload/pilih stiker dari asset library.
- Atur posisi X/Y/Z, skala, rotasi, opacity, wrap/uv preset.
- Teks dinamis: nama pemesan, nama parfum, volume, batch.
- Preview tempel di botol 3D.

### 8.5 Editor Scene Teater

- Background/HDR/color/gradient.
- Banner/image/video panel (dengan guard performa).
- Rak: posisi, rotasi, skala, jumlah slot, isi produk.
- Meja/podium/camera preset.
- Lighting preset: studio, warm, neon, dramatic.
- Simpan preset scene per channel/campaign.

## 9. Kontrak Command/Event (Target)

Perluas command bus theater:

| Command | Payload inti | Fungsi |
|---|---|---|
| `product` | produk Odoo + bottle/cap/mix/sticker | tampilkan produk aktif |
| `pickBottle` | `odooId, slot, sku` | animasi ambil dari rak |
| `setCap` | `capOdooId, capType, capFinish` | ganti tutup kompatibel |
| `openCap` / `closeCap` | `duration, style` | animasi tutup |
| `pour` | `liquidOdooId, color, ml, fillRatio` | tuang parfum |
| `mix` | `ingredients[], resultColor, ratio` | mixing bahan |
| `shake` | `intensity, duration` | kocok |
| `applySticker` | `assetUrl/text, transform` | tempel stiker |
| `setSceneProp` | `propId, transform, visible` | geser rak/banner/prop |
| `setBackground` | `hdr/url/color/preset` | ubah latar |
| `createCustomProduct` | draft payload | buat produk jadi/quote/order |

## 10. Roadmap Implementasi

### Fase 0 - Audit & Normalisasi Data (1-2 minggu)
- Inventaris field Odoo yang sudah ada untuk botol/tutup/parfum.
- Tetapkan kategori/tag/SKU convention.
- Tentukan tempat simpan metadata 3D (`description JSON`, attachment, atau addon kecil).
- Output: dokumen mapping data + sample 10 botol, 5 tutup, 10 parfum cair.

### Fase 1 - Stok Real & Kompatibilitas (2-3 minggu)
- API fetch botol/tutup/parfum cair dari Odoo dengan stok/harga/aktif.
- Filter theater hanya stok valid.
- Validasi kompatibilitas tutup-botol.
- Output: panel Live Console menampilkan stok real komponen.

### Fase 2 - Editor Komponen Lengkap (2-4 minggu)
- Editor botol/tutup/isi parfum/stiker satu-per-satu.
- Draft custom parfum di local state + export/import JSON.
- Preview 3D diperbaiki (web embed Three.js atau renderer yang sama).
- Output: draft custom parfum lengkap.

### Fase 3 - Animasi Proses Mixing (3-5 minggu)
- Implement A1-A8 di `world.js`.
- Command bus pour/mix/shake/cap/sticker.
- Warna cairan hasil mixing dan level isi real-time.
- Output: demo end-to-end custom parfum.

### Fase 4 - Produk Jadi Otomatis (2-3 minggu)
- Generate quotation/order line atau product custom dari draft.
- Nama merek pemesan, deskripsi komposisi, QR.
- Kebijakan stok: reserve/deduct.
- Output: custom product tercatat di Odoo.

### Fase 5 - Scene Editor & Produksi (2-4 minggu)
- Editor background/banner/rak/camera preset.
- Simpan preset scene.
- Optimasi performa OBS/mobile.
- Output: operator bisa setup teater tanpa coding.

## 11. KPI / Acceptance Criteria

- [ ] Botol yang tampil di theater hanya botol aktif dan punya status stok jelas.
- [ ] Tutup yang dipasang kompatibel dengan botol terpilih.
- [ ] Warna cairan di 3D sesuai `liquidColorHex` produk parfum.
- [ ] Mixing 2+ bahan menghasilkan warna/rasio yang terlihat dan tercatat.
- [ ] Setelah selesai, terbentuk draft/quotation/product custom dengan nama pemesan.
- [ ] QR mengarah ke order/quote valid.
- [ ] Editor bisa ubah botol, tutup, stiker, dan scene prop satu-per-satu.
- [ ] Semua alur utama berjalan di app Sarang Semut yang sama (webapp/APK) dengan mekanisme Odoo shared.

## 12. Risiko & Mitigasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Metadata 3D tidak muat di field Odoo standar | Data botol/tutup/stiker tidak konsisten | Simpan JSON ringkas di description/payload; addon kecil hanya jika perlu. |
| Stok Odoo tidak real-time | Theater menampilkan barang habis | Cache pendek + validasi ulang saat konfirmasi order; label stok jelas. |
| Render 3D berat di mobile | FPS turun saat LIVE | Quality preset, fallback Canvas/hybrid, asset GLB low-poly, texture atlas. |
| Kompatibilitas tutup-botol salah | Animasi tidak masuk akal | Tabel kompatibilitas SKU/atribut; validasi sebelum apply. |
| Produk custom membanjiri katalog | Data Odoo kotor | Simpan sebagai quotation/draft dulu; publish product hanya saat confirm. |
| Harga campuran sulit diaudit | Sengketa harga | Simpan breakdown harga komponen + margin + timestamp. |

## 13. Langkah Teknis Berikutnya (disarankan)

1. **Buat mapping Odoo nyata** untuk kategori Botol/Tutup/Parfum Cair/Stiker di DB `namlah`.
2. **Tambah endpoint/fungsi `namlah_shared`**: `fetchTheaterComponents({type, inStockOnly})`.
3. **Definisikan schema `CUSTOM_PERFUME_JSON`** dan validator.
4. **Implement command bus baru** di `world.js` dan controller Flutter.
5. **Buat prototype animasi A1-A4** (pick, open cap, pour, mix) dengan 1 botol + 1 tutup + 2 parfum.

---

*Dokumen ini adalah rencana kerja. Setiap fase harus diverifikasi dengan analyze/test/build/smoke dan bukti visual sebelum statusnya dinaikkan menjadi "selesai".*

## 14. Status Implementasi (dikerjakan bertahap)

> Update: 2026-12-01 (sesi implementasi kode, iterasi 3). Status ini jujur: "fondasi terpasang" bukan berarti seluruh fase produksi selesai.

| Fase/Item | Status | Bukti / catatan |
|---|---|---|
| Fase 0 Audit data Odoo | **Sebagian (fondasi kode)** | Kontrak kategori komponen ditetapkan di `ApiClient.fetchTheaterComponents` (Bottle/Cap/Perfume Liquid/Sticker/Packaging). Mapping Odoo DB nyata masih butuh akses/verifikasi data di DB `namlah`. |
| Fase 1 Stok real & kompatibilitas | **Sebagian** | `fetchTheaterComponents` + `qty_available/virtual_available` ditarik; Live Console panel Custom Parfum memuat komponen dan menampilkan stok. Validasi kompatibilitas tutup-botol: `_isCapCompatible` cek metadata JSON (`compatibleBases/capCompatibility/fitDiameter/neck`), blokir cap tidak kompatibel, beri warning jika metadata belum ada. **Butuh data compatibility nyata di Odoo untuk verifikasi end-to-end.** |
| Fase 2 Editor komponen lengkap | **Sebagian** | Editor botol Flutter simpan config ke payload (`BOTTLE_CONFIG_JSON`). Panel Custom Parfum: pilih botol/tutup/liquid Odoo, draft mix, nama pemesan/merek. **Iterasi 2**: stiker text/scale/x/y/rotasi -> `applySticker`; scene prop rack scale/x/y + background preset. **Iterasi 3**: stiker URL aset + preview `Image.network`, scene prop id (racks/banner/table/camera) + visible + x/y/z/scale, background preset tambahan. Masih perlu: UV mapping 3D presisi, upload file aset ke storage/Odoo, drag-drop banner/prop 3D. |
| Fase 3 Animasi proses mixing | **Sebagian (command bus + GLTF swap + animasi scripted)** | Command bus lengkap. `world.js`: `GLTFLoader` + `AnimationMixer` (auto-play GLB clips), `loadBottleAsset/setBottleAsset` (cache/fallback), scripted `rack-to-table` pada `pickBottle`, scripted sticker reveal pada `applySticker`, background image URL, banner plane. Sample editable GLB: `apps/lokal_scent_theater/public/assets/3d/sample-bottle.glb` (`/assets/3d/sample-bottle.glb`). Masih perlu aset GLB produksi + animasi clip fisik rak->meja/tuang/stiker UV presisi. |
| Fase 4 Produk jadi otomatis | **Sebagian** | `buildCustomPerfumeDraft` membuat draft + `CUSTOM_PERFUME_JSON`. UI eksplisit: **Simpan Draft** (lokal), **Buat Quotation+QR** (gateway quote), **Buat Draft Sale Order Odoo** (`sale.order/create` via `/web/dataset/call_kw`, tanpa deduct stok; error ditampilkan jelas bila butuh login/izin). Belum: create `product.template`, BOM, stock reserve/deduct, konfirmasi kebijakan bisnis. |
| Fase 5 Scene editor & produksi | **Fondasi** | Command `setSceneProp`/`setBackground` ada di bus; UI editor scene lengkap belum. |
| Native 3D non-web | **Belum** | Flutter web pakai Three.js WebGL sama. Non-web masih Canvas fallback. Port `three_js`/renderer native lintas platform butuh keputusan scope/platform. |

### Verifikasi sesi ini

```text
iterasi 1: dart analyze => 0 error, 13 info; flutter test scent_theater_native_test.dart => +1 All tests passed; commit a6f691b
iterasi 2: dart analyze => 0 error, 14 info; flutter test scent_theater_native_test.dart => +1 All tests passed; commit cd196b4
iterasi 3: dart analyze (api_client, screen, bottle editor, theater io/web, contracts, test) => 0 error, 20 info; flutter test scent_theater_native_test.dart custom_perfume_draft_test.dart => 00:04 +2 All tests passed!
iterasi 4 (Odoo real, web-first): 
  - NamlahOdoo service stopped->install -u namlah_theater --stop-after-init EXIT=0; service restarted Running.
  - DB namlah verified: module namlah_theater installed 20.0.1.0.0; categories Theater/Bottle/Cap/Perfume Liquid/Sticker/Packaging/Custom Parfum (418-424); 50 BTL templates; theater fields present.
  - Seeded idempotent: 8 CAP products (compatibleBases/capType/capFinish, stock 25, is_storable), 3 Sticker products (stock 100), 50 BTL updated (price by size, theater_compat_json, is_storable, 10 first bottles stock 10).
  - XML-RPC verify: Bottle by_id 50, Cap by_id 8, Sticker by_id 3, liquid_parfum 249.
  - App fix: fetchTheaterComponents order by list_price asc,id asc (qty_available not stored in Odoo 20); domain includes theater fields; compat reads theater_compat_json.
  - UI: 3D asset URL / banner URL / background URL editable + apply commands; compat validation uses Odoo theater_compat_json/baseId/compatibleCaps.
  - dart analyze targeted => 0 error, 17 info; flutter test 2 tests => All tests passed.
```

### Blocker / butuh keputusan atau akses

1. **Data Odoo nyata**: kategori/produk untuk Bottle, Cap, Perfume Liquid, Sticker, Packaging; field kompatibilitas; stok; harga; aset gambar/GLB. Tanpa ini, komponen real-time tidak bisa diverifikasi end-to-end.
2. **Kebijakan produk custom di Odoo**: buat sebagai quotation saja, order line, atau `product.template` baru? apakah stok komponen di-reserve/deduct? perlu modul/BOM?
3. **Aset 3D**: GLB botol/tutup/stiker/scene props, HDR, animasi rak->meja/tuang/stiker. Saat ini geometri prosedural/Three.js existing.
4. **Target platform native 3D**: web-first diterima atau port Android/iOS/desktop penuh.
5. **Gateway backend**: command baru (`pickBottle/openCap/closeCap/pour/mix/applySticker/setSceneProp/setBackground/createCustomProduct`) perlu diterima gateway `/scent/console/v1/control`; saat ini ditambahkan di kontrak client + web theater.
