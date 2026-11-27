# Namlah Akademi — Dokumentasi Kurikulum & Template

**Domain:** `akademi.lokal.or.id` · **Fondasi:** Odoo 20 Community (`website_slides`, forum native, `gamification`, `semut_academy_bridge`).

**Status:** dokumen kurikulum dan template disusun 27 Nov 2026. Template **v1.0.0 — disetujui dan dibekukan**. Perubahan wajib mengikuti `CONTENT-REVIEW.md` dan `TEMPLATE-CHANGELOG.md`.

---

## Peta dokumen

| Dokumen | Isi |
|---|---|
| `RENCANA-AKADEMI-LOKAL.md` | Rencana induk arsitektur, integrasi Odoo, UX, dan roadmap (dokumen sebelumnya) |
| `KURIKULUM-MULTI-COURSE.md` | DAG prasyarat, 5 course, hard/soft gate, jalur siswa, matriks konsep → soal |
| `AGENT-PLAYBOOK.md` | Peran agen, kepemilikan file, handoff, konvensi penamaan, definition-of-done |
| `TEMPLATE-KANONIK.md` | **Spesifikasi template v1.0.0 (frozen)** — satu-satunya rujukan desain lesson |
| `SCHEMA-LESSON.json` | JSON Schema resmi untuk authoring lesson |
| `TEMPLATE-CHANGELOG.md` | Riwayat versi template & aturan perubahan (semver, backward compatibility) |
| `CONTENT-REVIEW.md` | Alur review, rubrik 15 poin, approval, SLA, rollback |
| `VALIDASI-QA.md` | Aturan CI, test case lintas course, risk register, kriteria publish |
| `kurikulum/SCI-00-kaidah.md` | 4 chapter / 10 lesson — kaidah berpikir sains |
| `kurikulum/MTH-01-matematika.md` | 5 chapter / 15 lesson — matematika untuk sains |
| `kurikulum/PHY-01-listrik.md` | 3 chapter / 9 lesson — listrik & rangkaian DC |
| `kurikulum/PHY-02-medan-magnet.md` | 4 chapter / 12 lesson — medan magnet & gaya |
| `kurikulum/PHY-03-induksi.md` | 4 chapter / 12 lesson — induksi elektromagnetik + capstone soal 17–20 |

**Cakupan terluas:** 5 course · **58 lesson** · ±9,3 jam.

---

## Aturan emas

1. **Template tidak berubah-ubah.** Semua lesson memakai `TEMPLATE-KANONIK.md` v1.0.0. Inovasi masuk sebagai field opsional `x-*` (minor) atau versi mayor dengan migrator — never silent edits.
2. **Satu konsep, satu rumah.** Course lain hanya boleh `review`/`refresh`; tidak menambah mastery ganda.
3. **Odoo tetap source of truth.** 1 course = 1 `slide.channel`; soal interaktif = `akademi.problem`; jawaban = `akademi.attempt`; mastery = `akademi.mastery`; prasyarat = `akademi.prerequisite`.
4. **Satu angka gamification:** karma Odoo via `semut_academy_bridge`, bukan XP lokal.
5. **Data kanonik soal 17–20 tidak boleh diganti** oleh angka ilustratif dari contoh/varian latihan.

## Jawaban kanonik (capstone)

| Soal | Hasil |
|---|---|
| 17 | $L=2{,}513\times10^{-3}$ H, $\Delta I/\Delta t=20$ A/s → **50,3 mV**, menentang kenaikan arus |
| 18 | $\varepsilon=Blv=0{,}4\times0{,}50\times10=$ **2,0 V**; $I=2{,}0/5=$ **0,40 A**; arus **Q→P (CCW)** |
| 19 | $F/L=4\times10^{-7}$ **N/m**, tolak ⇒ arah berlawanan → $I_Q=$ **0,50 A ke bawah** |
| 20 | $k=5$ → $V_s=$ **550 V**, $I_s=$ **0,80 A** (daya 440 W kekal) |

## Keputusan peluncuran (27 Nov 2026)

| Keputusan | Pilihan | Konsekuensi implementasi |
|---|---|---|
| Database | DB `nml` yang sudah ada | Tidak ada database baru. Seed 5 `slide.channel` memakai `external_id` idempoten di DB yang sama dengan Odoo yang berjalan. |
| Hosting | Ikut hosting Odoo existing | Origin `https://akademi.lokal.or.id` ditambahkan ke **dua** allowlist: CORS (`namlah.semut_academy.allowed_origins` / route `cors`) dan guard (`namlah.security.allowed_origins`). Origin lama `https://belajar.lokal.or.id` tetap dipertahankan. |
| Akun siswa | **Akun Odoo baru**, bukan SSO bridge | Siswa login sebagai portal user Odoo dan enroll lewat `website_slides`. Bridge tetap dipakai untuk event karma/badge dan kompatibilitas payload lama; tidak ada rotasi secret pada rilis ini. |
| Beban | < 100 pengguna konkuren | Deployment existing memadai; tidak perlu capacity planning terpisah. Regresi `44/44` + `72/72` tetap menjadi gate wajib. |
| Reviewer | Akan ditunjuk kemudian | **Blocker publish.** Semua lesson tetap `draft` sampai guru reviewer dan admin Odoo menandatangani sesuai `CONTENT-REVIEW.md`. |

> **Penerimaan risiko (27 Nov 2026):** atas instruksi pemilik proyek, Fase 1–4 dikerjakan tanpa menunggu penunjukan reviewer. Gate teknis tetap wajib (`44/44`, `72/72`, deny-by-default, CI konten), tetapi **flag publish produksi tetap mati** dan seluruh lesson berstatus `draft` sampai tanda tangan reviewer tersedia.

## Langkah berikutnya

1. Tunjuk guru reviewer dan admin Odoo — ini blocker sebelum konten boleh berstatus `publish`.
2. Tambahkan origin akademi ke dua allowlist yang ada, lalu verifikasi CORS tanpa memutus origin lama.
3. Seed 5 `slide.channel` di DB `nml` secara idempoten dengan `external_id`, `tag_group = Kurikulum Namlah`, dan chapter `slide.slide.is_category=True`.
4. Implementasi `akademi.prerequisite` + `akademi_gate.check()` untuk hard/soft gate lintas course; pastikan kunci jawaban tetap server-only.
5. Jalankan CI validity, regresi `44/44` + `72/72`, deny-by-default, dan uji empat jawaban kanonik sebelum publish bertahap.
