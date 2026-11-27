# Agen LokalMart — Aplikasi Kasir Agen

Aplikasi kasir (POS-like) untuk **agen LokalMart** — agen mencatat penjualan ke pembeli, memilih harga jual, dan menerbitkan struk. Android-only (tidak ada target iOS). Backend: HTTP API Namlah (lihat `lib/api_client.dart`).

Versi saat ini: `0.1.0+1` · Dart SDK `^3.13.7`

## Fitur utama

- **Kasir / POS** — cari & pilih produk dari katalog, keranjang dengan harga jual yang bisa diatur per item, peringatan harga di bawah modal, pilih pembeli tersimpan atau isi manual (nama/HP/alamat), catatan transaksi.
- **Pembayaran** — Tunai, QRIS, Transfer, Kartu. QRIS dibuat sebagai invoice lewat API, ditampilkan sebagai QR (`qr_flutter`), bisa dicek statusnya (menunggu/lunas) dan dibuat ulang.
- **Struk** — struk digital (snapshot transaksi) bisa dibagikan sebagai teks lewat **WhatsApp** (`wa.me`, fallback share sheet) atau aplikasi lain (`share_plus`). Struk tidak memuat harga modal/margin agen.
- **Riwayat** — daftar transaksi sebelumnya.
- **Pembeli tersimpan** — kontak pembeli milik agen (di-scope server per agen).
- **Akun** — login kasir (sesi cookie persisten), kelola akun agen.

Catatan: aplikasi ini **tidak memakai peta** (tanpa `flutter_map`/`geolocator`).

## Stack

- Flutter + Dart `^3.13.7`, Material 3
- HTTP: `dio` + `dio_cookie_manager` + `cookie_jar` (cookie sesi `namlah_session`, persisten)
- State: `provider` (`ApiClient` sebagai `ChangeNotifier`)
- QR: `qr_flutter` · Berbagi: `share_plus`, `url_launcher`
- Lainnya: `intl`, `shared_preferences`, `path_provider`

## Setup & jalankan

```bash
flutter pub get
flutter run
```

Konfigurasi alamat API lewat `--dart-define`:

```bash
flutter run --dart-define=AGEN_API_BASE=https://namlah-lokalmart.vercel.app
```

Variabel: `AGEN_API_BASE` — default di kode (`lib/api_client.dart`) adalah `https://namlah-lokalmart.vercel.app`.

Build release:

```bash
flutter build apk --release
```

## Struktur folder

```
lib/
  main.dart            # entry point, MultiProvider<ApiClient>
  api_client.dart      # panggilan HTTP ke backend (katalog, order, QRIS, pembeli)
  models.dart          # model data (CatalogProduct, CartItem, ReceiptSnapshot, ...)
  receipt.dart         # teks struk + normalize nomor WA + share WhatsApp/sheet
  theme.dart           # tema Agen LokalMart
  screens/             # agen_shell (nav bawah: Kasir/Riwayat/Akun), pos, cart,
                       # receipt (QRIS + share), riwayat, buyers, login, akun, auth_gate
  widgets/             # data_image
assets/                # ikon, font Inter & Space Grotesk
```

## Catatan

- Ikon launcher hanya digenerate untuk Android (`ios: false` di `pubspec.yaml`).
- Invoice QRIS berlaku 30 menit sejak dibuat (ditampilkan di struk).
- Jangan commit kredensial; sesi disimpan sebagai cookie di storage aplikasi.
