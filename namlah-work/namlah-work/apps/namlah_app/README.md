# Namlah untuk Android (Flutter)

Aplikasi Android resmi **Namlah** — superapp koperasi koloni. Flutter + Material 3, backend Odoo (`namlah.lokal.or.id`; proxy Vercel dihentikan 14 Nov 2026 — lihat `Docs/API-BASE-URL.md`), system of record: Odoo (cookie sesi HMAC).

> Status: **V1 — Internal/Closed Testing (build 0.4.0+5)**. Fitur: Peta (pin koloni + 12 jalur angkot Jember), Katalog + keranjang + checkout (SO/invoice Odoo sungguhan), Komunitas (**klien Discuss native** di Android/iOS — channel list + bubble chat; web: iframe same-origin /discuss — channel koloni, Kabar Koloni (readonly), Forum Q&A, DM (web), voice/video call (web)), Aktivitas (Kanban Odoo + filter Today/Week/Month + search), Akun + Edit Profil (nama, nama sapaan, foto ≤400 KB) + logout + hapus data lokal, Notifikasi (badge unread + tandai semua dibaca), Validasi Ratu (antrean produk), Jejaring Koloni + Buat Koloni Baru, Kurasi Mega (khusus Ratu Mega), Onboarding Daftar → Lengkapi → Pilih Role → Status, bottom nav role-scoped, empty states standar.

## Stack

- Flutter 3.47 · Dart 3.13 · Material 3 · Android (minSdk 24)
- HTTP: `dio` + `dio_cookie_manager` + `persist_cookie_jar` (cookie `namlah_session` dari portal Odoo, HMAC-signed)
- Peta: `flutter_map` + OSM tiles (attribution wajib; jalur angkot Wikimedia Commons, lisensi ODbL)
- State: `provider` (ApiClient, CartStore)
- Persistensi lokal: SharedPreferences (keranjang) + cookie jar file (sesi)

## Struktur

```
lib/
  main.dart                 # MultiProvider + NamlahApp
  main_customer.dart        # entry LokalMart (customer portal)
  customer/                 # LokalMart: CustomerGate, CustomerShell (Katalog/Pesanan/Akun),
                            # CustomerOrdersScreen, CustomerAccountScreen, CustomerApiClient
  theme.dart                # tema (hijau #1F7A4D, deep #0C2F21, emas #F0B848) — dipakai kedua aplikasi
  models.dart               # NamlahProduct, PartnerPin, ForumPost, ... (fromJson)
  api_client.dart           # ApiClient (namlah.lokal.or.id) + CustomerApiClient (LOKALMART_API_BASE)
  cart.dart                 # keranjang terpersisten (SharedPreferences)
  screens/                  # AuthGate, Login, HomeShell (nav role-scoped + bell),
                            # Map, Catalog, Cart, Checkout, Komunitas (embed Odoo Discuss),
                            # Aktivitas (Kanban + filter), Akun, EditProfil,
                            # Notifikasi, Ratu, Network, Mega, CreateKoloni,
                            # Onboarding (Daftar, Lengkapi, PilihRole, Status)
  widgets/                  # empty_state.dart, product_image.dart
docs/                       # FIGMA_PARITY_SPEC.md (di namlah-superapp/docs/) + PLAY_STORE_LISTING.md
assets/data/angkot_routes.json   # 12 jalur angkot Jember (Wikimedia ODbL), 80 KB
assets/icon/                     # ikon semut (digenerate programatik, brand-consistent)
tool/                       # skrip util (jika ada)
```

## Setup (mesin baru)

1. Install [Flutter stable](https://docs.flutter.dev/get-started/install) + Android SDK (cmdline-tools).
   ```
   flutter doctor    # target: [√] Android toolchain, [√] Connected device
   ```
2. `flutter pub get`

## Dua aplikasi, satu kode (flavors)

Sejak 14 Nov 2026 repo ini membangun **tiga aplikasi Android** dari satu codebase:

| Flavor | App name | Application ID | Entry point | Isi |
|--------|----------|----------------|-------------|-----|
| `namlah` | Namlah | `app.lokalmart.namlah` | `lib/main.dart` | Superapp koloni (peta, katalog, komunitas, aktivitas, akun) |
| `lokalmart` | LokalMart | `app.lokalmart.lokalmart` | `lib/main_customer.dart` | **Customer portal** pelanggan (katalog, keranjang/checkout, pesanan saya, akun pelanggan) |
| `komunitas` | Namlah Komunitas | `app.lokalmart.namlah.komunitas` | `lib/main_internal.dart` | **Internal staff** — khusus modul Komunitas (WebView → `/web#action=namlah_discuss.action_namlah_komunitas`: Kabar, Artikel, Forum, Pesan/DM, Kelas, voice/video); login auto-detect Semut-ID/email + PIN/password, tanpa opsi daftar |

```bash
# APK Namlah Komunitas (internal, pilot debug-signed)
cd apps/namlah_app
flutter build apk --debug --flavor komunitas --target lib/main_internal.dart \
  --dart-define=NAMLAH_API_BASE=https://namlah.lokal.or.id
```

Aset & layar dipakai bersama; `lib/customer/` berisi shell & layar khusus LokalMart
(`CustomerShell`: Katalog → Pesanan → Akun; keranjang via FAB di Katalog).

```bash
# APK LokalMart (customer portal)
flutter build apk --release --flavor lokalmart --target lib/main_customer.dart \
  --dart-define=LOKALMART_API_BASE=https://namlah.lokal.or.id
# APK Namlah (superapp)
flutter build apk --release --flavor namlah --target lib/main.dart \
  --dart-define=NAMLAH_API_BASE=https://namlah.lokal.or.id
# Web customer portal → disajikan Odoo sebagai website kedua "LokalMart Web"
# (module namlah-odoo-addons/lokalmart_web) di https://mart.lokal.or.id
flutter build web --target lib/main_customer.dart --base-href /lokalmart/ \
  --dart-define=LOKALMART_API_BASE=https://mart.lokal.or.id
cp -r build/web build/lokalmart_web   # pin ke folder terpisah (tidak tertimpa build lain)

# Web Namlah (superapp) → disajikan Odoo sebagai halaman /app di namlah.lokal.or.id
# (module namlah-odoo-addons/namlah_web) — kode yang sama dengan aplikasi Android
flutter build web --target lib/main.dart --base-href /app/
cp -r build/web build/namlah_web      # pin ke folder terpisah
```

> Kedua web app disajikan **same-origin** oleh Odoo (host-gated, tanpa proxy):
> `namlah.lokal.or.id/app/` (Namlah) dan `mart.lokal.or.id/` (LokalMart).
> API `/api/*` same-origin → cookie Portal Odoo bekerja tanpa CORS.
> Deploy: modul `namlah_web` dan `lokalmart_web` (namlah-odoo-addons) menyajikan
> build/web dari folder yang di-pin. Modul Python baru = restart service Odoo.

> Deploy produksi web: modul `lokalmart_web` (namlah-odoo-addons) membuat **website kedua
> "LokalMart Web"** (`mart.lokal.or.id`) yang menyajikan halaman aplikasi + controller statis
> `/lokalmart/<path>` (host-gated, anti traversal). API tetap **same-origin** `/api/*` →
> cookie Portal Odoo bekerja tanpa CORS. `mart.lokal.or.id` di Cloudflare Tunnel `namlah`
> (`127.0.0.1:8069`); JANGAN arahkan ke port lain tanpa mengubah base URL.

> Karena flavors didefinisikan, `flutter build apk` tanpa `--flavor` akan gagal
> dengan pesan "No flavor specified" — selalu sertakan `--flavor`.
> `flutter test` / `flutter analyze` tidak terpengaruh flavor.

## Jalankan

```bash
flutter run --flavor namlah            # Namlah di HP fisik / emulator (USB debugging aktif)
flutter run --flavor lokalmart -t lib/main_customer.dart   # LokalMart (customer portal)
flutter build apk --debug --flavor namlah
flutter build appbundle --release --flavor namlah      # AAB untuk Play Console
```

## Akun uji pilot (login Portal Odoo)

Login = **kredensial Portal Odoo** (bukan PIN). Akun pilot ada di `namlah-superapp/local-data/pilot-koloni_kaliwates-credentials.json` (jangan commit, jangan sebarkan). Contoh Ratu Kaliwates: `ratu.kaliwates@lokalmart.test`.

## Release signing (RAHASIA)

- Keystore: `android/app/upload-keystore.jks` (gitignored) — **cadangkan ke password manager**; kalau hilang, app tidak bisa pernah di-update di Play Store.
- Password: `android/app/keystore.properties` (gitignored).
- `build.gradle.kts` release sudah membaca `keystore.properties` bila ada (fallback ke debug sign bila tidak ada — hanya untuk build lokal).

## Checklist Play Store (2026)

- Target SDK terbaru (Play mewajibkan ≥ targetSdk tahunan)
- Data Safety form: **tidak ada** data pribadi dikirim ke pihak ketiga; hanya Odoo milik koperasi
- Account deletion: tersedia di Akun → "Hapus data lokal"; untuk penghapusan server-side, hubungi Ratu Koloni / pengurus
- Privacy policy URL: halaman internal LokalMart (target rilis: tambahkan `/privasi` di web)
- `com.android.permission.INTERNET` (wajib), `ACCESS_NETWORK_STATE`
- Ikon adaptif & splash sudah digenerate (`flutter_launcher_icons`, `flutter_native_splash`)

## Batasan & roadmap

- V1 tidak ada **background geolocation** Kurir — masuk V1.2 (perlu foreground service)
- V1 push notification belum ada (Web Push hanya di PWA) — V1.1: FCM + `x_namlah.push.device` di Odoo
- Checkout = **COD/transfer** (belum ada payment gateway)
- Offline: keranjang tersimpan; transaksi tetap butuh koneksi; V1.1: outbox IndexedDB-like + idempotency (`clientRef` sudah dikirim; SO kembar dicegah server-side via external ID)

## Kredit

Jalur angkot: Wikimedia Commons, *Data:Jalur Lintasan Angkutan Kota Jember.map*, lisensi ODbL-1.0. Peta: © OpenStreetMap contributors.
