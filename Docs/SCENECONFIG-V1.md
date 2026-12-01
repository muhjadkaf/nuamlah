# SceneConfig v1 — Kontrak Awal Scentmod / Theater Editor

- **Status:** Draft teknis awal
- **Tanggal:** 2026-12-01
- **Terkait:** `ADR-003-namlah-webapp-theater-editor-console.md`, `PERENCANAAN-NAMLAH-WEBAPP-THEATER-EDITOR-2026-12-01.md`

## Tujuan

Kontrak bersama antara:
- **Theater Editor** (app terpisah, Three.js) — authoring draft/publish
- **Namlah Webapp** (`apps/namlah_app`) — host/orchestrator, auth, konteks brand/profile
- **Scentmod** (Odoo addon) — simpan config, aset, binding, publish, ACL, pembuatan variant
- **Theater Renderer** (`apps/lokal_scent_theater` / renderer kompatibel) — consume config published

## Prinsip

- **Produk Odoo sumber utama**. Binding preset mengacu ke `product.template`/`product.product`.
- **Scent = fondasi**; brand lain adalah **profile** (`alkaff`, `retro`, dst.) dengan config theater dan product template sendiri.
- **Custom perfume = variant** dari product template brand/profile.
- **Publish ketat**: hanya Administrator `namlah@lokal.or.id`.
- **Tanpa migrasi legacy**; data baru, stress test & hardening sebelum live.

## Shape Config (Draft)

```json
{
  "schema": "namlah.scent.scene-config",
  "version": 1,
  "configId": "uuid-or-server-id",
  "brandProfile": "scent",
  "channel": "live",
  "status": "draft",
  "revision": 1,
  "publishedAt": null,
  "publishedBy": null,
  "assets": [
    {
      "id": "asset-bottle-diamond",
      "type": "glb",
      "name": "Bottle Diamond",
      "attachmentId": 123,
      "url": "/web/content/123?download=false",
      "mimeType": "model/gltf-binary",
      "sizeBytes": 123456,
      "active": true,
      "meta": {}
    }
  ],
  "bottles": [
    {
      "id": "bottle-default",
      "name": "Scent Default Bottle",
      "baseModelAssetId": "asset-bottle-diamond",
      "shapeBase": "diamond",
      "finish": "clear",
      "dye": "amber",
      "liquidFill": 0.78,
      "cap": { "type": "default", "finish": "black", "assetId": null },
      "label": { "assetId": null, "z": 0.1 },
      "dimensions": { "width": 1, "height": 1, "depth": 1 },
      "material": { "roughness": 0.1, "metalness": 0.0, "transmission": 0.9 },
      "odoo": {
        "productTemplateId": null,
        "productId": null,
        "componentType": "bottle"
      }
    }
  ],
  "layout": {
    "scene": "boot",
    "cameraPresets": [
      { "id": "wide", "position": [0, 1.6, 4], "target": [0, 1, 0], "fov": 35 }
    ],
    "lights": [],
    "props": [],
    "background": { "assetId": null, "color": "#060C10" },
    "safeFrame": { "mode": "obs-16:9", "margin": 0.05 }
  },
  "bindings": {
    "productPresets": [
      {
        "productTemplateId": 1,
        "productId": null,
        "bottleId": "bottle-default",
        "scene": "scan",
        "default": true
      }
    ],
    "commandPresets": []
  },
  "meta": {
    "createdAt": null,
    "updatedAt": null,
    "notes": ""
  }
}
```

## Aturan Validasi Minimum

- `schema`, `version`, `brandProfile`, `status` wajib. Jika hadir, `brandProfile/channel/status` harus string; `status` harus `draft | published | archived`.
- `brandProfile` harus cocok dengan profile terdaftar di Scentmod.
- `assets` dan `bottles` harus list. `layout.props/cameraPresets/lights` dan `bindings.productPresets/commandPresets` harus list jika hadir.
- Batas ukuran (server-side): `assets<=500`, `bottles<=200`, `layout.props<=200`, `layout.cameraPresets<=50`, `layout.lights<=100`, `bindings.productPresets<=500`, `bindings.commandPresets<=500`.
- Setiap `assets[]` item wajib object dengan `id,type,url,name` (string non-kosong). `type`: `glb|image|other`.
- Setiap `bottles[]` item wajib object dengan `id,name` (string non-kosong).
- `assets[].attachmentId` atau `url` wajib; MIME/ukuran divalidasi server-side.
- Upload asset (`/scentmod/v1/asset/upload`): ekstensi diizinkan `.glb,.gltf,.png,.jpg,.jpeg,.webp`; mimetype harus cocok dengan ekstensi; ukuran maks 25MB; data base64 wajib.
- `bindings.productPresets[].productTemplateId` wajib (produk Odoo sumber utama).
- Publish hanya oleh Administrator `namlah@lokal.or.id`. Endpoint publish memverifikasi draft milik profile/channel yang diminta (jika diberikan).
- Publish membuat revisi immutable/snapshot; draft tetap bisa diedit.
- Audit log server-side: save_draft, publish, upload_asset_file, create_custom_variant mencatat actor login, profile, id, checksum/revision (tanpa secrets).

## Kontrak postMessage (Editor <-> Namlah Webapp Host)

Semua pesan JSON: `{ "type": "scentmod.editor.*", "version": 1, "requestId": "...", "payload": {} }`

### Host -> Editor

| type | payload | Keterangan |
|------|---------|------------|
| `scentmod.editor.init` | `{brandProfile, channel, draftId, publishedId, user, permissions}` | Inisialisasi konteks. |
| `scentmod.editor.loadConfig` | `{config}` | Muat draft/published config. |
| `scentmod.editor.saveAck` | `{ok, draftId, revision}` | Hasil simpan. |
| `scentmod.editor.publishAck` | `{ok, publishedId, revision, error?}` | Hasil publish (hanya admin). |
| `scentmod.editor.assetUploaded` | `{ok, asset, fileMeta?}` | Hasil upload aset sukses; editor menambahkan/merge asset ke `config.assets` dan refresh UI. `asset` mengikuti bentuk asset SceneConfig (`id/assetId`, `name`, `type/assetType`, `attachmentId`, `url`, `mimeType`, `sizeBytes`). |
| `scentmod.editor.customVariantCreated` | `{ok, product, presetKey?, error?}` | Hasil pembuatan custom perfume variant; editor dapat menautkan ke `bindings.productPresets`. |
| `scentmod.editor.productSearchResults` | `{ok, query, items, total?, error?}` | Hasil pencarian produk untuk binding. `items[]`: `{productTemplateId, productId?, name, defaultCode?, listPrice?, currency?, categoryName?, uomName?, image128?}`. Host mengirim setelah `requestProductSearch`. |
| `scentmod.editor.error` | `{code, message, details?}` | Error. |

### Editor -> Host

| type | payload | Keterangan |
|------|---------|------------|
| `scentmod.editor.ready` | `{capabilities}` | Editor siap. |
| `scentmod.editor.draftChanged` | `{draftId, dirty, summary}` | Ada perubahan. |
| `scentmod.editor.saveDraft` | `{draftId, config}` | Minta simpan draft. |
| `scentmod.editor.publish` | `{draftId}` | Minta publish (host harus cek admin). |
| `scentmod.editor.previewCommand` | `{command, payload}` | Preview command ke theater. |
| `scentmod.editor.requestAssetUpload` | `{fileMeta, filename, mimetype, data, brandProfile}` | Minta upload aset via host/backend. `data` adalah Data URL/base64; host memanggil `/scentmod/v1/asset/upload` dan membalas `scentmod.editor.assetUploaded` saat sukses. |
| `scentmod.editor.requestCreateCustomVariant` | `{brandProfile, dedupKey?, templateId?, components, overrides, presetKey?}` | Minta host membuat custom perfume variant via `/scentmod/v1/product/custom-variant`; host membalas `scentmod.editor.customVariantCreated`. |
| `scentmod.editor.requestProductSearch` | `{query, brandProfile?, limit?, offset?, purpose?, includeVariants?}` | Minta host mencari produk Odoo untuk binding/picker. Host melakukan search Flutter-side (pola `search_read` existing) dan membalas `scentmod.editor.productSearchResults` dengan `requestId` sama. |

### Origin / Keamanan postMessage

- Editor menentukan origin host tepercaya dari query param `hostOrigin`, lalu `document.referrer` origin, lalu fallback `window.location.origin`.
- Editor **mengabaikan** message dengan origin yang tidak cocok dengan origin tepercaya (atau `window.location.origin` untuk same-origin).
- Editor mengirim `postMessage` ke origin tepercaya, **bukan** `*`.
- Host Flutter web (`TheaterEditorFrame` web) memvalidasi `event.origin` terhadap origin URL editor dan mengirim ke origin tersebut.
- Host Flutter mobile WebView menyuntikkan bridge JS yang memfilter origin editor dan mengirim ke origin target; jika origin tidak diketahui, ada fallback terbatas dan TODO hardening.
- Deployment same-origin `/theater-editor/` direkomendasikan; host dapat menambahkan `hostOrigin=<origin>` ke URL editor.

## Kontrak Command Runtime (Editor/Console -> Theater)

Reuse command yang sudah ada di `lokal_scent_theater`/`ScentTheaterNative` (`product`, `scene`, `chat`, `gift`, `processStage`, `setSceneProp`, `setBackground`, `setBottleAsset`, `setMaterial`, `playClip`, `playSequence`, dll.). Tambahan untuk config:

| command | payload | Keterangan |
|---------|---------|------------|
| `loadSceneConfig` | `{config, source:'published'|'draft', brandProfile}` | Muat config penuh. |
| `setSceneConfigVersion` | `{publishedId, revision}` | Renderer fetch config by id (opsional). |

## Custom Perfume Variant (Scentmod)

- Input: `brandProfile`, `templateProductId` (atau default template brand/profile), komponen, nama, harga, metadata.
- Output: `product.product` variant baru dari template brand/profile.
- Default provisional: lihat `PERENCANAAN-NAMLAH-WEBAPP-THEATER-EDITOR-2026-12-01.md` §14.
- Idempotency: `dedup_key` unik; request ulang mengembalikan variant existing.