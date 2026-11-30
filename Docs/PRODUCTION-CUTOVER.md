# Production Cutover — status pasca-Wave 2 (26 Nov 2026)

> **Status dokumen 26 Nov 2026.** Versi sebelumnya (18 Nov 2026) ditulis ulang
> sesuai hasil Wave 1–3. Detail teknis/checklist milik owner tetap ada di
> `../namlah-odoo-addons/NAMLAH_CUTOVER_CHECKLIST.md` dan
> `../namlah-odoo-addons/NAMLAH_ODOO_ONLY_ROADMAP.md` — dokumen ini **tidak**
> mengambil alih status produksi dan **tidak** menutup item `[isi]`.

## 1. Yang sudah diuji / diverifikasi

- Tes Odoo pada database uji `nml`: **72 tes, 0 failed / 0 error** (hasil terakhir
  Wave 3, 26 Nov 2026). Cakupan tujuh modul: `namlah_api`, `namlah_catalog`,
  `namlah_jastip`, `namlah_pinjam`, `namlah_security`, `namlah_telegram`,
  `namlah_whatsapp` — lihat `VERSIONS.md` untuk label status & versi manifest.
- Perbaikan yang sudah masuk dan diuji di sesi ini:
  - KDF PIN scrypt + salt per user, upgrade sekali dari kredensial legacy;
    pembersihan legacy hanya lewat flag eksplisit.
  - Rate limit berbasis database (bukan hanya proxy).
  - Flag 2FA `/code` default aman (`namlah.auth.totp.allow_server_code = False`).
  - ACL multi-company diperketat; scope koloni server-side; record rule Project
    tetap dimiliki `namlah_project` (ADR-001).
  - Drift API Odoo 20: `get_str`/`set_str`, `group_ids`, `ir.cron` tanpa argumen/
    `numbercall`.
  - Guard deny-by-default dimigrasikan ke 0 pelanggaran pada **281 route/102 file**
    `/api/` per 30 Nov 2026; angka **242 route** adalah snapshot historis sebelum
    port endpoint akses dan perubahan gate ADR-002. Cara menjalankan ada di
    `RELEASE-CHECKLIST.md`. CI sudah menjalankan
    `check_deny_by_default.py --enforce --check-inventory --enforce-adr002`
    (tanpa `continue-on-error`). **Angka pelanggaran tidak ditulis** karena dapat
    berubah.
  - Flag keamanan baru beserta default: `API-SESSION-TENANT.md` §4.
- Verifikasi lingkungan pasca-reset 26 Nov 2026 (dari
  `CATATAN-PASCA-RESET-2026-11-26.md`): health bridge live, `/app/` 200 pada host
  yang diizinkan dan 404 pada host lain; struktur akuntansi baru terpasang.

Ini adalah bukti **uji lokal**, bukan persetujuan cutover produksi.

### Persiapan sisi repo untuk target `nml`

Repo sudah menyiapkan jalur cutover ke server yang memakai DB `nml`:

- Webapp Namlah disajikan modul `namlah_web` di `/app`, host-gated untuk
  `namlah.lokal.or.id`; build wajib memakai `--base-href /app/`
  (`deploy/build-namlah-web.sh`).
- Bus kontrol Alkaff dan proxy `/alkaff/api/` ada di `deploy/serve.py` +
  `deploy/alkaff-web.service`; console `/app` mem-proxy ke bus yang sama.
- `addons_path` contoh memuat `toko-alkaf/odoo/addons` untuk `alkaff_catalog`.

Ini **persiapan kode**, bukan perpindahan domain. Backend reward/QR lama dan
addon `alkaff_custom_request` masih belum ada di repo; item `[isi]` infra/owner
di bawah tetap berlaku.

## 2. Masih menunggu keputusan owner / infra — `[isi]`

1. **Domain & registrar:** apex/host final, skema `apex`+`www` vs subdomain: `[isi]`.
2. **Hosting produksi:** VPS/bare metal/cloud, OS, kapasitas, dan siapa operatornya: `[isi]`.
3. **TLS & reverse proxy:** terminasi TLS, header `X-Forwarded-*`, WebSocket,
   batas upload; port `8069` tidak di-bind publik tanpa proxy. Eksekusi: owner/infra.
4. **Backup:** pemilik, frekuensi, retensi, enkripsi, dan uji restore ke DB uji: `[isi]`.
5. **SMTP transaksional** untuk OTP email/reset PIN: `[isi]`.
6. **Monitoring & alerting:** uptime, log, dan siapa yang merespons insiden: `[isi]`.
7. **Base URL produksi final & penonaktifan deployment proxy lama:** `[isi]`;
   keputusan umum sudah ada (`API-BASE-URL.md`: klien langsung ke Odoo).
8. **Flag produksi:** nilai origin allowlist dan waktu mengaktifkan
   `namlah.security.require_client_header` / `namlah.security.tenant_enforce`:
   **belum diputuskan** (butuh uji per peran & konfirmasi owner).
9. **Reseed produk/jasa lama setelah reset katalog:** **belum diputuskan**
   (`CATATAN-PASCA-RESET-2026-11-26.md`).
10. **Ratifikasi kontrak API publik** (`namlah-spec`) sebagai produksi: **belum diputuskan**.
11. **Backup DB + uji restore** sebelum perubahan skema/ACL ADR-001/ADR-002:
    `[isi]` (pemilik/infra). Artefak lokal bukan pengganti backup produksi.
12. **Jendela `-u` modul** untuk perubahan schema/XML yang menyertai audit ini:
    `[isi]`; belum dijadwalkan dan belum dieksekusi di produksi.
13. **Smoke kredensial** pasca deploy/`-u` (login per peran, 401/403, scope
    koloni, 2FA `/code`): **belum dijalankan**; nilai kredensial tetap di luar
    repo.

Catatan audit 30 Nov 2026: pemakaian `company_id` sebagai mirror satu ledger
dalam modul yang diaudit berstatus
`ADR-002 §7.5 transitional (sunset: 2026-12-31)` dan **bukan** pembeda koloni.
Catatan ini tidak mengubah status produksi di atas.

Sebelum item di atas ditutup oleh pemiliknya, jalankan hanya prosedur
`RUNBOOK-LOKAL.md`; `RUNBOOK-PRODUKSI.md` memerlukan konfirmasi owner eksplisit.

## 3. Kredensial & hygiene

- Kredensial pilot lama sudah dirotasi pada sesi sebelumnya; skrip `seed_*`/
  `verify_*` membaca nilai dari environment. **Kredensial akun GitHub yang pernah
  terekspos harus tetap dianggap compromised dan sudah/perlu dirotasi oleh
  pemiliknya** — pencabutan/rotasi dilakukan di luar repo. Tidak ada nilai,
  penyedia detail token, atau lokasi berkas rahasia yang boleh ditulis di sini
  maupun di dokumen lain.
- Gunakan placeholder `<...>` untuk host, DB, user, dan path. Artefak sesi lokal
  (`cookies*.txt`, `.env.*`, `*.dump`, `odoo.conf`) tercakup `.gitignore`.

## 4. Prosedur rollback

### 4.1 Kode saja (tanpa perubahan skema/data)

```bash
cd <workspace>
git revert <commit_rilis>            # atau checkout tag sebelumnya sesuai kebijakan owner
sudo systemctl restart odoo
# Bila data/aset ikut berubah: -u <modul> --stop-after-init
```

### 4.2 Database + filestore (bila skema/data berubah)

1. Stop service Odoo; **jangan** menimpa dump asli.
2. Pastikan dump produksi + filestore terakhir tersimpan **di luar host** dan
   sudah pernah diuji restore ke staging. Pola perintah:
   `pg_restore -c -h <db_host> -U <db_user> -d <db_target> <backup>.dump`
   (detail: `DEPLOY-LINUX-SELFHOST.md` §6).
3. Kembalikan tag/kode sebelumnya, start service, ulangi smoke
   `RUNBOOK-PRODUKSI.md` §3.
4. Kembalikan nilai flag ke konfigurasi semula (nama saja; tanpa nilai rahasia)
   dan verifikasi 401/403, scope koloni, serta 2FA `/code`.
5. Catat waktu, operator, dump yang dipakai, dan hasil verifikasi.

### 4.3 Artefak lokal (bukan backup produksi)

Dump sebelum perbaikan Wave 1–3 berada di
`/tmp/opencode/nml_before_fix.dump` sebagai **artefak lokal pada mesin kerja**.
File itu **dilarang disalin ke repo**, bukan pengganti backup produksi, dan
tidak boleh dipakai sebagai satu-satunya sumber rollback produksi.

## 5. Rujukan

`RELEASE-CHECKLIST.md` · `RUNBOOK-PRODUKSI.md` · `TROUBLESHOOTING.md` ·
`API-SESSION-TENANT.md` · `VERSIONS.md` · `CHANGELOG.md` ·
`CATATAN-PASCA-RESET-2026-11-26.md`
