# Runbook produksi — Odoo 20 Namlah

Ditulis 26 Nov 2026. **Sumber status produksi tetap
`../namlah-odoo-addons/NAMLAH_CUTOVER_CHECKLIST.md` dan
`PRODUCTION-CUTOVER.md`** — runbook ini adalah prosedur, bukan klaim bahwa infra
produksi final sudah tersedia. Path absolut mesin tertentu sengaja tidak dipakai;
lihat `DEPLOY-LINUX-SELFHOST.md` untuk prasyarat, `odoo.conf`, systemd, proxy/TLS,
dan backup.

> **Kewajiban konfirmasi owner — WAJIB sebelum mengeksekusi:** freeze deploy,
> perubahan domain/DNS/TLS, perubahan flag keamanan (terutama
> `namlah.security.tenant_enforce` dan `namlah.security.require_client_header`),
> restore DB, dan publikasi rilis. Tidak ada konfirmasi = jalan terus hanya pada
> staging.

## 1. Preflight (sebelum deploy)

1. **Versi:** regenerasi/cek `VERSIONS.md` terhadap 41 manifest; pastikan README
   root & addons sinkron. Lihat `RELEASE-CHECKLIST.md`.
2. **Backups:** dump DB produksi + filestore terbaru, **simpan di lokasi di luar
   host**, dan uji restore ke staging. Jangan taruh dump di repo.
   - Artefak lokal sebelum perbaikan Wave 1–3:
     `/tmp/opencode/nml_before_fix.dump` hanya sebagai **bukti lokal** di mesin
     kerja; **jangan disalin ke repo** dan jangan dianggap backup produksi.
3. **Freeze:** tidak ada migrasi data/import besar bersamaan dengan deploy.
4. **Flag:** catat nilai sebelumnya (nama saja, bukan nilai rahasia) untuk
   `namlah.security.*` dan `namlah.auth.totp.allow_server_code`.
5. **Guard:** `python scripts/check_deny_by_default.py --enforce` dari root repo;
   CI dalam mode enforce. Jangan menurunkan mode guard agar deploy "lolos".

## 2. Deploy

```bash
cd <workspace>
git pull --ff-only                         # atau checkout tag rilis yang disetujui
# Perubahan Python: restart service
sudo systemctl restart odoo
# Perubahan XML/CSV/aset atau migrasi: update modul yang berubah saja
<venv_dir>/bin/python <odoo_src>/odoo-bin -c <config_path> -d <nama_db_target> \
  -u <daftar_modul_yang_berubah> --stop-after-init
```

Urutan migrasi: `namlah_api` dan `namlah_project` memiliki `migrations/`; baca
`RELEASE-CHECKLIST.md` dan catat hasilnya. Jangan menjalankan `-u` modul legacy
yang XMLID-nya dihapus pasca-reset tanpa persiapan data — lihat
`CATATAN-PASCA-RESET-2026-11-26.md`.

## 3. Smoke pasca-deploy (maks. 30 menit observasi)

```bash
curl -fsS http://127.0.0.1:8069/api/odoo/health | python3 -m json.tool
curl -fsS -o /dev/null -w '%{http_code}\n' https://<host_produksi>/app/
curl -fsS -o /dev/null -w '%{http_code}\n' https://<host_produksi>/api/odoo/health
```

Checklist minimal:

- [ ] Health internal: `"status": "connected"`; `writes enabled` sesuai ekspektasi.
- [ ] Host `/app/` mengembalikan 200 pada host yang diizinkan dan 404 pada host lain.
- [ ] Login sesi Odoo + endpoint `/api/*` yang butuh sesi merespons 401 bila anonim.
- [ ] Role gate (member/ratu/admin) dan scope koloni masih benar; tidak ada
      akses lintas koloni dari akun uji.
- [ ] Mutasi API dengan Origin tidak dikenal ditolak (403) bila
      `namlah.security.origin_check_enabled` aktif; klien native tetap bisa
      dipakai sesuai `require_client_header`.
- [ ] Endpoint `/api/admin/authenticator/code` tetap 410 untuk akun dengan TOTP
      aktif (`namlah.auth.totp.allow_server_code` default aman).
- [ ] Log Odoo: tidak ada `ERROR`/`FAIL` baru yang tidak dijelaskan; token/secret
      tidak muncul di log.
- [ ] Observasi 30 menit: 5xx, latensi, dan antrian notifikasi stabil.

## 4. Rollback

Pilih **satu** jalur, catat alasan & operator, dan minta konfirmasi owner untuk
produksi.

### 4.1 Rollback kode saja (tidak ada perubahan skema/data)

```bash
cd <workspace>
git revert <commit_rilis>            # atau checkout tag sebelumnya sesuai kebijakan
sudo systemctl restart odoo
# Bila perubahan XML/aset ikut: -u <modul> --stop-after-init
```

### 4.2 Rollback DB + filestore (bila skema/data berubah)

1. Stop service Odoo.
2. Restore dump yang sudah diuji ke DB target (atau ke DB baru lalu alihkan
   konfigurasi setelah verifikasi) — pola perintah ada di
   `DEPLOY-LINUX-SELFHOST.md` §6.
3. Pulihkan filestore yang sesuai dari arsip off-site.
4. Kembalikan kode/tag sebelumnya, `sudo systemctl start odoo`.
5. Ulangi smoke §3 dan verifikasi flag/Origin kembali ke nilai semula.
6. Laporkan: waktu mulai/selesai, dump yang dipakai, modul yang di-`-u`, hasil uji.

**Jangan** memakai `/tmp/opencode/nml_before_fix.dump` sebagai satu-satunya sumber
rollback produksi: itu artefak lokal sementara, bukan arsip produksi.

## 5. Eskalasi

- 401/403 yang tidak bisa dijelaskan ⇒ jangan mematikan guard; eskalasi ke pemilik
  API/keamanan dengan konteks `route`, peran, kode koloni, dan correlation id
  (tanpa cookie/secret).
- 500 massal / migrasi gagal ⇒ stop deploy, jalankan rollback, eskalasi owner.
- Perubahan perilaku kontrak API ⇒ butuh keputusan owner terpisah; jangan
  "diperbaiki" diam-diam di luar keputusan tersebut.

Lihat juga `TROUBLESHOOTING.md`, `API-SESSION-TENANT.md`, `PRODUCTION-CUTOVER.md`.
