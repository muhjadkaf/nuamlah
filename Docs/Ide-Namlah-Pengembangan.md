# Ide Pengembangan Namlah — PostgreSQL Cloud Gratis + Odoo di PC (Kode di GitHub)

> ⚠️ **SUPERSEDED — 15 November 2026.** Ide ini diserap ke
> **`Docs/Spesifikasi-Namlah-Yayasan.md`** §9 sebagai **opsi terbuka (belum ada
> keputusan)**, bukan rancangan aktif. Statusnya tetap: belum diputuskan, belum
> diimplementasi; tidak ada VPS; semua di PC Windows; offline-first wajib. Subjek
> entitas hukum (yayasan/koperasi) ada di spec baru, bukan di sini.

> **Status:** IDE / draf — belum diputuskan, belum diimplementasi. Ditulis 14 Nov 2026.
> Diskusi sumber: sesi owner + agent (14 Nov 2026). Konteks: owner sering pindah lokasi;
> ingin 2 PC bisa dipakai sebagai komputasi Odoo secara bergantian/redundant, dengan
> database PostgreSQL tetap aman di cloud dan kode di GitHub.
> Dokumen pasangan: `Perencanaan-Namlah.md` (status Namlah), `Perencanaan-Lokalmart.md` (sisi dagang).

## 1. Latar belakang & tujuan

- Odoo butuh PostgreSQL. Secara default Odoo connect ke PG lokal, tapi **bisa diarahkan
  ke PG remote** lewat `db_host`/`db_port`/`db_user`/`db_password` (+ `db_replica_host`
  untuk read-replica, dan `db_system` untuk bus/notifikasi lintas PC).
- Owner sering berpindah lokasi → ingin PC bisa dipakai dari mana saja; kode
  disinkronkan lewat GitHub, **data permanen tetap di cloud** (satu source of truth).
- Tujuan akhir (ideal): 2 PC online sekaligus sebagai "redundant" — salah satu mati,
  yang lain lanjut; kalau bisa aktif-aktif.

## 2. Inti konsep (kode di GitHub, data di cloud)

GitHub **bukan tempat menjalankan Odoo** — hanya tempat sinkronisasi kode. Alurnya:

```
GitHub (private repo)
├─ custom addons/           modul Namlah/LokalMart kustom
├─ odoo.conf.example        template (TANPA password)
├─ README.md                cara setup di PC baru
└─ scripts/backup.ps1       pg_dump terjadwal
        │ clone/pull
        ▼
PC A (rumah) ──┐        ┌──────────────────────────────┐
               ├───────►│ PostgreSQL cloud (Neon dst.)   │  ← satu-satunya source of truth
PC B (laptop) ─┘  konek └──────────────────────────────┘
```

- Tiap PC: clone → install Odoo 20 + dependency → isi `odoo.conf` lokal (di `.gitignore`) → jalan.
- PC rusak/hilang? Clone di PC lain; data tidak ikut hilang karena ada di cloud.
- Attachment Odoo (PDF invoice, upload-an) default tersimpan di **filestore lokal PC**
  → wajib dipindah ke DB/cloud (lihat §5), kalau tidak, file tercecer antar PC.

## 3. Opsi PostgreSQL gratis (per Nov 2026 — harga/limit sering berubah, cek ulang)

| Layanan | Gratis | Batasan Free Tier | Catatan |
|---|---|---|---|
| **Neon** (rekomendasi) | Permanen, tanpa kartu kredit | 1 GB storage/project, 100 CU-hour compute/bln, 5 GB egress, scale-to-zero 5 menit | Tidak di-pause karena idle; multi-AZ storage; pooling built-in |
| **Supabase** | Ya | 500 MB, **di-pause setelah 7 hari tidak aktif**, 2 project aktif | ERP bisa "kebanjiran tidur" — kurang cocok |
| **Aiven** | Ya | 1 CPU / 1 GB RAM / 1 GB storage, region terbatas | Hanya eksperimen kecil |
| **Render** | 90 hari | Hapus DB free setelah 90 hari | ❌ |
| **Oracle Cloud Always Free** | Ya | Self-host PG di VM ARM (1–4 OCPU/24 GB), perlu kartu kredit | Kontrol penuh, kapasitas besar, tapi admin sendiri |

**Kandidat fallback "sangat murah"**: Neon Launch ± $15/bln bila data outgrow 1 GB.

## 4. Apakah 2 PC aktif-aktif ke 1 DB cloud itu aman?

Aman untuk data (transaksi dijamin PostgreSQL, constraint di level DB), **tapi** ada
syarat agar benar-benar "redundant":

1. **Cron**: Odoo 20 mengunci cron di level baris (`FOR NO KEY UPDATE SKIP LOCKED` di
   `ir_cron`) → job yang sama tidak dieksekusi bersamaan di 2 PC. Tetap opsional matikan
   cron di PC cadangan (`max_cron_threads = 0`).
2. **Attachment**: set system parameter `ir_attachment.location = db` (file ikut ke DB
   cloud), atau shared `data_dir`, atau object storage (Cloudflare R2/B2 free 10 GB).
3. **Session login**: disimpan di filesystem PC → user login ulang saat pindah PC;
   solusi: sticky session di load balancer / shared `data_dir/sessions`.
4. **Load balancer** (nginx/HAProxy) + `proxy_mode = True` + `web.base.url` di domain
   agar HTTP/websocket transparan antar PC.
5. **Database tetap single point of failure** — tanpa HA-DB (streaming replication /
   managed HA / PITR), "redundant" hanya di tier aplikasi.
6. Kedua PC wajib: versi Odoo 20 sama, addons & dependency identik, sinkron via git.
7. Latensi: Odoo cerewet ke DB — koneksi jauh/lambat = Odoo lemot; pilih region terdekat,
   jaringan stabil (VPN/Tailscale).

## 5. Catatan kapasitas & risiko (penting untuk owner)

- **Neon Free 1 GB storage** — Odoo kosong bisa ~300–500 MB; PDF/invoice cepat memenuhi.
  Monitor; upgrade bila mendekati ±700 MB.
- **100 CU-hour/bln** — PC menyala nonstop (0.25 CU × 24 jam × 30 hari ≈ 180 CU-jam)
  akan melebihi jatah; free tier cocok untuk pemakaian "saat dibutuhkan", bukan 24/7.
- **Backup wajib manual** — free tier tidak punya backup layak pakai. Jadwalkan
  `pg_dump -h <host> -U <user> -d <db> -Fc` ke Google Drive/Dropbox (Task Scheduler/cron).
- **Keamanan**: `sslmode=require`, password kuat, jangan expose 5432 ke publik
  (VPN/SSH tunnel), repo GitHub **private**, jangan commit `odoo.conf` asli.
- **Lisensi**: kode Community boleh di repo; **kode Enterprise JANGAN di-push** ke
  GitHub (melanggar lisensi & subscription Odoo). Push hanya custom addons.
- **Privasi data**: data ERP = data pribadi pelanggan/karyawan → perhatikan UU PDP.
- GitHub = penyimpanan kode saja, bukan hosting; PC tetap "server"-nya saat dipakai.

## 6. Rekomendasi awal (untuk diputuskan owner)

1. GitHub private repo untuk kode + template konfigurasi.
2. **Neon Free** sebagai DB cloud untuk uji coba & pemakaian ringan (bukan always-on 24/7).
3. `ir_attachment.location = db` agar file ikut ke cloud.
4. Task Scheduler menjalankan `pg_dump` mingguan → Drive.
5. Begitu pilot dipakai rutin / storage mentok → Neon Launch (± $15/bln) atau managed PG HA.
6. Alternatif keras: Oracle Cloud Always Free VM → self-host PG (gratis selamanya,
   kapasitas besar, tapi admin sendiri + signup kartu kredit).

## 7. Pertanyaan terbuka

- Region Neon terdekat dari lokasi owner (latensi)?
- Seberapa besar data historis yang akan dimigrasi ke cloud? (menentukan 1 GB cukup atau tidak)
- Apakah PC akan menyala 24/7, atau hanya saat owner bekerja?
- Perlu 2 PC aktif-aktif penuh (+LB), atau bergantian (satu standby) saja?
- Backup: ke Drive owner, atau object storage (R2/B2)?

_Disusun 14 Nov 2026 dari diskusi owner–agent; belum ada keputusan/implementasi._
