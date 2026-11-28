# Kurikulum Multi-Course Namlah Akademi

**Versi:** 1.0.0 · **Status:** kanonik untuk batch produksi ini · **Platform:** Odoo 20 (`website_slides` + `akademi_core`)

Dokumen ini adalah peta induk untuk 5 course mandiri di atas Odoo 20. Angka cakupan di bawah adalah **plafon maksimal hasil agen** dan dipakai apa adanya: tidak ada lesson yang dipotong demi efisiensi. Total **58 lesson, 560 menit, ≈ 9,3 jam**.

> Catatan penamaan: `C` (tanpa angka) adalah konsep audit asumsi/satuan di SCI-00. `C1` sampai `C5` adalah **chapter/outcome MTH-01**, ditulis lengkap sebagai `MTH-01-C1` ... `MTH-01-C5` bila rawan tertukar.

---

## 1. Ringkasan angka kanonik

| Course | Chapter | Lesson | Waktu | Konsep inti |
|---|---:|---:|---:|---|
| SCI-00 Kaidah Berpikir Sains | 4 | 10 | 70′ | `K`, `C` |
| MTH-01 Matematika untuk Sains | 5 | 15 | 150′ | `M1`–`M5` |
| PHY-01 Listrik & Rangkaian DC | 3 | 9 | 80′ | `E1`, `E2` |
| PHY-02 Medan Magnet & Gaya | 4 | 12 | 120′ | `B1`–`B3` |
| PHY-03 Induksi Elektromagnetik | 4 | 12 | 140′ | `I1`–`I4` |
| **Total** | **20** | **58** | **560′ ≈ 9,3 jam** | 16 konsep |

### 1.1 Data kanonik soal 17–20 (wajib, tidak boleh diganti angka ilustratif)

| Soal | Data pemberian | Hasil kanonik | Konsep pengunci |
|---|---|---|---|
| **17** | 500 lilitan, `A = 2e-3 m²` (= 2 × 10⁻³ m²), `ℓ = 25 cm`, arus `0 → 4 A` dalam `0,2 s` | **50,3 mV**, menentang kenaikan arus (Lenz) | `I3` |
| **18** | `ℓ = 50 cm`, `v = 10 m/s`, `B = 0,4 T`, `R = 5 Ω` | **2,0 V; 0,40 A; CCW, Q→P** | `I2` + `E1` |
| **19** | `I_P = 0,4 A` ke atas, `d = 10 cm`, `F/L = 4e-7 N/m` (= 4 × 10⁻⁷ N/m), tolak | **I_Q = 0,50 A ke bawah** | `B2` + `M2` |
| **20** | `400 → 2000` lilitan, `110 V`, `4 A` | **550 V; 0,80 A** (daya kekal 440 W) | `I4` + `E2` |

> Soal 19 menampilkan teks asli, lalu banner diplomatis: besaran yang diberikan adalah gaya **per satuan panjang**, jadi satuannya `N/m`. Jika yang dimaksud gaya total, jawaban bergantung pada panjang kawat. Banner ini dibahas di forum, bukan disembunyikan.

---

## 2. DAG konsep lengkap

### 2.1 Simpul dan home course

| ID konsep | Nama konsep | Home course | Ringkasan |
|---|---|---|---|
| `K` | Landasan berpikir sains: observasi, model, prediksi, uji | SCI-00 | Cara mengubah pertanyaan menjadi model yang bisa diuji |
| `C` | Audit asumsi, satuan, dan konsistensi bukti | SCI-00 | Unit-check, dimensional check, dan keputusan saat data ambigu |
| `M1` | Aljabar, substitusi, dan isolasi variabel | MTH-01 | Manipulasi persamaan tanpa kehilangan tanda atau faktor |
| `M2` | Vektor, skalar, orientasi, dan hasil kali silang | MTH-01 | Arah, tangan kanan, serta tarik versus tolak |
| `M3` | Laju perubahan dan gradien diskrit `Δ/Δt` | MTH-01 | Membedakan besaran dengan laju perubahannya |
| `M4` | Proporsionalitas, pangkat, skala, dan rasio | MTH-01 | Termasuk `N²`, faktor skala `k`, dan konversi cm ke m |
| `M5` | Sistem dua persamaan dan audit konservasi | MTH-01 | Input = output, misalnya `V_p I_p = V_s I_s` |
| `E1` | Medan listrik, beda potensial, Hukum Ohm, rangkaian DC | PHY-01 | `I = ε/R`, seri/paralel, ujung potensial tinggi |
| `E2` | Daya, energi, dan audit konservasi rangkaian | PHY-01 | `P = VI = I²R`, sankey daya |
| `B1` | Sumber medan magnet: kawat lurus dan solenoida | PHY-02 | `B = μ₀I/(2πd)`, `B = μ₀nI` |
| `B2` | Gaya pada kawat berarus dan interaksi dua kawat sejajar | PHY-02 | `F/L = μ₀ I₁ I₂/(2πd)`, tarik/tolak |
| `B3` | Arah medan, superposisi, dan simetri | PHY-02 | Aturan tangan kanan sebelum perhitungan |
| `I1` | Fluks magnet dan perubahan fluks | PHY-03 | `Φ = BA cos θ` versus `dΦ/dt` |
| `I2` | GGL induksi gerak dan arah `v × B` / Lenz | PHY-03 | `ε = Blv`, arus `Q→P` pada soal 18 |
| `I3` | Induktansi solenoida dan GGL akibat perubahan arus | PHY-03 | `L = μ₀N²A/ℓ`, `ε = L ΔI/Δt` |
| `I4` | Trafo ideal dan kekekalan daya | PHY-03 | `V_s/V_p = N_s/N_p`, `V_p I_p = V_s I_s` |

### 2.2 Relasi prasyarat

```mermaid
flowchart TD
  K --> C
  K --> M1
  K --> M2
  K --> M3
  K --> M4
  K --> M5
  C -.soft.-> M4
  C -.soft.-> B2
  C -.soft.-> I3
  C -.soft.-> I4
  M1 --> M2
  M1 --> M3
  M1 --> M4
  M1 --> M5
  M2 -.soft.-> M3
  M2 --> B3
  M2 --> B2
  M2 --> I2
  M3 --> I1
  M3 --> I3
  M4 --> B1
  M4 --> I3
  M4 --> I4
  M5 --> E2
  M5 --> I4
  E1 --> E2
  E1 --> B2
  E1 --> I2
  E2 --> I4
  B3 --> B1
  B3 --> B2
  B3 --> I2
  B1 --> B2
  B1 --> I3
  I1 --> I2
  I1 --> I3
  I1 --> I4
  I2 -.soft.-> I4
```

Daftar edge kanonik (`hard` = wajib untuk gate, `soft` = rekomendasi/hint, tidak memblokir):

| Dari | Ke | Jenis | Alasan |
|---|---|---|---|
| `K` | `C` | hard | Model harus diaudit sebelum dipakai |
| `K` | `M1`, `M2`, `M3`, `M4`, `M5` | hard | Sains memberi makna pada aljabar |
| `C` | `M4` | soft | Unit-check memperkuat skala dan konversi |
| `C` | `B2` | soft | Khusus banner `N/m` pada soal 19 |
| `C` | `I3`, `I4` | soft | Audit `N²` dan daya sebelum jawaban akhir |
| `M1` | `M2`, `M3`, `M4`, `M5` | hard | Substitusi dasar untuk semua cabang |
| `M2` | `M3` | soft | Arah membantu membaca grafik vektor |
| `M2` | `B3`, `B2`, `I2` | hard | Arah tangan kanan dan `v × B` |
| `M3` | `I1`, `I3` | hard | `dΦ/dt` dan `ΔI/Δt` |
| `M4` | `B1`, `I3`, `I4` | hard | `1/d`, `N²`, dan `k = N_s/N_p` |
| `M5` | `E2`, `I4` | hard | Konservasi daya |
| `E1` | `E2`, `B2`, `I2` | hard/soft | `I = ε/R` dipakai ulang; `E1→I2` hard gate soal 18 |
| `E2` | `I4` | hard | Gate soal 20 |
| `B3` | `B1`, `B2`, `I2` | hard | Arah sebelum besaran |
| `B1` | `B2`, `I3` | hard | Medan kawat dan solenoida |
| `I1` | `I2`, `I3`, `I4` | hard | Fluks adalah akar semua induksi |
| `I2` | `I4` | soft | Transfer konteks, bukan prasyarat hitungan |

---

## 3. Tabel 5 course

| Kode | Nama | Tujuan terukur | Cakupan | Batasan | Chapter / Lesson | Waktu | Prasyarat | Lanjutan |
|---|---|---|---|---|---|---:|---|---|
| **SCI-00** | Kaidah Berpikir Sains | Membedakan observasi, model, prediksi, uji; mengaudit asumsi dan satuan sebelum menghitung | `K`, `C`; C1 Observasi (L01–L02), C2 Model & Uji (L03–L05), C3 Satuan & Estimasi (L06–L08), C4 Asumsi & Bukti (L09–L10) | Tidak mengajarkan rumus fisika kuantitatif; contoh bersifat kualitatif dan unit-check | **4 / 10** | **70′** | Tidak ada (course entry) | MTH-01 dan seluruh course fisika |
| **MTH-01** | Matematika untuk Sains | Menguasai aljabar, vektor, laju, proporsi, dan sistem konservasi untuk sains | `M1`–`M5`; C1 Aljabar (L01–L03), C2 Vektor & Arah (L04–L06), C3 Laju & Grafik (L07–L09), C4 Proporsi & Skala (L10–L12), C5 Sistem & Konservasi (L13–L15) | Turunan dibatasi laju diskrit dan gradien linear; tanpa kalkulus lanjut | **5 / 15** | **150′** | SCI-00 `K` (C1–C2) | PHY-01, PHY-02, PHY-03 |
| **PHY-01** | Listrik & Rangkaian DC | Menjelaskan dan menghitung arus, tegangan, serta daya pada rangkaian DC | `E1`, `E2`; C1 Medan & Ohm (L01–L03), C2 Rangkaian DC (L04–L06), C3 Daya & Audit (L07–L09) | Sumber ideal, rangkaian linier; tanpa AC, kapasitor, atau transien | **3 / 9** | **80′** | MTH-01 C1 ≥ 75% **dan** C2 ≥ 80% | PHY-02, PHY-03 |
| **PHY-02** | Medan Magnet & Gaya | Menentukan sumber medan, arah medan, dan gaya pada kawat berarus | `B1`–`B3`; C1 Sumber Medan (L01–L03), C2 Arah & Superposisi (L04–L06), C3 Gaya pada Kawat (L07–L09), C4 Dua Kawat Sejajar (L10–L12) | Medan statis, kawat lurus dan solenoida ideal; tanpa material magnetik atau induksi | **4 / 12** | **120′** | MTH-01 C2 ≥ 80% **dan** C5 ≥ 80%; PHY-01 `E1` ≥ 80% | PHY-03 |
| **PHY-03** | Induksi Elektromagnetik | Memodelkan fluks, GGL gerak, induktansi, dan trafo ideal beserta audit dayanya | `I1`–`I4`; C1 Fluks (L01–L03), C2 GGL Gerak (L04–L06), C3 Induktansi (L07–L09), C4 Trafo & Daya (L10–L12) | Induksi kuasi-statik, trafo ideal tanpa rugi inti; tanpa fase AC | **4 / 12** | **140′** | MTH-01 C2 ≥ 80%, C4 ≥ 75%; PHY-02 `B2`, `B3` ≥ 80%; PHY-01 `E1`, `E2` ≥ 80% | Capstone `C`, forum, sertifikat |

### 3.1 Outcome chapter MTH-01 versus konsep

| Outcome | Konsep | Ambang yang dipakai gate |
|---|---|---:|
| `MTH-01-C1` | `M1` | ≥ 75% |
| `MTH-01-C2` | `M2` | ≥ 80% |
| `MTH-01-C3` | `M3` | ≥ 75% (soft gate PHY-03) |
| `MTH-01-C4` | `M4` | ≥ 75% |
| `MTH-01-C5` | `M5` | ≥ 80% |

---

## 4. Aturan gate

Nilai diambil dari `akademi.mastery` (skala 0–1) di Odoo. Ambang ditulis dalam persen untuk kemudahan pembacaan; `80% = 0,80`. Maks **2 attempt per item**, koreksi selalu berupa event baru, bukan penimpaan.

### 4.1 Hard gate (cutaan wajib, memblokir unlock)

| Target | Cutaan hard gate | Sumber |
|---|---|---|
| Masuk **PHY-01** | MTH-01 `C1 ≥ 75%` **dan** `C2 ≥ 80%` | `MTH-01.M1`, `MTH-01.M2` |
| Masuk **PHY-02** | MTH-01 `C2 ≥ 80%` **dan** `C5 ≥ 80%` **ditambah** PHY-01 `E1 ≥ 80%` | `MTH-01.M2`, `MTH-01.M5`, `PHY-01.E1` |
| Masuk **PHY-03** | MTH-01 `C2 ≥ 80%`, `C4 ≥ 75%`; PHY-02 `B2 ≥ 80%`, `B3 ≥ 80%`; PHY-01 `E1 ≥ 80%`, `E2 ≥ 80%` | enam konsep prasyarat |
| Buka soal **17** | `I3` terpenuhi | `PHY-03.I3` |
| Buka soal **18** | `I2` **dan** `E1` terpenuhi | `PHY-03.I2`, `PHY-01.E1` |
| Buka soal **19** | `B2` **dan** `M2` terpenuhi | `PHY-02.B2`, `MTH-01.M2` |
| Buka soal **20** | `I4` **dan** `E2` terpenuhi | `PHY-03.I4`, `PHY-01.E2` |

Jika hard gate gagal: course/soal tetap terlihat tetapi terkunci; siswa mendapat **1–2 lesson remedial** sesuai peta gejala (bagian 8), lalu cek ulang `H+1`. Tidak ada kunci jawaban sebelum gate terpenuhi.

### 4.2 Soft gate (tidak memblokir)

| Soft gate | Ambang | Efek |
|---|---:|---|
| SCI-00 `C` sebelum PHY-02 C4 / soal 19 | ≥ 80% | Banner asumsi `N/m` dan prompt forum otomatis aktif |
| MTH-01 `C3` sebelum PHY-03 C3 | ≥ 75% | Hint tambahan untuk `ΔI/Δt` |
| PHY-01 `E2` sebelum PHY-02 C4 | ≥ 75% | Sankey daya dipakai sebagai pembahasan |
| PHY-02 `B1` sebelum PHY-03 C3 | ≥ 75% | Refresh solenoida 1 lesson, tanpa tambah mastery |
| SCI-00 `K` sebelum MTH-01 C5 | ≥ 80% | Prompt prediksi sebelum sistem persamaan |

Soft gate hanya mengubah hint, urutan saran, dan banner. Ia **tidak** mengubah enrolment, `member_status`, atau sertifikat.

### 4.3 Gate soal kanonik

| Soal | Gate konsep | Diperiksa saat | Remedial bila gagal |
|---|---|---|---|
| 17 → `I3` | `I3` (+ soft `M3`, `M4`, `C`) | Sebelum attempt | `PHY-03-C3-L08`, lalu `MTH-01-C4-L11` |
| 18 → `I2` + `E1` | `I2`, `E1` | Sebelum attempt prediksi arah | `PHY-03-C2-L05`, lalu `PHY-01-C2-L05` |
| 19 → `B2` + `M2` | `B2`, `M2` (+ soft `C`) | Sebelum attempt arah | `PHY-02-C4-L12`, lalu `MTH-01-C2-L06` |
| 20 → `I4` + `E2` | `I4`, `E2` | Sebelum attempt hitung arus | `PHY-03-C4-L11`, lalu `PHY-01-C3-L08` |

---

## 5. Diagnostic bypass dan provisional mastery

 Diagnostic 12 item diberikan sekali di awal, mencakup ke-16 konsep melalui item majemuk.

| No | Konsep yang diukur | Konteks contoh |
|---:|---|---|
| 1 | `K` + `C` | Membedakan pengamatan dari interpretasi |
| 2 | `M1` + `M4` | Isolasi variabel dan konversi `25 cm → 0,25 m` |
| 3 | `M2` + `B3` | Arah tangan kanan pada kawat berarus |
| 4 | `M3` + `I1` | Membedakan `Φ` dari `dΦ/dt` |
| 5 | `M5` + `E2` | Audit `VI` dua sisi |
| 6 | `E1` | `I = ε/R` |
| 7 | `B1` + `I3` | Medan solenoida dan `N²` |
| 8 | `B2` + `M2` | Tolak-menolak dua kawat, mirip soal 19 |
| 9 | `I2` + `E1` | GGL gerak, mirip soal 18 |
| 10 | `I4` + `E2` | Trafo ideal, mirip soal 20 |
| 11 | `C` | Ambiguitas `N` versus `N/m` |
| 12 | `K` + `C` | Transfer ke konteks baru |

Aturan:

1. **Lulus diagnostic:** skor **≥ 85%** (minimal **11/12**), dan tidak ada miss pada konsep gate yang dipakai jalur siswa. Gate hard ditandai `bypassed_by_diagnostic = true`.
2. **Provisional mastery:** konsep yang lolos diberi mastery `0,85` bersifat **provisional**, berlaku sampai **H+1**. Checkpoint H+1 berisi 5 item campuran (50% lama, 30% near-transfer, 20% konteks baru).
3. Jika checkpoint H+1 **≥ 80%**, status provisional diangkat menjadi permanen; bila **< 80%**, provisional dicabut, gate dikembalikan, dan siswa mendapat **1–2 lesson remedial**.
4. Jika diagnostic **< 85%**, tidak ada bypass. Siswa mengikuti gate normal; tiap konsep yang gagal mendapat **1–2 lesson remedial**, lalu cek ulang H+1.
5. Provisional mastery tidak pernah menimpa `akademi.mastery` permanen tanpa checkpoint H+1, dan tidak pernah diperoleh dari lesson `review_only`.

---

## 6. Dua jalur siswa

### 6.1 Jalur A: siswa XI siap aljabar, ±6 jam / 5 hari

Memakai diagnostic bypass. Durasi di bawah adalah maksimum; lesson dengan mastery ≥ 80% dilewati. Total **360′ = 6 jam**.

| Hari | Durasi | Fokus | Gate / keluaran |
|---|---:|---|---|
| 1 | 60′ | Diagnostic 12 item (20′); SCI-00 `C3-L06–L08` + `C4-L09–L10` (20′); MTH-01 `C1-L01–L02` (20′) | Profil mastery; provisional bila ≥ 85% |
| 2 | 70′ | MTH-01 `C2-L04–L06` (25′), `C4-L10–L12` (25′), `C5-L13–L15` (20′); `C3-L07–L09` hanya bila miss | C1, C2, C4, C5 memenuhi gate |
| 3 | 75′ | PHY-01 C1–C3 (`E1`, `E2`) 50′; setup soal 18 15′; cek gate 10′ | PHY-01 `E1`, `E2` ≥ 80% |
| 4 | 80′ | PHY-02 `C2-L04–L06` + `C4-L10–L12` 45′; soal 19 20′; cek gate 15′ | `B2`, `B3` ≥ 80%; banner `N/m` aktif |
| 5 | 75′ | PHY-03 `C2-L04–L06`, `C3-L07–L09`, `C4-L10–L12` 45′; soal 17 + 20 20′; checkpoint H+1 10′ | 4 soal kanonik selesai; provisional dikonfirmasi |

### 6.2 Jalur B: lemah matematika, ±9 jam / 3 minggu

Tanpa bypass, pendampingan penuh, dua attempt per item, remedial 1–2 lesson, pengulangan H+1 (opsional H+3). Total **540′ = 9 jam**.

| Minggu | Durasi | Fokus | Gate / keluaran |
|---|---:|---|---|
| 1 | 130′ | SCI-00 seluruh 10 lesson (70′) + MTH-01 `C1-L01–L03` dan `C2-L04–L06` (60′) | `K`, `C`, `M1`, `M2` stabil |
| 2 | 170′ | MTH-01 `C3-L07–L09`, `C4-L10–L12`, `C5-L13–L15` (90′) + PHY-01 9 lesson (80′) | Masuk PHY-01 dan PHY-02 terbuka |
| 3 | 240′ | PHY-02 12 lesson dengan kompresi 10′ bila `B1` sudah kuat (110′); PHY-03 12 lesson (100′); 4 soal kanonik + forum (20′); checkpoint H+1 (10′) | PHY-03 terbuka; soal 17–20 selesai |

Perbedaan utama: jalur A menghemat waktu lewat diagnostic dan skip; jalur B menambah scaffold, unit-check, dan remedial, tetapi **tidak mengurangi cakupan 58 lesson**.

---

## 7. Matriks konsep → course → lesson → soal 17–20

Legenda: `●` = konsep pengunci/gate; `○` = pendukung; `·` = tidak dipakai langsung.

| Konsep | Home course | Lesson kunci | 17 | 18 | 19 | 20 | Gate terkait |
|---|---|---|---|---|---|---|---|
| `K` | SCI-00 | `SCI-00-C1-L01`–`L05` | ○ | ○ | ○ | ○ | entry MTH-01 |
| `C` | SCI-00 | `SCI-00-C3-L06`–`C4-L10` | ○ | ○ | ● | ○ | soft gate soal 19 (`N/m`) |
| `M1` | MTH-01 | `MTH-01-C1-L01`–`L03` | ○ | ○ | ○ | ○ | PHY-01 C1 ≥ 75% |
| `M2` | MTH-01 | `MTH-01-C2-L04`–`L06` | · | ● | ● | · | soal 19; PHY-02/PHY-03 C2 ≥ 80% |
| `M3` | MTH-01 | `MTH-01-C3-L07`–`L09` | ○ | · | · | · | soft gate PHY-03 |
| `M4` | MTH-01 | `MTH-01-C4-L10`–`L12` | ● | ○ | ○ | ● | PHY-03 C4 ≥ 75% |
| `M5` | MTH-01 | `MTH-01-C5-L13`–`L15` | · | ○ | · | ○ | PHY-02 C5 ≥ 80% |
| `E1` | PHY-01 | `PHY-01-C1-L01`–`C2-L06` | · | ● | ○ | · | soal 18; PHY-02/PHY-03 ≥ 80% |
| `E2` | PHY-01 | `PHY-01-C3-L07`–`L09` | · | ○ | · | ● | soal 20; PHY-03 ≥ 80% |
| `B1` | PHY-02 | `PHY-02-C1-L01`–`L03` | ○ | · | ○ | · | soft gate PHY-03 C3 |
| `B2` | PHY-02 | `PHY-02-C3-L07`–`C4-L12` | · | · | ● | · | soal 19; PHY-03 ≥ 80% |
| `B3` | PHY-02 | `PHY-02-C2-L04`–`L06` | · | ● | ○ | · | PHY-03 ≥ 80% |
| `I1` | PHY-03 | `PHY-03-C1-L01`–`L03` | ○ | ○ | · | ○ | prasyarat internal PHY-03 |
| `I2` | PHY-03 | `PHY-03-C2-L04`–`L06` | · | ● | · | · | soal 18 |
| `I3` | PHY-03 | `PHY-03-C3-L07`–`L09` | ● | · | · | · | soal 17 |
| `I4` | PHY-03 | `PHY-03-C4-L10`–`L12` | · | · | · | ● | soal 20 |

### 7.1 Jejak empat soal kanonik

| Soal | Lesson pengunci | Jejak prasyarat ringkas |
|---|---|---|
| 17 | `PHY-03-C3-L07`–`L09` | `K → M1 → M3 → I1 → I3`, dengan `M4` (`N²`), `B1` (solenoida), `C` (satuan `ℓ = 0,25 m`) |
| 18 | `PHY-03-C2-L04`–`L06` | `K → M2 → B3 → I2`, digabung `E1` untuk `I = ε/R` dan `E2` untuk audit daya |
| 19 | `PHY-02-C4-L10`–`L12` | `K → C` (asumsi `N/m`) + `M2` (tarik/tolak) + `M4` (`10 cm = 0,10 m`) + `B2` |
| 20 | `PHY-03-C4-L10`–`L12` | `K → M4 → I4` + `M5`/`E2` untuk `V_p I_p = V_s I_s = 440 W` |

---

## 8. Peta pemulihan cepat per gejala

Berlaku 1–2 lesson, maks 2 attempt per item, cek ulang H+1.

| Gejala pada jawaban | Diagnosis | Remedial 1–2 lesson | Cek ulang |
|---|---|---|---|
| Soal 17 keluar **2,51 mV** | `ℓ = 25 cm` tidak dikonversi; induktansi memakai `N`, bukan `N²` | `MTH-01-C4-L11`, lalu `PHY-03-C3-L08` | Hitung ulang `L = μ₀N²A/ℓ` → 50,3 mV |
| Soal 17 angka benar tapi arah searah arus | Lenz dianggap "melawan arus", bukan melawan perubahan | `SCI-00-C2-L04`, lalu `PHY-03-C1-L02` | Prediksi arah sebelum hitung |
| Soal 18 keluar **0,20 V; 0,040 A** | `50 cm` tidak dikonversi jadi `0,50 m` | `SCI-00-C3-L06`, lalu `MTH-01-C4-L11` | `ε = 0,4 × 0,50 × 10 = 2,0 V` |
| Soal 18 angka benar tapi arus **CW** | `v × B` tertukar; ujung potensial tinggi terbalik | `MTH-01-C2-L05`, lalu `PHY-02-C2-L05` | Drag panah dulu: CCW, `Q→P` |
| Soal 19 keluar **0,05 A** | Desimal/jarak salah; konstanta `μ₀/2π` dianggap `μ₀` | `MTH-01-C4-L11`, lalu `PHY-02-C4-L11` | Substitusi `4e-7 × 2π × 0,10 / ((4πe-7) × 0,4)` |
| Soal 19 arus **ke atas** | Tarik dan tolak tertukar | `MTH-01-C2-L06`, lalu `PHY-02-C4-L12` | Tolak ⇒ arus berlawanan ⇒ ke bawah |
| Soal 19 memakai `N`, bukan `N/m` | Besaran dibaca sebagai gaya total | `SCI-00-C4-L09`, lalu `SCI-00-C4-L10` | Buka banner asumsi dan thread forum |
| Soal 20 keluar **550 V; 20 A** atau **4 A** | Rasio arus tidak dibalik; daya primer tidak diaudit | `PHY-03-C4-L11`, lalu `PHY-01-C3-L08` | `I_s = 440/550 = 0,80 A` |
| GGL tetap dipakai saat rangkaian putus | `ε` dan `I` tidak dibedakan | `PHY-01-C1-L03`, lalu `PHY-03-C2-L04` | Toggle putus/tertutup: `ε` ada, `I → 0` |

---

## 9. Aturan anti-overlap

1. Setiap konsep memiliki **tepat satu `home_concept`** sesuai kolom home course di bagian 2.1. Hanya home course yang boleh menaikkan `akademi.mastery` permanen untuk konsep itu.
2. Konsep yang muncul kembali di course lain wajib ditandai `review_only = true`, `home_concept = <COURSE>.<KONSEP>`, dan `mastery_delta = 0`. Ia memberi pengulangan terjadwal, bukan penguasaan baru.
3. Contoh: `B2` tetap ber-home di `PHY-02` meski dipakai PHY-03 untuk soal 19; `E1` tetap ber-home di `PHY-01` meski dipakai soal 18; `M2` tetap ber-home di `MTH-01` meski dipakai gate soal 19.
4. Satu soal kanonik hanya punya satu ID stabil: `PHY-03-Q17` ... `PHY-03-Q20` dengan record `problem_phy_03_q17` ... `problem_phy_03_q20`. Tidak ada salinan soal di course lain; course lain hanya menautkan prasyarat.
5. Gate soal tidak pernah memberi mastery kepada konsep yang bukan home-nya; gate hanya membuka akses dan memicu remedial di home course.
6. Diagnostic bypass boleh menulis `provisional = true`, tetapi tidak boleh mengubah `home_concept` dan tidak boleh menjadikan konsep tersebut milik course lain.
7. Jika dua penulis mengklaim konsep yang sama, konflik diselesaikan oleh peta ini, bukan oleh kesepakatan lokal; perubahan peta wajib melalui mekanisme bagian 10.

---

## 10. Perubahan course dan tata kelola

Setiap perubahan pada chapter, lesson, gate, soal 17–20, metadata Odoo, atau konversi satuan wajib mengikuti:

1. **`TEMPLATE-KANONIK.md` v1.0.0** - struktur dan field wajib setiap lesson/problem tidak boleh disimpangkan; perubahan template hanya oleh Agen 1.
2. **`CONTENT-REVIEW.md`** - checklist review konten harus lolos sebelum publish, termasuk kecocokan angka kanonik, satu `home_concept`, dan bebas CJK.
3. Urutan wajib: usulan perubahan → review template → revisi peta ini (Agen 2) → revisi konten oleh pemilik file → QA ulang 4 soal → bump versi, `TEMPLATE-CHANGELOG.md`, dan `CHANGELOG.md` oleh Agen 1.
4. Perubahan yang menyentuh angka kanonik, cutaan gate, atau ID konsep dianggap **breaking** dan membekukan batch sampai ditandatangani ulang oleh kelima agen.
5. Dokumen governance di atas adalah rujukan mengikat. Bila belum tersedia di workspace, Agen 1 yang membuat/membekukannya sebelum handoff konten; agen lain dilarang membuat pengganti lokal.

---

## 11. Berkas yang dihasilkan dalam batch ini

| File | Pemilik | Status |
|---|---|---|
| `namlah-work/Docs/akademi/KURIKULUM-MULTI-COURSE.md` (**riwayat; mirror sudah dihapus**) | Agen 2 - peta kurikulum | Dibuat pada batch ini |
| `namlah-work/Docs/akademi/AGENT-PLAYBOOK.md` (**riwayat; mirror sudah dihapus**) | Agen 1 - template & governance | Dibuat pada batch ini |

> **Riwayat:** kedua path di atas merujuk mirror lama `namlah-work/` yang sudah
> dihapus dari repo pada 28 Nov 2026 (commit `24f3c7a`). Lokasi aktif di root:
> `Docs/akademi/KURIKULUM-MULTI-COURSE.md` dan `Docs/akademi/AGENT-PLAYBOOK.md`.
> Lihat catatan di [`README.md`](../README.md).

Tidak ada file lain yang diubah dalam batch ini.
