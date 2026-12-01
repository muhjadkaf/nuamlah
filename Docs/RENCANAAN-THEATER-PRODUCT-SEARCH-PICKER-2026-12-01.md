# Rencana Implementasi — Theater Product Search Picker

- **Status:** Draft rencana implementasi
- **Tanggal:** 2026-12-01
- **Terkait:** [`ADR-004-theater-product-search-picker.md`](ADR-004-theater-product-search-picker.md), [`ADR-003-namlah-webapp-theater-editor-console.md`](ADR-003-namlah-webapp-theater-editor-console.md), [`SCENECONFIG-V1.md`](SCENECONFIG-V1.md)

## Ringkasan

Enhancement ini mengganti kebutuhan input manual ID produk untuk alur binding Theater Editor dengan **product search picker**. MVP saat ini tetap valid: operator masih bisa mengisi `Template ID` / `Product ID` secara manual. Enhancement menambah pencarian produk Odoo dari Flutter host menggunakan pola `search_read` yang sudah ada, lalu hasilnya dikirim ke web editor melalui kontrak postMessage.

## Baseline Saat Ini

| Area | Baseline | Referensi |
|------|----------|-----------|
| Web editor binding UI | Input manual `binding-template-id`, `binding-product-id`, key/label/scene/bottle/default | `apps/scent_theater_editor/index.html`, `apps/scent_theater_editor/src/editor.js` |
| Binding data | `config.bindings.productPresets[]` dengan `productTemplateId`, `productId`, `bottleId`, `scene`, `default` | `Docs/SCENECONFIG-V1.md` |
| Flutter host bridge | `TheaterEditorScreen` menangani `requestAssetUpload` dan `requestCreateCustomVariant` via postMessage | `apps/namlah_app/lib/screens/theater_editor_screen.dart` |
| Bridge types | `ScentmodEditorTypes`/`ScentmodEditorMessage` | `apps/namlah_app/lib/scent_console/editor_bridge.dart` |
| Pola search Odoo | `TheaterCatalogApi.fetchTheaterOdooProducts/fetchTheaterComponents` memakai `/web/dataset/call_kw/product.template/search_read` | `apps/namlah_app/lib/api_client.dart` |
| TODO existing | "Add product/binding editor UI (`bindings.productPresets`) with Odoo product picker" | `apps/scent_theater_editor/README.md` |

## Tujuan

- Operator dapat mencari produk Odoo dari panel Product Binding.
- Hasil pilihan mengisi binding secara benar dan tetap bisa diedit manual.
- Search dilakukan Flutter-side dengan session/auth existing.
- Kontrak bridge terdokumentasi dan versioned.

## Non-Goal (MVP Enhancement)

- Membuat endpoint Scentmod baru untuk product search jika `search_read` existing sudah cukup.
- Menghapus input manual ID.
- Membuat manajemen katalog produk penuh di editor.
- Auto-publish atau auto-edit live theater saat produk dipilih.
- Collaborative editing / caching lintas sesi kompleks.

## Desain Kontrak Bridge (Proposed)

Nama tipe final boleh disesuaikan saat implementasi, tetapi harus konsisten dengan pola existing.

### Editor -> Host

`type: "scentmod.editor.requestProductSearch"`

```json
{
  "type": "scentmod.editor.requestProductSearch",
  "version": 1,
  "requestId": "uuid",
  "payload": {
    "query": "amber",
    "brandProfile": "scent",
    "limit": 20,
    "offset": 0,
    "purpose": "binding",
    "includeVariants": false
  }
}
```

Catatan:
- `query` wajib string; host boleh menolak query terlalu pendek/kosong sesuai UX.
- `purpose` opsional untuk observasi/debug (`binding`, `custom-variant`, dst.).
- `includeVariants` opsional; default MVP dapat `false` (template-first) karena `productTemplateId` wajib.

### Host -> Editor

`type: "scentmod.editor.productSearchResults"`

```json
{
  "type": "scentmod.editor.productSearchResults",
  "version": 1,
  "requestId": "uuid",
  "payload": {
    "ok": true,
    "query": "amber",
    "items": [
      {
        "productTemplateId": 123,
        "productId": null,
        "name": "Scent Amber 50ml",
        "defaultCode": "SCENT-AMBER-50",
        "listPrice": 250000,
        "currency": "IDR",
        "categoryName": "Parfum & Cologne",
        "uomName": "Units",
        "image128": "base64-or-null"
      }
    ],
    "total": 1,
    "error": null
  }
}
```

Error non-fatal:

```json
{
  "type": "scentmod.editor.productSearchResults",
  "version": 1,
  "requestId": "uuid",
  "payload": {
    "ok": false,
    "query": "amber",
    "items": [],
    "error": "Gagal mencari produk"
  }
}
```

## Rencana Implementasi

### Fase 1 — Kontrak & Dokumentasi

1. Update `Docs/SCENECONFIG-V1.md` menambah pesan `requestProductSearch` dan `productSearchResults`.
2. Tambah konstanta tipe di `apps/namlah_app/lib/scent_console/editor_bridge.dart`.
3. Tambah tipe/handler di web editor (`apps/scent_theater_editor/src/editor.js` atau modul bridge kecil) untuk request/receive results.
4. Pastikan requestId dipakai untuk mencocokkan response dan mengabaikan response stale.

**Output:** kontrak bridge terdokumentasi dan compile-time constants tersedia.

### Fase 2 — Flutter Host Search

1. Tambah method search di `apps/namlah_app/lib/api_client.dart` (extension baru atau perluasan `TheaterCatalogApi`), contoh nama: `searchTheaterProductsForEditor`.
2. Gunakan pola existing `dio.post('/web/dataset/call_kw/product.template/search_read', ...)`.
3. Domain minimum yang disarankan:
   - `['sale_ok', '=', true]`
   - query text: `['name', 'ilike', query]` OR `['default_code', 'ilike', query]`
   - opsional filter brand/profile/category bila tersedia dan aman.
4. Field minimum: `id`, `name`, `default_code`, `list_price`, `categ_id`, `currency_id` (jika perlu), `uom_name`, `image_128`, `product_variant_ids`.
5. Batasi `limit` (default 20, max 50) dan sanitasi query.
6. Tangani bentuk respons Odoo (`result` list, error object) menjadi payload bridge normal.
7. Tambah handler di `TheaterEditorScreen._handleMessage` untuk `requestProductSearch`; balas dengan `productSearchResults`.

**Output:** Flutter host dapat mencari produk dan mengembalikan hasil terstruktur ke editor.

### Fase 3 — Web Editor Picker UI

1. Ubah panel Product Binding di `apps/scent_theater_editor/index.html`:
   - tambah input search dan tombol/cari otomatis (debounce).
   - tambah area hasil (list/card kecil) dengan nama, SKU, harga, kategori.
   - pertahankan input manual Template ID/Product ID.
2. Di `apps/scent_theater_editor/src/editor.js`:
   - simpan state `productSearchResults`, `searchLoading`, `searchError`.
   - kirim `requestProductSearch` dengan debounce (mis. 300ms).
   - render hasil; saat item dipilih, isi `bindingTemplateId`, `bindingProductId`, dan opsional `bindingLabel/key`.
   - tangani `productSearchResults` by `requestId`.
3. Pastikan selected product tidak otomatis menimpa field yang sudah sengaja diubah user tanpa konfirmasi UX sederhana (mis. hanya isi field kosong atau isi eksplisit saat klik hasil).
4. Tampilkan status loading/error/empty.

**Output:** operator bisa cari dan pilih produk dari editor.

### Fase 4 — Hardening & QA

1. **Debounce/stale response:** abaikan response lama saat query berubah.
2. **Origin/security:** tetap pakai origin trust model existing; jangan pakai `*`.
3. **Data normalization:** tangani `categ_id` tuple `[id, name]`, `currency_id` tuple, null image.
4. **Fallback:** jika search gagal, input manual tetap aktif.
5. **Performance:** limit hasil, jangan ambil field berat yang tidak perlu.
6. **Tests:**
   - Dart unit/widget test untuk mapping search response -> bridge payload (jika test infra tersedia).
   - JS unit test untuk normalisasi/pemilihan preset (jika runner ditambahkan); minimal test manual terstruktur.
   - Static checks existing repo (`dart analyze` untuk app terkait bila memungkinkan, lint/build editor).

## Perubahan File yang Diperkirakan

| File | Perubahan |
|------|-----------|
| `Docs/SCENECONFIG-V1.md` | Tambah kontrak postMessage search produk. |
| `Docs/ADR-004-theater-product-search-picker.md` | Status/implementation notes saat dikerjakan. |
| `apps/namlah_app/lib/scent_console/editor_bridge.dart` | Tambah konstanta message type. |
| `apps/namlah_app/lib/screens/theater_editor_screen.dart` | Handle `requestProductSearch`, kirim `productSearchResults`. |
| `apps/namlah_app/lib/api_client.dart` | Method search produk reuse `search_read`. |
| `apps/scent_theater_editor/src/editor.js` | State/UI logic search picker, request/response handling. |
| `apps/scent_theater_editor/index.html` | UI search input + results container. |
| `apps/scent_theater_editor/src/styles.css` | Styling hasil search/loading/error. |
| `apps/scent_theater_editor/README.md` | Update TODO/status fitur. |

## Acceptance Test Checklist

- [ ] Buka Theater Editor, panel Product Binding menampilkan search produk.
- [ ] Ketik query nama/SKU, hasil muncul dari Odoo.
- [ ] Klik hasil template mengisi `Template ID` dan label/nama yang relevan.
- [ ] Input manual ID masih bisa diedit dan disimpan.
- [ ] Query kosong/error jaringan menampilkan pesan non-fatal; draft tetap bisa diedit.
- [ ] Save draft memuat `bindings.productPresets[].productTemplateId` yang valid.
- [ ] Tidak ada request Odoo langsung dari web editor; request lewat Flutter host.
- [ ] Tidak ada regresi pada `requestAssetUpload` dan `requestCreateCustomVariant`.

## Risiko & Mitigasi

| Risiko | Mitigasi |
|--------|----------|
| Hasil search terlalu banyak/lambat | Limit default 20, debounce, field minimum, domain `sale_ok=true`. |
| Template vs variant membingungkan | UI beri label jelas; MVP prioritaskan template; `productId` opsional. |
| Response stale menimpa query baru | Pakai `requestId` + cek query aktif. |
| Perbedaan schema Odoo field theater | Mulai dari field standar `product.template`; field theater tambahan opsional. |
| Drift kontrak host/editor | Update `SCENECONFIG-V1.md`, constants bersama secara konseptual, test manual contract. |

## Enhancement Lanjutan (Bukan MVP)

1. **Picker untuk `variant-template-id` Custom Variant** - reuse komponen search yang sama.
2. **Variant-aware picker** - pilih `product.product` tertentu dan isi `productId` + `productTemplateId` secara akurat.
3. **Filter brand/profile/category** - batasi hasil sesuai profile Scent/Alkaff/Retro.
4. **Recent/favorite products** - percepat operator live.
5. **Endpoint Scentmod khusus** - jika perlu ACL/domain/business rule lebih ketat daripada `search_read` generik.
6. **Thumbnail preview besar & product detail drawer** - bantu validasi visual sebelum binding.