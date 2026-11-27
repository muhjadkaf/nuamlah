# Panduan Google Flow / Veo + Gemini — Mega Tragedi 3 Bangsa

> Adaptasi dari `00-prompt-pack-ai-video.md` dan 12 file `episodes/ep-XX.md`.
> **Google Flow/Veo dipakai untuk clip gerak; Gemini dipakai untuk menyusun/memperbaiki prompt, masih keyframe, dan mengecek pagar kanon.**
> Semua prompt sudah ditulis dalam **bahasa alami** sesuai cara kerja Flow/Veo, bukan format `STYLE LOCK + ...`.

---

## 1. Alur kerja singkat

1. **Pilih episode** di `episodes/ep-01.md` … `ep-12.md`.
2. **Buat/reference keyframe** dari `keyframes/ep01/prompts-keyframe-ep01.md` (atau Gemini image) → simpan sebagai still 9:16.
3. **Flow / Veo:** buat clip per shot 6–10 detik. Tempel prompt dari kolom *Prompt Google Flow / Veo*. Upload keyframe sebagai reference frame bila tersedia.
4. **Ulangi per shot** dengan seed/reference yang sama. Jangan generate ulang dari nol.
5. **Gemini:** minta variasi prompt, perpendek prompt bila ditolak, dan cek apakah ada klaim kanon yang terlanggar.
6. **Subtitle otomatis:** AI membuat file `.srt` dari VO di `subtitles/ep-XX.srt` (bisa di-regenerate dengan `tools/generate-subtitles.py`).
7. **Editor:** susun clip sesuai urutan shot, rekam voice-over, **import SRT**, lalu tambahkan judul/caption. AI tidak pernah menulis teks di dalam gambar.

---

## 2. Setting dasar di Flow / Veo

| Item | Nilai |
|---|---|
| Aspect ratio | **9:16** (vertikal) |
| Durasi per clip | **6–10 detik** |
| Total episode | **75–90 detik** (7–9 shot) |
| Frame rate | 24fps bisa dipilih; kalau tidak, biarkan default |
| Reference frame | keyframe still shot yang bersangkutan |
| Seed | simpan per karakter/artefak (Adam, Iblis, Qalam, Lauh, ‘Arsy) |
| Teks di gambar | **tidak pernah** — subtitle ada di file `.srt` hasil AI, di-overlay di editor |

**Kalau Flow/Veo menolak prompt panjang:** minta Gemini merangkum menjadi 2–3 kalimat natural: subjek → cahaya → gerak kamera → suasana → "vertical 9:16, no text".

---

## 3. Template prompt natural (untuk Gemini → Flow)

```text
Buat prompt video 9:16, 8 detik, untuk Google Veo. Subjek: [apa yang terlihat]. Cahaya: [sumber & warna]. Kamera: [gerak]. Suasana: [nada]. Hindari: teks, subtitle, logo, takhta, sosok Tuhan, setan bertanduk, adegan pasca-kiamat. Tulis sebagai satu paragraf bahasa alami, tanpa format daftar.
```

Gemini juga bisa dipakai untuk:
- Membuat **3 variasi prompt** per shot tanpa mengubah anchor visual.
- Menyesuaikan VO agar lebih pendek/muda dipahami remaja, tanpa menambah klaim baru.
- Mengecek apakah prompt menyalahi daftar **Pagar kanon** di bawah.

---

## 4. Negative guidance (tempel bila tool menerima)

```text
text, captions, subtitles, watermark, logo, modern city, electricity, guns, throne with a seated figure, God depicted as a person, old man in the sky, anthropomorphic deity, Iblis reconciled or smiling at the end, hellfire consuming the light, equal good-vs-evil dualism, resurrection scene after the Day of Resurrection, western fantasy clichés, low resolution, blurry, distorted hands, extra fingers, flickering artifacts
```

Bila tool tidak punya kolom negatif, tambahkan di akhir prompt: *"Must not contain: teks, takhta, sosok Tuhan, setan bertanduk, rekonsiliasi akhir."*

---

## 5. Continuity anchor cepat

| Elemen | Penampakan tetap |
|---|---|
| Qalam | Pen cahaya tipis, ikat cahaya di ujung seperti mulut terkunci |
| Lauh | Lempengan mutiara putih, tepi yaqut merah, tulisan cahaya berdenyut |
| Adam | Tanah putih/merah/abu/hitam; mata berpendar setelah ruh; cincin tipis |
| Iblis | Api hijau-hitam, bisa menyamar jadi emas, bayangan lebih panjang; **tidak bertobat** |
| ‘Arsy | Permukaan cermin, bukan takhta; kandil menggantung di bawahnya |
| Buih → gunung | Buih berhenti di satu titik bernama Bayt, lalu jadi gunung |

Detail lengkap ada di `00-prompt-pack-ai-video.md` §3.

---

## 6. Pagar kanon — cek sebelum render

- [ ] Tuhan **tidak** muncul sebagai wujud; hanya Firman, hukum, artefak, akibat.
- [ ] ‘Arsy **bukan** takhta/kursi; tidak ada figur duduk.
- [ ] Iblis **tidak bertobat**; makar berlangsung sampai kiamat.
- [ ] **Tidak ada** adegan pasca-kiamat rekaan, hisab detail, atau rekonsiliasi final.
- [ ] Api **menguji**, tidak memusnahkan; bukan dualisme kekuatan setara.
- [ ] Jin berasal dari `نار السموم` (api), bukan asap — asap adalah istilah novel, bukan bahan jin.
- [ ] Umm al-Kitāb/Lauh **tidak berubah**; yang bisa dihapus adalah catatan amal.
- [ ] Hijab **menangguhkan**, bukan jarak jasmani.
- [ ] Ijazah = izin meriwayatkan, bukan kuasa memerintah.
- [ ] Kristal/hologram = **metafora novel**, jangan dibuat benda fisik yang disembah.
- [ ] Semua dialog baru diberi label `(dialog adaptasi)` di naskah episode.
- [ ] Tidak ada teks/subtitle/judul yang dihasilkan AI di dalam gambar.

---

## 7. Peta episode

| Episode | Bab sumber | Book |
|---|---|---|
| E1 | Buku I 1 | Cahaya |
| E2 | Buku I 2 | Cahaya |
| E3 | Buku I 3–5 | Cahaya |
| E4 | Buku I 6–10 | Cahaya |
| E5 | Buku II 1–2 | Api |
| E6 | Buku II 3–4 | Api |
| E7 | Buku II 5–6 | Api |
| E8 | Buku II 7–9 | Api |
| E9 | Buku III 1–2 | Tanah |
| E10 | Buku III 3–4 | Tanah |
| E11 | Buku III 5–7 | Tanah |
| E12 | Buku III 8–9 + surat penutup | Tanah |

---

## 8. Catatan

- Episode 1 memakai 8 shot / 75 detik; E2–E12 memakai 7–9 shot / 75–90 detik.
- Teaser 15/30/60 detik bisa dipotong dari shot yang sudah ada; jangan membuat adegan baru.
- Voice-over direkam terpisah dari video; tempo lambat, jeda sebelum pertanyaan reflektif.
- Subtitle otomatis: format, aturan potong, dan cara regenerate ada di `subtitles/README.md`. Untuk teaser, pakai `subtitles/teaser-15.srt`, `teaser-30.srt`, `teaser-60.srt`.
- Motif suara: drone rendah + lonceng halus setiap denyut cahaya + satu nada api yang tidak pernah selesai.
