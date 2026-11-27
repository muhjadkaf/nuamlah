# UMKM LokalMart — Kelola Toko Anda

Aplikasi Android untuk **pemilik toko UMKM di jaringan LokalMart**: kelola produk toko, atur lokasi di peta, dan pantau antrean kurasi. Android-only (tidak ada target iOS). Backend: HTTP API Namlah (lihat `lib/api_client.dart`).

Versi saat ini: `0.1.0+1` · Dart SDK `^3.13.7`

## Fitur utama

- **Beranda** — ringkasan/dashboard toko (status, foto, info toko).
- **Produk** — daftar produk toko, aktif/nonaktif jual di LokalMart, tambah produk baru lengkap dengan **foto** (`image_picker`, dikirim sebagai base64), satuan (PCS/PACK/DUS/KG/…) dan kategori.
- **Lokasi toko** — atur titik lokasi toko di peta interaktif (`flutter_map` + OSM) dengan GPS (`geolocator`) dan izin lokasi (`permission_handler`).
- **Profil toko** — edit nama toko, telepon, alamat, jam buka, deskripsi, dan foto toko.
- **Kurasi** — antrean usulan produk/jasa menunggu keputusan (untuk Ratu koloni).
- **Akun** — login (password), kelola akun.

## Stack

- Flutter + Dart `^3.13.7`, Material 3
- HTTP: `dio` + `dio_cookie_manager` + `cookie_jar` (cookie sesi, persisten)
- State: `provider` (`ApiClient` sebagai `ChangeNotifier`)
- Peta & lokasi: `flutter_map` + `latlong2`, `geolocator`, `permission_handler`
- Foto: `image_picker`
- Lainnya: `shared_preferences`, `path_provider`, `intl`

## Setup & jalankan

```bash
flutter pub get
flutter run
```

Konfigurasi alamat API lewat `--dart-define`:

```bash
flutter run --dart-define=LOKALMART_API_BASE=https://namlah-lokalmart.vercel.app
```

Variabel: `LOKALMART_API_BASE` — default di kode (`lib/api_client.dart`) adalah `https://namlah-lokalmart.vercel.app`. Untuk dev lokal, arahkan ke instance Odoo lokal, mis. `--dart-define=LOKALMART_API_BASE=http://<host-odoo>:8069`.

Build release:

```bash
flutter build apk --release
```

## Struktur folder

```
lib/
  main.dart            # entry point, MultiProvider<ApiClient>
  api_client.dart      # panggilan HTTP ke backend (profil toko, produk, kurasi)
  models.dart          # model data (OwnStore, StoreProduct, KurasiItem, ...)
  theme.dart           # tema UMKM LokalMart
  screens/             # umkm_shell (nav bawah), beranda, produk, tambah_produk,
                       # lokasi, profil, kurasi, login, akun, auth_gate
  widgets/             # data_image
assets/                # ikon, font Inter & Space Grotesk
```

## Catatan

- Ikon launcher hanya digenerate untuk Android (`ios: false` di `pubspec.yaml`).
- Foto produk/toko dikirim sebagai base64 lewat API, bukan upload multipart.
- Jangan commit kredensial; sesi disimpan sebagai cookie di storage aplikasi.
