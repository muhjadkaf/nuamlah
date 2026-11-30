# Namlah QR Trace — Serialisasi Produk Namlah (19 Nov 2026)

Evolusi dari menu **QR Namlah**: produk Namlah yang ditempeli stiker QR kini
**serialized per unit** — setiap unit punya ID/QR unik yang dikelola terpusat dari
web app (`/app/`), dengan struktur bermakna untuk kontrol batch & pelacakan
lokasi/kepemilikan/kadaluarsa. Bukan sekadar kode acak: pola serial adalah
`NAM-<KODE-PABRIK>-<YYMM>-<seq>` (mis. `NAM-KALI-2611-000317`).

## Keputusan (19 Nov 2026)

> ADR-002 §11.1 (30 Nov 2026): owner "koloni" di bawah bukan `res.company` —
> koloni = `hr.department` + `x_namlah_koloni_code` + membership `active`.
> `res.company`/`toCompanyId` yang tersisa adalah company pembukuan tunggal
> transitional (§7.5, sunset 2026-12-31), bukan company per koloni.

- **Granularitas**: serial per unit produk fisik. Produk dgn stiker = 1 QR unik.
- **Kelompok**: bisa dikelompokkan per **batch produksi**, per **etalase/toko**,
  maupun per **pemilik** — data batch/pemilik/lokasi editable massal dari web app.
- **Owner awal** saat serial dibuat: pabrik (default) **atau** pembeli langsung
  (diatur per batch). Transfer berikutnya = scan-to-transfer.
- **Kardus/koli**: level 2 — kardus punya QR + manifest unit; scan kardus →
  semua isi berpindah ke pembeli sekaligus.
- **Terjual**: status `sold` + link ke SO/kasir; owner akhir label **Konsumen**
  (tanpa identitas perorangan).
- **Pemilik polymorphic**: `res.partner` (mitra/PT eksternal / pabrik) **atau**
  `res.company` (company pembukuan tunggal; **bukan** koloni — ADR-002 §11.1:
  koloni = `hr.department` + kode koloni + membership `active`; koperasi
  sebagai partner). Konsumen tetap pseudo-state tanpa record.
- **Struktur kode terbaca** (pabrik+periode terlihat), kebenaran tetap di DB
  (anti-palsu = lookup DB).
- **Scope v1 (Tahap 1, sudah jadi)**: model + API + ledger append-only + serial
  generator + kardus manifest + seed-demo dummy + scan/lookup + bulk edit +
  halaman verifikasi publik `/trace/<serial>` + tile **Tracing Namlah** di
  beranda (Admin Institute) dengan dashboard/serial/batch + print serial (PDF/PNG).
- **Belum di v1** (masuk Tahap 2/3): dashboard penuh, integrasi SO/faktur
  auto-transfer, kasir POS link, expired cron WA/email, Cetak-ulang dari batch,
  Pallet (level 3), retur flow, export CSV.

## Model data

| Model | Isi |
|---|---|
| `x_namlah.qr.batch` | Batch produksi: pabrik (`res.partner`, kode pabrik utk serial), produk (`product.template`), tgl produksi/kadaluarsa, qty rencana, owner awal (pabrik/buyer), status (`draft→printing→active→closed`), `x_code` auto `FACT-YYMM-NNN`. |
| `x_namlah.qr.unit` | Serial `NAM-<FACT>-<YYMM>-<seq>` (unik), batch, seq, kardus, owner polymorphic (`partner`/`koloni`/`konsumen`) + `x_owner_name` terdenormalisasi, status (`in_stock`/`in_transit`/`on_display`/`sold`/`expired`/`disposed`/`returned`), lokasi terakhir, last scan (at/by), link SO + sold_at. |
| `x_namlah.qr.carton` | Kardus/koli `NAM-CTN-<YYMM>-<seq>` + manifest unit; status & owner (ikut unit). |
| `x_namlah.qr.ledger` | **Append-only** movement log (print/manual/scan_unit/scan_carton/document) — tidak bisa diubah/dihapus (guard model). |

Tanggal expiry disimpan per **batch** (berlaku untuk semua unit) — bukan per serial. Status expiry difilter dari tanggal batch di level API/Flutter
(`isNearExpiry`/`isExpired`) — tidak ada mutasi otomatis yang menyentuh data "sold".

## API (Admin Institute, `is_admin()` → 403 untuk role lain)

`GET /api/trace/summary` · `GET|POST /api/trace/batches` · `GET|PATCH /api/trace/batches/<id>` ·
`POST /api/trace/batches/<id>/generate` (max 2000/panggilan) · `POST /api/trace/cartons` ·
`GET /api/trace/cartons/<id>` · `POST /api/trace/lookup` (scan: unit/kardus) ·
`POST /api/trace/transfer` (code+toKind+toPartnerId/toCompanyId+location+note) ·
`GET /api/trace/units` (filter: q/status/batch/factory/product/owner_kind/expiry `soon|expired|ok`) ·
`GET|PATCH /api/trace/units/<serial>` · `POST /api/trace/units/bulk-edit` (set status/location/owner by filter, cap 5000) ·
`GET /api/trace/partners?q=` · `POST /api/trace/seed-demo` (idempoten: pabrik demo + produk + batch + 24 unit + 2 kardus).

Publik (tanpa login): **`GET /trace/<serial-or-carton-code>`** — halaman verifikasi
("PRODUK ASLI ✓" / kardus terdaftar): produk, pabrik, tgl produksi/kadaluarsa; **tanpa** info pemilik.

## Verifikasi (19 Nov 2026, DB staging `namlah_trace_test`, lalu dihapus)

- Install `namlah_qr_trace` bersih (fail → dipindah dari `namlah_stage` yang memang
  sudah rusak "X_namlah.koloni.dashboard has no table").
- Seed demo + generate 5 serial → `NAM-KALI-2611-00025`. Lookup ✓. Kardus ✓ (2–8 unit).
  Transfer kardus ke koloni ✓ (unit bergerak massal + ledger). Bulk edit 23 unit → on_display ✓.
  Patch unit ✓. **Halaman publik `/trace/<serial>` → 200 + "PRODUK ASLI"** ✓. Tanpa sesi → 403 ✓.
- Ledger append-only terbukti: write/unlink ditolak dengan error jelas.
- `flutter analyze` bersih (4 info use_key preexisting), `flutter test` lulus semua.

**Belum** di-restart di instance produksi — Odoo perlu restart agar `namlah_qr_trace`
dimuat (module sudah ter-install di DB `namlah` sejak 05:53, 19 Nov 2026).

## Cara pakai (web app, Admin Institute)

1. Beranda → **Tracing Namlah** (tile baru, khusus admin).
2. Tab **Dashboard**: ringkasan unit/status/expiry + tombol **Seed Data Demo**.
3. Tab **Serial**: cari & filter status/expiry · tombol **Pindai** (kamera/ketik) → passport
   → Transfer / Edit / Unduh kartu.
4. Tab **Batch & Cetak**: buat batch produksi (pabrik, produk, tanggal, qty, owner awal) →
   generate serial → pilih unit (checkbox) → **PDF** (stiker A4, label = nama produk,
   footer = URL `/trace/<serial>`) atau **Kardus** (kartu QR kardus + manifest) →
   tombol massal *Owner massal* / *Status massal* (seluruh unit batch).
5. Scan di lapangan (kasir/surveyor): mode Pindai di tab Serial; scan kardus = pindah massal.
6. Customer scan stiker via HP biasa: buka `https://namlah.lokal.or.id/trace/NAM-KALI-…`
   → halaman verifikasi (bawaan browser, tanpa app).

## Rollout ke produksi

1. `git pull` di mesin prod (branch master).
2. Odoo sudah punya `namlah_qr_trace` ter-install di DB `namlah` — **restart service**
   saja (sama seperti `namlah_qr` sebelumnya; perlu admin).
3. Web sudah di-rebuild (tile Tracing) — swapped ke `build/namlah_web`; build backup di
   `build/namlah_web.bak-*`.
4. Verifikasi: `/api/trace/summary` (admin) & `namlah.lokal.or.id/trace/<serial-seed>` bila seed dijalankan.

## Batas v1 (jujur)

- Filter expiry dihitung runtime (bukan kolom tersimpan) — ok sampai jutaan unit.
- Bulk edit cap 5000 unit/panggilan; generate cap 2000 serial/panggilan.
- Owner polymorphic tanpa `ir.rule` koloni-level; gate `is_admin()` saja (Ratu = T2).
- Verifikasi publik tidak membedakan "tersegel" vs "sudah dibuka" — hanya keaslian+tanggal.
- Ledger tidak bisa diedit/dihapus termasuk oleh admin (sengaja; koreksi = entri baru).
