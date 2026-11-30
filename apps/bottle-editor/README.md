# Bottle Editor (standalone, localhost)

Bottle editor with the **same Three.js rendering and background as scent.lokal.or.id**, but its own
interaction model: no click-to-select scenes and no scroll/zoom actions. The only pointer interaction is
freehand rotation of the bottle by dragging it.

- URL: **http://127.0.0.1:8090/**
- Port: **8090** (checked free before use; no existing port was touched)
- Server: `python3 serve.py` from this folder (localhost-only)
- No streaming, no Odoo, no Cloudflare, no tunnel involvement.

## What is reused from the scent project

- Renderer: ACES filmic tone mapping, exposure 1.05, PCF shadows, sRGB output
- Same camera/lighting rig: warm key spot, cold fill point, warm rim spot, ambient + hemisphere
- Same Poly Haven assets: `studio_small_09_1k.hdr`, `concrete_floor_02` diffuse/rough/normal
- Same floor, dark wall with 26 brass slats, plinth, podium and brass ring
- Same procedural bottle geometry rules from `bottle-shapes.js` (diamond, squircle, cylinder, lathe, etc.)

Nothing in `/home/mintbag/Desktop/NUAMLAH/apps/lokal_scent_theater` was modified; assets and Three.js
modules were copied into `vendor/` and `assets/`.

## Scale / ruler

`1 scene unit = 10 cm`, so the dimensions in `bottle-shapes.js` map to real centimetres.
A vertical centimetre ruler with 1 mm ticks and a horizontal ruler sit beside/on the podium
(checkbox **show ruler (cm)**). The status bar shows width × height × depth in cm plus an approximate ml volume.

## Controls

- **Bottle** dropdown (1–100). Header chips and the Bottle section display `id` (baseId) and `index`.
- **Geometry** sliders: width, height, depth, radius, neck, shoulder, waist, facets, flutes, labelZ.
  All use fine steps (0.001 for dimensions, integer for facets/flutes) and have a number box for exact entry.
- **Appearance** dropdowns: silhouette, finish, finish variant (standard / transparent matte / colored matte /
  colored shiny), capFinish, capType, dye preset. Three color pickers: glass `color`, `liquid`, `accent`.
- **Material** sliders: roughness, transmission, thickness, clearcoat, opacity, envMapIntensity, liquid fill, cap open.
- **Rotation** dropdown: vertical, horizontal (90° Z), 90° (Y), 180° (Y), freehand. X/Y/Z sliders allow fine
  manual angles; dragging the canvas also rotates freely and switches the mode to freehand.
- **Display** checkboxes: liquid, cap, label, foot, ruler, grid, diamond bump, wireframe, auto rotate.
- **Metadata**: name, dyeName, aroma, smell and the three aroma notes are editable and exported.

## Import / export

- **Export bottle-shapes.js** downloads a valid ES module with all 50 catalog models, including every edit,
  to the browser's download folder.
- **Import bottle-shapes.js** accepts a `.js` module exporting `BOTTLE_MODELS` (the original file or an
  exported one) and reloads the editor from it.
- **Reset** restores the selected bottle to the catalog values.

## Files

- `index.html`, `style.css` — UI shell
- `src/render.js` — Three.js scene, bottle geometry, ruler, materials
- `src/editor.js` — controls, state, import/export
- `src/bottle-shapes.js` — copy of the Desktop export used by the editor
- `vendor/three/` — local Three.js modules (no CDN, works offline)
- `assets/polyhaven/` — HDRI and floor textures
- `serve.py` — static localhost server
