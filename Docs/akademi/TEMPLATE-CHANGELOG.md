# Template Changelog — Namlah Akademi

| Atribut | Nilai |
|---|---|
| Versi aktif | **1.0.0** |
| Status | **Disetujui — beku** |
| Tanggal penetapan | 2026-11-27 |
| Pemilik | Tim Kurikulum Namlah Akademi |
| Berlaku untuk | `TEMPLATE-KANONIK.md`, `SCHEMA-LESSON.json`, `CONTENT-REVIEW.md` |

> Versi 1.0.0 tidak pernah ditimpa. Perubahan apa pun menghasilkan nomor versi baru dan harus didokumentasikan di file ini **sebelum** kode, konfigurasi, atau konten produksi disentuh.

---

## 1. Daftar versi

| Versi | Tanggal | Status | Ringkasan perubahan | Perubahan field | Skema |
|---|---|---|---|---|---|
| **1.0.0** | 2026-11-27 | **Disetujui — beku** | Versi awal: prinsip satu layar satu ide satu keputusan, hierarki Course/Chapter/Challenge Set/Course Challenge, 6 tipe lesson, 8 tipe soal, feedback reason-first, hint ladder, stepper, confidence, retry deterministik, mastery + peluruhan, jadwal ulang, karma Odoo, authoring field, WCAG 2.2 AA, mobile 360 px. | Tidak ada (baseline) | `SCHEMA-LESSON.json`, `template_version = "1.0.0"` |

### Format baris baru

```
| x.y.z | YYYY-MM-DD | Draft / Review / Disetujui / Disetujui — beku | Ringkasan satu kalimat | Daftar field atau "Tidak ada" | Versi skema |
```

---

## 2. Aturan semantic versioning

| Jenis | Kapan dipakai | Contoh | Dampak ke konten lama |
|---|---|---|---|
| **Patch** (`1.0.0 → 1.0.1`) | Perbaikan teks, ejaan, contoh, atau deskripsi **tanpa mengubah field**, tipe data, enum, dan perilaku validasi. | Memperbaiki typo micro-copy; mengganti contoh angka; menambah clarifikasi tanpa aturan baru. | Nol. Semua konten lama tetap valid tanpa perubahan. |
| **Minor** (`1.0.0 → 1.1.0`) | Menambah **field opsional baru berprefiks `x-`** dengan default aman. | `x-visual_hint`, `x-audio_url`. | Konten lama tetap valid karena field tidak wajib. Validator lama boleh mengabaikan field baru. |
| **Major** (`1.0.0 → 2.0.0`) | Mengubah atau menghapus field; mengubah tipe data; menambah/menghapus nilai enum; mengubah field opsional menjadi wajib atau sebaliknya; mengubah rumus skor, mastery, ambang, atau aturan unlock yang memengaruhi konten lama. | Menghapus `unit`; mengubah `template_version`; mengubah ambang `0,70` menjadi `0,75`; mengganti `hints[][]` dari 3 menjadi 4 level. | Konten lama berisiko tidak valid. Wajib migrator + dual-read 30 hari (§3). |

Larangan:

- Dilarang memakai minor untuk field tanpa prefiks `x-`, sekadar "agar rapi".
- Dilarang memakai patch untuk mengubah camelCase,enum, atau batas angka.
- Dilarang menaikkan `template_version` konten lama secara otomatis tanpa migrator yang disetujui.
- Dilarang memakai label "beku" untuk versi yang masih memiliki perubahan menunggu review.

---

## 3. Backward compatibility

1. **Konten lama harus tetap tervalidasi.** Sebelum versi baru disetujui, seluruh korpus konten produksi dan staging dijalankan terhadap skema versi baru. Hasil harus 100% lolos. Satu kegagalan memblokir approval.
2. **Patch dan minor:** tidak boleh ada perubahan pada field, tipe, enum, atau aturan validasi. Validator versi baru harus menerima semua file yang lolos di versi sebelumnya tanpa modifikasi.
3. **Major:** wajib memiliki:
   - **Migrator** idempoten dan deterministik, dengan skrip transformasi, log per record, dan mode kering (`--dry-run`).
   - **Periode dual-read 30 hari** sejak tanggal rilis: reader versi lama dan versi baru aktif berdampingan, keluaran dibandingkan, dan setiap perbedaan dicatat.
   - **Laporan selisih nol** sebelum reader lama dinonaktifkan. Penonaktifan reader lama memerlukan tanda tangan guru reviewer dan admin Odoo.
4. Selama dual-read, konten yang gagal di reader baru otomatis jatuh ke reader lama dan diberi flag `needs_migration`. Flag tidak boleh terlihat sebagai error bagi siswa.
5. Rollback versi template mengikuti aturan `CONTENT-REVIEW.md`; riwayat versi tidak dihapus, melainkan ditandai `Ditarik` pada tabel versi.

---

## 4. Prosedur perubahan template

1. Tuliskan usulan satu paragraf: alasan, field yang terdampak, dan contoh konten sebelum/sesudah.
2. Tentukan kelas versi (patch/minor/major) menurut §2.
3. Perbarui dokumen **dalam urutan ini**, sebelum menyentuh kode:
   1. `TEMPLATE-KANONIK.md` — aturan dan micro-copy;
   2. `SCHEMA-LESSON.json` — field dan contoh;
   3. `CONTENT-REVIEW.md` — rubrik dan checklist bila kriteria berubah;
   4. `TEMPLATE-CHANGELOG.md` — baris versi baru dan catatan review.
4. Jalankan validasi skema terhadap korpus lama (§3.1) dan regresi 44/44 + 72/72.
5. Minta tanda tangan guru reviewer (pedagogik) dan admin Odoo (teknis/publish).
6. Baru setelah itu implementasi kode, kemudian publish bertahap.

---

## 5. Riwayat keputusan review

| Tanggal | Usulan | Pemilik | Keputusan | Dampak |
|---|---|---|---|---|
| 2026-11-20 | Satu angka gamification: memakai karma Odoo dan menghapus XP lokal dari UI dan skema | Tim Kurikulum | Disetujui | Semua chip memakai teks "karma"; tidak ada field `xp` di `SCHEMA-LESSON.json`; bridge mencatat `gamification.karma.tracking` |
| 2026-11-21 | Hint bertingkat tiga level dengan biaya 5 karma per level dan batas bawah nol | Guru Reviewer | Disetujui | `hints[][]` wajib tiga entri per soal; H1/H2 dilarang memuat jawaban akhir |
| 2026-11-22 | Retry deterministik memakai `hash(user, soal, attempt)` agar varian stabil saat reload dan offline | Tim Frontend | Disetujui | Seed SHA-256 delapan heksadesimal pertama; maksimal 3 attempt; `Idempotency-Key` mengikuti seed |
| 2026-11-23 | Mastery memakai `m = Σ(w·score)/Σw` dengan peluruhan `m·2^(−Δ/30)` dan ambang 0,55/0,70/0,80 | Tim Kurikulum | Disetujui | Lima nilai skor 1/0,7/0,5/0,3/0; jadwal H+1/H+3/H+7/H+14; mixed review 50/30/20 |
| 2026-11-24 | Delapan tipe soal dan feedback taxonomy reason-first (alasan sebelum angka) | Guru Reviewer | Disetujui | Enum `type` delapan nilai; `feedback_map` minimal berisi `correct`; distraktor wajib terdiagnosis |
| 2026-11-25 | WCAG 2.2 AA penuh dan dukungan mobile 360 px sebagai syarat publish | Tim Frontend | Disetujui | Alt text wajib, keyboard penuh, target 44×44 px, reduced motion, tanpa scroll horizontal di 360 px |
| 2026-11-26 | Alur review dengan SLA 2 hari, reviewer cadangan, dan tanda tangan guru reviewer plus admin Odoo | Admin Odoo | Disetujui | Publish hanya setelah dua tanda tangan; eskalasi reviewer cadangan pada hari ke-1 tanpa respons |
| 2026-11-27 | Pembekuan spesifikasi sebagai versi 1.0.0 dan larangan perubahan tanpa nomor versi baru | Tim Tata Kelola | **Disetujui — beku** | `template_version = "1.0.0"` menjadi konstanta; perubahan mengikuti §2 dan §3 |
| 2026-11-27 | Satuan `answer_key` daya dan energi memakai `W` dan `J`; `V·A` dan `V·A·s` hanya catatan kesetaraan dimensional | Guru Reviewer Fisika | Disetujui — klarifikasi, bukan perubahan template | Tidak ada field, enum, atau skema yang berubah; VAL-ID-007, PHY-03, dan TC-11/16/18 diselaraskan; mencegah konflik dengan daya nyata AC pada PHY-04 |
| 2026-11-27 | Gate CI karma hanya mencocokkan identifier field XP, bukan kemunculan kata dalam prosa | Admin Odoo | Disetujui — klarifikasi, bukan perubahan template | Langkah CI 7 memakai regex identifier; teks penjelas "XP lokal" tetap diperbolehkan dalam dokumentasi |

### Format catatan keputusan baru

```
| YYYY-MM-DD | Usulan satu kalimat | Nama peran pemilik | Disetujui / Ditolak / Tunda | Dampak ke field, skema, atau proses |
```
