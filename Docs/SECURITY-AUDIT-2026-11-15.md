# Security Audit & Hardening — Odoo Production Lokal (15 Nov 2026)

> ⚠️ **SUPERSEDED — 26 Nov 2026 (untuk status keamanan terkini).** Audit ini adalah
> snapshot 15 Nov 2026 (topologi host lama sudah diredaksi menjadi placeholder).
> Pengganti: `API-SESSION-TENANT.md` (sesi, tenant & flag keamanan baru),
> `PRODUCTION-CUTOVER.md` (status & rotasi kredensial), dan
> `DEPLOY-LINUX-SELFHOST.md` (setup host). Temuan historis tetap dipertahankan.

> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


**Target:** `<odoo_dir>` (service `NamlahOdoo`, DB `namlah`, Odoo 20.0 post-20261111), diekspos via Cloudflare Tunnel ke `namlah.lokal.or.id` + LAN `192.168.3.6:8069`.
**Mode:** audit read-only — **tidak ada perubahan yang dilakukan** di server/aplikasi. Hardening yang disarankan = action owner (banyak butuh restart / akses Cloudflare / dashboard).
**Pemohon & konteks:** owner meminta tes + hardening; konsisten dengan `Perencanaan-Namlah.md` §10 (perubahan Odoo = action owner / repo + dokumentasi).
**Secret (password/kunci) sengaja diredaksi dari dokumen ini.**

## Ringkasan eksekutif

| # | Temuan | Severity | Catatan |
|---|--------|----------|---------|
| 1 | Odoo bind `0.0.0.0:8069` — bypass Cloudflare WAF dari LAN | Tinggi | Pilot LAN memang disengaja, tapi production harus 127.0.0.1 + tunnel |
| 2 | `pg_hba.conf`: `local all all trust` + `local replication trust` | Tinggi | TCP sudah `scram-sha-256` ✓, hanya socket/named-pipe yang trust |
| 3 | `/web/database/manager` → HTTP 200, form create/backup/drop tersaji | Tinggi | `list_db=False` menonaktifkan eksekusi, tapi permukaan serangan harus ditutup di proxy |
| 4 | Secret plaintext di disk: `odoo.conf` (`admin_passwd`, `db_password`), `pg_superuser_password.txt`, backup `.dump` tidak terenkripsi | Tinggi | Asumsi docs "dump terenkripsi host" **tidak sesuai** — file `.dump` tersimpan polos |
| 5 | Service `NamlahOdoo` jalan sebagai `SYSTEM` menjalankan kode dari `<user_home>/...` (user-writable) | Sedang–Tinggi | Eskalasi privilege bila akun user dikompromi |
| 6 | Ollama bind `0.0.0.0:11434` tanpa auth | Sedang | Siapa pun di LAN bisa pakai model lokal |
| 7 | Thread `odoo.service.httpd` Exception → quitting (2026-11-15 09:04); `ir.attachment()._gc_file_store()` gagal 09:26 & 09:42 | Sedang | Kemungkinan service jalan degraded — perlu cek owner |
| 8 | Header keamanan hilang: tidak ada HSTS; CSP/XFO hanya di `/web/login`; `session_id` cookie tanpa `Secure` & `SameSite`; `http://` balas 200 (bukan 301→https) | Sedang | Cloudflare: Always Use HTTPS + HSTS; perbaiki flag cookie via proxy |
| 9 | Disk C: tersisa ~10,5 GB | Sedang | Backup 1,13 GB filestore + log 29 MB + pgdata lama |
| 10 | `odoo.log` tanpa rotation, 29 MB, 1740 baris `ERROR`, 982 baris `CRITICAL` (kritis historis 14 Nov, sudah incident `pgdata-rusak`) | Rendah–Sedang | Kebanyakan historis pasca-incident; tetap perlu rotasi & review |
| 11 | Service/task drift & config tertinggal: `cloudflare/config.yml` masih placeholder (tunnel produksi jalan pakai `--token-file` dari `<tunnel_credential_file>`) | Rendah | Dokumentasi/infra drift |
| 12 | `workers = 0` (threaded) | Info | OK untuk skala pilot; untuk produksi perlu evaluasi multi-worker |
| 13 | Cookie `session_id`/`frontend_lang` terbit dari root page publik | Info | By design Odoo; perhatikan Secure flag (#8) |

## Hal yang sudah BAIK (terverifikasi)

- `list_db = False` + `proxy_mode = True` di `odoo.conf` ✓
- PostgreSQL TCP hanya `127.0.0.1/32` & `::1/128`, `scram-sha-256` ✓; port 5432 tidak bind ke LAN ✓
- API terproteksi menjawab **401** tanpa sesi (`/api/partners/locations`, `/api/koloni/kanban`, `/api/activity`, `/api/odoo/schema-audit`) ✓
- `/api/odoo/health` tetap publik (200) sesuai kebutuhan monitoring ✓
- `GET /xmlrpc/2/common` → 405 ✓
- `x-content-type-options: nosniff` terkirim ✓; `Server: cloudflare` (tidak bocor stack detail) ✓
- ACL file sensitif (`odoo.conf`, backup) hanya milik `SYSTEM`/`Administrators`/akun `semua` (single-user PC) — tidak world-readable ✓
- Protected API rate-limit PIN 5×/15 menit (sesuai Fase A–C yang selesai; **bukan diuji ulang** — di luar scope 15 menit ini)
- Backup terakhir ada (2026-11-14: pre-checkout, pre-namlah_web_backend, namlah.dump) + filestore 1,13 GB ✓ (restore drill OK per docs 14 Nov)

## Rekomendasi hardening (urut prioritas; semua = action owner/manual)

1. **Bind Odoo ke 127.0.0.1** (`http_interface = 127.0.0.1`) — tunnel Cloudflare tidak butuh LAN bind; pilot LAN bisa tetap via tunnel hostname atau dibatasi Windows Firewall inbound ke IP pilot saja. Perlu restart service.
2. **`pg_hba.conf`: ganti `trust` → `scram-sha-256`** untuk baris `local`; reload PG.
3. **Cloudflare (owner, dashboard):** Always Use HTTPS = ON; HSTS (`includeSubDomains`, max-age bertahap); WAF rule block `/web/database/*`; rate-limit rule untuk `/api/auth/login`, `/api/semut/verify`, PIN endpoints; (opsional) custom header `Referrer-Policy`/`Permissions-Policy`.
4. **Rotasi secret:** `admin_passwd` (Odoo master), `db_password` role `odoo`, isi `pg_superuser_password.txt`; hapus/enkripsi file plaintext (`pg_superuser_password.txt`); enkripsi backup `.dump` at-rest (age/7z+GPG) — atau pindahkan ke storage terpisah.
5. **Block `/web/database/*` di edge** meskipun `list_db=False`; pertimbangkan hapus `admin_passwd` dari odoo.conf (pakai env/secret file bila memungkinkan tanpa mengubah Odoo).
6. **Service account:** jalankan `NamlahOdoo` sebagai user khusus (bukan SYSTEM) dengan write-access terbatas ke folder venv/addons yang read-only + data dir terpisah; pindahkan venv keluar dari profil user bila memungkinkan.
7. **Ollama:** bind `127.0.0.1` (setting `OLLAMA_HOST`) — atau firewall inbound blokir 11434 dari LAN.
8. **Perbaiki flag cookie:** pastikan Odoo membaca `X-Forwarded-Proto=https` (Cloudflare mengirimnya; `proxy_mode=True` sudah aktif) sehingga `session_id` dapat `Secure; SameSite=Lax`; verifikasi via ulang curl `-I`.
9. **Log & disk:** rotasi `odoo.log` (mis. 30 hari / 10 MB via Windows Task Scheduler + `Copy-Item`/`move` sebelum rotasi, atau jalankan Odoo dengan logrotate setara); hapus `pgdata-rusak-20261113` setelah konfirmasi; pantau free disk ≥ 20 GB.
10. **Investigasi 2 hal hari ini:** (a) CRITICAL `Thread odoo.service.httpd Exception occurred, quitting...` pukul 09:04 — cek apakah semua worker/cron masih hidup; (b) `ir.attachment()._gc_file_store()` gagal — kemungkinan izin/path filestore; cek via UI/`ir_attachment` dan log penuh sekitar waktu kejadian.
11. **Restart ternyata belum dilakukan** (Perencanaan-Namlah.md §10, adendum 15 Nov: "Restart server Odoo = action owner"). Setelah hardening #1 & #2/#6, restart tetap action owner — jadwalkan, lalu verifikasi `/api/odoo/health` + 401 protected endpoints pasca-restart.
12. **`odoo.conf.bak*` & backup lama:** pindahkan ke backup terenkripsi yang sama; jangan tinggal plaintext di root folder.

## Yang TIDAK dilakukan (by design)

- Tidak ada perubahan konfigurasi, service, firewall, atau data apa pun.
- Tidak ada percobaan eksploitasi (brute-force PIN, dump DB, dll.).
- Restore drill tidak diulang (diverifikasi 14 Nov 2026 OK).
- Secret tidak ditulis ulang di dokumen ini.

## Drift dokumen yang teramati

- `PRODUCTION-CUTOVER.md` berjudul "per 18 Nov 2026" — tanggal melebihi hari ini (15 Nov 2026).
- Klaim "Password sementara PIC tetap di `odoo.log`" — log masih memuat secret; rotasi disarankan (temuan #4).
- `cloudflare/config.yml` contoh masih placeholder — konfigurasi aktif ada di service `Cloudflared` (`--token-file <tunnel_credential_file>`); dokumentasikan lokasi asli config agar setup-tunnel.ps1 tidak membingungkan.

*Auditor: agent sesi lokal, 2026-11-15. Verifikasi ulang: setelah action owner dieksekusi, jalankan ulang checklist: header/cookie (#8), bind 8069 (#1), `pg_hba` (#2), disk (#9).*
