# Implementasi Fase 1 — Transportasi & Tiket Kereta di Odoo

> Status: Fase 1 (read + seed). Tanggal: 2026-11-27.
> Modul: `namlah_transport`. Tidak ada transaksi/booking; tidak ada kredensial di berkas ini.

## Model

Lima model di `namlah-odoo-addons/namlah_transport/models/transport_catalog.py`:

| Model | Isi utama | Kunci unik |
| --- | --- | --- |
| `x_namlah.transport.route` | kode, relasi, moda (`angkot`/`akdp`/`rail`), warna, polyline JSON, cache jarak/durasi, estimasi tarif, atribusi, rentang berlaku | `(x_source, x_code, x_mode)` |
| `x_namlah.transport.fare.rule` | rute, jenis, dasar/per-km/min/maks, IDR, `x_estimate_only=True` | natural `(route, kind)` saat seed |
| `x_namlah.rail.station` | kode, nama, lat/lng, sumber, aktif | `(x_source, x_code)` |
| `x_namlah.rail.train` | kode, nama, stasiun awal/akhir, kelas, sumber, aktif | `(x_source, x_code)` |
| `x_namlah.rail.stop` | kereta, urutan, stasiun, tiba/berangkat (ms), offset hari | `(x_train_id, x_sequence)` |

Data seed bersifat **global**: `company_id=False`, `x_koloni_code` kosong.
ACL (`security/ir.access.csv`) hanya memberi akses; pembatasan koloni ada di controller.

## Endpoint (semua GET, session + actor wajib)

Semua memakai `@namlah_route(..., peran=['member'], scope=['koloni'])`,
`@require_api_session()`, `get_actor()`, `json_error()`, dan domain koloni server-side.
Tidak ada `cors='*'`.

| Path | Ringkasan |
| --- | --- |
| `/api/transport/routes` | Daftar ringkas rute; `mode=all\|angkot\|akdp\|rail` (default `all`, invalid → 400), `q` opsional; tanpa polyline; urut `x_code` |
| `/api/transport/routes/<int:route_id>` | Detail + `lines` + atribusi; 404 bila di luar domain |
| `/api/rail/stations` | `q` opsional (min 2 karakter), `limit` default 100/maks 500 (menampung 465 stasiun GAPEKA) |
| `/api/rail/journeys/search` | `from`, `to`, `startMs`, `maxTransfers` (≤3), `maxResults` (≤50); jadwal dengan transfer, `disclaimer='ESTIMASI'`; `journeys: []` bila kosong |
| `/api/transport/reference/sources` | Sumber unik dari route, station, train, dan fare rule |

Actor tanpa koloni (selain admin) ditolak 403. Admin boleh lintas koloni.
Record milik koloni lain tidak tampil untuk non-admin.

## Cara seed

Skrip: `scripts/seed_transport_catalog.py`, dijalankan lewat `odoo shell` setelah modul terpasang.

```sh
# dry-run (default): hitung perubahan + checksum, TANPA menulis
SEED_MODE=dry-run odoo shell -d <db> --no-http < scripts/seed_transport_catalog.py

# tulis: upsert natural key, commit per model
SEED_MODE=write odoo shell -d <db> --no-http < scripts/seed_transport_catalog.py
```

Sumber:

- `packages/namlah_shared/lib/src/transport_routes.dart` → 12 rute (AWKOT/DAMRI).
  Jarak = rata-rata haversine per arah; durasi = `ceil(km / kecepatan * 60)` dengan
  20 km/jam angkot dan 40 km/jam DAMRI; tarif referensi Rp 4.000 / Rp 15.000.
  Sumber `Wikimedia Commons/ODbL-1.0`, lisensi `ODbL-1.0`,
  URL `https://commons.wikimedia.org/wiki/Data:Jalur_Lintasan_Angkutan_Kota_Jember.map`,
  `x_effective_to=2026-11-30` (data lama).
- `apps/namlah_app/assets/data/kai_stations.json` + `kai_trains.json` → 465 stasiun,
  1.934 kereta, 45.304 perhentian. Sumber `GAPEKA 2025`,
  URL `https://www.gapeka2025.com/api/v1`, `x_effective_to=2026-11-30`.

Ulangi seed setelah write: harus `0 perubahan`.

## Asumsi

- Modul baru dipilih sesuai rekomendasi desain; `namlah_angkot` tetap statis.
- Referensi global dibaca oleh koloni mana pun; filter "koloni actor ATAU global"
  diterapkan di server, bukan lewat domain ACL.
- URL Wikimedia memakai halaman data yang namanya tercatat di
  `apps/namlah_app/README.md` (bagian Kredit); desain tidak menuliskan URL lengkap.
- Lisensi GAPEKA tidak dinyatakan sebagai lisensi terbuka; field `x_license`
  untuk data KA sengaja dikosongkan, label sumber tetap `GAPEKA 2025`.
- Tarif KA dihitung di controller mengikuti `kai_route.dart` (per-kelas + km)
  dan selalu berlabel `ESTIMASI`; seed fare rule hanya untuk rute angkot/AKDP
  karena seed tidak membuat rute `rail`.
- `x_arrival_ms`/`x_departure_ms` relatif terhadap `x_day_offset`; pada 22
  perhentian, berangkat lewat tengah malam sehingga `x_departure_ms` boleh
  melebihi 86.400.000 demi menjaga monoton.
- Jadwal GAPEKA 2025 berlaku sampai 2026-11-30; GAPEKA 2026 mulai 2026-12-01.

## Cara uji (tanpa mengubah DB produksi)

```sh
PYTHONPATH=/home/mintbag/odoo-dev/odoo-20.0.post20261114 \
  /home/mintbag/odoo-dev/venv/bin/python -m compileall -q \
  namlah-odoo-addons/namlah_transport

python3 scripts/check_deny_by_default.py --write-inventory
python3 scripts/check_deny_by_default.py --enforce --check-inventory
python3 scripts/check_menu_docs.py --enforce
```

Idempotensi diverifikasi dua cara:

1. Tanpa DB memakai `env` mock: seed ulang pada data yang sudah ada menghasilkan
   `perubahan=0` untuk kelima model. Perbandingan Many2one memakai `id`, sehingga
   recordset lama dan baru yang menunjuk ke baris yang sama tidak dihitung sebagai
   pembaruan.
2. Pada DB `nml`: `SEED_MODE=write` dijalankan dua kali. Jalankan pertama menulis
   47.238 perubahan (12 rute + 12 aturan tarif + 465 stasiun + 1.934 kereta +
   45.304 perhentian, sebagian diperbarui setelah perbaikan relasi stasiun);
   jalankan kedua `0 perubahan`.

Catatan perbaikan saat verifikasi:

- `odoo shell` menjalankan skrip lewat stdin sehingga `__file__` tidak tersedia;
  seed memakai fallback `Path.cwd()`.
- Odoo 20 tidak punya `model.flush()`; seed memakai `env.flush_all()`.
- `existing_station_ids` wajib dihitung ulang setelah commit stasiun; jika tidak,
  relasi kereta/perhentian menjadi null.
- `_date_iso` menerima `date` maupun string ISO; `x_license`/`x_source_url`
  dibaca dengan `getattr` karena aturan tarif tidak punya kolom itu.

Bukti verifikasi (2026-11-27, lihat `MENU-SMOKE-2026-11-27.md`):

- 4 akun uji × 5 endpoint → **26/26 cek OK** (termasuk login dan uji negatif).
- Tanpa sesi → 401; `POST /api/auth/login` dari origin jahat → 403; actor tanpa
  koloni → 403; rute koloni lain → 404.
- Rekaman koloni lain dibuat sementara lalu dihapus; koloni akun uji dipulihkan.
  Tidak ada kata sandi yang dicetak, ditulis, atau diubah.
- `flutter analyze --no-pub lib` pada `apps/namlah_app`: 0 error, 0 warning.
- Pemeriksaan pada working tree (termasuk pekerjaan Pustaka/akademi yang belum
  di-commit): `check_deny_by_default.py --enforce --check-inventory` → 0
  violation pada 275 route / 100 file; `check_menu_docs.py --enforce` → 31 doc,
  489 route, 0 masalah. Commit Fase 1 hanya menambahkan 5 route transport ke
  baseline inventory; entri Pustaka yang sudah ada di `HEAD` tidak diubah.
- Hanya `odoo-nml.service` yang direstart; `odoo-pusaka.service` tetap inactive
  dan health `http://127.0.0.1:8071/api/odoo/health` mengembalikan 200.
