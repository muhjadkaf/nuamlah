{
    'name': 'Namlah QR Trace — Serial Produk Namlah',
    'version': '20.0.2.0.0',
    'category': 'Website/Website',
    'summary': 'Serialisasi & pelacakan produk Namlah per unit & per kardus/koli — batch produksi, expiry, pemilik, ledger perpindahan',
    'description': """\
Namlah QR Trace membawa **serialisasi tingkat-unit** untuk produk Namlah:

* **Model**
  * `x_namlah.qr.batch` — batch produksi: pabrik (res.partner), produk, tgl produksi/kadaluarsa, qty rencana, owner awal (pabrik atau pembeli langsung), kode batch otomatis (`FACT-YYMM-NNN`).
  * `x_namlah.qr.unit` — serial per unit: `NAM-<FACT>-<YYMM>-<seq>` (contoh `NAM-KALI-2607-000317`), batch, kardus, owner polymorphic (partner eksternal / koloni Namlah / konsumen), status (in_stock/in_transit/on_display/sold/expired/disposed/returned), lokasi terakhir, link ke SO saat terjual.
  * `x_namlah.qr.carton` — kardus/koli dengan manifest N serial; scan kardus → semua isi berpindah ke pembeli.
  * `x_namlah.qr.ledger` — **append-only** movement log (print/manual/scan_unit/scan_carton/document) — koreksi = entri baru, bukan edit/hapus.
* **API Admin Institute** `/api/trace/*` — batch CRUD + generate serial, kardus (create/lookup), scan-transfer per unit/kardus, units list + filter (status/pabrik/produk/batch/owner/expiry window), passport serial + ledger, **bulk edit via filter**, seed-demo (dummy pabrik Kopi Selasih), lookup mitra. Semua `is_admin()` → 403 untuk role lain.
* **Publik** `/trace/<serial>` — halaman verifikasi produk asli (pabrik, tgl produksi/expiry; tanpa info pemilik).
* **Flutter**: menu **Tracing** di web app `/app/` (Admin Institute) — dashboard, list serial, detail passport, scan, cetak serial (reuse `qr_exporter`).

Dibuat 19 Nov 2026 sebagai extension `namlah_qr` (stiker pemasaran tetap berdiri sendiri).

ADR-002 §11.1: pemilik koloni adalah `hr.department` + `x_namlah_koloni_code`.
Field company pada owner tetap sebagai ADR-002 §7.5 transitional mirror satu
ledger Yayasan (bukan discriminator koloni; sunset 2026-12-31).
""",
    'depends': ['namlah_api', 'namlah_hr', 'sale'],
    'data': [
        'security/ir.access.csv',
    ],
    'license': 'LGPL-3',
    'author': 'PT Lokal Karya Bakti',
    'website': 'https://lokal.or.id',
    'application': False,
    'installable': True,
}
