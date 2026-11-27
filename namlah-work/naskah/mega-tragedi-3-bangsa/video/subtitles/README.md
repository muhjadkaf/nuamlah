# Subtitle Otomatis — Mega Tragedi 3 Bangsa

> Subtitle dibuat **otomatis oleh AI dari voice-over** yang sudah ada di `../episodes/ep-XX.md`, kemudian disimpan sebagai file `.srt`.
> Teks subtitle **tidak digenerate di dalam gambar** oleh Flow/Veo — itu masih lebih aman untuk kualitas huruf. File SRT ini di-overlay/burn-in di editor secara otomatis.

---

## 1. Format yang dipakai

- Format: **SubRip (.srt)**, UTF-8, satu blank line antar-cue.
- Penomoran: `1`, `2`, `3`, … berurutan per episode.
- Timestamp: `HH:MM:SS,mmm --> HH:MM:SS,mmm`.
- Bahasa: Indonesia, sama persis dengan VO di shot list (ditandai kutipan, tanpa tanda kutip di SRT).
- Nama file: `ep-01.srt` … `ep-12.srt`, plus `teaser-15.srt`, `teaser-30.srt`, `teaser-60.srt`.

## 2. Aturan potong kalimat

1. Ambil VO dari kolom **Voice-over** pada tabel shot list.
2. Potong di batas kalimat (`.` `!` `?`), lalu batas klausa (`,` `;` `:`), baru kata bila masih terlalu panjang.
3. Maksimal **42 karakter per baris subtitle** supaya nyaman dibaca di layar 9:16.
4. Bagi durasi shot secara proporsional terhadap panjang tiap potongan; cue terakhir ditutup tepat di detik akhir shot.
5. Dilarang mengubah kata, menambah klaim baru, atau memasukkan sitasi `Jxx:nn` ke subtitle.
6. Untuk Episode 12, dua cue terakhir harus berurutan:
   - `Makar berlangsung sampai kiamat; kristal tetap utuh karena hukumnya tidak berubah.`
   - `Jejak apa yang hari ini kau serahkan kepada orang lain?`

## 3. Contoh

```srt
1
00:00:00,000 --> 00:00:03,300
Tidak ada langit. Tidak ada hijab.

2
00:00:03,300 --> 00:00:06,600
Tidak ada malam.
```

## 4. Cara regenerate otomatis

Dari root repo:

```bash
python3 naskah/mega-tragedi-3-bangsa/video/tools/generate-subtitles.py --all
```

Atau satu episode:

```bash
python3 naskah/mega-tragedi-3-bangsa/video/tools/generate-subtitles.py --episode 03
```

Script membaca `episodes/ep-XX.md`, mengambil kolom **Detik** dan **Voice-over**, lalu menulis ulang `subtitles/ep-XX.srt`. Jalankan lagi setelah mengubah VO.

## 5. Alur di editor

1. Import `ep-XX.srt` ke editor.
2. Pastikan font sans-serif tipis, putih, dengan bayangan gelap tipis.
3. Posisi aman: bawah frame, sekitar 12–18% dari tinggi layar, jangan menutup subjek utama.
4. Judul episode ditambahkan terpisah di awal/akhir; tidak ikut di SRT.
5. Burn-in/subtitle hard atau soft tergantung platform; untuk Shorts/Reels sebaiknya **hard subtitle**.

## 6. Prompt Gemini bila ingin subtitle dibuat ulang

```text
Buat file SRT dari voice-over episode ini. Potong maksimal 42 karakter per cue, potong di batas kalimat/klausa, bagi durasi proporsional dalam rentang detik tiap shot. Teks harus sama persis dengan VO, tanpa sitasi, tanpa teks tambahan. Format: nomor, HH:MM:SS,mmm --> HH:MM:SS,mmm, teks, baris kosong.
```
