# LokalMart — Aplikasi Belanja Lokal

Aplikasi belanja untuk produk-produk **UMKM/lokal di jaringan LokalMart**, milik **PT LokalKaryaBakti**. Android + web. Backend adalah **Odoo** — diakses lewat HTTP API (`/api/...`) yang dilayani modul `namlah_api` (lihat folder sebelah `namlah-odoo-addons/`).

Versi saat ini: `0.2.0+2` · Dart SDK `^3.13.7`

> **Tampilan utama `mart2.lokal.or.id` (22 Nov 2026).** Folder ini dipromosikan dari
> `archive/namlah-customer/` dan merupakan **satu-satunya sumber build dark web**.
> Build light `mart.lokal.or.id` tetap berasal dari `apps/namlah_app/` dan tidak boleh
> disalin ke root dark. Perubahan root dark ada di `namlah-odoo-addons/lokalmart_web/controllers/main.py`.

## Fitur utama

- **Beranda & katalog** — produk lokal per koloni kota, pencarian, kategori, halaman detail produk, mode jastip.
- **Peta lokasi** — peta interaktif (`flutter_map` + OSM) untuk titik toko/koloni dan jalur (lihat `lib/transport_routes.dart`, `lib/screens/peta_screen.dart`).
- **Keranjang & checkout** — cart, pemilihan koloni kota aktif, checkout yang membuat transaksi di Odoo, riwayat pesanan.
- **Pesanan offline** — pesanan bisa dibuat saat toko tutup / offline dan terkirim otomatis saat jaringan kembali (`lib/offline.dart`, banner sinkron di `customer_shell.dart`).
- **Akun & auth PIN** — login dengan PIN 6-digit (atau password), kelola PIN, ubah kata sandi, kartu member, ganti nama sapaan & foto profil.
- **Lainnya** — chat customer service, promo, pilih koloni kota (deteksi lokasi), notifikasi status toko (buka/tutup).

## Stack

- Flutter + Dart `^3.13.7`, Material 3
- HTTP: `dio` + `dio_cookie_manager` + `cookie_jar` (sesi cookie, dipersisten ke disk)
- State: `provider` (`ApiClient` sebagai `ChangeNotifier`)
- Peta: `flutter_map` + `latlong2`, lokasi: `geolocator`
- Penyimpanan: `flutter_secure_storage`, `shared_preferences`, `path_provider`
- Lainnya: `connectivity_plus`, `intl`, `barcode_widget`, `url_launcher`

## Setup & jalankan

```bash
flutter pub get
flutter run
```

Konfigurasi alamat API lewat `--dart-define`:

```bash
flutter run --dart-define=LOKALMART_API_BASE=https://namlah.lokal.or.id
```

Variabel: `LOKALMART_API_BASE` — default di kode (`lib/api_client.dart`) adalah `https://namlah.lokal.or.id`.

Build release Android:

```bash
flutter build apk --release
```

Build web untuk mart2 (root dark yang disajikan Odoo):

```bash
flutter build web --base-href=/lokalmart/ --dart-define=LOKALMART_API_BASE=https://mart2.lokal.or.id
```

Output `build/web` langsung dipakai mart2 (default `LOKALMART_DARK_WEB_ROOT`).
Jangan menimpa `apps/namlah_app/build/lokalmart_web/` (build mart light).

## Struktur folder

```
lib/
  main.dart             # entry point, MultiProvider<ApiClient>
  api_client.dart       # seluruh panggilan HTTP ke backend Odoo (/api/...)
  models.dart           # model data (fromJson)
  offline.dart          # antrean pesanan offline + sinkronisasi
  store_status.dart     # status buka/tutup toko
  saved_accounts.dart   # akun tersimpan di perangkat
  cart_actions.dart     # aksi keranjang
  transport_routes.dart # data jalur untuk peta
  screens/              # beranda, katalog, detail_produk, keranjang, checkout,
                        # pesanan, peta, pilih_koloni, promo, akun, login,
                        # pin, register, change_password, chat_cs/thread, auth_gate
  widgets/              # category_tree_sheet, city_badge, data_image, member_card
assets/                 # ikon, font Inter & Space Grotesk, koloni-cities.json
```

## Kaitan dengan backend

Backend-nya adalah Odoo dengan custom module di folder sebelah: **`../namlah-odoo-addons/`** (mis. `namlah_api`, `namlah_catalog`, `namlah_core`, `namlah_portal_member`, `namlah_portal_ratu`, dst). Aplikasi ini hanya klien — seluruh aturan bisnis, katalog, harga, dan order berada di Odoo. Perubahan endpoint di `namlah_api` harus sinkron dengan `lib/api_client.dart`.

## Catatan

- Ikon launcher hanya digenerate untuk Android (`ios: false` di `pubspec.yaml`).
- Jangan commit kredensial; sesi disimpan sebagai cookie terenkripsi di storage aplikasi.
