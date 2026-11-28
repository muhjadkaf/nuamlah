# LOKAL Scent Theater — Godot 4

Versi viewer 3D native yang dibangun ulang dengan **Godot 4**. Source ini bisa
di-export ke **Web (HTML5/WebAssembly)** dan **Android APK**. Fokus saat ini:
**web dulu**, seperti diminta.

## Yang sudah ada

- `project.godot` — konfigurasi 1920×1080 landscape, renderer `gl_compatibility`
  (kompatibel WebGL2 di browser dan GPU Android).
- `main.tscn` — satu scene root dengan script.
- `scripts/Main.gd` — membangun seluruh teater dari kode:
  podium, botol kaca + cairan, papan koin 1/2/5/10/20, tiga kandidat botol,
  rig mixer, monitor chat, panel quotation, kamera per adegan, dan auto-sequence.
- `export_presets.cfg` — preset **Web** (`preset.1`) dan **Android** (`preset.0`).
- `icon.svg` — ikon aplikasi.

Script terhubung ke bus yang sama dengan versi web:

```text
GET  {base_url}/control?channel=live&since=<cursor>
POST {base_url}/control/state
GET  {base_url}/api/recommendations?keyword=...
```

Default `base_url = https://scent.lokal.or.id`. Bisa diubah di Inspector saat
root node `Main` dipilih, atau lewat `@export`.

## Export Web (dahulukan)

1. Install **Godot 4.3+** (https://godotengine.org/download) dan pilih
   **Export Templates** saat first run.
2. Buka folder ini sebagai project: `Godot → Import → pilih project.godot`.
3. Pastikan tab **Editor → Manage Export Templates** terpasang.
4. **Project → Export… → Web → Export Project**.
5. Simpan ke `apps/lokal_scent_theater/dist-godot/index.html`.
6. Salin isi `dist-godot/` ke `apps/lokal_scent_theater/dist/godot/`
   supaya dishare oleh server yang sama dan origin sama (tidak ada masalah CORS).
7. Buka:
   - lokal: `http://localhost:8089/godot/`
   - publik: `https://scent.lokal.or.id/godot/`

> Thread dinonaktifkan di preset Web (`html/use_threads=false`) agar tidak
> butuh header COOP/COEP. Ini lebih kompatibel di browser LIVE/OBS.

## Export Android (nanti)

1. Install Android SDK (bisa lewat Android Studio) dan set `ANDROID_HOME`.
2. Di Godot: **Editor → Export → Android → Install Build Template**.
3. **Project → Export… → Android → Export Project** → hasil APK ada di
   `apps/lokal_scent_theater/build/lokal-scent-theater.apk`.
4. Pasang di HP, aktifkan landscape, lalu pakai **Screen Share** di TikTok LIVE.

Catatan jujur: *screen share* tetap merender di GPU HP. APK native mengurangi
overhead browser, tetapi tidak mengubah keterbatasan thermal/GPU Android.
Mesin LIVE paling stabil tetap PC Linux/Windows + Chrome/OBS.

## Pagar produk

Sama seperti versi web: simulasi bus kontrol, bukan pembayaran, bukan API TikTok,
bukan auto-DM. Harga dan transaksi dikonfirmasi lewat DM yang dimulai viewer.
