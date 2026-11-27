---
course_id: MTH-01
title: Matematika untuk Sains
template: TEMPLATE-KANONIK v1.0.0
template_version: "1.0.0"
schema_version: 1.0.0
chapter_count: 5
lesson_count: 15
total_duration_min: 113
language: id
gamification: karma
capstone: [17, 18, 19, 20]
x-mastery-note: "mastery_weight per lesson 0 < w ≤ 1; normalisasi bobot per Chapter dan Challenge Set mengikuti TEMPLATE-KANONIK §8.2."
---

# MTH-01 — Matematika untuk Sains

> Rumah tunggal untuk notasi, aljabar, dimensi majemuk, geometri, laju, dan vektor. SCI-00 memiliki kebiasaan audit; PHY-01 sampai PHY-03 hanya melakukan `refresh`, bukan menambah mastery ganda.

## 0. Konvensi penulisan (TEMPLATE-KANONIK v1.0.0)

Field wajib per lesson: `id`, `course_id`, `chapter`, `lesson_type`, `objectives`, `prerequisites`, `blocks[]`, `questions[]`, `hints[][]`, `feedback_map`, `explanation_steps[]`, `cfu`, `tags`, `estimated_seconds`, `difficulty`, `unit`, `image.alt_text`, `mastery_weight`, `template_version`. Field permintaan penulis di luar skema v1.0.0 memakai prefiks `x-`: `x-maps_to` dan `x-if_not_mastered`.

- **Satu layar = satu ide = satu keputusan.** Prediksi arah mendahului hitungan.
- `lesson_type` kanonik: `concept`, `simulation`, `worked_example`, `prediction`, `challenge`, `review`.
- Feedback **reason-first**: alasan → bukti → koreksi arah → hasil → ajakan lanjut.
- H1 pertanyaan tanpa rumus, H2 rumus tanpa hasil, H3 langkah terakhir tanpa opsi; tiap hint `−5 karma`.
- Skor: first-try `1`, H1 `0,7`, H2 `0,5`, H3/pembahasan `0,3`, tiga gagal `0`. Maksimal 3 attempt per soal.
- CFU lolos `≥ 0,55`; lanjut Chapter `m_eff ≥ 0,70`; sertifikat `≥ 0,80` plus dua konteks berbeda.
- Satu-satunya angka gamification adalah **karma Odoo**. Tidak ada variabel skor gamification lokal.

**Data kanonik capstone:** **17 → 50,3 mV**; **18 → 2,0 V dan 0,40 A**; **19 → 0,50 A ke bawah** (`F/L` dalam **N/m**); **20 → 550 V dan 0,80 A**. Angka lain di simulasi adalah turunan langsung dan diberi label latihan, bukan jawaban capstone baru.

**Rantai audit 4-langkah:** ubah ke SI → prediksi arah dan orde → hitung berantai sambil membatalkan satuan → tutup dengan kekekalan dan cek silang.

---

## Chapter 1 — Bilangan & Estimasi

### MTH-01-C1-L01 — Berapa angka yang boleh kamu tulis?

| Field | Isi |
|---|---|
| `id` | `mth-01-c1-l01` |
| `chapter` | `1. Bilangan & Estimasi` |
| `lesson_type` | `concept` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menulis `50,3 mV` sebagai `5,03 × 10⁻² V` dan membulatkan 3 angka signifikan, minimal 4 dari 5 item benar. |
| `duration_min` / `estimated_seconds` | 7′ / 420 |
| `prerequisites` | Pangkat sepuluh negatif; perkalian desimal |
| `difficulty` | `easy` |
| `unit` | `V` |
| `image.alt_text` | "Tanpa diagram. Meteran angka signifikan menyorot nol yang tidak dihitung dan nol yang dihitung." |
| `tags` | `notasi-ilmiah`, `angka-signifikan`, `pembulatan`, `si` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 17, 18, 19, 20 |
| `x-if_not_mastered` | Membiarkan `50,3 × 10⁻³ V` sebagai akhir; menghitung nol depan sebagai angka signifikan. |

**Blok:** `stimulus` → `idea` → `contrast` → `cfu`.

**Aktivitas / simulasi.** Kartu angka dibalik: `0,0004 ↔ 4 × 10⁻⁴`, `2,513 × 10⁻³ H ↔ 2,513 mH`, `50,3 mV ↔ 5,03 × 10⁻² V`. Siswa menggeser pembulatan 2, 3, 4 angka signifikan.

**Soal formatif (`questions[]`).**
1. `numeric_unit` — Tulis `50,3 mV` dalam volt memakai notasi ilmiah. *(`5,03 × 10⁻²`, `V`.)*
2. `mcq` — Berapa angka signifikan `0,4 × 10⁻⁷`? **A 1** · B 2 · C 4 · D 7.

**Hints (`hints[][]`).** H1 *"Nol di depan koma dihitung atau tidak?"* → H2 *"Pindahkan titik desimal sampai satu angka di depan koma."* → H3 *"Hitung hanya angka bukan nol beserta angka antara dua nol yang dihitung."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Notasi ilmiah memindahkan pangkat, dan nol di depan bukan angka signifikan."* `unit_error`: *"Angkanya mendekat, tapi mV harus diubah ke V dengan faktor `10⁻³`."* `arithmetic`: *"Rumusnya pas. Hitung ulang jumlah angka signifikannya."*

**Explanation stepper (`explanation_steps[]`).** (1) Tulis satuan asal. (2) Terapkan faktor `10⁻³`. (3) **Cek cepat:** `5,03 × 10⁻² V = 50,3 mV`.

**CFU (`cfu`).** `question_id: mth01-c1-l01-cfu`; prompt *"Berapa angka signifikan 0,0004?"*; expected *"Satu"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: geser_meteran`.

---

### MTH-01-C1-L02 — Seberapa jauh dari puluhan ke ratusan?

| Field | Isi |
|---|---|
| `id` | `mth-01-c1-l02` |
| `chapter` | `1. Bilangan & Estimasi` |
| `lesson_type` | `prediction` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menentukan pangkat hasil kali dalam ≤20 detik tanpa kalkulator, pada 3 konteks. |
| `duration_min` / `estimated_seconds` | 6′ / 360 |
| `prerequisites` | `mth-01-c1-l01` |
| `difficulty` | `easy` |
| `unit` | null |
| `image.alt_text` | "Tangga pangkat sepuluh dari 10 pangkat minus tiga sampai 10 pangkat dua dengan tiga penanda kesalahan." |
| `tags` | `orde-besaran`, `estimasi`, `pembulatan` |
| `mastery_weight` | 0,8 |
| `x-maps_to` | 17, 18, 20 |
| `x-if_not_mastered` | Menunggu kalkulator; salah pangkat saat mengalikan 10; tidak menyadari konversi cm menggeser pangkat. |

**Blok:** `stimulus` → `prediction` → `answer_reveal` → `cfu`.

**Aktivitas / simulasi.** Tangga pangkat `10⁻³ … 10²`. Siswa membulatkan `0,4 × 0,50 × 10 ≈ 2` dan menaikkan token ke `10⁰`. Tombol **Penalti pangkat** menyorot `0,02` dan `200` sebagai kesalahan dua pangkat.

**Soal formatif (`questions[]`).**
1. `mcq` — Orde `0,4 × 0,50 × 10`? **A `10⁰`** · B `10⁻²` · C `10²` · D `10³`.
2. `short_reasoning` — Mengapa 200 bukan orde yang masuk akal? *Rubric: "pembulatan", "pangkat", "dua".*

**Hints (`hints[][]`).** H1 *"Faktor mana yang bisa dibulatkan ke satu angka?"* → H2 *"Bulatkan dulu tiap faktor."* → H3 *"Hasil kasar sekitar dua."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Pembulatan memberi pangkat nol, bukan dua tingkat di atasnya."* `arithmetic`: *"Rumus pas, tapi perkalian kasarnya meleset. Coba lagi."* `reasoning_incomplete`: *"Angka benar. Tambahkan alasan mengapa pangkatnya tidak bisa dua tingkat lebih tinggi."*

**Explanation stepper (`explanation_steps[]`).** (1) Bulatkan. (2) Kalikan kasar. (3) **Cek cepat:** dua pilihan ekstrem gugur.

**CFU (`cfu`).** `question_id: mth01-c1-l02-cfu`; prompt *"Orde 0,4 × 0,50 × 10?"*; expected *"10⁰"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: kunci_ulang`.

---

### MTH-01-C1-L03 — Bolehkah simbol dipindah sebelum nilainya diketahui?

| Field | Isi |
|---|---|
| `id` | `mth-01-c1-l03` |
| `chapter` | `1. Bilangan & Estimasi` |
| `lesson_type` | `simulation` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa mengisolasi variabel dan substitusi berantai pada 4 dari 5 persamaan, termasuk `L = μ₀N²A/ℓ` dan `k = Nₛ/Nₚ`. |
| `duration_min` / `estimated_seconds` | 7′ / 420 |
| `prerequisites` | `mth-01-c1-l01`; aljabar dasar |
| `difficulty` | `medium` |
| `unit` | `H` |
| `image.alt_text` | "Balok persamaan L sama mu-nol N kuadrat A dibagi ell dengan balok A yang bisa diseret ke sisi kiri." |
| `tags` | `aljabar`, `substitusi`, `isolasi-variabel`, `rumus` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 17, 20 |
| `x-if_not_mastered` | Membagi dengan `N` padahal `N²`; memindah simbol tanpa membalik operasi. |

**Blok:** `stimulus` → `simulation` → `guided_question` → `cfu`.

**Aktivitas / simulasi.** Balok `L = μ₀N²A/ℓ` diseret menjadi `A = L·ℓ/(μ₀N²)`. Panel **jejak substitusi** menyimpan tiap penggantian simbol dengan angka bersatuan. Prediksi: *"Kalau N digandakan, L berubah berapa kali?"*

**Soal formatif (`questions[]`).**
1. `short_reasoning` — Isolasi `A` dari `L = μ₀N²A/ℓ`. *Rubric: "ℓ", "N kuadrat", "bagi".*
2. `mcq` — Dari `k = Nₛ/Nₚ`, `Vₛ = ?` **A `Vₚ/k`** · B `Vₚ + k` · **C `k·Vₚ`** · D `k/Vₚ`.

**Hints (`hints[][]`).** H1 *"Operasi apa yang mengunci A?"* → H2 *"Kalikan kedua ruas dengan ℓ."* → H3 *"Bagi dengan `μ₀N²`, bukan `μ₀N`."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! A terisolasi setelah membalik perkalian dan pembagian dengan benar."* `prerequisite_gap`: *"Kita lewati prasyarat dulu: aturan memindah simbol. Ambil 2 menit di kartu aljabar."* `arithmetic`: *"Rumus pas, tapi pangkat N tertukar."*

**Explanation stepper (`explanation_steps[]`).** (1) Kalikan dengan `ℓ`. (2) Bagi dengan `μ₀N²`. (3) **Cek cepat:** satuan kanan kembali `m²`.

**CFU (`cfu`).** `question_id: mth01-c1-l03-cfu`; prompt *"Isolasi A dari rumus induktansi."*; expected *"A = L·ℓ/(μ₀N²)"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: geser_balok`.

---

## Chapter 2 — Persamaan & Dimensi

### MTH-01-C2-L04 — Mengapa satuan boleh dibatalkan, tapi angka tidak?

| Field | Isi |
|---|---|
| `id` | `mth-01-c2-l04` |
| `chapter` | `2. Persamaan & Dimensi` |
| `lesson_type` | `simulation` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menuliskan rantai satuan lengkap untuk tiga persamaan dan satuan akhir benar pada 3 dari 3 kasus. |
| `duration_min` / `estimated_seconds` | 8′ / 480 |
| `prerequisites` | `mth-01-c1-l03`; `sci-00-c1-l01` |
| `difficulty` | `medium` |
| `unit` | `A` |
| `image.alt_text` | "Dua baris persamaan: baris angka dan baris satuan, dengan pasangan satuan yang dicoret." |
| `tags` | `persamaan-berantai`, `pembatalan-satuan`, `dimensi` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 17, 18, 20 |
| `x-if_not_mastered` | Membatalkan angka karena sama-sama memuat 2; menganggap satuan sekadar label akhir. |

**Blok:** `stimulus` → `simulation` → `guided_question` → `cfu`.

**Aktivitas / simulasi.** Rantai `ε = B·l·v = (kg·A⁻¹·s⁻²)(m)(m·s⁻¹) = kg·m²·A⁻¹·s⁻³ = V`. Siswa mencoret pasangan satuan; bila akhir salah, kalkulator terkunci.

**Soal formatif (`questions[]`).**
1. `numeric_unit` — Sederhanakan satuan `V/Ω`. *(`A`.)*
2. `mcq` — Satuan `Nₛ/Nₚ`? **A Tak berdimensi** · B lilitan · C volt · D ampere.

**Hints (`hints[][]`).** H1 *"Satuan apa yang saling meniadakan?"* → H2 *"`V/Ω = A`."* → H3 *"Lilitan dibagi lilitan meninggalkan angka murni."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Satuan dibatalkan menurut aturan aljabar, sama seperti faktor angka."* `unit_error`: *"Koreksi arah: yang dibatalkan adalah satuan, bukan angka sembarangan."* `concept_confusion`: *"Rasio lilitan tidak bersatuan."*

**Explanation stepper (`explanation_steps[]`).** (1) Tulis baris satuan. (2) Coreta pasangan yang sama. (3) **Cek cepat:** sisa satuan sama dengan target.

**CFU (`cfu`).** `question_id: mth01-c2-l04-cfu`; prompt *"Apakah k = 5 bersatuan lilitan?"*; expected *"Tidak, tak berdimensi"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: coret_rasio`.

---

### MTH-01-C2-L05 — Apa satuan hasil kalau luas ikut mengalikan?

| Field | Isi |
|---|---|
| `id` | `mth-01-c2-l05` |
| `chapter` | `2. Persamaan & Dimensi` |
| `lesson_type` | `challenge` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa memeriksa `L = μ₀N²A/ℓ`, `F/L`, dan `Vₛ/Vₚ` dengan 3 dari 3 keputusan benar sebelum menghitung angka. |
| `duration_min` / `estimated_seconds` | 8′ / 480 |
| `prerequisites` | `mth-01-c2-l04`; `sci-00-c1-l01` |
| `difficulty` | `medium` |
| `unit` | `H` |
| `image.alt_text` | "Tiga kartu persamaan dengan kotak satuan kosong untuk H, N per m, dan rasio tak berdimensi." |
| `tags` | `analisis-dimensi`, `majemuk`, `henry`, `newton-per-meter` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 17, 19, 20 |
| `x-if_not_mastered` | Mengira `N²` menyumbang satuan; menulis `F/L` sebagai N. |

**Blok:** `stimulus` → `question` → `feedback` → `explanation` → `cfu`.

**Aktivitas / simulasi.** Isi kotak: `μ₀ → H/m`, `A → m²`, `ℓ → m`, sehingga `μ₀A/ℓ → H`; `N²` tak berdimensi. Kartu kedua menegaskan `F/L` = **N/m**. Kartu ketiga: `Vₛ/Vₚ` tak berdimensi.

**Soal formatif (`questions[]`).**
1. `numeric_unit` — Satuan `μ₀A/ℓ`? *(`H`.)*
2. `mcq` — Besaran pada soal 19: **A `F/L` dalam N/m** · B `F` dalam N · C `F` dalam N/m · D `F/L` dalam N.

**Hints (`hints[][]`).** H1 *"Satuan mana yang menyumbang H?"* → H2 *"`H/m × m² / m = H`."* → H3 *"Jangan memasukkan satuan untuk `N²`."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Dimensi majemuk terbaca dari satuan tiap faktor, bukan dari angka 500."* `unit_error`: *"Besaran yang diberikan adalah gaya per satuan panjang, jadi N/m."* `concept_confusion`: *"Lilitan adalah penghitung, bukan satuan fisika."*

**Explanation stepper (`explanation_steps[]`).** (1) Tulis satuan tiap faktor. (2) Batalkan. (3) **Cek cepat:** hasil H untuk induktansi, N/m untuk soal 19.

**CFU (`cfu`).** `question_id: mth01-c2-l05-cfu`; prompt *"Apa satuan F/L?"*; expected *"N/m"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: banner_N_per_m`.

---

### MTH-01-C2-L06 — Mengapa 20 cm² bukan 2 × 10⁻¹ m²?

| Field | Isi |
|---|---|
| `id` | `mth-01-c2-l06` |
| `chapter` | `2. Persamaan & Dimensi` |
| `lesson_type` | `worked_example` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa mengubah `20 cm²` menjadi `2 × 10⁻³ m²`; `LO2:` memakainya dalam `L = μ₀N²A/ℓ` untuk mendapat `50,3 mV` pada soal 17. |
| `duration_min` / `estimated_seconds` | 9′ / 540 |
| `prerequisites` | `mth-01-c1-l01`, `mth-01-c1-l02`, `mth-01-c2-l05` |
| `difficulty` | `hard` |
| `unit` | `m²` |
| `image.alt_text` | "Zoom grid persegi 1 m kali 1 m yang terbagi menjadi 10.000 petak centimeter persegi, dengan 20 petak disorot." |
| `tags` | `konversi-luas`, `kuadrat`, `worked-example`, `nomor-17` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 17 (luas `2 × 10⁻³ m²`, hasil `50,3 mV`) |
| `x-if_not_mastered` | Menjawab `2 × 10⁻¹ m²`; membagi 20 dengan 100 atau 1000; grid 1 m² dianggap 100 petak. |

**Blok:** `stimulus` → `worked_step` → `unit_check` → `guided_question` → `cfu`. Hook prediksi, zoom grid, dan stepper masing-masing layar terpisah.

**Aktivitas / simulasi.**
1. **Hook prediksi.** *"20 cm² itu berapa m²? Pilih `2 × 10⁻¹ m²`, `2 × 10⁻³ m²`, atau `2 × 10⁻⁵ m²`."* Tebakan dikunci sebelum zoom; pertanyaan pemandu: *"Berapa cm dalam satu meter?"*
2. **Zoom grid `1 m² = 10.000 petak cm²`.** Animasi zoom 100 × 100 petak. Panel satuan hidup menuliskan `1 cm = 10⁻² m` → `(1 cm)² = (10⁻² m)² = 10⁻⁴ m²` → `20 cm² = 2 × 10⁻³ m²`. Tombol **Salah konversi** menyorot jalur `20 × 10⁻²`.
3. **Stepper 4 langkah** terbuka bertahap.

**Soal lengkap (`questions[]`, 3 soal).**

**Q1 — Prediksi pangkat.** `mcq`
Stem: *"Pilih nilai 20 cm² dalam m²."*
- H1 *"Berapa pangkat sepuluh untuk satu centimeter?"*
- H2 *"Pangkat itu dikali dua karena luas = panjang × lebar."*
- H3 *"Kuadratkan dulu, lalu kalikan 20."*
- Kunci: **`2 × 10⁻³ m²`**.
- Feedback per distraktor:
  - `2 × 10⁻¹ m²` → *"Konversi panjang dipakai sekali. Luas memakai pangkat dua kali."*
  - `2 × 10⁻⁵ m²` → *"Pangkat terlalu kecil. Cek lagi `20 × 10⁻⁴`."*
- `feedback_map.correct`: *"Benar! Pangkat konversi panjang dikuadratkan, lalu faktor 20 tetap ikut."*

**Q2 — Rantai konversi.** `short_reasoning`
Stem: *"Tulis rantai satuan 20 cm² ke m²."*
- H1 *"Apa yang terjadi pada pangkat saat satuan dikuadratkan?"*
- H2 *"Pakai `(10⁻² m / 1 cm)²`."*
- H3 *"Hasil akhirnya `2 × 10⁻³ m²`, setelah disederhanakan."*
- Kunci: **`20 cm² × (10⁻² m / 1 cm)² = 2 × 10⁻³ m²`**. *Rubric: "kuadrat", "10 pangkat minus empat", "20".*
- Feedback per distraktor:
  - `20 × 10⁻² m²` → *"Faktor konversi belum dikuadratkan."*
  - `20 × 10⁻⁴ m²` → *"Angka dan pangkat benar, tapi belum disederhanakan."*
  - `2 × 10⁻⁴ m²` → *"Faktor 20 hilang dalam pembagian."*
  - `0,020 m²` → *"Pembaginya 10.000, bukan 1000."*
- `feedback_map.correct`: *"Benar! Faktor konversi dikuadratkan, faktor 20 tetap ikut, hasilnya `2 × 10⁻³ m²`."*

**Q3 — Pakai hasilnya pada soal 17.** `numeric_unit`
Stem: *"Untuk `N = 500`, `ℓ = 0,25 m`, `A = 20 cm²`, `ΔI/Δt = 20 A/s`, berapa ggl induksinya?"*
- H1 *"Satuan luas apa yang dipakai rumus?"*
- H2 *"Hitung `L = μ₀N²A/ℓ` dengan A dalam m²."*
- H3 *"Kalikan L dengan `ΔI/Δt`, lalu nyatakan dalam mV."*
- Kunci: **50,3 mV** (`value 50,3`, `unit mV`, `tolerance 0,01`).
- Feedback per distraktor:
  - `5,03 mV` → *"Pangkat hasil kali turun. Cek `2,513 × 10⁻³ × 20`."*
  - `503 mV` → *"Pangkat naik. Periksa apakah A masih 20 cm²."*
  - `50,3 V` → *"Hasil `10⁻³ × 20` tidak bisa mencapai puluhan volt."*
- `feedback_map.correct`: *"Benar! Luas dalam m² menghasilkan `L = 2,513 × 10⁻³ H` dan ggl `50,3 mV`."*

**Explanation stepper (`explanation_steps[]`, 4 langkah).**

| Langkah | Judul | Isi dan `unit_check` |
|---|---|---|
| 1/4 | Ubah panjang | `1 cm = 10⁻² m`. |
| 2/4 | Kuadratkan | `1 cm² = 10⁻⁴ m²`. Pangkat dikali 2. |
| 3/4 | Kalikan | `20 cm² = 2 × 10⁻³ m²`. |
| 4/4 | **Cek cepat:** tutup di soal 17 | `L = 2,513 × 10⁻³ H`; `ε = L·ΔI/Δt = 50,3 mV`. Satuan H × A/s = V. |

**CFU (`cfu`).** `question_id: mth01-c2-l06-cfu`; prompt *"Apa kesalahan tepat pada `2 × 10⁻¹ m²`?"*; expected *"Konversi panjang 10⁻² tidak dikuadratkan menjadi 10⁻⁴"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: zoom_grid_ulang`. Jawaban harus memuat kata "dikuadratkan" atau "pangkat dua".

---

## Chapter 3 — Geometri & Proyeksi

### MTH-01-C3-L07 — Berapa luas bidang yang sebenarnya dipakai fluks?

| Field | Isi |
|---|---|
| `id` | `mth-01-c3-l07` |
| `chapter` | `3. Geometri & Proyeksi` |
| `lesson_type` | `simulation` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menghitung luas persegi, persegi panjang, dan lingkaran dalam m² dengan 3 dari 3 benar. |
| `duration_min` / `estimated_seconds` | 7′ / 420 |
| `prerequisites` | `mth-01-c2-l06` |
| `difficulty` | `easy` |
| `unit` | `m²` |
| `image.alt_text` | "Tiga bangun datar dengan panel luas ganda, satu dalam cm² dan satu dalam m²." |
| `tags` | `geometri`, `luas`, `konversi-luas`, `bidang` |
| `mastery_weight` | 0,8 |
| `x-maps_to` | 17 |
| `x-if_not_mastered` | Menyamakan panjang dan luas; menulis luas dalam cm saat rumus meminta m². |

**Blok:** `stimulus` → `simulation` → `guided_question` → `cfu`.

**Aktivitas / simulasi.** Tiga bangun diubah ukurannya; luas tampil dalam cm² dan m² bersebelahan. Tombol **SI dulu** membuka angka m².

**Soal formatif (`questions[]`).**
1. `numeric_unit` — `20 cm²` berapa m²? *(`2 × 10⁻³`, `m²`.)*
2. `mcq` — Mana yang mustahil? **A Luas dan sisi sama nilainya** · B Luas lebih besar dari sisi · C Satuan luas m² · D Lingkaran memakai πr².

**Hints (`hints[][]`).** H1 *"Apakah luas dan panjang besaran yang sama?"* → H2 *"Gunakan `(10⁻²)²`."* → H3 *"Luas lingkaran = π kali rikuadrat."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Luas dan panjang berbeda dimensi, sehingga angka keduanya tidak bisa disamakan."* `unit_error`: *"Satuan luas harus m² sebelum masuk rumus."*

**Explanation stepper (`explanation_steps[]`).** (1) Pilih rumus bangun. (2) Ubah sisi ke m. (3) **Cek cepat:** satuan akhir m².

**CFU (`cfu`).** `question_id: mth01-c3-l07-cfu`; prompt *"20 cm² berapa m²?"*; expected *"2 × 10⁻³ m²"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: buka_konversi_luas`.

---

### MTH-01-C3-L08 — Mengapa cos θ muncul, bukan sin θ?

| Field | Isi |
|---|---|
| `id` | `mth-01-c3-l08` |
| `chapter` | `3. Geometri & Proyeksi` |
| `lesson_type` | `simulation` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa memproyeksikan vektor normal dan luas pada 4 sudut serta menjelaskan `Φ = B·A·cos θ`, minimal 3 dari 4 benar. |
| `duration_min` / `estimated_seconds` | 8′ / 480 |
| `prerequisites` | `mth-01-c3-l07`; `sci-00-c2-l04` |
| `difficulty` | `medium` |
| `unit` | `Wb` |
| `image.alt_text` | "Bidang diputar terhadap medan dengan dua panah: normal bidang dan medan B, sudut diukur di antara keduanya." |
| `tags` | `trigonometri`, `cos`, `proyeksi`, `fluks`, `sudut` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 17, 18 |
| `x-if_not_mastered` | Memakai `sin θ`; mengukur sudut dari permukaan, bukan normal. |

**Blok:** `stimulus` → `simulation` → `guided_question` → `cfu`.

**Aktivitas / simulasi.** Slider sudut `θ` antara **normal bidang** dan `B`. Panel: `cos 0° = 1`, `cos 90° = 0`, `cos 180° = −1`. Tombol **Salah sudut** menunjukkan akibat mengukur dari permukaan.

**Soal formatif (`questions[]`).**
1. `mcq` — Normal sejajar medan. `cos θ`? **A 1** · B 0 · C −1 · D 1/2.
2. `numeric_unit` — Normal tegak lurus medan. Fluks? *(`0`, `Wb`.)*

**Hints (`hints[][]`).** H1 *"Dari mana sudut diukur?"* → H2 *"Gunakan `Φ = B·A·cos θ`."* → H3 *"Cosinus sudut sembilan puluh derajat nol."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Fluks memakai komponen medan sejajar normal bidang."* `concept_confusion`: *"Sudut diukur dari normal, bukan dari permukaan bidang."* `sign_direction`: *"Cosinus bisa negatif bila normal membalik arah."*

**Explanation stepper (`explanation_steps[]`).** (1) Gambar normal. (2) Ukur sudut normal terhadap B. (3) **Cek cepat:** θ = 90° memberi fluks nol.

**CFU (`cfu`).** `question_id: mth01-c3-l08-cfu`; prompt *"Normal tegak lurus medan, berapa fluks?"*; expected *"0"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: putar_bidang`.

---

### MTH-01-C3-L09 — Di mana kemiringan grafik berubah jadi laju?

| Field | Isi |
|---|---|
| `id` | `mth-01-c3-l09` |
| `chapter` | `3. Geometri & Proyeksi` |
| `lesson_type` | `concept` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menerjemahkan empat segmen `Φ(t)` menjadi `dΦ/dt` dan tanda ggl, minimal 3 dari 4 segmen benar. |
| `duration_min` / `estimated_seconds` | 7′ / 420 |
| `prerequisites` | `mth-01-c1-l02`; `sci-00-c4-l10` |
| `difficulty` | `medium` |
| `unit` | `Wb/s` |
| `image.alt_text` | "Grafik Φ terhadap waktu di atas dan grafik ggl di bawah dengan empat segmen bersorot." |
| `tags` | `grafik`, `kemiringan`, `turunan`, `laju`, `fluks` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 17, 18 |
| `x-if_not_mastered` | Membaca ketinggian sebagai ggl; mengira garis lurus berarti ggl nol. |

**Blok:** `stimulus` → `idea` → `contrast` → `cfu`.

**Aktivitas / simulasi.** Grafik atas `Φ(t)`, grafik bawah `ε(t)`. Kartu **nol / positif konstan / negatif konstan / besar** diseret ke tiap segmen. Label: *"Nilai Φ bukan ε; kemiringan Φ yang jadi ε."*

**Soal formatif (`questions[]`).**
1. `mcq` — Segmen horizontal `Φ(t)`. `ε`? **A Nol** · B Maksimum · C Negatif · D Sama dengan Φ.
2. `direction` — Segmen turun linear: tanda `dΦ/dt`? *Kunci: negatif; ggl menentang penurunan.*

**Hints (`hints[][]`).** H1 *"Apakah ketinggian atau kemiringan yang berubah?"* → H2 *"Gunakan `ε = −dΦ/dt`."* → H3 *"Garis horizontal memiliki turunan nol."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Ggl mengikuti kemiringan fluks, bukan nilai fluksnya."* `concept_confusion`: *"Fluks besar belum tentu bikin ggl; lihat apakah garis miring."* `sign_direction`: *"Tanda minus menyatakan arah, bukan nilai negatif."*

**Explanation stepper (`explanation_steps[]`).** (1) Lihat segmen. (2) Baca kemiringan. (3) **Cek cepat:** segmen datar ⇒ nol.

**CFU (`cfu`).** `question_id: mth01-c3-l09-cfu`; prompt *"Segmen Φ horizontal, ε?"*; expected *"0"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: sorot_kemiringan`.

---

## Chapter 4 — Laju & Vektor

### MTH-01-C4-L10 — Samaakah laju rata-rata dengan laju sesaat?

| Field | Isi |
|---|---|
| `id` | `mth-01-c4-l10` |
| `chapter` | `4. Laju & Vektor` |
| `lesson_type` | `concept` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa membedakan `ΔX/Δt` dari `dX/dt` dan menghitung `ΔI/Δt = 20 A/s` untuk data soal 17, 3 dari 3 benar. |
| `duration_min` / `estimated_seconds` | 7′ / 420 |
| `prerequisites` | `mth-01-c3-l09` |
| `difficulty` | `medium` |
| `unit` | `A/s` |
| `image.alt_text` | "Grafik dengan garis putus-putus antar dua titik dan garis singgung pada satu titik." |
| `tags` | `laju-rata-rata`, `laju-sesaat`, `turunan`, `delta` |
| `mastery_weight` | 0,8 |
| `x-maps_to` | 17 |
| `x-if_not_mastered` | Membagi `Δt` terbalik; menyamakan `Δ` dengan `d` di semua konteks. |

**Blok:** `stimulus` → `idea` → `contrast` → `cfu`.

**Aktivitas / simulasi.** Garis putus-putus `ΔX/Δt` dan garis singgung `dX/dt`. Slider lebar interval mempertemukan keduanya. Panel data kanonik: `ΔI = 4 A`, `Δt = 0,2 s` ⇒ `20 A/s`.

**Soal formatif (`questions[]`).**
1. `numeric_unit` — `ΔI/Δt` untuk 4 A dalam 0,2 s? *(`20`, `A/s`.)*
2. `mcq` — Kapan laju rata-rata sama dengan sesaat? **A Grafik linear atau interval mengecil** · B Selalu · C Tidak pernah · D Hanya jika negatif.

**Hints (`hints[][]`).** H1 *"Mana yang memakai dua titik, mana yang satu titik?"* → H2 *"Rata-rata = `ΔX/Δt`; sesaat = `dX/dt`."* → H3 *"Bagi 4 dengan 0,2."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Rata-rata memakai selang, sesaat memakai batas selang mengecil."* `arithmetic`: *"Rumus pas, tapi pembagiannya dibalik."* `concept_confusion`: *"Delta dan d hanya sama pada grafik linear."*

**Explanation stepper (`explanation_steps[]`).** (1) Tulis selang. (2) Bagi perubahan dengan selang. (3) **Cek cepat:** satuan A/s.

**CFU (`cfu`).** `question_id: mth01-c4-l10-cfu`; prompt *"ΔI/Δt untuk 4 A dan 0,2 s?"*; expected *"20 A/s"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: geser_interval`.

---

### MTH-01-C4-L11 — Ke mana panah hasil perkalian silang?

| Field | Isi |
|---|---|
| `id` | `mth-01-c4-l11` |
| `chapter` | `4. Laju & Vektor` |
| `lesson_type` | `simulation` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menghitung enam perkalian silang vektor satuan, termasuk `x̂ × (−ẑ) = +ŷ`, dengan 5 dari 6 benar. |
| `duration_min` / `estimated_seconds` | 8′ / 480 |
| `prerequisites` | `mth-01-c1-l03`; `sci-00-c2-l04` |
| `difficulty` | `medium` |
| `unit` | null |
| `image.alt_text` | "Tiga sumbu interaktif x kanan, y atas, z keluar bidang, dengan panah hasil silang yang muncul setelah prediksi." |
| `tags` | `vektor`, `perkalian-silang`, `tangan-kanan`, `satuan` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 18, 19 |
| `x-if_not_mastered` | Menukar urutan; mengira hasil selalu keluar bidang; tidak membedakan `ẑ` dan `−ẑ`. |

**Blok:** `stimulus` → `simulation` → `guided_question` → `cfu`.

**Aktivitas / simulasi.** Sumbu `x̂` kanan, `ŷ` atas, `ẑ` keluar, `−ẑ` masuk. Aturan: `x̂ × ŷ = ẑ`, `ŷ × ẑ = x̂`, `ẑ × x̂ = ŷ`, dan `a × b = −(b × a)`. Identitas tervalidasi **`x̂ × (−ẑ) = +ŷ`** (kanan × masuk = atas).

**Soal formatif (`questions[]`).**
1. `direction` — `x̂ × (−ẑ)`? *Kunci: `+ŷ`.*
2. `direction` — `ẑ × x̂`? *Kunci: `+ŷ`.*

**Hints (`hints[][]`).** H1 *"Urutan mana yang dipakai?"* → H2 *"Gunakan aturan siklik x, y, z."* → H3 *"Kanan dikali masuk memberi atas."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Hasil silang tegak lurus kedua vektor dan arahnya mengikuti tangan kanan."* `sign_direction`: *"Membalik urutan membalik tanda hasil."* `concept_confusion`: *"Masuk bidang adalah `−ẑ`, bukan `ẑ`."*

**Explanation stepper (`explanation_steps[]`).** (1) Pasang jari pertama. (2) Pasang jari kedua. (3) **Cek cepat:** balik urutan ⇒ tanda negatif.

**CFU (`cfu`).** `question_id: mth01-c4-l11-cfu`; prompt *"x̂ × (−ẑ)?"*; expected *"+ŷ"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: putar_sumbu`.

---

### MTH-01-C4-L12 — Apa yang berubah pada tiga orientasi silang?

| Field | Isi |
|---|---|
| `id` | `mth-01-c4-l12` |
| `chapter` | `4. Laju & Vektor` |
| `lesson_type` | `challenge` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menentukan arah hasil silang untuk tiga orientasi dan membenarkannya dengan aturan anti-komutatif, 3 dari 3 benar. |
| `duration_min` / `estimated_seconds` | 8′ / 480 |
| `prerequisites` | `mth-01-c4-l11` |
| `difficulty` | `medium` |
| `unit` | null |
| `image.alt_text` | "Tiga kartu orientasi: kanan kali masuk, kanan kali atas, atas kali masuk, masing-masing dengan panah hasil." |
| `tags` | `orientasi`, `silang-3d`, `tangan-kanan`, `arah` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 18, 19 |
| `x-if_not_mastered` | Menghafal satu orientasi untuk semua; lupa `−ẑ` masuk bidang. |

**Blok:** `stimulus` → `question` → `feedback` → `explanation` → `cfu`.

**Aktivitas / simulasi.** Tiga kartu:

| Kartu | Operasi | Hasil | Bacaan |
|---|---|---|---|
| 1 | `x̂ × (−ẑ)` | `+ŷ` | kanan × masuk = atas |
| 2 | `x̂ × ŷ` | `+ẑ` | kanan × atas = keluar |
| 3 | `ŷ × (−ẑ)` | `−x̂` | atas × masuk = kiri |

Tombol **Balik urutan** mengubah hasil menjadi negatif.

**Soal formatif (`questions[]`).**
1. `direction` — `x̂ × ŷ`? *Kunci: `+ẑ`, keluar bidang.*
2. `direction` — `ŷ × (−ẑ)`? *Kunci: `−x̂`, kiri.*

**Hints (`hints[][]`).** H1 *"Vektor mana yang masuk bidang?"* → H2 *"Siklus x ke y ke z."* → H3 *"Atas dikali masuk memberi kiri."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Arah hasil mengikuti siklus tangan kanan untuk tiap orientasi."* `sign_direction`: *"Urutan dibalik, tanda ikut berbalik."* `misread`: *"Cek lagi tanda pada vektor kedua."*

**Explanation stepper (`explanation_steps[]`).** (1) Kenali arah tiap vektor. (2) Terapkan siklus. (3) **Cek cepat:** hasil tegak lurus keduanya.

**CFU (`cfu`).** `question_id: mth01-c4-l12-cfu`; prompt *"ŷ × (−ẑ)?"*; expected *"−x̂"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: balik_urutan`.

---

## Chapter 5 — Transfer & Integrasi

### MTH-01-C5-L13 — Berapa kali lipat kalau skalanya berubah?

| Field | Isi |
|---|---|
| `id` | `mth-01-c5-l13` |
| `chapter` | `5. Transfer & Integrasi` |
| `lesson_type` | `prediction` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menentukan `k = 5` dan memprediksi perubahan tegangan serta arus tanpa menghitung ulang daya, 3 konteks benar. |
| `duration_min` / `estimated_seconds` | 6′ / 360 |
| `prerequisites` | `mth-01-c1-l03`; `mth-01-c2-l04` |
| `difficulty` | `easy` |
| `unit` | null |
| `image.alt_text` | "Dua tuas lilitan primer dan sekunder dengan panel rasio k dan pita daya yang tetap." |
| `tags` | `proporsi`, `skala`, `rasio`, `trafo` |
| `mastery_weight` | 0,8 |
| `x-maps_to` | 20 |
| `x-if_not_mastered` | Mengira k bersatuan; menyangka arus naik bersama tegangan; membalik rasio. |

**Blok:** `stimulus` → `prediction` → `answer_reveal` → `cfu`.

**Aktivitas / simulasi.** Dua tuas lilitan. Saat rasio naik, tegangan sekunder naik sebanding, arus turun berbanding terbalik. Panel `k = 2000/400 = 5`, `Vₛ = k·Vₚ`, `Iₛ = Iₚ/k`.

**Soal formatif (`questions[]`).**
1. `numeric_unit` — `k` untuk `Nₛ = 2000`, `Nₚ = 400`? *(`5`, tanpa satuan.)*
2. `mcq` — Jika `k = 5`, arus sekunder = **A `5·Iₚ`** · **B `Iₚ/5`** · C `Iₚ + 5` · D `Iₚ − 5`.

**Hints (`hints[][]`).** H1 *"Lilitan mana pembilangnya?"* → H2 *"Rasio `Nₛ/Nₚ`."* → H3 *"Arus berbanding terbalik dengan rasio."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Skala mengubah tegangan sebanding dan arus berbanding terbalik agar daya tetap."* `concept_confusion`: *"k adalah angka murni hasil bagi dua lilitan."* `misread`: *"Pembilangnya lilitan sekunder."*

**Explanation stepper (`explanation_steps[]`).** (1) Bagi lilitan sekunder dengan primer. (2) Terapkan ke tegangan dan arus. (3) **Cek cepat:** hasil kali V·I tetap.

**CFU (`cfu`).** `question_id: mth01-c5-l13-cfu`; prompt *"k = 5, berapa arus sekunder relatif terhadap primer?"*; expected *"1/5 kali"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: geser_tuas`.

---

### MTH-01-C5-L14 — Bisakah satu rantai menyelesaikan seluruh trafo?

| Field | Isi |
|---|---|
| `id` | `mth-01-c5-l14` |
| `chapter` | `5. Transfer & Integrasi` |
| `lesson_type` | `worked_example` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menyelesaikan rantai `k → Vₛ → Iₛ → cek 440 W` lengkap dengan satuan, menghasilkan 550 V dan 0,80 A. |
| `duration_min` / `estimated_seconds` | 9′ / 540 |
| `prerequisites` | `mth-01-c5-l13`; `mth-01-c2-l04`; `sci-00-c3-l07` |
| `difficulty` | `medium` |
| `unit` | `V` |
| `image.alt_text` | "Empat kotak rantai berurutan untuk rasio, tegangan sekunder, arus sekunder, dan cek daya 440 W." |
| `tags` | `persamaan-berantai`, `trafo`, `kekekalan-daya`, `nomor-20` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 20 (550 V dan 0,80 A) |
| `x-if_not_mastered` | Menjawab 20 A atau 4 A; memakai `Iₛ = k·Iₚ`; tidak cek daya. |

**Blok:** `stimulus` → `worked_step` → `unit_check` → `guided_question` → `cfu`.

**Aktivitas / simulasi.** Empat kotak diisi berurutan:

1. `k = Nₛ/Nₚ = 2000/400 = 5` (tak berdimensi).
2. `Vₛ = k·Vₚ = 5 × 110 = 550 V`.
3. `VₚIₚ = 110 × 4 = 440 W`, `Iₛ = 440/550 = 0,80 A`.
4. Cek `VₛIₛ = 550 × 0,80 = 440 W`.

**Soal formatif (`questions[]`).**
1. `numeric_unit` — `Vₛ` dan `Iₛ`? *(`550`, `V`; `0,80`, `A`.)*
2. `short_reasoning` — Mengapa arus turun saat tegangan naik? *Rubric: "daya", "440", "kekal".*

**Hints (`hints[][]`).** H1 *"Daya di kedua sisi berubah atau sama?"* → H2 *"Gunakan `VₚIₚ = VₛIₛ`."* → H3 *"Bagi 440 dengan 550."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Daya 440 W kekal, jadi arus sekunder 0,80 A."* `concept_confusion`: *"Tegangan naik diimbangi arus turun."* `arithmetic`: *"Rumus pas; hitung ulang 440 dibagi 550."*

**Explanation stepper (`explanation_steps[]`).** (1) Hitung k. (2) Hitung Vₛ. (3) **Cek cepat:** `VₛIₛ = 440 W`.

**CFU (`cfu`).** `question_id: mth01-c5-l14-cfu`; prompt *"Jika k digandakan, apa yang terjadi pada Iₛ?"*; expected *"Turun setengahnya agar daya tetap"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: isi_kotak_3`.

---

### MTH-01-C5-L15 — Mana kaidah yang dipakai di soal ini?

| Field | Isi |
|---|---|
| `id` | `mth-01-c5-l15` |
| `chapter` | `5. Transfer & Integrasi` |
| `lesson_type` | `review` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa mengklasifikasikan dan menyelesaikan 4 soal campuran memakai audit 4-langkah, minimal 3 dari 4 klasifikasi benar. |
| `duration_min` / `estimated_seconds` | 8′ / 480 |
| `prerequisites` | Seluruh lesson MTH-01 dan SCI-00 |
| `difficulty` | `hard` |
| `unit` | null |
| `image.alt_text` | "Empat kartu soal dengan label kaidah yang bisa ditempelkan sebelum kalkulator dibuka." |
| `tags` | `latihan-campuran`, `transfer`, `audit-4-langkah`, `capstone` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 17, 18, 19, 20 |
| `x-if_not_mastered` | Memilih kaidah dari kata kunci permukaan; menjawab soal 19 dengan N; mengganti hasil kanonik. |

**Blok:** `summary` → `mixed_review` → `cfu`. Komposisi 50% lama, 30% transfer dekat, 20% konteks baru.

**Aktivitas / simulasi.** Empat kartu diacak. Label kaidah: "konversi + induktansi", "ggl gerak + daya", "gaya per satuan panjang + arah", "rasio lilitan + daya kekal". Kalkulator terbuka setelah label benar.

**Soal formatif (`questions[]`).**
1. `order` — Urutkan langkah audit 4-langkah. *Kunci: ubah SI → prediksi → hitung berantai → cek kekekalan.*
2. `mcq` — Soal mana yang satuannya N/m? **A 17** · B 18 · **C 19** · D 20.

**Hints (`hints[][]`).** H1 *"Besaran apa yang diberikan tiap soal?"* → H2 *"Soal 19 memakai gaya per satuan panjang."* → H3 *"Urutan audit selalu diawali konversi satuan."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Kaidah dipilih dari struktur besaran, bukan dari kata kunci permukaan."* `misread`: *"Cek lagi kalimat soal: yang ditanyakan arah atau besar?"* `unit_error`: *"F/L bersatuan N/m, bukan N."*

**Explanation stepper (`explanation_steps[]`).** (1) Baca besaran dan satuan. (2) Pilih kaidah. (3) **Cek cepat:** jawaban sama dengan data kanonik 17–20.

**CFU (`cfu`).** `question_id: mth01-c5-l15-cfu`; prompt *"Selesaikan keempat soal kanonik memakai audit 4-langkah."*; expected *"50,3 mV; 2,0 V dan 0,40 A; 0,50 A ke bawah; 550 V dan 0,80 A"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: antrean_guru`.

---

## Lampiran A — Pemetaan lesson ke capstone

| Lesson | 17 | 18 | 19 | 20 | Peran utama |
|---|:--:|:--:|:--:|:--:|---|
| C1-L01 | ✓ | ✓ | ✓ | ✓ | Notasi ilmiah dan angka signifikan |
| C1-L02 | ✓ | ✓ | | ✓ | Estimasi orde |
| C1-L03 | ✓ | | | ✓ | Aljabar dan substitusi |
| C2-L04 | ✓ | ✓ | | ✓ | Persamaan berantai dan satuan |
| C2-L05 | ✓ | | ✓ | ✓ | Analisis dimensi majemuk |
| C2-L06 | ✓ | | | | Konversi luas, worked example |
| C3-L07 | ✓ | | | | Geometri dan luas penampang |
| C3-L08 | ✓ | ✓ | | | Cos θ dan proyeksi |
| C3-L09 | ✓ | ✓ | | | Grafik Φ(t) dan laju |
| C4-L10 | ✓ | | | | Laju rata-rata versus sesaat |
| C4-L11 | | ✓ | ✓ | | Perkalian silang |
| C4-L12 | | ✓ | ✓ | | Tiga orientasi silang |
| C5-L13 | | | | ✓ | Proporsi dan skala |
| C5-L14 | | | | ✓ | Rantai trafo, hasil kanonik |
| C5-L15 | ✓ | ✓ | ✓ | ✓ | Latihan campuran dan transfer |

## Lampiran B — Challenge Set dan Course Challenge

| Unit | Jumlah soal | Tipe minimal | Ambang |
|---|---:|---|---|
| Challenge Set Chapter 1 | 7 | `numeric_unit`, `mcq`, `short_reasoning` | `m_eff ≥ 0,70` |
| Challenge Set Chapter 2 | 7 | `find_error`, `numeric_unit`, `mcq` | `m_eff ≥ 0,70` |
| Challenge Set Chapter 3 | 6 | `direction`, `mcq`, `numeric_unit` | `m_eff ≥ 0,70` |
| Challenge Set Chapter 4 | 6 | `direction`, `sim_param`, `mcq` | `m_eff ≥ 0,70` |
| Challenge Set Chapter 5 | 6 | `order`, `numeric_unit`, `short_reasoning` | `m_eff ≥ 0,70` |
| Course Challenge | 12 | 4 tipe; 50% lama, 30% transfer dekat, 20% konteks baru | `m_eff ≥ 0,80` |

Course Challenge memakai empat konteks kanonik dengan angka **50,3 mV**, **2,0 V dan 0,40 A**, **0,50 A ke bawah (F/L dalam N/m)**, serta **550 V dan 0,80 A**. Kunci jawaban hanya untuk `akademi.group_teacher`.

## Lampiran C — Verifikasi hitungan wajib

| Pemeriksaan | Hasil |
|---|---|
| Panjang | `25 cm = 0,25 m`; `50 cm = 0,50 m` |
| Luas | `20 cm² = 2 × 10⁻³ m²` karena `1 cm² = 10⁻⁴ m²` |
| Silang | `x̂ × (−ẑ) = +ŷ` (kanan × masuk = atas) |
| Induktansi | `L = 2,513 × 10⁻³ H` untuk `N = 500`, `A = 2 × 10⁻³ m²`, `ℓ = 0,25 m` |
| Ggl | `ε = L·ΔI/Δt = 50,3 mV` untuk `ΔI/Δt = 20 A/s` |
| Daya trafo | `440 W` di kedua sisi; `Iₛ = 0,80 A` |

## Lampiran D — Data kanonik capstone

| Soal | Hasil | Catatan |
|---|---|---|
| 17 | **50,3 mV** | Menentang kenaikan arus |
| 18 | **2,0 V; 0,40 A** | Arah Q→P (CCW) |
| 19 | **0,50 A ke bawah** | `F/L` dalam **N/m**; tolak-menolak |
| 20 | **550 V; 0,80 A** | Daya 440 W kekal |

## Lampiran E — Gejala cepat untuk guru

| Gejala | Rujukan | Tindakan |
|---|---|---|
| `20 cm²` ditulis `2 × 10⁻¹ m²` | C2-L06 | Kembali ke zoom grid 10.000 petak |
| Pangkat konversi tidak dikuadratkan | C2-L05, C2-L06 | Panel `(10⁻²)²` |
| `F/L` dibaca sebagai N | C2-L05, C5-L15 | Kartu satuan N/m |
| Arah silang tertukar | C4-L11, C4-L12 | Putar sumbu, balik urutan |
| `k = 5` dianggap bersatuan | C2-L04, C5-L13 | Coretan rasio lilitan |
| Arus trafo naik bersama tegangan | C5-L14 | Sankey 440 W |
| Hasil capstone diganti angka latihan | C5-L15 | Kunci jawaban server-only |
