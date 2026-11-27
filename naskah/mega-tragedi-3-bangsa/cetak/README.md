# Edisi Cetak — Mega Tragedi 3 Bangsa

PDF lengkap ketiga buku, ukuran **A5**, dengan gaya yang serasi:

| Buku | File | Halaman | Isi |
|---|---|---:|---|
| I — Cahaya | `buku-1-cahaya.pdf` | 65 | 10 bab + surat Buku I |
| II — Api | `buku-2-api.pdf` | 60 | 9 bab + surat Buku II |
| III — Tanah | `buku-3-tanah.pdf` | 60 | 9 bab + surat penutup trilogi |

## Isi tiap buku

- Cover vektor bertema sesuai buku (Qalam–Lauh / dua telinga hati–api / cincin–‘Arsy-cermin)
- Halaman judul dan daftar isi
- Semua bab + Lembar Arsip di akhir tiap bab
- Surat untuk pembaca + halaman kolofon

## File

| File | Fungsi |
|---|---|
| `buku-1-cahaya.pdf`, `buku-2-api.pdf`, `buku-3-tanah.pdf` | Hasil cetak siap pakai |
| `buku-*.html` | Sumber HTML yang dipakai Chromium |
| `cover-buku-*.svg` | Cover vektor, bisa dipakai ulang untuk ebook/thumbnail |
| `build-buku-1.py` | Menyusun HTML Buku I |
| `build-edisi-cetak.py` | Menyusun sekaligus render PDF Buku II–III |

## Cara regenerate

Buku I:

```bash
cd naskah/mega-tragedi-3-bangsa/cetak
python3 build-buku-1.py
chromium --headless --disable-gpu --no-sandbox --no-pdf-header-footer \
  --virtual-time-budget=8000 \
  --print-to-pdf=buku-1-cahaya.pdf buku-1-cahaya.html
```

Buku II dan III (sekaligus):

```bash
python3 build-edisi-cetak.py --book 2 3
```

Satu buku saja:

```bash
python3 build-edisi-cetak.py --book 2
```

Perubahan pada `buku-*/bab-*.md` atau `surat-untuk-pembaca.md` akan ikut masuk setelah build dijalankan ulang.

## Catatan desain

- Ketiga buku memakai CSS yang sama: Liberation Serif untuk tubuh teks, Noto Naskh Arabic untuk frasa Arab.
- Cover memakai motif yang berbeda tapi satu keluarga: garis cahaya, lempengan mutiara, yaqutah merah, dua telinga hati, api hijau-hitam, cincin, dan ‘Arsy-cermin.
- Tidak ada takhta, wujud Tuhan, atau setan bertanduk di cover maupun isi.
- Lembar Arsip sengaja disimpan di edisi cetak sebagai catatan sumber, dengan ukuran lebih kecil agar tidak mengganggu prosa.
