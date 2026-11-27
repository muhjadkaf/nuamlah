# Pilot Lokal — Namlah Superapp tanpa Vercel (PC Windows ini)

Tujuan: membuktikan Namlah Superapp bisa jalan **self-hosted di PC ini** — Odoo 20 Community + Next.js production — menggantikan Vercel tanpa mengubah kode aplikasi.

## Apa yang sudah terverifikasi di PC ini

| Item | Hasil |
|---|---|
| `npm run build` (Next.js 15 production) | ✅ sukses |
| `next start` port 3000 → `GET /` | ✅ 200 |
| `GET /api/odoo/health` | ✅ `ok:true`, target `127.0.0.1:8069 / namlah`, uid 2 |
| `GET /api/odoo/schema-audit` | ✅ `ok:true`, 14/14 models ready, 0 missing, 0 mismatch |
| Task Scheduler `Namlah-Odoo` (logon + 5s) | ✅ Running, auto-start setelah login |
| Task Scheduler `Namlah-Web` (logon + 15s) | ✅ Running, delay agar Odoo siap dulu |
| Kode aplikasi | **0 perubahan khusus Vercel** — tidak ada `@vercel/*`, tidak ada `vercel.json`, tidak ada `runtime='edge'`, tidak ada hardcoded URL |

> Catatan: `lib/odooBridge/schemaAudit.ts` menerima nama field alternatif versi Odoo baru
> (`group_ids`, `db_datas`) — spec audit tetap ketat, hanya toleran pada rename Odoo 16/20.

## URL pilot

- Superapp (login): http://localhost:3000 (LAN: http://192.168.3.6:3000)
- Odoo backend: http://localhost:8069 (`admin` / `admin` — **ganti!**)

## Auto-start (sudah terpasang)

- Task `Namlah-Odoo` → `C:\Users\semua\odoo\start-namlah-odoo.cmd` (logon, delay 5s)
- Task `Namlah-Web` → `C:\Users\semua\odoo\start-namlah-web.cmd` (logon, delay 15s)

Cek status: `Get-ScheduledTask -TaskName "Namlah-*"` · Jalankan manual: `Start-ScheduledTask -TaskName "Namlah-Odoo"` · Hentikan: `Stop-ScheduledTask -TaskName "Namlah-Odoo"` (lalu tutup proses yang tersisa via Task Manager/`Get-CimInstance Win32_Process -Filter "name='python.exe'"`).

Wrapper web memakai **ODOO_URL/ODOO_DB/ODOO_USERNAME/ODOO_PASSWORD** lokal (lihat isi file) — menimpa `.env.local`. Kosongkan blok `set` untuk fallback ke `.env.local` (SaaS odoo.com).

## Sengaja dipertahankan

- `namlah-superapp/.env.local` **tidak diubah** — masih menunjuk ke produksi SaaS.
- `NAMLAH_BRIDGE_WRITES=false` di wrapper lokal — tulis live belum aktif sampai seed/migrasi data selesai dan audit hijau (memang hijau sekarang).

## Opsional: HTTPS + domain tanpa port forwarding

Pakai **Cloudflare Tunnel** (gratis, PC di belakang NAT tetap aman):
1. Buat domain/free subdomain + tambahkan ke Cloudflare.
2. `winget install Cloudflare.cloudflared`
3. `cloudflared tunnel login` → `cloudflared tunnel create namlah` → buat `C:\Users\semua\.cloudflared\config.yml`:
   ```yaml
   tunnel: <UUID>
   credentials-file: C:\Users\semua\.cloudflared\<UUID>.json
   ingress:
     - hostname: nama.domainmu.com
       service: http://localhost:3000
     - service: http_status:404
   ```
4. DNS: arahkan `nama.domainmu.com` ke tunnel (`cloudflared tunnel route dns namlah nama.domainmu.com`).
5. Jadikan `cloudflared service install` / task scheduler saat logon.
6. Jangan lupa origin tetap `no-store` (sudah dikonfigurasi di `next.config.mjs`).

## Cutover dari Vercel (urutan yang aman)

1. ✅ Build lokal hijau, health + schema-audit hijau (selesai).
2. Seed/migrasi data ke instance lokal (atau biarkan kosong untuk pilot).
3. Aktifkan `NAMLAH_BRIDGE_WRITES=true` di wrapper web, uji flow tulis (register → sale.order → proof → driver accept/complete → publish).
4. Setelah lolos §10 acceptance di standar — arahkan user ke URL pilot (atau Cloudflare Tunnel domain).
5. Baru setelah itu matikan/hapus project Vercel: **Project → Settings → Delete Project** + hapus `VERCEL_OIDC_TOKEN` dan env var produksi dari file lokal/Vercel; jangan lupa nonaktifkan domain Vercel bila terdaftar.
6. Produksi nyata = VPS (bukan PC ini) — gunakan VPS Ubuntu + nginx + Let's Encrypt; lihat checklist VPS di bawah.

## Checklist VPS (produksi sesungguhnya)

- Ubuntu 24.04, 2 vCPU, 4 GB RAM, 40 GB disk, pg 16/17, Odoo 20 lihat panduan resmi + `namlah_core` dst. dari folder ini.
- odoo.conf: `workers = 2`, `proxy_mode = True`, ganti `admin_passwd` master, ganti password admin Odoo, `db_filter` ketat.
- Next.js: `output: 'standalone'` di next.config + jalankan dengan systemd (`next start`) atau Docker Compose (odoo + postgres + web dalam satu file).
- nginx TLS (certbot) di depan Next (3000) + Odoo (8069 bila perlu).
- Backup harian: `pg_dump namlah` + folder `filestore` Odoo (foto, lampiran).
- Disk: pantau usage — instance di PC ini sisa ~2.3 GB.

## Trouble laporan cepat

- Port 8069/3000 sibuk → proses lama belum mati: `Get-CimInstance Win32_Process | ? CommandLine -match 'odoo|next'` → `Stop-Process -Id <pid>`.
- Web 500 / health gagal → cek Odoo hidup (`http://127.0.0.1:8069/web/login`), cek wrapper web (`set` lines), cek `odoo.log`.
- Audit merah → field/model hilang: jalankan `-u namlah_core,namlah_project,...` lalu restart Odoo.
- Setelah reboot, logon penting agar Task Scheduler jalan.
