# Brand LokalMart — aset & panduan pakai

Kandidat A (turunan langsung dari logo keluarga Pak Karya Bakti / sapaan Namlah).
Palette: **Deep #0C2F21** (latar/aksen) · **Cream #FFFDF7** (wadah) · **Gold #F0B848** (aksen/antena) · **Muted #3D5A47** (subjudul).

## File

| File | Penggunaan |
|------|-----------|
| `lokalmart_icon.png` | Ikon app / avatar / appbar splash (1024×1024, rounded rect deep green) |
| `lokalmart_icon_mono.png` | Versi garis cream untuk latar gelap (splash, halaman loading, watermark) |
| `lokalmart_wordmark.png` | Header / hero customer: ikon + "LokalMart" + tagline "Belanja produk koloni" |
| `lokalmart_stack.png` | Profil, toko marketplace / splash screen (ikon atas, wordmark bawah, tagline rata-tengah) |

## Aturan pakai

1. **Jangan** ganti warna, crop antena, atau ubah proporsi ant smiley.
2. Latar gelap wajib `lokalmart_icon.png` / `_mono.png` — jangan di atas foto ramai.
3. Wordmark pada latar terang hanya `lokalmart_wordmark.png` (deep green); pada latar gelap gunakan mono atau lokal mart_icon terpisah + teks putih.
4. Spacing: minimal 25% padding di sekitar ikon; don't stretch (rasio tetap).
5. Versi master desain resmi PT Lokal Karya Bakti menggantikan file-file ini bila sudah keluar (ganti hanya isi folder `assets/brand/`).

## Status

- Kandidat A dihasilkan otomatis dari `assets/icon/icon.png` (ant Namlah tanpa cap sekolah).
- Review owner diperlukan sebelum jadi kanonis (warna, antena, tagline).
- Bila approved → switch `pubspec.yaml` `flutter_launcher_icons`/`flutter_native_splash` ke ikon ini; web manifest menyesuaikan (Fase 0 lanjut).
