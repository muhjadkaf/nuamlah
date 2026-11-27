# VALIDASI-QA — Namlah Akademi

> **Status:** aturan validasi & test case siap dipakai CI · disusun 27 Nov 2026
> **Berlaku untuk:** `TEMPLATE-KANONIK.md` v1.0.0 (frozen) dan seluruh course aktif
> **Cakupan:** 5 course · 58 lesson · authoring lintas course · bridge · gamification · konten fisika
> **Dokumen terkait:** [`README.md`](README.md) · [`RENCANA-AKADEMI-LOKAL.md`](RENCANA-AKADEMI-LOKAL.md) §4–5 · [`kurikulum/PHY-03-induksi.md`](kurikulum/PHY-03-induksi.md)
> **Satu angka gamification:** karma Odoo. Field bernama `xp`, `xp_local`, atau kalkulasi karma di frontend dilarang.

---

## 1. Aturan validasi authoring multi-course

### 1.1 Registri dan status

Registri kanonik dikelola oleh `akademi_core` (Odoo tetap source of truth). Satu course = satu `slide.channel`; satu lesson = satu `slide.slide`; soal interaktif = `akademi.problem`; jawaban = `akademi.attempt` (append-only); prasyarat = `akademi.prerequisite`.

| Course | Prefix ID | Status minimum untuk publish |
| --- | --- | --- |
| Kaidah berpikir sains | `SCI-00-` | `active` |
| Matematika untuk sains | `MTH-01-` | `active` |
| Listrik & rangkaian DC | `PHY-01-` | `active` |
| Medan magnet & gaya | `PHY-02-` | `active` |
| Induksi elektromagnetik | `PHY-03-` | `active` |

Status yang dikenal: `active`, `draft`, `arsip`, `deprecated`. Hanya `active` yang boleh menjadi prasyarat dan boleh dipublish. Status `arsip` tidak menghapus attempt lama, tetapi menutup enrolment baru.

### 1.2 Tabel aturan wajib

| Kode | Aturan | Contoh lolos | Contoh ditolak | Error CI |
| --- | --- | --- | --- | --- |
| VAL-ID-001 | ID lesson unik secara global lintas 5 course dan cocok dengan regex. Regex umum: `^[A-Z]{2,4}-\d{2}-C[1-5]-L(0[1-9]|1[0-5])$`. Regex khusus PHY-03: `^PHY-03-C[1-4]-L(0[1-9]|1[0-2])$` | `PHY-03-C3-L07` | `PHY-03-C3-L13`, `phy-03-c3-l07`, ID yang sama dipakai `MTH-01` | `E_ID` |
| VAL-ID-002 | Referensi prasyarat sah: lesson ID aktif **atau** concept key `^[A-Z]{2,4}-\d{2}::[A-Z0-9-]+$` yang terdaftar aktif | `[HP] PHY-03-C1-L01`, `[HP] PHY-02::FLUKS` | `[HP] PHY-02::FLUKS` berstatus `draft`, `PHY-09::X`, prasyarat tanpa penanda `[HP]` saat dipersyaratkan | `E_PREREQ` |
| VAL-ID-003 | Graf prasyarat bebas `self-edge` dan bebas cycle. Deteksi memakai DFS + pencatatan path | `L01 → L02 → L03` | `L01 → L01`; `L01 → L02 → L01` | `E_DAG` |
| VAL-ID-004 | `tag_group` persis `Kurikulum Namlah`; tag memakai slug `^[a-z0-9]+(?:-[a-z0-9]+)*$` | `tag_group: Kurikulum Namlah`, tag `ggl-gerak` | `Kurikulum Namlah ` (spasi), `TagGroup`, `ggl_gerak` | `E_TAG` |
| VAL-ID-005 | Durasi bilangan bulat `5 ≤ duration_min ≤ 10` | `5`, `10` | `4`, `11`, `8.5`, `"8 menit"` | `E_DURATION` |
| VAL-ID-006 | Setiap diagram/SVG punya `alt_text` minimal 10 karakter setelah trim dan `role="img"` + `<title>/<desc>` | `Panah medan induksi keluar bidang dilawan oleh fluks masuk yang bertambah` | `Gambar`, `alt=""`, 9 karakter | `E_ALT` |
| VAL-ID-007 | Unit `answer_key` memakai satuan SI bernama kanonik: `V, T, Wb, A, Ω, H, m, s, N/m, W, J`. Kesetaraan dimensional `V·A = W`, `A²·Ω = W`, `V·A·s = J` **hanya** untuk pembahasan, bukan `answer_key.unit`. Awalan metrik (`mV`, `mA`, `cm`, `cm²`) wajib dikonversi sebelum masuk `answer_key`; boleh jadi alias tampilan | `5,03×10⁻² V` dengan alias `50,3 mV`; `0,80 W` dengan catatan `= 0,80 V·A`; `4×10⁻⁷ N/m` | `50,3 mV` sebagai unit kunci; `4×10⁻⁷ N` untuk soal 19; `V·A`, `V·A·s`, `A²·Ω`, `N`, `kΩ` sebagai unit kunci | `E_UNIT` |
| VAL-ID-008 | Toleransi numerik `0,5% ≤ tolerance_pct ≤ 5%` inklusif. Opsi pilihan memakai `null` | `0,5`, `5`, `null` untuk choice | `0,2`, `5,1`, `-1` | `E_TOL` |
| VAL-ID-009 | Tepat satu kunci per soal. Choice: tepat satu opsi benar. Numeric: tepat satu tupel `(value, unit, direction|null)`. Composite: tepat satu tupel gabungan, bukan beberapa kunci | Q18 = satu tupel `(2,0 V; 0,40 A; Q→P CCW)` | 0 kunci, 2 opsi benar, dua arah diterima | `E_KEY_COUNT` |
| VAL-ID-010 | `answer_key_json` server-only: hanya `akademi.group_teacher` / `base.group_system`. `GET /lessons/{id}` dan telemetry tidak mengandung kunci | Response lesson tanpa field kunci | Kunci tampil di payload browser, log, atau `forum.post` | `E_KEY_LEAK` |
| VAL-ID-011 | Checksum `prompt + answer_key` unik lintas course; variasi harus punya `variant_seed` berbeda | Dua varian soal 17 dengan seed berbeda | Prompt+answer identik di PHY-03 dan MTH-01 | `E_CHECKSUM` |
| VAL-ID-012 | Import memakai `external_id` sebagai kunci idempoten; impor ulang tidak membuat duplikat | Impor ulang lesson → 0 baris baru | Impor ulang → 2 `slide.slide` dengan slug sama | `E_IMPORT` |
| VAL-ID-013 | Total `mastery_weight` per course = `100`; tiap lesson > 0 | PHY-03 berjumlah 100 | Berjumlah 99 atau ada bobot 0 | `E_WEIGHT` |
| VAL-ID-014 | Reward hanya karma Odoo via `semut_academy_bridge`; besaran mengikuti kontrak plan (`+20`, `+10`, `+5`, `−5`, `+10`, `+5`) | Event `quiz_answered` → karma tracking | Field `xp`, `xp_local`, `score_local` di klien | `E_KARMA` |
| VAL-ID-015 | Cross-course gate: prasyarat lintas course hanya sah bila flag `namlah.akademi.cross_course_prereq_enabled = true` **dan** course tujuan `active`. Flag mati menolak publish, bukan mengabaikan prasyarat | `PHY-02::FLUKS` aktif + flag on → lolos | Flag off namun lesson punya prasyarat PHY-02 → publish ditolak | `E_CROSS_GATE` |
| VAL-ID-016 | Diagnostic bypass hanya untuk penempatan siswa. Tidak boleh melewati `[HP]` untuk publish, mastery final, atau sertifikat; setiap bypass tercatat sebagai event | Siswa tanpa PHY-02 mengerjakan diagnostic, skor ≥80% → unlock latihan, attempt tercatat | Diagnostic menandai prasyarat sebagai `active` atau memberi karma lesson penuh | `E_BYPASS` |

### 1.3 Aturan satuan khusus PHY-03

1. **Soal 17:** kunci ditulis `5,03×10⁻² V`; `50,3 mV` hanya alias tampilan. `2,513×10⁻³ H` adalah induktansi, bukan ggl; distraktor `2,51 mV` harus didiagnosis sebagai salah baca satuan.
2. **Soal 18:** kunci composite `2,0 V; 0,40 A; Q→P (CCW)`. Audit `BIlv = I²R` ditulis `0,80 W`; kesetaraan `0,80 V·A` hanya di pembahasan.
3. **Soal 19:** teks soal tetap menulis `N`, lalu banner diplomatis menjelaskan bahwa besaran adalah gaya per satuan panjang. Kunci memakai `N/m`. Penulisan `N` sebagai unit kunci ditolak, tetapi penyuntingan diam-diam terhadap teks soal juga ditolak (harus ada banner + thread forum).
4. **Soal 20:** kunci `550 V; 0,80 A`; daya `440 W` (catatan pembahasan: `440 V·A`). `V·A` tidak dipakai sebagai `answer_key.unit`.
5. **Parameter ilustratif di simulasi/Course Challenge** wajib berlabel `ilustratif` dan tidak boleh menimpa tupel kanonik. Tombol **Kembalikan data kanonik** wajib ada.

### 1.4 Aturan karma & idempotensi

- `Idempotency-Key` UUID v4; `akademi.attempt.attempt_uuid` UNIQUE; `event_id` UNIQUE.
- Duplikat mengembalikan respons lama, bukan error; hanya attempt pertama yang memberi karma.
- Badge diberikan sekali per id (`gamification.badge_user` unik per `badge_id`, `partner_id`).
- Koreksi kesalahan bersifat append-only: event `karma_correction` baru, bukan penghapusan baris `karma.tracking`.

---

## 2. Contoh perintah CI

Perintah di bawah bersifat kanonik sebagai **bentuk gate**; nama file script dapat disesuaikan dengan repository, tetapi setiap flag wajib tetap ada.

```bash
#!/usr/bin/env bash
set -euo pipefail

# 1. Skema, ID, tag, durasi, bobot, checksum, dan kunci
node scripts/validate_kurikulum.mjs \
  --root Docs/akademi \
  --template-version 1.0.0 \
  --strict \
  --fail-on E_ID,E_PREREQ,E_TAG,E_DURATION,E_ALT,E_UNIT,E_TOL,E_KEY_COUNT,E_CHECKSUM,E_WEIGHT

# 2. DAG prasyarat: self-edge, cycle, status arsip/draft, cross-course gate
node scripts/validate_prereq_dag.mjs \
  --root Docs/akademi \
  --cross-course-flag namlah.akademi.cross_course_prereq_enabled \
  --fail-on cycle,self-edge,arsip,draft,flag-off

# 3. Kunci jawaban tidak boleh bocor ke klien
node scripts/check_answer_key_visibility.mjs \
  --assert-server-only \
  --endpoint GET /api/akademi/v1/lessons/{id} \
  --deny-groups base.group_portal,akademi.group_student

# 4. Whitelist satuan PHY-03: W dan J adalah kunci kanonik, bukan V·A/V·A·s
node scripts/check_units.mjs \
  --base V,T,Wb,A,Ω,H,m,s,N/m,W,J \
  --equivalence V·A=W,A²·Ω=W,V·A·s=J \
  --canonical-case 17=5.03e-2V \
  --canonical-case 18=2.0V,0.40A,Q-to-P \
  --canonical-case 19=0.50A-down,N/m \
  --canonical-case 20=550V,0.80A

# 5. Guard deny-by-default & inventory route
python3 scripts/check_deny_by_default.py --enforce --check-inventory

# 6. Regresi Odoo / bridge
node verify_namlah_api.cjs
node verify_namlah_portal.cjs
npm run test:wave -- --pattern 'wave-{1,2,3}' --max-failures 0

# 7. Pastikan tidak ada FIELD XP lokal di korpus konten (dokumen aturan dikecualikan)
#    Cakupan: kurikulum/ dan content/ authoring. Prosa "XP lokal" di dokumen aturan boleh.
if grep -RInE '\b(xp_local|local_xp|xpLocal|localXp|score_local|akademi\.xp)\b|^[[:space:]]*["'"'"']?xp["'"'"']?[[:space:]]*:' \
     Docs/akademi/kurikulum content 2>/dev/null; then
  echo "E_KARMA: ditemukan field XP lokal di konten" >&2
  exit 1
fi
if grep -RInP '[\x{4E00}-\x{9FFF}\x{3000}-\x{303F}\x{FF00}-\x{FFEF}]' Docs/akademi; then
  echo "E_ENCODING: ditemukan karakter CJK" >&2
  exit 1
fi
```

Pemeriksaan cepat dengan `jq` untuk ringkasan bobot:

```bash
jq -e '[.lessons[].mastery_weight] | add == 100' \
  Docs/akademi/kurikulum/PHY-03-induksi.json
jq -e '[.lessons[] | select(.tag_group != "Kurikulum Namlah")] | length == 0' \
  Docs/akademi/kurikulum/PHY-03-induksi.json
```

> `PHY-03-induksi.json` di atas adalah hasil normalisasi authoring dari markdown oleh pipeline; file markdown tetap sumber narasi reviewer.

---

## 3. Test case (20 kasus)

| ID | Skenario | Expected result | Gate |
| --- | --- | --- | --- |
| TC-01 | ID `PHY-03-C3-L07` didaftarkan ulang sebagai `MTH-01-C3-L07`; juga coba `PHY-03-C3-L13` | Keduanya ditolak: `E_ID`. ID unik global dan regex PHY-03 terpenuhi | authoring |
| TC-02 | Cross-course gate: `PHY-02::FLUKS` aktif + flag on; lalu flag dimatikan; lalu concept key diubah ke `draft` | Kasus pertama lolos. Flag off → `E_CROSS_GATE` pada publish. `draft` → `E_PREREQ`. Tidak ada prasyarat yang dibuang senyap | authoring + Odoo |
| TC-03 | Diagnostic bypass: siswa tanpa `PHY-02::FLUKS` mengerjakan diagnostic, skor 85% | Siswa unlock latihan; `[HP]` tetap tidak ditandai aktif; attempt tercatat; karma sesuai kontrak; event bypass ada. Publish/mastery tidak terpengaruh | placement |
| TC-04 | Idempotensi bridge: event `quiz_answered` UID sama dikirim 2× lalu 3× dengan `totalKarma` berbeda | `karmaAwarded` hanya pada pengiriman pertama; tepat 1 baris `gamification.karma.tracking`; duplikat masuk `history`; `totalKarma` respons = nilai final, bukan stale | bridge |
| TC-05 | Badge dobel: `badge_bronze` id sama dikirim dua kali untuk partner sama | Tepat 1 baris `gamification.badge_user`; pengiriman kedua no-op; `badgesGranted` tidak bertambah | gamification |
| TC-06 | Cycle & self-edge: `L01 → L01` dan `L01 → L02 → L01` | Keduanya ditolak `E_DAG`; pesan menyertakan path cycle; tidak ada lesson yang publish | authoring |
| TC-07 | Arsip prerequisite: `PHY-02::MEDAN-KAWAT` diubah ke `arsip` saat PHY-03 sudah publish | Publish revisi PHY-03 diblokir `E_PREREQ`; lesson lama tetap bisa dibuka; enrolment baru menampilkan banner prasyarat tidak aktif | lifecycle |
| TC-08 | `tag_group` ditulis `Kurikulum Namlah ` (spasi trailing) dan `Namlah Curriculum` | Keduanya ditolak `E_TAG`; versi persis `Kurikulum Namlah` diterima | authoring |
| TC-09 | Durasi lesson `4′`, `11′`, `8.5`, lalu `5′` dan `10′` | Tiga pertama ditolak `E_DURATION`; `5′` dan `10′` diterima | authoring |
| TC-10 | Alt text diagram: `Gambar` (6 karakter), lalu alt text soal 18 sepanjang ≥10 karakter dengan `role="img"` | 6 karakter ditolak `E_ALT`; versi panjang diterima; `<title>/<desc>` hadir | a11y |
| TC-11 | Satuan: soal 19 memakai `N`; soal 17 memakai `50,3 mV` sebagai unit kunci; soal 18 memakai `V·A`; lalu koreksi ke `N/m`, `5,03×10⁻² V`, `W` | Tiga pertama ditolak `E_UNIT`; koreksi diterima. Alias tampilan `mV` dan catatan `V·A = W` tetap boleh di pembahasan | unit |
| TC-12 | Toleransi `0,2%`, `6%`, `0,5%`, `5%` | Dua pertama ditolak `E_TOL`; dua terakhir diterima (inklusif) | authoring |
| TC-13 | Soal dengan 0 kunci, soal dengan 2 kunci, respons `GET /lessons/{id}` menyertakan `answer_key_json` | Semua ditolak: `E_KEY_COUNT` / `E_KEY_LEAK`. Q18 hanya satu tupel benar; kunci hanya untuk `group_teacher` | keamanan |
| TC-14 | Regresi penuh: `verify_namlah_api.cjs`, `verify_namlah_portal.cjs`, Wave 1–3, deny-by-default, seed idempoten | **`44/44`**, portal hijau, **`72/72`**, deny-by-default hijau, seed tidak membuat duplikat | rilis |
| TC-15 | Jawaban fisika soal 17 dengan data asli `N=500`, `A=2×10⁻³ m²`, `ℓ=25 cm`, `I 0→4 A`, `0,2 s` | `L = 2,513×10⁻³ H`; `dI/dt = 20 A/s`; `ε = 50,3 mV`; arah **menentang kenaikan arus**. Distraktor `2,51 mV` diberi feedback salah baca satuan | konten |
| TC-16 | Jawaban fisika soal 18 dengan `ℓ=50 cm`, `v=10 m/s`, `B=0,4 T` masuk bidang, `R=5 Ω` | `ε = 2,0 V`; `I = 0,40 A`; arus **Q→P / CCW**; audit `BIlv = 0,80 W = I²R` | konten |
| TC-17 | Jawaban fisika soal 19 dengan `I_P=0,4 A` ke atas, `d=10 cm`, `4×10⁻⁷ N/m` tolak-menolak | `I_Q = 0,50 A ke bawah`; banner diplomatis `N/m` tampil; opsi `0,50 A ke atas` mendapat umpan balik diagnostik "searah = tarik" | konten |
| TC-18 | Jawaban fisika soal 20 dengan `N_p=400`, `N_s=2000`, `V_p=110 V`, `I_p=4 A` | `k = 5`; `V_s = 550 V`; `I_s = 0,80 A`; daya `440 W` kekal di dua sisi | konten |
| TC-19 | Checksum `prompt + answer` soal 17 duplikat dengan varian ilustratif tanpa `variant_seed` | Ditolak `E_CHECKSUM`. Jika seed berbeda, varian diterima dan diberi label `ilustratif` | authoring |
| TC-20 | Total `mastery_weight` PHY-03 diubah jadi 99, lalu dikembalikan 100 | 99 ditolak `E_WEIGHT`; 100 diterima; semua 12 lesson memiliki bobot > 0 | authoring |

> TC-14 adalah **gate keras**: origin akademi tidak boleh aktif di produksi sebelum regresi hijau. TC-15 sampai TC-18 ditandatangani guru reviewer fisika.

---

## 4. Risk register (8 risiko)

| ID | Risiko | Prob. | Dampak | Pemicu | Mitigasi | Owner | Rollback / pemulihan |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | Tabrakan ID lesson lintas course saat 5 course ditulis paralel | Sedang | Tinggi | Dua agen memakai `C3-L07` | Registri global + VAL-ID-001 di CI; prefix course wajib | Kurikulum lead | Tolak commit; ganti ID sebelum import; `external_id` lama tidak dipakai ulang |
| R2 | Prasyarat rusak: cycle, self-edge, atau prasyarat berstatus `arsip` | Sedang | Tinggi | Course lain mengarsipkan concept key | VAL-ID-002/003 + graf DAG di CI; flag cross-course eksplisit | Kurikulum lead | Publish dibekukan; kembalikan status `active` atau hapus edge dengan reviewer |
| R3 | Kesalahan satuan fisika: `N` vs `N/m`, `mV` sebagai kunci, `V·A`/`V·A·s` sebagai kunci | Tinggi | Tinggi | Angka ilustratif simulasi menyalin data kanonik | VAL-ID-007 + TC-11/15–18; banner soal 19; alias tampilan terpisah dari kunci | Guru reviewer | Tandai lesson `draft`; terbitkan revisi ber-`variant_seed` baru; kosongkan cache lesson |
| R4 | Kunci jawaban bocor ke browser, log, atau forum | Rendah | Tinggi | Field `answer_key_json` ikut serialisasi | VAL-ID-010 + ACL `group_teacher`; TEST E_KEY_LEAK; sanitasi payload | Backend/QA | Putus route, hapus attachment tersalin, rotate cache, audit akses |
| R5 | Karma atau badge dobel saat bridge retry/paralel | Sedang | Tinggi | Jaringan retry dengan UID sama | UNIQUE `attempt_uuid`/`event_id`, lock per uid, first-seen-wins | Bridge owner | Event `karma_correction` append-only; jangan hapus `karma.tracking` |
| R6 | Regresi CORS/guard memutus `belajar.lokal.or.id` yang sudah jalan | Sedang | Tinggi | Allowlist ditimpa, bukan ditambah | Dua allowlist diisi; flag default lama; TC-14 `44/44` + `72/72` | DevOps | Revert file + `-u semut_academy_bridge` ke `20.0.1.0.0`; pulihkan backup ICP |
| R7 | Data kanonik soal 17–20 tertimpa preset simulasi | Sedang | Tinggi | Tombol "acak parameter" menulis ke tupel asli | Preset hanya di read model; tombol **Kembalikan data kanonik**; checksum kanonik | Konten | Kembalikan dari checksum kanonik; impor ulang dengan `external_id` sama |
| R8 | Reviewer guru bottleneck / template drift | Sedang | Sedang | Perubahan v1.0.0 tanpa `TEMPLATE-CHANGELOG.md` | SLA 2 hari, reviewer cadangan, only `x-*` field untuk inovasi minor | Content ops | Tandai `draft`, kembalikan ke template v1.0.0, minta tanda tangan ulang |

---

## 5. Kriteria publish & rollback

### 5.1 Kriteria publish (semua wajib)

| # | Kriteria | Bukti yang dilampirkan |
| --- | --- | --- |
| P1 | Template v1.0.0 dipakai tanpa perubahan diam-diam | Diff authoring vs `TEMPLATE-KANONIK.md` |
| P2 | Semua ID unik, regex terpenuhi, 12 lesson PHY-03 terdaftar | Log `validate_kurikulum.mjs --strict` |
| P3 | Prasyarat aktif, DAG bebas cycle/self-edge, cross-course gate sesuai flag | Log `validate_prereq_dag.mjs` |
| P4 | Durasi 5–10′, `tag_group` tepat, bobot mastery total 100 | Ringkasan CI |
| P5 | Alt text ≥10 karakter pada semua diagram/SVG; keyboard & fokus terlihat | Laporan a11y |
| P6 | Satuan, toleransi, dan kunci tervalidasi; `answer_key` tidak bocor | Log `check_units.mjs` + `check_answer_key_visibility.mjs` |
| P7 | Empat tupel kanonik sesuai TC-15–TC-18 dan ditandatangani guru | Tanda tangan reviewer fisika |
| P8 | Karma/badge idempoten; tidak ada field XP lokal di `kurikulum/` dan `content/` | Log TC-04, TC-05, hasil grep identifier pada langkah CI 7 |
| P9 | Regresi **`44/44`** + **`72/72`** + deny-by-default + seed idempoten hijau | Log TC-14 |
| P10 | Status lesson berubah `draft → publish` hanya setelah approve; revisi = versi baru | Record `akademi.problem`/`slide.slide` |
| P11 | Event `content_published` tercatat dengan `event_id`, `occurredAt(Z)`, `schema_version` | Envelope telemetri |
| P12 | Flag origin akademi aktif hanya setelah P1–P11 hijau | Konfigurasi `namlah.security.allowed_origins` + ICP CORS |

### 5.2 Rollback bertingkat

| Level | Pemicu | Langkah | Yang **tidak** boleh dihapus |
| --- | --- | --- | --- |
| L0 — Item | Satu soal salah satuan/arah | Set `akademi.problem` ke `draft`; buat versi baru dengan `variant_seed`; invalidasi ETag lesson | `akademi.attempt`, karma, event audit |
| L1 — Lesson | Satu lesson gagal TC atau CFU massal | Set `slide.slide` ke `draft`; tutup akses; routing siswa ke lesson prasyarat | Progres selesai yang sudah sah |
| L2 — Course | PHY-03 gagal P3/P7/P9 | Set `slide.channel` ke `draft`; matikan flag cross-course; impor ulang setelah perbaikan | Enrolment, sertifikat, badge yang sudah diterbitkan |
| L3 — Bridge | Regresi CORS/karma/guard | Aktifkan flag default lama; revert file; `-u semut_academy_bridge` ke `20.0.1.0.0`; pulihkan backup ICP `namlah.semut.synced.*` dan token secret | Riwayat sync lama; kunci ICP lama tetap terbaca |

**Urutan verifikasi setelah rollback:** jalankan ulang TC-04, TC-05, TC-14; pastikan `44/44` dan `72/72`; konfirmasi dua frontend (`belajar` dan `akademi`) masih bisa login; pastikan tidak ada kunci ICP baru yang tertinggal dari versi gagal.

### 5.3 Sign-off publish

| Peran | Nama | Tanggal | Persetujuan |
| --- | --- | --- | --- |
| Penulis konten | `<diisi>` | `<diisi>` | P1–P4, P10 |
| Guru reviewer fisika | `<diisi>` | `<diisi>` | P7 |
| QA/CI | `<diisi>` | `<diisi>` | P5, P6, P9 |
| Owner integrasi | `<diisi>` | `<diisi>` | P8, P11, P12 |
