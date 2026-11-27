# Catatan migrasi API Odoo 20 — `ir.config_parameter`

> **Catatan versi (26 Nov 2026):** angka versi modul di dokumen ini adalah catatan historis pada saat penulisan, **bukan sumber kebenaran**. Versi aktual: [`VERSIONS.md`](VERSIONS.md) (turunan `__manifest__.py`).


Ditulis 26 Nov 2026 sebagai bagian dari Wave 1 perbaikan repo. Dokumen ini hanya
mencatat perubahan API dan cara verifikasinya; tidak menjalankan Odoo/PostgreSQL
dan **tidak memuat nilai konfigurasi sensitif**.

## Perubahan API

| API lama | API Odoo 20 | Catatan |
|---|---|---|
| `get_param(key, default)` | `get_str(key, default)` | Nilai dan default berupa string. |
| `set_param(key, value)` | `set_str(key, value)` | Penulisan string; pakai setter bertipe untuk tipe lain. |
| `get_bool(key, default)` | `get_bool(key, default)` | **Tidak berubah** — aman dipakai apa adanya. |
| `int(get_str(...))` / `float(get_str(...))` | `get_int(...)` / `get_float(...)` | Varian bertipe tersedia; lebih aman daripada konversi manual. |
| `set_param(...)` untuk angka/bool | `set_int(...)` / `set_float(...)` / `set_bool(...)` | Setter bertipe sesuai nilai yang disimpan. |

Pola akses tetap `env['ir.config_parameter'].sudo()`. Nama kunci konfigurasi
boleh disebut, tetapi **nilainya** (kredensial, secret, pepper, URL privat) harus
berasal dari secret store / variabel lingkungan, bukan hardcode atau dokumen.

> **Versi modul:** selalu ambil dari `__manifest__.py`, bukan dari teks README.
> Contoh terverifikasi: `namlah_core` = `20.0.9.0.1`. Dari 41 modul, hanya 13 yang
> memiliki README per-modul — README bukan sumber kebenaran versi.

## Tiga call site lama yang perlu diperbarui

| # | File | Pemakaian lama | Tindakan |
|---|---|---|---|
| 1 | `namlah-odoo-addons/namlah_api/controllers/livekit.py` | Dua pemanggilan `set_param` di blok pencabutan undangan (sekitar baris 383 dan 394); pembacaan di file yang sama sudah memakai `get_str`. | Ganti keduanya dengan `set_str`. |
| 2 | `namlah-odoo-addons/semut_academy_bridge/controllers/main.py` | Helper `_icp_set()` memakai `set_param` saat parameter belum ada (fallback setelah `search`/`write`); `_icp_get()` sudah memakai `get_str`. | Ganti fallback dengan `set_str`. |
| 3 | `namlah-odoo-addons/namlah_telegram/tests/test_namlah_telegram.py` | `setUp()` menyiapkan flag *dry-run* memakai `set_param`. | Ganti dengan `set_str` (nilai flag tersebut bukan data sensitif). |

Pemanggilan lain di direktori `namlah-odoo-addons` sudah memakai
`get_str`/`get_bool`/`get_int`/`get_float` dan tidak perlu diubah.

## Cara verifikasi

Jalankan dari root working copy; jalankan Odoo/PostgreSQL hanya di lingkungan
 deploy yang disiapkan, bukan sebagai bagian dari penyuntingan dokumen ini.

```bash
# 1. Syntax check untuk ketiga file yang disentuh
python3 -m py_compile \
  namlah-odoo-addons/namlah_api/controllers/livekit.py \
  namlah-odoo-addons/semut_academy_bridge/controllers/main.py \
  namlah-odoo-addons/namlah_telegram/tests/test_namlah_telegram.py

# 2. Guard: tidak boleh ada lagi pemanggilan lama di kode Python addons
grep -R -n -E '\b(get_param|set_param)\b' namlah-odoo-addons --include='*.py'

# 3. Uji Odoo pada database uji (semua nilai di bawah placeholder)
<venv_dir>/bin/python <odoo_src>/odoo-bin -c <config_path> -d <nama_db> \
  -u namlah_api,semut_academy_bridge,namlah_telegram \
  --test-enable --stop-after-init
```

Periksa log untuk `ERROR`/`FAIL`, lalu cek health endpoint:

```bash
curl -fsS http://127.0.0.1:8069/api/odoo/health | python3 -m json.tool
```

Respons minimal yang diharapkan adalah `"status": "connected"`. Detail prasyarat,
venv, `odoo.conf`, dan systemd ada di `Docs/DEPLOY-LINUX-SELFHOST.md`.
