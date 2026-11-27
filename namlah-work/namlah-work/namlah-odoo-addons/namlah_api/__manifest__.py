{
    'name': 'Namlah API — Lokalmart',
    'version': '20.0.4.2.0',
    'category': 'Localization/Other',
    'summary': 'API JSON /api/auth/* & /api/driver/* di Odoo — menggantikan gateway Next.js (Tahap 1 full rewrite)',
    'description': """
Namlah API menaruh API gateway Namlah LANGSUNG di Odoo (satu server, satu framework).
Kontrak respons sama dengan `namlah-superapp/app/api/*` agar aplikasi Flutter & web
tidak sadar migrasi:

Fase 1 (rilis ini):

* `POST /api/auth/login`   — identifier (email / HP / Semut-ID) + password atau PIN 6 digit
* `GET  /api/auth/session` — cek sesi (tidak pernah 401, seperti gateway Next)
* `POST /api/auth/logout`
* `GET|POST /api/auth/identity` — identitas actor (semutId/koloni/role) + ganti role aktif
* `GET  /api/driver/jobs`
* `POST /api/driver/jobs/<id>/accept`
* `POST /api/driver/jobs/<id>/complete`
* `GET  /api/odoo/health`

Seluruh identitas actor di-resolve server-side dari session Odoo / `ir.config_parameter`
(admin), bukan dari body — sama seperti gateway sebelumnya.

PIN: hash sha256(`pepper` + pin) dengan pepper dari `ir.config_parameter`
`namlah.pin_pepper` (default `namlah:pin:` — HARUS sama dengan yang dipakai seed PIN).
PIN sessions bersifat API-only (bukan Odoo web session).

Fase 6 (rilis ini):

Fase 7 (rilis ini):

* Ganti koloni kini butuh approval Ratu koloni tujuan (bukan langsung pindah).
  `POST /api/colonies/<code>/join` membuat `project.task` template
  `koloni-join-request` di project koloni tujuan (Ratu menemukannya di antrean
  `Aktivitas` / `/api/colonies/requests?scope=queue`). `GET /api/colonies/requests`
  (scope=mine|queue) + `POST /api/colonies/requests/<id>/approve|reject` —
  hanya Ratu/admin koloni tujuan yang memutuskan; approve → membership aktif +
  partner pindah koloni; DM pemberitahuan ke pemohon. App: snackbar
  "Menunggu persetujuan Ratu".

* `POST /api/livekit/token` — access token LiveKit (HS256 JWT) untuk join room call.
  Body: `{"channelId": <id>}` → room `namlah-discuss-<id>` (validasi member channel,
  mirror `/api/discuss/*`) atau `{"room": "namlah-<slug>"}` untuk meeting bebas (regex
  `namlah-[a-z0-9-]{1,64}`). Identitas selalu dari session (bukan body): semut bila
  partner terhubung Semut, fallback `user-<uid>`. Konfigurasi via `ir.config_parameter`:
  `namlah.livekit.url` (wss://…), `namlah.livekit.api_key`, `namlah.livekit.api_secret`
  (RAHASIA, jangan commit), `namlah.livekit.ttl_seconds` (default 3600).
  Keputusan owner 15 Nov 2026: semua call pakai LiveKit self-hosted (rtc.lokal.or.id),
  termasuk Discuss — lihat Docs/RTC-DISCUSS-PROPOSAL.md.

Fase 5 (rilis ini):

* `POST /api/semut/register` — customer LokalMart self-register → portal user otomatis.
  Login portal = nomor telepon ternormalisasi (format WA), password Odoo acak tak diketahui
  (autentikasi via PIN). PIN 6 digit acak dikirim via TELEGRAM (LokalMart Bot `lokalmartbot`):
  bila partner sudah terhubung ke bot → langsung terkirim; bila belum → response berisi
  `telegramLinkUrl` (`https://t.me/<bot>?start=<kode>`) dan PIN dikirim saat customer
  menekan /start (sekaligus linking akun). Fallback email OTP `reset_pin` bila email diisi.
  Isi pesan PIN tidak pernah disimpan di log. Partner existing (mis. pembeli kasir) yang
  belum punya portal user akan dijadikan portal user, bukan ditolak.
* `GET /api/beranda/notifications?since=<iso>` — agregat notifikasi beranda dalam satu
  panggilan (Pesan Komunitas, Chatter yang diikuti, Activities Odoo, Tugas ≤7 hari,
  Keranjang belum diproses [kasir/agen], Tagihan & Piutang role-aware). Sesi wajib.
  Activity kini benar-benar diisi: `mail.activity` dibuat otomatis saat sale.order
  dibuat/dikonfirmasi dan saat project.task dibuat/selesai, lalu di-assign ke role
  kasir/agen (order baru) atau ratu/admin (order confirmed & task selesai).
  Koloni SO (`x_namlah_koloni_code`) diisi otomatis dari partner/project/membership
  dengan fallback parameter `namlah.default_koloni`; data lama di-backfill saat
  modul di-update ke 20.0.18.0.0.
* `GET /api/kpi/detail?kind=koloni|semut|validasi|order|tugas` — detail kartu KPI beranda
  untuk pop-up Flutter; sesi wajib, role-aware (Ratu/Admin → agregat global; Semut →
  agregat koloni sendiri / miliknya).
* `GET|POST|DELETE /api/auth/pin` — ganti/hapus PIN menerima `currentPin` ATAU
  `currentPassword` (customer baru tidak punya password, hanya PIN).
""",
    'depends': ['namlah_core', 'namlah_project', 'namlah_email', 'namlah_wallet', 'project', 'mail', 'auth_totp', 'namlah_security'],
    'data': [
        'data/invite_member_mail_template.xml',
    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'application': False,
    'installable': True,
}
