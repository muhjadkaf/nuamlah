---
kode: PHY-02
judul: Medan Magnet & Gaya
versi_template: TEMPLATE-KANONIK v1.0.0
status: draft siap review guru
bahasa: id
cakupan: 4 chapter / 12 lesson
gamification: karma Odoo via semut_academy_bridge
---

# PHY-02 — Medan Magnet & Gaya

**Course:** `PHY-02` · **Posisi dalam DAG:** prasyarat langsung `PHY-03` (induksi elektromagnetik + capstone soal 17–20) · **Total:** 4 chapter, 12 lesson, ±100 menit efektif.

Dokumen ini memakai **`TEMPLATE-KANONIK.md` v1.0.0**. Setiap lesson memakai kode `PHY-02-Cn-Lnn`, judul berbentuk pertanyaan, objective terukur, durasi, prasyarat, `lesson_type`, simulasi, 1–2 soal formatif, `mastery_weight`, tag, pemetaan ke soal, dan gejala bila gagal. Satu-satunya angka gamification yang ditampilkan adalah **karma**.

Lesson **`PHY-02-C3-L02`** adalah *fully worked lesson* "Fluks vs Perubahan Fluks"; rujukan aliasnya **`PHY-02/2.3`** dipakai lintas course dan **dibuka ulang di `PHY-03`**.

---

## 1. Konvensi & data kanonik

- Desimal memakai koma: `0,40 A`, bukan `0.40 A`.
- `[HP]` = **hard prerequisite**: wajib mastery ≥0,80 sebelum soal **17–20** di `PHY-03`.
- `[PR]` = pendukung/refresh; tidak mengunci capstone.
- `mastery_weight` di seluruh lesson berjumlah **1,00**.
- Simbol: `μ₀ = 4π×10⁻⁷ T·m/A`, sehingga `μ₀/(2π) = 2×10⁻⁷`.

### Data kanonik capstone — jangan diganti

| Soal | Data kanonik | Hasil kanonik |
|---|---|---|
| 17 | `N = 500`, `ℓ = 0,25 m`, `A = 2×10⁻³ m²`, `ΔI = 4 A`, `Δt = 0,2 s` | `L = 2,513×10⁻³ H`, `ΔI/Δt = 20 A/s`, **50,3 mV** |
| 18 | `ℓ = 50 cm = 0,50 m`, `v = 10 m/s`, `B = 0,4 T`, `R = 5 Ω` | **2,0 V**; **0,40 A CCW** (`Q→P`) |
| 19 | `I_P = 0,4 A ke atas`, `d = 10 cm = 0,10 m`, `F/L = 4×10⁻⁷ N/m`, tolak | **`I_Q = 0,50 A ke bawah`** |
| 20 | `N_p = 400`, `N_s = 2000`, `V_p = 110 V`, `V_p I_p = 440 W` | **550 V**; **0,80 A** |

> **Banner satuan soal 19:** besaran yang diberikan adalah gaya **per satuan panjang**, jadi satuannya **N/m**, bukan N. Asumsi ini dipakai konsisten; bila yang dimaksud gaya total, jawaban bergantung pada panjang kawat. Jadikan prompt diskusi forum, bukan koreksi diam-diam.

### Varian latihan berlabel — BUKAN data kanonik

| Label varian | Angka | Pemakaian |
|---|---|---|
| `Varian-B/kawat` | `B = 0,50 T` | Eksplorasi pembacaan meter di luar `B = 0,4 T` soal 18 |
| `Varian-B/panjang` | `ℓ = 0,40 m` | Uji sensitivitas gaya di luar `ℓ = 0,50 m` soal 18 |
| `Varian-B/arus` | `I = 20 A` | Uji linearitas `B ∝ I` di luar `I_P = 0,4 A` soal 19 |
| `Varian-B/jarak` | `d = 1 cm = 0,01 m` | Uji `B ∝ 1/d` di luar `d = 10 cm` soal 19 |

Angka-angka di atas **hanya** varian berlabel dan tidak boleh menggantikan data kanonik.

---

## 2. Penanda hard prerequisite `[HP]`

| Lesson | Status | Dipakai soal | Alasan |
|---|---|---|---|
| `PHY-02-C1-L01` | `[HP]` | 17, 19 | `B = μ₀I/(2πd)` memberi konstanta `2×10⁻⁷` pada `F/L` |
| `PHY-02-C1-L02` | `[HP]` | 18, 19 | Tangan kanan menentukan CCW dan arah tolak menolak |
| `PHY-02-C1-L03` | `[HP]` | 17 | `n = N/ℓ` dan `B = μ₀nI` dasar induktansi |
| `PHY-02-C2-L01` | `[HP]` | 18 | `F = B I ℓ` dipakai audit `Fv = I²R` |
| `PHY-02-C2-L02` | `[HP]` | 19 | `F/L = μ₀I₁I₂/(2πd)` dan satuan N/m |
| `PHY-02-C2-L03` | `[HP]` | 18 | Keseimbangan gaya + audit daya |
| `PHY-02-C3-L01` | `[HP]` | 17, 18 | `Φ = BA cos θ`, Wb, dan `NΦ` |
| `PHY-02-C3-L02` | `[HP]` | 17, 18 | `ΔΦ/Δt`; fully worked, alias `PHY-02/2.3` |
| `PHY-02-C3-L03` | `[HP]` | 17, 18 | Peta konsep `B → Φ → ε` mencegah Φ_static dianggap sumber ggl |
| `PHY-02-C4-L02` | `[HP]` | 19 | Resolusi N versus N/m |
| `PHY-02-C1-L04` | `[PR]` | tidak langsung | Kerapatan garis membantu membaca peta medan |
| `PHY-02-C4-L01` | `[PR]` | tidak langsung | Meter dan eksperimen virtual memperkuat intuisi |

---

## 3. Peta lesson

| # | Kode | Judul singkat | `lesson_type` | Menit | `mastery_weight` | `[HP]` |
|---|---|---|---|---:|---:|---|
| 1 | `PHY-02-C1-L01` | Kawat lurus `B = μ₀I/(2πd)` | `simulation` | 8 | 0,10 | `[HP]` |
| 2 | `PHY-02-C1-L02` | Aturan tangan kanan | `concept` | 7 | 0,08 | `[HP]` |
| 3 | `PHY-02-C1-L03` | Solenoida `B = μ₀nI`, `n` vs `N` | `simulation` | 9 | 0,10 | `[HP]` |
| 4 | `PHY-02-C1-L04` | Pendalaman: Peta Medan & Kerapatan Garis | `concept` | 7 | 0,06 | `[PR]` |
| 5 | `PHY-02-C2-L01` | Gaya `F = B I ℓ` | `simulation` | 8 | 0,10 | `[HP]` |
| 6 | `PHY-02-C2-L02` | Gaya antar kawat `F/L` | `simulation` | 9 | 0,10 | `[HP]` |
| 7 | `PHY-02-C2-L03` | Pendalaman: Keseimbangan Gaya & Audit Daya | `simulation` | 8 | 0,08 | `[HP]` |
| 8 | `PHY-02-C3-L01` | `Φ = BA cos θ` & fluks sebagai garis tembus | `simulation` | 8 | 0,10 | `[HP]` |
| 9 | `PHY-02-C3-L02` | **Fluks vs Perubahan Fluks** (`PHY-02/2.3`) | `worked_example` | 12 | 0,14 | `[HP]` |
| 10 | `PHY-02-C3-L03` | Peta konsep `B → Φ → ε` | `concept` | 7 | 0,08 | `[HP]` |
| 11 | `PHY-02-C4-L01` | Meter medan & eksperimen virtual kawat sejajar | `simulation` | 8 | 0,04 | `[PR]` |
| 12 | `PHY-02-C4-L02` | Resolusi satuan N vs N/m | `challenge` | 6 | 0,02 | `[HP]` |

---

### Judul pertanyaan per lesson

| Kode | Judul pertanyaan |
|---|---|
| `PHY-02-C1-L01` | Seberapa kuat medan di sekitar kawat lurus berarus? |
| `PHY-02-C1-L02` | Bagaimana tangan kanan memberi arah medan dan gaya? |
| `PHY-02-C1-L03` | Apa bedanya `n` dan `N` pada solenoida `B = μ₀nI`? |
| `PHY-02-C1-L04` | Apa yang diketahui dari kerapatan garis medan? |
| `PHY-02-C2-L01` | Berapa gaya pada kawat berarus dalam medan `F = B I ℓ`? |
| `PHY-02-C2-L02` | Mengapa dua kawat sejajar saling tarik atau tolak dengan `F/L = μ₀ I₁ I₂/(2πd)`? |
| `PHY-02-C2-L03` | Bagaimana gaya seimbang dan audit daya saling menguatkan? |
| `PHY-02-C3-L01` | Apa arti `Φ = BA cos θ` dan satuan Wb? |
| `PHY-02-C3-L02` | Apa yang lebih menentukan ggl: besar fluks atau seberapa cepat fluks berubah? |
| `PHY-02-C3-L03` | Bagaimana rantai konsep `B → Φ → ε` bekerja? |
| `PHY-02-C4-L01` | Bagaimana membaca meter medan dan eksperimen virtual kawat sejajar? |
| `PHY-02-C4-L02` | Kapan besaran itu N, dan kapan N/m? |

Judul di atas juga dipakai sebagai heading tiap lesson; untuk `PHY-02-C3-L02` judul ini menjadi **`judul pertanyaan`** eksplisit di blok worked lesson.

---

## Chapter 1 — Sumber Medan

### `PHY-02-C1-L01` — Seberapa kuat medan di sekitar kawat lurus berarus? `[HP]`

- **objective:** Siswa dapat memakai `B = μ₀ I/(2π d)`, mengenali `B ∝ I` dan `B ∝ 1/d`, serta menghitung medan pada jarak tertentu dengan satuan tesla.
- **durasi:** 8 menit.
- **prasyarat:** `PHY-01-C1-L02` (`I = Q/Δt`); notasi ilmiah (dari `MTH-01`).
- **`lesson_type`:** `simulation`.
- **simulasi:** Kawat vertikal dengan slider `I` dan probe jarak `d` yang bisa diseret; jarum kompas virtual dan pembacaan `B` muncul bersamaan; panjang langkah `d` digambar sebagai garis putus-putus.
- **soal formatif:**
  1. *Dari data kanonik soal 19, `I_P = 0,4 A` dan `d = 10 cm = 0,10 m`. Berapa `B` di tempat kawat Q?* Kunci: `B = 2×10⁻⁷ × 0,4/0,10 = 8×10⁻⁷ T`. Umpan balik: "Benar! Konstanta `μ₀/(2π) = 2×10⁻⁷` langsung muncul dari rumus. Jangan lupa `10 cm = 0,10 m`. `+20 karma`."
  2. *Tanpa menghitung ulang: bila `d` digandakan dan `I` tetap, apa yang terjadi pada `B`?* Kunci: `B` menjadi setengahnya. Umpan balik: "Tepat — hubungannya `1/d`, bukan `1/d²`. Itu khas kawat lurus tak hingga. `+20 karma`."
- **`mastery_weight`:** 0,10.
- **tag:** `kawat-lurus`, `medan-magnet`, `tesla`, `invers-jarak`, `HP`.
- **pemetaan ke soal:** `[HP]` → 17 (sumber medan dari arus), 19 (`I_P = 0,4 A`, `d = 10 cm`).
- **gejala bila gagal:** Memakai `d` dalam sentimeter; tertukar `μ₀` dan `μ₀/(2π)`; mengira `B ∝ d`; menyebut hasil dalam ampere.

---

### `PHY-02-C1-L02` — Bagaimana tangan kanan memberi arah medan dan gaya? `[HP]`

- **objective:** Siswa dapat menentukan arah medan di sekitar kawat lurus (ibu jari = arus, jari melingkar = medan), arah gaya pada kawat berarus (`I × B`), dan arah hubungan tarik/tolak dua kawat sejajar.
- **durasi:** 7 menit.
- **prasyarat:** `PHY-02-C1-L01`; `PHY-01-C1-L02` (arah arus konvensional).
- **`lesson_type`:** `concept`.
- **simulasi:** Kartu tangan kanan 3D yang bisa diputar; tombol toggle "medan kawat" dan "gaya Lorentz"; simbol `•` (keluar bidang) dan `×` (masuk bidang) muncul di titik probe.
- **soal formatif:**
  1. *Data kanonik soal 18: `v` ke kanan, `B = 0,4 T` masuk bidang. Ke mana arah `v × B` dan arah arus induksi?* Kunci: `v × B` **ke atas** ⇒ arus **Q→P**, rangkaian **CCW**. Umpan balik: "Benar! Tangan kanan: telunjuk `v`, jari tengah `B`, ibu jari `v × B` ke atas. `+20 karma`."
  2. *Data kanonik soal 19: arus P ke atas dan gaya bersifat **tolak**. Ke mana arus Q?* Kunci: **ke bawah** (berlawanan arah). Umpan balik: "Menarik! Searah ⇒ tarik; berlawanan ⇒ tolak. Kata 'tolak' sudah memberi arah sebelum angka dihitung. `+20 karma`."
- **`mastery_weight`:** 0,08.
- **tag:** `tangan-kanan`, `arah-medan`, `cross-product`, `tarik-tolak`, `HP`.
- **pemetaan ke soal:** `[HP]` → 18 (CCW), 19 (tolak ⇒ arah berlawanan).
- **gejala bila gagal:** Memakai tangan kiri; tertukar `v × B` dengan `B × v`; mengira searah selalu tolak; bingung membedakan simbol `•` dan `×`.

---

### `PHY-02-C1-L03` — Apa bedanya `n` dan `N` pada solenoida `B = μ₀ n I`? `[HP]`

- **objective:** Siswa dapat membedakan `N` (jumlah lilitan) dari `n = N/ℓ` (kerapatan lilitan per meter), menghitung `B = μ₀ n I`, dan menjelaskan mengapa induktansi kemudian bergantung pada `N²`.
- **durasi:** 9 menit.
- **prasyarat:** `PHY-02-C1-L01`, `PHY-02-C1-L02`; pembagian bilangan berskala.
- **`lesson_type`:** `simulation`.
- **simulasi:** Kumparan dengan slider `N` dan `ℓ`; panel menampilkan `n = N/ℓ`, `B = μ₀ n I`, dan-medan di dalam kumparan. Tombol "Lipat ganda N" menunjukkan `n` ×2 dan `B` ×2, dengan catatan ke `PHY-03`: `L ∝ N²`.
- **soal formatif:**
  1. *Data kanonik soal 17: `N = 500`, `ℓ = 0,25 m`. Berapa `n`?* Kunci: `n = 500/0,25 = 2000 lilitan/m`. Umpan balik: "Benar! `N` banyaknya lilitan; `n` kerapatannya per meter. Ini yang masuk ke `B = μ₀ n I`. `+20 karma`."
  2. *Jika `N` digandakan dengan `ℓ` tetap, apa yang terjadi pada `B`, dan mengapa `L` di `PHY-03` naik empat kali?* Kunci: `B` ×2; fluks per lilitan ×2 **dan** ikutan ×2 ⇒ `L ∝ N²`. Umpan balik: "Pas. Dua faktor `N` itulah yang sering terlewat. `+20 karma`."
- **`mastery_weight`:** 0,10.
- **tag:** `solenoida`, `kerapatan-lilitan`, `n-vs-N`, `induktansi`, `HP`.
- **pemetaan ke soal:** `[HP]` → 17 (`N = 500`, `ℓ = 0,25 m`, `n = 2000 m⁻¹`).
- **gejala bila gagal:** Memasukkan `N` langsung ke `B = μ₀ n I`; mengira `n` satuan tesla; membalik `N/ℓ`; mengira `L ∝ N` karena `B ∝ N`.

---

### `PHY-02-C1-L04` — Apa yang diketahui dari kerapatan garis medan? `[PR]`

- **objective:** Siswa dapat membaca arah medan dari garis singgung, membandingkan kekuatan medan dari kerapatan garis, dan menjelaskan mengapa garis medan tidak saling memotong.
- **durasi:** 7 menit.
- **prasyarat:** `PHY-02-C1-L01`, `PHY-02-C1-L02`.
- **`lesson_type`:** `concept`.
- **simulasi:** Editor peta medan: siswa menggeser kawat/kumparan dan mengamati rapat-jarangnya garis; overlay kuantitatif `B` muncul setelah prediksi dikirim. Diagram SVG memakai `<title>` dan `<desc>`, misalnya *"Garis melingkar mengelilingi kawat vertikal; arah berlawanan jarum jam di sisi kiri."*
- **soal formatif:**
  1. *Dua titik pada peta memiliki kerapatan garis banding `2 : 1`. Berapa perbandingan `B`?* Kunci: `2 : 1`, searah kerapatan. Umpan balik: "Benar. Kerapatan garis adalah representasi besarnya `B`, bukan jumlah garis fisik. `+20 karma`."
  2. *Mengapa dua garis medan tidak boleh berpotongan?* Kunci: satu titik hanya punya satu arah `B`. Umpan balik: "Hampir! Kalau berpotongan, satu titik punya dua arah sekaligus — mustahil untuk vektor tunggal. `+20 karma`."
- **`mastery_weight`:** 0,06.
- **tag:** `peta-medan`, `kerapatan-garis`, `visualisasi`, `PR`.
- **pemetaan ke soal:** `[PR]` → tidak mengunci 17–20; mendukung interpretasi medan pada 18–19.
- **gejala bila gagal:** Mengira garis adalah lintasan nyata partikel; membaca kerapatan sebagai arah; mengira garis boleh berpotongan di dekat kawat.

---

## Chapter 2 — Gaya

### `PHY-02-C2-L01` — Berapa gaya pada kawat berarus dalam medan `F = B I ℓ`? `[HP]`

- **objective:** Siswa dapat menghitung `F = B I ℓ sin θ`, mengenali maximum pada `θ = 90°`, menentukan arah dengan tangan kanan, dan menghubungkan gaya dengan daya mekanik `Fv`.
- **durasi:** 8 menit.
- **prasyarat:** `PHY-02-C1-L02`, `PHY-01-C2-L01`.
- **`lesson_type`:** `simulation`.
- **simulasi:** Rel-U dengan kawat geser; slider `B`, `I`, `ℓ`, `θ`; panah gaya muncul sebelum angka ditampilkan; tombol "Tampilkan daya `Fv`".
- **soal formatif:**
  1. *Data kanonik soal 18: `B = 0,4 T`, `I = 0,40 A`, `ℓ = 0,50 m`, tegak lurus. Berapa `F`?* Kunci: `F = 0,4 × 0,40 × 0,50 = 0,08 N`. Umpan balik: "Benar. `50 cm = 0,50 m`. Gaya ini nanti dikali `v = 10 m/s` menjadi `0,80 W`. `+20 karma`."
  2. *Bila kawat dibuat sejajar `B`, apa yang terjadi pada `F`?* Kunci: `F = 0` karena `sin 0° = 0`. Umpan balik: "Hampir! Arah relatif antara kawat dan medan sama pentingnya dengan besarnya. `+20 karma`."
- **`mastery_weight`:** 0,10.
- **tag:** `gaya-magnet`, `BIl`, `sin-theta`, `Fv`, `HP`.
- **pemetaan ke soal:** `[HP]` → 18 (`F = 0,08 N`, audit `0,80 W`).
- **gejala bila gagal:** Lupa konversi `50 cm`; memakai `ℓ` dalam centimeter; mengabaikan `sin θ`; tertukar arah gaya dengan arah medan.

---

### `PHY-02-C2-L02` — Mengapa dua kawat sejajar saling tarik atau tolak dengan `F/L = μ₀ I₁ I₂/(2πd)`? `[HP]`

- **objective:** Siswa dapat menghitung gaya **per satuan panjang** `F/L = μ₀ I₁ I₂/(2πd) = 2×10⁻⁷ I₁ I₂/d`, menyatakan hasil dalam **N/m**, dan menyimpulkan tarik untuk arus searah serta tolak untuk arus berlawanan.
- **durasi:** 9 menit.
- **prasyarat:** `PHY-02-C1-L01`, `PHY-02-C1-L02`.
- **`lesson_type`:** `simulation`.
- **simulasi:** Dua kawat sejajar dengan toggle arah masing-masing, slider `I₁`, `I₂`, `d`, dan `L`; banner **N/m** tetap terlihat; tombol "Kalikan dengan L" mengubah ke gaya total dalam N secara eksplisit.
- **soal formatif:**
  1. *Data kanonik soal 19: `I_P = 0,4 A ke atas`, `d = 10 cm = 0,10 m`, `F/L = 4×10⁻⁷ N/m`, bersifat **tolak**. Berapa `I_Q` dan arahnya?* Kunci: `I_Q = (4×10⁻⁷)(2π)(0,10)/[(4π×10⁻⁷)(0,4)] = 0,50 A`, **ke bawah**. Umpan balik: "Benar! Cek cepat: `2×10⁻⁷(0,4×0,5)/0,10 = 4×10⁻⁷ N/m` ✓. Tolak ⇒ arah berlawanan. `+20 karma`."
  2. *Arus Q dibalik menjadi ke atas. Apa yang berubah?* Kunci: besar `F/L` tetap `4×10⁻⁷ N/m`, tetapi sifatnya jadi **tarik**. Umpan balik: "Menarik! Arah arus mengubah tanda gaya, bukan besarnya. `+20 karma`."
- **`mastery_weight`:** 0,10.
- **tag:** `gaya-antar-kawat`, `N-per-m`, `tarik-tolak`, `konstanta-2e-7`, `HP`.
- **pemetaan ke soal:** `[HP]` → 19 (`I_Q = 0,50 A ke bawah`, `F/L = 4×10⁻⁷ N/m`).
- **gejala bila gagal:** Menulis satuan N bukan N/m; memakai `μ₀` tanpa membagi `2π`; membalik aturan tarik/tolak; mengira `d` dalam cm bisa langsung dipakai.

---

### `PHY-02-C2-L03` — Bagaimana gaya seimbang dan audit daya saling menguatkan? `[HP]`

- **objective:** Siswa dapat menyataka kesetaraan gaya magnet dengan gaya tarik eksternal pada kondisi kecepatan tetap, lalu menunjukkan `F v = I² R` sebagai audit konsistensi.
- **durasi:** 8 menit.
- **prasyarat:** `PHY-02-C2-L01`, `PHY-01-C3-L01`, `PHY-01-C3-L03`.
- **`lesson_type`:** `simulation`.
- **simulasi:** Kawat geser ditarik dengan gaya eksternal; toggle "kecepatan tetap" mengunci `F_tarik = F_magnet`; Sankey menampilkan `Fv` di satu sisi dan `I²R` di sisi lain.
- **soal formatif:**
  1. *Data kanonik soal 18: `F_magnet = 0,08 N` dan `v = 10 m/s`. Berapa daya tarik eksternal pada kecepatan tetap?* Kunci: `F_tarik = 0,08 N`; `P = F v = 0,80 W`. Umpan balik: "Benar. Kecepatan tetap berarti resultan gaya nol, tapi sumber tetap melakukan kerja. `+20 karma`."
  2. *Bandingkan dengan `I² R` untuk `I = 0,40 A`, `R = 5 Ω`.* Kunci: `0,40² × 5 = 0,80 W`, sama. Umpan balik: "Pas! Kalau angkanya beda, periksa satuan panjang dan arah arus sebelum mengubah rumus. `+20 karma`."
- **`mastery_weight`:** 0,08.
- **tag:** `keseimbangan-gaya`, `audit-daya`, `Fv-IR`, `HP`.
- **pemetaan ke soal:** `[HP]` → 18 (`0,80 W`), 17 dan 20 sebagai metode audit yang sama.
- **gejala bila gagal:** Mengira gaya seimbang berarti tak ada daya; menjumlahkan `F_magnet + F_tarik`; memakai `P = F/v`; tidak menyadari `Fv` berubah bila `v` digandakan.

---

## Chapter 3 — Fluks

### `PHY-02-C3-L01` — Apa arti `Φ = BA cos θ` dan satuan Wb? `[HP]`

- **objective:** Siswa dapat menghitung fluks magnet `Φ = B A cos θ` dengan `θ` sebagai sudut antara `B` dan normal bidang, menyatakan Wb = T·m², membedakan fluks per lilitan dari ikutan fluks `NΦ`, serta membaca fluks sebagai jumlah garis yang menembus bidang.
- **durasi:** 8 menit.
- **prasyarat:** `PHY-02-C1-L02`; trigonometri dasar dari `MTH-01`.
- **`lesson_type`:** `simulation`.
- **simulasi:** Gelung dapat diputar dan diubah luasnya; garis medan yang menembus gelung dihitung secara visual; pembacaan `Φ` (Wb) dan `NΦ` (Wb-lilitan) muncul berdampingan.
- **soal formatif:**
  1. *Latihan gabungan data kanonik, bukan soal 17–20: pakai `A = 2×10⁻³ m²` (soal 17) dan `B = 0,4 T` (soal 18) dengan `θ = 0°`. Berapa `Φ` per lilitan dan `NΦ` untuk `N = 500`?* Kunci: `Φ = 8×10⁻⁴ Wb`; `NΦ = 0,40 Wb·lilitan`. Umpan balik: "Benar. `cos 0° = 1`, jadi semua garis menembus. Satuannya Wb, bukan T. `+20 karma`."
  2. *Sudut diubah menjadi `θ = 60°`. Berapa `Φ` sekarang?* Kunci: `4×10⁻⁴ Wb` (setengahnya, karena `cos 60° = 0,5`). Umpan balik: "Hampir! Ingat `θ` diukur dari **normal** bidang, bukan dari permukaan. `+20 karma`."
- **`mastery_weight`:** 0,10.
- **tag:** `fluks`, `weber`, `cos-theta`, `ikutan-fluks`, `HP`.
- **pemetaan ke soal:** `[HP]` → 17 (`A`, `N`), 18 (`B`); landasan fully worked di `PHY-02-C3-L02`.
- **gejala bila gagal:** Mengukur `θ` dari bidang, bukan dari normal; memakai `sin θ`; mengira Wb sama dengan T; menjumlahkan `Φ` dan `NΦ` tanpa label.

---

### `PHY-02-C3-L02` — Fully worked: Fluks vs Perubahan Fluks `[HP]`

- **kode kanonik:** `PHY-02-C3-L02`
- **alias rujukan:** **`PHY-02/2.3`** — dipakai lintas course dan **dibuka ulang di `PHY-03`** saat siswa masuk ke ggl induksi.
- **judul pertanyaan:** *Apa yang lebih menentukan ggl: besar fluks atau seberapa cepat fluks berubah?*
- **objective:** Siswa dapat membedakan `Φ` dari `dΦ/dt`, membaca grafik `Φ(t)` dan turunannya berdampingan, menghitung `|ε| = N|ΔΦ/Δt|`, dan memprediksi titik ggl terbesar sebelum menghitung.
- **durasi:** 12 menit.
- **prasyarat:** `PHY-02-C3-L01`; `PHY-01-C1-L03`; konsep gradien dari `MTH-01`.
- **`lesson_type`:** `worked_example`.
- **simulasi:** Gelung dengan **slider luas `A`** dan **slider sudut `θ`**; grafik `Φ(t)` dan `dΦ/dt` tampil **berdampingan** dalam satu panel, sumbu waktu sejajar. Penanda `P`, `Q`, `R` bisa diklik; kursor pada grafik kiri langsung menyorot titik yang sama di grafik kanan. Prediksi siswa dikunci sebelum angka turunan ditampilkan.

#### Panel grafik berdampingan

| Penanda | Kondisi gelung | `Φ(t)` | `dΦ/dt` | Prediksi `|ε|` (N = 1) |
|---|---|---:|---:|---:|
| **P** | Puncak positif, sesaat berhenti berubah | `+0,050 Wb` | `0 Wb/s` | `0 V` |
| **Q** | Melintas nol, kemiringan paling curam | `0 Wb` | maksimum mutlak | **maksimum** |
| **R** | Puncak negatif, sesaat berhenti berubah | `−0,050 Wb` | `0 Wb/s` | `0 V` |

> Inti worked lesson: ggl terbesar **bukan** saat fluks terbesar, melainkan saat grafik `Φ(t)` **melintas nol** dengan gradien terdcuram. Tanda minus pada `ε = −dΦ/dt` menyatakan **arah** (Lenz), bukan nilai negatif.

#### Soal formatif (3 soal, sesuai format fully worked)

**Soal 1 — Membaca dua grafik.**  
Di titik **P**, `Φ = 0,050 Wb` dan grafik `Φ(t)` mendatar. Berapa `ε` untuk satu lilitan?

- **Kunci:** `ε = 0 V`, walaupun `Φ` besarnya `0,050 Wb`.
- **Hint H1:** "Apa yang kamu baca: ketinggian grafik atau kemiringannya?"
- **Hint H2:** "`ε = −N dΦ/dt`; kalau gradien nol, turunannya nol."
- **Umpan balik:** "Benar! Fluks besar dengan gradien nol tidak menghasilkan ggl. Ini mis-konsep paling umum. `+20 karma`."
- **Umpan balik distraktor:** "Belum tepat — hampir! Kamu memakai tinggi grafik. Coba lihat garis singgungnya di titik P. `+5 karma`."

**Soal 2 — Dari perubahan fluks ke `ε = 0,50 V`.**  
Antara **P** dan **Q**, fluks turun dari `0,050 Wb` menjadi `0 Wb` dalam `0,10 s` untuk satu lilitan. Berapa `|ε|`?

- **Kunci:** `|ΔΦ| = 0,050 Wb`; `|ε| = 0,050/0,10 = 0,50 V`.
- **Hint H1:** "Tulis dulu `Φ_akhir − Φ_awal`."
- **Hint H2:** "`|ε| = |ΔΦ|/Δt` untuk `N = 1`."
- **Hint H3:** "`0,050 − 0 = 0,050`; bagi `0,10`."
- **Umpan balik:** "Tepat! `0,50 V`. Perhatikan bahwa pada Q justru `Φ = 0` — di situlah ggl puncaknya. `+20 karma`."
- **Umpan balik distraktor:** "Menarik! Kalau kamu mendapat `5,0 V`, cek penempatan koma pada `0,10 s`. `+5 karma`."

**Soal 3 — Prediksi titik ggl terbesar.**  
Di antara **P**, **Q**, dan **R**, di mana ggl terbesar? Jelaskan dengan kata "gradien".

- **Kunci:** Di **Q**, karena `|dΦ/dt|` paling besar saat `Φ` melintas nol; di P dan R gradien nol sehingga `ε = 0`.
- **Hint H1:** "Bandingkan kemiringan garis singgung, bukan tinggi kurva."
- **Hint H2:** "Untuk rotasi seragam, `Φ = BA cos(ωt)` sehingga `dΦ/dt = −BAω sin(ωt)`."
- **Umpan balik:** "Benar! Prediksi arah dan titik puncak dulu, baru hitung. Ini dipakai ulang di `PHY-03`. `+20 karma`."

#### Check-for-understanding (CFU)

*CFU:* Fluks turun dari `0,050 Wb` menjadi `0,020 Wb` dalam `0,05 s` untuk satu lilitan. Berapa `|ε|`?

- **Kunci:** `|ΔΦ| = 0,030 Wb`; **`|ε| = 0,030/0,05 = 0,60 V`**.
- **Umpan balik bila benar:** "Pas — **0,60 V**. CFU ini dipakai ulang di `PHY-03` sebagai pemeriksaan masuk. `+20 karma`."
- **Umpan balik bila salah:** "Belum tepat. Kurangi dulu: `0,050 − 0,020 = 0,030 Wb`, lalu bagi `0,05 s`. `+5 karma`."

- **`mastery_weight`:** 0,14.
- **tag:** `worked_example`, `dPhi-dt`, `gradien`, `ggl`, `CFU-0,60V`, `PHY-02/2.3`, `dibuka-ulang-PHY-03`, `HP`.
- **pemetaan ke soal:** `[HP]` → 17 (`ΔI/Δt = 20 A/s` → ggl), 18 (`ε = Blv`). Alias `PHY-02/2.3` dipanggil ulang oleh `PHY-03` sebelum capstone.
- **gejala bila gagal:** Menyamakan `Φ` dengan `ε`; mengira `ε` maksimum di puncak `Φ`; mengabaikan tanda minus sebagai "nilai negatif"; tertukar `Δt` dengan `t`; tidak bisa menjelaskan CFU `0,60 V` tanpa melihat hint.

---

### `PHY-02-C3-L03` — Bagaimana rantai konsep `B → Φ → ε` bekerja? `[HP]`

- **objective:** Siswa dapat merangkai `B` (T) → `Φ = BA cos θ` (Wb) → `ε = −N ΔΦ/Δt` (V), dan menjelaskan mengapa medan statis dengan fluks tetap tidak menghasilkan ggl.
- **durasi:** 7 menit.
- **prasyarat:** `PHY-02-C3-L01`, `PHY-02-C3-L02`.
- **`lesson_type`:** `concept`.
- **simulasi:** Peta konsep interaktif dengan tiga kotak; siswa menarik panah berlabel "×A cos θ" dan "d/dt"; klik panah memunculkan contoh kanonik.

```text
B (T)  ── × A cos θ ──▶  Φ (Wb)  ── Δ/Δt (× N) ──▶  ε (V)
                    ▲                       ▲
              luas/sudut berubah      arus/gerak berubah
```

- **soal formatif:**
  1. *Medan tetap, luas tetap, sudut tetap. Berapa `ε`?* Kunci: `0 V`, karena `ΔΦ = 0` meskipun `Φ` bisa besar. Umpan balik: "Benar! Tanpa perubahan tidak ada ggl. `+20 karma`."
  2. *Pasangkan contoh: soal 17 mengubah apa, soal 18 mengubah apa?* Kunci: 17 mengubah `I` ⇒ `B` ⇒ `Φ`; 18 mengubah posisi ⇒ luas yang disapu ⇒ `Φ`. Umpan balik: "Tepat. Dua jalur menuju `ΔΦ`, satu rumus ggl. `+20 karma`."
- **`mastery_weight`:** 0,08.
- **tag:** `peta-konsep`, `B-Phi-epsilon`, `transfer`, `HP`.
- **pemetaan ke soal:** `[HP]` → 17, 18; mencegah kegagalan konsep pada capstone.
- **gejala bila gagal:** Menyatakan "ada B pasti ada ggl"; melompat dari `B` ke `ε` tanpa `Φ`; mengira `N` masuk ke `Φ`, bukan ke `ε`.

---

## Chapter 4 — Aplikasi & Pengukuran

### `PHY-02-C4-L01` — Bagaimana membaca meter medan dan eksperimen virtual kawat sejajar? `[PR]`

- **objective:** Siswa dapat membaca meter dalam tesla dan mengubah mT/µT ke T, serta memverifikasi secara eksperimen bahwa `F/L` berbanding lurus dengan `I₂` dan berbanding terbalik dengan `d`.
- **durasi:** 8 menit.
- **prasyarat:** `PHY-02-C1-L01`, `PHY-02-C2-L02`.
- **`lesson_type`:** `simulation`.
- **simulasi:** Probe digital di dekat kawat; tombol rentang `T / mT / µT`; eksperimen virtual dua kawat dengan slider `I₁`, `I₂`, `d` dan grafik `F/L` terhadap `I₂` yang terplot otomatis.
- **soal formatif:**
  1. *Probe menunjukkan `800 nT` di lokasi kawat Q pada data kanonik soal 19. Nyatakan dalam tesla.* Kunci: `8×10⁻⁷ T`. Umpan balik: "Benar! `800 × 10⁻⁹ T = 8×10⁻⁷ T`, sesuai `B = 2×10⁻⁷ × 0,4/0,10`. `+20 karma`."
  2. *Pada eksperimen virtual, `I_Q` dinaikkan dari `0,50 A` menjadi `1,00 A` dengan arah tetap ke bawah. Apa yang terjadi pada `F/L` dan sifatnya?* Kunci: `F/L` menjadi `8×10⁻⁷ N/m`, tetap **tolak**. Umpan balik: "Tepat. Linier pada `I₂`; arah tidak berubah karena arus relatif tetap berlawanan. `+20 karma`."
- **`mastery_weight`:** 0,04.
- **tag:** `meter-medan`, `simulation`, `konversi-satuan`, `PR`.
- **pemetaan ke soal:** `[PR]` → 19 (verifikasi `I_Q = 0,50 A` dan `F/L = 4×10⁻⁷ N/m`).
- **gejala bila gagal:** Tertukar mT dan µT; mengira grafik `F/L` terhadap `I₂` melengkung; mengira arah berubah saat besar arus digandakan.

---

### `PHY-02-C4-L02` — Kapan besaran itu N, dan kapan N/m? `[HP]`

- **objective:** Siswa dapat membedakan gaya total `F` (N) dari gaya per satuan panjang `F/L` (N/m), melakukan konversi `F = (F/L)·ℓ` dengan panjang dalam meter, dan menyatakan asumsi secara eksplisit bila soal menulis satuan yang meragukan.
- **durasi:** 6 menit.
- **prasyarat:** `PHY-02-C2-L02`; `PHY-01-C2-L03` (panjang dalam meter).
- **`lesson_type`:** `challenge`.
- **simulasi:** Dua kartu satuan "N" dan "N/m" harus dipasangkan ke besaran yang tepat; slider panjang `ℓ` mengubah `F = (F/L)ℓ` dan menampilkan label satuan yang ikut berubah.
- **soal formatif:**
  1. *Data kanonik soal 19 memberi `F/L = 4×10⁻⁷`. Satuan apa yang benar?* Kunci: **N/m**, karena dirumuskan per satuan panjang kawat. Umpan balik: "Benar. Banner diplomatis: teks soal ditampilkan apa adanya, lalu kita nyatakan asumsi N/m. `+20 karma`."
  2. *Latihan terpisah, bukan data capstone: bila panjang kawat yang ditinjau `ℓ = 0,50 m`, berapa gaya totalnya?* Kunci: `F = 4×10⁻⁷ × 0,50 = 2×10⁻⁷ N`. Umpan balik: "Pas. Sekarang satuan berubah dari N/m menjadi N karena dikali panjang. `+20 karma`."
- **`mastery_weight`:** 0,02.
- **tag:** `diagnostik-satuan`, `N-vs-Nm`, `asumsi`, `HP`.
- **pemetaan ke soal:** `[HP]` → 19 (`4×10⁻⁷ N/m`, `I_Q = 0,50 A ke bawah`).
- **gejala bila gagal:** Menerima `N` tanpa bertanya panjang kawat; menjawab `F/L` dalam N; mengira `ℓ` boleh dalam cm pada perkalian akhir; menyembunyikan asumsi satuan dari diskusi forum.

---

## 4. Metadata authoring & CFU per lesson

Semua lesson memakai `template_version = "1.0.0"`, `tag_group = "Kurikulum Namlah"`, `cfu.passing_score = 0,55`, `cfu.max_attempts = 3`, dan `answer_key` server-only di `akademi.problem`. Tabel di bawah melengkapi field yang tidak diulang di tiap blok lesson.

| Kode | `estimated_seconds` | `difficulty` | `unit` | `image.alt_text` |
|---|---:|---|---|---|
| `PHY-02-C1-L01` | 480 | `medium` | `T` | Kawat vertikal dengan probe jarak dan garis medan melingkar. |
| `PHY-02-C1-L02` | 420 | `easy` | `T` | Kartu tangan kanan dengan simbol titik dan silang. |
| `PHY-02-C1-L03` | 540 | `medium` | `T` | Kumparan dengan penanda `N`, `ℓ`, dan kerapatan lilitan `n`. |
| `PHY-02-C1-L04` | 420 | `easy` | `T` | Peta medan dengan garis rapat dan jarang di dua titik. |
| `PHY-02-C2-L01` | 480 | `medium` | `N` | Rel-U dengan kawat geser dan panah gaya ke atas. |
| `PHY-02-C2-L02` | 540 | `hard` | `N/m` | Dua kawat sejajar dengan panah arus berlawanan dan panah gaya tolak. |
| `PHY-02-C2-L03` | 480 | `hard` | `W` | Sankey gaya tarik menjadi daya listrik pada beban. |
| `PHY-02-C3-L01` | 480 | `medium` | `Wb` | Gelung miring dengan garis medan yang menembus bidang. |
| `PHY-02-C3-L02` | 720 | `hard` | `V` | Dua grafik berdampingan: fluks terhadap waktu dan turunannya. |
| `PHY-02-C3-L03` | 420 | `medium` | `V` | Peta konsep tiga kotak: medan, fluks, ggl. |
| `PHY-02-C4-L01` | 480 | `easy` | `T` | Probe meter medan dan grafik gaya per panjang terhadap arus. |
| `PHY-02-C4-L02` | 360 | `medium` | `N/m` | Dua kartu satuan N dan N/m dengan slider panjang kawat. |

| Kode | CFU prompt | `expected_answer` | `on_fail` |
|---|---|---|---|
| `PHY-02-C1-L01` | `d` digandakan, `I` tetap. Apa yang terjadi pada `B`? | `B` setengahnya | `ulang_blok` invers jarak |
| `PHY-02-C1-L02` | `v` kanan, `B` masuk bidang. Ke mana `v × B`? | Ke atas | `ulang_blok` tangan kanan |
| `PHY-02-C1-L03` | `N = 500`, `ℓ = 0,25 m`. Berapa `n`? | `2000 m⁻¹` | `review_lesson` `n` vs `N` |
| `PHY-02-C1-L04` | Kerapatan `2 : 1`. Berapa perbandingan `B`? | `2 : 1` | `ulang_blok` kerapatan |
| `PHY-02-C2-L01` | Kawat sejajar `B`. Berapa `F`? | `0 N` | `review_lesson` sudut |
| `PHY-02-C2-L02` | Arus Q dibalik. Apa yang berubah? | Besar sama, jadi tarik | `ulang_blok` tarik/tolak |
| `PHY-02-C2-L03` | Kecepatan tetap, berapa `F_tarik`? | Sama dengan `F_magnet`, `0,08 N` | `review_lesson` audit |
| `PHY-02-C3-L01` | `cos 60°` berapa? | `0,5`, jadi fluks setengah | `ulang_blok` sudut normal |
| `PHY-02-C3-L02` | CFU worked lesson: `0,050 → 0,020 Wb` dalam `0,05 s` | **`0,60 V`** | `review_lesson` gradien |
| `PHY-02-C3-L03` | `Φ` besar dan tetap. Berapa `ε`? | `0 V` | `ulang_blok` rantai `B → Φ → ε` |
| `PHY-02-C4-L01` | `800 nT` berapa tesla? | `8×10⁻⁷ T` | `review_lesson` konversi |
| `PHY-02-C4-L02` | `F/L = 4×10⁻⁷ N/m` untuk `ℓ = 0,50 m`. Berapa `F`? | `2×10⁻⁷ N` | `rujuk_guru` bila satuan tetap tertukar |

---

## 5. Ringkasan penguasaan

| Chapter | `mastery_weight` | Fokus yang diuji |
|---|---:|---|
| 1 — Sumber Medan | 0,34 | `B` dari arus, arah, solenoida, peta medan |
| 2 — Gaya | 0,28 | `F`, `F/L`, tarik/tolak, audit daya |
| 3 — Fluks | 0,32 | `Φ`, `dΦ/dt`, worked example, rantai `B → Φ → ε` |
| 4 — Aplikasi & Pengukuran | 0,06 | Meter, virtual lab, resolusi satuan |
| **Total** | **1,00** | — |

**Gate ke `PHY-03`:** seluruh lesson `[HP]` mastery ≥0,80; khususnya fully worked `PHY-02/2.3` (`PHY-02-C3-L02`) dengan CFU **0,60 V** benar minimal dua konteks.  
**Dibuka ulang di `PHY-03`:** `PHY-02-C3-L02` dipanggil sebelum kuis induksi; `PHY-02-C2-L02` dan `PHY-02-C4-L02` dipanggil sebelum soal 19; `PHY-02-C1-L03` dipanggil sebelum soal 17.

**Jaminan kanonik:** seluruh angka capstone (`50,3 mV`; `2,0 V` & `0,40 A CCW`; `I_Q = 0,50 A ke bawah` dengan `F/L = 4×10⁻⁷ N/m`; `550 V` & `0,80 A`) dipakai apa adanya. Varian berlabel `B = 0,50 T`, `ℓ = 0,40 m`, `I = 20 A`, dan `d = 1 cm` tidak pernah menggantikannya.
