# Prompt Pack AI Video — Mega Tragedi 3 Bangsa

> Versi 1.0 · Format **short 60–90 detik**, vertikal 9:16, AI/animasi.
> Bahan cerita: 28 bab + 3 surat di `buku-1-cahaya/`, `buku-2-api/`, `buku-3-tanah/`.
> **Pagar:** semua pilihan warna, kamera, dan gerak di sini adalah *keputusan adaptasi*, bukan klaim literal naskah. Tuhan tidak pernah divisualisasikan sebagai wujud; Ia hanya Firman, hukum, artefak, dan akibat. Iblis tidak bertobat. Tidak ada adegan pasca-kiamat rekaan.

---

## 0. Cara pakai

1. Setiap *shot* dirancang **6–10 detik**. 7–9 shot = 60–90 detik.
2. Susun prompt: **STYLE LOCK → SHOT → NEGATIVE LOCK → negatif khusus shot**.
3. Pakai **seed tetap** per karakter/artefak agar konsisten antar-shot. Catat seed di production sheet.
4. **Jangan meminta AI menulis teks di gambar.** Subtitle dibuat otomatis sebagai file `.srt` dari voice-over (lihat `subtitles/`), lalu di-overlay di editor; judul dan caption juga ditambahkan di editor.
5. Dialog/voice-over direkam terpisah; AI hanya menghasilkan gambar gerak.
6. Bila tool video-mu tidak menerima negative prompt, taruh kalimat negatif di akhir prompt dengan awalan *"must not contain:"*.

---

## 1. STYLE LOCK — tempel di awal setiap prompt

```text
vertical 9:16, 1080x1920, cinematic stylized animation, 24fps, 6-second clip,
soft volumetric light, shallow depth of field, painterly texture,
palette: pearl white, warm gold, red yaqut, cool ash grey, poisonous green-black fire,
clean minimal composition, no on-screen text, no watermark, no logo, no subtitles,
not photorealistic, no modern objects, no throne imagery
```

---

## 2. NEGATIVE LOCK — tempel di akhir setiap prompt

```text
text, captions, subtitles, watermark, logo, modern city, electricity, guns,
throne with a seated figure, God depicted as a person, old man in the sky,
anthropomorphic deity, Iblis reconciled or smiling at the end,
hellfire consuming the light, equal good-vs-evil dualism,
resurrection scene after the Day of Resurrection, western fantasy clichés,
low resolution, blurry, distorted hands, extra fingers, flickering artifacts
```

---

## 3. Continuity anchor — kunci visual antar-episode

| Elemen | Anchor visual | Sumber | Jangan |
|---|---|---|---|
| **Adam sebelum ruh** | Patung tanah putih/merah/abu/hitam, diam 40 tahun, tanpa bayangan | `J11A:40–43` | Raksasa, otot pahlawan, rambut putih panjang |
| **Adam setelah ruh** | Permukaan tanah tetap, mata berpendar cahaya, cincin tipis di jari | `J11A:43–45` | Tubuh transparan seperti hantu |
| **Hawwa’** | Berdiri sejajar dengan Adam, bukan dari tulang yang merendahkan | `J11A:47`, `J57:172` | Bayangan yang mengikuti dari belakang seperti ekor |
| **Iblis/al-Ḥārith** | Api hijau-hitam; bisa menyamar jadi cahaya emas; bayangan lebih panjang dari tubuh | `J11A:48,66` | Setan bertanduk merah, tertawa kemenangan final |
| **Qalam** | Pen cahaya tipis, menulis di udara, ikat cahaya di ujung sebagai "mulut terkunci" | `J54:368,372` | Pena bulu kayu, tinta hitam |
| **Lauh** | Lempengan mutiara putih, sampul yaqutah merah, tulisan cahaya berdenyut | `J54:376–377` | Buku kertas, meja, perpustakaan |
| **‘Arsy** | Permukaan cermin memuat bayangan segala ciptaan | `J55:42` | Takhta, kursi, figur duduk |
| **Cincin Adam** | Cincin cahaya ramping, melingkar sebelum sempat dipamerkan | `J11A:44` | Cincin sihir bercahaya biru menyala |
| **Tenda cahaya** | Kanvas cahaya dari tenda surga, 70.000 titik malaikat di dalamnya | `J11A:104,210` | Tenda kain biasa |
| **Hajar Aswad** | Yaqutah merah di sisi ‘Arsy, lalu batu di tangan Adam | `J11A:105,212–215` | Batu hitam biasa sejak awal |
| **Kandil** | Pelita kecil menggantung di bawah ‘Arsy | `J58:32` | Lampu minyak modern |

---

## 4. Tujuh hukum → grammar kamera

| Hukum | Aturan visual | Gerak kamera | Fragmen prompt |
|---|---|---|---|
| 1. Satu sumber, banyak pantulan | Satu cahaya memantul di banyak permukaan; benda tidak bertambah | Orbit lambat atau *slow push-in* | `one light source, many reflections, reflections multiply but object stays one` |
| 2. Niat menentukan arah | Arah pandangan mengubah arah cahaya sebelum tubuh bergerak | Tilt mengikuti tatapan | `light bends toward the gaze before the body moves` |
| 3. Api menguji, tidak memusnahkan | Api hanya *rim light* di tepi cahaya, tidak memakannya | Push-in ke tepi api | `green-black fire as rim light, testing not consuming, no burning paper` |
| 4. Dua register | Lapis yang bergerak vs lapis yang diam, satu frame | Split-focus / overlay halus | `two layers in one frame: moving script above, still pearl below` |
| 5. Hijab menangguhkan | Tabir transparan antara obat dan penyakit | Parallax lewat tabir | `veil between two glows, near glow reaches, far glow waits` |
| 6. Takaran | Partikel keluar dalam garis ukuran yang teratur | Dolly keluar memperlihatkan pola | `particles flow in measured lines, invisible ruler, no chaos` |
| 7. Saling mengalahkan | Latar depan menguasai latar belakang, lalu dikalahkan | Whip-pan terkendali | `foreground shadow overpowering background light, then reverses` |

---

## 5. Shot recipe berulang

### R1 — Sunyi pra-alam
```text
STYLE LOCK + empty void, no sky, no horizon, no night, no water, no mountain,
no ground, one pearl glow suspended without visible source, nothing drifts,
slow push-in 5%, absolute stillness + NEGATIVE LOCK
```
**VO:** "Tidak ada langit. Tidak ada hijab. Tidak ada malam." · Anchor `J54:27`

### R2 — Firman `kun`
```text
STYLE LOCK + two calligraphic light strokes كن فيكون appearing without a speaker,
reality unfolding outward like ripples on invisible glass, no figure, no mouth,
35mm lens, gentle expansion + NEGATIVE LOCK
```
**VO:** "Jadilah. Maka jadilah." · Anchor `J54:32`

### R3 — Qalam menulis
```text
STYLE LOCK + thin pen of light writing one unbroken luminous line across air,
white-light ink, no hand visible, thin luminous band sealing the tip like a locked mouth,
macro close-up, 6s + NEGATIVE LOCK
```
**VO:** "Apa yang telah ada dan apa yang masih berjalan sampai hari kiamat." · Anchor `J54:368,372`

### R4 — Qalam tersungkur
```text
STYLE LOCK + pen of light bowing downward before any ground exists,
no body, no face, bow creates the first hint of direction, warm gold bloom,
slow tilt down + NEGATIVE LOCK
```
**VO:** "Sebelum ada tanah, pen itu sudah tahu ke mana menunduk." · Anchor `J54:66`

### R5 — Air–angin–asap
```text
STYLE LOCK + clear water surface trembling, an invisible hand of wind shaking it,
three separations at once: vapour rising, sediment settling, foam floating,
air turns to fire briefly then cools to vapour, measured motion + NEGATIVE LOCK
```
**VO:** "Uap naik, tanah mengendap, buih mengapung." · Anchor `J54:100`, `TP:16`

### R6 — Buih jadi gunung
```text
STYLE LOCK + foam gathering at one luminous point called Bayt,
foam hardening into a single mountain, land unfolding outward from beneath it,
slow dolly out, no crowd, no construction tools + NEGATIVE LOCK
```
**VO:** "Gunung bukan tumbuh; ia buih yang disuruh berhenti." · Anchor `J54:206–210`

### R7 — Kota tanpa matahari
```text
STYLE LOCK + two distant cities behind an invisible Qāf boundary,
iron walls, twelve thousand golden gates suggested by repeating points of light,
inhabitants living in divine light with no sun in frame, calm not triumphant,
wide slow pan + NEGATIVE LOCK
```
**VO:** "Mereka hidup dalam cahaya tanpa matahari." · Anchor `J54:325–326,334–336`

### R8 — Patung yang diintip
```text
STYLE LOCK + motionless clay figure, four earth tones, forty years of stillness shown by
dust settling and light changing without the figure moving,
green-black flame passing once through the frame without touching,
slow orbit + NEGATIVE LOCK, must not contain: smiling statue
```
**VO:** "Tubuh yang belum bernyawa sudah dikunjungi." · Anchor `J11A:43`

### R9 — Bersin & cincin
```text
STYLE LOCK + clay figure's eyes open, a single breath, a small sneeze of light,
gratitude blooms before complaint, thin ring of light closing around one finger,
close-up then pull back + NEGATIVE LOCK
```
**VO:** "Suara pertama dari Tanah adalah syukur." · Anchor `J11A:43,44`

### R10 — Sujud & qiyās
```text
STYLE LOCK + rows of angels placing foreheads to earth, not worshipping the figure,
green-black fire standing apart, refusing with the logic of comparison,
the fire's own reflection shows it worshipping itself, controlled tilt + NEGATIVE LOCK
```
**VO:** "Ia menyembah dirinya sendiri." · Anchor `J11A:62,68`

### R11 — Tanda hitam
```text
STYLE LOCK + dark mark on a clay face, tears carving bright lines,
a single prayer-wash of light removing the mark but leaving the memory,
no eraser, no magic sparkle, close-up + NEGATIVE LOCK
```
**VO:** "Yang berubah bukan jejaknya, melainkan arahnya." · Anchor `J11A:86–87`

### R12 — Dua telinga hati
```text
STYLE LOCK + translucent heart with two listening apertures,
one aperture receiving golden angel-light, the other receiving green-black whisper,
both taking turns, no swords, no battlefield, macro + NEGATIVE LOCK
```
**VO:** "Dua telinga bergantian memerintah." · Anchor `J60:81`, `J67:110`

### R13 — Sebelas simpul
```text
STYLE LOCK + eleven knots of thread suspended in a dark well,
water below reflects a reversed eye, golden healing light entering from above,
knots loosen but the water stays ordinary, top-down slow descent + NEGATIVE LOCK
```
**VO:** "Sihir membalik penglihatan, bukan hakikatnya." · Anchor `J60:39–48`

### R14 — ‘Arsy-cermin
```text
STYLE LOCK + vast pearl-red mirror surface holding tiny reflections of all creation,
no seated figure, no throne, kandil lamps hanging beneath,
slow pull-back revealing one point contains the whole, final golden pulse + NEGATIVE LOCK
```
**VO:** "Satu titik memuat seluruhnya." · Anchor `J55:42`, `J58:32`

---

## 6. Episode 01 — `Kun Fayakūn` (75 detik)

> Voice-over dibaca datar, reflektif, tanpa dramatis berlebihan. Teks judul ditambahkan di editor.

| # | Durasi | Prompt inti (STYLE + ... + NEGATIVE) | Gerak | Voice-over |
|---|---:|---|---|---|
| 1 | 0–9s | `empty void, no sky, no hijab, no night, no sea, no mountain, no earth, one pearl glow without source, nothing drifts` | Slow push-in 5% | "Tidak ada langit. Tidak ada hijab. Tidak ada malam." |
| 2 | 9–17s | `two calligraphic light strokes كن فيكون without speaker, ripples on invisible glass, gold-white expansion` | Gentle expand | "Jadilah. Maka jadilah." |
| 3 | 17–26s | `pearl-white tablet, red yaqut border, luminous script pulsing 360 times, reflections multiply, tablet stays one` | Orbit lambat | "Dipandang tiga ratus enam puluh kali, dan tetap satu." |
| 4 | 26–35s | `thin pen of light writing one unbroken line across air, white ink, luminous band sealing its tip, no hand` | Macro push-in | "Apa yang telah ada dan apa yang masih berjalan sampai hari kiamat." |
| 5 | 35–44s | `pen of light bowing before any ground exists, no body, no face, first hint of direction, warm bloom` | Tilt ke bawah | "Sebelum ada tanah, pen itu sudah tahu ke mana menunduk." |
| 6 | 44–53s | `far edge of frame: green-black flame flickers once then vanishes, light stream continues unaffected, not yet a character` | Static, sedikit vignette | "Di ujung jauh ketaatan, kelak ada yang menolak arah." |
| 7 | 53–63s | `one light line, one pearl tablet, one pen in minimal triangular composition, slow dolly out` | Dolly out | "Satu Firman, satu Lauh, satu Qalam." |
| 8 | 63–75s | `same void, faint 360 pulse, leave empty negative space in center for title added in editor` | Hold + fade | "Kun Fayakūn. Buku Cahaya." |

**Negatif khusus Episode 1:** `throne, seated deity, old man, written title inside image, visible narrator, Iblis fully formed, fire consuming the light`.

**Transisi:** *soft cut* antar-shot 1–7; shot 8 fade ke hitam selama 1 detik. **Sound motif:** drone rendah + satu lonceng halus setiap kali tulisan cahaya berdenyut.

---

## 7. Teaser promosi 30 detik — 3 hook

### Hook A — Pertanyaan
| Detik | Prompt inti | Teks di editor |
|---:|---|---|
| 0–4 | Style lock + void + pearl glow | "Kalau semuanya sudah tertulis…" |
| 4–10 | Qalam menulis satu garis tak terputus | "…apa yang masih bisa kau pilih?" |
| 10–18 | Lauh berdenyut 360×, tetap satu | "Satu catatan. Dua lapis." |
| 18–24 | Ujung frame: api hijau-hitam sekilas | "Dan satu arah yang menolak." |
| 24–30 | Judul di editor + pulse | "Buku Cahaya — segera." |

### Hook B — Sujud Qalam
| Detik | Prompt inti | Teks di editor |
|---:|---|---|
| 0–5 | Pen cahaya menulis | "Ilmu menulis sebelum mengajar." |
| 5–12 | Pen tersungkur tanpa tanah | "Ilmu tunduk lebih dulu." |
| 12–20 | Lauh memantulkan 360 cahaya | "Satu sumber, banyak pantulan." |
| 20–30 | Void + judul | "Mega Tragedi 3 Bangsa." |

### Hook C — Tensi gelap
| Detik | Prompt inti | Teks di editor |
|---:|---|---|
| 0–6 | Cahaya mengalir tenang | "Ketaatan paling awal." |
| 6–14 | Api hijau-hitam di ujung jauh | "Sebelum ada suara, sudah ada penolakan." |
| 14–22 | Patung tanah diam | "Sebelum bernyawa, sudah dikunjungi." |
| 22–30 | Cincin cahaya di jari | "Dan ujiannya diwariskan." |

---

## 8. Catatan produksi

- **Seed lock:** simpan seed untuk Adam, Iblis, Qalam, Lauh, ‘Arsy di satu sheet. Jangan generate ulang dari nol tiap episode.
- **Subtitle:** dibuat otomatis dari VO menjadi `subtitles/ep-XX.srt` (AI), lalu di-import ke editor. Jangan minta Flow/Veo menulis teks di gambar. Font sans-serif tipis, putih, posisi bawah aman untuk 9:16.
- **Voice-over:** satu narator untuk seluruh serial; tempo lambat, jeda sebelum pertanyaan reflektif.
- **Musik:** drone rendah + lonceng 360 pulse + satu nada api hijau-hitam yang tidak pernah selesai (tidak ada resolusi final).
- **Kanon tambahan:** bila ada dialog baru, tandai di naskah sebagai *dialog adaptasi*, bukan frasa sumber.
- **Tidak dibuat:** adegan pasca-kiamat rekaan, hisab detail, Iblis bertobat, ‘Arsy sebagai takhta, Tuhan berwujud.

---

## 9. Kalau mau lanjut

Saya bisa buatkan, sesuai permintaan:
1. **Shot list 12 episode** (4 per buku) dengan VO lengkap.
2. **Keyframe still** untuk 8 shot Episode 1 (saya generate gambarnya, lalu kamu pakai sebagai referensi video).
3. **Prompt pack dalam bahasa Inggris + versi ringkas** untuk tool yang sensitif token.
4. **Caption & thumbnail A/B test** untuk teaser di atas.
