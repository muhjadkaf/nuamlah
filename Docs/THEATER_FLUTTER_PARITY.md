# Theater Flutter Parity Checklist

Tujuan: integrasikan seluruh fungsi/fitur/desain theater ke native Flutter webapp dengan modul 3D.

Referensi web theater: `apps/lokal_scent_theater/src/main.js`, `apps/lokal_scent_theater/src/world.js`.
Implementasi Flutter: `apps/namlah_app/lib/widgets/scent_theater_native.dart`, `apps/namlah_app/lib/screens/alkaff_live_console_screen.dart`.

## Command parity (main.js vs native)

Web commands (31): `chat, keyword, scene, engagement, viewer, bottle, zoom, bottleExit, zoomOut, racks, cameraZoomIn, cameraZoomOut, shape, previewBottle, fillBottle, dye, cap, aroma, inject, shake, showcase, process, processStage, play, product, reset, split, clearChat, gift, serveGift, variant`.

Native handler memiliki semua command di atas. Status: **tercakup di command bus native**.

## Fitur/desain

| Area | Web (Three.js) | Flutter native 3D | Flutter webapp embed | Status |
|---|---|---|---|---|
| Control bus | `/control` command stream | Poll `/scent/console/v1/<target>/control` + `ScentTheaterController` | ScentConsoleFrame/iframe web theater | Tercakup |
| Product QR overlay | QR besar, detail, harga, URL | QR overlay screenshot-ready | QR web asli | Tercakup |
| Chat/gift/engagement | Overlay live | Panel chat, gift banner, engagement banner | Web asli | Tercakup |
| Scene/process | Scene state machine, process stages | scene badge/bg, process badge/stage | Web asli | Tercakup |
| Bottle shape/cap/dye/fill | 3D model/shape | 10 bentuk fisik Canvas 3D parametrik | Web Three.js asli | Tercakup (native fungsional) |
| Camera/zoom/racks | Camera zoom, racks 3D | cameraZoom, racks hint | Web asli | Tercakup (native disederhanakan) |
| GLTF/photo-real assets | GLTF/asset Three.js | Belum GLTF | Web asli punya | **Gap native; tertutup oleh embed Web 3D Full** |
| Postprocessing/particles/physics | Three.js effects | Belum | Web asli punya | **Gap native; tertutup oleh embed Web 3D Full** |
| Exact web CSS/layout fidelity | Web CSS/DOM | Flutter layout setara fungsional | Web asli | **Gap native; tertutup oleh embed Web 3D Full** |

## Bukti runtime

- `dart analyze lib/widgets/scent_theater_native.dart lib/screens/alkaff_live_console_screen.dart`: 0 error, 4 info.
- `flutter test test/scent_theater_native_test.dart --reporter compact`: `00:03 +1: All tests passed!`
- `flutter build web --no-tree-shake-icons`: `√ Built build\web` (117.6s), `build/web/main.dart.js` 6,086,449 bytes.
- `flutter build web -t lib/main_theater_test.dart -o build/web_theater_test`: `√ Built build\web_theater_test`.
- Puppeteer smoke (Flutter web harness): semantics dump berisi `LOKAL`, `LIVE THEATER 3D • live`, `SCENE RACKS`, `PROCESS 2 • Mixing`, `SCAN & ORDER`, `Kopi Senja Native`, `Rp185.000`, `Screenshot QR ini untuk pesan`, chat, zoom/fill/botol; screenshot diff non-zero. Artifact lokal: `apps/lokal_scent_theater/smoke-artifacts/native-theater/`.

## Batasan yang jujur

- Native Flutter 3D adalah **Canvas 3D fungsional**, bukan port 1:1 Three.js/WebGL. Untuk fidelitas visual/aset penuh, Live Console menyediakan mode **Web 3D Full** yang meng-embed theater Three.js asli di dalam Flutter webapp.
- Deploy produksi `namlah.lokal.or.id/app/` belum dijalankan dari lingkungan ini.
- QR Namlah terautentikasi membutuhkan `NAMLHA_QR_COOKIE`/`NAMLHA_QR_AUTH`; Quote+QR lokal tersedia.
