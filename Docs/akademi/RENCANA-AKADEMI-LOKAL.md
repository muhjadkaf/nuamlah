# Rencana Akademi Lokal — akademi.lokal.or.id

> **Perluasan kurikulum (27 Nov 2026):** dokumen ini adalah rencana induk. Untuk pelaksanaan kurikulum multi-course (5 course / 58 lesson), template v1.0.0 yang dibekukan, schema authoring, alur review, dan QA, lihat **[README.md](README.md)** dan `KURIKULUM-MULTI-COURSE.md` di folder yang sama.

**Status:** rencana, belum dieksekusi. Disusun 27 Nov 2026 dari 4 agen (arsitektur, UX, kurikulum, delivery/QA) yang diselaraskan dengan kondisi repo existing. Tidak ada file kode yang diubah.

---

## 0. Ringkasan eksekutif

`akademi.lokal.or.id` diposisikan sebagai **Namlah Akademi**, saudara dari `belajar.lokal.or.id` (Semut Academy), dengan pengalaman belajar bergaya Brilliant.org: pelajaran mikro, simulasi, soal dengan umpan balik instan, dan tanya-jawab.

Keputusan inti:

1. **Odoo 20 Community tetap source of truth** untuk identitas, kursus, konten, enrolment, progres resmi, forum, karma/badge, dan sertifikat.
2. **Tidak membangun forum sendiri.** Pakai `forum.forum` / `forum.post` native yang sudah berjalan (kosakata: Topik → Balasan → Vote → Tag).
3. **Melanjutkan `semut_academy_bridge`**, bukan menggantinya. Fase awal hanya memperluasnya agar menerima origin baru dan event baru. Kontrak `/api/semut/academy/login|sync` tidak berubah supaya `belajar.lokal.or.id` tidak putus.
4. **Model tambahan hanya untuk hal yang tidak bisa diwakili `website_slides`:** `akademi.problem` dan `akademi.attempt` (soal interaktif, hint, jawaban numerik/urutan, kunci jawaban server-only). Kuis pilihan ganda native tetap dipakai untuk kuis ringan.
5. **Arsitektur hybrid tipis:** frontend tidak pernah memanggil RPC Odoo langsung; awalnya lewat controller `akademi_api` di Odoo, baru dipindah ke BFF/FastAPI bila traffic besar. URL antarmuka tetap sama.
6. **Satu sistem gamification:** angka yang ditampilkan ke siswa adalah **karma Odoo** (`res.users.karma` + `gamification.badge_user`), bukan XP lokal yang terpisah.
7. **Kurikulum perdana:** 7 micro-lesson menuju 4 soal induksi elektromagnetik (nomor 17–20), dengan hint bertingkat, distraktor terdiagnosis, dan pengulangan H+1/H+3/H+7.

---

## 1. Fondasi yang sudah ada (patokan, jangan diabaikan)

| Komponen | Kondisi saat ini | Implikasi |
|---|---|---|
| Odoo | **20.0 Community**, DB uji `nml`; versi modul `20.0.<major>.<minor>.<patch>` (`Docs/VERSIONS.md`, turunan manifest; 43 modul saat ini) | Semua addon baru wajib versi `20.0.x.y.z`; regenerasi VERSIONS.md setelah perubahan manifest |
| eLearning | `website_slides` aktif; 2 kursus di-seed via `seed_elearning_pilot.py` (idempoten) | Pakai `slide.channel`, `slide.slide`, `slide.question`, `slide.answer` |
| Odoo 20 specifics | Tag = `slide.channel.tag` + **wajib** `slide.channel.tag.group`; section = `slide.slide.is_category=True`; URL `/slides/slide/<seo>-<id>`; progres = `slide.slide.partner.completed`; enrol = `slide.channel.partner.member_status` | Jangan pakai pola Odoo 16/17 |
| Forum | Native, `forum.forum` + `forum.post`; endpoint `GET\|POST /api/forum/posts`, `GET /api/forum/spaces` | Forum kustom sudah dihapus—jangan dihidupkan lagi |
| Gamification | `gamification.karma.tracking`, `gamification.badge`, `gamification.badge_user`, aset badge bronze/silver/gold | Karma & badge adalah satu-satunya angka resmi |
| `semut_academy_bridge` 20.0.1.0.0 | `POST /api/semut/academy/login` (login+PIN → token HMAC TTL 30 hari), `POST /api/semut/academy/sync` (event `lesson\|song\|badge` → karma + badge, idempoten per uid via `ir.config_parameter`). CORS hardcode `belajar.lokal.or.id` | Titik sambung utama; perlu multi-origin + event kinds baru |
| Guard & CORS | Dua allowlist berbeda: `namlah.security.allowed_origins` (dibaca `helpers.origin_allowed()`, dipakai `_csrf_guard`) dan CORS pada `@namlah_route` | **Keduanya** harus ditambah origin akademi, kalau tidak POST tetap 403 |
| Test baseline | `verify_namlah_api.cjs` 44/44; Wave 1–3 72 tes, 0 gagal (26 Nov 2026) | Gate regresi sebelum origin akademi diaktifkan |
| Event | Pola outbox `x_namlah.event` dan envelope `eventId/type/occurredAt/user/payload` (`live-bridge/docs/EVENT_CONTRACT.md`) dengan dedupe `eventId` | Telemetry mengikuti kontrak ini (fase 4), jangan buat kontrak parallel |
| Brand | Token `--nm-gold #F0B848`, `--nm-green #31A866`, `--nm-green-deep #1F7A4D`, `--nm-ink #102017`, `--nm-paper #FFFDF4`; ikon semut `namlah_theme/static/.../ant.svg`; gaya neo-brutalis diringankan di HP | Pakai token existing, jangan palet baru |

---

## 2. Arsitektur & integrasi data

### 2.1 Opsi yang dipertimbangkan

| Opsi | Kelebihan | Kekurangan | Keputusan |
|---|---|---|---|
| A. Odoo website + eLearning + forum + custom module | Paling cepat; ACL/session/backup/admin sudah ada | Sanitizer HTML membatasi interaktivitas; feedback instan butuh round-trip; SM-2 & micro-interaction sulit di QWeb | Dipakai untuk konten & forum, bukan untuk seluruh UX |
| B. Frontend React/Next langsung JSON-RPC/XML-RPC | Tanpa service baru | Tiap jawaban = call Odoo; session lintas subdomain & CSRF rumit; read model tidak ada; UI terikat ORM | Ditolak |
| **C. Hybrid tipis** | UI bebas; Odoo tetap SoT; dedupe, rate limit, dan cache di satu lapisan | Perlu disiplin aturan SoT | **Dipilih** |

Alur:

```mermaid
flowchart LR
  U[Siswa: akademi.lokal.or.id] --> F[Next.js / PWA]
  F -->|/api/akademi/v1/*| A[akademi_api di Odoo]
  A --> O[Odoo 20: slide.*, forum.*, gamification.*]
  A -. outbox (fase 4) .-> B[(akademi_rm / BFF)]
  O --> BRF[forum native /api/forum/posts]
  BRF --> F
```

Aturan emas: **frontend tidak pernah menulis langsung ke tabel Odoo**, dan **Odoo tidak pernah membaca data turunan sebagai kebenaran**.

### 2.2 Pemetaan model

**Source of truth di Odoo:**

| Model | Peran |
|---|---|
| `res.partner`, `res.users` | Identitas, `karma`, group |
| `slide.channel` | Course (`channel_type='training'`, `enroll`, `visibility`, `tag_ids`) |
| `slide.slide` | Section (`is_category=True`) + artikel/video/kuis (`slide_type`, `sequence`) |
| `slide.channel.partner` | Enrolment & `member_status` |
| `slide.slide.partner` | Progres resmi (`completed`, `quiz_score`, `quiz_done`) |
| `slide.question`, `slide.answer` | Kuis pilihan ganda native |
| `forum.forum`, `forum.post`, `forum.post.vote` | Tanya-jawab |
| `ir.attachment` | Diagram, PDF, aset |
| `gamification.karma.tracking`, `gamification.badge_user` | Karma & badge |

**Perpanjangan di `semut_academy_bridge` (fase 1):** token `uid:exp[:aud]` dengan `aud = semut|akademi`, tabel handler `kind` dengan alias backward-compatible, idempotensi `kind:id` di ICP, rate limit `/login`, dan opsional `GET /api/semut/academy/profile`.

**Custom di Odoo (addon baru, fase 2 — `akademi_core` 20.0.1.0.0, depends `website_slides, forum, gamification, semut_academy_bridge, namlah_api`):**

- `akademi.problem`: `slide_id` opsional, `concept`, `type` (`choice|numeric|order|code`), `stem_html`, `choices_json`, `answer_key_json` (**server-only**, `groups=akademi.group_teacher`), `explanation_html`, `difficulty` 1–5, `variant_seed`, `prerequisites_json`.
- `akademi.attempt`: `problem_id`, `user_id`/`guest_uuid`, payload JSON, `is_correct`, `score`, `feedback_json`, `duration_ms`, `event_uid` (**UNIQUE**, idempotensi). **Append-only**; koreksi = event baru.
- `akademi.mastery`: `user_id`, `concept`, `mastery` 0–1, `ease_factor`/`interval_days`/`next_review_at` (SM-2).

**Tidak dibuat dulu:** `akademi.lesson`, `akademi.course`, `akademi.enrollment`, `akademi.forum`, `akademi.xp`, `akademi.badge`, dan event ledger/outbox. Kursus & lesson memakai `slide.*`, XP/badge memakai `gamification.*`, diskusi memakai `forum.*`, idempotensi memakai ICP + `akademi.attempt`. Outbox baru dipertimbangkan di fase 4 bila BFF diaktifkan.

**Store turunan (bisa dibangun ulang):** `akademi_rm.rm_course_tree`, `rm_lesson_state`, `rm_thread_index`; Redis untuk cache course tree (TTL 300 s), rate-limit, dan antrean guest.

### 2.3 Kontrak API

Prefix `/api/akademi/v1/` (implementasi awal sebagai controller Odoo, nanti BFF — URL tidak berubah):

| Method | Endpoint | Respons inti |
|---|---|---|
| GET | `/courses?tag=&page=` | `id, name, cover_url, progress, lesson_count` |
| GET | `/courses/{id}/tree` | `{sections:[{id, lessons:[{id,type,status,lock}]}], version}` |
| GET | `/lessons/{id}` | HTML aman + `problems[]` **tanpa** `answer_key_json`; `etag` |
| POST | `/lessons/{id}/start` | `session_uuid`, `server_ts` |
| POST | `/problems/{id}/attempts` | Header `Idempotency-Key`; body `{session_uuid, answer, duration_ms, occurred_at}` → `{correct, score, feedback_html, karma_awarded, mastery_delta}` |
| POST | `/lessons/{id}/complete` | `{completed, completion_rate, certificate_url\|null}` |
| GET | `/me/progress`, `/me/mastery` | Agregat |
| GET/POST | `/forum/threads`, `/forum/posts` | `post_id`, `parent_id`, `accepted` (adapter ke forum native) |

Endpoint bridge existing (tidak diubah): `/api/semut/academy/login`, `/api/semut/academy/sync`. Kind baru yang ditambahkan: `quiz_answered`, `lesson_completed`, `course_mastered`, `forum_post`.

Telemetry memakai envelope `eventId, type, occurredAt(Z), user{id,guest_uuid}, payload` dengan payload xAPI-shaped (`actor, verb, object, result, context`). Untuk MVP, event masuk lewat payload `sync` dan `akademi.attempt`; LRS penuh/SCORM dan event outbox baru dipertimbangkan di fase 4.

### 2.4 Sinkronisasi, idempotensi, dan konflik

- Browser → `akademi_api` → Service API Odoo. BFF tidak pernah menulis tabel Odoo langsung.
- `Idempotency-Key` = UUID v4; `akademi.attempt.attempt_uuid` UNIQUE; `event_id` UNIQUE. Duplikat → kembalikan respons lama, bukan error.
- Event (fase 1–3): dedupe via ICP `namlah.semut.synced.<uid>` dengan kunci `kind:id` (kunci lama `lessons/songs/badges` tetap dibaca; lock per uid agar dua sync paralel tidak double-award). Poller/outbox + DLQ baru dipakai di fase 4 bila BFF diaktifkan, mengikuti kontrak `live-bridge` (`eventId`, first-seen-wins, duplikat masuk `history` untuk audit).
- **Aturan SoT:** identitas/enrol/konten/publish/forum/sertifikat/jawaban final/karma → Odoo mutlak. Mastery, rekomendasi, leaderboard, cache → turunan (boleh rebuild).
- Guest → akun: saat login, `guest_uuid` diklaim; attempt guest disalin ke `partner_id` dengan `attempt_uuid` tetap.

### 2.5 Autentikasi & SSO

- Web: cookie session Odoo `session_id` (HttpOnly, Secure, SameSite=Lax, `Domain=.lokal.or.id`) via proxy same-origin; mutasi pakai CSRF token Odoo.
- **Keputusan 2026-11-27:** frontend akademi memakai **akun Odoo native** (portal user) untuk login dan enroll. Jalur login SSO bridge `client='akademi'` **tidak dipakai** untuk akademi. Implementasi token `aud = akademi` tetap dipertahankan hanya sebagai kompatibilitas kontrak bridge dan untuk event karma/badge, bukan sebagai pintu masuk akademi.
- Token bridge: HMAC `uid:exp[:aud]` (TTL 30 hari, secret `namlah.semut_academy.token_secret` **tidak dirotasi** saat rilis ini). `aud = semut|akademi`; format lama tetap diterima. `belajar` memakai default `semut`; dukungan `client='akademi'` tetap ada untuk kompatibilitas, bukan untuk login akademi. Token dikirim di body JSON dengan `credentials:'omit'` + `Cache-Control: no-store` — **jangan** dibagikan sebagai cookie `Domain=.lokal.or.id` (risiko CSRF lintas subdomain). Tambah rate limit `/login` 5 PIN gagal/15 menit.
- Fase 3: OIDC/Keycloak dengan Odoo sebagai RP (`preferred_username → res.users.login`). Akun `belajar.lokal.or.id` digunakan ulang, bukan dipisah.
- Forum: tamu hanya baca; Ask/Answer/Upvote memicu login portal; `forum.post.author_id` selalu partner nyata.

### 2.6 Keamanan

- Group: `akademi.group_student` (turunan portal), `akademi.group_teacher`, `base.group_system`. ACL deny-by-default; kunci jawaban hanya teacher; record rule `partner_id = user.partner_id`.
- Guard AST `scripts/check_deny_by_default.py --enforce --check-inventory` diperluas untuk route baru; `cors='*'` dilarang.
- Rate limit: 60 req/menit baca, 10 submit/menit/user, 5 login gagal/15 menit per `(identifier, IP)` → 429 + `Retry-After`.
- Anti-cheat dasar: kunci jawaban tidak pernah ke browser; varian soal per attempt; tolak `duration_ms < 300`; batas karma 200/hari/user; flag anomali untuk moderator.
- PII: UUID pseudonim di telemetry, retensi attempt 24 bulan, hook `akademi.forget(partner_id)` untuk penghapusan.

---

## 3. Visual & UX

### 3.1 Prinsip → aturan UI

| Prinsip | Aturan konkret |
|---|---|
| Active recall | Maks **90 detik** konten pasif, lalu prompt prediksi. Tidak ada layar tanpa keputusan siswa. |
| Immediate feedback | Status ≤300 ms, **disertai alasan** (`Benar, karena …` / `Belum tepat, coba perhatikan …`). |
| Progressive disclosure | Satu pertanyaan per layar; hint 3 tingkat; pembahasan tersembunyi sampai diklik atau 2× salah. |
| Cognitive load | Satu ide per layar, maks 4 opsi, paragraf ≤120 kata, diagram bersisian dengan teks; nav global disembunyikan saat mengerjakan soal (*focus mode*). |
| Growth mindset | Dilarang "Gagal/Salah" di copy utama → "Belum tepat", "Hampir!". Tidak ada leaderboard dan timer hitung mundur. |

### 3.2 Design token (konsisten dengan Namlah)

- **Brand:** *Namlah Akademi*, ikon semut dari `namlah_theme`. Font **Inter** (teks) + **Space Grotesk** (judul/angka); rumus memakai KaTeX.
- Warna: `--nm-gold #F0B848` (aksen/CTA), `--nm-green #31A866` / `--nm-green-deep #1F7A4D` (progres/sukses), `--nm-ink #102017` (teks/border), `--nm-paper #FFFDF4` (permukaan baca). Legacy `kDeep/kCream/kInk/kGreen/kGold` **dialias**, bukan duplikat nilai.
- Status: benar = hijau muda; belum tepat = amber; merah **hanya** untuk error sistem/validasi. Border input `#64748B` (kontras ≥3:1). Skala tipografi 12–40 px, base input 16 px (cegah zoom iOS). Spacing grid 4 px; radius 8/12/16/chip; target sentuh ≥44×44 px.
- Dark mode: permukaan `#111827`/`#0B1120`, teks `#E2E8F0`, aksen `#818CF8`—opsional fase 2.
- **WCAG 2.2 AA:** `aria-live="polite"` untuk feedback, skip-link, keyboard penuh (`1–4` pilih, `Enter` kirim, `H` hint, `Esc` tutup), alternatif tombol untuk drag, `prefers-reduced-motion`, fokus terlihat (3 px ring), kontras ≥4,5:1.
- Neo-brutalis (border ink + shadow solid) dipangkas di HP: border 2 px, shadow 4 px.

### 3.3 Tujuh layar kunci (urutan atas→bawah)

1. **Landing** — header (logo · Masuk · **Mulai belajar gratis**) → hero "Fisika yang bikin paham, bukan hafal" + mini-simulasi induksi yang bisa dicoba tanpa login → trust strip "Kurikulum Merdeka · Kelas XI/XII" → 3 value card → kategori → FAQ.
2. **Katalog** — search + chip filter (Kelas XI/XII, Pemula, Offline) → kategori → grid CourseCard (thumbnail SVG, level, judul, durasi, progress bar, CTA Lanjutkan/Mulai) → empty state → muat lebih banyak.
3. **Course / learning path** — breadcrumb → hero + mentor → progress "4/12 · 33%" + CTA **Lanjutkan pelajaran 5** → peta jalur (node selesai/aktif/terkunci, durasi, tipe, karma) → "Yang akan kamu kuasai" → 3 topik forum terbaru → kartu sertifikat (abu sampai 100%).
4. **Lesson interaktif** — topbar (✕ · judul · progress "3/8" · ?) → simulasi ≤90 s → prompt prediksi + opsi → feedback → stepper penjelasan "Langkah 1/3" → ringkasan 3 poin → "Lanjut ke soal". Nav global disembunyikan.
5. **Soal** — header "Soal 3 dari 5 · ≈2 menit" + progress segmented → stem + diagram SVG → opsi A–D → slider kepercayaan 1–5 → "Cek jawaban" → feedback banner + chip karma → "Lihat pembahasan / Coba lagi / Petunjuk" → "Lewati dulu".
6. **Forum** — daftar **Topik** (judul, Tag, penulis, waktu, jumlah Balasan/Vote, badge "Terjawab") → detail topik + balasan → **jawaban terbaik di atas** → komposer (bold, LaTeX, sisipkan diagram) → aturan komunitas.
7. **Profil** — avatar + kartu **streak** + 7 titik mingguan → stat (karma · level · mastery) → daily goal ring → grid badge bronze/silver/gold (terkunci menampilkan syarat) → aktivitas 7 hari → sertifikat → pengaturan.

### 3.4 Interaksi & micro-copy

- **Benar:** *"Benar! Kamu menangkap arah medan dengan tepat."* + chip `+20 karma` (muncul 1,2 s lalu tenang, tanpa suara default).
- **Belum tepat:** opsi **amber**. *"Belum tepat — hampir! Arah induksi mengikuti hukum Lenz."* → "Coba lagi" + "Lihat pembahasan". Tetap `+5 karma` untuk usaha.
- Variasi lain: *"Jawabanmu mendekat. Cek langkah 2: satuan luas harus m², bukan cm². Di mana satuanmu berubah?"* · *"Menarik! Kita telusuri pelan-pelan: kalau fluks tidak berubah, apa yang terjadi pada ggl?"*
- **Hint:** H1 *"Apa yang berubah saat arus naik?"* → H2 *"Gunakan ε = −L ΔI/Δt."* → H3 *"Hitung L lebih dulu; N dikuadratkan."* Tombol: **"Petunjuk (−5 karma)"**.
- **Status simpan:** `Menyimpan… → Tersimpan ✓ → Belum tersimpan · Coba lagi`. Sinkron bridge: **Tersimpan di perangkat · belum masuk akun Namlah** vs **Tersinkron · +12 karma · Terakhir 14.32**. Token expired → *"Sesi sinkron berakhir — masuk lagi dengan PIN Namlah."*
- **Empty state forum:** *"Belum ada balasan di topik ini. Jadi yang pertama — tanya saja, tak ada pertanyaan terlalu kecil."*
- **Offline:** *"Koneksi putus. Jawabanmu sudah tersimpan di perangkat dan dikirim saat online lagi."*
- Retry maks 3, urutan opsi di-shuffle deterministik per user; skip → masuk set review; satu soal per URL (`#/lesson/5/question/3`) agar Back bekerja.

### 3.5 Gamification (satu angka: karma)

- Aturan bridge: 1 XP lesson/song = 1 karma; badge diberikan sekali per id. UI **tidak** menghitung XP lokal—hanya mengantre event.
- Usulan bobot per interaksi (dikonversi ke event bridge): benar pertama `+20`; benar setelah retry `+10`; menjawab (belum tepat) `+5`; hint `−5` (min 0); lesson selesai `+10`; membantu jawaban forum `+5`.
- Daily goal default 30 (opsi 15/30/60). Streak +1 bila goal tercapai, **grace freeze 1×/minggu**, tampil di profil + toast sekali. Tidak di header soal.
- Mastery = `0,6 × (benar first-try / total soal) + 0,4 × (slide selesai / total slide)`; penjadwalan ulang memakai SM-2 di `akademi.mastery`. Confetti hanya saat selesai kursus dan patuh reduced-motion; push maks 1/hari pukul 19.00.
- Badge memakai aset `badge_bronze|silver|gold.png` dari `semut_academy_bridge`, identik di belajar/akademi/portal.

### 3.6 Daftar komponen UI

`AppShell`, `Button`, `ChipFilter`, `ProgressBar`, `ProgressRing`, `CourseCard`, `LessonNode`, `LessonPlayer`, `DiagramSVG`, `MathRenderer`, `QuestionCard`, `AnswerOption`, `ConfidenceSlider`, `FeedbackBanner`, `HintAccordion`, `ExplanationStepper`, `SaveStatus`, `StreakCalendar`, `KarmaBadge`, `MasteryBar`, `BadgeCard`, `ThreadCard`, `PostCard`, `ReplyComposer`, `Skeleton`, `EmptyState`, `ErrorState`, `Toast`, `Modal/FocusTrap`, `OfflineIndicator`, `Icon`.

Diagram fisika memakai **SVG inline** (garis, medan `×`/`•`, panah, kumparan) dengan `<title>/<desc>` + `role="img"`; contoh alt: *"Kawat PQ digeser ke kanan dalam medan masuk bidang; panah arus induksi menuju ujung atas."* Rumus KaTeX dan simulator di-lazy-load. Target: JS awal ≤180 KB gzip, LCP <2,5 s, CLS <0,1, INP <200 ms. Breakpoint 360/640/768/1024/1280; Service Worker + IndexedDB untuk antre jawaban offline.

---

## 4. Kurikulum: Induksi Elektromagnetik (soal 17–20)

### 4.1 Verifikasi hitungan (sudah dicek ulang dua kali)

| Soal | Langkah kunci | Hasil akhir |
|---|---|---|
| **17** | $L=\mu_0N^2A/\ell=(4\pi\times10^{-7})(500)^2(2\times10^{-3})/0{,}25=2{,}513\times10^{-3}$ H. $\Delta I/\Delta t=4/0{,}2=20$ A/s. $|\varepsilon|=L\,\Delta I/\Delta t$. Cross-check lewat $N\Delta\Phi/\Delta t$ identik. | **$5{,}03\times10^{-2}$ V = 50,3 mV**, arah menentang kenaikan arus (Lenz). |
| **18** | $\varepsilon=Blv=0{,}4\times0{,}50\times10=2{,}0$ V; $I=\varepsilon/R=2{,}0/5=0{,}40$ A. $\vec v\times\vec B$ ke atas ⇒ arus $Q\to P$, rangkaian **CCW**. Cek daya: $BIlv=0{,}08\times10=0{,}80$ W $=I^2R$. | **2,0 V; 0,40 A**, CCW (Q→P, resistor atas→bawah). |
| **19** | Besaran $F/L$ bersatuan **N/m** (soal menulis N—lihat catatan). $I_Q=\dfrac{(F/L)\,2\pi d}{\mu_0 I_P}=\dfrac{(4\times10^{-7})(2\pi)(0{,}10)}{(4\pi\times10^{-7})(0{,}4)}$. Tolak-menolak ⇒ arah berlawanan. | **0,50 A ke bawah**. Cek: $2\times10^{-7}(0{,}4\times0{,}5)/0{,}10=4\times10^{-7}$ ✓ |
| **20** | $k=N_s/N_p=2000/400=5$; $V_s=5\times110=550$ V; $V_pI_p=440$ W $=V_sI_s$ ⇒ $I_s=440/550=0{,}80$ A. | **550 V; 0,80 A** (arus ÷5, daya kekal 440 W). |

> **Catatan soal 19 untuk UI:** teks soal sebaiknya ditampilkan apa adanya, lalu diberi banner diplomatis: *"Besaran yang diberikan adalah gaya per satuan panjang, jadi satuannya N/m. Kami pakai asumsi ini; jika yang dimaksud gaya total, jawaban bergantung pada panjang kawat."* Jadikan ini prompt diskusi forum, bukan sekadar koreksi diam-diam.

### 4.2 Tujuan pembelajaran (terukur)

- **LO1** Membedakan $\Phi$ dan $d\Phi/dt$; menyatakan kapan ggl muncul (≥90% item).
- **LO2** Memprediksi arah arus induksi dengan Lenz / $\vec v\times\vec B$ sebelum menghitung (2 konteks).
- **LO3** Menghitung $L=\mu_0N^2A/\ell$ dan $|\varepsilon|=L\,\Delta I/\Delta t$ dengan satuan benar (soal 17).
- **LO4** Menghitung $\varepsilon=Blv$, $I=\varepsilon/R$, dan menjustifikasi arahnya (soal 18).
- **LO5** Membedakan $F$ dan $F/L$, menghitung $I_Q$, menyimpulkan arah dari tanda gaya (soal 19).
- **LO6** Menerapkan $V_s/V_p=N_s/N_p$ dan $V_pI_p=V_sI_s$ pada trafo ideal (soal 20).
- **LO7** Audit daya/energi untuk mengecek konsistensi jawaban.

Prasyarat: konversi satuan, $\Phi=BA\cos\theta$, medan kawat/solenoida, Hukum Ohm & daya, aturan tangan kanan, laju perubahan $\Delta/\Delta t$.

### 4.3 Learning path — 7 micro-lesson (5–10 menit)

| # | Lesson | Aktivitas interaktif | Kuis formatif | Menuju |
|---|---|---|---|---|
| L1 | *Fluks vs Perubahan Fluks* (7′) | Slider sudut & luas; grafik $\Phi(t)$ bersisian dengan turunannya | Φ konstan → ε=0; Φ turun → ε≠0 | 17, 18 |
| L2 | *Arah dulu, angka kemudian* (8′) | Drag panah medan induksi; toggle fluks naik/turun; kartu tangan kanan | 2 prediksi arah | 17, 18, 19 |
| L3 | *Induktansi Solenoida* (9′) | Slider $N,A,\ell,I$; animasi "$N$ ×2 ⇒ fluks ×2 **dan** ikutan ×2 ⇒ $N^2$" | Hitung $L$; hitung ε | 17 |
| L4 | *GGL Gerak $\varepsilon=Blv$* (8′) | Rel-U + kawat geser; slider $v,B,l$; vektor $\vec v\times\vec B$ muncul saat diseret | Hitung ε; ujung potensial tinggi | 18 |
| L5 | *Rangkaian tertutup & audit daya* (7′) | Toggle putus/tertutup + slider $R$; sankey $Fv=I^2R$ | Hitung $I$; cek daya | 18, 20 |
| L6 | *Gaya antar kawat sejajar* (9′) | Dua kawat, toggle arus, slider jarak/panjang; banner N/m | Hitung $I_2$; tarik vs tolak | 19 |
| L7 | *Trafo ideal & kekekalan daya* (8′) | Slider $N_s/N_p$; sankey 440 W di dua sisi | Hitung $V_s$; $I_s$ | 20 |

Opsional L8 *Mixed Review* (6′) mengacak keempat konteks.

### 4.4 Struktur soal interaktif

| Soal | Opsi (level naik; **kunci**) | Hint 1 → 2 → 3 | Feedback distraktor utama | Check-for-understanding |
|---|---|---|---|---|
| 17 | A 2,51 mV · **B 50,3 mV, menentang kenaikan** · C 50,3 mV searah · D $1{,}01\times10^{-4}$ V | rumus ε=−LΔI/Δt → hitung L, N dikuadratkan → 2,513 mH × 20 A/s | A: 25 cm = 0,25 m · C: Lenz melawan perubahan, bukan arus · D: fluks pakai N, induktansi N² | Arus diturunkan 4→0? (50,3 mV, searah arus semula) |
| 18 | A 0,20 V; 0,040 A · **B 2,0 V; 0,40 A, Q→P, CCW** · C sama tapi CW · D 2,0 V; 10 A | apa yang berubah? luas→fluks → ε=Blv + v×B → 0,4×0,50×10=2,0 | A: 50 cm=0,50 m · C: medan induksi keluar ⇒ CCW · D: I=ε/R, bukan ε·R | $v$ digandakan? (ε,I,F ×2; daya ×4 = 3,2 W) |
| 19 | A 0,05 A bawah · **B 0,50 A bawah** · C 0,50 A atas · D 0,25 A bawah | "tolak" beri info apa? → $F/L=2\times10^{-7}I_1I_2/d$ → substitusi | A: 10 cm=0,10 m · C: searah=tarik · D: konstanta sudah $\mu_0/2\pi$ | Arus Q dibalik? (besar sama, jadi tarik) |
| 20 | A 550 V; 20 A · **B 550 V; 0,80 A** · C 22 V; 20 A · D 550 V; 4 A | k=5 → V∝N, I∝1/N → 440/550 | A: arus turun · C: itu step-down · D: daya primer 440 W | $N_s$ digandakan? (1100 V; 0,40 A) |

Tiap soal juga punya **tantangan prediksi arah** sebelum hitung (drag panah), pembahasan stepper 4–5 langkah, dan opsi "Lihat pembahasan" otomatis setelah 2× salah.

### 4.5 Mis-konsepsi & koreksi UI

| Mis-konsepsi | Koreksi |
|---|---|
| Φ besar ⇒ pasti ada ggl | Grafik Φ(t) + turunannya berdampingan; sorot zona "garis miring" |
| Lenz = lawan arus | Animasi medan induksi; prediksi panah sebelum angka |
| Solenoida pakai N, bukan N² | Slider N + teks "fluks ×N, ikutan ×N" |
| cm tidak dikonversi | Unit-check inline + tooltip analisis dimensi |
| ε=Blv tetap dipakai saat rangkaian putus | Toggle putus/tertutup: ε ada, I→0 |
| $\vec v\times\vec B$ tertukar | Tangan kanan 3D bisa diputar |
| $F$ vs $F/L$ (N vs N/m) | Banner satuan + slider panjang |
| Trafo: tegangan naik ⇒ arus naik | Sankey 440 W di dua sisi |
| Tanda minus ε dianggap nilai negatif | Legenda: minus = arah, besar = mutlak |

### 4.6 Assessment & pengulangan

Kriteria mastery per LO: **≥80% (min 4/5)**, maks **2 attempt per item**, dan 2 benar pada konteks berbeda. Item level 1 hitungan → level 2 arah → level 3 transfer. Ulang: **H+1** (5 item/3′), **H+3** (8 item mixed), **H+7** (12 item + 2 transfer), H+14 bila masih <80%. Mixed review: 50% lama, 30% near-transfer, 20% konteks baru. Gagal arah → otomatis diarahkan ke L2.

**Prompt forum:** (1) mengapa arus sekunder turun saat tegangan naik? (2) saat kawat berhenti sejenak, apakah ggl hilang? (3) mengapa N dikuadratkan pada induktansi? (4) soal 19 tertulis N, bukan N/m — bagaimana kamu memutus asumsi? (5) Lenz "melawan perubahan" di luar konteks kawat.

### 4.7 Metadata impor Odoo 20

Field: `chapter`, `slide_type` (`article|quiz`), `duration_min`, `difficulty`, `objectives`, `tag_ids` (dengan `tag_group`), `prerequisite_ids`, `soal` (`slide.question`/`slide.answer`). Kuis native hanya pilihan ganda; untuk hint, numerik, dan prediksi arah dipakai `akademi.problem`/`akademi.attempt`, lalu `slide.slide.partner.completed` ditandai setelah attempt berhasil.

Contoh ringkas (soal 18) — versi lengkap ada di draft kurikulum agen:

```json
{
  "chapter": "3. Induksi Elektromagnetik",
  "slide_type": "quiz",
  "duration_min": 8,
  "difficulty": "medium",
  "tag_group": "Kurikulum Namlah",
  "tag_ids": ["induksi", "ggl-gerak", "lenz", "nomor-18"],
  "prerequisite_ids": ["L1-fluks", "L2-lenz", "L4-ggl-gerak", "L5-ohm-daya"],
  "soal": {
    "id": "Q18",
    "stem": "Kawat PQ 50 cm digeser 10 m/s pada rel U dalam B=0,4 T masuk bidang, R=5 Ω. Tentukan ε, I, arah.",
    "options": [
      {"key":"A","text":"0,20 V; 0,040 A"},
      {"key":"B","text":"2,0 V; 0,40 A, Q→P (CCW)","correct":true},
      {"key":"C","text":"2,0 V; 0,40 A, P→Q (CW)"},
      {"key":"D","text":"2,0 V; 10 A"}
    ],
    "hints": ["Apa yang berubah? Luas → fluks.", "ε = B l v; arah dari v×B.", "0,4×0,50×10 = 2,0 V; I = 2/5 = 0,40 A."],
    "feedback": {"A":"50 cm = 0,50 m.","C":"Fluks masuk naik ⇒ medan induksi keluar ⇒ CCW.","D":"I = ε/R, bukan ε·R."},
    "solution_steps": ["l = 0,50 m","ε = 2,0 V","arah v×B ke atas, CCW","I = 0,40 A","cek: 0,80 W = I²R"],
    "cfu": {"question":"v digandakan?","answer":"ε dan I ×2; daya ×4 (3,2 W)."}
  }
}
```

---

## 5. Roadmap & delivery

### 5.1 Fase

| Fase | Durasi | Deliverable | Definition of done |
|---|---|---|---|
| **0 — Discovery/persiapan** | 1–2 minggu | Backup ICP `namlah.semut.synced.*` & `namlah.semut_academy.token_secret`; catat baseline 44/44 + 72 tes; keputusan §7 | 7 keputusan ditandatangani; versi & DB terkunci; rollback ICP siap |
| **1 — Multi-origin bridge** | 1–2 minggu | (a) Perbaiki drift Odoo 20: fallback `set_param` → `set_str` di `_icp_set()`, uji 44/44. (b) `CORS_ORIGIN` → daftar dari ICP `namlah.semut_academy.allowed_origins` (default belajar + akademi) pada **kedua** route; tambah origin akademi ke `namlah.security.allowed_origins`. (c) Token `uid:exp[:aud]` + `client='akademi'` (format lama tetap valid). (d) Refactor `sync()` ke tabel handler dengan alias: `lesson→lesson_completed`, `song`, `badge`, `quiz_answered` (karma bila benar), `course_mastered`, `forum_post` (tanpa duplikat `forum.post`). (e) Idempotensi `kind:id` + lock per uid; rate limit `/login`; opsional `GET /profile`. (f) Bump manifest `20.0.1.0.0 → 20.0.2.0.0`, tambah depends `website_slides, website_forum`, regenerasi VERSIONS.md (41 baris, tanpa BOM) | Q1–Q9 lolos; payload lama `lesson/song/badge` memberi respons identik; kedua frontend smoke test; tidak ada rotasi secret; 44/44 & 72/72 tetap |
| **2 — MVP interaktif** | 3–4 minggu | `akademi_core` + `akademi_api` (controller Odoo), `seed_akademi_pilot.py`, 7 lesson + 4 soal, feedback/hint, progres → karma via bridge, forum native | Alur siswa end-to-end; angka tervalidasi; LCP mobile <2,5 s; deny-by-default hijau |
| **3 — Forum & gamification** | 2–3 minggu | Thread per soal lewat `forum.post`, badge/mastery, notifikasi ringan, moderasi, SM-2 | Siswa bisa bertanya dari soal dan kembali; badge sekali; spam guard aktif |
| **4 — Scale** | 2–3 minggu + maintenance | Pindah controller → BFF `akademi-bff` bila perlu, CDN, backup-restore rehearsal, monitoring, onboarding 2 guru | 100 concurrent stabil (p95 <500 ms), restore terbukti, 1 kelas pilot D7 |

Kritikal path: 0 → 1 → 2 → 3 → 4. UX dan kurikulum berjalan paralel, publish menunggu fase 1.

**Urutan migrasi aman (fase 0–1):**
1. Backup DB `nml`, ICP `namlah.semut.synced.*`, dan `namlah.semut_academy.token_secret`; catat baseline 44/44 + `verify_namlah_portal.cjs`.
2. Perbaiki drift `set_param` → `set_str` di `_icp_set()` bridge, uji ulang 44/44.
3. Isi dua allowlist dengan origin belajar **dan** akademi; uji preflight dua origin + 403 untuk origin asing (flag `namlah.security.origin_check_enabled` tetap aktif).
4. Upgrade bridge ke `20.0.2.0.0` (aud + handler + `kind:id` + rate limit). Kontrak lama harus identik: `{ok, karmaAwarded, badgesGranted, totalKarma}`.
5. Baru setelah hijau: tambah `akademi.problem`/`akademi.attempt`, ACL, badge baru, dan kind event baru — semuanya aditif, tanpa mengubah key ICP lama.
6. Jalankan `scripts/check_deny_by_default.py`, perbarui `scripts/api_route_inventory.json` bila ada route baru, lalu 44/44 + portal lagi.
7. Bridge menerima `client='akademi'` untuk kompatibilitas kontrak; frontend akademi tetap login dengan akun Odoo native. Belajar memakai default `semut` sehingga **tidak perlu deploy ulang**.

Rollback: revert file + `-u semut_academy_bridge`, data lama tetap terbaca karena key ICP dan kontrak endpoint tidak berubah.

### 5.2 Struktur dokumen & kode

**Riwayat** — struktur saat dokumen ini disusun; mirror `namlah-work/` sudah
**dihapus 28 Nov 2026** (commit `24f3c7a`). Struktur aktif ada di root repo
(`Docs/`, `namlah-odoo-addons/`, `apps/`, `packages/`, `scripts/`).

```text
namlah-work/   ← RIWAYAT (sudah dihapus; bukan path aktif)
├─ Docs/akademi/                 ← dokumen (pola Docs/menus, Docs/layar)
│  ├─ README.md
│  ├─ RENCANA-AKADEMI-LOKAL.md   ← dokumen ini
│  ├─ INTEGRASI-BRIDGE.md
│  ├─ QA-MATRIX.md
│  └─ RISK-REGISTER.md
├─ Docs/VERSIONS.md              ← satu-satunya sumber versi modul
└─ namlah-odoo-addons/
   ├─ semut_academy_bridge/      ← satu-satunya kode yang disentuh Fase 0/1
   └─ akademi_core/, akademi_api/ ← Fase 2 (versi 20.0.1.0.0)
```

Riwayat keputusan lama: folder baru di root tidak disarankan karena `namlah-work`
saat itu sudah work tree/git sendiri; memisahkan dokumen akan memecah kepemilikan
dan regenerasi VERSIONS.md. Setelah mirror dihapus, dokumen dan kode berada di
struktur root aktif; lihat catatan di [`../README.md`](../README.md).

### 5.3 Content authoring pipeline

`JSON/Markdown soal → validate (CI) → import Odoo → review guru → publish`.

- Skema `schemas/soal.schema.json`: `id` `^fis-ind-\d{3}$` unik, `tipe` `choice|numeric`, `answer` + `unit` dari daftar SI (`V, T, Wb, A, Ω`), `tolerance` 0,5–5%, `image.alt_text` ≥10 karakter, persis satu jawaban benar, desimal pakai titik, `source` wajib.
- CI: checksum `prompt+answer` unik, tabrakan id production, alt text, 4 soal terhitung, diff punya reviewer.
- Import dengan `external_id` sebagai kunci idempoten; status awal `draft`; guru approve → `publish`; revisi = versi baru, rollback = kembali ke `draft`. Event `content_published` tercatat.

### 5.4 QA wajib

| # | Skenario | Ekspektasi |
|---|---|---|
| Q1 | Sync event sama 2× lalu 3× dengan `totalXp` beda; dua kind ber-`id` sama | `karmaAwarded` sekali per `kind:id`; 1 baris `karma.tracking`; badge tidak dobel; key lama `lessons/songs/badges` tetap terbaca |
| Q2 | Dua sync paralel untuk uid sama | Lock atomik; tidak double award; ICP tetap JSON valid |
| Q3 | Preflight `OPTIONS` dari kedua origin | 204, `Access-Control-Allow-Origin` = origin diminta (bukan `*`); origin ketiga ditolak |
| Q4 | POST nyata dari kedua origin | Lolos `origin_allowed()`; flag origin check tetap aktif |
| Q5 | Token expired/tamper; token format lama `uid:exp`; token aud `akademi` dipakai `belajar` | 401 untuk yang invalid; token lama **masih valid** (tanpa rotasi secret); aud salah ditolak; `client='akademi'` lolos di origin akademi |
| Q6 | Duplikat & `occurredAt` mundur | First-seen-wins, duplikat no-op + history audit |
| Q7 | `totalKarma` pada respons | Nilai final setelah tracking, bukan stale |
| Q8 | Regresi | `verify_namlah_api.cjs` 44/44; Wave 1–3 72/72; deny-by-default hijau; seed idempoten |
| Q9 | Payload lama & brute-force PIN | Respons `{ok, karmaAwarded, badgesGranted, totalKarma}` identik untuk `lesson/song/badge`; 5 PIN salah → 429 + `Retry-After` |
| TC fisika | Jawaban 17–20 + satuan + arah | 50,3 mV · 2,0 V/0,40 A CCW · 0,50 A bawah · 550 V/0,80 A; salah satuan ≠ salah hitung |
| TC a11y | Keyboard + screen reader pada diagram | Fokus terlihat, `alt_text` terbaca, kontras ≥4,5:1 |
| TC mobile | 3G simulated | LCP <2,5 s, payload awal <150 KB, 0 attempt hilang saat offline |

Gate rilis: Q1–Q8 **sebelum** origin akademi aktif di produksi.

### 5.5 Telemetry & KPI

Envelope: `event_id, event_name, occurred_at, user_id (hash), session_id, lesson_id, schema_version, payload`. Event: `user_signed_up`, `lesson_started`, `lesson_opened`, `answer_submitted`, `answer_checked`, `hint_viewed`, `retry_started`, `lesson_completed`, `skill_mastered`, `badge_earned`, `forum_thread_created`, `forum_reply_created`, `content_published`, `telemetry_sync_failed`.

| Metrik | Definisi |
|---|---|
| Activation | signup + `lesson_started` dalam 24 jam ÷ signup |
| First-answer time | median detik `lesson_started` → `answer_submitted` pertama |
| Completion | `lesson_completed` ÷ `lesson_started` |
| Mastery | ≥80% benar pada 2 attempt terakhir per `skill_id` |
| Retry rate | `retry_started` ÷ jawaban salah |
| Forum participation | siswa dengan topik/balasan ÷ siswa aktif |
| Retensi D7 | aktif kembali hari ke-7 ÷ kohort hari ke-0 |

Hipotesis awal: activation ≥60%, completion ≥70%, D7 ≥25%, first-try accuracy 55–75% (zona proximal) — ditetapkan ulang setelah pilot.

### 5.6 Risiko utama

| Risiko | Mitigasi |
|---|---|
| **Perubahan memutus Semut Academy yang sudah jalan** (prob. sedang, dampak tinggi) | Flag `namlah.semut_academy.multi_origin_enabled` default lama; allowlist **ditambah**, bukan diganti; jangan rotasi secret; backup ICP; rollback revert ICP + `-u` ke 20.0.1.0.0; canary di DB `nml` |
| Versi Odoo beda / manifest BOM | Kunci versi di dokumen; pin image; cek byte `EF BB BF`; regenerasi VERSIONS.md |
| Forum native kaku untuk thread-per-soal | Tag + adapter, bukan fork forum |
| Konten fisika salah satuan/tanda | Daftar satuan di skema, CI, tanda tangan reviewer guru |
| HP lemah / bandwidth | Aset <150 KB, SVG, mode teks-ringan, CDN |
| PII di telemetry | UUID pseudonim, consent, retensi 90 hari |
| Siswa berbagi jawaban | Varian soal, skor berbasis mastery + retry, anti-cheat dasar |
| Reviewer guru bottleneck | Batch review 4 soal, SLA 2 hari, reviewer cadangan |

### 5.7 Estimasi (hari-orang, tim kecil, 100–500 siswa)

Backend/Odoo 25–40 · Frontend 15–25 · UX 8–12 · Reviewer konten 6–10 · QA 10–15 · DevOps 5–8. Biaya bulanan relatif: VM Odoo+DB (terbesar) · object storage/CDN · backup offsite · observability · email · domain/sertifikat. Turunkan dengan cache halaman lesson dan sampling telemetry.

---

## 6. Status keputusan sebelum Fase 1

| # | Keputusan | Status (27 Nov 2026) |
|---|---|---|
| 1 | Addon dipasang di DB `nml` yang sudah ada | **Dikonfirmasi** — tanpa database baru |
| 2 | Akun siswa | **Dikonfirmasi** — akun Odoo native; SSO bridge bukan jalur login akademi |
| 3 | Target konkurensi puncak | **Dikonfirmasi** — < 100 pengguna; target p95 < 300 ms tetap dijaga |
| 4 | Hosting | **Dikonfirmasi** — ikut hosting Odoo existing; dua allowlist origin diperbarui |
| 5 | Penunjukan guru reviewer dan admin Odoo | **Terbuka — blocker publish** |
| 6 | Versi & deploy Odoo persis; lokasi dan retensi telemetry | Terbuka |
| 7 | Bahasa & terminologi: Bahasa Indonesia, "GGL", "fluks", "induksi", "karma" | Dikonfirmasi oleh dokumentasi kurikulum |
| 8 | Akun `belajar.lokal.or.id` dipakai ulang atau dipisah; kebutuhan sandbox `akademi-judge` | Terbuka; tidak mengubah keputusan akun Odoo native untuk akademi |

---

## 7. Langkah berikutnya yang disarankan

1. Jawab 7 keputusan di atas, terutama DB `nml` vs DB baru dan apakah akun Semut Academy dipakai ulang.
2. Setelah itu, mulai **Fase 0**: backup ICP + catat baseline tes, lalu Fase 1 (multi-origin bridge) dengan Q1–Q8 sebagai gate.
3. Paralel: finalisasi 7 micro-lesson dan JSON 4 soal memakai skema `soal.schema.json`, lalu review guru sebelum publish.
