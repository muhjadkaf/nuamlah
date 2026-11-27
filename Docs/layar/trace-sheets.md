# `TraceUnitDetailSheet` / `TraceCartonDetailSheet` / `TraceTransferSheet` / `TraceEditUnitSheet` — Doc Layar

> Menu induk: [`../menus/tracing-namlah.md`](../menus/tracing-namlah.md)
> File UI: `apps/namlah_app/lib/screens/trace_sheets.dart`
> Status: teruji sebagian
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `TraceUnitDetailSheet`, `TraceCartonDetailSheet`, `TraceTransferSheet`, `TraceEditUnitSheet` (empat sheet dalam satu file) |
| File | `apps/namlah_app/lib/screens/trace_sheets.dart` |
| Menu induk | `Tracing Namlah` (admin, `instituteOnly`) |
| Dipanggil dari | `trace_screen.dart:383` (passport unit); `trace_screen.dart:395` (kartu kardus); `trace_sheets.dart:66` (transfer dari unit); `trace_sheets.dart:79` (edit unit); `trace_sheets.dart:252` (transfer dari kardus) |
| Argumen routed | Unit: `serial: String`, `onChanged: VoidCallback`; kardus: `carton: Map<String, dynamic>`, `onChanged`; transfer: `code: String`; edit: `serial: String`, `current: Map<String, dynamic>` |

## 2. Tampilan & interaksi

- **Tampilan utama:** `DraggableScrollableSheet`. Passport unit menampilkan QR besar, serial, `produk · batch · pabrik`, grid info (Produksi, Kadaluarsa, Status, Pemilik, Lokasi, Scan terakhir, opsional SO), tombol `Transfer / Scan`, `Edit`, unduh kartu, dan `Riwayat Perpindahan` (`:105-168,183-238`). Detail kardus menampilkan QR kode, `Kardus · <n> unit · <status>`, `pabrik → pemilik`, `Transfer kardus`, unduh kartu, dan daftar isi (`:268-328`). Sheet transfer memakai `SegmentedButton` Koloni / Mitra-PT / Konsumen, pencarian, chip terpilih, lokasi, catatan, dan `Transfer Sekarang` (`:431-522`). Sheet edit memakai `ChoiceChip` status, lokasi, catatan, dan `Simpan` (`:577-613`).
- **Aksi pengguna:** ketuk `Transfer / Scan` atau `Transfer kardus` → `TraceTransferSheet`; `Edit` → `TraceEditUnitSheet`; ikon unduh kartu → PNG/PDF lokal; pilih tujuan dan kirim transfer; ubah status/lokasi lalu simpan. `onChanged()` dipanggil induk (`trace_screen.dart:385,397`) untuk memuat ulang daftar setelah transfer/edit.
- **Empty/error state:** passport unit saat loading memakai spinner (`:119-120`), gagal menampilkan `_errorBox` + `Coba Lagi` (`:121-122,170-181`), ledger kosong menampilkan "Belum ada riwayat." (`:207-210`). Pencarian gagal mengosongkan opsi (`:373-389`). Tombol transfer dinonaktifkan bila koloni/partner belum dipilih (`:512`); kesalahan transfer tampil merah di sheet (`:421-426,509`). Mode `konsumen` menampilkan catatan pemilik generik (`:499-503`).

## 3. Alur data

```text
trace_screen.dart:383 (sheet unit)
  → TraceUnitDetailSheet(serial, onChanged)
  → ApiClient.fetchTraceUnit(serial)
  → GET /api/trace/units/<serial>
  → NamlahTraceApi.unit_passport (trace_admin.py:645)
  → x_namlah.qr.unit + x_namlah.qr.ledger

trace_screen.dart:395 (sheet kardus)
  → TraceCartonDetailSheet(carton, onChanged)
  → TANPA route di sheet ini (argumen berasal dari POST /api/trace/lookup di pemanggil)
  → tanpa controller/model Odoo tambahan di sheet

TraceTransferSheet (dari unit :66 atau kardus :252)
  → ApiClient.fetchColonies / ApiClient.tracePartners
  → GET /api/colonies?... · GET /api/trace/partners?q=...
  → colonies.py:747 · NamlahTraceApi.partners_lookup (trace_admin.py:762)
  → res.company / res.partner

TraceTransferSheet._submit
  → ApiClient.traceTransfer(code, toKind, toPartnerId, toCompanyId, location, note)
  → POST /api/trace/transfer
  → NamlahTraceApi.transfer (trace_admin.py:550)
  → x_namlah.qr.unit / x_namlah.qr.carton + x_namlah.qr.ledger

TraceEditUnitSheet._save
  → ApiClient.updateTraceUnit(serial, {status, location, note})
  → PATCH /api/trace/units/<serial>
  → NamlahTraceApi.update_unit (trace_admin.py:656)
  → x_namlah.qr.unit + x_namlah.qr.ledger

Unduh kartu QR
  → renderQrCardPng / buildQrSheetPdf + saveBytes
  → TANPA ROUTE /api/... (dibuat di perangkat)
  → tanpa controller Odoo
  → tanpa model Odoo tambahan
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/trace_sheets.dart:26-238,242-328,332-523,526-614` | Empat sheet; pemanggil `trace_screen.dart:378-400` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/chatter_auth_qr_trace.dart:305-326,344-356,365-370`; `fase1_parity.dart:298-319` | Transfer, detail/update unit, partner, koloni |
| Route | `GET /api/trace/units/<serial>`, `GET /api/colonies`, `GET /api/trace/partners`, `POST /api/trace/transfer`, `PATCH /api/trace/units/<serial>` | Cetak kartu bukan route |
| Controller | `namlah-odoo-addons/namlah_qr_trace/controllers/trace_admin.py:550,645,656,762`; `namlah_api/controllers/colonies.py:747` | Handler trace memanggil `is_admin(actor)` |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `serial` | argumen unit/transfer/edit | ya | Dikirim ke `fetchTraceUnit`, `traceTransfer`, `updateTraceUnit` |
| `code` | `widget.code` di transfer (`:333,412`) | ya | Bisa serial unit atau kode kardus; keduanya dicari backend (`:572,592`) |
| `onChanged` | argumen `trace_screen.dart:385,397` | ya | Memuat ulang daftar induk setelah aksi berhasil |
| `carton` | argumen `trace_screen.dart:396` | ya | Map hasil lookup; dipakai langsung, bukan fetch ulang |
| `toKind` | `SegmentedButton` (`:447-463`) | ya | `koloni`, `partner`, atau `konsumen` |
| `toPartnerId`, `toCompanyId` | entri terpilih (`:414-415`) | untuk koloni/partner | Keduanya `null` bila `konsumen` |
| `location`, `note` | controller teks (`:348-349,506-508`) | tidak | Kosong dikirim sebagai `null` (`:416-417`) |
| `current`, `_status` | argumen edit + `initState` (`:536,547-550`) | ya untuk edit | Status awal diambil dari unit, default `in_stock` |
| `_loading`, `_error`, `_searching`, `_submitting`, `_saving` | state lokal tiap sheet | ya | Mengatur spinner, banner error, dan tombol |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/trace_sheets.dart:26-614`; pemanggil `trace_screen.dart:378-400` |
| Route backend | `namlah-odoo-addons/namlah_qr_trace/controllers/trace_admin.py:550,645,656,762`; `colonies.py:747` |
| Smoke test | `2026-11-27 (read-only, teruji sebagian)` — `GET /api/trace/units`, `GET /api/trace/partners` OK; `GET /api/trace/units/<serial>`, transfer, patch, dan lookup belum diuji |

## 6. Gap & referensi

- Gap/risiko: `TraceCartonDetailSheet` tidak memuat detail kardus sendiri; bila data kardus berubah setelah lookup, sheet menampilkan argumen lama sampai induk dimuat ulang. Mode `konsumen` sengaja tidak mengirim identitas perorangan — backend mencatat nama tetap `Konsumen` (`_resolve_to_party`, `trace_admin.py:226-227`). Semua sheet mewarisi pembatasan admin Tracing walaupun decorator `peran=['member']`. Unduh kartu QR sepenuhnya lokal. Transfer kardus memindahkan kardus beserta isi lewat route yang sama dengan unit; `onChanged` dari sheet kardus hanya memanggil `_load()` induk, bukan menutup sheet.
- Referensi: [`../menus/tracing-namlah.md`](../menus/tracing-namlah.md), [`trace-batch.md`](trace-batch.md), [`../MENU-MATRIX.md`](../MENU-MATRIX.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
