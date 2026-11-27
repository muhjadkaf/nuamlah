# Edisi Cetak — Buku I: Cahaya

PDF lengkap Buku pertama trilogi **Mega Tragedi 3 Bangsa**, ukuran **A5**, 65 halaman.

## Isi

- Cover bergaya Qalam–Lauh–yaqutah (`cover-buku-1.svg`)
- Halaman judul
- Daftar isi
- 10 bab + Lembar Arsip di akhir tiap bab
- Surat untuk pembaca yang belum pernah belajar metafisik
- Halaman kolofon

## File

| File | Fungsi |
|---|---|
| `buku-1-cahaya.pdf` | Hasil cetak siap pakai |
| `buku-1-cahaya.html` | Sumber HTML yang dipakai Chromium |
| `cover-buku-1.svg` | Cover vektor, bisa dipakai ulang untuk ebook/thumbnail |
| `build-buku-1.py` | Menyusun HTML dari 10 file bab + surat |

## Cara regenerate

```bash
cd naskah/mega-tragedi-3-bangsa/cetak
python3 build-buku-1.py
chromium --headless --disable-gpu --no-sandbox --no-pdf-header-footer \
  --virtual-time-budget=8000 \
  --print-to-pdf=buku-1-cahaya.pdf buku-1-cahaya.html
```

Perubahan pada `buku-1-cahaya/bab-*.md` atau `surat-untuk-pembaca.md` akan ikut masuk setelah perintah di atas dijalankan ulang.

## Catatan desain

- Cover memakai satu garis cahaya (Qalam), lempengan mutiara (Lauh), dan yaqutah merah — bukan takhta, bukan wujud Tuhan, bukan setan bertanduk.
- Tipografi: Liberation Serif untuk tubuh teks, Noto Naskh Arabic untuk frasa Arab.
- Lembar Arsip sengaja disimpan di edisi cetak sebagai catatan sumber, dengan ukuran lebih kecil agar tidak mengganggu prosa.
