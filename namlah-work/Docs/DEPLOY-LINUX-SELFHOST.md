# Deploy Linux / self-host — Odoo 20 Namlah

Panduan ringkas dan platform-netral (Linux) untuk menggantikan instruksi path
absolut mesin tertentu di `namlah-odoo-addons/README.md`. **Semua nilai di bawah
adalah placeholder**: isi dari secret store / variabel lingkungan pada host
deploy, jangan ditulis di repo atau dokumen.

## 1. Prasyarat

- Server Linux (mis. Ubuntu 24.04 LTS atau Debian 12) dengan akses sudo dan
  ruang kosong minimal 5–8 GB untuk source, database, dan filestore.
- PostgreSQL 17 beserta client (`pg_dump`, `pg_restore`).
- Python sesuai `requirements.txt` Odoo 20, `python3-venv`, `git`, `build-essential`,
  `libpq-dev`, `libxml2-dev`, `libxslt1-dev`, `libzip-dev`, `libsasl2-dev`.
- Source Odoo 20.0 dan checkout monorepo ini. `addons_path` harus memuat
  `<odoo_src>/addons`, `<workspace>/namlah-odoo-addons`, dan (opsional)
  `<oca_addons_dir>`.
- `wkhtmltopdf` opsional, hanya bila perlu cetak PDF report.

## 2. Virtual environment & source

```bash
sudo -u postgres createuser --createdb <db_user>   # bila belum ada
sudo -u postgres createdb -O <db_user> <nama_db>
git clone <url_repo> <workspace>
python3 -m venv <venv_dir>
<venv_dir>/bin/pip install --upgrade pip
<venv_dir>/bin/pip install -r <odoo_src>/requirements.txt
```

## 3. `odoo.conf` (placeholder)

Simpan di `<config_path>` dengan kepemilikan service user dan mode `640`;
file ini sudah diabaikan oleh `.gitignore`.

```ini
[options]
addons_path = <odoo_src>/addons,<workspace>/namlah-odoo-addons,<oca_addons_dir>
db_host = <db_host>
db_port = 5432
db_user = <db_user>
db_password = <dari secret store>
admin_passwd = <dari secret store>
http_port = 8069
http_interface = 127.0.0.1
proxy_mode = True
list_db = False
logfile = <log_path>
; log_level = warn
; data_dir = <filestore_dir>
```

`db_password`, `admin_passwd`, dan variabel lingkungan lain berasal dari secret
store pada host; **jangan** menulis nilainya di repo atau dokumen. Nama flag
keamanan Odoo yang dipakai aplikasi (tanpa nilai rahasia) ada di
`API-SESSION-TENANT.md` §4.

## 4. Reverse proxy & TLS

Terminasi TLS dilakukan di Caddy/Nginx di depan Odoo; `8069` tidak boleh
diekspsos langsung ke publik. Konfigurasi proxy wajib meneruskan header
`X-Forwarded-Host`, `X-Forwarded-Proto`, `X-Forwarded-For`, mengizinkan
WebSocket (`Upgrade`/`Connection`) untuk fitur diskusi/LiveKit, dan menetapkan
batas upload sesuai kebutuhan attachment. Host produksi final dan keputusan
domain/TLS masih `[isi]` — lihat `PRODUCTION-CUTOVER.md` dan checklist cutover
milik owner. Setelah proxy aktif, verifikasi dengan Host yang diizinkan:

```bash
curl -fsS https://<host_produksi>/api/odoo/health | python3 -m json.tool
```

## 5. systemd (auto-start)

Buat `<unit_path>` dengan isi berikut, lalu aktifkan:

```ini
[Unit]
Description=Odoo 20 (Namlah)
After=network.target postgresql.service

[Service]
Type=simple
User=<service_user>
Group=<service_group>
WorkingDirectory=<odoo_src>
EnvironmentFile=<secret_env_file>
ExecStart=<venv_dir>/bin/python <odoo_src>/odoo-bin -c <config_path>
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now odoo
sudo systemctl status odoo
```

`<secret_env_file>` berisi variabel lingkungan (lihat tabel di README addons),
dimiliki service user, mode `600`, dan tidak di-commit.

## 6. Verifikasi health & modul

```bash
curl -fsS http://127.0.0.1:8069/api/odoo/health | python3 -m json.tool
journalctl -u odoo -f
```

Respons minimal yang diharapkan: `"status": "connected"`. Untuk install/update
modul dan uji Odoo:

```bash
<venv_dir>/bin/python <odoo_src>/odoo-bin -c <config_path> -d <nama_db> \
  -i namlah_core --stop-after-init
<venv_dir>/bin/python <odoo_src>/odoo-bin -c <config_path> -d <nama_db> \
  -u namlah_core --test-enable --stop-after-init
```

Perubahan kode Python (controller/model) cukup dengan restart service; `-u <modul>`
hanya diperlukan bila ada perubahan data XML/CSV/aset modul. Catatan kompatibilitas
API Odoo 20 ada di `Docs/ODOO20-API-NOTES.md`.

## 7. Backup & restore

```bash
# Database (format custom; *.dump sudah diabaikan git)
pg_dump -Fc -h <db_host> -U <db_user> <nama_db> > namlah_$(date +%F).dump

# Filestore attachment
tar czf namlah_filestore_$(date +%F).tar.gz -C <filestore_parent> <filestore_dir>

# Restore ke database uji
pg_restore -c -h <db_host> -U <db_user> -d <nama_db_target> namlah_$(date +%F).dump
```

Simpan arsip di lokasi di luar host, uji restore secara berkala ke database uji,
dan jangan menyertakan kredensial di skrip backup. Artefak uji lokal
(`cookies*.txt`, `*.dump`, `.env.*`) sudah tercakup dalam `.gitignore`.
Dump lokal `/tmp/opencode/nml_before_fix.dump` hanya bukti mesin kerja, **bukan**
backup produksi dan tidak disalin ke repo (`PRODUCTION-CUTOVER.md` §4.3).

## 8. Guard, runbook & rilis

```bash
# Dari root repo; tidak menjalankan Odoo/PostgreSQL
python scripts/check_deny_by_default.py --enforce
python scripts/tests/test_guard_deny_by_default.py
python scripts/check_project_owner.py
```

CI menjalankan guard deny-by-default dalam mode enforce (pemilik CI). Untuk
prosedur harian dan insiden lihat `RUNBOOK-LOKAL.md`, `RUNBOOK-PRODUKSI.md`,
`TROUBLESHOOTING.md`, `RELEASE-CHECKLIST.md`, dan `VERSIONS.md`.
