# Template Kanonik Namlah Akademi — Versi 1.0.0 (Beku)

| Atribut | Nilai |
|---|---|
| Versi | **1.0.0** |
| Status | **Disetujui — beku** |
| Tanggal penetapan | 2026-11-27 |
| Pemilik | Tim Kurikulum Namlah Akademi |
| Domain | akademi.lokal.or.id |
| Skema pendamping | `SCHEMA-LESSON.json` (draft 2020-12, `template_version = "1.0.0"`) |
| Dokumen terkait | `TEMPLATE-CHANGELOG.md`, `CONTENT-REVIEW.md`, `RENCANA-AKADEMI-LOKAL.md` |

> Dokumen ini adalah spesifikasi konten yang telah disetujui. Perubahan tidak boleh menimpa versi 1.0.0. Setiap perubahan wajib mengikuti `TEMPLATE-CHANGELOG.md` dan `CONTENT-REVIEW.md`, serta didokumentasikan sebelum kode disentuh.

---

## 0. Sumber kebenaran dan konvensi

1. **Odoo 20 Community adalah source of truth** untuk identitas, kursus, konten, enrolmen, progres resmi, forum, karma, badge, dan sertifikat. Modul yang dipakai: `website_slides`, `website_forum`, `semut_academy_bridge`, serta model turunan `akademi.problem`, `akademi.attempt`, `akademi.mastery`.
2. **Satu angka gamification: karma Odoo.** Angka yang tampil di UI adalah `res.users.karma` dan `gamification.badge_user`. Tidak ada variabel `xp`, `local_xp`, atau skor gamification lokal. Event lesson/song dari bridge dikonversi 1:1 ke karma (`1 XP bridge = 1 karma`) lalu menjadi `gamification.karma.tracking`.
3. **Karma bersifat idempoten per `kind:id`.** Pengiriman event yang sama dua kali tidak boleh menambah karma dua kali. Badge diberikan sekali per id.
4. **Bahasa:** Bahasa Indonesia. Ejaan yang dipakai: GGL, fluks, induksi, karma, mastery, prasyarat, pembahasan. Desimal di UI memakai koma (`2,5`); di JSON memakai titik (`2.5`) sesuai standar JSON.
5. **Brand:** Inter untuk teks, Space Grotesk untuk judul dan angka, KaTeX untuk rumus. Token: `--nm-gold #F0B848` (aksen/CTA), `--nm-green #31A866` (progres/sukses), `--nm-ink #102017` (teks/border), `--nm-paper #FFFDF4` (permukaan baca).
6. **Status warna:** benar = hijau, belum tepat = amber, merah hanya untuk error sistem/validasi. Kontras teks minimal 4,5:1 dan border input minimal 3:1.

---

## 1. Prinsip inti

> **Satu layar = satu ide = satu keputusan.**

Artinya, pada satu layar atau satu kartu interaktif:

- hanya **satu** tujuan pembelajaran yang sedang dikejar;
- hanya **satu** ide fisika yang disampaikan (misalnya "fluks berubah", bukan "fluks dan induktansi sekaligus");
- hanya **satu** keputusan yang diminta dari siswa (pilih arah, masukkan angka, atau temukan kesalahan — tidak dua sekaligus);
- satu layar dapat diselesaikan dalam **5–120 detik**, dengan total lesson 5–10 menit;
- bila ada dua ide, dua soal, atau dua pertanyaan, konten wajib dipecah menjadi dua blok atau dua lesson.

Dilarang menggabungkan prediksi arah dan hitungan angka dalam satu layar yang sama. Prediksi arah selalu mendahului hitungan.

---

## 2. Hierarki konten dan aturan unlock

### 2.1 Hierarki

| Level | Unit | Aturan kanonik |
|---|---|---|
| 1 | **Course** | Satu jalur pembelajaran utuh, misalnya `fisika-induksi-xi`. Memiliki minimal 1 Chapter dan 1 Course Challenge. |
| 2 | **Chapter** | Berisi **3–5 lesson**. Satu Chapter = satu kumpulan ide yang saling terkait. Contoh: `3. Induksi Elektromagnetik`. |
| 3 | **Challenge Set** | Berisi **5–8 soal** dengan **minimal 3 tipe soal** berbeda. Menguji seluruh lesson dalam Chapter. |
| 4 | **Course Challenge** | Berisi **10–12 soal** yang mengacak seluruh Chapter, memuat minimal 2 konteks transfer. Menjadi gerbang sertifikat. |

### 2.2 Aturan unlock

1. Lesson dalam Chapter terbuka **berurutan**. Lesson ke-`n+1` terbuka setelah lesson ke-`n` selesai, artinya seluruh blok Selanjutnya sudah dikunjungi dan CFU memiliki `score ≥ 0,55`.
2. Challenge Set terbuka setelah **semua lesson** dalam Chapter selesai.
3. Chapter berikutnya terbuka setelah Chapter sebelumnya selesai, artinya semua lesson selesai **dan** Challenge Set Chapter tersebut memiliki `m_eff ≥ 0,70`.
4. Course Challenge terbuka setelah **semua Challenge Set** selesai dengan `m_eff ≥ 0,70`.
5. Sertifikat aktif bila Course Challenge selesai dan `m_eff ≥ 0,80` pada seluruh LO kritis, dengan minimal 2 jawaban benar pada konteks berbeda.
6. Sesi ulang H+1/H+3/H+7/H+14 **tidak memblokir** jalur utama, tetapi wajib diselesaikan bila `m_eff < 0,80` sebelum sertifikat diterbitkan.
7. Gagal pada item arah (`direction`) menjadikan siswa otomatis diarahkan ke lesson pengantar arah (L2 dalam kurikulum perdana) sebelum melanjutkan.
8. **Deny-by-default:** konten terkunci tidak dikirim ke browser. Kunci jawaban (`answer_key`) hanya dapat dibaca oleh group `akademi.group_teacher` dan `base.group_system`.
9. Batas percobaan: maksimal **3 attempt per soal per sesi**. Attempt ke-4 ditolak dengan pesan: *"Batas percobaan tercapai. Lihat pembahasan atau lanjut ke sesi ulang."*

### 2.3 Komposisi Challenge Set dan Course Challenge

| Aturan | Challenge Set | Course Challenge |
|---|---|---|
| Jumlah soal | 5–8 | 10–12 |
| Minimum tipe soal | 3 | 4 |
| Proporsi | 60% aplikasi langsung, 40% transfer dekat | 50% materi lama, 30% transfer dekat, 20% konteks baru |
| Waktu | 8–12 menit | 18–25 menit |
| Bobot mastery | `mastery_weight` per soal, normalisasi 1,0 per set | `mastery_weight` per soal, normalisasi 1,0 per set |

---

## 3. Enam tipe lesson

Setiap lesson wajib memilih **satu** `lesson_type`. Blok ditulis berurutan sesuai tabel; blok tidak boleh digabung.

### 3.1 Ringkasan

| `lesson_type` | Tujuan utama | Blok wajib (urutan) | Durasi | CFU |
|---|---|---|---|---|
| `concept` | Memperkenalkan satu ide | `stimulus` → `idea` → `contrast` → `cfu` | 5–7′ | 1 soal konsep |
| `simulation` | Mengamati perilaku lewat kontrol | `stimulus` → `simulation` → `guided_question` → `cfu` | 7–9′ | 1 prediksi + 1 hitung ringan |
| `worked_example` | Menelusuri prosedur benar | `stimulus` → `worked_step` → `unit_check` → `guided_question` → `cfu` | 7–9′ | 1 soal paralel |
| `prediction` | Mengunci intuisi sebelum hitung | `stimulus` → `prediction` → `answer_reveal` → `cfu` | 6–8′ | 1 prediksi arah |
| `challenge` | Menguji satu soal utuh | `stimulus` → `question` → `feedback` → `explanation` → `cfu` | 8–10′ | soal itu sendiri |
| `review` | Menguatkan retention | `summary` → `mixed_review` → `cfu` | 5–8′ | 2–3 item campuran |

### 3.2 Blok UI dan micro-copy per tipe

#### `concept`

- **Blok UI:** judul lesson, breadcrumb, kartu `stimulus` berisi SVG atau grafik, kartu `idea` satu paragraf, kartu `contrast` dua kolom, `ConfidenceSlider`, `FeedbackBanner`, tombol **Lanjut**.
- **Micro-copy:**
  - Pembuka: *"Satu ide dulu. Kita lihat apa yang berubah."*
  - `contrast`: *"Kiri:Besarnya fluks. Kanan:Seberapa cepat fluks berubah. Mana yang bikin ggl muncul?"*
  - CFU: *"Pilih satu: kapan ggl muncul?"*
  - Lanjut: *"Oke, ide ini kita pakai di simulasi."*

#### `simulation`

- **Blok UI:** `stimulus`, panel `simulation` dengan 1–3 slider, tombol **Pasang ulang**, label nilai langsung, `guided_question`, `FeedbackBanner`, `cfu`. Simulasi dibatasi maksimal 90 detik sebelum prompt muncul.
- **Micro-copy:**
  - Instruksi: *"Geser dulu. Apa yang berubah saat kamu menaikkan kecepatan?"*
  - Reset: *"Pasang ulang"*.
  - Pengamatan: *"Catat satu hal yang berubah dan satu hal yang tetap."*
  - Estimasi: *"≈2 menit"*.

#### `worked_example`

- **Blok UI:** `stimulus`, `worked_step` bernomor (3–5 langkah), `unit_check`, `guided_question` "kamu coba langkah terakhir", `ExplanationStepper`, `cfu`.
- **Micro-copy:**
  - Pembuka: *"Ikuti langkahnya. Di langkah 3, satuan berubah dari cm ke m."*
  - Dimensi: *"Cek dulu: satuan akhirnya sudah m/s belum?"*
  - Prompt giliran siswa: *"Sekarang giliranmu. Hitung langkah terakhirnya."*

#### `prediction`

- **Blok UI:** `stimulus`, kartu prediksi dengan 2–4 opsi arah, `ConfidenceSlider`, tombol **Kunci tebakan**, `answer_reveal`, `FeedbackBanner`, `cfu`. Hitungan belum ditampilkan sebelum tebakan dikunci.
- **Micro-copy:**
  - *"Tebak dulu arahnya, baru kita hitung. Tidak apa-apa salah."*
  - Tombol: *"Kunci tebakan"*.
  - Reveal: *"Arahnya menentang perubahan fluks. Sekarang kita lihat angkanya."*

#### `challenge`

- **Blok UI:** header "Soal 3 dari 5 · ≈2 menit", progress segmented, `stimulus` berisi stem dan diagram, opsi A–D / input, `ConfidenceSlider`, tombol **Cek jawaban**, `FeedbackBanner`, `HintAccordion`, `ExplanationStepper`, tombol **Lewati dulu**.
- **Micro-copy:**
  - *"Cek jawaban"*.
  - *"Lihat pembahasan"*.
  - *"Coba lagi"*.
  - *"Lewati dulu"* — soal yang dilewati masuk set review.

#### `review`

- **Blok UI:** kartu `summary` tiga poin, `mixed_review` 50/30/20, daftar item yang pernah salah, `MasteryBar`, `cfu`.
- **Micro-copy:**
  - *"Kita ulang yang dulu paling sering bikin salah."*
  - *"Sudah kuasai? Kamu bisa lanjut, tapi jadwal ulang tetap berjalan."*
  - Selesai: *"Tersimpan. Ketemu lagi di H+3."*

---

## 4. Delapan tipe soal

| `type` | Format jawaban | Aturan penulisan | Contoh prompt |
|---|---|---|---|
| `mcq` | Satu kunci opsi | 4 opsi A–D; 1 kunci; 3 distraktor terdiagnosis | *"Pilih pernyataan yang benar tentang ggl induksi."* |
| `numeric_unit` | Angka + satuan | `value`, `unit`, `tolerance`; satuan SI kanonik; desimal JSON memakai titik | *"Ubah 250 cm/s ke m/s."* |
| `direction` | Satu arah | Opsi arah eksplisit (atas/bawah/masuk bidang/keluar bidang/CCW/CW); SVG berisi penunjuk | *"Arah arus induksi setelah fluks naik?"* |
| `order` | Urutan kunci | Minimal 3 item; urutan dinilai berurutan; ada alternatif tombol selain drag | *"Urutkan langkah hitung induktansi."* |
| `select_two` | Dua kunci | Tepat dua jawaban benar dari 4–6 opsi; tidak ada jawaban ketiga | *"Pilih dua besaran yang berubah saat N digandakan."* |
| `find_error` | Id baris/token | 3–5 baris solusi; tepat satu baris salah; penjelasan salahnya wajib ada | *"Di baris mana satuan berubah?"* |
| `short_reasoning` | Teks singkat | 2–4 `rubric_keywords`; maksimal 3 kalimat; dinilai guru sebelum skor penuh | *"Jelaskan mengapa arus turun saat tegangan naik."* |
| `sim_param` | Parameter simulasi | `param_bounds` `{min,max,step}`; nilai kunci harus berada dalam rentang | *"Setel jarak agar gaya menjadi 4×10⁻⁷ N/m."* |

Catatan:

- `mcq`, `direction`, dan `order` memakai opsi ber-`key` stabil. Urutan tampilan di-shuffle deterministik per user dan attempt (lihat §7).
- `numeric_unit` dan `sim_param` menerima jawaban dengan toleransi relatif maupun absolut; penulis wajib mengisi `tolerance`.
- `short_reasoning` tidak diberi skor 1 otomatis. Sistem memberi `score = 0,5` sementara sampai guru reviewer menyetujui rubric keyword.
- Setiap soal wajib memiliki satu entri di `answer_key`. Entri ini tidak pernah dikirim ke browser.

---

## 5. Feedback taxonomy (reason-first)

Urutan wajib feedback, yaitu **alasan dahulu, angka terakhir**:

1. **Alasan konseptual** — satu kalimat yang menjelaskan hukum/prinsipnya.
2. **Bukti** — data, grafik, atau langkah yang mendukung alasan itu.
3. **Koreksi arah** — bagian mana dari penalaran siswa yang perlu diubah.
4. **Hasil** — angka atau arah akhir, baru muncul di langkah keempat.
5. **Ajakan lanjut** — satu tindakan berikutnya, bukan ceramah tambahan.

Dilarang memulai feedback dengan *"Salah"*, *"Nilaimu kurang"*, atau sekadar *"Benar"* tanpa alasan.

| `feedback_key` | Arti | Micro-copy reason-first | Tindakan lanjut |
|---|---|---|---|
| `correct` | Benar, alasan lengkap | *"Benar! Kamu menangkap arah medan dengan tepat, karena fluksnya berubah."* | `+20 karma` bila first-try |
| `concept_confusion` | Tertukar konsep | *"Menarik! Fluks besar belum tentu bikin ggl yang penting adalah perubahannya."* | Ulang blok `contrast` |
| `unit_error` | Satuan belum dikonversi | *"Jawabanmu mendekat. Cek langkah 2: 250 cm harus jadi 2,5 m dulu. Di mana satuanmu berubah?"* | Buka `unit_check` |
| `sign_direction` | Tanda/arah keliru | *"Besarnya sudah benar. Tanda minus di sini berarti arahnya menentang perubahan, bukan nilai negatif."* | Kembali ke `prediction` |
| `arithmetic` | Hitungan keliru | *"Rumusmu sudah pas. Coba hitung ulang 4 dibagi 0,2, lalu cocokkan lagi dengan kalkulatormu."* | Coba lagi, hint H2 |
| `prerequisite_gap` | Prasyarat belum kuat | *"Kita lewati satu prasyarat dulu: konversi satuan. Ambil 2 menit untuk lesson ini."* | Rujuk lesson prasyarat |
| `misread` | Salah baca soal | *"Cek lagi kalimat soalnya: yang ditanyakan arus, bukan tegangan."* | Sorot stem |
| `reasoning_incomplete` | Jawaban benar, alasan kurang | *"Angkanya benar. Tambahkan satu kalimat mengapa arusnya turun agar jawabanmu lengkap."* | `short_reasoning` lanjutan |

Feedback tampil di `aria-live="polite"`, muncul 1,2 detik, tanpa suara default. Chip karma tampil setelah feedback terbaca.

---

## 6. Hint ladder tiga level

| Level | Isi | Aturan | Micro-copy |
|---|---|---|---|
| H1 | Pertanyaan pemandu | Tidak boleh memuat rumus atau angka kunci | *"Apa yang berubah saat arus naik?"* |
| H2 | Prinsip atau rumus | Boleh memuat rumus, tidak boleh memuat hasil akhir | *"Gunakan ε = −L ΔI/Δt."* |
| H3 | Langkah hitung/batas | Boleh memuat langkah terakhir, tidak boleh menyebut opsi jawaban | *"Hitung L lebih dulu; N dikuadratkan."* |

Aturan:

1. `hints[][]` selalu berisi **tiga** entri per soal, berurutan H1, H2, H3.
2. H1 tersedia setelah attempt ke-1, H2 setelah attempt ke-2, H3 setelah attempt ke-3 atau setelah 2× jawaban belum tepat.
3. Setiap hint mengurangi **5 karma**, dengan batas bawah 0. Tombol: **"Petunjuk (−5 karma)"**.
4. Hint yang sudah dibuka tetap terbuka pada reload dan tidak dikenakan biaya dua kali.
5. Setelah 2× salah, tombol **"Lihat pembahasan"** tampil otomatis dan `score` maksimal turun ke 0,3 (lihat §8).

---

## 7. Explanation stepper, confidence, dan retry deterministik

### 7.1 Explanation stepper

- 3–5 langkah, satu ide per langkah, bernomor "Langkah 1/3".
- Setiap langkah memuat: judul pendek, persamaan KaTeX bila perlu, dan satu `unit_check` bila ada besaran.
- Langkah terakhir selalu **"Cek cepat"**: cocokkan hasil dengan analisis dimensi atau batas logika.
- Navigasi: tombol **Sebelumnya** / **Selanjutnya**, serta panah kiri/kanan pada keyboard.
- Contoh untuk 250 cm/s → 2,5 m/s:
  1. *"Tulis faktor konversi: 100 cm = 1 m."*
  2. *"Kalikan: 250 cm/s × (1 m / 100 cm)."*
  3. *"Hasil: 2,5 m/s. Cek cepat: cm hilang, satuan tersisa m/s."*

### 7.2 Confidence slider

- Skala 1–5, default 3, label: 1 *"Tebakan"*, 2 *"Kurang yakin"*, 3 *"Cukup yakin"*, 4 *"Yakin"*, 5 *"Sangat yakin"*.
- **Tidak mengubah** `score` benar/salah dan tidak mengubah karma.
- Dipakai untuk prioritas review: benar dengan confidence ≤2 → review lebih awal; salah dengan confidence ≥4 → ditandai sebagai mis-konsepsi untuk guru.
- Nilai confidence ikut tercatat di `akademi.attempt` sebagai telemetri.

### 7.3 Retry deterministik

- Seed dihitung dari `hash(user, soal, attempt)` dengan rumus kanonik:
  `seed = SHA256("{user_id}|{problem_id}|{attempt}")` lalu 8 karakter heksadesimal pertama dijadikan integer.
- Seed yang sama menghasilkan urutan opsi, varian angka, dan `Idempotency-Key` yang sama pada perangkat, reload, maupun sesi offline yang tersinkron.
- Shuffle memakai Fisher-Yates berbasis seed. Varian angka hanya boleh berasal dari rentang yang ditulis penulis di `param_bounds`.
- Attempt 1 memakai bentuk dasar; attempt 2 dan 3 memakai varian deterministik. Kunci jawaban mengikuti varian, bukan teks statis.
- Attempt ke-4 ditolak; tidak ada retry tak terbatas, tidak ada angka acak yang berubah tanpa seed.

---

## 8. Mastery dan penjadwalan ulang

### 8.1 Skor per attempt

| Kondisi | `score` |
|---|---|
| Benar pada attempt pertama, tanpa hint, tanpa pembahasan | `1` |
| Benar setelah H1 | `0,7` |
| Benar setelah H2 | `0,5` |
| Benar setelah H3 atau setelah melihat pembahasan | `0,3` |
| Tidak benar sampai attempt ke-3 | `0` |

### 8.2 Rumus mastery

```
m = Σ(w_i × score_i) / Σ(w_i)
```

- `w_i` adalah `mastery_weight` tiap item, bilangan positif; penulis menormalkan bobot agar jumlahnya 1,0 per set.
- `m` berkisar 0–1 dan disimpan di `akademi.mastery` sebagai turunan yang boleh dibangun ulang (bukan source of truth).
- Peluruhan: `m_eff = m × 2^(−Δ/30)`, dengan `Δ` = jumlah hari sejak attempt terakhir. Faktor peluruhan hanya untuk penjadwalan dan ambang, bukan untuk mengubah `m` tersimpan.

Contoh: dua item dengan bobot 2 dan 1, skor 1 dan 0,7 menghasilkan `m = (2×1 + 1×0,7)/3 = 0,90`. Setelah 10 hari, `m_eff = 0,90 × 2^(−10/30) ≈ 0,71`.

### 8.3 Ambang keputusan

| Ambang | Makna | Tindakan UI |
|---|---|---|
| `< 0,55` | Belum masuk | Ulang blok atau lesson prasyarat; CFU belum lolos |
| `≥ 0,55` | Lolos lanjut | Lesson berikutnya terbuka |
| `≥ 0,70` | Kuasai Chapter | Challenge Set berikutnya / Chapter berikutnya terbuka |
| `≥ 0,80` | Siap sertifikat | Sertifikat aktif bila syarat konteks berbeda terpenuhi |

### 8.4 Jadwal ulang

| Titik | Isi | Selesai jika |
|---|---|---|
| **H+1** | 5 item, ≈3 menit, materi yang baru saja salah | `m_eff ≥ 0,70` |
| **H+3** | 8 item mixed review | `m_eff ≥ 0,70` |
| **H+7** | 12 item + 2 item transfer | `m_eff ≥ 0,80` |
| **H+14** | Hanya bila H+7 masih `< 0,80` | `m_eff ≥ 0,80` atau rujuk guru |

Mixed review selalu **50% materi lama, 30% transfer dekat, 20% konteks baru**. Bila setelah H+14 masih `< 0,80`, item masuk antrean guru reviewer dan siswa mendapat pesan: *"Kita bantu dari sini. Guru kami akan meninjau jawabanmu."*

---

## 9. Aturan karma

| Event | Karma | Catatan |
|---|---|---|
| Benar first-try | `+20` | Chip tampil setelah feedback reason-first |
| Benar setelah retry | `+10` | Termasuk setelah hint H1–H3 |
| Menjawab tapi belum tepat | `+5` | Diberikan untuk usaha, sekali per attempt |
| Membuka hint | `−5` | Min 0, sekali per level per soal |
| Lesson selesai | `+10` | Sekali per lesson per user |
| Membantu jawaban forum | `+5` | Hanya bila balasan ditandai membantu |
| Challenge Set selesai | `+15` | Sekali per set per user |

- Batas karma **200 per hari per user**. Lewat batas → event antre, bukan ditolak permanen.
- Badge bronze/silver/gold memakai aset `semut_academy_bridge`, identik di tiga frontend.
- Semua perubahan karma tercatat sebagai `gamification.karma.tracking` dengan idempotensi `kind:id`.
- UI tidak pernah menghitung XP lokal. Teks yang dipakai selalu **karma**, misalnya *"+20 karma"*, bukan *"+20 XP"*.

---

## 10. Field authoring dan validasi

Field wajib mengikuti `SCHEMA-LESSON.json`. Ringkasan untuk penulis:

| Field | Jenis | Aturan penulisan |
|---|---|---|
| `id` | string | Slug unik global, huruf kecil, tanda hubung |
| `course_id` | string | Slug course yang sudah terdaftar di Odoo |
| `chapter` | string | Format `"N. Judul Chapter"` |
| `lesson_type` | enum | Salah satu dari 6 tipe di §3 |
| `objectives` | array | 1–3 tujuan terukur, awali `LO` |
| `prerequisites` | array | Id lesson/besaran prasyarat; boleh kosong |
| `blocks[]` | array | Urutan blok sesuai tipe lesson |
| `questions[]` | array | Minimal 1 soal; `type` dari 8 tipe di §4 |
| `hints[][]` | array | Tiga level per soal, urut H1–H3 |
| `feedback_map` | object | Minimal `correct` + taxonomy yang dipakai soal |
| `explanation_steps[]` | array | 3–5 langkah, terakhir "Cek cepat" |
| `cfu` | object | `question_id`, `prompt`, `expected_answer`, `passing_score 0,55`, `max_attempts 3`, `on_fail` |
| `tags` | array | Minimal 1 tag slug |
| `estimated_seconds` | integer | 60–900 detik |
| `difficulty` | enum | `easy`, `medium`, `hard` |
| `unit` | string/null | Simbol SI kanonik, atau null bila tanpa besaran |
| `answer_key` | object | Kunci per soal + alasan; hanya teacher |
| `image.alt_text` | string | Wajib diisi; bila tanpa diagram tulis "Tanpa diagram. ..." |
| `mastery_weight` | number | 0 < w ≤ 1 |
| `template_version` | const | Selalu `"1.0.0"` |

Field opsional baru wajib berprefiks `x-` dan tidak boleh mengubah validasi konten lama (lihat `TEMPLATE-CHANGELOG.md`).

Gate CI sebelum impor Odoo:

1. JSON parseable dan tervalidasi terhadap `SCHEMA-LESSON.json`.
2. Checksum `prompt + answer` unik; tabrakan id produksi ditolak.
3. `alt_text` tidak kosong; semua diagram SVG memiliki `<title>` dan `<desc>`.
4. Jumlah soal Challenge Set 5–8 dengan minimal 3 tipe; Course Challenge 10–12.
5. Diff memiliki reviewer dan tanda tangan guru reviewer.

---

## 11. Aksesibilitas WCAG 2.2 AA dan mobile 360 px

1. Keyboard penuh: `1–4` memilih opsi, `Enter` mengirim, `H` membuka hint, `Esc` menutup modal, panah kiri/kanan untuk stepper.
2. `aria-live="polite"` untuk feedback; `role="alert"` hanya untuk error sistem.
3. Skip-link di awal halaman; fokus terlihat dengan ring 3 px; tidak ada keyboard trap kecuali modal dengan `FocusTrap`.
4. Kontras minimal 4,5:1 untuk teks, 3:1 untuk border dan ikon; target sentuh minimal 44×44 px.
5. Input berukuran 16 px agar iOS tidak zoom otomatis.
6. `prefers-reduced-motion`: matikan animasi, confetti, dan transisi geser.
7. Diagram SVG inline memakai `role="img"`, `<title>`, dan `<desc>`. Rumus KaTeX memiliki label teks alternatif.
8. Drag/order selalu memiliki alternatif tombol naik/turun.
9. Layout responsif di 360/640/768/1024/1280 px. Di 360 px: tanpa scroll horizontal, border 2 px, shadow 4 px, tombol utama penuh lebar, header soal tetap satu baris.
10. Status simpan dan offline memiliki teks, bukan hanya ikon: *"Menyimpan… → Tersimpan ✓ → Belum tersimpan · Coba lagi"* dan *"Koneksi putus. Jawabanmu sudah tersimpan di perangkat dan dikirim saat online lagi."*

Target performa: JS awal ≤180 KB gzip, LCP <2,5 s, CLS <0,1, INP <200 ms pada mobile.

---

## 12. Definition of done

Sebuah lesson dinyatakan siap publish bila:

- [ ] tervalidasi terhadap `SCHEMA-LESSON.json` dengan `template_version = "1.0.0"`;
- [ ] mematuhi prinsip satu layar, satu ide, satu keputusan;
- [ ] seluruh tipe soal, hint, feedback, dan stepper memakai micro-copy Bahasa Indonesia;
- [ ] `answer_key` terisi, unik, dan disetujui guru reviewer;
- [ ] skor, mastery weight, dan jadwal ulang sesuai §8;
- [ ] karma mengikuti §9 dan tidak ada field XP lokal;
- [ ] lolos rubrik 15 poin dan checklist regresi di `CONTENT-REVIEW.md`;
- [ ] perubahan template (bila ada) sudah didokumentasikan lebih dulu di `TEMPLATE-CHANGELOG.md`.
