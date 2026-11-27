# scripts/one-off — Skrip Sekali Pakai (arsip)

Skrip impor/backfill katalog yang sudah dijalankan sekali (Nov 2026) untuk
memasukkan data 700+ produk LokalMart ke Odoo. Disimpan sebagai referensi,
**bukan bagian dari build atau runtime apa pun**.

Lain-lain: `backfill_products_storable.py` (14 Nov 2026) - skrip shell (odoo) untuk menandai
`is_storable=True` pada ~17.523 produk terbit (aktivasi pelacakan stok di Odoo 20). Dry-run
default; `NAMLAH_APPLY=1` untuk menulis. **Menunggu persetujuan owner sebelum dijalankan.**
`seed_analytic_f1.py` (22 Nov 2026) - seed aman F1 lanjutan: shared analytic
koloni, plan/rule `Produk` per kategori (opsional per SKU), dan mapping akun
kategori. Standalone dengan argumen asli; default `--dry-run` (rollback),
`--apply` wajib `--db` + `--i-have-backup`. Idempoten. Lihat docs skrip.

`add_company_rules.py` (14 Nov 2026) - skrip bantu untuk konversi
`ir.access.csv` modul `lokalmart_company` saat pengembangan (archived; jalankan sekali,
tidak untuk runtime).

## Aturan pakai

- Jalankan dari **root repo**: `node scripts/one-off/import_lokalmart.cjs`
  (path data di dalam skrip sudah disesuaikan ke root, misal `import_plan.json`).
- Data dump (`import_plan.json`, `import_normalized.json`, `import_report.json`,
  `import_retry_report.json`, `backfill_failed.json`, `backfill_report.json`)
  **tidak** di-commit (sudah masuk `.gitignore`) — rerun hanya masuk akal di mesin
  yang punya file-file tersebut.
- Semua skrip membaca kredensial Odoo dari env var, **bukan** dari literal di kode:

  | Env var             | Isi                                        |
  |---------------------|--------------------------------------------|
  | `ODOO_URL`          | URL Odoo, misal `http://127.0.0.1:8069`    |
  | `ODOO_DB`           | nama database (default `namlah`)           |
  | `ODOO_USERNAME`     | user XML-RPC (default `admin`)             |
  | `ODOO_PASSWORD`     | **wajib**, password user tersebut          |

  Contoh (PowerShell): `$env:ODOO_PASSWORD = '...'; node scripts/one-off/retry_failed.cjs`
