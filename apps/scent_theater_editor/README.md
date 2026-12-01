# Scentmod Theater Editor

Minimal Vite + Three.js editor app for Scentmod SceneConfig authoring. This app is separate from `apps/lokal_scent_theater` (live renderer) and is intended to be embedded in the Namlah webapp or run standalone.

## Run

```bash
cd apps/scent_theater_editor
npm install
npm run dev
```

Default dev server: `http://localhost:5174` (configured in `vite.config.js`).

Build/preview:

```bash
npm run build
npm run preview
```

## What it includes

- **Brand/profile selection**: `scent`, `alkaff`, `retro` profile context.
- **Asset list placeholder**: in-memory asset entries; upload is requested from host via postMessage.
- **Bottle editor panel**: shape/finish/dye/cap/fill/dimensions/material controls. Concepts adapted from `apps/bottle-editor`; `src/bottle-shapes.js` copied from bottle-editor as reference data.
- **Scene/layout panel**: scene name, background, GLB URL placeholder load, transform mode, grid/safe frame.
- **Draft save/publish buttons**: emit host messages; local draft stays in memory. JSON can be downloaded/imported.
- **OBS preview mode**: 16:9 safe frame overlay toggle.
- **Three.js preview**: camera, lights, grid, selectable bottle preview, GLB loading, OrbitControls + TransformControls.

## SceneConfig v1

The editor reads/writes the draft shape defined in `Docs/SCENECONFIG-V1.md`.

- Schema: `namlah.scent.scene-config`
- Version: `1`
- Draft is kept in memory for MVP.
- Use **Download JSON** / **Import JSON** for local draft round-trip.
- Backend integration is intentionally TODO: save/publish should be handled by the host/Namlah webapp after receiving postMessage events.

## postMessage contract

All messages use:

```json
{ "type": "scentmod.editor.*", "version": 1, "requestId": "...", "payload": {} }
```

### Host -> Editor

| type | payload | behavior |
|------|---------|----------|
| `scentmod.editor.init` | `{brandProfile, channel, draftId, publishedId, user, permissions}` | Initializes context, emits `ready`. |
| `scentmod.editor.loadConfig` | `{config}` | Loads draft/published config. |
| `scentmod.editor.saveAck` | `{ok, draftId, revision, error?}` | Updates save status. |
| `scentmod.editor.publishAck` | `{ok, publishedId, revision, error?}` | Updates publish status; host must enforce admin ACL. |
| `scentmod.editor.productSearchResults` | `{ok, query, items, total?, error?}` | Product search results for binding picker. `items[]` include `productTemplateId`, `productId?`, `name`, `defaultCode`, `listPrice`, `categoryName`. |
| `scentmod.editor.error` | `{code, message, details?}` | Displays host error. |

### Editor -> Host

| type | payload | behavior |
|------|---------|----------|
| `scentmod.editor.ready` | `{capabilities}` | Emitted on startup and after init. |
| `scentmod.editor.draftChanged` | `{draftId, dirty, summary, reason}` | Emitted on edits. |
| `scentmod.editor.saveDraft` | `{draftId, config}` | Save Draft button. |
| `scentmod.editor.publish` | `{draftId, config}` | Publish button; host must verify admin. |
| `scentmod.editor.previewCommand` | `{command, payload}` | Emits `loadSceneConfig` preview payload. |
| `scentmod.editor.requestAssetUpload` | `{fileMeta}` | Requests host-managed upload. |
| `scentmod.editor.requestProductSearch` | `{query, brandProfile?, limit?, offset?, purpose?, includeVariants?}` | Requests Flutter-host Odoo product search for binding picker; host replies with `productSearchResults`. |

## TODO / Integration notes

- Replace in-memory draft with host-backed draft persistence (Namlah webapp / Scentmod API).
- Wire asset upload to Scentmod attachment upload; populate `assets[].attachmentId/url`.
- [x] Add product/binding editor UI (`bindings.productPresets`) with Odoo product picker (MVP: Flutter-host `search_read` bridge + manual ID fallback).
- Add camera preset editor and prop list editor (currently config shape supports them).
- Add schema validation UI and server-side validation parity.
- Add GLB asset picking from Scentmod asset library.
- Add screenshot/export for OBS reference and publish snapshot metadata.
- Add auth-aware publish disable when `permissions.canPublish` is false (currently warns).
- Add tests for SceneConfig normalization and postMessage contract.
