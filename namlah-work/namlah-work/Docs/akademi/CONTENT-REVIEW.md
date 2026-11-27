# Content Review — Namlah Akademi

| Atribut | Nilai |
|---|---|
| Versi dokumen | Mengikuti template **1.0.0** (beku) |
| Status | Berlaku sejak 2026-11-27 |
| Pemilik | Tim Kurikulum Namlah Akademi |
| Prinsip utama | **Dokumentasi dulu, kode kemudian.** |

> File ini mengatur siapa yang boleh menyetujui konten, bagaimana review dijalankan, dan apa yang harus dirollback bila ada masalah. Setiap perubahan template wajib dicatat di `TEMPLATE-CHANGELOG.md` dan disinkronkan ke `TEMPLATE-KANONIK.md` serta `SCHEMA-LESSON.json` **sebelum** kode disentuh.

---

## 1. Alur review

```
draft → self-check → peer review → guru reviewer approve → publish → versi baru untuk revisi
```

| Tahap | Pelaku | Input | Output | SLA | Bukti |
|---|---|---|---|---|---|
| 1. `draft` | Penulis konten | LO dan peta Chapter | File lesson sesuai `SCHEMA-LESSON.json`, `template_version = "1.0.0"` | — | File JSON/Markdown di branch kerja |
| 2. `self-check` | Penulis konten | Draft | Rubrik 15 poin terisi, validator skema lolos | 2 hari kerja | Checklist self-check bertanda tangan |
| 3. `peer review` | Rekan penulis / reviewer sebaya | Self-check | Catatan perbaikan, checksum unik terverifikasi | 2 hari kerja | Komentar review tertutup sebelum approve |
| 4. `guru reviewer approve` | Guru reviewer | Peer review | Tanda tangan pedagogik untuk akurasi fisika, satuan, dan kunci jawaban | 2 hari kerja | Tanda tangan guru reviewer |
| 5. `publish` | Admin Odoo + guru reviewer | Approve lengkap | Import Odoo 20, regresi hijau, konten tampil di akademi.lokal.or.id | 2 hari kerja | Tanda tangan admin Odoo dan log publish |
| 6. `versi baru untuk revisi` | Penulis konten | Permintaan revisi | Versi baru (patch/minor/major), bukan edit silang pada versi lama | Sesuai prioritas | Baris baru di `TEMPLATE-CHANGELOG.md` |

Aturan alur:

- Publish **hanya** terjadi bila tanda tangan guru reviewer **dan** admin Odoo keduanya ada. Salah satu saja tidak cukup.
- Reviewer tidak boleh menyetujui karyanya sendiri. Konflik kepentingan wajib dilaporkan dan dialihkan ke reviewer cadangan.
- Revisi setelah publish tidak boleh menimpa konten yang sudah tayang. Buat versi baru, jalankan alur dari awal, dan arsipkan versi lama.
- Status `draft` dan `self-check` tidak boleh ditandai selesai sebelum validator skema lolos.

---

## 2. Siapa yang boleh approve

| Domain | Approver wajib | Boleh approve | Tidak boleh approve |
|---|---|---|---|
| Pedagogik dan akurasi fisika | **Guru reviewer** | Guru reviewer yang ditugaskan, reviewer cadangan | Penulis konten itu sendiri |
| Teknis, import, CORS, dan publish | **Admin Odoo** | Admin Odoo yang ditugaskan, admin Odoo cadangan | Guru reviewer tanpa akses sistem |
| Perubahan template (kanon, skema, rubrik) | **Guru reviewer + admin Odoo** | Keduanya bersama-sama | Satu peran saja |
| Perubahan patch teks tanpa field | Guru reviewer | Guru reviewer atau admin Odoo dengan catatan review | Penulis tanpa review |

Tanda tangan minimal memuat: tanggal, versi template, id lesson atau id perubahan, nama peran, dan keputusan `Disetujui` / `Ditolak`.

---

## 3. SLA dan reviewer cadangan

- **SLA maksimal 2 hari kerja** untuk setiap tahap review (`self-check`, `peer review`, `approve`, `publish`). Dihitung sejak artefak diterima, bukan sejak dibuat.
- **Eskalasi pada hari ke-1** bila belum ada respons: penulis menandai permintaan ke reviewer cadangan dan mencatatnya di catatan review.
- **Reviewer cadangan aktif otomatis** bila:
  1. reviewer utama tidak merespons dalam 1 hari kerja;
  2. reviewer utama berhalang atau sedang cuti;
  3. ada konflik kepentingan;
  4. konten menyangkut domain yang tidak dikuasai reviewer utama.

| Bidang | Reviewer utama | Reviewer cadangan |
|---|---|---|
| Fisika dan kunci jawaban | Guru Reviewer Fisika | Guru Reviewer Fisika cadangan |
| Aksesibilitas dan UI mobile | Reviewer UI/Aksesibilitas | Tim Frontend penanggung jawab komponen |
| API, bridge, dan regresi | Admin Odoo | Admin Odoo cadangan |

Lewat SLA bukan berarti otomatis disetujui. Status tetap `Menunggu` dan tercatat sebagai temuan proses pada laporan mingguan.

---

## 4. Rubrik 15 poin

Setiap poin wajib berstatus **Lolos** atau **Gagal**. Tidak ada nilai tengah. Poin **5, 6, 7, dan 15** adalah blocker: bila gagal, review dihentikan sampai diperbaiki.

| No | Kriteria | Lolos jika |
|---|---|---|
| 1 | Keselarasan tujuan | 1–3 `objectives` terukur, berawalan `LO`, dan sesuai Chapter |
| 2 | Prinsip inti | Setiap layar memuat satu ide dan meminta satu keputusan; tidak ada hitungan bersama prediksi |
| 3 | Hierarki dan prasyarat | Urutan Course → Chapter → Challenge Set → Course Challenge benar; `prerequisites` tersedia sebelum dipakai |
| 4 | Tipe lesson dan blok | `lesson_type` tepat dan urutan blok sesuai `TEMPLATE-KANONIK.md` bagian 3 |
| 5 | Akurasi fisika (blocker) | Konsep, tanda, arah, dan rumus diverifikasi ulang oleh guru reviewer |
| 6 | Satuan dan dimensi (blocker) | Satuan SI kanonik, konversi benar, `unit_check` ada, desimal UI memakai koma |
| 7 | Kunci jawaban (blocker) | `answer_key` unik, lengkap per soal, ada `rationale`, checksum `prompt + answer` tidak tabrakan |
| 8 | Distraktor terdiagnosis | Setiap distraktor memetakan satu `feedback_key`, bukan pilihan asal |
| 9 | Tipe soal dan komposisi | Delapan tipe sesuai enum; Challenge Set 5–8 soal dengan minimal 3 tipe; Course Challenge 10–12 soal |
| 10 | Feedback reason-first | Alasan muncul sebelum angka; `feedback_map` memuat `correct` dan taxonomy yang dipakai |
| 11 | Hint ladder | Tepat tiga level; H1/H2 tanpa jawaban akhir; biaya `−5` karma per level |
| 12 | Stepper dan confidence | 3–5 langkah berakhir dengan cek cepat; slider 1–5 tidak mengubah skor |
| 13 | Retry dan karma | Seed `hash(user, soal, attempt)`, maks 3 attempt, karma memakai angka Odoo, tidak ada XP lokal |
| 14 | Mastery dan jadwal | Bobot normalisasi 1,0; skor 1/0,7/0,5/0,3/0; `m_eff = m·2^(−Δ/30)`; ambang 0,55/0,70/0,80; H+1/H+3/H+7/H+14; 50/30/20 |
| 15 | Aksesibilitas dan mobile (blocker) | WCAG 2.2 AA: alt text, keyboard penuh, `aria-live`, kontras 4,5:1, target 44×44 px, reduced motion, rapi di 360 px |

Hasil rubrik dicatat dengan format: `id lesson | versi | tanggal | 15/15 Lolos | nama peran reviewer`.

---

## 5. Checklist regresi sebelum publish

| Pemeriksaan | Perintah / cara | Hasil wajib |
|---|---|---|
| API inti | `node scripts/verify_namlah_api.cjs` | **44/44** lolos |
| Wave 1–3 | `node scripts/verify_namlah_portal.cjs` dan rangkaian Wave | **72/72** lolos, 0 gagal |
| Deny-by-default | `python scripts/check_deny_by_default.py` | Hijau; kunci jawaban hanya teacher/admin; record rule `partner_id = user.partner_id` |
| Inventaris route | `scripts/api_route_inventory.json` | Route akademi terdaftar; tidak ada route baru tanpa inventaris |
| CORS dua origin | Uji OPTIONS dan POST dari `belajar.lokal.or.id` **dan** `akademi.lokal.or.id` | Keduanya diizinkan pada `namlah.security.allowed_origins` **dan** CORS `@namlah_route` |
| Payload bridge lama | Kirim ulang event `lesson`, `song`, `badge` | Respons `{ok, karmaAwarded, badgesGranted, totalKarma}` identik; tidak ada karma dobel |
| Idempotensi | Kirim `kind:id` yang sama 2× dan 3× | Satu baris `gamification.karma.tracking`, badge sekali per id |
| Validasi skema | Validator draft 2020-12 terhadap seluruh korpus | 100% lolos dengan `template_version = "1.0.0"` |
| Performa mobile 360 px | Lighthouse / pengukuran lapangan | LCP <2,5 s, CLS <0,1, INP <200 ms, JS awal ≤180 KB gzip |
| Backup pra-publish | Backup DB `nml`, ICP `namlah.semut.synced.*`, dan `namlah.semut_academy.token_secret` | File backup tersedia dan dapat dipulihkan |

---

## 6. Aturan rollback

### 6.1 Pemicu rollback

Rollback wajib dilakukan bila salah satu terjadi setelah publish:

- karma dobel, hilang, atau angka XP lokal muncul di UI;
- POST dari origin akademi kembali `403` karena allowlist/CORS terlewat;
- regresi turun dari 44/44 atau 72/72;
- kunci jawaban terbaca oleh group student;
- skema baru membuat konten lama gagal validasi;
- salah akurasi fisika/satuan yang sudah sampai ke siswa.

### 6.2 Langkah rollback

1. **Hentikan publish** dan tandai fitur/lesson terdampak sebagai `Ditarik`. Jangan hapus riwayatnya.
2. **Amankan bukti:** salin log attempt, log karma, dan versi konten yang bermasalah untuk post-mortem.
3. **Pulihkan konfigurasi:** restore DB `nml`, ICP `namlah.semut.synced.*`, dan `namlah.semut_academy.token_secret` dari backup pra-publish. Tidak ada rotasi secret saat rollback darurat.
4. **Kembalikan kode/konten** ke versi terakhir yang hijau. Bila perubahan bersifat major, aktifkan kembali reader lama sesuai periode dual-read 30 hari.
5. **Jalankan ulang regresi** 44/44, 72/72, deny-by-default, dan CORS dua origin sebelum status `Ditarik` ditutup.
6. **Notifikasi** penulis, guru reviewer, dan admin Odoo dalam satu pesan ringkas: apa yang ditarik, siapa terdampak, kapan dipulihkan.
7. **Perbaikan masuk versi baru.** Revisi mengikuti alur `draft → ... → versi baru untuk revisi`, bukan edit langsung pada versi yang ditarik.

### 6.3 Batasan

- Rollback tidak menghapus attempt siswa; `akademi.attempt` tetap menjadi riwayat dan dinilai ulang oleh migrator yang disetujui.
- Rollback tidak menurunkan versi template secara diam-diam. Perubahan versi tetap dicatat di `TEMPLATE-CHANGELOG.md`.
- Bila sudah ada dual-read aktif, reader lama hanya dinonaktifkan setelah laporan selisih nol dan tanda tangan bersama.

---

## 7. Kewajiban dokumentasi setiap perubahan template

Urutan ini bersifat memaksa:

1. Usulan perubahan ditulis dengan alasan, field terdampak, dan contoh sebelum/sesudah.
2. `TEMPLATE-CHANGELOG.md` mendapat baris versi baru dan catatan keputusan review.
3. `TEMPLATE-KANONIK.md` diperbarui bila aturan, micro-copy, atau ambang berubah.
4. `SCHEMA-LESSON.json` diperbarui bila field, tipe, enum, atau contoh berubah; `template_version` mengikuti nomor versi baru sesuai aturan changelog.
5. `CONTENT-REVIEW.md` diperbarui bila rubrik atau checklist regresi berubah.
6. Validasi korpus lama dan regresi dijalankan; hasilnya dilampirkan ke catatan review.
7. Tanda tangan guru reviewer dan admin Odoo diperoleh.
8. **Baru setelah delapan langkah di atas selesai, kode boleh disentuh.**

Pelanggaran urutan ini membatalkan approve dan memaksa perubahan kembali ke status `draft`.

---

## 8. Template catatan review

```
| Id | : |  |
| Versi template | : | 1.0.0 |
| Tanggal review | : |  |
| Penulis | : |  |
| Peer reviewer | : |  |
| Guru reviewer | : |  |
| Admin Odoo | : |  |
| Rubrik | : | 15/15 Lolos / catatan temuan |
| Regresi | : | 44/44, 72/72, deny-by-default, CORS dua origin |
| Keputusan | : | Disetujui / Ditolak / Tunda |
| Tindak lanjut | : |  |
```
