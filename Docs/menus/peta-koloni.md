# `Peta Koloni` — Arsitektur & Review

> Status: Bergantung data/role
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## Label status (pakai persis)

| Label | Arti |
| --- | --- |
| `API lengkap, belum diuji live` | UI + method klien + route backend ditemukan oleh audit statis; smoke test per role belum tercatat. |
| `API lengkap, teruji live` | Ada bukti smoke test tanggal tertentu di `../MENU-SMOKE-YYYY-MM-DD.md`. |
| `Bergantung data/role` | Kode ada; perilaku bergantung seed, koloni, atau role tertentu. |
| `Alias menu lain` | Tidak punya layar sendiri; membuka menu lain. |
| `Statis/simulasi` | Tidak memakai Odoo; data lokal atau iframe simulasi. |
| `Gap teridentifikasi` | Ada ketidaksesuaian kode/kontrak yang belum diperbaiki. |

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Peta Koloni` |
| Kategori | `Koloni` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/map_screen.dart` |
| Layar turunan | `_PinSheet` di file yang sama (kontak/WA), `kai/kai_timetable.dart` (jadwal GAPEKA lokal), `assets/data/angkot_routes.json`, `assets/data/rail_lines.json`, `assets/data/kai_stations.json`, `assets/data/kai_trains.json` |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → pin partner Odoo dimuat untuk koloni aktif → peta menampilkan marker anggota, UMKM, dan transportasi → filter kategori/moda dapat diubah → jalur angkot, rel, dan estimasi KA dari aset lokal ditampilkan → ketuk pin membuka sheet dengan aksi telepon (`tel:`) atau WhatsApp (`https://wa.me/`).
- **Empty state:** Tidak ada pin dengan koordinat valid → peta tanpa marker; filter hanya menampilkan kategori yang memang ada (`_kindsPresent`). Data jalur lokal gagal → SnackBar "Data jalur angkot belum bisa dimuat." atau debug log untuk rel/GAPEKA.
- **Error state:** `fetchPins()` gagal → daftar pin kosong dan error ditampilkan; actor tanpa koloni atau mencoba `koloniCode` lain → `403` "Anda tidak memiliki akses ke lokasi koloni ini."; URL eksternal dibuka dengan `LaunchMode.externalApplication`, sehingga kegagalan bergantung aplikasi perangkat.
- **Batas kewenangan:** Server membatasi `koloniCode`: Ratu/admin boleh lintas koloni, anggota biasa hanya koloninya (`partner.py:104-109`). Klien tidak boleh mengirim koordinat palsu ke peta ini; penulisan lokasi ada di endpoint `POST /api/partners/locations` yang terpisah dan memakai verifikasi PIN portal (`partner.py:150-173`), bukan dari menu Peta Koloni.

## 3. Arsitektur (alur data)

```text
UI widget (MapScreen._loadPins)
  → ApiClient.fetchPins(koloni)
  → GET /api/partners/locations?koloniCode=<code>
  → NamlahPartners.locations (partner.py:98)
  → res.partner (x_namlah_latitude/longitude, koloniCode, phone); roleCode tampilan dari membership aktif, bukan mirror (ADR-002 D3)
  → tidak ada

UI widget (lapisan angkot/rel)
  → rootBundle.loadString(assets/data/angkot_routes.json | rail_lines.json)
  → tidak ada route Odoo
  → parser lokal MapScreen
  → geometri lokal (Wikimedia Commons / OpenStreetMap, ODbL)
  → tidak ada

UI widget (estimasi jadwal KA)
  → kai/kai_timetable.dart
  → rootBundle.loadString(assets/data/kai_stations.json | kai_trains.json)
  → GAPEKA 2025 (data publik gapeka2025.com, bukan real-time)
  → tidak ada

UI widget (sheet pin → telepon/WhatsApp)
  → url_launcher
  → tel:<phone> · https://wa.me/<digits>
  → aplikasi eksternal perangkat
  → bukan Odoo
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `map_screen.dart:61,104-117,134-191,196-203,265-276,638-732` | peta Flutter, filter, sheet pin, atribusi ODbL |
| Klien | `katalog_lanjutan_komunitas.dart:129-131` | `fetchPins(koloni)` → `/api/partners/locations` |
| Route | `GET /api/partners/locations` | `peran=['member'], scope=['koloni']`; `@require_api_session()`; handler memeriksa koloni (`partner.py:98-109`) |
| Controller | `namlah-odoo-addons/namlah_api/controllers/partner.py:98-147` | `namlah_route` deny-by-default + `require_api_session` |
| Model | `res.partner` | `x_namlah_latitude`, `x_namlah_longitude`, `x_namlah_partner_kind`, `x_namlah_role_code`, `x_namlah_koloni_code`, `x_namlah_transport_route`, `phone`; ACL: `perlu verifikasi` |
| Eksternal | Google/Flutter map tiles, `url_launcher` untuk `tel:`/`wa.me`, aset ODbL, GAPEKA 2025 | Bukan API Odoo; tidak ada kredensial di klien |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/partners/locations` | `koloniCode` opsional (default koloni actor) | `source`, `pins[]`, `createdFields` | `403` sesi/koloni lain; `401` anonim |
| `POST /api/partners/locations` (di luar menu ini) | `semutId`, `pin`, `koloniCode`, `latitude`, `longitude`, opsional `transportRoute`; `roleCode` dari body **diabaikan/deprecated** (ADR-002 D3) | `partner` dengan koordinat terbaru | `400` field wajib; `401` PIN salah; `404` partner tidak ada |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: `res.partner` dengan koordinat lengkap dan `x_namlah_koloni_code` aktif; aset `angkot_routes.json`, `rail_lines.json`, `kai_stations.json`, `kai_trains.json` harus tersedia di bundle Flutter.
- Parameter `ir.config_parameter`: tidak ada yang perlu disetel khusus untuk menampilkan peta.
- Layanan eksternal: tile peta, `url_launcher`, dan data GAPEKA 2025 lokal. Sumber jalur angkot/rel memakai lisensi ODbL dan atribusi ditampilkan di UI (`map_screen.dart:276,1019`). Tidak ada API key yang disimpan di dokumen ini.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `map_screen.dart:104-117,134-191,265-276,638-732,1019` |
| Klien | `katalog_lanjutan_komunitas.dart:129-131` |
| Route backend | `partner.py:98-147` (GET locations), `partner.py:150-217` (POST locations, di luar alur baca peta) |
| Commit terakhir terkait | `4b7a144` (commit terakhir yang menyentuh grup berkas Peta Koloni) |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: hanya satu route Odoo yang dipakai menu ini; sisanya adalah aset lokal dan jalur eksternal. Status matriks tetap `Bergantung data/role` karena pin sangat bergantung seed koordinat.
- Risiko: pin tanpa latitude/longitude dibuang klien (`map_screen.dart:117`); jalur KA adalah estimasi dari jadwal, bukan posisi real-time; perubahan GAPEKA perlu memperbarui aset. Atribusi ODbL wajib tetap tampil.
- Perlu keputusan owner: apakah data transportasi real-time akan diintegrasikan atau tetap menjadi lapisan statis; bila real-time, tentukan sumber dan kebijakan lisensinya.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua role` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (filter pin, buka sheet, telepon/WhatsApp, tampilkan jalur lokal).
- [ ] Origin/role jahat ditolak (`403`), termasuk permintaan koloni lain sebagai anggota biasa.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../KAI-RESEARCH.md`](../KAI-RESEARCH.md)
- [`../NAMLAH-FIELDS-AUDIT-2026-11-17.md`](../NAMLAH-FIELDS-AUDIT-2026-11-17.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/README.md`
