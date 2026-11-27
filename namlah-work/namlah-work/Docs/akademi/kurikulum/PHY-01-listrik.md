---
kode: PHY-01
judul: Listrik & Rangkaian DC
versi_template: TEMPLATE-KANONIK v1.0.0
status: draft siap review guru
bahasa: id
cakupan: 3 chapter / 9 lesson
gamification: karma Odoo via semut_academy_bridge
---

# PHY-01 — Listrik & Rangkaian DC

**Course:** `PHY-01` · **Posisi dalam DAG:** prasyarat langsung `PHY-02` (medan magnet) dan `PHY-03` (induksi + capstone soal 17–20) · **Total:** 3 chapter, 9 lesson, ±75 menit efektif.

Dokumen ini memakai **`TEMPLATE-KANONIK.md` v1.0.0**. Setiap lesson memakai kode `PHY-01-Cn-Lnn`, judul berbentuk pertanyaan, objective terukur, durasi, prasyarat, `lesson_type`, simulasi, 1–2 soal formatif, `mastery_weight`, tag, pemetaan ke soal, dan gejala bila gagal. Satu-satunya angka gamification yang ditampilkan adalah **karma**.

---

## 1. Konvensi & data kanonik

- Desimal memakai koma: `0,40 A`, bukan `0.40 A`.
- `[HP]` = **hard prerequisite**: wajib selesai dengan mastery ≥0,80 sebelum siswa membuka soal capstone **17–20** di `PHY-03`.
- `[PR]` = pendukung/refresh; tidak mengunci capstone, tetapi memperkuat transfer.
- `mastery_weight` di seluruh lesson berjumlah **1,00**.
- Kunci jawaban dan pembahasan penuh berada di `akademi.problem` (server-only); dokumen ini memuat kunci untuk keperluan review guru.

### Data kanonik capstone — jangan diganti

| Soal | Data kanonik | Hasil kanonik |
|---|---|---|
| 17 | `N = 500`, `ℓ = 0,25 m`, `A = 2×10⁻³ m²`, `ΔI = 4 A`, `Δt = 0,2 s` | `L = 2,513×10⁻³ H`, `ΔI/Δt = 20 A/s`, **50,3 mV**, menentang kenaikan arus |
| 18 | `ℓ = 50 cm = 0,50 m`, `v = 10 m/s`, `B = 0,4 T`, `R = 5 Ω` | **2,0 V**; **0,40 A CCW** (`Q→P`) |
| 19 | `I_P = 0,4 A ke atas`, `d = 10 cm = 0,10 m`, `F/L = 4×10⁻⁷ N/m`, tolak | **`I_Q = 0,50 A ke bawah`** |
| 20 | `N_p = 400`, `N_s = 2000`, `V_p = 110 V`, `V_p I_p = 440 W` | **550 V**; **0,80 A**, daya 440 W kekal |

### Varian latihan berlabel — BUKAN data kanonik

Angka berikut hanya dipakai sebagai varian latihan berlabel jelas dan **tidak boleh** menggantikan data kanonik di atas.

| Label varian | Angka | Pemakaian |
|---|---|---|
| `Varian-A/Vp` | `V_p = 220 V` | Kontras step-up/step-down di luar soal 20; bukan tegangan primer soal 20 |
| `Varian-A/R` | `R = 20 A` ditulis sebagai `I = 20 A` | Uji linearity grafik `V–I` di luar `I = 0,40 A` soal 18 |

> Catatan redaksi: varian `I = 20 A` adalah angka ilustratif untuk eksplorasi grafik, bukan arus pada salah satu capstone.

---

## 2. Penanda hard prerequisite `[HP]`

| Lesson | Status | Dipakai soal | Alasan |
|---|---|---|---|
| `PHY-01-C1-L02` | `[HP]` | 18, 19, 20 | Arus `I = Q/Δt` dipakai untuk `I = ε/R`, `I_s`, dan `I_P` |
| `PHY-01-C1-L03` | `[HP]` | 17, 18, 20 | Tegangan dibaca sebagai energi per muatan; ggl dan drop tegangan |
| `PHY-01-C2-L01` | `[HP]` | 17, 18, 20 | Hukum Ohm dan grafik `V–I` untuk `I = ε/R`; laju `ΔI/Δt` |
| `PHY-01-C2-L02` | `[HP]` | 18, 20 | Distribusi tegangan dan arus tunggal pada rangkaian tertutup |
| `PHY-01-C3-L01` | `[HP]` | 18, 20 | `P = VI = I²R = V²/R` untuk audit `0,80 W` dan `440 W` |
| `PHY-01-C3-L02` | `[HP]` | 18, 20 | `W = Pt` dan konversi kWh untuk justifikasi energi |
| `PHY-01-C3-L03` | `[HP]` | 17–20 | Audit sumber–beban sebagai pemeriksaan konsistensi akhir |
| `PHY-01-C1-L01` | `[PR]` | tidak langsung | Kuantisasi muatan mendasari interpretasi `I` |
| `PHY-01-C2-L03` | `[PR]` | tidak langsung | Geometri `ℓ/A` dan suhu memperkuat interpretasi `L = μ₀N²A/ℓ` |

**Urutan aman:** `C1-L01 → C1-L02 → C1-L03 → C2-L01 → C2-L02 → C2-L03 → C3-L01 → C3-L02 → C3-L03 → PHY-02 → PHY-03`.

---

## 3. Peta lesson

| # | Kode | Judul singkat | `lesson_type` | Menit | `mastery_weight` | `[HP]` |
|---|---|---|---|---:|---:|---|
| 1 | `PHY-01-C1-L01` | Muatan diskrit `Q = ne` | `simulation` | 6 | 0,06 | `[PR]` |
| 2 | `PHY-01-C1-L02` | Arus `I = Q/Δt` | `simulation` | 7 | 0,10 | `[HP]` |
| 3 | `PHY-01-C1-L03` | Tegangan = energi per muatan | `concept` | 7 | 0,10 | `[HP]` |
| 4 | `PHY-01-C2-L01` | Hukum Ohm & grafik `V–I` | `simulation` | 9 | 0,14 | `[HP]` |
| 5 | `PHY-01-C2-L02` | Rangkaian seri | `simulation` | 8 | 0,12 | `[HP]` |
| 6 | `PHY-01-C2-L03` | `R = ρℓ/A` & suhu | `simulation` | 8 | 0,08 | `[PR]` |
| 7 | `PHY-01-C3-L01` | `P = VI = I²R = V²/R` | `worked_example` | 9 | 0,14 | `[HP]` |
| 8 | `PHY-01-C3-L02` | `W = Pt` & kWh | `simulation` | 7 | 0,10 | `[HP]` |
| 9 | `PHY-01-C3-L03` | Audit daya sumber–beban | `simulation` | 10 | 0,16 | `[HP]` |

---

### Judul pertanyaan per lesson

| Kode | Judul pertanyaan |
|---|---|
| `PHY-01-C1-L01` | Bagaimana muatan diskrit menjelaskan `Q = ne`? |
| `PHY-01-C1-L02` | Ke mana muatan mengalir saat kita menulis `I = Q/Δt`? |
| `PHY-01-C1-L03` | Mengapa tegangan adalah energi per muatan, bukan energi? |
| `PHY-01-C2-L01` | Apa yang dikatakan kemiringan grafik `V–I` tentang resistor? |
| `PHY-01-C2-L02` | Mengapa rangkaian seri punya satu arus dan banyak penurunan tegangan? |
| `PHY-01-C2-L03` | Bagaimana panjang, luas, dan suhu mengubah hambatan? |
| `PHY-01-C3-L01` | Mengapa `P = VI = I²R = V²/R` bukan tiga rumus berbeda? |
| `PHY-01-C3-L02` | Berapa energi yang sebenarnya "terpakai" selama satu jam? |
| `PHY-01-C3-L03` | Ke mana pergi daya dari sumber setelah melewati beban? |

Judul di atas juga dipakai sebagai heading tiap lesson dan sebagai prompt pembuka di UI.

---

## Chapter 1 — Muatan, Arus, Tegangan

### `PHY-01-C1-L01` — Bagaimana muatan diskrit menjelaskan `Q = ne`?

- **objective:** Siswa dapat menghitung muatan total dari jumlah elektron memakai `Q = n e` dengan `e = 1,60×10⁻¹⁹ C`, membedakan muatan bersih dari jumlah partikel, dan mengenali kuantisasi muatan.
- **durasi:** 6 menit.
- **prasyarat:** notasi ilmiah, konversi satuan, bilangan bulat positif/negatif (dari `MTH-01`).
- **`lesson_type`:** `simulation`.
- **simulasi:** Penghitung elektron dengan slider `n` dari `1×10¹⁸` sampai `1×10²⁰`; layar menampilkan `Q = n e` dalam coulomb dan status "muatan bersih" bila elektron berlebih/kekurangan. Diagram SVG bergaris arus elektron dengan `<title>` dan `<desc>`.
- **soal formatif:**
  1. *Berapa muatan total `3,20×10¹⁹` elektron?* Opsi: A `1,60 C` · **B `5,12 C`** · C `0,512 C` · D `5,12×10¹⁹ C`. Kunci **B**. Hint: "Kalikan jumlah elektron dengan `e = 1,60×10⁻¹⁹ C`." Umpan balik: "Benar, `3,20×10¹⁹ × 1,60×10⁻¹⁹ = 5,12 C`. Pangkatnya saling menutup. `+20 karma`."
  2. *Suatu benda memiliki kelebihan elektron sehingga `Q = 0,80 C`. Berapa `n`?* Kunci: `n = 5,0×10¹⁸`. Umpan balik bila menjawab `0,80/e` terbalik: "Belum tepat — hampir! `n = Q/e`, bukan `e/Q`. Cek lagi arah pembagiannya. `+5 karma`."
- **`mastery_weight`:** 0,06.
- **tag:** `muatan`, `kuantisasi`, `elektron`, `satuan-C`, `fondasi`.
- **pemetaan ke soal:** `[PR]` tidak langsung; menopang `I = Q/Δt` pada `PHY-01-C1-L02` dan pemahaman arus pada soal 18–19.
- **gejala bila gagal:** Mengira muatan kontinu sehingga `n` tidak bulat; lupa memberi tanda negatif pada kelebihan elektron; salah mengalikan pangkat sepuluh; menyebut `e` sebagai muatan total.

---

### `PHY-01-C1-L02` — Ke mana muatan mengalir saat kita menulis `I = Q/Δt`? `[HP]`

- **objective:** Siswa dapat menghitung arus dari muatan dan selang waktu, memakai satuan ampere `A = C/s`, serta membedakan arah arus konvensional dari arah gerak elektron.
- **durasi:** 7 menit.
- **prasyarat:** `PHY-01-C1-L01`; konsep laju `Δ/Δt` (dari `MTH-01`).
- **`lesson_type`:** `simulation`.
- **simulasi:** Stopwatch virtual + penghitung muatan yang lewat suatu penampang; slider `Δt`; panah arus konvensional dan panah elektron ditampilkan berdampingan dengan legenda warna.
- **soal formatif:**
  1. *Latihan dari data kanonik soal 18: muatan `0,80 C` lewat penampang dalam `2,0 s`. Berapa `I`?* Kunci: **`0,40 A`**. Umpan balik: "Benar. `0,80/2,0 = 0,40 C/s = 0,40 A` — sama dengan arus pada soal 18. `+20 karma`."
  2. *Muatan `5,12 C` lewat dalam `4,0 s`. Berapa `I`, dan ke mana arah konvensional bila elektron bergerak ke kiri?* Kunci: `1,28 A`; arah konvensional **ke kanan**. Umpan balik: "Menarik! Elektron ke kiri berarti arus konvensional ke kanan. Keduanya bukan dua arus yang berbeda. `+20 karma`."
- **`mastery_weight`:** 0,10.
- **tag:** `arus`, `laju-muatan`, `ampere`, `arah-konvensional`, `HP`.
- **pemetaan ke soal:** `[HP]` → 18 (`I = 0,40 A`), 19 (`I_P = 0,4 A`), 20 (`I_s = 0,80 A`).
- **gejala bila gagal:** Membalik arah konvensional; memakai `Δt` dalam menit tanpa konversi; menulis `I = Δt/Q`; mengira elektron dan arus bergerak searah.

---

### `PHY-01-C1-L03` — Mengapa tegangan adalah energi per muatan, bukan energi? `[HP]`

- **objective:** Siswa dapat mendefinisikan `V = W/Q`, menyatakan `1 V = 1 J/C`, membedakan ggl sumber dari penurunan tegangan beban, dan menghitung energi yang dipindahkan per satuan muatan.
- **durasi:** 7 menit.
- **prasyarat:** `PHY-01-C1-L01`, `PHY-01-C1-L02`; konsep usaha/energi dari `SCI-00`.
- **`lesson_type`:** `concept`.
- **simulasi:** "Pompa muatan": balok energi naik ke potensial lebih tinggi; slider muatan `Q`; gauge menampilkan `W/Q` dalam `J/C` secara langsung.
- **soal formatif:**
  1. *Sumberideal memberikan `ε = 2,0 V`. Berapa energi per coulomb dan berapa `W` untuk `Q = 0,40 C`?* Kunci: `2,0 J/C`; `W = 0,80 J`. Umpan balik: "Benar! `2,0 V` berarti `2,0 J` tiap `1 C`, sehingga `2,0 × 0,40 = 0,80 J`. Ini sejalan dengan daya `0,80 W` pada soal 18. `+20 karma`."
  2. *Data kanonik soal 20 memberi `V_s = 550 V`. Berapa energi untuk `0,80 C`?* Kunci: `440 J`. Umpan balik: "Pas. `550 × 0,80 = 440 J`. Tegangan tinggi belum tentu energi besar tanpa menyebut muatan. `+20 karma`."
- **`mastery_weight`:** 0,10.
- **tag:** `tegangan`, `ggl`, `energi-per-muatan`, `volt`, `HP`.
- **pemetaan ke soal:** `[HP]` → 17 (`|ε|`), 18 (`ε = 2,0 V`), 20 (`V_s = 550 V`).
- **gejala bila gagal:** Menyamakan volt dengan joule; mengira tegangan "terhabis" tanpa jejak energi; menjumlahkan tegangan seperti muatan; lupa bahwa ggl adalah kerja sumber per muatan.

---

## Chapter 2 — Hukum Ohm & Rangkaian

### `PHY-01-C2-L01` — Apa yang dikatakan kemiringan grafik `V–I` tentang resistor? `[HP]`

- **objective:** Siswa dapat memakai `V = I R`, membaca hambatan sebagai kemiringan grafik `V` terhadap `I`, membedakan perilaku ohmic dan non-ohmic, serta menghitung arus dari tegangan dan hambatan.
- **durasi:** 9 menit.
- **prasyarat:** `PHY-01-C1-L02`, `PHY-01-C1-L03`; grafik linear dari `MTH-01`.
- **`lesson_type`:** `simulation`.
- **simulasi:** Grafik `V–I` interaktif; slider `R` mengubah kemiringan garis; tombol toggle kurva lampu (non-ohmic). Pembacaan kemiringan otomatis muncul setelah siswa menekan "Ukur gradien".
- **soal formatif:**
  1. *Data kanonik soal 18: `R = 5 Ω` dan `ε = 2,0 V`. Berapa `I`?* Opsi: A `0,040 A` · **B `0,40 A`** · C `10 A` · D `2,5 A`. Kunci **B**. Hint: "Bagi, bukan kalikan: `I = V/R`." Umpan balik: "Benar. `2,0/5 = 0,40 A`. Pilihan D membalik pembagian. `+20 karma`."
  2. *Pada grafik `V–I`, titik `(I = 0,20 A, V = 1,0 V)`. Berapa `R`, dan berapa `V` bila `I` digandakan?* Kunci: `R = 5 Ω`; `V = 2,0 V`. Umpan balik: "Jawabanmu mendekat. Gradien `ΔV/ΔI` tetap `5 Ω` selama resistor ohmic, jadi `V` ikut berganda. `+20 karma`."
- **`mastery_weight`:** 0,14.
- **tag:** `ohm`, `grafik-VI`, `gradien`, `ohmic`, `HP`.
- **pemetaan ke soal:** `[HP]` → 18 (`I = ε/R = 0,40 A`), 20 (`k = 5` sebagai analogi perbandingan), 17 (`ΔI/Δt`).
- **gejala bila gagal:** Mengira gradien `I/V`; memakai `I = V·R`; menganggap semua kurva lurus; salah membaca sumbu saat `V` di sumbu `y`.

---

### `PHY-01-C2-L02` — Mengapa rangkaian seri punya satu arus dan banyak penurunan tegangan? `[HP]`

- **objective:** Siswa dapat menurunkan `R_total = ΣR`, `I` yang sama di semua elemen, dan `V_total = ΣIRᵢ` untuk rangkaian seri, serta memprediksi apa yang terjadi bila satu elemen putus.
- **durasi:** 8 menit.
- **prasyarat:** `PHY-01-C2-L01`; `PHY-01-C1-L03`.
- **`lesson_type`:** `simulation`.
- **simulasi:** Dua resistor dapat diseret menjadi deretan seri; bilang penurunan tegangan (`V₁`, `V₂`) muncul sebagai batang bertumpuk yang jumlahnya tepat `V_total`; sakelar putus/tertutup.
- **soal formatif:**
  1. *`R₁ = 2 Ω`, `R₂ = 3 Ω`, disuplai `V = 2,0 V` (total `R = 5 Ω` sesuai data kanonik soal 18). Berapa `I`, `V₁`, dan `V₂`?* Kunci: `I = 0,40 A`; `V₁ = 0,80 V`; `V₂ = 1,20 V`. Umpan balik: "Tepat! Satu arus mengalir, tegangan terbagi berbanding `R`. `0,80 + 1,20 = 2,0 V`. `+20 karma`."
  2. *Sakelar dibuka pada rangkaian tersebut. Berapa `I` sekarang?* Kunci: `0 A`, meskipun ggl sumber masih ada. Umpan balik: "Menarik! Sumber tetap punya ggl, tetapi tanpa lintasan tertutup tak ada arus. Ini dipakai ulang di `PHY-03`. `+20 karma`."
- **`mastery_weight`:** 0,12.
- **tag:** `rangkaian-seri`, `pembagian-tegangan`, `hukum-kirchhoff`, `HP`.
- **pemetaan ke soal:** `[HP]` → 18 (rangkaian tertutup, `R = 5 Ω`), 20 (arus sekunder turun saat `N_s` naik).
- **gejala bila gagal:** Menjumlahkan arus di tiap resistor; membagi tegangan sama rata tanpa melihat `R`; mengira kabel putus masih menghantar; lupa bahwa `ΣV_drop = V_source`.

---

### `PHY-01-C2-L03` — Bagaimana panjang, luas, dan suhu mengubah hambatan? `[PR]`

- **objective:** Siswa dapat memakai `R = ρℓ/A`, menjelaskan kebalikan hubungan dengan luas penampang, dan memprediksi kenaikan `R` pada logam saat suhu naik memakai `ρ(T) = ρ₀[1 + α(T − T₀)]`.
- **durasi:** 8 menit.
- **prasyarat:** `PHY-01-C2-L01`; geometri luas lingkaran dari `MTH-01`.
- **`lesson_type`:** `simulation`.
- **simulasi:** Kawat dapat diregangkan (ubah `ℓ`) dan ditebalkan (ubah `A`); termometer mengubah `ρ`; panel rumus menyorot `ℓ` di pembilang dan `A` di penyebut.
- **soal formatif:**
  1. *Latihan terpisah, bukan data capstone: `ℓ = 0,50 m`, `A = 2,0×10⁻⁶ m²`, `ρ = 1,0×10⁻⁷ Ω·m`. Berapa `R`?* Kunci: `R = 0,025 Ω`. Umpan balik: "Benar. `(1,0×10⁻⁷ × 0,50)/(2,0×10⁻⁶) = 0,025 Ω`. Panjang naik menaikkan `R`, luas naik menurunkan `R`. `+20 karma`."
  2. *Kawat logam dipanaskan. Apa yang terjadi pada `R` dan mengapa?* Kunci: `R` naik karena `ρ` naik untuk logam. Umpan balik: "Hampir! Bedakan perubahan geometri dari perubahan resistivitas. Untuk logam, kisi lebih bergetar sehingga `ρ` naik. `+20 karma`."
- **`mastery_weight`:** 0,08.
- **tag:** `resistivitas`, `geometri-kawat`, `suhu`, `PR`.
- **pemetaan ke soal:** `[PR]` → 17 (analogi geometri `A/ℓ` pada `L = μ₀N²A/ℓ`); bukan prasyarat pengunci.
- **gejala bila gagal:** Memakai diameter sebagai `A`; membalik `ℓ/A`; mengira semua material `R` naik saat dipanasikan; mencampur `ρ` dengan `R`.

---

## Chapter 3 — Daya, Energi, Audit

### `PHY-01-C3-L01` — Mengapa `P = VI = I²R = V²/R` bukan tiga rumus berbeda? `[HP]`

- **objective:** Siswa dapat menunjukkan kesetaraan ketiga bentuk daya lewat Hukum Ohm, memilih bentuk yang paling efisien untuk data yang diberikan, dan memakai watt sebagai `J/s`.
- **durasi:** 9 menit.
- **prasyarat:** `PHY-01-C2-L01`, `PHY-01-C1-L03`.
- **`lesson_type`:** `worked_example`.
- **simulasi:** Tiga meter daya berdampingan (`VI`, `I²R`, `V²/R`) yang menunjukkan angka identik saat slider `V`, `I`, `R` memenuhi `V = IR`.
- **soal formatif:**
  1. *Data kanonik soal 20: `V_s = 550 V`, `I_s = 0,80 A`, daya `440 W`. Tunjukkan `440 W` lewat `I²R` dengan `R = V/I = 687,5 Ω`.* Kunci: `(0,80)² × 687,5 = 440 W`. Umpan balik: "Benar! Tiga jalan menuju angka yang sama. Memilih bentuk yang sesuai data menghemat langkah. `+20 karma`."
  2. *Data kanonik soal 18: `B = 0,4 T`, `I = 0,40 A`, `ℓ = 0,50 m`, `v = 10 m/s`, `R = 5 Ω`. Cek bahwa daya mekanik `B I ℓ v` sama dengan `I²R`.* Kunci: `0,08 N × 10 m/s = 0,80 W`; `0,40² × 5 = 0,80 W`. Umpan balik: "Pas. Ini audit daya khas ggl gerak; dipakai ulang di `PHY-02/2.3`/`PHY-03`. `+20 karma`."
- **`mastery_weight`:** 0,14.
- **tag:** `daya`, `watt`, `kesetaraan-rumus`, `audit`, `HP`.
- **pemetaan ke soal:** `[HP]` → 18 (`0,80 W`), 20 (`440 W`).
- **gejala bila gagal:** Memakai `P = VI` pada rangkaian yang tidak diketahui `I`; mengira `I²R` hanya untuk pemanas; lupa konversi `W = J/s`; mengambil `R` dari ruas yang berbeda dengan `V`.

---

### `PHY-01-C3-L02` — Berapa energi yang sebenarnya "terpakai" selama satu jam? `[HP]`

- **objective:** Siswa dapat menghitung `W = P t`, mengonversi joule ke kilowatt-jam (`1 kWh = 3,6×10⁶ J`), dan membedakan daya (laju) dari energi (akumulasi).
- **durasi:** 7 menit.
- **prasyarat:** `PHY-01-C3-L01`; konversi jam–detik.
- **`lesson_type`:** `simulation`.
- **simulasi:** Timer digital dipasangkan dengan meter daya; dua pembacaan muncul berdampingan, `J` dan `kWh`, dengan tombol konversi.
- **soal formatif:**
  1. *Latihan durasi dari data kanonik soal 20: beban `440 W` menyala `0,50 jam`. Berapa energi?* Kunci: `0,22 kWh = 7,92×10⁵ J`. Umpan balik: "Benar. `440 W × 0,50 h = 220 Wh = 0,22 kWh`; dikali `3,6×10⁶` menjadi `7,92×10⁵ J`. `+20 karma`."
  2. *Dari data kanonik soal 18, daya `0,80 W` bekerja selama `10 s`. Berapa `W`?* Kunci: `8,0 J`. Umpan balik: "Hampir! Ingat `t` harus detik bila memakai watt dan joule. `0,80 × 10 = 8,0 J`. `+20 karma`."
- **`mastery_weight`:** 0,10.
- **tag:** `energi`, `kWh`, `konversi-satuan`, `HP`.
- **pemetaan ke soal:** `[HP]` → 18, 20 (interpretasi energi dari daya kanonik).
- **gejala bila gagal:** Menyamakan `W` (watt) dengan `W` (energi); menjamkan detik tanpa konversi; mengira `1 kWh = 1000 J`; mengabaikan durasi.

---

### `PHY-01-C3-L03` — Ke mana pergi daya dari sumber setelah melewati beban? `[HP]`

- **objective:** Siswa dapat melakukan audit `P_sumber = P_beban + P_rugi`, menerapkan `V_p I_p = V_s I_s` untuk trafo ideal, dan memakai pemeriksaan daya untuk menolak jawaban yang secara aritmetika benar tetapi tidak konsisten.
- **durasi:** 10 menit.
- **prasyarat:** `PHY-01-C3-L01`, `PHY-01-C3-L02`, `PHY-01-C2-L01`.
- **`lesson_type`:** `simulation`.
- **simulasi:** Diagram Sankey sumber → beban → rugi; toggle "ideal" menghilangkan cabang rugi; tombol "Audit" membandingkan tiga sisi secara otomatis.
- **soal formatif:**
  1. *Data kanonik soal 20: `V_p I_p = 440 W`, `V_s = 550 V`, `I_s = 0,80 A`. Lakukan audit.* Kunci: `V_s I_s = 550 × 0,80 = 440 W`; rugi `0 W` pada trafo ideal. Umpan balik: "Benar! Daya kekal; yang naik adalah tegangan, yang turun adalah arus. `+20 karma`."
  2. *Data kanonik soal 18: gaya `0,08 N` menarik kawat `10 m`. Audit daya terhadap `I²R` dengan `R = 5 Ω`.* Kunci: `Fv = 0,80 W` dan `I²R = 0,80 W`; setuju. Umpan balik: "Tepat. Kalau dua angka ini beda, ada yang salah pada arah, satuan, atau nilai arus. `+20 karma`."
- **`mastery_weight`:** 0,16.
- **tag:** `audit-daya`, `sankey`, `trafo-ideal`, `konsistensi`, `HP`.
- **pemetaan ke soal:** `[HP]` → 17, 18, 19, 20 sebagai pemeriksaan akhir; 20 secara eksplisit `440 W` di dua sisi.
- **gejala bila gagal:** Menerima tegangan naik dan arus naik sekaligus tanpa sumber tambahan; mengabaikan rugi saat toggle ideal dimatikan; tidak memakai audit untuk mengecek arah arus; mengira daya primer dan sekunder selalu berbeda pada trafo ideal.

---

## 4. Metadata authoring & CFU per lesson

Semua lesson memakai `template_version = "1.0.0"`, `tag_group = "Kurikulum Namlah"`, `cfu.passing_score = 0,55`, `cfu.max_attempts = 3`, dan `answer_key` server-only di `akademi.problem`. Tabel di bawah melengkapi field yang tidak diulang di tiap blok lesson.

| Kode | `estimated_seconds` | `difficulty` | `unit` | `image.alt_text` |
|---|---:|---|---|---|
| `PHY-01-C1-L01` | 360 | `easy` | `C` | Penghitung elektron dengan panah muatan menuju penampang. |
| `PHY-01-C1-L02` | 420 | `easy` | `A` | Penampang kawat dengan dua panah berlawanan: elektron dan arus konvensional. |
| `PHY-01-C1-L03` | 420 | `medium` | `V` | Pompa muatan menaikkan balok energi dengan penanda joule per coulomb. |
| `PHY-01-C2-L01` | 540 | `medium` | `Ω` | Grafik tegangan terhadap arus dengan gradien ditandai. |
| `PHY-01-C2-L02` | 480 | `medium` | `V` | Dua resistor seri dengan batang penurunan tegangan bertumpuk. |
| `PHY-01-C2-L03` | 480 | `medium` | `Ω` | Kawat yang diregangkan dan ditebalkan dengan termometer di sampingnya. |
| `PHY-01-C3-L01` | 540 | `medium` | `W` | Tiga meter daya dengan angka sama dan rumus berbeda. |
| `PHY-01-C3-L02` | 420 | `medium` | `J` | Timer digital berdampingan dengan pembacaan joule dan kilowatt-jam. |
| `PHY-01-C3-L03` | 600 | `hard` | `W` | Diagram Sankey dari sumber ke beban dan cabang rugi. |

| Kode | CFU prompt | `expected_answer` | `on_fail` |
|---|---|---|---|
| `PHY-01-C1-L01` | Berapa `Q` untuk `n = 1,0×10¹⁹`? | `1,60 C` | `ulang_blok` penghitung `e` |
| `PHY-01-C1-L02` | Elektron ke kiri, ke mana arus konvensional? | Ke kanan | `ulang_blok` arah |
| `PHY-01-C1-L03` | Apakah `2,0 V` sama dengan `2,0 J`? | Tidak; `2,0 J/C` | `review_lesson` tegangan |
| `PHY-01-C2-L01` | Gradien `V–I` bernilai `5 Ω`; berapa `I` saat `V = 2,0 V`? | `0,40 A` | `ulang_blok` gradien |
| `PHY-01-C2-L02` | Rangkaian diputus. Berapa `I`? | `0 A`, ggl tetap ada | `review_lesson` seri |
| `PHY-01-C2-L03` | Luas penampang digandakan. Apa yang terjadi pada `R`? | `R` menjadi setengah | `review_lesson` geometri |
| `PHY-01-C3-L01` | Daya `440 W` dari `550 V` dan `0,80 A`: bentuk mana yang paling cepat? | `P = VI` | `ulang_blok` kesetaraan rumus |
| `PHY-01-C3-L02` | `1 kWh` berapa joule? | `3,6×10⁶ J` | `review_lesson` konversi |
| `PHY-01-C3-L03` | `V` naik 5× pada trafo ideal. Apa yang terjadi pada `I`? | `I` turun 5×; daya kekal | `rujuk_guru` bila audit tetap gagal |

---

## 5. Ringkasan penguasaan

| Chapter | `mastery_weight` | Fokus yang diuji |
|---|---:|---|
| 1 — Muatan, Arus, Tegangan | 0,26 | Besaran dasar dan arah |
| 2 — Hukum Ohm & Rangkaian | 0,34 | Hubungan `V–I`, pembagian, geometri |
| 3 — Daya, Energi, Audit | 0,40 | Daya, energi, konsistensi sumber–beban |
| **Total** | **1,00** | — |

**Gate ke `PHY-02`:** selesai `C1-L02`, `C1-L03`, `C2-L01`, `C2-L02` dengan mastery ≥0,80.  
**Gate ke capstone 17–20:** seluruh lesson bertanda `[HP]` mastery ≥0,80, minimal dua konteks benar untuk `P = VI` dan audit daya. Pengulangan mengikuti jadwal H+1/H+3/H+7 dari rencana induk.

**Rujukan silang:** `PHY-02` memakai ulang `I = 0,40 A` (soal 18), `I_P = 0,4 A` dan `d = 10 cm` (soal 19), serta `N = 500`, `ℓ = 0,25 m`, `A = 2×10⁻³ m²` (soal 17). Angka-angka itu **tidak** diganti oleh varian latihan berlabel di atas.
