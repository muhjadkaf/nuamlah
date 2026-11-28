# Kontrak Implementasi Namlah Akademi — v1.0.0

> Disusun 27 Nov 2026. Mengikat semua agen implementasi. Sumber: `RENCANA-AKADEMI-LOKAL.md`, `KURIKULUM-MULTI-COURSE.md`, `TEMPLATE-KANONIK.md` v1.0.0, `VALIDASI-QA.md`, dan keputusan pemilik proyek 27 Nov 2026.
>
> **Keputusan penting:** DB `nml` existing · hosting Odoo existing · **akun Odoo native** (bukan SSO bridge) · <100 konkuren · reviewer belum ditunjuk ⇒ **flag publish produksi mati**, semua konten `draft`.

---

## 1. Prinsip implementasi

1. Odoo tetap **source of truth**. `slide.channel` = course, `slide.slide.is_category=True` = chapter, `slide.slide` = lesson, `forum.forum`/`forum.post` = diskusi, `gamification` = karma/badge.
2. Satu konsep punya satu `home_course`. Lesson review di course lain tidak menaikkan mastery permanen.
3. `akademi.attempt` **append-only**; koreksi = baris/event baru. `Idempotency-Key` UUID v4 → respons lama, bukan error.
4. `answer_key_json` **server-only** (`akademi.group_teacher` / `base.group_system`), tidak pernah masuk payload publik, log, atau forum.
5. Satu angka gamification: **karma Odoo**. Tidak ada field bernama `xp`, `xp_local`, `xpLocal`, `local_xp`, `score_local`.
6. Template v1.0.0 beku. Inovasi hanya lewat field `x-*` (minor) atau versi mayor dengan migrator + dual-read 30 hari.
7. Publish dikunci oleh `namlah.akademi.publish_enabled = False` sampai reviewer ditunjuk. Seed hanya membuat `draft`.

---

## 2. Layout modul & kepemilikan file

| Modul / area | Pemilik | File |
|---|---|---|
| Bridge | Agen `bridge` | `namlah-odoo-addons/semut_academy_bridge/**` (termasuk `models/`, `tests/`, manifest) |
| Model & ACL | Agen `models` | `namlah-odoo-addons/akademi_core/models/*.py`, `security/**`, `data/**` |
| Service gate | Agen `gate` | `namlah-odoo-addons/akademi_core/services/gate.py` |
| API | Agen `api` | `namlah-odoo-addons/akademi_core/controllers/api.py` |
| UI/portal | Agen `ui` | `namlah-odoo-addons/akademi_core/views/**`, `static/**`, `controllers/portal.py` |
| Seed & validator | Agen `content` | `namlah-odoo-addons/akademi_core/scripts/**`, `content/**`, `tools/**`, `tests/test_content*.py` |
| QA & docs | Agen `qa` | `scripts/qa/**`, `scripts/tests/**`, `scripts/api_route_inventory.json`, `Docs/akademi/IMPLEMENTASI.md`, `namlah-odoo-addons/verify_semut_academy_bridge.cjs` |
| Kerangka & sinkronisasi | Koordinator | `akademi_core/__manifest__.py`, `akademi_core/__init__.py`, `akademi_core/hooks.py`, `*/__init__.py`, `Docs/VERSIONS.md`; **riwayat:** dulu ada salinan mirror `namlah-work` (sudah dihapus 28 Nov 2026) |

Aturan: satu agen tidak boleh mengubah file milik agen lain. Koordinator sudah membuat kerangka berisi stub; agen mengganti **hanya** file miliknya. Bila butuh perubahan lintas batas, kirim permintaan ke koordinator. Semua agen bekerja di checkout utama (path mesin saat penulisan: `/home/mintbag/Desktop/NUAMLAH`). **Riwayat:** dulu ada mirror `namlah-work/` dan aturannya adalah jangan menyentuhnya (perubahan ebook milik user); mirror itu **sudah dihapus 28 Nov 2026** (commit `24f3c7a`; lihat [`../README.md`](../README.md)), jadi aturan lama hanya catatan historis. Tetap jangan menyentuh `odoo-data/`/`toko-alkaf/`.

---

## 3. Model kanonik

### 3.1 `akademi.problem`
`_name = 'akademi.problem'`, `_order = 'code'`

| Field | Tipe | Aturan |
|---|---|---|
| `name` | Char(255), required | Judul tampil |
| `code` | Char(32), required, unique | `PHY-03-Q18`, `MTH-01-C2-L03-Q1` |
| `slide_id` | Many2one `slide.slide`, optional | Lesson pemilik |
| `course_id` | Many2one `slide.channel`, related `slide_id.channel_id`, store | Course pemilik |
| `concept` | Char(64), required | Key konsep kanonik, mis. `I2`, `B3`, `M2` |
| `home_course_id` | Many2one `slide.channel`, optional | Pemilik mastery; null ⇒ `course_id` |
| `review_only` | Boolean, default False | True ⇒ `mastery_delta = 0` |
| `type` | Selection | `mcq`, `numeric_unit`, `direction`, `order`, `select_two`, `find_error`, `short_reasoning`, `sim_param` |
| `stem_html` | Html, required | Pertanyaan aman (sanitized) |
| `choices_json` | Text | JSON array opsi; kosong untuk numerik |
| `answer_key_json` | Text, **server-only** | `{value, unit, tolerance, direction, rationale}` |
| `explanation_html` | Html | Stepper 3–5 langkah |
| `feedback_map_json` | Text | `correct`, `near`, `wrong_unit`, `wrong_sign`, `wrong_concept`, `skip` |
| `hints_json` | Text | JSON array of 3 arrays |
| `difficulty` | Integer 1–5 | default 2 |
| `variant_seed` | Char(64) | Hash `prompt + answer`; unik per varian |
| `prerequisites_json` | Text | JSON list kode lesson/konsep |
| `mastery_weight` | Float, 0.5–2.0 | default 1.0 |
| `template_version` | Char(16), default `1.0.0` | Konstanta |
| `unit` | Char(32) | Satuan tampilan |
| `active` | Boolean, default True | False ⇒ `draft` |

Constraint: `code` unik; `type` ⊂ 8 nilai; `difficulty` 1–5; `template_version == '1.0.0'`.

### 3.2 `akademi.attempt`
`_name = 'akademi.attempt'`, append-only.

| Field | Tipe | Aturan |
|---|---|---|
| `problem_id` | Many2one `akademi.problem`, required, ondelete restrict | — |
| `user_id` | Many2one `res.users`, optional | Portal user Odoo |
| `guest_uuid` | Char(64), optional | Claim saat login |
| `attempt_uuid` | Char(64), unique, required | UUID v4 = `Idempotency-Key` |
| `event_uid` | Char(128), unique, required | Envelope telemetri |
| `session_uuid` | Char(64) | Dari `/lessons/{id}/start` |
| `answer_json` | Text | Jawaban + `confidence` 1–5 + `hint_level` 0–3 |
| `is_correct` | Boolean | Dihitung server |
| `score` | Float 0–1 | 1 / 0.7 / 0.5 / 0.3 / 0 |
| `feedback_json` | Text | reason-first |
| `duration_ms` | Integer | `< 300` ditolak |
| `occurred_at` | Datetime | UTC `Z` |
| `karma_awarded` | Integer | +20/+10/+5/−5, min 0 |
| `mastery_delta` | Float | 0 bila `review_only` |

`unlink` dan `write` diblokir untuk peran non-admin; koreksi memakai baris baru bertanda `correction_of`.

### 3.3 `akademi.mastery`
`_name = 'akademi.mastery'`, unique `(user_id, course_id, concept)`.

`mastery` Float 0–1 · `ease_factor` Float default 2.5 · `interval_days` Integer · `next_review_at` Datetime · `last_review_at` Datetime · `provisional` Boolean · `source` Selection `attempt|placement|manual` · `review_only` Boolean · `home_course_id` Many2one.

Rumus: `m = Σ(wᵢ·scoreᵢ)/Σwᵢ`; `m_eff = m * 2 ** (−Δ/30)`; jadwal H+1/H+3/H+7/H+14. `placement` hanya `provisional`, divvalidasi H+1, tidak boleh dipakai sertifikat.

### 3.4 `akademi.prerequisite`
`_name = 'akademi.prerequisite'`, unique `(course_id, required_course_id, required_lesson_id)`.

`course_id` (target `slide.channel`) · `required_course_id` / `required_lesson_id` (salah satu wajib) · `kind` Selection `hard|soft` · `min_mastery` Float default 0.80 · `active` Boolean · `code` Char unik. Self-edge dan cycle ditolak. Edge ke course `arsip` dinonaktifkan dan memicu waiver.

### 3.5 `akademi.gate.waiver`
`_name = 'akademi.gate.waiver'`: `user_id`, `course_id`, `reason` (`ARCHIVED_PREREQUISITE`, `MANUAL`), `approver_id`, `active`, `note`.

---

## 4. Kontrak API

Prefix `/api/akademi/v1/`. Autentikasi = sesi portal Odoo; bridge token hanya untuk `belajar.lokal.or.id`.

| Method | Path | Respons kunci |
|---|---|---|
| GET | `/courses?tag=&page=` | `id, code, name, cover_url, progress, lesson_count` |
| GET | `/courses/{id}/tree` | `{version, sections:[{id, lessons:[{id,type,status,lock,reason}]}]}` |
| GET | `/curriculum/tree?include=prerequisites` | alias lintas course; `{courses:[{code, edges[], chapters[]}], version}` |
| GET | `/lessons/{id}` | HTML aman + `problems[]` (tanpa kunci) + `etag` |
| POST | `/lessons/{id}/start` | `{session_uuid, server_ts}` |
| POST | `/problems/{id}/attempts` | Header `Idempotency-Key`; body `{session_uuid, answer, confidence, duration_ms, occurred_at}` → `{correct, score, feedback_html, karma_awarded, mastery_delta}` |
| POST | `/lessons/{id}/complete` | `{completed, completion_rate, certificate_url|null}` |
| GET | `/me/progress`, `/me/mastery` | Agregat pengguna |
| GET/POST | `/forum/threads`, `/forum/posts` | Adapter `forum.post` |
| POST | `/diagnostics/placement` | `{attempt_uuid, placement, skip[], mastery_estimates, hard_gate, remediation[]}` |
| GET | `/remediation/recommendations?course_id=&concept=` | `[{lesson_id, reason, est_min, priority, satisfies}]` |

Aturan:
- Hard gate → `403 {code:'PREREQUISITE_UNMET', reason, recommendations}` untuk attempt/complete/certificate.
- Soft gate → boleh attempt, banner tampil, mastery tidak dipromosikan.
- Frontend tidak pernah menghitung `lock`; semua dari server.
- `answer_key_json` tidak pernah diserialisasi ke response publik.

---

## 5. Flag & konfigurasi

| ICP key | Default | Arti |
|---|---|---|
| `namlah.semut_academy.allowed_origins` | `https://belajar.lokal.or.id,https://akademi.lokal.or.id` | CORS dua route bridge |
| `namlah.security.allowed_origins` | sama | Guard `origin_allowed()` / `_csrf_guard` |
| `namlah.security.origin_check_enabled` | `True` | Deny-by-default origin asing |
| `namlah.semut_academy.multi_origin_enabled` | `True` | Aktifkan `aud = semut|akademi` |
| `namlah.akademi.cross_course_prereq_enabled` | `True` | Izinkan publish prasyarat lintas course |
| `namlah.akademi.publish_enabled` | **`False`** | Gate publish; hanya reviewer + admin boleh aktifkan |

Secret `namlah.semut_academy.token_secret` **tidak dirotasi**.

---

## 6. Angka kanonik (tidak boleh diganti)

- 17: `N=500`, `A=2×10⁻³ m²`, `ℓ=25 cm`, `ΔI/Δt=20 A/s` → `L=2,513×10⁻³ H`, `ε=50,3 mV`, menentang kenaikan arus.
- 18: `ℓ=50 cm`, `v=10 m/s`, `B=0,4 T`, `R=5 Ω` → `ε=2,0 V`, `I=0,40 A`, `Q→P`/CCW, audit `0,80 W`.
- 19: `I_P=0,4 A` ke atas, `d=10 cm`, `F/L=4×10⁻⁷ N/m`, tolak → `I_Q=0,50 A ke bawah`.
- 20: `N_p=400`, `N_s=2000`, `V_p=110 V`, `I_p=4 A` → `k=5`, `V_s=550 V`, `I_s=0,80 A`, `440 W`.

Satuan kunci: `W` untuk daya, `J` untuk energi; `V·A`/`V·A·s` hanya catatan pembahasan.

---

## 7. Gate teknis sebelum publish

`44/44` API lama · `72/72` Wave 1–3 · `check_deny_by_default.py --enforce` · CORS dua origin (OPTIONS + POST, origin ketiga 403) · Q1–Q9 · `check_units` · `alt_text` · `answer_key` server-only · tanda tangan reviewer + admin. Karena reviewer belum ada, **semua gate teknis boleh hijau tetapi publish tetap ditahan**.
