# Agent Playbook — Produksi Konten Namlah Akademi

**Versi:** 1.0.0 · **Status:** mengikat untuk batch ini · **Rujukan:** `KURIKULUM-MULTI-COURSE.md`, `TEMPLATE-KANONIK.md` v1.0.0, `CONTENT-REVIEW.md`

Playbook ini mengatur lima agen penulis agar 5 course, 58 lesson, dan 4 soal kanonik diproduksi tanpa tumpang tindih kepemilikan maupun pergeseran angka.

---

## 1. Peran lima agen penulis

| Agen | Peran | Fokus utama | File yang dimiliki | Baca saja |
|---|---|---|---|---|
| **Agen 1** | Template & governance | Menetapkan struktur kanonik, checklist review, versi, dan escrow perubahan | `AGENT-PLAYBOOK.md`, `TEMPLATE-KANONIK.md`, `CONTENT-REVIEW.md`, `TEMPLATE-CHANGELOG.md`, `CHANGELOG.md`, `DATA-KANONIK-SOAL.md` | `RENCANA-AKADEMI-LOKAL.md`, semua file agen lain |
| **Agen 2** | Peta kurikulum | Menjaga DAG, home concept, cutaan gate, jalur siswa, dan matriks soal | `KURIKULUM-MULTI-COURSE.md` | Template, data kanonik, draf semua agen |
| **Agen 3** | Konten SCI + MTH | Menulis SCI-00 (10 lesson) dan MTH-01 (15 lesson) | `SCI-00-*.md`, `MTH-01-*.md` | Peta kurikulum, template, data kanonik |
| **Agen 4** | Konten PHY-01 + PHY-02 | Menulis PHY-01 (9 lesson) dan PHY-02 (12 lesson) | `PHY-01-*.md`, `PHY-02-*.md` | Peta kurikulum, hasil Agen 3, data kanonik |
| **Agen 5** | Konten PHY-03 + QA | Menulis PHY-03 (12 lesson); memverifikasi soal 17–20 dan seluruh angka kanonik | `PHY-03-*.md`, `QA-*.md` | Semua draf, peta kurikulum, data kanonik |

Aturan pembagian beban: Agen 3 dan Agen 4 boleh bekerja paralel setelah peta kurikulum dikunci. Agen 5 baru menulis PHY-03 setelah gate PHY-01/PHY-02 dinyatakan lulus oleh Agen 4, tetapi boleh menyiapkan checklist QA sejak awal.

---

## 2. Aturan kepemilikan file

1. **Satu file hanya satu pemilik.** Pemilik adalah satu-satunya agen yang boleh melakukan `write` atau `edit` pada file itu.
2. Agen lain hanya boleh membaca, mengomentari, atau mengirim permintaan perubahan kepada pemilik. Dilarang membuat salinan lokal dengan nama lain sebagai jalan pintas.
3. File bersama yang bersifat kanonik (`TEMPLATE-KANONIK.md`, `CONTENT-REVIEW.md`, `DATA-KANONIK-SOAL.md`) dimiliki Agen 1. Nilai soal 17–20 tidak boleh ditimpa oleh agen konten.
4. File peta (`KURIKULUM-MULTI-COURSE.md`) dimiliki Agen 2. Agen konten tidak boleh mengubah ID konsep, `home_concept`, atau cutaan gate secara langsung.
5. Jika sebuah lesson menyentuh dua course, file tetap berada di home course; course lain hanya membuat tautan `review_only = true` dengan `mastery_delta = 0`.
6. Setiap perubahan dicatat dalam ringkasan hasil dengan owner, file, dan versi. `CHANGELOG.md` hanya ditulis Agen 1.

### 2.1 Matriks kepemilikan ringkas

| Pola file | Pemilik |
|---|---|
| `AGENT-PLAYBOOK.md`, `TEMPLATE-KANONIK.md`, `CONTENT-REVIEW.md`, `TEMPLATE-CHANGELOG.md`, `CHANGELOG.md`, `DATA-KANONIK-SOAL.md` | Agen 1 |
| `KURIKULUM-MULTI-COURSE.md` | Agen 2 |
| `SCI-00-*.md`, `MTH-01-*.md` | Agen 3 |
| `PHY-01-*.md`, `PHY-02-*.md` | Agen 4 |
| `PHY-03-*.md`, `QA-*.md` | Agen 5 |

> Tanda `*` berarti seluruh file dengan awalan tersebut. File yang belum ada dalam batch ini tetap memiliki pemilik sesuai tabel; agen lain dilarang membuatnya atas nama pemilik.

---

## 3. Urutan handoff

```mermaid
flowchart LR
  H0[H0 Template beku] --> H1[H1 Peta disetujui]
  H1 --> H2A[H2A SCI + MTH]
  H1 --> H2B[H2B PHY-01 + PHY-02]
  H2A --> H3[H3 Cross-review]
  H2B --> H3
  H3 --> H4[H4 PHY-03 + QA angka]
  H4 --> H5[H5 Tanda tangan Agen 1]
```

| Handoff | Dari → Ke | Syarat masuk | Output |
|---|---|---|---|
| **H0** | Agen 1 → semua | `TEMPLATE-KANONIK.md` v1.0.0 dan `CONTENT-REVIEW.md` tersedia atau dibekukan Agen 1 | Kontrak field, checklist, dan daftar angka kanonik |
| **H1** | Agen 2 → Agen 3, 4, 5 | DAG, home concept, gate, dan matriks 4 soal lolos review Agen 1 | `KURIKULUM-MULTI-COURSE.md` final |
| **H2A** | Agen 3 → H3 | 25 lesson SCI-00/MTH-01 memakai ID dan template benar | Draf SCI-00 + MTH-01 |
| **H2B** | Agen 4 → H3 | 21 lesson PHY-01/PHY-02 memenuhi gate MTH-01 | Draf PHY-01 + PHY-02 |
| **H3** | Agen 3 + 4 → Agen 5 | Tidak ada konsep dengan dua pemilik; `home_concept` konsisten | Catatan cross-review, daftar isu terbuka |
| **H4** | Agen 5 → Agen 1 | PHY-03 selesai; soal 17–20 diverifikasi terhadap data kanonik | `PHY-03-*.md`, `QA-*.md` |
| **H5** | Agen 1 → publish | Semua DoD terpenuhi, versi dan `CHANGELOG.md` diperbarui | Batch siap diimpor ke Odoo 20 |

Aturan tambahan: handoff tidak dianggap selesai sampai ringkasan hasil diterima dan dibaca oleh penerima. Tidak ada agen yang boleh "melompat" handoff, misalnya Agen 5 menulis PHY-03 sebelum H3.

---

## 4. Format ringkasan hasil

Setiap agen wajib mengirim ringkasan dalam format berikut. Gunakan blok ini persis, isi semua kolom; tulis `tidak ada` bila tidak ada isu.

```markdown
RINGKASAN HASIL — Agen <1..5>
Batch: <tanggal / label batch>
Handoff: <H0|H1|H2A|H2B|H3|H4|H5>
File yang disentuh:
  - <path> <create|edit> v<versi>
Konsep ditambahkan/diubah: <K, C, M1..M5, E1..E2, B1..B3, I1..I4 atau tidak ada>
Lesson ditambahkan: <jumlah, contoh SCI-00-C1-L01>
Soal disentuh: <17|18|19|20 atau tidak ada>
Gate dicek: <hard/soft/gate soal yang diverifikasi>
Angka kanonik diverifikasi: <ya | tidak ada soal>
Pelanggaran home_concept: <tidak ada | daftar>
Isu terbuka: <tidak ada | TPL-n / QA-n>
Diteruskan ke: <Agen ... | H5>
```

Contoh isi ringkas untuk Agen 5: `Soal disentuh: 17,18,19,20`, `Angka kanonik diverifikasi: ya`, `Gate dicek: 17->I3, 18->I2+E1, 19->B2+M2, 20->I4+E2`.

---

## 5. Konvensi penamaan

| Objek | Pola | Contoh |
|---|---|---|
| Course | `<KODE>-<NAMA>` | `SCI-00`, `MTH-01`, `PHY-01`, `PHY-02`, `PHY-03` |
| Chapter | `<COURSE>-C<n>` | `SCI-00-C1`, `MTH-01-C4` |
| **Lesson** | `<COURSE>-C<n>-L<nn>` | **`SCI-00-C1-L01`** |
| **Soal tampilan** | `<COURSE>-Q<nn>` | **`PHY-03-Q18`** |
| **Record/kode soal** | `problem_<course lowercase>_q<nn>` | **`problem_phy_03_q18`** |
| Konsep | `K`, `C`, `M1`–`M5`, `E1`–`E2`, `B1`–`B3`, `I1`–`I4` | `M4` |
| Konsep lengkap | `<COURSE>.<KONSEP>` | `MTH-01.M4`, `PHY-02.B2` |
| File konten | `<COURSE>-C<n>-L<nn>.md` atau `<COURSE>-Q<nn>.md` | `PHY-03-Q18.md` |
| File QA | `QA-<topik>.md` | `QA-ANGKA-KANONIK.md` |

Aturan penulisan:

1. Huruf kapital untuk ID course dan konsep; huruf kecil untuk record key setelah `problem_`.
2. Dash `-` untuk ID yang dibaca manusia; underscore `_` untuk kode record. Tidak ada spasi di dalam ID.
3. Nomor lesson dua digit (`L01` ... `L15`), nomor soal dua digit (`Q17` ... `Q20`).
4. ID soal kanonik tetap `PHY-03-Q17` sampai `PHY-03-Q20` walaupun konsep prasyaratnya berasal dari course lain.
5. Dilarang CJK, aksara full-width, atau tanda baca campuran di dalam ID maupun file name.
6. Slug Odoo mengikuti ID lesson/soal yang sama supaya tautan `slide.slide` dan `akademi.problem` tidak berganda.

Pemetaan cepat soal kanonik:

| Soal | ID tampilan | Kode record | Gate |
|---|---|---|---|
| 17 | `PHY-03-Q17` | `problem_phy_03_q17` | `I3` |
| 18 | `PHY-03-Q18` | `problem_phy_03_q18` | `I2` + `E1` |
| 19 | `PHY-03-Q19` | `problem_phy_03_q19` | `B2` + `M2` |
| 20 | `PHY-03-Q20` | `problem_phy_03_q20` | `I4` + `E2` |

---

## 6. Definition of done

### 6.1 Per lesson

- [ ] Memakai ID `<COURSE>-C<n>-L<nn>` dan struktur `TEMPLATE-KANONIK.md` v1.0.0.
- [ ] Memiliki tepat satu `home_concept`; bila hanya mengulang konsep course lain, ditandai `review_only = true` dan `mastery_delta = 0`.
- [ ] Aktivitas aktif maks 90 detik konten pasif sebelum prompt keputusan siswa; umpan balik disertai alasan.
- [ ] Kuis/hint tidak membocorkan `answer_key_json` ke browser; kunci hanya untuk `akademi.group_teacher`.
- [ ] Angka, satuan, dan arah sesuai data kanonik; konversi dituliskan eksplisit, misalnya `25 cm = 0,25 m` dan `10 cm = 0,10 m`.
- [ ] Bahasa Indonesia, bebas CJK, istilah konsisten: GGL, fluks, induksi, karma.
- [ ] Lolos checklist `CONTENT-REVIEW.md` dan dicatat dalam ringkasan hasil.

### 6.2 Per course

- [ ] Jumlah chapter/lesson/waktu sesuai plafon: SCI-00 4/10/70′, MTH-01 5/15/150′, PHY-01 3/9/80′, PHY-02 4/12/120′, PHY-03 4/12/140′.
- [ ] Semua prasyarat dan gate mengacu ke peta kurikulum, bukan ke kebiasaan lokal penulis.
- [ ] Diagnostic 12 item dan aturan bypass ≥ 85%, provisional H+1, remedial 1–2 lesson hadir bila relevan.
- [ ] Tidak ada lesson yang mengklaim konsep home course lain sebagai miliknya.
- [ ] Metadata Odoo memakai `slide.channel.tag.group` untuk tag dan `is_category = True` untuk section chapter.

### 6.3 Per batch

- [ ] 58 lesson hadir dan tidak ada ID duplikat.
- [ ] Soal 17–20 terverifikasi: 50,3 mV; 2,0 V / 0,40 A / CCW Q→P; 0,50 A ke bawah dengan `F/L = 4e-7 N/m`; 550 V / 0,80 A.
- [ ] Empat gate soal terpasang: `17→I3`, `18→I2+E1`, `19→B2+M2`, `20→I4+E2`.
- [ ] Handoff H0–H5 lengkap dengan ringkasan hasil dari tiap agen.
- [ ] Hanya file sesuai daftar batch yang berubah; `TEMPLATE-CHANGELOG.md` dan `CHANGELOG.md` diperbarui Agen 1 bila diperlukan.

---

## 7. Eskalasi bila ada perubahan template

1. **Dilarang mengubah template sendiri.** Agen 3, 4, dan 5 tidak boleh menyunting `TEMPLATE-KANONIK.md`, `CONTENT-REVIEW.md`, atau `DATA-KANONIK-SOAL.md`, termasuk membuat "salinan proyek" atau field tambahan diam-diam.
2. Agen yang menemukan kebutuhan perubahan membuka isu `TPL-<nomor>` kepada Agen 1 dengan isi: field yang diusulkan, alasan, contoh lesson/soal terdampak, dan apakah perubahan bersifat breaking.
3. Agen 1 menilai dampak ke seluruh course. Bila breaking (menyentuh ID konsep, `home_concept`, cutaan gate, struktur angka kanonik, atau kunci jawaban), batch **dibekukan** sampai keputusan tertulis.
4. Jika disetujui, Agen 1 menaikkan versi template, memperbarui `TEMPLATE-CHANGELOG.md` (dan `CHANGELOG.md` untuk rilis), lalu memberi tahu Agen 2 untuk merevisi peta. Agen 2 meneruskan perubahan ke Agen 3/4/5 melalui handoff baru.
5. Semua file yang terdampak wajib melewati `CONTENT-REVIEW.md` ulang dan QA angka ulang oleh Agen 5. Ringkasan hasil berikutnya mencantumkan `Isu terbuka: TPL-<nomor> resolved`.
6. Jika ditolak, Agen 1 menuliskan alasan pada isu `TPL-<nomor>`; penulis konten harus menyesuaikan draf tanpa mengubah template.
7. Konflik kepemilikan atau cutaan gate diselesaikan Agen 1 bersama Agen 2; keputusan mereka mengikat dan menggantikan kesepakatan lokal antarpenulis.

---

## 8. Daftar file yang dihasilkan dalam batch ini

| File | Pemilik | Status |
|---|---|---|
| `/home/mintbag/Desktop/NUAMLAH/namlah-work/Docs/akademi/KURIKULUM-MULTI-COURSE.md` (**riwayat; mirror sudah dihapus**) | Agen 2 - peta kurikulum | Dibuat pada batch ini |
| `/home/mintbag/Desktop/NUAMLAH/namlah-work/Docs/akademi/AGENT-PLAYBOOK.md` (**riwayat; mirror sudah dihapus**) | Agen 1 - template & governance | Dibuat pada batch ini |

> **Riwayat:** kedua path di atas merujuk mirror lama `namlah-work/` yang sudah
> dihapus dari repo pada 28 Nov 2026 (commit `24f3c7a`). Lokasi aktif di root:
> `Docs/akademi/KURIKULUM-MULTI-COURSE.md` dan `Docs/akademi/AGENT-PLAYBOOK.md`.
> Lihat catatan di [`../README.md`](../README.md).

Dokumen `TEMPLATE-KANONIK.md` v1.0.0 dan `CONTENT-REVIEW.md` menjadi rujukan wajib sesuai bagian 7, tetapi **tidak dibuat dan tidak diubah** dalam batch ini. Tidak ada file lain yang disentuh.
