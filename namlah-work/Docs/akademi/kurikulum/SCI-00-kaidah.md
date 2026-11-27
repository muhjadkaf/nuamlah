---
course_id: SCI-00
title: Kaidah Berpikir Sains
template: TEMPLATE-KANONIK v1.0.0
template_version: "1.0.0"
schema_version: 1.0.0
chapter_count: 4
lesson_count: 10
total_duration_min: 73
language: id
gamification: karma
capstone: [17, 18, 19, 20]
x-chapter-size-exception: "Tugas kurikulum menetapkan 4 chapter / 10 lesson; chapter 3 dan 4 berisi 2 lesson. Dicatat sebagai x- agar tidak mengubah validasi v1.0.0."
x-mastery-note: "mastery_weight per lesson 0 < w ≤ 1; normalisasi bobot per Chapter dan Challenge Set mengikuti TEMPLATE-KANONIK §8.2."
---

# SCI-00 — Kaidah Berpikir Sains

> Course fondasi untuk seluruh akademi. Sebelum menghitung induksi, siswa membangun **kebiasaan memeriksa**: satuan, arah, orde, dan kekekalan. PHY-01 sampai PHY-03 melakukan `refresh` atas kaidah di sini, bukan menambah mastery ganda.

## 0. Konvensi penulisan (TEMPLATE-KANONIK v1.0.0)

Setiap lesson memakai field wajib `id`, `course_id`, `chapter`, `lesson_type`, `objectives`, `prerequisites`, `blocks[]`, `questions[]`, `hints[][]`, `feedback_map`, `explanation_steps[]`, `cfu`, `tags`, `estimated_seconds`, `difficulty`, `unit`, `image.alt_text`, `mastery_weight`, dan `template_version`. Field permintaan penulis yang tidak ada di skema v1.0.0 diberi prefiks `x-`: `x-maps_to` (pemetaan ke soal 17–20) dan `x-if_not_mastered` (gejala bila belum dikuasai).

- **Satu layar = satu ide = satu keputusan.** Prediksi arah selalu mendahului hitungan angka.
- `lesson_type` memakai enam nilai kanonik: `concept`, `simulation`, `worked_example`, `prediction`, `challenge`, `review`.
- `estimated_seconds` berkisar 60–900 detik; desimal di UI memakai koma.
- Feedback **reason-first**: alasan → bukti → koreksi arah → hasil → ajakan lanjut. Dilarang memulai dengan *"Salah"*.
- Hint tiga level: H1 pertanyaan pemandu tanpa rumus; H2 prinsip/rumus tanpa hasil akhir; H3 langkah terakhir tanpa menyebut opsi. Tiap hint `−5 karma` (minimum 0).
- Skor attempt: first-try `1`; setelah H1 `0,7`; H2 `0,5`; H3 atau pembahasan `0,3`; tiga kali belum tepat `0`. Maksimal 3 attempt per soal per sesi.
- CFU lolos pada `passing_score ≥ 0,55`; lanjut Chapter butuh `m_eff ≥ 0,70`; sertifikat butuh `≥ 0,80` dan dua konteks berbeda.
- Karma Odoo adalah satu-satunya angka: benar first-try `+20`, benar setelah retry `+10`, belum tepat `+5`, lesson selesai `+10`, hint `−5`. Tidak ada variabel skor gamification lokal.

**Data kanonik capstone, tidak diganti:** **17 → 50,3 mV**; **18 → 2,0 V dan 0,40 A**; **19 → 0,50 A ke bawah** (besaran yang diberikan `F/L` bersatuan **N/m**); **20 → 550 V dan 0,80 A**. Angka di simulasi adalah turunan langsung dari data ini dan diberi label sebagai latihan.

**Audit konsistensi 4-langkah** (dipakai ulang lintas course): (1) ubah ke SI dan tulis satuan di samping angka; (2) prediksi arah/tanda dan orde; (3) hitung berantai sambil membatalkan satuan; (4) tutup dengan kekekalan energi/daya dan cek silang.

---

## Chapter 1 — Kaidah Ukuran

### SCI-00-C1-L01 — Satuan ikut dihitung, atau hanya angkanya?

| Field | Isi |
|---|---|
| `id` | `sci-00-c1-l01` |
| `chapter` | `1. Kaidah Ukuran` |
| `lesson_type` | `simulation` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa mengubah 25 cm menjadi 0,25 m dan menyebut dimensi `B·l·v`, minimal 4 dari 5 item benar. |
| `duration_min` / `estimated_seconds` | 6′ / 360 |
| `prerequisites` | Perkalian desimal; MTH-01-C1-L01 |
| `difficulty` | `easy` |
| `unit` | `m` |
| `image.alt_text` | "Tanpa diagram. Panel satuan hidup menampilkan cm berubah menjadi m dengan pembagi 100." |
| `tags` | `dimensi`, `konversi-satuan`, `si`, `awal` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 17, 18, 19 |
| `x-if_not_mastered` | Menulis 25 cm = 2,5 m atau 0,025 m; memasukkan cm ke rumus SI; menyamakan N dengan N/m. |

**Blok:** `stimulus` → `simulation` → `guided_question` → `cfu`.

**Aktivitas / simulasi.** Kartu satuan diseret: `cm → m` menampilkan pembagi 100, `cm² → m²` menampilkan pembagi 10.000, `N/m` dibedakan dari `N`. Panel satuan hidup menuliskan `T·m·(m/s) = kg·m²·A⁻¹·s⁻³ = V` saat slider panjang digeser. Prompt: *"Geser dulu. Apa yang berubah saat kamu menaikkan panjang?"*

**Soal formatif (`questions[]`).**
1. `numeric_unit` — Nyatakan 25 cm dalam meter. *(`value = 0,25`, `unit = m`; kunci.)*
2. `mcq` — Tanpa menghitung angka, satuan apa hasil `B·l·v`? A `T` · B `m/s` · **C `V`** · D `W`.

**Hints (`hints[][]`).** H1 *"Satuan apa yang sedang kamu ubah?"* → H2 *"Gunakan `1 m = 100 cm`."* → H3 *"Tulis 25 dibagi 100, lalu sertakan satuan meter."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Satuan ikut berubah karena faktor konversi mengganti cm dengan m, bukan sekadar menambah angka."* `unit_error`: *"Jawabanmu mendekat. Di mana satuanmu berubah? Cek langkah konversi cm ke m dulu."* `prerequisite_gap`: *"Kita lewati satu prasyarat dulu: perkalian desimal. Ambil 2 menit untuk kartu satuan ini."*

**Explanation stepper (`explanation_steps[]`).** (1) Tulis faktor konversi `100 cm = 1 m`. (2) Kalikan `25 cm × (1 m / 100 cm)`. (3) **Cek cepat:** cm hilang, tersisa `0,25 m`.

**CFU (`cfu`).** `question_id: sci00-c1-l01-cfu`; prompt *"Apakah 25 cm sama dengan 0,25 m?"*; expected *"Ya, karena dibagi 100"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: buka_blok_simulation`.

---

### SCI-00-C1-L02 — Bolehkah mulai hitung sebelum satuan diperiksa?

| Field | Isi |
|---|---|
| `id` | `sci-00-c1-l02` |
| `chapter` | `1. Kaidah Ukuran` |
| `lesson_type` | `challenge` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menyelesaikan audit satuan 4 butir pada 3 konteks dengan ≥90% ketepatan sebelum kalkulator dibuka. |
| `duration_min` / `estimated_seconds` | 8′ / 480 |
| `prerequisites` | `sci-00-c1-l01` |
| `difficulty` | `medium` |
| `unit` | `V` |
| `image.alt_text` | "Tanpa diagram. Empat kotak centang audit mengunci tombol kalkulator sampai terisi." |
| `tags` | `audit-satuan`, `pra-hitung`, `kebiasaan` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 17, 18, 19, 20 |
| `x-if_not_mastered` | Mengalikan angka lebih dulu lalu menempelkan satuan di akhir; tidak bisa menyebut satuan hasil sebelum hitung. |

**Blok:** `stimulus` → `question` → `feedback` → `explanation` → `cfu`.

**Aktivitas / simulasi.** Tombol **Cek dulu** mengunci kalkulator sampai empat kotak terisi: daftar besaran, ubah ke SI, hitung satuan hasil, cocokkan dengan target. Jika kalkulator ditekan lebih dulu: *"Belum tepat — satuan belum punya rumah. Tulis dulu apa yang diketahui."* Data latihan: `l = 50 cm → 0,50 m`, `B = 0,4 T`, `v = 10 m/s`, `R = 5 Ω`.

**Soal formatif (`questions[]`).**
1. `mcq` — Sebelum menghitung `ε = B·l·v`, satuan apa yang harus muncul? A `T` · B `Ω` · **C `V`** · D `N`.
2. `numeric_unit` — Jika `ε` dalam V dan `R` dalam Ω, satuan `I = ε/R`? *(`unit = A`.)*

**Hints (`hints[][]`).** H1 *"Apa yang harus kamu tulis sebelum menyentuh kalkulator?"* → H2 *"Pakai rantai `V/Ω = A`."* → H3 *"Cocokkan satuan hasil dengan satuan yang ditanya soal."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Satuan hasil ditentukan oleh rumus sebelum angka masuk, jadi audit memberi petunjuk arah hitung."* `concept_confusion`: *"Menarik! Angka besar belum tentu satuan benar. Kembali ke daftar besaran."* `unit_error`: *"Cek lagi baris konversi: 50 cm harus jadi 0,50 m dulu."*

**Explanation stepper (`explanation_steps[]`).** (1) Daftarkan besaran beserta satuan. (2) Ubah semua ke SI. (3) **Cek cepat:** satuan akhir `V` sama dengan target, baru kalkulator dibuka.

**CFU (`cfu`).** `question_id: sci00-c1-l02-cfu`; prompt *"Kapan kalkulator boleh dibuka?"*; expected *"Setelah satuan hasil cocok dengan target"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: ulang_audit_4_langkah`.

---

### SCI-00-C1-L03 — Berapa besar jawaban sebelum kalkulator menyala? *(Orde Besaran & Estimasi Awal)*

| Field | Isi |
|---|---|
| `id` | `sci-00-c1-l03` |
| `chapter` | `1. Kaidah Ukuran` |
| `lesson_type` | `prediction` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa memilih orde `10⁰ V` dari tiga pilihan dalam ≤20 detik dan memberi alasan pembulatan, pada 3 konteks. |
| `duration_min` / `estimated_seconds` | 6′ / 360 |
| `prerequisites` | `sci-00-c1-l01`; MTH-01-C1-L02 |
| `difficulty` | `easy` |
| `unit` | `V` |
| `image.alt_text` | "Tanpa diagram. Tangga pangkat sepuluh menampilkan tiga penanda 0,02, 2, dan 200." |
| `tags` | `orde-besaran`, `estimasi`, `sanity-check`, `pendalaman` |
| `mastery_weight` | 0,8 |
| `x-maps_to` | 17, 18, 20 |
| `x-if_not_mastered` | Menerima angka kalkulator apa pun; mengira estimasi hanya tebakan, bukan alat pemeriksa. |

**Blok:** `stimulus` → `prediction` → `answer_reveal` → `cfu`.

**Aktivitas / simulasi.** Timer 20 detik tanpa kalkulator. Siswa membulatkan `0,4 × 0,50 × 10` menjadi `0,5 × 0,5 × 10 ≈ 2`, lalu mengunci tebakan `10⁰ V`. Tiga garis `0,02 · 2 · 200` menyorot mana yang mustahil untuk kawat setengah meter. Micro-copy: *"Tebak dulu ordenya, baru kita hitung. Tidak apa-apa salah."*

**Soal formatif (`questions[]`).**
1. `mcq` — Orde besaran `ε = B·l·v` untuk data latihan soal 18? A `0,02 V` · **B `2 V`** · C `200 V` · D `2000 V`.
2. `short_reasoning` — Mengapa 200 V tidak masuk akal? *Rubric: "pangkat", "pembulatan", "konversi".*

**Hints (`hints[][]`).** H1 *"Angka mana yang bisa dibulatkan ke satu angka?"* → H2 *"Bulatkan tiap faktor sebelum mengalikan."* → H3 *"Hasil kasar sekitar dua, jadi pangkatnya nol."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Pembulatan memberi orde 10⁰ V, sehingga 0,02 dan 200 keduanya meleset dua pangkat."* `arithmetic`: *"Rumusmu pas, tapi pangkat hasil perkaliannya meleset. Coba hitung ulang secara kasar."* `reasoning_incomplete`: *"Angkanya benar. Tambahkan satu kalimat tentang mengapa pangkatnya tidak bisa dua tingkat lebih tinggi."*

**Explanation stepper (`explanation_steps[]`).** (1) Bulatkan tiap faktor. (2) Kalikan pembulatan. (3) **Cek cepat:** bandingkan dengan tiga pilihan; dua di antaranya mustahil.

**CFU (`cfu`).** `question_id: sci00-c1-l03-cfu`; prompt *"Orde berapa hasil 0,4 × 0,50 × 10?"*; expected *"10⁰"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: kunci_tebakan_ulang`.

---

## Chapter 2 — Kaidah Arah

### SCI-00-C2-L04 — Ke mana arah jari telunjuk, ibu jari, dan telapak tangan?

| Field | Isi |
|---|---|
| `id` | `sci-00-c2-l04` |
| `chapter` | `2. Kaidah Arah` |
| `lesson_type` | `simulation` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menentukan arah `v × B` dalam tiga orientasi, termasuk `x̂ × (−ẑ) = +ŷ`, dengan 3 dari 3 benar sebelum angka dihitung. |
| `duration_min` / `estimated_seconds` | 8′ / 480 |
| `prerequisites` | `sci-00-c1-l01`; MTH-01-C4-L11 |
| `difficulty` | `medium` |
| `unit` | null |
| `image.alt_text` | "Tangan kanan 3D dengan telunjuk ke kanan, jari tengah masuk bidang, ibu jari menunjuk ke atas." |
| `tags` | `tangan-kanan`, `perkalian-silang`, `arah`, `vektor` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 18, 19 |
| `x-if_not_mastered` | Memakai tangan kiri; menukar `v × B` dengan `B × v`; menggambar arus searah medan. |

**Blok:** `stimulus` → `simulation` → `guided_question` → `cfu`.

**Aktivitas / simulasi.** Tangan kanan 3D bisa diputar: telunjuk `v`, jari tengah `B`, ibu jari `v × B`. Toggle **masuk bidang `(×)` / keluar bidang `(•)`**. Panel menuliskan identitas tervalidasi **kanan × masuk = atas**, yaitu `x̂ × (−ẑ) = +ŷ`. Tombol **Tukar urutan** menunjukkan `B × v = −(v × B)`.

**Soal formatif (`questions[]`).**
1. `direction` — `v` ke kanan, `B` masuk bidang: arah gaya pada muatan positif? *Kunci: atas (`+ŷ`).*
2. `direction` — `v` ke kanan, `B` keluar bidang? *Kunci: bawah (`−ŷ`).*

**Hints (`hints[][]`).** H1 *"Jari mana yang mewakili kecepatan?"* → H2 *"Gunakan aturan `v × B`, bukan `B × v`."* → H3 *"Kanan dikali masuk menghasilkan arah atas."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Ibu jari menunjuk atas karena urutannya `v × B` dengan medan masuk bidang."* `sign_direction`: *"Besarnya bukan soal di sini. Tanda arah berubah bila urutan perkalian dibalik."* `concept_confusion`: *"Medan bukan searah arus. Keduanya tegak lurus dalam aturan tangan kanan."*

**Explanation stepper (`explanation_steps[]`).** (1) Pasang telunjuk searah `v`. (2) Pasang jari tengah searah `B`. (3) **Cek cepat:** ibu jari memberi `+ŷ`; balik urutan ⇒ tanda berubah.

**CFU (`cfu`).** `question_id: sci00-c2-l04-cfu`; prompt *"Kanan × masuk = ke mana?"*; expected *"Atas"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: putar_tangan_kanan`.

---

### SCI-00-C2-L05 — Medan yang mana: yang datang atau yang dibuat?

| Field | Isi |
|---|---|
| `id` | `sci-00-c2-l05` |
| `chapter` | `2. Kaidah Arah` |
| `lesson_type` | `concept` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa membedakan medan asal dari medan induksi dalam 4 gambar dan meramalkan arah medan induksi saat fluks naik/turun dengan ≥80% benar. |
| `duration_min` / `estimated_seconds` | 6′ / 360 |
| `prerequisites` | `sci-00-c2-l04`; konsep fluks |
| `difficulty` | `medium` |
| `unit` | `T` |
| `image.alt_text` | "Dua lapisan medan: biru masuk bidang dari sumber luar, hijau keluar bidang dari arus induksi." |
| `tags` | `medan-asal`, `medan-induksi`, `fluks`, `lenz` |
| `mastery_weight` | 0,8 |
| `x-maps_to` | 17, 18 |
| `x-if_not_mastered` | Menggambar medan induksi searah `B` asal saat fluks bertambah; menyangka ggl muncul hanya karena `B` besar. |

**Blok:** `stimulus` → `idea` → `contrast` → `cfu`.

**Aktivitas / simulasi.** Dua lapisan warna: biru = medan asal `B`, hijau = medan induksi buatan arus sendiri. Slider **fluks naik/turun** mengubah panah hijau. Kalimat kunci: medan induksi bukan pengganti medan asal; ia muncul sebagai respons.

**Soal formatif (`questions[]`).**
1. `direction` — Fluks masuk bidang naik. Arah medan induksi? *Kunci: keluar bidang.*
2. `mcq` — Apakah medan induksi sama dengan medan asal? **A Tidak** · B Sama · C Selalu lebih besar · D Selalu lebih kecil.

**Hints (`hints[][]`).** H1 *"Medan mana yang diciptakan oleh arus yang baru muncul?"* → H2 *"Lenz: induksi menentang perubahan fluks."* → H3 *"Fluks masuk naik, jadi medan buatannya keluar."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Medan induksi dibuat arus sendiri dan arahnya mengimbangi perubahan fluks."* `concept_confusion`: *"Fluks besar belum tentu bikin ggl; yang penting adalah perubahannya."* `sign_direction`: *"Arah panah hijau harus berlawanan dengan perubahan, bukan dengan besarnya medan asal."*

**Explanation stepper (`explanation_steps[]`).** (1) Kenali medan asal dari sumber luar. (2) Tanyakan apakah fluks naik atau turun. (3) **Cek cepat:** panah induksi mengimbangi perubahan itu, bukan menyalin panah asal.

**CFU (`cfu`).** `question_id: sci00-c2-l05-cfu`; prompt *"Fluks masuk naik, ke mana medan induksi?"*; expected *"Keluar bidang"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: ulang_blok_contrast`.

---

### SCI-00-C2-L06 — Lenz melawan arus, atau melawan perubahan?

| Field | Isi |
|---|---|
| `id` | `sci-00-c2-l06` |
| `chapter` | `2. Kaidah Arah` |
| `lesson_type` | `prediction` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa meramalkan arah ggl untuk arus naik dan arus turun serta menjelaskan kata "perubahan" tanpa salah konsep, minimal 2 konteks benar. |
| `duration_min` / `estimated_seconds` | 8′ / 480 |
| `prerequisites` | `sci-00-c2-l05` |
| `difficulty` | `medium` |
| `unit` | `V` |
| `image.alt_text` | "Dua toggle: arus naik 0 ke 4 dan arus turun 4 ke 0, dengan panah induksi berlawanan arah perubahan." |
| `tags` | `lenz`, `lawan-perubahan`, `tanda`, `arah` |
| `mastery_weight` | 0,9 |
| `x-maps_to` | 17, 18 |
| `x-if_not_mastered` | Selalu menjawab "berlawanan arus"; mengira tanda minus berarti tegangan negatif. |

**Blok:** `stimulus` → `prediction` → `answer_reveal` → `cfu`.

**Aktivitas / simulasi.** Toggle **arus naik 0 → 4** versus **arus turun 4 → 0**. Teks dinamis: *"Lenz melawan perubahan fluks, bukan melawan arus itu sendiri."* Saat arus turun, induksi justru **searah** arus semula. Legenda tanda minus pada `ε = −L·ΔI/Δt`: minus = arah, besar = mutlak.

**Soal formatif (`questions[]`).**
1. `direction` — Arus dinaikkan. Arah ggl induksi? *Kunci: menentang kenaikan.*
2. `direction` — Arus diturunkan 4 → 0. Arahnya sekarang? *Kunci: searah arus semula.*

**Hints (`hints[][]`).** H1 *"Apa yang berubah: besarnya atau arahnya?"* → H2 *"Gunakan `ε = −L·ΔI/Δt`."* → H3 *"Perhatikan tanda `ΔI`; induksi menentang tanda perubahan itu."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Induksi menentang perubahan, sehingga saat arus turun ia justru mendukung arus semula."* `sign_direction`: *"Tanda minus menunjukkan arah, bukan nilai negatif. Besarnya tetap mutlak."* `concept_confusion`: *"Melawan perubahan tidak sama dengan selalu melawan arus."*

**Explanation stepper (`explanation_steps[]`).** (1) Tentukan tanda `ΔI`. (2) Terapkan aturan Lenz pada perubahan itu. (3) **Cek cepat:** balik skenario; arah induksi ikut berbalik.

**CFU (`cfu`).** `question_id: sci00-c2-l06-cfu`; prompt *"Arus turun 4 ke 0, apa arah induksinya?"*; expected *"Searah arus semula"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: toggle_arus_turun`.

---

## Chapter 3 — Kaidah Kekekalan

### SCI-00-C3-L07 — Ke mana energi pergi ketika angka-angka berubah?

| Field | Isi |
|---|---|
| `id` | `sci-00-c3-l07` |
| `chapter` | `3. Kaidah Kekekalan` |
| `lesson_type` | `concept` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menuliskan dua bentuk daya yang harus sama pada 3 sistem dan menghitung arus sekunder trafo benar. |
| `duration_min` / `estimated_seconds` | 6′ / 360 |
| `prerequisites` | Hukum Ohm dan daya listrik; `sci-00-c1-l02` |
| `difficulty` | `medium` |
| `unit` | `W` |
| `image.alt_text` | "Diagram Sankey dengan pita 440 W yang sama lebarnya di sisi primer dan sekunder trafo." |
| `tags` | `kekekalan-energi`, `daya`, `trafo`, `sankey` |
| `mastery_weight` | 0,8 |
| `x-maps_to` | 18, 20 |
| `x-if_not_mastered` | Mengira tegangan naik diikuti arus naik; memakai `V·I` hanya di satu sisi. |

**Blok:** `stimulus` → `idea` → `contrast` → `cfu`.

**Aktivitas / simulasi.** Sankey menampilkan 440 W yang mengalir utuh dari primer ke sekunder. Slider rasio lilitan mengubah tegangan, lebar pita daya tetap. Prediksi sebelum slider: *"Kalau tegangan naik, arus naik atau turun?"*

**Soal formatif (`questions[]`).**
1. `numeric_unit` — Daya primer 440 W, tegangan sekunder 550 V. Arus sekunder? *(`0,80`, `A`.)*
2. `numeric_unit` — `ε = 2,0 V`, `I = 0,40 A`. Daya listrik? *(`0,80`, `W`.)*

**Hints (`hints[][]`).** H1 *"Daya di kedua sisi sama atau berubah?"* → H2 *"Pakai `P = V·I`."* → H3 *"Bagi daya 440 W dengan tegangan 550 V."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Daya kekal 440 W, jadi kenaikan tegangan diimbangi penurunan arus."* `concept_confusion`: *"Tegangan naik tidak berarti arus naik; dayanya yang tetap."* `arithmetic`: *"Rumus sudah pas. Coba bagi ulang 440 dengan 550."*

**Explanation stepper (`explanation_steps[]`).** (1) Tulis daya primer. (2) Samakan dengan daya sekunder. (3) **Cek cepat:** `V_s·I_s` kembali ke 440 W.

**CFU (`cfu`).** `question_id: sci00-c3-l07-cfu`; prompt *"Tegangan trafo naik, apa yang terjadi pada arus?"*; expected *"Turun agar daya tetap"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: lihat_sankey`.

---

### SCI-00-C3-L08 — Bisakah 30 detik membuktikan hitunganmu?

| Field | Isi |
|---|---|
| `id` | `sci-00-c3-l08` |
| `chapter` | `3. Kaidah Kekekalan` |
| `lesson_type` | `challenge` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa melakukan cek daya 30 detik pada 2 konteks dengan dua jalur hitung yang cocok. |
| `duration_min` / `estimated_seconds` | 8′ / 480 |
| `prerequisites` | `sci-00-c3-l07` |
| `difficulty` | `medium` |
| `unit` | `W` |
| `image.alt_text` | "Tanpa diagram. Dua kolom berdampingan berisi jalur BIlv dan jalur I kuadrat dikali R." |
| `tags` | `cek-daya`, `30-detik`, `cross-check`, `audit` |
| `mastery_weight` | 0,8 |
| `x-maps_to` | 18, 20 |
| `x-if_not_mastered` | Hanya menghitung satu jalur; memaksakan angka agar cocok tanpa menelusuri satuan. |

**Blok:** `stimulus` → `question` → `feedback` → `explanation` → `cfu`.

**Aktivitas / simulasi.** Timer 30 detik, dua kolom. Kiri `P = B·I·l·v = F·v`; kanan `P = I²·R = ε·I`. Data latihan soal 18: kiri `0,4 × 0,40 × 0,50 × 10 = 0,80 W`, kanan `0,40² × 5 = 0,80 W`. Jika beda, tombol **Lacak** menyorot satuan sebelum angka.

**Soal formatif (`questions[]`).**
1. `mcq` — Haruskah `B·I·l·v` sama dengan `I²·R`? **A Ya** · B Tidak · C Hanya jika R besar · D Hanya jika v kecil.
2. `find_error` — Baris mana yang salah jika kiri `0,08 W` dan kanan `0,80 W`? *Kunci: baris yang menghilangkan faktor `l = 0,50 m`.*

**Hints (`hints[][]`).** H1 *"Dua jalur itu menghitung besaran apa?"* → H2 *"Samakan `B·I·l·v` dengan `I²·R`."* → H3 *"Cek faktor panjang pada jalur kiri."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Kedua jalur mengukur daya yang sama, jadi 0,80 W di dua sisi mengunci jawaban."* `unit_error`: *"Jawabanmu mendekat. Di mana satuan berubah? Panjang harus dalam meter."* `arithmetic`: *"Rumusmu pas; hitung ulang perkalian kiri."*

**Explanation stepper (`explanation_steps[]`).** (1) Tulis jalur mekanik. (2) Tulis jalur listrik. (3) **Cek cepat:** kedua nilai sama; bila tidak, periksa satuan dulu.

**CFU (`cfu`).** `question_id: sci00-c3-l08-cfu`; prompt *"Jika dua jalur daya berbeda, apa yang dicek dulu?"*; expected *"Satuan dan arah"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: tombol_lacak`.

---

### SCI-00-C3-L09 — Bisakah kawat 50 cm bikin 2,0 volt?

| Field | Isi |
|---|---|
| `id` | `sci-00-c3-l09` |
| `chapter` | `3. Kaidah Kekekalan` |
| `lesson_type` | `worked_example` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa memilih orde 2,0 V dari tiga prediksi; `LO2:` menghitung `ε`, `I`, arah, dan cek daya dengan minimal 3 dari 3 soal benar. |
| `duration_min` / `estimated_seconds` | 9′ / 540 |
| `prerequisites` | `sci-00-c1-l01`, `sci-00-c1-l02`, `sci-00-c1-l03`, `sci-00-c2-l04`, `sci-00-c3-l08` |
| `difficulty` | `hard` |
| `unit` | `V` |
| `image.alt_text` | "Rel-U dengan kawat geser 0,50 m, medan masuk bidang, vektor v kali B menunjuk ke atas di ujung kawat." |
| `tags` | `worked-example`, `audit-4-langkah`, `ggl-gerak`, `nomor-18` |
| `mastery_weight` | 1,0 |
| `x-maps_to` | 18 (hasil kanonik 2,0 V dan 0,40 A) |
| `x-if_not_mastered` | Memilih 200 V; mengetik 50 ke kolom meter; arah CW; `I = ε·R`. |

**Blok:** `stimulus` → `worked_step` → `unit_check` → `guided_question` → `cfu`. Satu layar satu ide: **hook prediksi terpisah dari slider**, slider terpisah dari stepper.

**Aktivitas / simulasi.**
1. **Hook prediksi (0,02 / 2 / 200 V).** *"Kawat 50 cm digeser 10 m/s dalam medan 0,4 T. Sebelum dihitung, menurutmu ggl-nya: 0,02 V, 2,0 V, atau 200 V?"* Siswa mengunci tebakan; belum ada koreksi benar/salah, hanya pertanyaan: *"Pangkat berapa yang kamu pakai untuk 50 cm?"*
2. **Slider `l · v · B` + panel satuan hidup.** Nilai awal data latihan soal 18: `l = 0,50 m`, `v = 10 m/s`, `B = 0,4 T`. Panel menuliskan `m × (m/s) × (kg·A⁻¹·s⁻²) = kg·m²·A⁻¹·s⁻³ = V`. Jika `50` diketik di kolom meter, panel amber: *"Satuan panel masih m, tapi kamu mengetik 50 cm. Ubah dulu."* Panel arah menampilkan `x̂ × (−ẑ) = +ŷ`.
3. **Stepper 4 langkah** terbuka bertahap.

**Soal lengkap (`questions[]`, 3 soal).**

**Q1 — Prediksi orde.** `mcq`
Stem: *"Pilih ggl yang paling masuk akal: 0,02 V / 2,0 V / 200 V."*
- H1 *"Angka mana yang perlu dibulatkan dulu?"*
- H2 *"Bulatkan tiap faktor sebelum mengalikan."*
- H3 *"Hasil kasar sekitar dua, berarti pangkatnya nol."*
- Kunci: **2,0 V**.
- Feedback per distraktor (reason-first):
  - `0,02 V` → *"Konversi panjang menggeser pangkat, jadi mustahil turun dua tingkat dari hasil kasar. Cek lagi 50 cm = 0,50 m."*
  - `200 V` → *"Pangkat naik dua tingkat karena angka 50 dibiarkan sebagai meter. Ingat 25 cm = 0,25 m."*
- `feedback_map.correct`: *"Benar! Pembulatan memberi orde 10⁰ V, sesuai 2,0 V."*

**Q2 — Hitung dan tunjukkan satuan.** `numeric_unit`
Stem: *"Hitung `ε = B·l·v` untuk data di atas, lengkap dengan satuan."*
- H1 *"Satuan apa yang harus muncul sebelum angka dikali?"*
- H2 *"Substitusi berantai: `0,4 T × 0,50 m × 10 m/s`."*
- H3 *"Kalikan dua faktor dulu, lalu faktor kecepatan; sertakan V di akhir."*
- Kunci: **2,0 V** (`value 2,0`, `unit V`, `tolerance 0,01`).
- Feedback per distraktor:
  - `0,20 V` → *"Faktor kecepatan belum masuk. Rumusnya tiga faktor, bukan dua."*
  - `20 V` → *"Desimal meleset: `0,4 × 0,50 = 0,20` sebelum dikali 10."*
  - `200 V` → *"Angka 50 cm masih dipakai sebagai meter. Ubah ke 0,50 m."*
  - `2,0 T·m` → *"Angka benar, satuan belum selesai. Kalikan dengan m/s agar menjadi V."*
- `feedback_map.correct`: *"Benar! Tiga faktor `B`, `l`, dan `v` menghasilkan 2,0 V setelah satuan dibatalkan menjadi volt."*

**Q3 — Arah, arus, dan cek daya.** `mcq`
Stem: *"Tentukan arah arus, besar arus, dan cek dayanya (`R = 5 Ω`)."*
- H1 *"Gambar dulu arah v dan B sebelum menyentuh angka."*
- H2 *"Gunakan `x̂ × (−ẑ) = +ŷ`, lalu `I = ε/R`."*
- H3 *"Hitung `2,0/5`, lalu samakan dua jalur daya."*
- Kunci: **Q→P (CCW), `I = 0,40 A`, daya `0,80 W` di dua jalur**.
- Feedback per distraktor:
  - `I = 10 A` → *"Itu hasil `ε·R`. Hukum Ohm memakai `ε/R`."*
  - `CW (P→Q)` → *"Fluks masuk bertambah, jadi medan induksi keluar bidang. Dengan `v × B` ke atas, arahnya CCW."*
  - `0,08 W` → *"Satu faktor panjang hilang dari `B·I·l·v`. Panjang yang dipakai 0,50 m."*
  - `I = 0,40 A` tetapi CW → *"Angka sudah benar. Arah tertukar karena urutan silang dibalik."*
- `feedback_map.correct`: *"Benar! Arah Q→P, arus 0,40 A, dan dua jalur daya sama di 0,80 W."*

**Explanation stepper (`explanation_steps[]`, 4 langkah).**

| Langkah | Judul | Isi dan `unit_check` |
|---|---|---|
| 1/4 | Ubah ke SI | `l = 50 cm = 0,50 m`. Satuan di samping angka. |
| 2/4 | Prediksi arah dan orde | `x̂ × (−ẑ) = +ŷ`; orde `10⁰ V`. |
| 3/4 | Hitung berantai | `ε = 0,4 × 0,50 × 10 = 2,0 V`; `I = 2,0/5 = 0,40 A`; Q→P (CCW). |
| 4/4 | **Cek cepat:** tutup dengan daya | `B·I·l·v = 0,80 W` dan `I²R = 0,40² × 5 = 0,80 W`. Cocok. |

**CFU (`cfu`).** `question_id: sci00-c3-l09-cfu`; prompt *"Rangkaian diputus, kawat tetap bergerak. Apa yang terjadi pada ε dan I?"*; expected *"ε tetap 2,0 V, I = 0 A, daya 0 W"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: buka_langkah_2`. Dua benar pada konteks berbeda diperlukan sebelum selesai.

---

## Chapter 4 — Kaidah Konsistensi & Model

### SCI-00-C4-L10 — Apakah grafik itu gambar, atau laju? *(Dari Prediksi ke Model: Membaca Grafik)*

| Field | Isi |
|---|---|
| `id` | `sci-00-c4-l10` |
| `chapter` | `4. Kaidah Konsistensi & Model` |
| `lesson_type` | `simulation` |
| `template_version` | `1.0.0` |
| `objectives` | `LO1:` Siswa menerjemahkan empat segmen `Φ(t)` menjadi `dΦ/dt` dan tanda ggl, minimal 3 dari 4 segmen benar. |
| `duration_min` / `estimated_seconds` | 8′ / 480 |
| `prerequisites` | `sci-00-c2-l06`; MTH-01-C3-L09 |
| `difficulty` | `medium` |
| `unit` | `Wb/s` |
| `image.alt_text` | "Grafik fluks terhadap waktu bersebelahan dengan grafik ggl; empat segmen diberi sorotan kemiringan." |
| `tags` | `grafik`, `fluks`, `turunan`, `model`, `pendalaman` |
| `mastery_weight` | 0,9 |
| `x-maps_to` | 17, 18 |
| `x-if_not_mastered` | Membaca nilai `Φ` sebagai `ε`; mengira grafik naik berarti ggl naik terus. |

**Blok:** `stimulus` → `simulation` → `guided_question` → `cfu`.

**Aktivitas / simulasi.** Grafik `Φ(t)` bersisian dengan `ε(t) = −N·dΦ/dt`. Empat segmen: datar, naik linear, turun linear, naik curam. Siswa menyeret kartu **nol / positif konstan / negatif konstan / besar** sebelum grafik bawah muncul. Label: *"Ketinggian grafik bukan ggl; kemiringannya yang jadi ggl."*

**Soal formatif (`questions[]`).**
1. `mcq` — Segmen `Φ(t)` horizontal. `ε`? **A Nol** · B Maksimum · C Negatif · D Sama dengan Φ.
2. `direction` — Segmen turun linear: tanda perubahan fluks dan arah ggl? *Kunci: negatif, ggl menentang penurunan.*

**Hints (`hints[][]`).** H1 *"Apa yang terjadi pada kemiringan?"* → H2 *"Gunakan `ε = −N·dΦ/dt`."* → H3 *"Garis horizontal tidak berubah, turunan nol."*

**Feedback map (`feedback_map`).** `correct`: *"Benar! Ggl mengikuti kemiringan fluks, bukan ketinggian grafiknya."* `concept_confusion`: *"Fluks besar belum tentu bikin ggl; lihat apakah garisnya miring."* `sign_direction`: *"Tanda minus berarti arah menentang perubahan, bukan nilai negatif."*

**Explanation stepper (`explanation_steps[]`).** (1) Lihat segmen, bukan titik. (2) Baca kemiringan `dΦ/dt`. (3) **Cek cepat:** segmen datar harus memberi ggl nol.

**CFU (`cfu`).** `question_id: sci00-c4-l10-cfu`; prompt *"Segmen Φ horizontal, berapa ε?"*; expected *"0"*; `passing_score: 0,55`; `max_attempts: 3`; `on_fail: sorot_kemiringan`.

---

## Lampiran A — Pemetaan lesson ke capstone

| Lesson | 17 | 18 | 19 | 20 | Peran utama |
|---|:--:|:--:|:--:|:--:|---|
| C1-L01 | ✓ | ✓ | ✓ | | Dimensi dan konversi panjang |
| C1-L02 | ✓ | ✓ | ✓ | ✓ | Audit satuan pra-hitung |
| C1-L03 | ✓ | ✓ | | ✓ | Orde dan estimasi awal |
| C2-L04 | | ✓ | ✓ | | Tangan kanan dan `v × B` |
| C2-L05 | ✓ | ✓ | | | Medan asal versus induksi |
| C2-L06 | ✓ | ✓ | | | Lenz melawan perubahan |
| C3-L07 | | ✓ | | ✓ | Kekekalan daya |
| C3-L08 | | ✓ | | ✓ | Cek daya 30 detik |
| C3-L09 | | ✓ | | | Audit 4 langkah, worked example |
| C4-L10 | ✓ | ✓ | | | Membaca laju dari grafik |

## Lampiran B — Challenge Set dan Course Challenge

| Unit | Jumlah soal | Tipe minimal | Ambang |
|---|---:|---|---|
| Challenge Set Chapter 1 | 6 | `numeric_unit`, `mcq`, `find_error` | `m_eff ≥ 0,70` |
| Challenge Set Chapter 2 | 6 | `direction`, `mcq`, `short_reasoning` | `m_eff ≥ 0,70` |
| Challenge Set Chapter 3 | 6 | `numeric_unit`, `find_error`, `mcq` | `m_eff ≥ 0,70` |
| Challenge Set Chapter 4 | 5 | `direction`, `mcq`, `short_reasoning` | `m_eff ≥ 0,70` |
| Course Challenge | 12 | 4 tipe; 50% lama, 30% transfer dekat, 20% konteks baru | `m_eff ≥ 0,80` |

Course Challenge memakai empat konteks kanonik 17–20 dengan **50,3 mV**, **2,0 V dan 0,40 A**, **0,50 A ke bawah (F/L dalam N/m)**, serta **550 V dan 0,80 A**. Kunci jawaban hanya untuk `akademi.group_teacher`.

## Lampiran C — Verifikasi dan data kanonik

| Pemeriksaan | Hasil |
|---|---|
| Panjang | `25 cm = 0,25 m`; `50 cm = 0,50 m` |
| Luas | `20 cm² = 2 × 10⁻³ m²` |
| Silang | `x̂ × (−ẑ) = +ŷ` (kanan × masuk = atas) |
| Daya | `0,80 W` di dua jalur soal 18; `440 W` di dua sisi soal 20 |

| Soal | Hasil kanonik | Catatan |
|---|---|---|
| 17 | **50,3 mV** | Menentang kenaikan arus |
| 18 | **2,0 V; 0,40 A** | Q→P (CCW) |
| 19 | **0,50 A ke bawah** | `F/L` dalam **N/m**; tolak-menolak |
| 20 | **550 V; 0,80 A** | Daya 440 W kekal |

## Lampiran D — Gejala cepat untuk guru

| Gejala | Rujukan | Tindakan |
|---|---|---|
| Angka 50 dipakai sebagai meter | C1-L01, C3-L09 | Panel satuan hidup |
| Menjawab 0,02 atau 200 V | C1-L03, C3-L09 | Ulangi hook 20 detik |
| Arus CW padahal `B` masuk | C2-L04, C2-L05 | Putar tangan kanan 3D |
| "Lenz melawan arus" | C2-L06 | Toggle arus turun 4 → 0 |
| `I = ε·R` | C3-L07, C3-L09 | Audit langkah 3 |
| Tegangan trafo naik, arus ikut naik | C3-L07 | Sankey 440 W |
| Membaca `Φ` sebagai `ε` | C4-L10 | Sorot kemiringan grafik |
