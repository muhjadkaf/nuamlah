# `TraceBatchDetailScreen` / `TraceBatchFormPage` — Doc Layar

> Menu induk: [`../menus/tracing-namlah.md`](../menus/tracing-namlah.md)
> File UI: `apps/namlah_app/lib/screens/trace_batch.dart`
> Status: teruji sebagian
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `TraceBatchDetailScreen`, `TraceBatchFormPage` (dua layar dalam satu file) |
| File | `apps/namlah_app/lib/screens/trace_batch.dart` |
| Menu induk | `Tracing Namlah` (admin, `instituteOnly`; tab Batch & Cetak) |
| Dipanggil dari | `trace_screen.dart:691` (kartu batch → detail); `trace_screen.dart:627` (tombol `Batch Produksi Baru` → form) |
| Argumen routed | Detail: `batchId: int`; form: tidak ada, mengembalikan `Navigator.pop(true)` bila berhasil (`:606`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** Detail: `AppBar` berisi kode batch, ikon pilih semua dan muat ulang (`:242-250`), kartu ringkasan produk/pabrik, status, tanggal produksi/kadaluarsa, dan progress `qtyGenerated / qtyPlanned` (`:309-342`); bar `Generate serial baru` dengan qty awal `24` (`:25,344-364`); tombol `Owner massal` dan `Status massal` (`:262-268`); daftar `CheckboxListTile` unit serial disertai QR (`:272-278,372-387`). Form: AppBar `Batch Produksi Baru`, field kode otomatis, pencarian pabrik/produk, tanggal, qty rencana, dan owner awal (`:615-755`).
- **Aksi pengguna:** centang unit / `Pilih/lepas semua`; `Generate` setelah konfirmasi dialog (`:73-103`); `Owner massal` lewat bottom sheet (`:105-129`); `Status massal` lewat dialog (`:131-159`); `PDF` atau `Kardus` pada bottom bar bila ada seleksi (`:282-305`). Di form: cari produk (minimal 2 karakter) dan mitra/pabrik, pilih tanggal, lalu `Buat Batch` (`:570-612`).
- **Empty/error state:** loading awal `CircularProgressIndicator` (`:251-252`); gagal memuat menampilkan ikon `cloud_off`, pesan `_error`, dan `Coba Lagi` (`:253-254`). Qty generate harus `> 0` (`:75-77`); kardus minimal 2 serial (`:191-193`). Pencarian gagal mengosongkan daftar hasil (`:578-580,587-589`); gagal simpan form memunculkan SnackBar tanpa prefiks `Exception: ` (`:607-610`).

## 3. Alur data

```text
trace_screen.dart:691 (kartu batch)
  → TraceBatchDetailScreen(batchId)
  → ApiClient.fetchTraceBatch(batchId)
  → GET /api/trace/batches/<id>
  → NamlahTraceApi.batch_detail (trace_admin.py:349)
  → x_namlah.qr.batch + x_namlah.qr.unit

trace_screen.dart:627 (Batch Produksi Baru)
  → TraceBatchFormPage
  → ApiClient.createTraceBatch(body)
  → POST /api/trace/batches
  → NamlahTraceApi.create_batch (trace_admin.py:307)
  → x_namlah.qr.batch (+ res.partner, product.template)

Detail → Generate
  → ApiClient.generateTraceSerials(batchId, qty)
  → POST /api/trace/batches/<id>/generate
  → NamlahTraceApi.generate_serials (trace_admin.py:424)
  → x_namlah.qr.unit + x_namlah.qr.ledger

Detail → Owner massal / Status massal
  → ApiClient.traceBulkEdit(filters: {batchId}, set: owner / status)
  → POST /api/trace/units/bulk-edit
  → NamlahTraceApi.bulk_edit_units (trace_admin.py:704)
  → x_namlah.qr.unit + x_namlah.qr.ledger

Detail → Kardus
  → ApiClient.createTraceCarton(unitIds)
  → POST /api/trace/cartons
  → NamlahTraceApi.create_carton (trace_admin.py:487)
  → x_namlah.qr.carton + x_namlah.qr.unit

Pemilih owner / pencarian form
  → ApiClient.fetchColonies / ApiClient.tracePartners / ApiClient.fetchCatalogPage
  → GET /api/colonies?... · GET /api/trace/partners?q=... · GET /api/catalog/products?...
  → colonies.py:747 · NamlahTraceApi.partners_lookup (trace_admin.py:762) · catalog.py:229
  → res.company / res.partner / product.template

Cetak PDF QR / kartu kardus
  → buildQrSheetPdf / renderQrCardPng + saveBytes
  → TANPA ROUTE /api/... (dibuat di perangkat)
  → tanpa controller Odoo
  → tanpa model Odoo tambahan
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/trace_batch.dart:39-234,237-388,570-612,615-755` | Detail, bottom sheet owner, form |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/chatter_auth_qr_trace.dart:254-287,351-370`; `fase1_parity.dart:298-319`; `katalog_lanjutan_komunitas.dart:69-126` | Batch, serial, kardus, partner, koloni, katalog |
| Route | `POST /api/trace/batches`, `GET /api/trace/batches/<id>`, `POST /api/trace/batches/<id>/generate`, `POST /api/trace/cartons`, `POST /api/trace/units/bulk-edit`, `GET /api/colonies`, `GET /api/trace/partners`, `GET /api/catalog/products` | Cetak QR bukan route |
| Controller | `namlah-odoo-addons/namlah_qr_trace/controllers/trace_admin.py:307,349,424,487,704,762`; `namlah_api/controllers/colonies.py:747`; `namlah_api/controllers/catalog.py:229` | Semua handler trace memanggil `is_admin(actor)` |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `batchId` | argumen `trace_screen.dart:691` | ya | Dipakai `fetchTraceBatch`, generate, bulk edit |
| `qty` | controller `_qty`, awal `24` (`:25`) | ya | Harus `> 0`; dikirim ke generate serial |
| `filters`, `set` | state detail (`:116-121,148-151`) | ya | `filters: {batchId}`; `set` berisi `owner` atau `status` untuk seluruh unit batch |
| `_selected` | `Set<int>` lokal (`:24,61-71,378-379`) | tidak | Dipakai PDF dan kardus; tidak dipakai bulk edit |
| `unitIds` | `_selected.toList()` (`:190`) | ya untuk kardus | Minimal 2 serial |
| Form `code`, `factoryCode` | controller teks (`:528-529,596-599`) | tidak | Kosong ⇒ kode otomatis; kode pabrik maks 6 karakter dipilih dari `ref` mitra (`:673-675`) |
| `productionDate`, `expiryDate`, `qtyPlanned`, `firstOwnerKind` | state form (`:534-536,600-603`) | tanggal produksi & qty ya | `qtyPlanned` awal `100`; owner awal `factory`/`buyer` |
| `_generating`, `_saving`, `_productHits`, `_factoryHits` | state lokal (`:22,539-541`) | ya | Mengontrol spinner dan daftar hasil pencarian |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/trace_batch.dart:11-388,520-755`; pemanggil `trace_screen.dart:627,691` |
| Route backend | `namlah-odoo-addons/namlah_qr_trace/controllers/trace_admin.py:307,349,424,487,704,762`; `colonies.py:747`; `catalog.py:229` |
| Smoke test | `2026-11-27 (read-only, teruji sebagian)` — `GET /api/trace/batches`, `GET /api/trace/units`, `GET /api/trace/partners` OK; detail batch, generate, bulk edit, kardus, dan `POST` form belum diuji |

## 6. Gap & referensi

- Gap/risiko: decorator handler bertuliskan `peran=['member'], scope=['koloni']`, tetapi ke-16 handler trace memanggil `is_admin(actor)` (`trace_admin.py:256,287,310,352,363,427,490,523,535,553,633,648,659,707,765,779`) dan launcher `instituteOnly`. Tombol `Owner massal` / `Status massal` mengubah **semua** unit dalam batch melalui filter `batchId`, bukan hanya unit yang dicentang; centang hanya dipakai `PDF` / `Kardus`. `updateTraceBatch` tersedia di klien (`chatter_auth_qr_trace.dart:268-273`) tetapi tidak dipakai layar ini. Generate serial menulis `x_namlah.qr.ledger`, sedangkan form batch hanya membuat `x_namlah.qr.batch` tanpa serial. QR/PDF dibuat lokal, bukan dari route Odoo.
- Referensi: [`../menus/tracing-namlah.md`](../menus/tracing-namlah.md), [`trace-sheets.md`](trace-sheets.md), [`../MENU-MATRIX.md`](../MENU-MATRIX.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
