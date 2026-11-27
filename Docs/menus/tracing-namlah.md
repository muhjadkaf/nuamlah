# `Tracing Namlah` — Arsitektur & Review

> Status: API lengkap, teruji live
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
| Label launcher | `Tracing Namlah` |
| Kategori | `Koloni` |
| Role yang melihat | `admin` (`beranda_screen.dart:403-410`) |
| `instituteOnly` | ya (`beranda_screen.dart:409`) |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/trace_screen.dart` |
| Layar turunan | `trace_batch.dart` (batch, generate serial, bulk edit, kardus), `trace_sheets.dart` (passport serial, transfer, update), sheet pemindai QR di dalam `trace_screen.dart` |

## 2. Perilaku semestinya

- **Happy path:** Admin membuka menu → tiga tab: Dashboard, Serial, Batch & Cetak → dashboard memuat ringkasan unit/batch/kardus dan expire → tab Serial mencari/filter unit, memindai QR, membuka passport serial, lalu mentransfer atau mengubah data → tab Batch membuat batch, generate serial, bulk edit, dan membuat kardus → setiap perubahan kepemilikan/status ditulis ke ledger.
- **Empty state:** Tidak ada unit/batch → angka dashboard `0` dan daftar kosong; kode hasil pindai tidak ditemukan → error "Kode tidak ditemukan." dari klien; belum ada partner → pencarian transfer kosong.
- **Error state:** Fetch/aksi gagal → SnackBar atau `friendlyError`; backend mengembalikan `403` "Hanya Admin Institute." pada 16 handler (`trace_admin.py:256,287,310,352,363,427,490,523,535,553,633,648,659,707,765,779`), `404` bila serial/kardus/batch tidak ada, dan `400` untuk payload transfer/bulk/generate tidak valid.
- **Batas kewenangan:** Dua lapis pemeriksaan: launcher `instituteOnly` hanya untuk `admin` (`beranda_screen.dart:445-450`), UI menampilkan layar kunci bila `roleCode != 'admin'` (`trace_screen.dart:23,39-59`), dan seluruh handler memanggil `is_admin(actor)` walaupun decoratornya `peran=['member'], scope=['koloni']`. Kode QR publik (`/q/<code>`) bukan berarti admin Tracing bisa diakses publik.

## 3. Arsitektur (alur data)

```text
UI widget (_DashboardTab._load)
  → ApiClient.fetchTraceSummary()
  → GET /api/trace/summary
  → NamlahTraceApi.summary (trace_admin.py:253)
  → x_namlah.qr.unit + x_namlah.qr.batch + x_namlah.qr.carton
  → tidak ada layanan eksternal

UI widget (tab Serial)
  → ApiClient.fetchTraceUnits / fetchTraceUnit / traceLookup
  → GET /api/trace/units · GET /api/trace/units/<serial> · POST /api/trace/lookup
  → trace_admin.list_units / unit_passport / lookup (trace_admin.py:629,645,532)
  → x_namlah.qr.unit + x_namlah.qr.ledger
  → tidak ada

UI widget (sheet transfer / update serial)
  → ApiClient.tracePartners / traceTransfer / updateTraceUnit
  → GET /api/trace/partners · POST /api/trace/transfer · PATCH /api/trace/units/<serial>
  → trace_admin.partners_lookup / transfer / update_unit (trace_admin.py:762,550,656)
  → res.partner + res.company + product.template + x_namlah.qr.ledger
  → tidak ada

UI widget (tab Batch & Cetak)
  → ApiClient.fetchTraceBatches / createTraceBatch / generateTraceSerials
  → GET /api/trace/batches · POST /api/trace/batches · POST /api/trace/batches/<id>/generate
  → trace_admin.list_batches / create_batch / generate_serials (trace_admin.py:284,307,424)
  → x_namlah.qr.batch + x_namlah.qr.unit + x_namlah.qr.ledger
  → tidak ada

UI widget (kartus & bulk edit)
  → ApiClient.createTraceCarton / traceBulkEdit
  → POST /api/trace/cartons · POST /api/trace/units/bulk-edit
  → trace_admin.create_carton / bulk_edit_units (trace_admin.py:487,704)
  → x_namlah.qr.carton + x_namlah.qr.unit + x_namlah.qr.ledger
  → tidak ada

UI widget (seed demo dashboard)
  → ApiClient.seedTraceDemo()
  → POST /api/trace/seed-demo
  → trace_admin.seed_demo (trace_admin.py:776)
  → x_namlah.qr.batch/unit/carton/ledger
  → tidak ada
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `trace_screen.dart:12-23,38-59,118-142,343-365,617,771-780`; `trace_batch.dart:45-196,585-595`; `trace_sheets.dart:52-562` | Tiga tab + sheet; scanner menormalkan URL `/trace/<code>` atau `/q/<code>` menjadi serial uppercase (`:774-780`) |
| Klien | `chatter_auth_qr_trace.dart:235-377` | 16 method dengan route `/api/trace/*` |
| Route | lihat §4; inventaris memuat **16 entri** `/api/trace/*`, bukan 17 | `peran=['member'], scope=['koloni']` di decorator; `is_admin(actor)` di handler |
| Controller | `trace_admin.py:253-851` | Semua handler memakai `service_env()` + `.sudo()` untuk model QR |
| Model | `x_namlah.qr.unit`, `x_namlah.qr.batch`, `x_namlah.qr.carton`, `x_namlah.qr.ledger`, `res.partner`, `product.template`, `res.company` | ACL/company scope rinci: `perlu verifikasi` |
| Eksternal | tidak ada | QR dicetak/dipindai di perangkat; tidak ada webhook luar dalam modul ini |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/trace/summary` | tanpa query | `totalUnits`, `byStatus`, `nearExpiry30`, `expired`, `batches`, `cartons` | `403` bukan admin |
| `GET /api/trace/batches` | `q`, `status`, `factory_id`, `product_id` | `items[]` | `403` bukan admin |
| `POST /api/trace/batches` | field batch (pabrik, produk, tanggal produksi/expired) | `item` | `400` validasi; `403` bukan admin |
| `GET /api/trace/batches/<id>` | `id` batch | `item` | `403`; `404` batch tidak ada |
| `PATCH /api/trace/batches/<id>` | field partial | `item` | `400`; `403`; `404` |
| `POST /api/trace/batches/<id>/generate` | `qty` | `generated`, `sampleSerial`, `lastSerial`, `item` | `400` qty invalid; `403`; `404` |
| `POST /api/trace/cartons` | `unitIds[]` | `item` | `400` unit tidak valid; `403` |
| `GET /api/trace/cartons/<id>` | `id` kardus | `item` | `403`; `404` |
| `POST /api/trace/lookup` | `code` (serial unit atau kode kardus) | detail unit/kardus | `400` kode kosong; `403`; `404` kode tidak ditemukan |
| `POST /api/trace/transfer` | `code`, `toKind`, `toPartnerId`/`toCompanyId`, `location`, `note`, `status` | hasil transfer + ledger | `400` tujuan invalid; `403`; `404` |
| `GET /api/trace/units` | `q`, `status`, `batch_id`, `factory_id`, `product_id`, `owner_kind`, `expiry`, `limit`, `offset` | `items[]`, `total` | `403` bukan admin |
| `GET /api/trace/units/<serial>` · `PATCH /api/trace/units/<serial>` | serial uppercase; PATCH berisi field partial | `item` | `403`; `404` serial tidak ada; `400` field invalid |
| `POST /api/trace/units/bulk-edit` | `filters`, `set` | `updated` | `400` filter/set invalid; `403` |
| `GET /api/trace/partners` | `q` | `items[]` | `403` bukan admin |
| `POST /api/trace/seed-demo` | `factoryCode`, `qty` | ringkasan data demo | `400` validasi; `403` bukan admin |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: actor admin dengan sesi terverifikasi; pabrik/partner dan produk untuk membuat batch; `x_namlah.qr.*` tersedia; project/tidak ada ketergantungan task. Untuk transfer perlu partner atau company tujuan yang valid.
- Parameter `ir.config_parameter`: tidak ada yang disetel khusus; flag keamanan mutasi umum berlaku (`_decorators.py:91-95`). `_base_url()` di `trace_admin.py:65` dipakai untuk URL QR, bukan parameter yang dicatat di sini.
- Layanan eksternal: tidak ada. Pemindai `mobile_scanner` berjalan lokal di perangkat; tautan `/trace/` atau `/q/` dinormalkan sebelum lookup.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `trace_screen.dart:12-23,38-59,118-142,343-365,617,771-780`; `trace_batch.dart:45-196`; `trace_sheets.dart:52-562`; `beranda_screen.dart:403-410` |
| Klien | `chatter_auth_qr_trace.dart:235-377` |
| Route backend | `trace_admin.py:253,284,307,349,360,424,487,520,532,550,629,645,656,704,762,776` |
| Inventaris route | `scripts/api_route_inventory.json` memuat 16 entri `/api/trace/*` |
| Commit terakhir terkait | `4b7a144` (commit terakhir yang menyentuh grup berkas Tracing Namlah) |
| Status | API lengkap, teruji live |
| Smoke test | 2026-11-27 (read-only, akun admin; lihat [MENU-SMOKE](../MENU-SMOKE-2026-11-27.md)) — `trace/summary`, `trace/batches`, `trace/units`, `trace/partners` OK; route write trace belum diuji. |

## 7. Gap, risiko & keputusan owner

- Gap: inventaris mencatat 16 route `/api/trace/*` (bukan 17 seperti perkiraan awal). Method klien `fetchTraceCarton` (`chatter_auth_qr_trace.dart:289-294`) dan `updateTraceBatch` (`:268-273`) tersedia, tetapi belum ditemukan pemanggilnya di UI saat audit statis ini.
- Risiko: sebagian besar penulisan memakai `.sudo()` di controller, sehingga keamanan bergantung pada guard `is_admin`; bila guard diubah, ACL model perlu diperiksa ulang. Transfer dan bulk edit menulis ledger permanen sehingga sulit dibatalkan.
- Perlu keputusan owner: apakah `fetchTraceCarton`/`updateTraceBatch` harus dipasang di UI batch, dan apakah seed demo (`/api/trace/seed-demo`) boleh tetap tersedia di lingkungan produksi.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `admin` → tiga tab tampil tanpa error.
- [ ] Empty state angka `0`/daftar kosong tampil bila belum ada batch/unit.
- [ ] Aksi utama berhasil (buat batch, generate serial, lookup hasil pindai, transfer, bulk edit, buat kardus).
- [ ] Origin/role jahat ditolak (`403`), termasuk anggota non-admin yang memanggil langsung route `/api/trace/*`.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../QR-TRACE.md`](../QR-TRACE.md)
- [`../QR-NAMLAH.md`](../QR-NAMLAH.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/namlah_qr/README.md`
