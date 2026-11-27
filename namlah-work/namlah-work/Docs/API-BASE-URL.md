# API Base URL — Keputusan Arsitektur

**Status (14 Nov 2026): KEPUTUSAN DIAMBIL — proxy Vercel dihentikan. Semua klien langsung ke Odoo.**

14 Nov 2026 — keputusan owner: **proxy `namlah-lokalmart.vercel.app` dipensiunkan dari
sekarang.** Semua klien langsung ke Odoo:

| App | Base URL (mulai 14 Nov 2026) | Env override (`--dart-define=`) |
|-----|------------------------------|--------------------------------|
| namlah-mobile | `https://namlah.lokal.or.id` | `NAMLAH_API_BASE` |
| namlah-customer | `https://namlah.lokal.or.id` | `LOKALMART_API_BASE` |
| namlah-driver | `https://namlah.lokal.or.id` | `DRIVER_API_BASE` |
| namlah-agen | `https://namlah.lokal.or.id` | `AGEN_API_BASE` |
| namlah-umkm | `https://namlah.lokal.or.id` | `LOKALMART_API_BASE` |

(Untuk pilot LAN: `http://192.168.3.6:8069`. Untuk produksi: domain produksi saat cutover —
lihat `PRODUCTION-CUTOVER.md`; `--dart-define=...API_BASE=https://<domain-produksi>` wajib
di-set eksplisit saat release build.)

## Sisa pekerjaan untuk mengeksekusi keputusan ini

1. ~~Ubah default `api_client.dart` keempat app (mobile/driver/agen/umkm) dari
   `https://namlah-lokalmart.vercel.app` ke `https://namlah.lokal.or.id`.~~
   **Selesai untuk `namlah_app` (14 Nov 2026)** — default kini `https://namlah.lokal.or.id`;
   customer portal (flavor `lokalmart`, `CustomerApiClient`) override via `LOKALMART_API_BASE`.
   App driver/agen/umkm diarsipkan (`archive/`) jadi item ini tertutup.
2. Matikan/ nonaktifkan deployment Vercel (`namlah-lokalmart.vercel.app`) — owner action.
3. Smoke test per app setelah build (`smoke_pilot.cjs` perlu `NAMLAH_SMOKE_PASSWORD`).
4. Update README masing-masing app + `namlah-mobile` (sudah menyebut host lama).
5. **Web customer portal (14 Nov 2026):** `LOKALMART_API_BASE=https://mart.lokal.or.id`
   — same-origin lewat website kedua Odoo "LokalMart Web" (modul `lokalmart_web`),
   bukan lewat proxy. Tunnel route `mart.lokal.or.id → 127.0.0.1:8069` (satu entry
   di Cloudflare Tunnel `namlah`, dibuat via API 14 Nov 2026).
6. **Web Namlah (14 Nov 2026):** superapp di `https://namlah.lokal.or.id/app/` —
   modul `namlah_web`, controller `/app/<path>` host-gated, build Flutter web dengan
   `--base-href /app/`. Sama dengan Android karena satu codebase (cookie same-origin
   lewat `namlah.lokal.or.id`).

Prinsip: **satu host untuk semua klien**; beda `--dart-define` hanya per environment
(pilot LAN ↔ pilot tunnel ↔ produksi), bukan per app.
