# Play Store Listing — Namlah (app.lokalmart.namlah)

Draf listing untuk Google Play Console. Semua teks Bahasa Indonesia.

## Identitas

- **Nama aplikasi**: Namlah — Superapp Koloni
- **Developer**: PT LokalMart (Jember, Jawa Timur)
- **Category**: Business
- **Free / In-app purchases**: Gratis, tanpa pembelian dalam aplikasi
- **Ads**: Tidak ada
- **Content rating**: Everyone (SEMUA tersedia; tidak ada konten dewasa/kekerasan/judi)
- **Target audience**: 18+ (anggota koperasi)

## Teks listing

### Short description (≤80 karakter)
```
Peta koloni, katalog UMKM & komunitas anggota koperasi — semua dalam satu app.
```
76 karakter ✓

### Full description (≤4000 karakter)
```
Namlah adalah superapp koperasi koloni: satu aplikasi untuk anggota, UMKM, Kasir, Surveyor, Kurir, dan Ratu Semut (pengurus koloni).

PETA KOLONI — lihat lokasi UMKM, anggota, dan jalur angkot Jember (12 jalur resmi) langsung di peta. Filter per jenis: UMKM, Kurir, Angkutan, Koloni.

KATALOG KOLONI — produk UMKM terpilih koloni Anda, harga jujur, checkout langsung (COD atau transfer). Pesanan tercatat rapi dan masuk ke pembukuan koloni (Odoo).

KOMUNITAS — kabar koloni, artikel, diskusi, dan pesan langsung antar anggota. Semua tercatat dan bisa dicari lagi.

AKTIVITAS — papan Kanban tugas koloni (Today / This Week / This Month): semua tahu apa yang dikerjakan dan siapa penanggung jawabnya.

AKUN — satu login Portal Odoo untuk seluruh ekosistem koloni. Data lokal bisa dihapus kapan saja.

Kredit data jalur angkot: Wikimedia Commons (ODbL-1.0). Peta: © OpenStreetMap contributors.

Namlah dikembangkan oleh PT LokalMart untuk koperasi-koperasi di Indonesia.
```

## Aset grafis

| Aset | Ukuran | Status |
|---|---|---|
| Ikon aplikasi | 512×512 PNG | ✅ `assets/icon/icon.png` |
| Feature graphic | 1024×500 PNG | ⬜ perlu dibuat (semut + wordmark di atas deep green) |
| Screenshot phone (≥2, idealnya 6) | 1080×1920+ | ⬜ screenshot: Login, Peta, Katalog, Keranjang, Komunitas, Aktivitas |
| Splash (Android 12) | — | ✅ di-generate `flutter_native_splash` |

## Formulir konsol

### Data Safety
- Apakah app mengumpulkan/membagikan data? → Ya, mengumpulkan **nama & email login (Portal Odoo)** dan **pesan yang dikirim user**. Semua tersimpan di server Odoo milik koperasi (Indonesia), dipakai hanya untuk menjalankan layanan koloni, tidak dijual, tidak untuk iklan.
- Enkripsi in-transit: Ya (HTTPS/TLS 1.2+).
- Pengguna bisa meminta penghapusan data: Ya (Akun → Hapus data lokal; penghapusan server-side via Ratu/pengurus koperasi; atau WhatsApp pengurus).

### Content rating
Semua jawaban "Tidak" kecuali: berisi **teks user-generated** (pesan komunitas) dan **koneksi internet**. Rating: Everyone.

### Target API
`flutter.targetSdkVersion` (Flutter terkini) = terbaru yang disyaratkan Play.

## Alur rilis

1. **Internal testing** — tim LokalMart (≤100 tester)
2. **Closed testing** — WAJIB ≥12 tester aktif selama ≥14 hari (akun developer personal baru) — gunakan 11 anggota Kaliwates + Ratu
3. **Production** — staged rollout 20% → 50% → 100%

## Checklist sebelum submit

- [ ] Keystore di-backup ke password manager (hilang = app tak bisa pernah di-update)
- [ ] `versionCode` di pubspec naik tiap upload (`0.1.0+1` → `0.1.1+2` …)
- [ ] `flutter build appbundle --release` hijau
- [ ] Screenshot final (portrait, tanpa notch overlap)
- [ ] Privacy policy URL publik (tambahkan halaman `/privasi` di namlah-superapp)
- [ ] Video preview (opsional, attach YouTube)
