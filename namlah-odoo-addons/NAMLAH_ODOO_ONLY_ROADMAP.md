# Rencana Migrasi Namlah Ã¢â€ â€™ Odoo-Only (tanpa Next.js/Vercel)

Tujuan: seluruh sistem berjalan dalam satu server + satu framework = **Odoo 20 Community**
(modul `namlah_*`). Dokumen ini merangkum progres Phase 1 yang sudah jadi + peta jalan sisa.

## Arsitektur target

```
Flutter apps Ã¢â€â‚¬Ã¢â€â‚¬HTTP JSONÃ¢â€â‚¬Ã¢â€â‚¬Ã¢â€“Âº Odoo (namlah_api) Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€“Âº PostgreSQL (namlah_* + core Odoo)
PWA web (OWL/QWeb portal) Ã¢â€â‚¬Ã¢â€â‚¬same hostÃ¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€“Âº Odoo
Next.js/Vercel Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€“Âº DIHAPUS di akhir
```

Pola tulis mengikuti bridge SaaS saat ini: **service identity (admin uid 2) mengeksekusi
write**, identitas asli actor tersimpan di `x_namlah_*` + chatter (`mail.mt_note`).
Auth model: sesi Odoo native (cookie `session_id`), PIN fallback sebagai sesi API-only.

Status Fase 2: **SEMUA 79 route Next.js sudah terport ke namlah_api** (diverifikasi 18 Nov 2026):
`verify_namlah_api.cjs` menjalankan 43 skenario terhadap Odoo :8069 (login member/kurir/kasir/ratu,
gate role, POST-only vs GET, dashboard/koloni kontrak role=admin) — **43/43 LULUS**.
Data pilot diperbaiki: partner SMT-KURIR-LOCAL role umkm -> kurir.
Catatan: `/api/forum/*` = 501 (Odoo Enterprise), `/api/dashboard/koloni` mewajibkan ?role=admin
(sesuai kontrak Next.js), transport/service & projects/from-template & semut/verify = POST-only.

## Phase 1 Ã¢â‚¬â€ Ã¢Å“â€¦ SELESAI (rilis ini)

Modul `namlah_api` (controllers JSON, auth per-endpoint, tanpa middleware terpisah):

| Endpoint | Status | Uji |
|---|---|---|
| `POST /api/auth/login` (identifier: email/login, HP, Semut-ID Ã‚Â· password **atau** PIN) | Ã¢Å“â€¦ | curl Ã¢Å“â€œ |
| `GET  /api/auth/session` | Ã¢Å“â€¦ | curl Ã¢Å“â€œ |
| `POST /api/auth/logout` | Ã¢Å“â€¦ | curl Ã¢Å“â€œ |
| `GET|POST /api/auth/identity` (identitas + ganti role aktif) | Ã¢Å“â€¦ | curl Ã¢Å“â€œ |
| `GET  /api/driver/jobs` (list + summary) | Ã¢Å“â€¦ | curl Ã¢Å“â€œ |
| `POST /api/driver/jobs/<id>/accept` (guard 409, assign, chatter) | Ã¢Å“â€¦ | curl Ã¢Å“â€œ |
| `POST /api/driver/jobs/<id>/complete` (proof=submitted, fold stage, chatter) | Ã¢Å“â€¦ | curl Ã¢Å“â€œ |
| `GET  /api/odoo/health` | Ã¢Å“â€¦ | curl Ã¢Å“â€œ |

Endpoint di atas diuji dengan dataset pilot lokal (`seed_driver_pilot.cjs`):
kurir portal uid 5, koloni `koloni_localpilot`, project `driver_jobs` + 3 stage OHM.

## Phase 2 Ã¢â‚¬â€ API gateway sisa (~46 route)

Pengelompokan berdasarkan domain + prioritas pemakaian (mobile driver/customer dulu):

1. **Driver/Misi** Ã¢â‚¬â€ Ã¢Å“â€¦ SELESAI: `/api/driver/jobs` (+`/accept`,`/complete`), `/api/tasks/<id>/status`
   (PATCH), `/api/tasks/<id>/proof` (POST), `/api/koloni/kanban` (GET), `/api/dashboard/koloni`,
   `/api/ratu/dashboard`, `/api/activity` (GET|POST), `/api/activity/koloni`.
2. **Auth & akun** Ã¢â‚¬â€ Ã¢Å“â€¦ SELESAI: `/api/auth/pin` (GET/POST/DELETE), `/api/auth/change-password`,
   `/api/auth/sapaan` (GET/POST/DELETE), `/api/semut/verify`. Belum: `/api/semut/avatar`.
3. **Kasir & order** Ã¢â‚¬â€ Ã¢Å“â€¦ SELESAI: `/api/cashier/orders` (GET+POST, idempotent), `/api/orders/mine`.
   `/api/checkout` SELESAI (14 Nov 2026, mesin native: SO company-konsisten + pricelist siang/malam otomatis + Xendit/COD — lihat Docs §10-11). Sisa: `/api/buyers*`, `/api/catalog/*`.
4. **Partner** Ã¢â‚¬â€ Ã¢Å“â€¦ SELESAI: `/api/partners/search|surveyors|locations` (GET+POST).
5. **Produk/UMKM** Ã¢â‚¬â€ belum: `/api/umkm/onboard|products|store|store/create|store/location|map-points`,
   `/api/products/submissions/*`, `/api/products/[odooId]/gallery|reviews*`.
6. **Koloni & jejaring** Ã¢â‚¬â€ belum: `/api/colonies*`, `/api/koloni/create` Ã¢Å“â€¦, `/api/koloni/joinable|cities|network|mega-picks`.
7. **Sosial & konten** Ã¢â‚¬â€ Ã¢Å“â€¦ SELESAI: `/api/social/contacts|messages|comments|unread`. Belum: `/api/blog/posts`, `/api/forum/*`, `/api/cs/contacts`.
8. **Ratu & tugas** Ã¢â‚¬â€ Ã¢Å“â€¦ SELESAI: `/api/roles*` (listÃ‚Â·applyÃ‚Â·approveÃ‚Â·cancelÃ‚Â·revokeÃ‚Â·decide), `/api/ratu/dashboard`.
   Belum: `/api/ratu/photo-tasks*`, `/api/survey/photo-tasks*`, `/api/transport/service`,
   `/api/projects/from-template`, `/api/compare/product/[id]`.
9. **Meta** Ã¢â‚¬â€ `/api/odoo/health` Ã¢Å“â€¦; belum: `/api/odoo/schema-audit`, `/api/odoo/portal-login`.

Per route yang dipindahkan:
1. Reimplementasi controller Python (pola `namlah_api/controllers/`).
2. Reuse logic pengaju sebelumnya untuk urutan operasi, guard, dan bentuk JSON.
3. Uji kontrak dengan curl (skrip mirip `test_namlah_project.cjs`) sebelum lanjut route berikutnya.
4. Baru ditandai migrasi bila acceptance (per Ã‚Â§10 standar) lolos.

## Phase 3 Ã¢â‚¬â€ UI web/portal PWA (presentasi)

Next.js PWA (2 halaman + ~30 komponen `components/*Panel.tsx`) perlu diganti dengan
**Odoo portal/website + OWL**. Urutan realistis:

1. **Portal home + navigasi dasar Ã¢â‚¬â€ Ã¢Å“â€¦ SELESAI (modul `namlah_portal`, 20.0.1.0.0).**
   - `/namlah`: hero (sapaan, Semut-ID, koloni, role chips), menu kartu per-role,
     feed aktivitas koloni live (project.task + sale.order) server-render dari Odoo.
   - `/namlah/aktivitas`: feed penuh; `/namlah/segera-hadir?fitur=<nama>`: placeholder konsisten.
   - Login portal user (ratu/kurir/kasir pilot) terverifikasi 200 di ketiga rute.
   - Catatan teknis Odoo 20: `t-esc` **dihapus** di Odoo 20 Ã¢â‚¬â€ pakai `t-out`.
     `website` menggantikan header portal; xpath ke `ul#top_menu` tidak viable
     (link navbar "Namlah" ditangguhkan). Auth portal = `/web/login` (form password ada
     di DOM; hanya tidak tampil di accessiblity tree).
   - Backend login tetap `/web/login`; redirect default portal = `/my` (bawaan),
     tautan ke `/namlah` via kartu/profil belum ada di `/my`.
2. **Driver app Ã¢â€ â€™ `namlah_portal_driver` Ã¢â‚¬â€ Ã¢Å“â€¦ SELESAI (20.0.1.0.0).**
   - `/namlah/driver`: ringkasan (Menunggu/Diantar/Selesai + total ongkir),
     tab filter, kartu job (kind, fare, rute jemputÃ¢â€ â€™antar, penumpang, assignee).
   - `/namlah/driver/jobs/<id>`: detail + tombol **Ambil Job** (menunggu) /
     **Selesaikan** (diantar milik sendiri, textarea catatan) Ã¢â‚¬â€ form POST + CSRF.
   - Guard role kurir/driver/ratu/admin; member biasa Ã¢â€ â€™ 403 "Khusus Pengemudi".
   - Logika mirror `/api/driver/jobs*` (stage keys `driver_waiting|enroute|done`,
     assignment + chatter note). Job uji id 12 (antar es batu) sudah di-seed & flow
     AmbilÃ¢â€ â€™Selesai diverifikasi end-to-end via browser (MenungguÃ¢â€ â€™DiantarÃ¢â€ â€™Sampai).
   - Kartu "Driver" di `/namlah` kini link langsung ke `/namlah/driver`.
3. **Member katalog + checkout -> `namlah_portal_member` (20.0.2.0.0).**
   - `/namlah/katalog`, `/namlah/katalog/<id>`: grid & detail produk published/
     sell_on_lokalmart (koloni + mega/mitramart), pencarian server-side, tombol Beli.
   - `/namlah/keranjang`, `/namlah/keranjang/add|update|remove`: keranjang session
     (server-side, deep-copy — bug in-place mutation session memperlambat dirty-flag),
     harga selalu dibaca ulang dari Odoo.
   - `/namlah/checkout` -> `sale.order` (role member, partner=member, delivery child
     member, `client_order_ref` idempoten, `action_confirm`, ir.model.data guard),
     struk `/namlah/struk-member/<id>` + WA + print CSS.
   - `/namlah/pesanan`: riwayat pesanan sendiri.
   - Bug penting yang ditangkap: session Odoo 20 in-place mutation -> `is_dirty`
     tidak pernah True -> deep-copy session list selalu. Field `note` Odoo = HTML,
     struk parsing harus re.sub(r'<[^>]+>', '\n', note).
   - Terverifikasi end-to-end: order S00006/S00005 (note HTML OK, payment parse OK).

5. **Komunitas koloni -> `namlah_portal_komunitas` - SELESAI (20.0.1.0.0).**
   - PIN login portal Odoo native: `namlah_portal_auth` (20.0.1.1.0) — `/namlah/pin` login
     tanpa password (verif. PIN ke `ir.config_parameter namlah.pin.*`), `/namlah/auth/pin`
     untuk set/ubah PIN (memerlukan password). **12 Nov 2026 (selesai & terverifikasi):**
     `session_token` tidak pernah dihitung di jalur manual session sehingga portal
     login 303 -> /namlah 403 Access Denied (TypeError consteq str vs None di setiap request,
     bahkan rute public). Fix: `update_session_token(request.session, env)` dipanggil
     sebelum `save_session` (sama persis pola rotate internal Odoo). Verifikasi browser
     (origin localhost:8069, jar bersih): form /namlah/pin -> submit -> /namlah 200 "Halo,
     Member Pilot"; verifikasi curl: anonim /namlah/pin 200, member POST 303 ke /namlah,
     /namlah 200, /namlah/ratu (member) 403.
     **Catatan penting (dev/pilot):** cookie sesi rusak (session_token=null) dari sebelum fix
     membuat SEMUA rute 403 di origin tersebut (termasuk /namlah/pin & /web/login); recovery =
     clear cookie browser / browser baru. Tidak ada dampak pada akun yang login via password.
   - Ratu dashboard: `namlah_portal_ratu` (20.0.1.1.0) — `/namlah/ratu` metrics + kanban tasks
     + late tasks + validasi (existing x_namlah_* dari namlah_api dashboard).
     **12 Nov 2026 (bug kritis RBAC, selesai):** member biasa (role=member) bisa melihat
     dashboard Ratu penuh — guard `_guard()` mengembalikan (actor, errorMsg) tapi semua halaman
     hanya cek `if actor is None`, errorMsg diabaikan. Fix: semua halaman/route (GET + POST)
     cek `if error:` -> render forbidden 403 / redirect msg. Terverifikasi kedua arah:
     member -> "Akses Ditolak Hanya Ratu/Admin" (/namlah/ratu, /namlah/ratu/foto, /namlah/survey/foto);
     ratu.pilot -> dashboard penuh ("Halo, Ratu Pilot", 4 task aktif) + antrean foto;
     survey/foto tetap 403 untuk ratu (khusus Surveyor). Driver/Kasir sudah gated dengan benar.
   - Foto antrean: `/namlah/ratu/foto` (approve/reject + decision buttons) &
     `/namlah/survey/foto` (submit foto base64) untuk role ratu/surveyor.
   - Semua guest/ACLs sudah terpasang; verifikasi browser: lihat card Ratu & Surveyor.

   - `/namlah/komunitas` (Kabar Koloni): feed artikel blog Odoo (published) + komentar per artikel.
     Blog seed: "SOP Pilot: Cara Kirim Barang" (published) + "Rapat Koloni: Program Gotong Royong".
   - `/namlah/komunitas/kabar/<id>`: baca artikel + form komentar (x_namlah.article.comment, mirror ke chatter).
   - `/namlah/komunitas/anggota`: direktori anggota koloni (role badge, cari nama/Semut-ID/peran).
   - `/namlah/komunitas/pesan`: daftar percakapan DM; `/pesan/<partner_id>`: thread + kirim pesan
     (x_namlah.chat.message, max 900 karakter).
   - Forum diskusi TIDAK tersedia di Community Edition (Enterprise-only, /api/forum/* -> 501) —
     sengaja diganti tiga fitur di atas (Kabar + Fakta + Pesan).
   - Kartu "Komunitas" di /namlah sekarang live ke /namlah/komunitas.
   - Terverifikasi via browser sebagai member.pilot: feed, direktori, komentar, kirim DM semuanya 200/berhasil.
   - Pembersihan tambahan: partner yatim "Smoke Probe5" (id 19) & delivery partner "Bu Sari" (id 11) dihapus.

4. **Kasir posko -> `namlah_portal_kasir` - SELESAI (20.0.1.0.0).**
   - `/namlah/kasir`: ringkasan hari ini (transaksi + omzet) & 30 transaksi terakhir.
   - `/namlah/kasir/transaksi`: form transaksi cepat - pilih produk terbit
     (module `x_namlah.product.submission` published), multi-baris qty/harga,
     total otomatis (JS vanilla), pembayaran Tunai/QRIS/Transfer/Kartu,
     idempoten via `client_order_ref`.
   - POST -> `sale.order` dengan field `x_namlah_*` (role kasir) + delivery
     partner (parent = partner koloni) + project/task `cashier_transaction_flow` +
     chatter note; redirect ke `/namlah/kasir/struk/<id>`.
   - `/namlah/kasir/struk/<id>`: struk monospace (print CSS) + tombol
     Kirim WhatsApp (wa.me + teks struk ter-encode).
   - Guard role kasir/ratu/admin; Kurir/member -> 403 Khusus Kasir.
   - Bug Odoo 20 penting: default `methods` rute mencakup POST -> SEMUA rute GET
     modul portal kini eksplisit `methods=['GET']`.
   - Terverifikasi end-to-end via browser: order S00005 (2x Rp15.000 + 1x Rp10.000
     = Rp40.000, QRIS, field x_namlah terisi).

6. **Forum diskusi -> `website_forum` (modul bawaan Odoo 20 Community) - SELESAI.**
   - Install `website_forum` (LGPL-3; deps auth_signup/website_mail/website_profile semua installed).
   - Forum `Namlah Forum` (id 2, mode discussions, karma 0) + tag koloni (koloni_localpilot id 1).
   - Portal `namlah_portal_komunitas` rewritten ke forum native (server-rendered):
     `/namlah/komunitas/diskusi` -> daftar topik + buat topik; `/diskusi/post/<id>` -> thread + balasan.
   - API Odoo-native `namlah_api/controllers/forum_helpers.py`: `GET|POST /api/forum/posts` +
     `GET /api/forum/spaces` -> 44/44 verify.
   - Superapp `lib/odooBridge/forum.ts` + `forumSpaces.ts` rewritten ke forum native;
     service user `admin` tetap di grup default (ACL via 'Everyone' read / internal user group).
   - Forum kustom (x_namlah.forum.space/post) dihapus (file + tabel) — implementasi forum sendiri tidak ada lagi.
   - Bug kritis yang diperbaiki: menambahkan service account `admin` (uid 2) ke grup Namlah
     membuat Odoo melempar error 'Role / User' vs 'Role / Portal' eksklusif saat update modul.
     Dikembalikan; cukup ACL bawaan: 'Everyone' read forum, internal user group portal cukup (tidak sentuh nama).
   - Forum seed post: 'Selamat datang di Namlah Forum' (forum id 2).

7. **eLearning (website_slides, bawaan Odoo 20 Community) - SELESAI (aktivasi awal, 12 Nov 2026).**
   - Modul `website_slides` (2.7, LGPL) di-install; dependencies (portal_rating, website_mail,
     website_profile, digest, gamification) sudah terpasang. Menu "Courses" tampil otomatis di navbar.
   - 2 kursus awal di-seed via `seed_elearning_pilot.py` (idempoten; aman di-run ulang):
     * **Onboarding Wajib Semut Ratu** (id 2, visibility `connected` = hanya user terdaftar,
       enroll public) — 3 section, 5 artikel + kuis (5 soal, 10 XP): mengenal koloni, nilai/etika,
       tugas Ratu sehari-hari (validasi foto), standar produk terbit, kuis onboarding.
     * **Paket UMKM: Dari Ide ke Bisnis** (id 3, visibility `public`, enroll public, gratis) —
       4 section, 7 artikel + kuis (5 soal): gali ide, validasi 10 pembeli, pelanggan ideal &
       pesaing, HPP/margin/harga jual, berjualan di koloni & Lokalmart.
   - Tag kursus: grup "Kategori Namlah" (Onboarding, UMKM, Ide Bisnis, Koloni).
   - Terverifikasi di browser: anon -> /slides hanya menampilkan Paket UMKM; /slides/2 anon ->
     ditolak ("You do not have permission to access this course"); member.pilot login -> keduanya
     tampil, enroll Paket UMKM berhasil (slide.channel.partner id 3, joined), artikel & quiz
     terender lengkap.
   - Email partner pilot (member/kurir/kasir/surveyor/ratu/smt_budis) dilengkapi dari login masing-masing
     (banner "account does not have an email set up" hilang).
   - Catatan Odoo 20: tag kursus adalah model `slide.channel.tag` (bukan slide.tag) dan wajib
     `group_id` (slide.channel.tag.group); lesson URL = `/slides/slide/<seo>-<id>`; section =
     slide.slide is_category=True.
   - Nanti (fase integrasi role, belum): kelulusan kuis onboarding -> syarat sebelum peran
     Semut Ratu aktif; auto-enroll via enroll_group_ids; sertifikat; kursus UMKM lainnya
     (kasir/marketplace/photography) & promosi ke publik di luar koloni.

8. **eLearning terlihat di aktivitas koloni (portal + app + API) - SELESAI (12 Nov 2026).**
   - Portal feed (`namlah_portal` 20.0.1.1.0) `/namlah` home & `/namlah/aktivitas` (fragment
     `activity_feed` bersama): grup baru "eLearning" — yellow/gold item (icon graduation-cap)
     menampilkan: `{nama} bergabung kursus`, `{nama} menyelesaikan kursus`, `{nama} lulus kuis`
     (dibatasi 6 terbaru, dari `slide.channel.partner` + `slide.slide.partner` quiz, dibatasi
     partner koloni via `res.partner.x_namlah_koloni_code`).
   - API `/api/activity/koloni` (`namlah_api` 20.0.1.1.0): tambah key aditif `elearning` (array
     event, `kind`: course_joined | course_completed | quiz_passed) + `elearningCount`.
     `records` tetap berisi task/order — kontrak JSON tidak berubah; app perlu render key
     `elearning` bila ingin menampilkannya (follow-up Flutter).
   - Kanban app Aktivitas: project "Onboarding Koloni" (id 18, `x_namlah_koloni_code`
     `koloni_localpilot`, stages Baru/Berjalan/Selesai) + task "Selesaikan Onboarding Wajib
     Semut Ratu (eLearning) + Kuis" (id 38, project.task, user member.pilot, deskripsi: 3 langkah +
     link /slides/2). `/api/koloni/kanban` limit projects 5 -> 12 (task onboarding kini tampil
     di papan app). Seed: `seed_elearning_task_pilot.py` (idempoten).
   - Terverifikasi: member.pilot benar-benar enroll, membaca 7 artikel & LULUS kuis (10 XP) via
     browser — `member_status` flip ke `completed`; feed portal menampilkan semua milestone
     (join/complete/quiz) live; `/api/activity/koloni` -> elearningCount=3; kanban -> task 38 tampil;
     verify_namlah_api.cjs 44/44 PASS, verify_namlah_portal.cjs PASS.
   - Catatan: milestone join/apa stage saat ini derived dari `member_status` (current state,
     bukan event log) — bergabung tetap tampil walau sudah selesai; quiz pass dideteksi dari
     `slide.slide.partner.completed` dengan slide_type='quiz'.
   - Pelajaran penting: `Set-Content -Encoding UTF8` di PowerShell 5.1 menulis BOM ->
     manifest Odoo literal_eval gagal -> modul namlah_* langsung "not installable" & 500 di
     seluruh rute. Manifest dipulihkan tanpa BOM (periksa byte EF BB BF bila 500 massal lagi).

10. **Aplikasi Flutter merender aktivitas eLearning - SELESAI (12 Nov 2026).**
    - `namlah-mobile` (lib/): model baru `ElearningEvent` (kind: course_joined/completed/quiz_passed,
      semutId, updatedAt ISO), metode `ApiClient.fetchElearningMilestones()` (`GET /api/activity/koloni`,
      key `elearning`; toleran terhadap error -> list kosong), dan strip "BELAJAR DI KOLONI" di
      `AktivitasScreen` — kartu `_LearningCard` (ikon gold/green/deep per kind: BERGABUNG/SELESAI/LULUS KUIS,
      title, detail, waktu) dirender di atas papan kanban (paralel dengan fetchKanban via Future.wait).
    - Verifikasi: `flutter analyze` -> "No issues found". Data lewat LAN (http_interface=0.0.0.0 di
      odoo.conf — bind eksplisit atas persetujuan; Odoo kini terbuka di LAN terpercaya): kanban + kanban
      Onboarding Koloni tampil, `elearning` mengembalikan 6 record (Ratu Pilot + Member Pilot).
    - Catatan: strip tersembunyi saat tidak ada milestone; `/api/activity/koloni` tanpa sesi — hanya kolom
      publik dalam arti lain; jangan taruh data sensitif di sana.

9. **Gerbang wajib eLearning untuk peran Ratu (onboarding wajib) + auto-enroll - SELESAI (12 Nov 2026).**
   - Gate `Onboarding Wajib Semut Ratu` sekarang menegakkan SEBELUM akses fitur Ratu:
     `namlah_portal_ratu` (20.0.2.0.0) `_guard('ratu')` menolak 403 + tautan kursus sampai
     `slide.channel.partner.member_status == 'completed'` untuk partner actor. API
     `namlah_api` (20.0.2.0.0) `/api/ratu/dashboard` ikut ter-gate (403 JSON + pesan).
     Terverifikasi dua arah: sebelum lulus -> portal ditolak + API 403; setelah ratu.pilot
     menyelesaikan semua 5 artikel & LULUS kuis (member_status=completed) -> dashboard 200,
     `/api/ratu/dashboard` mengembalikan payload penuh.
   - Helper baru di `namlah_api/controllers/helpers.py`: `course_completed(partner_id, name)`,
     `is_ratu_onboarded(actor)`, konstanta `ONBOARDING_COURSE_NAME`.
   - Auto-enroll: `roles.py` `_enroll_onboarding()` dipanggil saat `roles/apply` dan saat
     `_apply_membership` (approval role) — hanya role_code `ratu`; portal pilot Ratu
     (partner 12) didaftarkan ke channel 2 (id 4) secara manual pada migrasi ini.
   - Catatan penting: `ROLE_IDS = {member, surveyor, kurir, kasir, umkm, admin, koperasi, angkutan}`
     TIDAK berisi `ratu` — promosi Ratu bukan self-service (via admin/seed/SQL). Auto-enroll
     ratu ter-wiring tetapi efektif hanya setelah ratu masuk ROLE_IDS atau dipakai via jalur
     approval/admin internal (partner 12 sudah dienroll manual). JANGAN membuka self-service
     ratu tanpa keputusan produk.
     UPDATE (15 Nov 2026): 8 role moda transportasi (`ojek, becak, taxi, angkot, buskota, kereta,
     shuttle, antarkota`) SUDAH masuk ROLE_IDS — keputusan produk menyetujui pengajuan role
     transportasi self-service via `/api/roles/apply`. Catatan `ratu` TIDAK berubah: tetap JANGAN
     membuka self-service ratu/koperasi tanpa keputusan produk; ratu hanya aktif lewat approval/admin.
   - Kanal keputusan Ratu (roles/decide, photo-tasks, koloni decide) belum ter-gate — adopt
     `is_ratu_onboarded` bertahap bila diperlukan (bukan fase ini).
   - Verifikasi pasca perubahan: verify_namlah_api.cjs 44/44, verify_namlah_portal.cjs PASS,
     member.pilot terdaftar kursus + lulus kuis, ratu.pilot terdaftar + lulus (keduanya sebagai
     data UJI — konten nyata milik koloni dapat diganti kapan pun oleh Ratu).

11. **Gerbang wajib eLearning untuk peran Kurir & Angkutan — SELESAI (12 Nov 2026).**
    - Kursus baru **Onboarding Wajib Kurir & Angkutan** (id 4, visibility connected): 4 section,
      7 artikel + kuis (5 soal, 10 XP): Koloni & Lokalmart dari sisi mitra, aturan main mitra,
      keselamatan di jalan, keamanan paket/penumpang/uang, alur menunggu->diantar->sampai, foto
      bukti & serah terima, ongkir & keluhan. Seed: `seed_kurir_course_pilot.py` (idempoten;
      hati-hati konsol cp1252 — jangan cetak nama ber-karakter non-ASCII).
    - Gate asimetris di `namlah_portal_driver` (20.0.2.0.0): halaman `/namlah/driver` + detail
      job + POST ambil/selesai ditolak 403 + pesan sampai kursus selesai; ratu/admin bypass.
      `namlah_api` driver endpoints (`/api/driver/jobs`, `/accept`, `/complete`) juga ter-gate
      (403 + pesan). Template driver_forbidden kini menerima `message` opsional.
    - Auto-enroll diperluas: `ROLE_COURSE_MAP` di `namlah_api/helpers.py` — map role -> kursus
      (ratu -> Onboarding Semut Ratu, kurir/ojek/angkutan -> Kurir & Angkutan); dipanggil saat
      apply & approve di roles.py (`_enroll_role_course`).
    - Versi: `namlah_api` 20.0.3.0.0, `namlah_portal_driver` 20.0.2.0.0. Terverifikasi: kurir
      403 sebelum lulus (API + portal), setelah ratu-esque onboarding lulus -> 200 & kartu jobs
      tampil; verify_namlah_api.cjs 44/44, verify_namlah_portal.cjs PASS. Angkutan belum punya
      pilot account — gate logic identik (role code angkutan) dan aktif otomatis.
    - Cleanup: duplikat slide "Alur di Aplikasi" (id 30) dihapus — tetap id 31.

13. **Gerbang wajib eLearning untuk Kasir & UMKM/Pedagang — SELESAI (12 Nov 2026).**
    - Dummy produk test IKAMU 19892/19893 telah di-unlink setelah verifikasi.
    - `verify_namlah_api.cjs` 44/44 PASS, `verify_namlah_portal.cjs` PASS setelah semua perubahan ini.
    - Kursus baru:
      * **Onboarding Wajib Kasir** (id 5, visibility connected): 3 section, 4 artikel + kuis
        (3 soal): dasar kasir, POS, struk/QRIS/riwayat, laporan harian, keamanan, dan kuis.
      * **Onboarding Wajib Pedagang** (id 6, visibility connected): 3 section, 5 artikel + kuis
        (3 soal): peran pedagang, standar katalog, foto yang layak terbit, harga/stok/ketersediaan,
        pengiriman/layanan, dan kuis.
    - Gate asimetris (ratu/admin bypass, role yang diawasi wajib):
      * **Kasir**: portal `namlah_portal_kasir` (20.0.2.0.0) `/namlah/kasir`, form transaksi, struk,
        POST submit — 403 + tautan kursus bila belum lulus; `namlah_api` `/api/cashier/orders` dan
        `/api/cashier/orders` POST (create order) ikut ter-gate.
      * **Pedagang (UMKM)**: `namlah_api` write endpoints `/api/umkm/store` POST, `/api/umkm/store/location`,
        `/api/umkm/products` POST, `/api/umkm/products/*/sell-toggle` — 403 bila bukan umkm+completed.
        Read endpoints (`store` GET, `products` GET, `map-points` GET) tetap terbuka agar
        member/APK bisa menyusuri katalog; `/api/umkm/onboard` tetap terbuka (alur pendaftaran pedagang).
    - `ROLE_COURSE_MAP` diperluas: `kasir` -> Kasir, `umkm` -> Pedagang (+ auto-enroll via apply/approval).
    - Versi: `namlah_api` 20.0.4.0.0, `namlah_portal_kasir` 20.0.2.0.0.
    - Pilot baru: **Pedagang Pilot** (uid 43, partner 110, SMT-PEDAGANG-LOCAL, role `umkm`,
      koloni_localpilot, membership aktif). Terdaftar ke kursus Pedagang, menyelesaikan semua materi
      via RPC (member_status -> completed), lalu POST `/api/umkm/products` membuka akses; dummy
      submission 19892 diunlink untuk kebersihan pilot.
    - Verifikasi: kasir.pilot terdaftar ke 5, menyelesaikan semua materi (member_status -> completed);
      `/api/cashier/orders` 200, `/namlah/kasir` 200 OK, `/api/umkm/products` POST berhasil (lalu unlinked).
      Gate member-side yang masih relevan: `/api/umkm/store` POST 403, `/api/umkm/products` POST 403,
      `/namlah/kasir` 403 + pesan, `/api/cashier/orders` 403 + pesan — semua terverifikasi pra-onboarding.
    - Catatan:
      * Pedagang/KP belum ada flow "wajib UMKM menyelesaikan onboarding sebelum menerbitkan" — di-Next.js
        dulu mungkin lebih kuat; ini gap yang masih terbuka.
      * `verify_namlah_api.cjs` 44/44 dan `verify_namlah_portal.cjs` PASS tetap hijau.

14. **Menu Toko UMKM (etalase & produk) — SELESAI (12 Nov 2026).**
    - Modul baru `namlah_portal_umkm` (20.0.1.0.0) di `/namlah/toko` untuk role `umkm`/`ratu`/`admin`
      (dan member koloni terdaftar): dashboard ringkas (produk terbit, menunggu kurasi, total, dijual),
      kartu profil toko, form edit profil toko, tambah produk (POST -> `x_namlah.product.submission`
      pending), toggle jual/sembunyikan per produk, tombol "Ajukan Produk" (Ratu validasi sebelum terbit).
    - Gating asimetris: semua role dalam koloni bisa baca halaman etalase & profil; write-actions
      (simpan profil, tambah produk, sell-toggle) hanya untuk `umkm` yang sudah lulus Onboarding Pedagang,
      ratu/admin bypass (sesuai `PEDAGANG_COURSE_NAME`).
    - Toko di home: kartu "Toko" menunjuk ke `/namlah/toko` (bukan lagi placeholder segera-hadir).
    - Backend submission Produk (menu "Submission Produk" di Namlah root) sudah ada di `namlah_core`.

15. **Akses backend (internal vs portal) — SELESAI (13 Nov 2026).**
    - Ratu (pilot + Wati) dijadikan **internal user**: implikasi grup `Namlah Role Ratu`
      dialihkan ke `Role / User` (sebelumnya ke `Namlah Role Member -> Role / Portal`).
      Pengecualian ini eksplisit sesuai kebutuhan "hanya ratu yang internal".
    - Non-Ratu (member/kurir/kasir/umkm/pedagang/picjember) tetap **portal user**; tidak ada
      pengganti internal selain ratu.
    - Verifikasi: `verify_namlah_api.cjs` 44/44 PASS, `verify_namlah_portal.cjs` PASS, dan
      Ratu Pilot masuk ke `/odoo` (backend internal) setelah login via form biasa.
    - Grup backend untuk Ratu sudah internal; modul backend TMS ("Submission Produk") tetap
      `base.group_user` sehingga Ratu sudah bisa mengaksesnya.

16. **Cutover checklist produksi disusun (12 Nov 2026) — BELUM dieksekusi.**
    - Dokumen: `NAMLAH_CUTOVER_CHECKLIST.md` di repo addons. Target apex domain + TLS + reverse
      proxy + hardening menyeluruh + data migration + cutover/rollback + post-cutover 14 hari.
    - Kriteria bloker yang menunggu keputusan: apex domain/registrar, hosting & VPS, backup
      ownership, SMTP, monitoring owner, Cloudflare vs VPS polos.
    - Catatan mendesak (pilot ini buruk keamanan by design): admin/admin, LAN binding
      0.0.0.0:8069, HTTP only, akun uji aktif, /web/database-manager terekspos bila
      admin_passwd diketahui — semua harus selesai sebelum internet tersentuh.

Setiap modul rilis terpisah. Portal kini: namlah_portal + namlah_portal_driver
+ namlah_portal_member + namlah_portal_kasir + namlah_portal_umkm
(semuanya terpasang & terverifikasi di DB lokal).

Penyempurnaan tambahan:
- `namlah_portal_member` v20.0.2.0.0: halaman `/namlah/peta` (Leaflet 1.9.4 vendored,
  koloni + toko UMKM dari `x_namlah_latitude/longitude`, legend, popup).
- Leaflet JS dimuat via `<script src>` langsung di template (bukan assets_frontend;
  assets_frontend_lazy dimuat tertunda dan terlalu lambat untuk inline script).
- Navbar website: tautan "Namlah" (manual_url /namlah, sequence 20) dibuat sebagai
  website.menu id 7 di bawah menu 3 ("Top Menu for Website 1") via SQL satu kali
  (pilot; menu 3 tidak punya xml_id).


## Status pilot (12 Nov 2026)
- PIN login portal sejatinya sudah end-to-end: member login tanpa password terverifikasi
  (browser + curl). RBAC portal Ratu di-hardening (lihat item 5).
- DB pilot dibersihkan dari artefak uji (SMT-SMOKE-*, SMT-PX*, SMT-FINAL*, order S00003-S00006,
  task uji, delivery partner uji, user/partner uji).
- Akun pilot aktif: admin (Odoo), ratu.pilot, kurir.pilot, kasir.pilot, surveyor.pilot,
  budi (SMT-BUDIS-1478 / member), wati (SMT-WATIFO4976 / ratu), member.pilot (SMT-MEMBER-LOCAL / member).
- Verifikasi: verify_namlah_api.cjs 43/43, verify_namlah_portal.cjs PASS, smoke_pilot.cjs 14/14.
- Catatan build Flutter: pernah gagal karena disk penuh (0 GB free) -> cache build/ + .dart_tool
  dihapus (7 GB free). `flutter clean` di-run; APK driver build dijalankan ulang.
- Superapp .next hilang -> web 3000 down sementara; `npm run build` sedang dijalankan ulang.

## Integrasi Flutter (wajib sebelum cutover produksi)

**CUTOVER PILOT SELESAI (18 Nov 2026).** Default base URL kelima app Flutter diganti dari
`https://namlah-lokalmart.vercel.app` ke `http://192.168.3.6:8069` (Odoo pilot di LAN):
- namlah-driver (`DRIVER_API_BASE`), namlah-agen (`AGEN_API_BASE`), namlah-customer +
  namlah-umkm (`LOKALMART_API_BASE`), namlah-mobile (baru jadi `String.fromEnvironment`
  `NAMLAH_API_BASE`, sebelumnya hardcoded).
- `flutter analyze` bersih di kelima repo. Build APK membuktikan code compile.
- Untuk produksi: ganti default ke `https://<domain-odoo>` atau `--dart-define=...API_BASE`
  saat release (LAN IP hanya untuk pilot — butuh domain + TLS untuk produksi).
- Kontrak JSON dipertahankan 100% ({ok, error?, ...}), jadi perubahan minim.
- Kontrak JSON sengaja dipertahankan 100% (`{ok, error?, Ã¢â‚¬Â¦}`), jadi perubahan minim.
- `/api/auth/*` Odoo-native kompatibel: login JSON `{login, password}` sama; cookie `session_id`
  Odoo diperlakukan oleh `dio` cookie jar sebagaimana cookie `namlah_session` sebelumnya.

## Phase 4 — WhatsApp (`namlah_whatsapp`, 20.0.1.0.0) ✅ SELESAI

- Notifikasi otomatis status pesanan (sent→sale→done→cancel) ke pelanggan + aktivitas
  task (assignee baru; stage fold/selesai) ke para semut via Meta WhatsApp Cloud API.
- Tombol **Kirim WA** di form sale.order (berbagi promo quotation) dan **Kabari WA** di
  form task; tombol manual selalu tersedia meski dry-run.
- Log `x_namlah.whatsapp.message` — menu *Namlah Koloni ▸ WhatsApp Log*.
- **Dry-run default** — kredensial diisi di *General Settings ▸ WhatsApp Namlah*
  (Phone Number ID + Access Token system-user), lalu matikan dry-run.
- Notifikasi bisnis di luar jendela 24 jam butuh template `{{1}}` yang di-approve Meta;
  teks bebas hanya sampai dalam jendela 24 jam.
- Field override nomor: `x_namlah_wa_phone` (fallback `res.partner.phone` — Odoo 20
  tidak punya `mobile`); cakupan penerima `all`/`opt_in` (`x_namlah_wa_opt_in`).
- Detail & setup: `namlah_whatsapp/README.md`. **Perubahan Python butuh restart server.**

## Phase 5 — Katalog & Alur Produk (`namlah_catalog`, 20.0.1.0.0) ✅ SELESAI

Fase (a)–(d) sesuai urutan yang disepakati (a→d):

- **(a)** Usulan produk/jasa (`x_namlah.product.submission`) → task kurasi otomatis
  di **project per koloni** (`Kurasi Katalog — <koloni>`, `x_namlah_is_kurasi`,
  `x_namlah_plan_code='kurasi_katalog'`), stage Diusulkan → Validasi Ratu →
  Terbit/Ditolak. Tombol **Terbitkan Master** (buat/link `product.product`, submission →
  `published`) dan **Tolak Usulan**. Menu **Kurasi Katalog** (semua koloni) untuk
  oversight Institute — cukup dashboard, tidak perlu approval.
- **(b)** `stock` terpasang (dependency baru). Gudang per koloni + PT LKB
  (`TDC01`, `UJT01`, `PTLKB`); lokasi virtual per kontrakan (`Namlah Virtual ▸
  Virtual — <koloni> ▸ Titipan — <Partner>`, usage inventory) + `Dalam Kurir`
  (transit). Tombol *Buat Lokasi Titipan* di partner (idempotent).
- **(c)** Moderasi kategori `product.category`: `x_namlah_status` (pending/approved)
  + `x_namlah_koloni_code` + pengusul; Institute menekan *Setujui Kategori*.
- **(d)** 6 jasa template di kategori **Jasa Koloni** (Kurir Paket/Makanan, Pijat &
  Refleksi, Antar Jemput, Jastip, Perbaikan Rumah Ringan); ratu boleh submit varian jasa
  sendiri lewat submission.
- Aliansi Ratu (`x_namlah.koloni.link`) kini punya status `revoked` + tombol
  **Cabut Aliansi** (putus dua arah sekaligus).
- **Integrasi aplikasi UMKM** (`namlah-umkm`): `POST /api/umkm/products` kini
  submission `pending` (task kurasi otomatis via `namlah_catalog`), bukan publish
  langsung; app menampilkan chip **MENUNGGU RATU / DITOLAK** pada produk belum
  terbit. Katalog member tetap hanya `published`. `flutter analyze` bersih terhadap
  perubahan ini (13 info/warning lama menyisakan kode lama).
- **Kurasi via aplikasi (ratu di app UMKM)**: endpoint baru `namlah_api`
  `GET /api/kurasi/queue`, `POST /api/kurasi/<id>/approve|reject` (guard ratu/admin,
  koloni aktor = koloni usulan, idempotent). Aplikasi `namlah-umkm`: tab **Kurasi**
  khusus role ratu/admin — kartu usulan (foto, nama, harga, pengusul, catatan), tombol
  **Terbitkan** / **Tolak** (dialog alasan), pull-to-refresh, empty-state. Institute
  tetap cukup dashboard Odoo. Butuh **restart Odoo** agar endpoint baru aktif.
- Test 9/9 lulus; E2E (submission → task → terbitkan → cleanup) terverifikasi; gudang &
  lokasi virtual pilot ter-seed via `seed_kurasi_warehouses.cjs`.
- Catatan: menu/tombol UI & perbaikan WA butuh **restart Odoo** (Python tidak reload
  otomatis); modul `namlah_whatsapp` di-update agar chatter dilewati bila model bukan
  mail.thread (submission bukan mail.thread).

## 17. Customer Lokalmart: portal user otomatis + login nomor HP & PIN via Telegram — SELESAI (13 Nov 2026)

Produksi sudah berjalan; keputusan produk: customer self-register di app Lokalmart
agar otomatis punya portal user, login = nomor telepon ternormalisasi (format WA),
password digantikan PIN 6 digit acak yang dikirim **via Telegram** (prioritas: Telegram,
fallback email OTP).

- `namlah_api` 20.0.5.0.0 `POST /api/semut/register`: login portal = nomor telepon
  (ternormalisasi WA: `0812..`/`812..`/`+62..`/`0062..` → `628..`), bukan lagi
  `semut@portal.namlah.local`. Password Odoo acak tak diketahui siapa pun —
  autentikasi via PIN. Partner existing (mis. pembeli kasir) tanpa portal user
  langsung dijadikan portal user. PIN 6 digit acak hanya disimpan hash-nya.
  Alur PIN (dipriorotaskan ke Telegram, WA tidak dipakai):
  * Partner **sudah terhubung** ke bot LokalMart → PIN langsung dikirim saat registrasi.
  * **Belum terhubung** → response berisi `telegramLinkUrl`
    (`https://t.me/lokalmartbot?start=<kode>`, single-use, TTL 60 menit). Saat customer
    menekan /start, bot menautkan akun SEKALIGUS mengirim PIN baru — dikirim di
    thread latar supaya webhook cepat balas 200 ke Telegram (`/pin` = kirim ulang PIN
    kapan pun; log pesan PIN di-redaksi). Fallback independen: email OTP `reset_pin`
    bila email diisi. Isi pesan PIN tidak pernah disimpan di log.
- `namlah_telegram` 20.0.3.0.0: worker PIN async saat /start link (menghindari webhook
  timeout 30–60 dtk saat network Telegram down — mencegah Telegram retry update yang
  memicu duplikat PIN); `namlah_telegram.services.telegram_client` fallback otomatis
  ke plain-text bila Markdown tidak lolos parsing (bug "can't find end of entity"
  mematahkan pengiriman pesan error/dynamic). Perintah bot baru: `/pin`.
- `/api/auth/login` jalur PIN: sesi manual kini memanggil `update_session_token`
  sebelum `save_session` — bug kritis lama: cookie session_token=null membuat
  SEMUA rute 403 Access Denied setelah login PIN (sama seperti bug portal 12 Nov).
  Resolusi nomor HP juga diperbaiki: char-class lama `'+()0-9 .-'` tidak mengenal
  digit 1-8 (phone login tidak pernah nyambung), dan field `res.partner.mobile`
  tidak ada di Odoo 20 — query `phone` ekor 9 digit menggantikannya.
- Resolusi nomor HP juga ditambahkan ke `namlah_portal_auth` (`/namlah/pin` web
  + `/namlah/pin/forgot`) → login & lupa PIN via nomor telepon.
- `/api/auth/pin` GET/POST/DELETE: ganti/hapus PIN menerima `currentPin` ATAU
  `currentPassword` (customer baru tidak punya password).
- App `namlah-customer`: register tanpa password — dialog menyesuaikan respons
  (Telegram terkirim / tombol "Buka Telegram & START" via url_launcher + PIN otomatis
  di bot); login langsung prefill nomor + mode PIN; layar ganti PIN kini bisa
  verifikasi dengan PIN lama (toggle PIN/Password). `flutter analyze` bersih.
- Verifikasi produksi (13 Nov 2026): register → `pinChannel=pending` +
  `telegramLinkUrl` benar; /start link → webhook 1.3 dtk, PIN worker async jalan
  bersih (gagal kirim wajar: fake chat saat uji); fallback email OTP; ganti PIN via
  currentPin; login HP `08xx/628xx/8xx` via PIN; password login member/kurir/kasir;
  seluruh akun & log uji di-nonaktif/DIHAPUS. Catatan: pengiriman PIN nyata untuk
  user sungguhan butuh customer menekan tautan bot (tidak bisa dari server) —
  outbound Telegram sempat TLS-timeout dari mesin ini, lalu pulih.
- `verify_namlah_api.cjs` gagal di login ratu.pilot (password Ratu pilot ditolak) &
  PIN member.pilot ≠ `123456` di prod — di luar perubahan ini; mohon cek kredensial.
- Catatan versi: manifest dinaikkan, modul belum di-`-u` (Python sudah live via
  restart; bookkeeping versi ikut update berikutnya).

## 18. Website publik Namlah (Sarang Semut) — SELESAI (13 Nov 2026)

Website Odoo di-branding penuh ke Sarang Semut (keputusan produk: wordmark "Namlah",
kontak disembunyikan, palet Sarang Semut game palette):

- Modul baru `namlah_website` (20.0.1.0.0): header (logo queen-ant + wordmark, menu
  lengkap, CTA Masuk/Gabung Koloni), footer Sarang Semut (bar copyright Odoo bawaan
  dimatikan), SCSS global (font Space Grotesk/Inter Namlah, palet cream/gold/ink/green).
- Beranda publik baru: hero, cara kerja koloni (3 langkah), tiga peran (Pembeli/UMKM/Ratu),
  CTA Katalog. Halaman `/tentang` (cerita "Tentang Namlah", prinsip, peran, CTA gabung).
- Halaman `/katalog` baru (public, SSR): produk terserbitkan (`x_namlah.product.submission`
  published + `x_sell_on_lokalmart`), pencarian SKU/barcode, harga Rupiah terformat,
  fallback ant-illustration saat foto/kosong. Hanya menampilkan produk lolos kurasi Ratu.
- Identitas website di-set: nama "Namlah - Sarang Semut", logo + favicon queen-ant
  (disimpan sebagai attachment website), menu Katalog & Tentang ditambahkan ke root menu
  (via ORM, bukan SQL langsung — parent_path ltree), placeholder header "+1 555-555-5556"
  disembunyikan. Tidak ada informasi kontak di footer sesuai keputusan brand.
- Semua halaman yang sudah ada (Home, Namlah, Katalog, Tentang, Forum, Blog, Courses,
  Contactus) mewarisi brand global. Catatan: /katalog menampilkan data terbit saat ini
  (pilot: 3 produk koloni_localpilot); akan terisi seiring produk UMKM terbit.
- Bagian yang masih default: konten Blog/Forum/Courses (data pilot, tinggal di-seed konten
  nyata); katalog tanpa foto produk menampilkan ilustrasi semut.

## 19. Backend Odoo di-retheme ke Sarang Semut (neo-brutalist) — SELESAI (13 Nov 2026)

- `namlah_theme` 20.0.3.0.0: seluruh backend konsisten dengan website publik Sarang Semut.
  Palet cream #FFF3C9 · gold #F0B848 · ink #102017 · green #31A866; font Space Grotesk/Inter Namlah
  (disalin ke modul); border tebal ink + hard offset shadow.
* Login `/web/login`: dotted cream bg + kartu paper + tombol ink/gold.
* Navbar: cream bg, border bawah 3px ink; app grid krem dengan kartu border ink + offset shadow.
* Form sheet: paper + border ink 3px + offset shadow; label uppercase bold; input border ink 2px
  + focus ring gold; smart button paper/gold; group title hijau + border emas.
* List: header ink + teks cream + border emas; hover cream-soft; row terpilih gold.
* Kanban: surface dotted + kartu paper border ink + offset shadow.
* Modal: paper + border ink + offset shadow; header ink + judul gold; footer cream.
* Status bar pill ink; kontrol panel cream + border ink; chatter cream; scrollbar gold.
* Beranda Namlah (client action): hero cream (gaya website) + logo queen-ant, KPI cards border ink +
  offset shadow, shortcut card chunky + offset shadow hover, font Namlah. Template OWL hanya ganti img
  (queen-ant) — kelas CSS tidak berubah.
* Tampilan `/web/login` terverifikasi visual; halaman backend memerlukan login — cek di browser.

## 20. Portal `/namlah` di-retheme Sarang Semut + kartu bisa diklik — SELESAI (13 Nov 2026)

- Semua modul portal (`namlah_portal`, `namlah_portal_auth`, `namlah_portal_member`,
  `namlah_portal_driver`, `namlah_portal_kasir`, `namlah_portal_komunitas`, `namlah_portal_ratu`,
  `namlah_portal_umkm`) di-restyle ke style neo-brutalist Sarang Semut (cream/gold/ink, border tebal,
  offset shadow, font Space Grotesk/Inter). Versi semua dinaikkan.
- Perbaikan "tombol tidak bisa diklik":
  * Feed Aktivitas di home & `/namlah/aktivitas` kini itemnya `<a>`: user internal → link ke form
    backend (`/web#id=..&model=project.task|sale.order&view_type=form`), portal user → reload aktivitas.
    eLearning → `/slides`.
  * Dashboard Ratu (`/namlah/ratu`): kartu Kanban Task Koloni → form backend; kartu "Butuh
    Perhatian" & "Perlu Validasi" → `/namlah/ratu/foto` (alur decide yang sudah ada); transaksi → form
    `sale.order`. Sales di dict list kini menyertakan `id`.
- Pelajaran: perubahan template XML butuh `-u <modul>` (restart saja tidak cukup); CSS/asset path
  terdeteksi otomatis via mtime.

## Yang TIDAK berubah

- Domain model & skema `x_namlah_*` (`namlah_core`, `namlah_project`, `namlah_hr`).
- Kontrak data untuk bridge lama selama masa transisi (Next BISA tetap berjalan di port 3000
  berdampingan sampai Fase 2 selesai + acceptance lolos Ã¢â‚¬â€ tidak perlu big bang).
- Aturan bisnis: guard stage lipat, validator proof, ownership koloni, actor = Semut-ID.

## Keterbatasan Phase 1 (jujur)

- Rate limiting login belum ada (dapat ditambahkan via `ir.config_parameter` counter atau
  reverse proxy Ã¢â‚¬â€ rekomendasi: nginx/Cloudflare rule).
- PIN hanya diverifikasi (hash), belum ada endpoint set/reset PIN Ã¢â‚¬â€ akan menyusul di Phase 2.
- `expiresAt` di login tidak diisi (sesi Odoo long-lived); Flutter tidak bergantung pada ini.
- Error response dalam Bahasa Indonesia, mengikuti gaya gateway sebelumnya.
- Session rotation: login Ã¢â€ â€™ cookie baru (log Odoo menunjukkan rotasi) Ã¢Å“â€œ ditangani Dio/cookie store.
