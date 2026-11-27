# Runbook lokal — Odoo 20 Namlah

Ditulis 26 Nov 2026. Semua path di bawah **relatif terhadap checkout** atau
berupa placeholder `<...>`; isi dari environment/secret store lokal, bukan nilai
rahasia di repo. Prasyarat lengkap: `DEPLOY-LINUX-SELFHOST.md`.

> **Kewajiban konfirmasi owner:** tidak ada aksi di runbook ini yang menyentuh
> database produksi. Bila `<nama_db>` bukan DB uji, **berhenti** dan minta
> konfirmasi owner.

## 1. Bootstrap sekali

```bash
git clone <url_repo> <workspace>
cd <workspace>
python3 -m venv <venv_dir>
<venv_dir>/bin/pip install -r <odoo_src>/requirements.txt
```

Buat DB uji dan user DB sesuai `DEPLOY-LINUX-SELFHOST.md` §2–3. Salin
`odoo.conf.example` (bila tersedia) ke `<config_path>`; isi `db_password`,
`admin_passwd`, dan variabel lingkungan dari secret store. Pastikan
`http_interface = 127.0.0.1`, `list_db = False`, dan `addons_path` memuat
`<workspace>/namlah-odoo-addons`.

## 2. Start / stop / restart

```bash
<venv_dir>/bin/python <odoo_src>/odoo-bin -c <config_path>      # foreground
sudo systemctl start odoo                                       # atau service
sudo systemctl restart odoo
sudo systemctl stop odoo
journalctl -u odoo -f
```

Perubahan **Python** cukup dengan restart. `-u <modul>` hanya diperlukan bila ada
perubahan data XML/CSV/aset. Sumber: `../namlah-odoo-addons/README.md`,
`DEPLOY-LINUX-SELFHOST.md`.

## 3. Install / update modul (DB uji)

```bash
<venv_dir>/bin/python <odoo_src>/odoo-bin -c <config_path> -d <nama_db> \
  -i namlah_security,namlah_api,namlah_pinjam,namlah_catalog,namlah_jastip,namlah_whatsapp,namlah_telegram \
  --stop-after-init

<venv_dir>/bin/python <odoo_src>/odoo-bin -c <config_path> -d <nama_db> \
  -u namlah_api,namlah_catalog,namlah_jastip,namlah_pinjam,namlah_security,namlah_telegram,namlah_whatsapp \
  --test-enable --stop-after-init
```

Tujuh modul di atas adalah cakupan tes Wave 1–3; status dan versinya ada di
`VERSIONS.md`. Modul dengan `migrations/` (`namlah_api`, `namlah_project`)
wajib dicatat urutan migrasinya di `RELEASE-CHECKLIST.md`. Perhatikan
`CATATAN-PASCA-RESET-2026-11-26.md`: jangan `-u` modul legacy yang XMLID-nya sudah
dihapus sebelum migrasi data disiapkan.

## 4. Seed idempoten & data uji

Jalankan skrip pilot hanya pada DB uji dengan variabel lingkungan yang disiapkan:

```bash
cd <workspace>/namlah-odoo-addons
python seed_elearning_pilot.py       # contoh; lihat daftar skrip seed_*.py / seed_*.cjs
node seed_driver_pilot.cjs
```

Skrip `seed_*`/`verify_*` membaca kredensial dari env (mis. `ODOO_PASSWORD`);
**jangan** mengetik nilai rahasia di baris perintah yang terekam di shell history.
Artefak `cookies*.txt` diabaikan oleh `.gitignore` — hapus setelah uji bila perlu.

## 5. Verifikasi lokal

```bash
# 1. Kesehatan API (internal)
curl -fsS http://127.0.0.1:8069/api/odoo/health | python3 -m json.tool
# Expected: "status": "connected"

# 2. Verifikasi lokal addons
cd <workspace>/namlah-odoo-addons && node verify_local_odoo.cjs

# 3. Guard deny-by-default (dari root repo)
cd <workspace>
python scripts/check_deny_by_default.py --enforce
python scripts/tests/test_guard_deny_by_default.py
python scripts/check_project_owner.py

# 4. Sinkronisasi versi (tanpa Odoo)
python3 - <<'PY'
import ast, glob, os
for p in sorted(glob.glob('namlah-odoo-addons/*/__manifest__.py')):
    print(os.path.basename(os.path.dirname(p)), ast.literal_eval(open(p).read())['version'])
PY
```

Bandingkan output butir 4 dengan `VERSIONS.md` (41 baris). Bandingkan angka/status
dari butir 2–3 dengan `RELEASE-CHECKLIST.md`; jangan menyalin angka guard yang
dapat berubah ke dokumen permanen.

## 6. Reset data uji (hati-hati)

- **UI/DB uji:** hapus hanya record yang dibuat seed pilot, bukan company/partner
  sistem. Simpan dump uji sebelum penghapusan: `pg_dump -Fc <nama_db> >
  backups/<nama_db>_<tanggal>.dump` (di luar repo; `.dump` diabaikan git).
- **Kode:** `git checkout -- <path>` hanya untuk file yang belum menjadi
  pekerjaan orang lain. Tidak ada perubahan source/CI/guard dari runbook ini.
- **Restoredump uji:** lihat `DEPLOY-LINUX-SELFHOST.md` §6.

## 7. Masalah umum

Lihat `TROUBLESHOOTING.md`. Untuk gejala 401/403 sesi/role dan 403 Origin/Header,
periksa flag di `API-SESSION-TENANT.md` §4 sebelum mengubah konfigurasi.
