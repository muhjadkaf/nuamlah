# Checklist Cutover Produksi — Namlah/Lokalmart di Odoo (apex/domain + hardening)

Tujuan: memindahkan pilot internal (Windows + LAN terbuka) ke produksi dengan domain apex,
TLS yang benar, dan hardening menyeluruh. **Dokumen ini = checklist kerja; belum ada satu pun
infra produksi yang diubah.** Setiap item bertanda `[isi]` menunggu input pemilik platform.

Lingkungan saat ini (12 Nov 2026):
- Odoo 20 Community @ `C:\Users\semua\odoo\odoo-20.0.post20261111` (bind `0.0.0.0:8069` karena app mobile
  di-probe; di produksi **harus kembali ke 127.0.0.1 di belakang reverse proxy**)
- PostgreSQL 17 localhost:5432, role `odoo` (password di `odoo.conf`), DB `namlah`
- addons custom: `C:\Users\semua\Desktop\Lokalmart\namlah-odoo-addons`
- Admin Odoo: ~~`admin` / `admin`~~ password **dilaporkan telah diganti** 11 Nov 2026; WAJIB diverifikasi ulang sebelum cutover. DB superuser `postgres`
- Accounts pilot: member.pilot / kurir / kasir / surveyor / ratu.pilot / admin (WAJIB bersih di produksi)
- `Namlah-Web` (Next.js :3000) — harus sunset 100% sebelum cutover (sudah dihentikan per roadmap)

---

## Keputusan yang harus diambil dulu (blocker)

- [ ] `[isi]` Apex domain produksi (contoh: `namlah.id`) & registrar dipakai
- [ ] `[isi]` Apakah pakai `apex` + `www` (A/CNAME keduanya) atau subdomain terpisah (`app.apex`, `api.apex`)?
- [ ] `[isi]` Arah biaya: hanya VPS vs Cloudflare (WAF + CDN + cert gratis)
- [ ] `[isi]` Di mana produksi dijalankan (VPS/bare metal/cloud? OS? RAM/CPU/disk?)
- [ ] `[isi]` Backup dipegang siapa (off-site? storage? enkripsi?)
- [ ] `[isi]` Email transaksional (SMTP) untuk reset password/aktivasi
- [ ] `[isi]` Monitoring/uptime (siapa terbangun kalau server down?)

## Phase 1 — Domain & DNS

- [ ] `[isi]` Apex `@` → record A/AAAA ke IP produksi (Cloudflare proxied bila pakai CF)
- [ ] `www` → CNAME ke apex (atau apex keduanya A) + redirect `www → apex` (HTTPS 301)
- [ ] Subdomain service bila dipakai:
  - [ ] `app.apex` → web client utama (kalau terpisah dari apex)
  - [ ] `api.apex` → API (kalau dipisah) / atau sama-sama apex + path `/api`
  - [ ] `status.apex` → status page (opsional, via CF Status/cachelytics …)
- [ ] TTL rendah (300s) sekurang-kurangnya 48 jam **sebelum** cutover; setelah stabil naikkan ke 3600s+
- [ ] PTR / reverse DNS set ke hostname (untuk reputasi email & TLS)
- [ ] CAA record: `apex. CAA 0 issue "letsencrypt.org"` (+ `issuewild` bila perlu)
- [ ] DNS terikat CF: DNSSEC ON (CF → DNSSEC → tambah DS di registrar)

## Phase 2 — TLS/HTTPS & Reverse Proxy (wajib)

- [ ] Arsitektur: **Caddy atau Nginx** terminate TLS → proxy ke `127.0.0.1:8069`; Odoo tidak pernah terekspos langsung
- [ ] Contoh Nginx (produksi Debian/Ubuntu):
  - [ ] `server_name apex www.apex; listen 443 ssl http2;`
  - [ ] `proxy_pass http://127.0.0.1:8069;` + `proxy_set_header X-Forwarded-Proto $scheme; proxy_set_header Host $host; proxy_set_header X-Real-IP $remote_addr; proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;`
  - [ ] `proxy_redirect http://apex https://apex;`
  - [ ] `client_max_body_size 50M;` (upload foto) + websockets: `location /websocket { proxy_pass http://127.0.0.1:8069/websocket; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; }`
- [ ] HTTP→HTTPS redirect 301 (`listen 80 → 301 https://...`)
- [ ] HSTS: `Strict-Transport-Security: max-age=31536000; includeSubDomains; preload` (permulaan 30 hari dulu, lalu 1 tahun)
- [ ] Cert: Let's Encrypt via CF Origin CA / Caddy auto (jika pakai CF semi-passthrough) / certbot+nginx
- [ ] `ssllabs.com` ≥ A; TLS 1.2+ only; tidak ada cipher lemah
- [ ] Proxy mode di Odoo: `proxy_mode = True` di `odoo.conf` (lihat header X-Forwarded-Proto utamakan sertifikat session Secure)
- [ ] Config produksi `odoo.conf`:
  - [ ] `http_interface = 127.0.0.1` (tutup LAN exposure pilot)
  - [ ] `workers = 4` (atau 2-4 × vCPU) + `max_cron_threads = 1`
  - [ ] `limit_request = 10000`, `limit_conn_per_ip`, `limit_time_cpu`, `limit_time_real` reasonable
  - [ ] `list_db = False` (mencegah db manager publik; operasi DB hanya via CLI `odoo-bin -d ... -u/-i`)
  - [ ] `dbfilter = ^namlah$` (atau regex spesifik per db)
  - [ ] `db_maxconn = 64`, `max_cron_threads = 1`
  - [ ] `logfile = /var/log/odoo/odoo.log` + logrotate (daily, keep 14, compress)
  - [ ] `log_level = warn` untuk produksi (info terlalu berisik); pertahankan `info` bila masih butuh visibility
- [ ] Health internal: `http://127.0.0.1:8069/api/odoo/health` (jangan dipublikasikan)
- [ ] Firewall (ufw/security group): hanya 22 (admin IP-nya), 80/443 dari luar; 8069, 5432 TIDAK terbuka publik

## Phase 3 — Hardening Khusus (kritis, pilot ini punya semua ini)

- [x] Hapus kredensial tertanam dari skrip pilot/seed/verify (18 Nov 2026 — semua baca `ODOO_PASSWORD`/env var, fail-fast; lihat repo `namlah-odoo-addons` Fase P0)
- [x] Tutup endpoint publik tanpa sesi: `/api/partners/locations`, `/api/koloni/kanban`, `/api/odoo/schema-audit`, `/api/activity`, `/api/activity/koloni` (401 bila anonim; lihat `controllers/_require_api_session` — 2026-11-18)
- [x] Batasi PIN brute-force (maks 5 percobaan / 15 menit)(2026-11-18)
- [ ] **Ganti password Odoo `admin`** dari `admin/admin` → kuat 20+ karakter (dilaporkan sudah diganti 11 Nov 2026 — verifikasi di UI `/web` saat cutover)
- [ ] **Ganti `admin_passwd`** di `odoo.conf` (master password DB manager) → nilai acak
- [ ] Ganti password role DB `odoo` (dan bayi `postgres` superuser) + `odoo.conf` terbaru
- [ ] Hapus/disable akun pilot: `member.pilot`, `kurir.pilot`, `kasir.pilot`, `surveyor.pilot`, `budi`, `wati (ratu Wati Founder)`, `ratu.pilot` — atau set `active=False` SETELAH data produksi dipindahkan; buat akun produksi nyata (admin Namlah + Ratu nyata)
- [ ] Ganti/rotasi `namlah.pin.*` di ir_config_parameter & secret pepper apa pun bila tersimpan di repo (`hash_pin` pepper — periksa `.env`, `start-namlah-web.cmd`, file skrip dev)
- [ ] Lepas test-module artifacts: pastikan modul pilot-only (`test_*`) tidak terpasang di produksi
- [ ] Memastikan `session_id` cookie: `HttpOnly` + `Secure` (via proxy + odoo proxy_mode) + tidak ada cookie pilot luar
- [ ] Cookie lain: `frontend_lang`, `tz` — tidak sensitif, OK
- [ ] Web.assets di-minify (default); static caching oleh proxy (max-age)
- [ ] Rate limit endpoint sensitif: `/api/auth/login`, `/namlah/pin`, `/api/semut/verify` (per IP/metode; mis. 20 req/menit via CF/nginx limit_req) — proteksi brute force
- [ ] PIN login portal: rate limiting sisi server sudah ada (MAX_FAILS=5) — verifikasi masih aktif & sesi funksional
- [ ] Verifikasi tidak ada menu/modul demo aktif; `web_editor`/CMS builder hanya untuk admin tepercaya
- [ ] `website_forum` `Namlah Forum` — identifikasi siapa saja yang bisa membuat topik/balasan (anonim NO); tetap sesuai kebijakan publik pilot
- [ ] Audit akses Ratu/admin: `/web/dataset/call_button` & RPC harus hanya untuk internal; eksternal API namlah_api publik hanya endpoint yang memang publik
- [ ] `postgresql`: `listen_addresses = 'localhost'`, tidak ada user DB ekstra, `md5/scram` auth, koneksi dari host lain DITUTUP
- [ ] Filestore: `/var/lib/odoo` permissions 0700 `odoo:odoo`; backup terenkripsi (jangan pernah dalam tarball polos ke cloud)
- [ ] SSH: key-only, root login off, fail2ban aktif
- [ ] Update cadence: list paket diketahui (Odoo 20, PG17, Debian minor) + proses patch terjadwal; uji restore sebelum patch

## Phase 4 — Data Migration (pilot → produksi)

- [ ] Filestore di-backup & restore (image slide/UMLKM/produk) — `filestore/namlah` dari pilot ke produksi
- [ ] DB dump pilot → restore ke produksi + `odoo-bin -u semua` (update schema bila kode phone berubah)
- [ ] Bersihkan artefak uji dari DB (SMT-SMOKE-*, SMT-PX*, SMT-FINAL*) — sudah dibersihkan sebagian 12 Nov; ulangi audit final:
  - [ ] `project.task` yang ber-prefix SMT- uji
  - [ ] Partner uji & user portal uji
  - [ ] Missalir x_namlah.membership uji
  - [ ] Draft sale.order & invoice uji
  - [ ] Filestore entry yatim piatu (files tanpa referensi DB) — opsional
- [ ] Pastikan migration script berjalan di staging dulu (klon DB) sebelum produksi
- [ ] **Data seed produksi** (tidak ada ekosistem demo): partner Namlah, akun admin, akun Ratu nyata, akun kasir/kurir nyata, koloni nyata pertama (Ganesha/Desa?) + task "Onboarding" awal per role
- [ ] Set email produksi (bukan @namlah.local) di akun nyata
- [ ] Rekonsiliasi koloni: setiap koloni `koloni_*` — di-skip/isi/nyata

## Phase 5 — Cutover Day (runbook ringkas)

1. [ ] Freeze window (informasi ke tim ±24h: siapa, kapan)
2. [ ] Final backup (DB + filestore) + verify dump bisa dibuka
3. [ ] Maintenance page ON (CF Worker / static page apex → 503 “pemeliharaan 10:00–10:30 WIB”)
4. [ ] Apply konfigurasi produksi (proxy, conf, firewall)
5. [ ] Restore data / update modules
6. [ ] Smoke test (lihat Phase 6)
7. [ ] DNS siap (TTL 300) → proxy baru → CF purge
8. [ ] Maintenance OFF; monitor 30 menit pertama rapat

## Phase 6 — Verifikasi Pasca-Cutover

- [ ] `ssllabs.com` ≥ A; tidak ada mixed content warnings
- [ ] `curl -I https://apex` → 301 ke https → 200, HSTS header ada, `server:` tidak membocorkan versi
- [ ] Login Ratu produksi di portal → dashboard 200
- [ ] Login member/kurir nyata → 200; PIN login berfungsi di `/namlah/pin`
- [ ] Kursus eLearning bisa dibuka publik/member & kuis lulus → gate Ratu terbuka
- [ ] Order kasir pilot baru (SMT-* nyata) mencatatkan sale.order + struk + WA
- [ ] `/api/driver/jobs` dengan kredensial nyata → 200
- [ ] App Namlah (release build) terkoneksi ke `https://apex`
- [ ] Backup restore drill (DB dibuka di staging) — buktikan integritas
- [ ] Query error log Odoo ≥ ≥ 0 ERROR/CRITICAL 1 jam pertama
- [ ] Ping uptime tiap 1 menit untuk jam pertama (status page)

## Phase 7 — Pasca-Cutover (Hari 1-14)

- [ ] Uptime & error budget harian (D1, D3, D7, D14)
- [ ] Backup harian berjalan; restore harian diverifikasi mingguan
- [ ] Review akses: hapus akun sementara tim; rotasi kunci sementara
- [ ] TTL DNS naik ke ≥3600s setelah stabil
- [ ] Dokumen runbook: incident SOP (database corrupt? data leak? spam?) tersedia di share tim
- [ ] Rencana roll-forward (bukan rollback) ± 2 minggu; rollback = restore backup pre-cutover
- [ ] Post-mortem tertulis (pembocoran apa pun → dokumen pelajaran)

## Kebijakan pasca-cutover (agar tidak regresi)

- [ ] Semua perubahan kode lewat staging clone; tidak pernah edit langsung di produksi
- [ ] Tidak ada kredensial di repo (audit `.env*`, `odoo.conf` disimpan di server, bukan git)
- [ ] Setiap modul rilis melalui `-u modul` yang terkontrol + backup sebelumnya
- [ ] Rules review: Ratu diverifikasi onboarding + pengawasan berkala
- [ ] Log busuk mingguan → larutan tim

---

## Catatan penting & batasan (jujur)

- Cutover apex/domain + hardening memerlukan **akses registrar DNS, hosting/VPS produksi,
  dan keputusan arsitektur final** yang belum diambil; tanpa itu daftar ini hanya kerangka.
- Pilot (Windows + LAN) sengaja lemah-keamanan: akun default, bind 0.0.0.0, HTTP saja —
  tidak boleh dijadikan internet tanpa Phase 1-4 lengkap.
- `Namlah-Web` (Next.js) harus benar-benar selesai dimatikan dan dilepas dari routing produksi.
- Custom module `namlah_*` belum diaudit keamanan formal; uji penetration sederhana (authz,
  mass assignment, ACL) sebaiknya dilakukan sebelum produksi publik.
