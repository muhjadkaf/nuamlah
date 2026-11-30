# Troubleshooting — Namlah / Odoo 20

Ditulis 26 Nov 2026. Gejala → diagnosa → tindakan. **Jangan menonaktifkan guard,
ACL, atau pemeriksaan Origin sebagai "solusi cepat" di produksi** — lihat
`API-SESSION-TENANT.md` §4–5. Semua perintah memakai placeholder; lihat
`DEPLOY-LINUX-SELFHOST.md`, `RUNBOOK-LOKAL.md`, `RUNBOOK-PRODUKSI.md`.

| Gejala | Penyebab mungkin | Diagnosa | Tindakan |
|---|---|---|---|
| `401 Sesi tidak aktif` pada `/api/*` | Cookie sesi Odoo belum ada/expired; klien memakai PIN API-only untuk endpoint yang butuh sesi web | `curl -i` lihat `Set-Cookie`; cek `require_api_session()` di `namlah_api/controllers/helpers.py` | Login ulang untuk mendapatkan sesi Odoo; PIN fallback hanya untuk jalur API yang memang dirancang API-only (`API-SESSION-TENANT.md` §2) |
| `403 Origin/Referer tidak diizinkan` saat mutasi | Origin tidak masuk allowlist; `namlah.security.origin_check_enabled` default aktif; host berbeda dari `namlah.web_base_url`/same-origin | Periksa header `Origin`/`Referer`, `namlah.security.allowed_origins`, dan host yang dipakai klien | Tambahkan origin ke allowlist oleh owner, atau arahkan klien ke host yang sama. Jangan pakai `cors='*'` (guard menolak) |
| `403 Header X-Namlah-Client wajib` | Flag `namlah.security.require_client_header` aktif | Cek header permintaan native; flag default `False` | Tambahkan header pada klien atau minta owner meninjau flag; jangan menonaktifkan di produksi tanpa keputusan |
| `503 Pemeriksaan keamanan API sedang tidak tersedia` | Pengecualian saat pemeriksaan asal; dekorator fail closed | Lihat log `namlah_api/controllers/_decorators.py` (`_logger.exception`) | Perbaiki konfigurasi/akses `ir.config_parameter`; pertahankan fail closed; eskalasi bila berulang |
| `403 Anda tidak memiliki akses ke koloni ini` / `AccessError` | `assert_koloni_scope()` atau `tenant_env()` menolak koloni di luar scope aktif | Cek actor `koloniCode`, `hr.department` + `x_namlah_koloni_code`, membership `active`, peran, dan `namlah.security.tenant_enforce`; `company_ids` hanya transitional (ADR-002 §7.5, sunset 2026-12-31) | Perbaiki data keanggotaan/department/company pembukuan oleh admin berwenang; jangan mematikan enforce tanpa prosedur insiden & konfirmasi owner |
| Data lintas koloni tetap terlihat | Pekerjaan shadow mode belum selesai; `service_env()` masih dipakai | Aktifkan observasi `namlah.security.tenant_shadow` (default aktif) dan lihat log sekali per `(uid, koloni)` | Migrasi pemanggil ke `tenant_env()`/`koloni_domain()`; uji per peran sebelum mengaktifkan `tenant_enforce` |
| `/api/odoo/health` gagal / bukan `"status": "connected"` | Service Odoo mati, DB tidak tersambung, proxy salah host, atau bridge mati | `systemctl status odoo`, `journalctl -u odoo -n 200`, `curl -fsS http://127.0.0.1:8069/api/odoo/health` dari host | Perbaiki service/DB/proxy sesuai `DEPLOY-LINUX-SELFHOST.md` §4–5; jangan ekspos 8069 langsung ke publik |
| `/app/` 404 pada host produksi | Controller host-gated; Host header salah atau route tunnel belum benar | `curl -H 'Host: <host_produksi>' -I https://<host_produksi>/app/`; lihat `API-BASE-URL.md` | Perbaiki DNS/tunnel/Host sesuai keputusan base URL (belum final untuk produksi — `PRODUCTION-CUTOVER.md`) |
| 500 tanpa pesan ke klien | Error ditelan / logging kurang; konvensi error belum diterapkan di file tersebut | `journalctl -u odoo -f`, cari `ERROR` dengan konteks route/actor; jangan meng-interpolasi rahasia | Perbaiki di source oleh pemilik modul: log `exc_info=True` untuk bug, 4xx spesifik untuk validasi, jangan ubah error jadi 200 (rencana konvensi: `RENCANA-PERBAIKAN-NAMLAH.md` §5, dibaca saja) |
| Update modul gagal / `ir.model.data` tidak ditemukan | XMLID lama dihapus saat reset; modul legacy di-`-u` | Baca `CATATAN-PASCA-RESET-2026-11-26.md`; cocokkan daftar XMLID yang hilang | Jangan `-u` modul legacy; gunakan `-u namlah_lokalmart_accounting` atau migrasikan data XML di staging dulu |
| Migration gagal saat startup | Script `migrations/` tidak tervalidasi (hanya `namlah_api` dan `namlah_project`) | Lihat log fail-fast; cek folder `migrations/<versi>/post-migration.py` dan `RELEASE-CHECKLIST.md` | Hentikan deploy, restore dump yang sudah diuji, perbaiki migrasi di staging; jangan lanjutkan dengan DB setengah berubah |
| Attachment 0-byte / gambar produk kosong | Filestore service user berbeda dari user yang menulis; path lama mesin tertentu | Log `_file_read reading <path>`, bandingkan konfigurasi `data_dir` filestore | Ikuti `CODING-GUIDE.md` (diagnosa attachment) dan `DEPLOY-LINUX-SELFHOST.md` (backup/restore filestore); path host diganti placeholder |
| WebSocket/LiveKit gagal lewat reverse proxy | Header `Upgrade`/`Connection` atau UDP/TURN tidak diteruskan | `DEPLOY-LIVEKIT-2026-11-15.md`, cek host `rtc.*` dan config proxy | Perbaiki konfigurasi proxy/TURN oleh owner infra; uji 2-device belum selesai (`RTC-DISCUSS-PROPOSAL.md`) |
| Dashboard/KPI atau notifikasi kosong | Kualitas data: koloni/SO tanpa `x_koloni_code`, data dihapus saat reset | `BERANDA-KPI-NOTIFIKASI-2026-11-20.md` §backfill; cek `koloni_domain()` | Backfill data di staging dengan persetujuan owner; jangan mengubah domain deny-by-default |
| Login PIN gagal setelah deploy | KDF scrypt/legacy fallback atau rate limit DB aktif | Cek tabel `namlah.pin.credential`, flag `namlah.pin.legacy_cleanup`, tabel rate limit; jangan baca/catat PIN | Uji verifikasi sekali pakai (upgrade legacy), tunggu jendela rate limit; eskalasi bila hash tidak cocok |
| Guard deny-by-default gagal di CI | Route `/api/...` memakai `@http.route`, tanpa `peran`/`scope`, atau `cors='*'` | `python scripts/check_deny_by_default.py --enforce` (dari root repo) | Perbaiki deklarasi route di source oleh pemilik modul; jangan mengubah guard untuk menyembunyikan temuan |

## Prinsip saat insiden

1. Ampel dulu status quo: catat waktu, host/logical route, actor (bukan secret),
   perubahan terakhir, dan dump/backup yang tersedia.
2. Gunakan rollback sesuai `RUNBOOK-PRODUKSI.md` §4 bila perubahan sudah menyentuh
   skema/data.
3. Semua perubahan flag/produksi butuh konfirmasi owner; item `[isi]` pada
   `PRODUCTION-CUTOVER.md` tetap terbuka.
