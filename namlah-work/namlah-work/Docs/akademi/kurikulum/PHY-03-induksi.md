# PHY-03 — Induksi Elektromagnetik

> **Status:** draf konten siap review guru · disusun 27 Nov 2026
> **Versi konten:** `1.0.0` · **Template:** `TEMPLATE-KANONIK.md` v1.0.0 (frozen)
> **Cakupan:** 4 chapter · 12 lesson · 101 menit · 15 soal formatif + 12 soal Course Challenge
> **Dokumen induk:** [`../README.md`](../README.md) · [`../RENCANA-AKADEMI-LOKAL.md`](../RENCANA-AKADEMI-LOKAL.md) §4
> **Pemeriksaan:** [`../VALIDASI-QA.md`](../VALIDASI-QA.md)
> **Satu angka gamification:** karma Odoo. Tidak ada XP lokal.

---

## 0. Konvensi kanonik (wajib sebelum authoring)

| Aturan | Nilai untuk PHY-03 |
| --- | --- |
| Pola ID lesson | `^PHY-03-C[1-4]-L(0[1-9]|1[0-2])$` |
| ID unik | Global lintas 5 course; tabrakan dengan `SCI-00`, `MTH-01`, `PHY-01`, `PHY-02` ditolak |
| Prasyarat `[HP]` | Hard prerequisite: wajib `active` di registri. Bisa berupa lesson ID atau concept key `COURSE::KONSEP` |
| Concept key eksternal | `MTH-01::SATUAN`, `MTH-01::TURUNAN`, `PHY-01::OHM-DAYA`, `PHY-02::FLUKS`, `PHY-02::MEDAN-KAWAT`, `PHY-02::TANGAN-KANAN`, `SCI-00::MODELLING` |
| `tag_group` | `Kurikulum Namlah` (persis) pada semua lesson |
| `lesson_type` | `concept` · `simulation` · `worked_example` · `prediction` · `challenge` · `review` (enam nilai kanonik v1.0.0; `capstone` dan `forum` adalah tag, bukan `lesson_type`) |
| Durasi | Bilangan bulat 5–10 menit per lesson |
| Bobot mastery | Total `100` untuk course ini; tiap lesson > 0 |
| Teks alt | Minimal 10 karakter setelah trim; SVG memakai `role="img"` + `<title>/<desc>` |
| Unit `answer_key` | Satuan SI bernama kanonik: `V, T, Wb, A, Ω, H, m, s, N/m, W, J`. Kesetaraan `V·A = W`, `A²·Ω = W`, `V·A·s = J` hanya di pembahasan. Prefiks seperti `mV`, `mA`, `cm` dikonversi dulu; boleh jadi alias tampilan |
| Daya | `answer_key` memakai `W`; bentuk `V·A` atau `A²·Ω` hanya muncul sebagai catatan pembahasan |
| Toleransi numerik | `0,5%` sampai `5%` inklusif; opsi pilihan memakai `null` |
| Kunci | Tepat satu kunci per soal. Composite answer = satu tupel benar, bukan banyak kunci |
| `answer_key` | **Server-only.** Tanda `(kunci)` di dokumen ini hanya untuk reviewer; `GET /lessons/{id}` wajib menghapusnya |
| Micro-copy | `Benar!` / `Belum tepat — hampir!`; dilarang memakai kata `Gagal` sebagai copy utama |
| Karma | Benar pertama `+20`, benar setelah retry `+10`, menjawab `+5`, hint `−5` (min 0), forum membantu `+5`. Semua lewat `semut_academy_bridge`, bukan kalkulasi lokal |

### 0.1 Peta chapter dan bobot

| Chapter | Fokus | Lesson | Bobot mastery |
| --- | --- | --- | --- |
| 1 | Faraday–Lenz & ggl gerak | L01–L03 | 23 |
| 2 | Induktansi & trafo | L04–L05 | 16 |
| 3 | Capstone soal 17–20 | L06–L10 | 44 |
| 4 | Penguasaan & transfer | L11–L12 | 17 |
| **Total** | | **12 lesson** | **100** |

### 0.2 Strategi lima langkah + audit

Rangkaian lengkap: **`B → Φ → dΦ/dt → ε → arah → audit`**. Lima langkah hitung adalah `B, Φ, dΦ/dt, ε, arah`; **audit bukan langkah hitung keenam**, melainkan gerbang verifikasi wajib sebelum jawaban dikirim.

| Langkah | Pertanyaan yang dijawab | Kesalahan khas |
| --- | --- | --- |
| 1. `B` | Medan apa, masuk atau keluar bidang, berubah atau tidak? | Mengira kawat diam berarti tidak ada induksi |
| 2. `Φ` | `Φ = BA cos θ`; sudah dalam `m²` dan radian? | Memakai `cm²`, lupa kosinus |
| 3. `dΦ/dt` | Bagian mana yang berubah: `B`, `A`, `θ`, atau `I`? | Mengira `Φ` besar berarti `dΦ/dt` besar |
| 4. `ε` | `ε = −N dΦ/dt`, `ε = Blv`, atau `ε = −L dI/dt`? | Memilih rumus karena hafalan, bukan karena sumber perubahan |
| 5. `Arah` | Lenz / `v × B`; tanda minus = arah, bukan nilai negatif | "Melawan arus" alih-alih "melawan perubahan" |
| Audit | Satuan, daya, energi, dan batas masuk akal | Menyerahkan `N` untuk gaya per satuan panjang |

### 0.3 Tata kartu soal

Setiap item memakai enam kolom wajib: **Prediction challenge** (sebelum hitung), **Transfer question** (konteks baru), **Hint 3 level**, **Distraktor feedback**, **Langkah pembahasan**, **CFU**. Opsi ditulis dengan `(kunci)` hanya di dokumen authoring; runtime menyembunyikannya.

---

## Chapter 1 — Faraday–Lenz dan ggl gerak

**Tujuan chapter:** siswa mampu memisahkan `Φ` dari `dΦ/dt`, memakai Lenz sebagai aturan arah, dan menurunkan `ε = Blv` dari gaya Lorentz, bukan sekadar hafalan.

### PHY-03-C1-L01 — Kapan kawat diam tetap bisa menghasilkan ggl?

| Field | Nilai |
| --- | --- |
| Kode | `PHY-03-C1-L01` |
| Judul pertanyaan | Apakah ggl muncul dari besar fluks atau dari perubahan fluks? |
| Objective | LO1 — membedakan `Φ` dan `dΦ/dt`; menyatakan kapan `ε = 0` |
| Durasi | `8′` |
| Prasyarat | `[HP] PHY-02::FLUKS` · `[HP] MTH-01::SATUAN` · `[HP] MTH-01::TURUNAN` |
| `lesson_type` | `simulation` |
| `mastery_weight` | `7` |
| Tag | `induksi`, `fluks`, `faraday`, `turunan`, `awal` |
| `tag_group` | `Kurikulum Namlah` |

**Simulasi:** *Grafik Φ(t) dan jarum voltmeter.* Kontrol: slider laju `0–0,5 Wb/s`, toggle `putar/tahan`, toggle `N = 1/50/500`. Output: grafik fluks, grafik turunannya, jarum voltmeter. Alt text: `Grafik fluks terhadap waktu dengan bagian miring yang menandakan ggl muncul`.

#### Soal formatif PHY-03-C1-L01-F1

- **Stem:** Gelung `N = 50` mengalami fluks naik linier `0 → 0,04 Wb` dalam `0,2 s`, lalu konstan `0,04 Wb` selama `0,5 s`. Kapan voltmeter menyentuh angka bukan nol?
- **Prediction challenge:** Sebelum turunan ditampilkan, siswa menandai zona pada grafik tempat jarum bergerak. Prediksi benar: **hanya zona miring**.
- **Opsi:** A. Sepanjang waktu karena `Φ ≠ 0` · B. **Hanya saat naik, `|ε| = 10 V` (kunci)** · C. Hanya saat konstan, `|ε| = 0,04 V` · D. Sepanjang waktu, `|ε| = BA`.
- **Hint 3 level:** H1 `Apa yang berubah: Φ atau dΦ/dt?` → H2 `Garis horizontal punya turunan nol; garis miring punya turunan tetap.` → H3 `50 × 0,04/0,2 = 10 V.`
- **Distraktor feedback:** A → `Belum tepat — fluks besar tidak otomatis berarti ggl; lihat kemiringannya.` · C → `Belum tepat — justru saat konstan turunannya nol.` · D → `Belum tepat — BA adalah fluks bersatuan Wb, bukan ggl bersatuan V.`
- **Langkah pembahasan:** 1) Bagi grafik menjadi zona miring dan zona datar. 2) `dΦ/dt = 0,04/0,2 = 0,20 Wb/s`. 3) `ε = −N dΦ/dt`, besar `50 × 0,20 = 10 V`. 4) Tanda minus menyimpan arah, bukan nilai negatif.
- **Transfer question:** `Φ = 0,02 cos(10t) Wb`, `N = 50`. Berapa `ε` puncak dan kapan bernilai nol? → **`10 V`; nol saat `t = 0` (turunan kosinus bernilai nol di puncak).**
- **CFU:** Jika fluks turun linier dengan laju sama, apa yang berubah? → **Besar `ε` sama, arahnya berlawanan.**

**Gejala bila gagal:** menjawab "ada ggl karena Φ besar", atau menyamakan `Wb` dengan `V`. **Tindakan:** routing ke `PHY-03-C1-L01` simulasi toggle `putar/tahan` + drag grafik turunan; jangan lanjut ke L02 sebelum CFU benar.

---

### PHY-03-C1-L02 — Lenz melawan apa, sebenarnya?

| Field | Nilai |
| --- | --- |
| Kode | `PHY-03-C1-L02` |
| Judul pertanyaan | Jika fluks masuk bidang bertambah, ke mana arus induksi mengalir? |
| Objective | LO2 — memprediksi arah dengan Lenz sebelum menghitung |
| Durasi | `7′` |
| Prasyarat | `[HP] PHY-03-C1-L01` · `[HP] PHY-02::TANGAN-KANAN` |
| `lesson_type` | `concept` |
| `mastery_weight` | `8` |
| Tag | `lenz`, `arah`, `induksi`, `tangan-kanan` |
| `tag_group` | `Kurikulum Namlah` |

**Simulasi:** *Medan berubah, panah induksi muncul.* Kontrol: toggle `masuk/keluar bidang`, toggle `naik/turun`, drag panah medan induksi. Output: animasi gelung + medan induksi + badge konfirmasi. Alt text: `Panah medan induksi keluar bidang dilawan oleh fluks masuk yang bertambah`.

#### Soal formatif PHY-03-C1-L02-F1

- **Stem:** Medan `B` masuk bidang bertambah kuat melalui gelung kawat diam. Arah arus induksinya?
- **Prediction challenge:** Drag panah medan induksi **sebelum** opsi muncul. Prediksi benar: **keluar bidang**, lalu arus **CCW**.
- **Opsi:** A. CW, medan induksi masuk · B. **CCW, medan induksi keluar (kunci)** · C. Tidak ada arus karena tidak ada kawat yang bergerak · D. Searah `B`, mengikuti medan luar.
- **Hint 3 level:** H1 `Apa yang berubah, bukan apa yang ada?` → H2 `Lenz melawan perubahan fluks, bukan melawan medan itu sendiri.` → H3 `Masuk bertambah ⇒ induksi keluar ⇒ tangan kanan memberi CCW.`
- **Distraktor feedback:** A → `Belum tepat — itu justru memperkuat pertambahan masuk.` · C → `Belum tepat — kawat diam tetap terinduksi bila B berubah.` · D → `Belum tepat — arus mengikuti medan induksi, bukan medan luar.`
- **Langkah pembahasan:** 1) `B` masuk bertambah ⇒ fluks masuk bertambah. 2) Lenz: induksi harus mengurangi pertambahan itu. 3) Medan induksi keluar bidang. 4) Tangan kanan: jari kaki melingkar CCW.
- **Transfer question:** Jika `B` masuk bidang justru **melemah**, apa arahnya? → **CW (medan induksi masuk untuk mengganti yang hilang).**
- **CFU:** Apa kelemahan kalimat "Lenz melawan arus"? → **Salah sasaran; yang dilawan adalah perubahan fluks.**

**Gejala bila gagal:** memilih CW saat fluks masuk naik, atau mengira kawat diam mustahil berggl. **Tindakan:** ulangi prediksi drag panah dengan toggle `naik/turun` dibalik; minta siswa ucapkan "melawan perubahan" sebelum lanjut.

---

### PHY-03-C1-L03 — Dari Lorentz ke `ε = Blv`

| Field | Nilai |
| --- | --- |
| Kode | `PHY-03-C1-L03` |
| Judul pertanyaan | Mengapa kawat yang digeser dalam medan punya ujung potensial tinggi? |
| Objective | LO2 + LO4 — menurunkan `ε = Blv` dari `q(v × B)` dan menghitungnya |
| Durasi | `9′` |
| Prasyarat | `[HP] PHY-03-C1-L02` · `[HP] PHY-02::TANGAN-KANAN` · `[HP] PHY-01::OHM-DAYA` |
| `lesson_type` | `simulation` |
| `mastery_weight` | `8` |
| Tag | `ggl-gerak`, `lorentz`, `blv`, `arah`, `rel-u` |
| `tag_group` | `Kurikulum Namlah` |

**Simulasi:** *Rel-U dengan kawat geser PQ.* Kontrol: slider `v = 0–15 m/s`, slider `B = 0–1 T`, slider `l = 0,10–0,80 m`, toggle arah geser, toggle rel `tertutup/putus`. Output: vektor `v`, `B`, `v × B`, jarum voltmeter, arus. Alt text: `Kawat PQ digeser ke kanan dalam medan masuk bidang dengan panah gaya Lorentz ke atas`.

#### Soal formatif PHY-03-C1-L03-F1

- **Stem:** Kawat PQ vertikal digeser ke kanan pada rel-U. `B = 0,4 T` masuk bidang. Ujung mana yang potensial lebih tinggi?
- **Prediction challenge:** Seret vektor `v` dan `B`, lalu tebak arah gaya pada muatan positif **sebelum** tombol Lorentz ditekan. Prediksi benar: **ke atas**.
- **Opsi:** A. **P (atas) (kunci)** · B. Q (bawah) · C. Sama potensialnya · D. Tergantung nilai `R`.
- **Hint 3 level:** H1 `Gaya pada muatan positif: q(v × B).` → H2 `v ke kanan, B masuk ⇒ v × B ke atas.` → H3 `Muatan positif menumpuk di P, maka P lebih tinggi.`
- **Distraktor feedback:** B → `Belum tepat — itu arah untuk muatan negatif atau geseran ke kiri.` · C → `Belum tepat — pemisahan muatan justru menciptakan beda potensial.` · D → `Belum tepat — R mengubah arus, bukan ujung yang tinggi.`
- **Langkah pembahasan:** 1) `v = +x`, `B = −z`. 2) `v × B = +y`. 3) Muatan positif ke P. 4) Beda potensial `V_P > V_Q`.
- **Transfer question:** Geseran dibalik ke kiri. → **Q yang lebih tinggi; arus di kawat berbalik.**
- **CFU:** Rel diputus, apakah `ε` hilang? → **Tidak; `ε` tetap ada, tetapi `I = 0`.**

#### Soal formatif PHY-03-C1-L03-F2

- **Stem:** `l = 0,20 m`, `B = 0,3 T`, `v = 5 m/s`, `R = 2 Ω`. Tentukan `ε` dan `I`.
- **Prediction challenge:** Sebelum hitung, pilih: bila `v` digandakan, `ε` naik atau turun? → **Naik dua kali.**
- **Opsi:** A. **`0,30 V; 0,15 A` (kunci)** · B. `0,03 V; 0,015 A` · C. `0,30 V; 0,60 A` · D. `1,50 V; 0,75 A`.
- **Hint 3 level:** H1 `Rumus besarnya? Blv.` → H2 `0,3 × 0,20 × 5 = 0,30 V.` → H3 `I = ε/R = 0,30/2 = 0,15 A.`
- **Distraktor feedback:** B → `Belum tepat — 20 cm = 0,20 m, bukan 0,020 m.` · C → `Belum tepat — itu ε × R; Hukum Ohm memakai ε/R.` · D → `Belum tepat — cek kembali konversi panjang dan perkalian B·l·v.`
- **Langkah pembahasan:** 1) `l = 0,20 m`. 2) `ε = Blv = 0,30 V`. 3) `I = 0,15 A`. 4) Audit: gaya `BIl = 0,009 N`; daya `Fv = 0,045 W = I²R`.
- **Transfer question:** `R` digandakan menjadi `4 Ω`. → **`ε` tetap `0,30 V`; `I = 0,075 A`.**
- **CFU:** Satuan `Blv` apa? → **`T·m·m/s = V`.**

**Gejala bila gagal:** tertukar `v × B` dengan `B × v`, atau memakai `ε·R`. **Tindakan:** putar simulator 3D tangan kanan, lalu drill F2 dengan `R` divariasikan; jika arah masih salah, kembali ke `PHY-03-C1-L02`.

---

## Chapter 2 — Induktansi & trafo

**Tujuan chapter:** siswa mampu menjelaskan asal `N²` pada induktansi, membedakan `N` dengan `n`, dan memakai kekekalan daya pada trafo ideal.

### PHY-03-C2-L04 — Mengapa induktansi memakai `N²`, bukan `N`?

| Field | Nilai |
| --- | --- |
| Kode | `PHY-03-C2-L04` |
| Judul pertanyaan | Dari mana faktor kuadrat pada `L = μ₀N²A/ℓ` berasal? |
| Objective | LO3 — menghitung `L` dan `ε = −L dI/dt`; membedakan `N` vs `n` |
| Durasi | `9′` |
| Prasyarat | `[HP] PHY-03-C1-L01` · `[HP] PHY-02::MEDAN-KAWAT` · `[HP] MTH-01::SATUAN` |
| `lesson_type` | `simulation` |
| `mastery_weight` | `9` |
| Tag | `induktansi`, `solenoida`, `N-kuadrat`, `kerapatan`, `self-induksi` |
| `tag_group` | `Kurikulum Namlah` |

**Simulasi:** *Solenoida berlapis.* Kontrol: slider `N = 100–1000`, `A = (1–5)×10⁻³ m²`, `ℓ = 0,10–1,00 m`, slider `dI/dt = −20–20 A/s`, toggle tampilan `n = N/ℓ`. Output: animasi "fluks ×N, ikutan ×N", nilai `L`, nilai `ε`. Alt text: `Kumparan solenoida dengan dua efek N yang saling mengalikan menjadi N kuadrat`.

> **Catatan N vs n:** `N` = jumlah lilitan total (tak bersatuan). `n = N/ℓ` = kerapatan lilitan (per meter). Rumus juga bisa ditulis `L = μ₀ n² A ℓ`. Bila `ℓ` digandakan dengan `n` tetap, maka `N` ikut digandakan dan `L` menjadi dua kali, bukan separuh.

#### Soal formatif PHY-03-C2-L04-F1

- **Stem:** `A` dan `ℓ` tetap. Jumlah lilitan `N` digandakan. Bagaimana `L`?
- **Prediction challenge:** Geser slider `N` dari 200 ke 400 sebelum angka `L` muncul. Prediksi benar: **×4**.
- **Opsi:** A. ×2 · B. **×4 (kunci)** · C. ×8 · D. Tetap, karena `n` tidak berubah.
- **Hint 3 level:** H1 `Fluks tiap lilitan berbanding N.` → H2 `Ikutan rangkaian juga berbanding N.` → H3 `N × N = N².`
- **Distraktor feedback:** A → `Belum tepat — itu hanya menghitung fluks, bukan induktansi.` · C → `Belum tepat — tidak ada faktor 8 di sini.` · D → `Belum tepat — bila ℓ tetap, menaikkan N juga menaikkan n.`
- **Langkah pembahasan:** 1) `B = μ₀ n I = μ₀(N/ℓ)I`. 2) `Φ per lilitan ∝ N`. 3) `NΦ ∝ N²`. 4) `L = NΦ/I = μ₀N²A/ℓ`.
- **Transfer question:** `ℓ` digandakan dengan `n` tetap. → **`N` digandakan, `L` ×2.**
- **CFU:** Apa satuan `L`? → **`H` (henry), sama dengan `Wb/A`.**

#### Soal formatif PHY-03-C2-L04-F2

- **Stem:** `N = 400`, `A = 1×10⁻³ m²`, `ℓ = 0,20 m`, arus berubah `10 A/s`. Hitung `L` dan `|ε|`.
- **Prediction challenge:** Sebelum hitung, apakah `L` lebih besar atau lebih kecil dari `1 mH`? → **Sedikit lebih besar.**
- **Opsi:** A. `1,005×10⁻³ H; 1,01×10⁻² V` (kunci) · B. `5,03×10⁻⁴ H; 5,03×10⁻³ V` · C. `2,01×10⁻³ H; 2,01×10⁻² V` · D. `1,005×10⁻³ H; 1,01×10⁻¹ V`.
- **Hint 3 level:** H1 `Tulis ℓ dalam meter.` → H2 `μ₀ × 160000 × 0,001 / 0,20.` → H3 `Kalikan L dengan 10 A/s.`
- **Distraktor feedback:** B → `Belum tepat — N belum dikuadratkan.` · C → `Belum tepat — cek pembagian oleh ℓ, bukan dikali 2.` · D → `Belum tepat — desimal laju arus tergeser satu tempat.`
- **Langkah pembahasan:** 1) `n = 2000 per meter`. 2) `L = 1,005×10⁻³ H`. 3) `|ε| = L|dI/dt| = 1,005×10⁻² V` (alias `10,1 mV`). 4) Arah mengikuti Lenz.
- **Transfer question:** `dI/dt` dibuat negatif. → **Besar sama, arah berbalik ( searah arus semula ).**
- **CFU:** Tanda minus pada `ε = −L dI/dt` berarti apa? → **Arah penentang perubahan arus.**

**Gejala bila gagal:** memakai `N` linear, menulis `n` sebagai jumlah lilitan, atau lupa `ℓ` dalam meter. **Tindakan:** kunci toggle `n = N/ℓ` dan minta siswa menyebut "per meter" setiap kali `n` muncul.

---

### PHY-03-C2-L05 — Trafo ideal: tegangan naik, arus turun

| Field | Nilai |
| --- | --- |
| Kode | `PHY-03-C2-L05` |
| Judul pertanyaan | Jika tegangan sekunder lima kali lebih besar, mengapa arusnya justru seperlima? |
| Objective | LO6 + LO7 — memakai `V_s/V_p = N_s/N_p` dan `V_p I_p = V_s I_s` |
| Durasi | `8′` |
| Prasyarat | `[HP] PHY-03-C2-L04` · `[HP] PHY-01::OHM-DAYA` · `[HP] PHY-02::MEDAN-KAWAT` |
| `lesson_type` | `simulation` |
| `mastery_weight` | `7` |
| Tag | `trafo`, `rasio`, `daya`, `kekekalan`, `step-up` |
| `tag_group` | `Kurikulum Namlah` |

**Simulasi:** *Sankey dua sisi trafo.* Kontrol: slider `N_p`, `N_s`, `V_p`, `I_p`; toggle `ideal/rugi`. Output: diagram aliran `W` identik di dua sisi, panah tegangan naik/arus turun. Alt text: `Diagram aliran daya sama di sisi primer dan sekunder trafo step-up`.

#### Soal formatif PHY-03-C2-L05-F1

- **Stem:** `N_p = 200`, `N_s = 1000`, `V_p = 50 V`, `I_p = 2 A`. Tentukan `V_s`, `I_s`, dan daya.
- **Prediction challenge:** Geser `N_s` naik; tebak arah panah arus sekunder **sebelum** angka muncul. → **Turun.**
- **Opsi:** A. `250 V; 10 A` · B. **`250 V; 0,40 A; 100 W` (kunci)** · C. `10 V; 50 A` · D. `250 V; 2 A`.
- **Hint 3 level:** H1 `k = N_s/N_p.` → H2 `V_s = kV; I_s = I_p/k.` → H3 `k = 5; 50×5 = 250; 2/5 = 0,40.`
- **Distraktor feedback:** A → `Belum tepat — arus turun, bukan naik, saat tegangan naik.` · C → `Belum tepat — itu kebalikan rasio (step-down).` · D → `Belum tepat — arus primer tidak otomatis sama dengan arus sekunder.`
- **Langkah pembahasan:** 1) `k = 1000/200 = 5`. 2) `V_s = 5×50 = 250 V`. 3) `P = V_p I_p = 100 W`. 4) `I_s = P/V_s = 0,40 A`.
- **Transfer question:** `N_s` digandakan lagi. → **`V_s = 500 V`; `I_s = 0,20 A`; daya tetap `100 W`.**
- **CFU:** Mengapa arus sekunder turun? → **Karena daya kekal; `I ∝ 1/N`.**

#### Soal formatif PHY-03-C2-L05-F2

- **Stem:** Trafo step-down: `N_p = 1000`, `N_s = 100`, `V_s = 12 V`, `I_s = 5 A`. Hitung `V_p` dan `I_p`.
- **Prediction challenge:** Tegangan turun 10 kali; arus primer lebih besar atau lebih kecil? → **Lebih kecil 10 kali.**
- **Opsi:** A. `120 V; 0,50 A` (kunci) · B. `1,2 V; 50 A` · C. `120 V; 5 A` · D. `12 V; 5 A`.
- **Hint 3 level:** H1 `k = 0,1.` → H2 `V_s = kV_p ⇒ V_p = 12/0,1.` → H3 `P = 12×5 = 60 W; I_p = 60/120.`
- **Distraktor feedback:** B → `Belum tepat — itu membalik sisi primer dan sekunder.` · C → `Belum tepat — daya tidak kekal kalau arus tetap 5 A.` · D → `Belum tepat — itu berarti trafo tidak mengubah apa pun.`
- **Langkah pembahasan:** 1) `k = 0,1`. 2) `V_p = 120 V`. 3) `P = 60 W`. 4) `I_p = 0,50 A`.
- **Transfer question:** Beban sekunder diputus (`I_s = 0`). → **Daya nol; `V_s` tetap 12 V pada trafo ideal.**
- **CFU:** Satuan `answer_key` untuk daya di course ini? → **`W` (bentuk `V·A` hanya catatan pembahasan).**

**Gejala bila gagal:** menyamakan arus primer dan sekunder, atau membalik `k`. **Tindakan:** kunci sankey dan minta siswa menulis `P` di kedua sisi sebelum menjawab.

---

## Chapter 3 — Capstone soal 17–20

**Tujuan chapter:** menyelesaikan empat soal kanonik dengan strategi lima langkah + audit. **Data kanonik tidak boleh diganti** oleh angka ilustratif dari lesson latihan.

> **Peringatan authoring:** semua angka di bawah adalah data asli user. Variasi parameter hanya boleh muncul di simulated drill/Course Challenge dengan label `ilustratif`, never menggantikan tupel kanonik.

### PHY-03-C3-L06 — Strategi lima langkah sebagai alur kerja

| Field | Nilai |
| --- | --- |
| Kode | `PHY-03-C3-L06` |
| Judul pertanyaan | Urutan apa yang membuat jawaban fisika sulit salah satuan? |
| Objective | LO7 — menjalankan `B → Φ → dΦ/dt → ε → arah → audit` secara konsisten |
| Durasi | `7′` |
| Prasyarat | `[HP] PHY-03-C1-L01` · `[HP] PHY-03-C1-L02` · `[HP] PHY-03-C1-L03` · `[HP] PHY-03-C2-L04` · `[HP] PHY-03-C2-L05` |
| `lesson_type` | `challenge` |
| `mastery_weight` | `5` |
| Tag | `strategi`, `audit`, `five-steps`, `transfer`, `capstone` |
| `tag_group` | `Kurikulum Namlah` |

**Simulasi:** *Peta alur enam node.* Kontrol: drag kartu node ke urutan benar, toggle `sembunyikan audit`. Output: urutan tersusun + daftar kesalahan yang terdeteksi. Alt text: `Peta alur dari medan ke fluks turunan ggl arah dan audit`.

#### Soal formatif PHY-03-C3-L06-F1

- **Stem:** Susun ulang kartu: `ε`, `arah`, `Φ`, `audit`, `B`, `dΦ/dt`.
- **Prediction challenge:** Sebelum drag, pilih node yang paling sering terlewat siswa. → **`audit`**.
- **Opsi:** A. `B→Φ→ε→dΦ/dt→arah→audit` · B. **`B→Φ→dΦ/dt→ε→arah→audit` (kunci)** · C. `Φ→B→ε→arah→dΦ/dt→audit` · D. `B→dΦ/dt→Φ→ε→audit→arah`.
- **Hint 3 level:** H1 `Medan dulu, baru fluks.` → H2 `Turunan fluks mendahului ggl.` → H3 `Arah sebelum audit; audit terakhir.`
- **Distraktor feedback:** A → `Belum tepat — ggl tidak bisa dihitung sebelum turunan diketahui.` · C → `Belum tepat — Φ bergantung pada B.` · D → `Belum tepat — audit menutup, bukan menggantikan arah.`
- **Langkah pembahasan:** 1) Tetapkan `B`. 2) Hitung `Φ`. 3) Turunkan `dΦ/dt`. 4) Pilih rumus `ε`. 5) Tentukan arah. 6) Audit satuan + daya + batas masuk akal.
- **Transfer question:** Pada trafo, node mana yang tidak relevan? → **`B` dan `Φ`; strategi beradaptasi menjadi `k → V → I → audit daya`.**
- **CFU:** Mengapa audit disebut gerbang, bukan langkah hitung? → **Karena ia memvalidasi hasil tanpa menghasilkan besaran baru.**

**Gejala bila gagal:** mengurutkan `ε` sebelum `dΦ/dt`, atau melewati audit. **Tindakan:** drill drag ulang dengan `audit` dikunci tampil; reviewer menandatangani sebelum capstone.

---

### PHY-03-C3-L07 — Bedah soal 17: ggl self-induksi solenoida

| Field | Nilai |
| --- | --- |
| Kode | `PHY-03-C3-L07` |
| Judul pertanyaan | Berapa ggl yang menentang kenaikan arus pada solenoida ini? |
| Objective | LO3 + LO7 — `L = μ₀N²A/ℓ`, `ε = −L dI/dt`, arah Lenz |
| Durasi | `9′` |
| Prasyarat | `[HP] PHY-03-C3-L06` · `[HP] PHY-03-C2-L04` |
| `lesson_type` | `worked_example` |
| `mastery_weight` | `10` |
| Tag | `capstone`, `nomor-17`, `induktansi`, `lenz`, `self-induksi` |
| `tag_group` | `Kurikulum Namlah` |

**Simulasi:** *Preset kanonik soal 17.* Kontrol: slider `N = 100–1000` (default `500`), `A = (1–5)×10⁻³ m²` (default `2×10⁻³ m²`), `ℓ = 0,10–1,00 m` (default `0,25 m`), `I: 0→4 A` dalam `Δt = 0,05–1,0 s` (default `0,2 s`). Tombol **Kembalikan data kanonik** selalu tersedia. Alt text: `Solenoida 500 lilitan dengan arus naik dari nol ke empat ampere dalam dua persepuluh detik`.

#### Item kanonik PHY-03-C3-L07-Q17

- **Stem (data asli):** Solenoida memiliki `N = 500`, `A = 2×10⁻³ m²`, `ℓ = 25 cm`. Arus dinaikkan dari `0 → 4 A` dalam `0,2 s`. Tentukan `L`, `dI/dt`, besar `ε`, dan arahnya.
- **Prediction challenge:** Sebelum hitung, drag panah ggl: **searah atau menentang kenaikan arus?** Prediksi benar: **menentang kenaikan arus**.
- **Opsi:** A. `2,51 mV`, menentang · B. **`L = 2,513×10⁻³ H`; `dI/dt = 20 A/s`; `ε = 50,3 mV`, menentang kenaikan arus (kunci)** · C. `50,3 mV`, searah kenaikan arus · D. `10,1 mV`, menentang (`N` tidak dikuadratkan).
- **Hint 3 level:** H1 `Induktansi bukan fluks: apa yang dikuadratkan?` → H2 `L = μ₀N²A/ℓ; ubah 25 cm menjadi 0,25 m.` → H3 `L = 2,513×10⁻³ H; kalikan dengan 20 A/s.`
- **Distraktor feedback:** A → `Belum tepat — 2,513 itu mH untuk L, bukan mV untuk ε; jangan salah membaca satuan.` · C → `Belum tepat — Lenz melawan perubahan, jadi menentang kenaikan arus.` · D → `Belum tepat — fluks berbanding N, induktansi berbanding N².`
- **Langkah pembahasan:**
  1. Konversi: `ℓ = 0,25 m`.
  2. `L = (4π×10⁻⁷)(500)²(2×10⁻³)/0,25 = 2,513×10⁻³ H`.
  3. `dI/dt = (4−0)/0,2 = 20 A/s`.
  4. `|ε| = L|dI/dt| = 2,513×10⁻³ × 20 = 5,03×10⁻² V = 50,3 mV`.
  5. Arah: menentang kenaikan arus (Lenz).
  6. Audit silang: `N|ΔΦ/Δt|` dengan `Φ = (μ₀NI/ℓ)A` menghasilkan angka yang sama; satuan akhir `H·A/s = V`.
- **Transfer question:** Arus diturunkan `4→0 A` dalam waktu sama. → **`|ε| = 50,3 mV`, sekarang searah arus semula (menentang penurunan).**
- **CFU:** Jika `N` digandakan, berapa `ε` baru? → **`≈201 mV` (naik 4×, karena `L ∝ N²`).**

**Gejala bila gagal:** menjawab `2,51 mV`, memakai `N` linear, atau menyebut arah "searah". **Tindakan:** kunci preset kanonik, minta siswa menulis `mH` dan `mV` di dua baris terpisah sebelum submit.

---

### PHY-03-C3-L08 — Bedah soal 18: ggl gerak, arah, dan audit daya

| Field | Nilai |
| --- | --- |
| Kode | `PHY-03-C3-L08` |
| Judul pertanyaan | Kawat geser ini menghasilkan ggl berapa, arahnya ke mana, dan apakah dayanya kekal? |
| Objective | LO2 + LO4 + LO7 — `ε = Blv`, `I = ε/R`, audit `BIlv = I²R` |
| Durasi | `9′` |
| Prasyarat | `[HP] PHY-03-C3-L06` · `[HP] PHY-03-C1-L03` · `[HP] PHY-01::OHM-DAYA` |
| `lesson_type` | `worked_example` |
| `mastery_weight` | `10` |
| Tag | `capstone`, `nomor-18`, `ggl-gerak`, `lorentz`, `audit-daya` |
| `tag_group` | `Kurikulum Namlah` |

**Simulasi:** *Preset kanonik soal 18.* Kontrol: slider `l = 0,10–0,80 m` (default `0,50 m`), `v = 0–20 m/s` (default `10 m/s`), `B = 0–1 T` (default `0,4 T`, masuk bidang), `R = 1–20 Ω` (default `5 Ω`), toggle rel tertutup/putus. Alt text: `Rel U dengan kawat 50 sentimeter digeser ke kanan dalam medan 0,4 tesla masuk bidang`.

#### Item kanonik PHY-03-C3-L08-Q18

- **Stem (data asli):** Kawat PQ sepanjang `ℓ = 50 cm` digeser dengan `v = 10 m/s` pada rel-U dalam medan `B = 0,4 T` **masuk bidang**. Rangkaian tertutup dengan `R = 5 Ω`. Tentukan `ε`, `I`, arah arus, lalu buktikan audit daya.
- **Prediction challenge:** Drag panah `v × B` dan panah arus **sebelum** angka muncul. Prediksi benar: **`v × B` ke atas, arus `Q→P`, rangkaian CCW**.
- **Opsi:** A. `0,20 V; 0,040 A` · B. **`2,0 V; 0,40 A; Q→P (CCW); audit 0,80 W` (kunci)** · C. `2,0 V; 0,40 A; P→Q (CW)` · D. `2,0 V; 10 A`.
- **Hint 3 level:** H1 `Apa yang berubah: luas yang disapu kawat.` → H2 `ε = Blv dan arah dari v × B.` → H3 `0,4 × 0,50 × 10 = 2,0 V; 2,0/5 = 0,40 A.`
- **Distraktor feedback:** A → `Belum tepat — 50 cm = 0,50 m, bukan 0,050 m.` · C → `Belum tepat — fluks masuk bertambah, medan induksi keluar, maka CCW.` · D → `Belum tepat — I = ε/R, bukan ε·R.`
- **Langkah pembahasan:**
  1. `l = 0,50 m`.
  2. `ε = Blv = 0,4 × 0,50 × 10 = 2,0 V`.
  3. `v × B` ke atas ⇒ muatan positif ke P ⇒ arus pada kawat `Q→P`, rangkaian **CCW**.
  4. `I = ε/R = 2,0/5 = 0,40 A`.
  5. Audit: `BIlv = 0,4 × 0,40 × 0,50 × 10 = 0,80 W`; `I²R = (0,40)² × 5 = 0,80 W` (alias `0,80 W`).
- **Transfer question:** `v` digandakan menjadi `20 m/s`. → **`ε = 4,0 V`; `I = 0,80 A`; gaya ×2; daya ×4 menjadi `3,2 W`.**
- **CFU:** Rel diputus. → **`ε` tetap `2,0 V`, `I = 0`, audit daya nol.**

**Gejala bila gagal:** arah CW, konversi `50 cm` salah, atau `I = εR`. **Tindakan:** putar simulator tangan kanan, lalu minta audit `BIlv = I²R` sebelum submit berikutnya.

---

### PHY-03-C3-L09 — Bedah soal 19: gaya antar kawat dan keputusan satuan

| Field | Nilai |
| --- | --- |
| Kode | `PHY-03-C3-L09` |
| Judul pertanyaan | Besaran yang diberikan adalah gaya, atau gaya per satuan panjang? |
| Objective | LO5 + LO7 — membedakan `F` vs `F/L`, menghitung `I_Q`, membaca tanda tolak-menolak |
| Durasi | `9′` |
| Prasyarat | `[HP] PHY-03-C3-L06` · `[HP] PHY-02::MEDAN-KAWAT` · `[HP] SCI-00::MODELLING` |
| `lesson_type` | `worked_example` |
| `mastery_weight` | `10` |
| Tag | `capstone`, `nomor-19`, `gaya-kawat`, `N-per-m`, `asumsi`, `forum` |
| `tag_group` | `Kurikulum Namlah` |

**Simulasi:** *Dua kawat sejajar dengan slider panjang.* Kontrol: arah arus P/Q, `d = 0,02–0,50 m` (default `0,10 m`), panjang kawat `0,5–5 m`, toggle tampilan `F/L` vs `F total`. Alt text: `Dua kawat sejajar dengan arus berlawanan arah dan panah gaya tolak`; banner satuan muncul saat mode `F/L` aktif.

> **Banner diplomatis (wajib tampil apa adanya):** *"Besaran yang diberikan adalah gaya per satuan panjang, jadi satuannya N/m. Kami pakai asumsi ini; jika yang dimaksud gaya total, jawaban bergantung pada panjang kawat."* Banner ini juga menjadi prompt diskusi forum, bukan koreksi diam-diam.

#### Item kanonik PHY-03-C3-L09-Q19

- **Stem (data asli):** Kawat P membawa arus `I_P = 0,4 A` ke atas. Kawat Q sejajar pada jarak `d = 10 cm`. Gaya **tolak-menolak per satuan panjang** antara keduanya `4×10⁻⁷ N/m` (teks soal menulis `N`; lihat banner). Tentukan besar dan arah `I_Q`.
- **Prediction challenge:** Drag panah arus Q **sebelum** hitung. Prediksi benar: **ke bawah**, karena tolak-menolak berarti arus berlawanan.
- **Opsi:** A. `0,05 A` ke bawah · B. **`0,50 A ke bawah` (kunci)** · C. `0,50 A ke atas` · D. `0,25 A ke bawah`.
- **Hint 3 level:** H1 `Kata "tolak" memberi informasi apa?` → H2 `Satuan besaran itu N/m, jadi pakai F/L = 2×10⁻⁷ I₁I₂/d.` → H3 `I_Q = (4×10⁻⁷)(2π)(0,10)/((4π×10⁻⁷)(0,4)).`
- **Distraktor feedback:** A → `Belum tepat — 10 cm = 0,10 m, bukan 0,010 m.` · C → `Belum tepat — arus searah menghasilkan tarik, bukan tolak.` · D → `Belum tepat — konstanta 2×10⁻⁷ sudah termasuk μ₀/2π; jangan dibagi 2 lagi.`
- **Langkah pembahasan:**
  1. Nyatakan asumsi: besaran `4×10⁻⁷` bersatuan `N/m` (banner + forum).
  2. `F/L = μ₀ I_P I_Q/(2π d) = 2×10⁻⁷ I_P I_Q/d`.
  3. `I_Q = (F/L)·2πd/(μ₀ I_P) = (4×10⁻⁷)(2π)(0,10)/((4π×10⁻⁷)(0,4)) = 0,50 A`.
  4. Tolak-menolak ⇒ arah berlawanan dengan `I_P` ⇒ **`0,50 A ke bawah`**.
  5. Audit: `2×10⁻⁷(0,4)(0,5)/0,10 = 4×10⁻⁷ N/m` ✓.
- **Transfer question:** Arus Q dibalik menjadi ke atas. → **Besar tetap `0,50 A`, tetapi gaya berubah menjadi tarik.**
- **CFU:** Jika teks soal tetap ditulis `N`, apa tindakan authoring yang benar? → **Tampilkan banner asumsi, pakai `N/m` sebagai `answer_key`, dan buka thread forum; jangan mengganti angka secara senyap.**

**Gejala bila gagal:** menjawab arus searah, memakai `N` sebagai satuan jawaban, atau membagi konstanta `2×10⁻⁷` lagi. **Tindakan:** aktifkan slider panjang sampai siswa melihat bahwa `F total` berubah dengan panjang sementara `F/L` tetap; lalu routing ke forum challenge `PHY-03-C4-L11`.

---

### PHY-03-C3-L10 — Bedah soal 20: trafo ideal dan kekekalan daya

| Field | Nilai |
| --- | --- |
| Kode | `PHY-03-C3-L10` |
| Judul pertanyaan | Tegangan naik lima kali, apa yang terjadi pada arus dan dayanya? |
| Objective | LO6 + LO7 — rasio lilitan, arus sekunder, audit `V_p I_p = V_s I_s` |
| Durasi | `8′` |
| Prasyarat | `[HP] PHY-03-C3-L06` · `[HP] PHY-03-C2-L05` |
| `lesson_type` | `worked_example` |
| `mastery_weight` | `10` |
| Tag | `capstone`, `nomor-20`, `trafo`, `rasio`, `daya` |
| `tag_group` | `Kurikulum Namlah` |

**Simulasi:** *Preset kanonik soal 20.* Kontrol: `N_p = 100–1000` (default `400`), `N_s = 100–3000` (default `2000`), `V_p = 50–240 V` (default `110 V`), `I_p = 0,5–10 A` (default `4 A`). Output: sankey `440 W` di kedua sisi. Alt text: `Trafo dengan 400 lilitan primer dan 2000 lilitan sekunder mengalirkan daya 440 watt`.

#### Item kanonik PHY-03-C3-L10-Q20

- **Stem (data asli):** `N_p = 400`, `N_s = 2000`, `V_p = 110 V`, `I_p = 4 A`. Trafo dianggap ideal. Tentukan `k`, `V_s`, `I_s`, dan dayanya.
- **Prediction challenge:** Geser `N_s` naik; tebak apakah `I_s` naik atau turun. → **Turun.**
- **Opsi:** A. `550 V; 20 A` · B. **`k = 5; V_s = 550 V; I_s = 0,80 A; P = 440 W` (kunci)** · C. `22 V; 20 A` · D. `550 V; 4 A`.
- **Hint 3 level:** H1 `Rasio apa yang menentukan tegangan?` → H2 `k = N_s/N_p = 5; I berbanding terbalik dengan k.` → H3 `Daya primer 110 × 4 = 440 W; 440/550 = 0,80 A.`
- **Distraktor feedback:** A → `Belum tepat — arus justru turun saat tegangan naik.` · C → `Belum tepat — itu konfigurasi step-down.` · D → `Belum tepat — 4 A adalah arus primer, bukan arus sekunder.`
- **Langkah pembahasan:**
  1. `k = 2000/400 = 5`.
  2. `V_s = kV_p = 5 × 110 = 550 V`.
  3. `P = V_p I_p = 110 × 4 = 440 W` (alias `440 W`).
  4. `I_s = P/V_s = 440/550 = 0,80 A`.
  5. Audit: `V_s I_s = 550 × 0,80 = 440 W` = daya primer ✓.
- **Transfer question:** `N_s` digandakan menjadi `4000`. → **`V_s = 1100 V`; `I_s = 0,40 A`; daya tetap `440 W`.**
- **CFU:** Apakah trafo ideal menaikkan daya? → **Tidak; daya kekal, yang berubah hanya pasangan `V`–`I`.**

**Gejala bila gagal:** menjawab `I_s = 20 A`, memakai `k = N_p/N_s`, atau lupa audit daya. **Tindakan:** kunci sankey dua sisi; siswa harus menulis `440 W` di kedua sisi sebelum submit.

---

## Chapter 4 — Penguasaan

**Tujuan chapter:** transfer lintas konteks, musyawarah asumsi satuan, dan uji 12 soal dengan simulasi parameter.

### PHY-03-C4-L11 — Mixed Review + Forum Challenge soal 19

| Field | Nilai |
| --- | --- |
| Kode | `PHY-03-C4-L11` |
| Judul pertanyaan | Apakah aku memilih rumus dari sumber perubahan, dan bagaimana bersikap pada soal yang satunya ambigu? |
| Objective | LO1–LO7 + LO8 — memilih model lintas konteks dan mengambil keputusan asumsi secara diplomatis |
| Durasi | `8′` |
| Prasyarat | `[HP] PHY-03-C3-L07` · `[HP] PHY-03-C3-L08` · `[HP] PHY-03-C3-L09` · `[HP] PHY-03-C3-L10` |
| `lesson_type` | `review` |
| `mastery_weight` | `8` |
| Tag | `mixed-review`, `forum`, `asumsi`, `N-per-m`, `transfer`, `karma` |
| `tag_group` | `Kurikulum Namlah` |

**Simulasi:** *Kotak pengacak konteks.* Kontrol: empat preset (`solenoida`, `rel-U`, `dua kawat`, `trafo`), toggle `acak urutan`, slider `level = 1–3`. Output: kartu konteks + prompt prediksi + timer non-hitung-mundur. Alt text: `Empat kartu konteks induksi yang diacak untuk latihan memilih rumus`.

#### Soal formatif PHY-03-C4-L11-F1 (Mixed Review)

- **Stem:** Skenario mana yang paling tepat memakai `ε = −L dI/dt` daripada `Blv`?
- **Prediction challenge:** Sebelum membaca opsi, tunjuk "apa yang berubah" tiap skenario. → Kunci skenario: **arus pada kumparan berubah**.
- **Opsi:** A. Kawat geser pada rel-U · B. **Arus kumparan naik dari 0 ke 4 A (kunci)** · C. Trafo ideal dengan beban tetap · D. Kawat lurus dialiri arus tetap.
- **Hint 3 level:** H1 `Cari perubahan, bukan benda bergerak.` → H2 `Blv butuh kawat memotong medan.` → H3 `Perubahan arus pada kumparan ⇒ −L dI/dt.`
- **Distraktor feedback:** A → `Belum tepat — itu ggl gerak, memakai Blv.` · C → `Belum tepat — trafo memakai rasio lilitan dan daya.` · D → `Belum tepat — arus tetap tidak mengubah fluks.`
- **Langkah pembahasan:** 1) Identifikasi sumber perubahan. 2) Cocokkan ke rumus. 3) Tentukan arah. 4) Audit satuan.
- **Transfer question:** Kumparan sama dialiri arus turun. → **Rumus sama, arah berbalik.**
- **CFU:** Apa beda `−N dΦ/dt` dan `−L dI/dt`? → **Yang pertama perubahan fluks umum; yang kedua induksi-diri dengan `Φ ∝ I`.**

#### Soal formatif PHY-03-C4-L11-F2 (Forum Challenge)

- **Stem:** Teks soal 19 menulis satuan `N`, padahal besaran yang dipakai adalah gaya per satuan panjang. Apa keputusan terbaik sebagai siswa dan sebagai penulis konten?
- **Prediction challenge:** Vote dulu sebelum banner dibuka: "apakah angka 4×10⁻⁷ bisa dipakai langsung?" → Jawaban yang diharapkan: **bisa, dengan asumsi `N/m` yang dinyatakan**.
- **Opsi:** A. **Pakai `N/m`, tampilkan banner asumsi, buka thread forum (kunci)** · B. Ganti tulisan soal diam-diam menjadi `N/m` · C. Tolak mengerjakan sampai soal diperbaiki · D. Jawab `0,50 A` tanpa menyebut asumsi.
- **Hint 3 level:** H1 `Apakah jawaban bergantung pada panjang kawat?` → H2 `Kalau iya, besaran itu bukan gaya total.` → H3 `Gunakan N/m dan nyatakan asumsi di forum.`
- **Distraktor feedback:** B → `Belum tepat — menyunting soal tanpa catatan menghilangkan jejak audit.` · C → `Belum tepat — kita bisa menyelesaikan dengan asumsi yang transparan.` · D → `Belum tepat — angka benar tanpa asumsi tetap berisiko mis-konsepsi.`
- **Langkah pembahasan:** 1) Baca satuan dan dimensi. 2) Uji ketergantungan pada panjang. 3) Nyatakan asumsi. 4) Selesaikan. 5) Tanyakan di forum native (`forum.post`) dengan tag `nomor-19`.
- **Transfer question:** Jika later diberi panjang kawat `2 m`, apakah `answer_key` berubah? → **Tidak; `F/L` tetap `4×10⁻⁷ N/m`. Gaya total akan bergantung panjang, sehingga tetap dibahasa di forum.**
- **CFU:** Mengapa ini bukan sekadar "koreksi diam-diam"? → **Karena transparansi asumsi bagian dari kualitas jawaban dan karma diskusi.**

**Gejala bila gagal:** memilih rumus dari kata kunci permukaan, atau menganggap banner sebagai gangguan. **Tindakan:** mixed review diulang dengan urutan acak; forum challenge dinilai rubrik `+5 karma` untuk balasan membantu (sekali per id).

---

### PHY-03-C4-L12 — Course Challenge: 12 soal + simulasi parameter

| Field | Nilai |
| --- | --- |
| Kode | `PHY-03-C4-L12` |
| Judul pertanyaan | Bisakah strategi yang sama dipakai untuk 12 konteks yang berbeda? |
| Objective | LO1–LO8 — penguasaan penuh lintas konsep, arah, satuan, dan audit |
| Durasi | `10′` |
| Prasyarat | `[HP] PHY-03-C4-L11` |
| `lesson_type` | `challenge` |
| `mastery_weight` | `8` |
| Tag | `course-challenge`, `simulasi`, `transfer`, `audit`, `mastery` |
| `tag_group` | `Kurikulum Namlah` |

**Simulasi parameter (semua preset berlabel `ilustratif`, tidak mengganti tupel kanonik soal 17–20):**

| Parameter | Rentang | Default | Dipakai CQ |
| --- | --- | --- | --- |
| `N` | `50–1500` | `500` | CQ01, CQ05, CQ12 |
| `B` | `0–1 T` | `0,4 T` | CQ02, CQ03, CQ04 |
| `l` | `0,10–0,80 m` | `0,50 m` | CQ03, CQ04 |
| `v` | `0–20 m/s` | `10 m/s` | CQ03, CQ04 |
| `d` | `0,02–0,50 m` | `0,10 m` | CQ11 |
| `L` | `0,05–1,00 H` | `0,20 H` | CQ06, CQ07 |
| `N_p / N_s` | `100–2000` | `400 / 2000` | CQ08, CQ09 |
| `R` | `1–20 Ω` | `5 Ω` | CQ04 |
| `dI/dt` | `−20–20 A/s` | `20 A/s` | CQ06, CQ12 |

Alt text simulasi: `Panel parameter induksi dengan slider N B panjang kecepatan jarak induktansi dan rasio trafo`.

**CQ01 — Fluks periodik.** `Φ = 0,02 cos(10t) Wb`, `N = 50`.
- **Prediction challenge:** Kapan jarum voltmeter diam? → saat turunan nol.
- **Transfer question:** `ω` digandakan. → `ε` puncak ×2.
- **Hint 3 level:** H1 turunan kosinus → H2 `ε_max = NΦ₀ω` → H3 `50 × 0,02 × 10 = 10 V`.
- **Distraktor feedback:** A `0,02 V` → itu amplitudo fluks, bukan ggl; B `0,20 V` → lupa `N`.
- **Langkah pembahasan:** 1) `Φ₀ = 0,02 Wb`; 2) `ε = NΦ₀ω sin ωt`; 3) puncak `10 V`; 4) nol di `t = 0`.
- **CFU:** Satuan puncak? → `V`.

**CQ02 — Lenz dengan medan melemah.** `B` masuk bidang melemah.
- **Prediction challenge:** Drag panah medan induksi. → masuk bidang.
- **Transfer question:** `B` masuk bidang bertambah. → CCW.
- **Hint 3 level:** H1 apa yang hilang? → H2 induksi mengganti yang hilang → H3 CW.
- **Distraktor feedback:** `CCW` → itu untuk fluks masuk bertambah; `tidak ada arus` → kawat diam tetap terinduksi.
- **Langkah pembahasan:** 1) fluks masuk turun; 2) induksi masuk; 3) CW.
- **CFU:** Kata kunci Lenz? → `perubahan`.

**CQ03 — Arah ggl gerak terbalik.** PQ digeser kiri, `B` keluar bidang.
- **Prediction challenge:** Tebak ujung tinggi sebelum vektor ditampilkan. → P (atas).
- **Transfer question:** `B` dibalik saja. → Q yang tinggi.
- **Hint 3 level:** H1 `v = −x` → H2 `B = +z` → H3 `v × B = +y`.
- **Distraktor feedback:** `Q tinggi` → itu hasil `B × v` atau geseran kanan; `bergantung R` → R tidak menentukan potensial.
- **Langkah pembahasan:** 1) tulis vektor; 2) cross product; 3) muatan positif ke P.
- **CFU:** Rumus besarnya berubah? → tidak, tetap `Blv`.

**CQ04 — Ggl gerak lengkap + audit.** `l = 0,30 m`, `B = 0,5 T`, `v = 4 m/s`, `R = 2 Ω`.
- **Prediction challenge:** `v` digandakan, daya berapa kali? → 4×.
- **Transfer question:** `R` digandakan. → `I` setengah, `ε` tetap.
- **Hint 3 level:** H1 `Blv` → H2 `0,5×0,30×4 = 0,60 V` → H3 `0,60/2 = 0,30 A`; audit `I²R = 0,18 W`.
- **Distraktor feedback:** `0,06 V` → konversi `0,30 m` salah; `1,20 A` → `ε·R`.
- **Langkah pembahasan:** 1) `ε = 0,60 V`; 2) `I = 0,30 A`; 3) audit `0,18 W` (kesetaraan `0,18 V·A`).
- **CFU:** Satuan `answer_key` daya? → `W`.

**CQ05 — N versus n.** `N = 1000`, `ℓ = 0,50 m`, `A = 1×10⁻³ m²`.
- **Prediction challenge:** `n` lebih besar atau lebih kecil dari `N`? → lebih kecil.
- **Transfer question:** `ℓ` digandakan dengan `n` tetap. → `L` ×2.
- **Hint 3 level:** H1 `n = N/ℓ` → H2 `n = 2000 per meter` → H3 `L = μ₀n²Aℓ = 2,513×10⁻³ H`.
- **Distraktor feedback:** `n = 1000 per meter` → lupa bagi ℓ; `L ∝ N` → lupa kuadrat.
- **Langkah pembahasan:** 1) `n = 2000 per meter`; 2) `L = 2,513×10⁻³ H`; 3) satuan `H`.
- **CFU:** `N` bersatuan? → tidak.

**CQ06 — Self-induksi arus turun.** `L = 0,20 H`, `I: 3→1 A` dalam `0,1 s`.
- **Prediction challenge:** Arah ggl searah atau menentang arus semula? → searah.
- **Transfer question:** Arus justru naik. → ggl menentang kenaikan.
- **Hint 3 level:** H1 `dI/dt = −20 A/s` → H2 `ε = −L dI/dt` → H3 `+4,0 V`.
- **Distraktor feedback:** `−4,0 V` → tanda minus bukan nilai negatif; `2,0 V` → interval salah.
- **Langkah pembahasan:** 1) `ΔI = −2 A`; 2) `dI/dt = −20 A/s`; 3) `ε = +4,0 V`; 4) arah searah arus semula.
- **CFU:** Apa yang "dilawan"? → penurunan arus.

**CQ07 — Energi induktor.** `L = 0,20 H`, `I` digandakan.
- **Prediction challenge:** Energi berapa kali? → 4×.
- **Transfer question:** `L` digandakan saja. → energi ×2.
- **Hint 3 level:** H1 `U = ½LI²` → H2 `I` dikuadratkan → H3 faktor 4.
- **Distraktor feedback:** `×2` → lupa kuadrat; `×8` → menggandakan keduanya tanpa sadar.
- **Langkah pembahasan:** 1) `U₀ = ½(0,20)(4²) = 1,6 J`; 2) `I → 8 A` memberi `6,4 J`; 3) faktor 4.
- **CFU:** Satuan `answer_key` energi? → `J`.

**CQ08 — Trafo step-up.** `N_p = 200`, `N_s = 1000`, `V_p = 50 V`, `I_p = 2 A`.
- **Prediction challenge:** `I_s` lebih kecil? → ya.
- **Transfer question:** Beban sekunder diputus. → daya nol.
- **Hint 3 level:** H1 `k = 5` → H2 `V_s = 250 V` → H3 `I_s = 0,40 A`.
- **Distraktor feedback:** `10 A` → arus ikut naik; `100 V` → rasio terbalik.
- **Langkah pembahasan:** 1) `k = 5`; 2) `V_s = 250 V`; 3) `P = 100 W`; 4) `I_s = 0,40 A`.
- **CFU:** Daya primer? → `100 W`.

**CQ09 — Trafo step-down.** `N_p = 1000`, `N_s = 100`, `V_s = 12 V`, `I_s = 5 A`.
- **Prediction challenge:** `V_p` lebih besar? → ya, 10×.
- **Transfer question:** `I_s` digandakan. → `I_p` ikut digandakan.
- **Hint 3 level:** H1 `k = 0,1` → H2 `V_p = 120 V` → H3 `I_p = 0,50 A`.
- **Distraktor feedback:** `1,2 V` → sisi tertukar; `5 A` → daya tidak kekal.
- **Langkah pembahasan:** 1) `k = 0,1`; 2) `V_p = 120 V`; 3) `P = 60 W`; 4) `I_p = 0,50 A`.
- **CFU:** `k < 1` berarti? → step-down.

**CQ10 — Audit dua arah.** Data CQ04.
- **Prediction challenge:** `BIlv` sama dengan apa? → `I²R`.
- **Transfer question:** `R` digandakan. → daya turun setengah.
- **Hint 3 level:** H1 gaya `BIl` → H2 daya mekanik `Fv` → H3 samakan dengan `I²R`.
- **Distraktor feedback:** `0,09 W` → lupa faktor `v`; `0,36 W` → arus salah.
- **Langkah pembahasan:** 1) `F = 0,5×0,30×0,30 = 0,045 N`; 2) `P = Fv = 0,18 W`; 3) `I²R = 0,18 W`.
- **CFU:** Mengapa audit ini kuat? → dua jalur terpisah sampai ke angka sama.

**CQ11 — Gaya per satuan panjang baru.** `F/L = 8×10⁻⁷ N/m`, `I_P = 0,5 A`, `d = 0,20 m`.
- **Prediction challenge:** Arus Q searah atau berlawanan untuk tarik? → searah.
- **Transfer question:** Tanya "gaya total 8×10⁻⁷ N" tanpa panjang. → informasi tidak cukup.
- **Hint 3 level:** H1 konstanta `2×10⁻⁷` → H2 `I_Q = (F/L)·2πd/(μ₀I_P)` → H3 `1,60 A`.
- **Distraktor feedback:** `0,80 A` → lupa faktor 2π; `1,60 A ke bawah` → arah untuk tarik salah.
- **Langkah pembahasan:** 1) satuan `N/m`; 2) substitusi; 3) `I_Q = 1,60 A`; 4) tarik ⇒ searah, jadi **ke atas**.
- **CFU:** Apa beda tarik dan tolak? → searah vs berlawanan.

**CQ12 — Transfer soal 17 dengan parameter ilustratif.** `N = 250`, `A = 4×10⁻³ m²`, `ℓ = 0,20 m`, `I: 0→2 A` dalam `0,4 s`.
- **Prediction challenge:** Lebih besar atau lebih kecil dari `50,3 mV` kanonik? → lebih kecil.
- **Transfer question:** Kembalikan tombol kanonik. → `50,3 mV` muncul kembali, membuktikan preset tidak merusak data asli.
- **Hint 3 level:** H1 `L = μ₀N²A/ℓ` → H2 `L = 1,571×10⁻³ H` → H3 `dI/dt = 5 A/s`, `ε = 7,85×10⁻³ V`.
- **Distraktor feedback:** `7,85 mV` sebagai `answer_key` → satuan harus `V`; `31,4 mV` → `dI/dt` salah.
- **Langkah pembahasan:** 1) `L = 1,571×10⁻³ H`; 2) `dI/dt = 5 A/s`; 3) `ε = 7,85×10⁻³ V`; 4) arah menentang kenaikan.
- **CFU:** Apakah ini menggantikan soal 17? → **Tidak; berlabel ilustratif dan tombol kanonik tetap ada.**

**Gejala bila gagal:** skor < 80% pada dua konteks berbeda, atau masih salah satuan pada CQ04/CQ11/CQ12. **Tindakan:** ulang H+1 5 item, H+3 8 item mixed, H+7 12 item + 2 transfer; if masih < 80%, H+14 dan routing ke lesson sumber konsep yang gagal.

---

## 0.4 Daftar prasyarat aktif yang dipakai

| Concept key | Status yang disyaratkan | Dipakai lesson |
| --- | --- | --- |
| `MTH-01::SATUAN` | `active` | L01, L04 |
| `MTH-01::TURUNAN` | `active` | L01 |
| `PHY-01::OHM-DAYA` | `active` | L03, L05, L08 |
| `PHY-02::FLUKS` | `active` | L01 |
| `PHY-02::MEDAN-KAWAT` | `active` | L04, L05, L09 |
| `PHY-02::TANGAN-KANAN` | `active` | L02, L03 |
| `SCI-00::MODELLING` | `active` | L09 |

> Validasi otomatis menolak publish bila salah satu concept key berstatus `draft`, `arsip`, atau tidak terdaftar. Lihat `../VALIDASI-QA.md` TC-02 dan TC-07.

---

## 0.5 Tanda tangan reviewer

| Peran | Nama | Tanggal | Catatan |
| --- | --- | --- | --- |
| Penulis konten | agen induksi & QA | 2026-11-27 | 12 lesson, 27 item, 4 tupel kanonik utuh |
| Guru reviewer fisika | `<diisi>` | `<diisi>` | Wajib cek 50,3 mV · 2,0 V/0,40 A · 0,50 A bawah · 550 V/0,80 A |
| Reviewer QA/CI | `<diisi>` | `<diisi>` | Wajib hijau 44/44 + 72/72 sebelum publish |
