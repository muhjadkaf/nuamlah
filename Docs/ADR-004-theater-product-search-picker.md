# ADR-004 — Product Search Picker untuk Theater Editor Binding

- **Status:** Proposed (diajukan 2026-12-01; menunggu ratifikasi implementasi)
- **Tanggal:** 2026-12-01
- **Pengusul:** Tim Namlah / permintaan enhancement theater editor
- **Terhubung dengan:** [`ADR-003-namlah-webapp-theater-editor-console.md`](ADR-003-namlah-webapp-theater-editor-console.md), [`PERENCANAAN-NAMLAH-WEBAPP-THEATER-EDITOR-2026-12-01.md`](PERENCANAAN-NAMLAH-WEBAPP-THEATER-EDITOR-2026-12-01.md), [`SCENECONFIG-V1.md`](SCENECONFIG-V1.md), [`RENCANAAN-THEATER-PRODUCT-SEARCH-PICKER-2026-12-01.md`](RENCANAAN-THEATER-PRODUCT-SEARCH-PICKER-2026-12-01.md)

## Konteks

Theater Editor (`apps/scent_theater_editor`, Three.js) sudah memiliki UI Product Binding yang menyimpan preset ke `config.bindings.productPresets` (lihat `SCENECONFIG-V1.md`). Saat ini binding dipilih dengan **input manual** `Template ID` dan `Product ID` numerik (`index.html`: `binding-template-id`, `binding-product-id`; `src/editor.js`: `addOrUpdateBinding()`).

Kondisi MVP ini berfungsi untuk validasi kontrak, tetapi rawan salah pakai ID, lambat untuk operator, dan tidak memberi konteks produk (nama, SKU, kategori, harga, gambar). Editor juga sudah memiliki TODO di `apps/scent_theater_editor/README.md`: "Add product/binding editor UI (`bindings.productPresets`) with Odoo product picker."

Di sisi Flutter host (`apps/namlah_app`), sudah ada pola `search_read` Odoo untuk produk theater melalui `ApiClient` extension `TheaterCatalogApi` (`fetchTheaterOdooProducts`, `fetchTheaterComponents`) yang memanggil `/web/dataset/call_kw/product.template/search_read` dengan session Dio yang sama. Flutter host juga sudah menjadi bridge postMessage untuk upload aset dan pembuatan custom variant (`TheaterEditorScreen`, `ScentmodEditorTypes`, `ScentmodEditorMessage`).

## Keputusan

1. **MVP tetap mendukung input manual product/template ID.** Input numerik tidak dihapus agar alur darurat/debug tetap tersedia dan kompatibilitas draft lama terjaga.

2. **Enhancement utama: Product Search Picker untuk binding theater.** Picker menyediakan pencarian produk Odoo dan mengisi `productTemplateId`/`productId` serta metadata tampilan (nama, SKU/default_code, kategori, harga, gambar kecil bila tersedia) ke form binding.

3. **Pencarian produk dilakukan Flutter-side dengan pola `search_read`/API yang sudah ada.** Flutter host (`apps/namlah_app`) memakai session Dio terautentikasi yang sudah ada (`ApiClient`/pola `TheaterCatalogApi`) untuk query Odoo. Editor web tidak memanggil Odoo langsung; ini menjaga auth/session tetap di host dan menghindari duplikasi kredensial/CORS.

4. **Integrasi editor web <-> Flutter host lewat kontrak postMessage versioned.** Tambahkan tipe pesan bridge untuk permintaan/hasil pencarian produk, mengikuti pola existing `requestAssetUpload -> assetUploaded` dan `requestCreateCustomVariant -> customVariantCreated`. Kontrak didokumentasikan di `SCENECONFIG-V1.md` dan diimplementasikan di `ScentmodEditorTypes` + handler `TheaterEditorScreen`.

5. **Sumber data utama tetap produk Odoo (`product.template`/`product.product`).** `bindings.productPresets[].productTemplateId` tetap wajib sesuai SCENECONFIG-V1. Picker boleh menampilkan `product.product` untuk kenyamanan, tetapi harus mengembalikan `productTemplateId` yang valid; `productId` opsional.

6. **Scope MVP picker: binding preset produk.** Tahap awal menargetkan `bindings.productPresets` di `apps/scent_theater_editor`. Penggunaan ulang untuk field `variant-template-id` atau konteks lain adalah follow-up, bukan blocker MVP enhancement ini.

7. **UX aman dan tidak mengganggu live.** Picker hanya memengaruhi draft/config binding di editor; tidak mempublish dan tidak mengubah live theater. Error pencarian ditampilkan non-fatal dan input manual tetap bisa dipakai.

## Alternatif yang Dipertimbangkan

| Alternatif | Alasan tidak dipilih untuk enhancement ini |
|------------|--------------------------------------------|
| Editor web memanggil Odoo `search_read` langsung | Butuh auth/session/CORS handling terpisah di app editor; duplikasi pola API dan risiko keamanan/session lebih tinggi. |
| Hanya memperbaiki input manual (autocomplete lokal) | Tidak menyelesaikan masalah discovery produk Odoo; data tetap stale/tidak kontekstual. |
| Picker Flutter-native overlay penuh di TheaterEditorScreen, tanpa bridge search ke editor | Memisahkan UX dari form binding web editor; butuh sinkronisasi state tambahan dan alur pengguna membingungkan. Bisa dipertimbangkan sebagai fallback, bukan jalur utama. |
| Membuat endpoint backend khusus Scentmod untuk semua search produk | Bisa berguna nanti, tetapi MVP enhancement cukup memakai pola `search_read` yang sudah ada; endpoint khusus menambah scope backend sebelum kebutuhan terbukti. |

## Konsekuensi

### Positif

- Operator dapat mencari produk berdasarkan nama/SKU/kategori tanpa hafal ID.
- Mengurangi salah binding akibat salah ketik ID.
- Reuse pola `search_read` dan session Dio yang sudah ada, minim perubahan auth.
- Kontrak bridge tetap versioned dan konsisten dengan pola upload/variant.
- Draft lama dengan ID manual tetap valid.

### Negatif / Biaya

- Menambah tipe postMessage baru; Flutter host dan web editor harus dirilis selaras.
- Perlu penanganan debounce, loading, empty state, dan error state di UI editor.
- Search via `search_read` dapat berat jika query terlalu luas; perlu limit/domain default.
- Perlu normalisasi field produk (template vs variant, categ_id tuple, image) agar UI stabil.

## Rencana Implementasi

Ringkasan fase ada di bawah; detail eksekusi ada di [`RENCANAAN-THEATER-PRODUCT-SEARCH-PICKER-2026-12-01.md`](RENCANAAN-THEATER-PRODUCT-SEARCH-PICKER-2026-12-01.md).

1. **Kontrak bridge**: tambah `requestProductSearch`/`productSearchResults` (nama final saat implementasi) di `SCENECONFIG-V1.md`, `editor_bridge.dart`, dan handler web editor.
2. **Flutter search service**: tambah method search produk di `ApiClient`/extension yang reuse pola `search_read`, dengan domain aman, limit, dan field minimum.
3. **Web editor picker UI**: tambah input search + daftar hasil + pilih produk di panel Product Binding; isi `Template ID`/`Product ID`/label secara otomatis, manual input tetap tersedia.
4. **Hardening**: debounce, loading/error states, no-result state, guard origin postMessage, test contract normalization.
5. **Dokumentasi**: update README scent_theater_editor, SCENECONFIG-V1, dan catatan ADR-003 bila perlu.

## Acceptance Criteria

- User dapat mencari produk Odoo dari panel Product Binding tanpa memasukkan ID manual.
- Memilih hasil search mengisi `productTemplateId` dengan benar; `productId` opsional terisi bila hasil variant dipilih.
- Input manual ID tetap bisa dipakai.
- Pencarian gagal/non-fatal menampilkan error yang bisa dipahami dan tidak merusak draft.
- Draft/config yang dihasilkan tetap lolos normalisasi/validasi SceneConfig v1.
- Tidak ada panggilan Odoo langsung dari web editor; Flutter host yang melakukan search.

## Status Implementasi

- 2026-12-01: ADR dibuat sebagai **Proposed**. Belum ada implementasi. Baseline saat ini: binding menggunakan manual Template ID/Product ID.