# Rancangan Reset Produksi & Template Accounting Lokalmart

> **Catatan versi (26 Nov 2026):** angka versi modul di dokumen ini adalah catatan historis pada saat penulisan, **bukan sumber kebenaran**. Versi aktual: [`VERSIONS.md`](VERSIONS.md) (turunan `__manifest__.py`).


> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


**Status: RANCANGAN — BELUM DIEKSEKUSI.**  
Dibuat 26 Nov 2026. Menunggu perintah final `GO` dari owner setelah rancangan ini disetujui.

> ADR-002 §11.1 (30 Nov 2026): company 1/2 dan jurnal/analytic multi-company di
> bawah adalah kondisi pilot 26 Nov 2026, bukan model koloni. Satu `res.company`
> pembukuan untuk Namlah; koloni = `hr.department` + `x_namlah_koloni_code` +
> membership `active`; `company_ids` transitional (§7.5, sunset 2026-12-31).

---

## 1. Tujuan

1. Mengosongkan data operasional produksi (produk, kategori, transaksi, partner operasional, project/task) lalu membangun ulang dari nol.
2. Merapikan katalog produk dengan taxonomy komprehensif yang berlaku untuk seluruh kemungkinan produk yang dijual Lokalmart.
3. Menghapus dan membangun ulang CoA + jurnal company 1, lalu memasang template **lokal Odoo Indonesia + overlay namlah** ke company 1 **dan** company 2 `PT Lokal Karya Bakti`.
4. Membangun ulang analytic account sebagai template multi-company untuk Lokalmart.

---

## 2. Inventarisasi sebelum eksekusi

| Objek | Jumlah | Keterangan |
|---|---:|---|
| `product.template` / `product.product` | 17.554 | Semua akan dihapus, tapi **diexport dulu ke CSV** sebelum dihapus |
| `product.category` | 287 | Semua akan dihapus, diganti taxonomy baru |
| `sale.order` / `sale.order.line` | 2 / 3 | Draft, company 2 |
| `account.move` / `account.move.line` | 1 / 2 | `RKAS/2026/11/0001`, posted, company 1 |
| `stock.picking` / `stock.move` | 2 / 2 | Akan dihapus sebelum produk |
| `project.task` / `project.project` | 133 / 11 | Semua akan dihapus |
| `res.partner` | 50 | **20 dilindungi** (user/company), **30 bisa dihapus** |
| `account.analytic.account` / line | 7 / 2 | Semua dihapus lalu dibangun ulang |
| `account.account` company 1 | 35 aktif + 2 nonaktif (1145/2195) | Dihapus lalu rebuild |
| `account.journal` company 1 | 4 | Dihapus lalu rebuild |
| `account.account` / journal company 2 | 0 / 0 | Akan diisi template |

Partner yang **tidak boleh dihapus** karena dipakai login/company: id `1, 3, 7, 8, 10, 11, 12, 22, 23, 24, 25, 26, 27, 28, 29, 37, 66, 72, 531, 532`.  
Partner id `3` = `NAMLAH` adalah partner admin `uid=2` — tetap dipertahankan.

---

## 3. Urutan eksekusi destruktif (bertahap, bisa di-rollback via dump)

1. **Stop service Odoo** supaya tidak ada transaksi masuk saat penghapusan.
2. **Backup penuh** `pg_dump -Fc` ke  
   `<backup_dir>/backup-full-namlah-reset-<timestamp>.dump`.
3. Export produk ke CSV: `id, name, default_code, categ_id, sale_ok, list_price` — dipakai untuk re-import opsional.
4. Hapus dengan urutan ini (batched ORM):
   1. `account.move.line` / `account.move` (reset draft → unlink)
   2. `sale.order.line` / `sale.order` (cancel → unlink)
   3. `stock.move` / `stock.picking`
   4. `project.task` → `project.project`
   5. `res.partner` yang tidak dilindungi (30 record)
   6. `product.product` / `product.template` (17.554)
   7. `product.category` (287)
   8. `account.analytic.line` → `account.analytic.account` (7)
   9. `account.account` + `account.journal` company 1 (35+2 akun, 4 jurnal)
5. Verifikasi hitungan nol sebelum rebuild.

---

## 4. Taxonomy produk baru (12 root)

Root pertama adalah induk administratif; root kedua adalah induk komoditas fisik. Sepuluh root berikutnya adalah kategori jualan.

| # | Root | Contoh subkategori | Akun pendapatan | Akun beban/HPP |
|---:|---|---|---|---|
| 1 | **Seluruh Produk** | induk dari semua root lain | — | — |
| 2 | **Komoditas** | induk barang fisik; Pet Foods, Tekstil, Logam | 4100 | 5100 |
| 3 | **Makanan & Minuman** | Makanan Ringan, Minuman, Susu, Kopi, Teh, Roti | 4100 | 5100 |
| 4 | **Dapur & Bahan Masakan** | Beras, Minyak, Bumbu, Mie, Tepung, Keju | 4100 | 5100 |
| 5 | **Segar & Beku** | Buah, Sayur, Daging, Ikan, Telur, Es Krim, Makanan Siap Saji | 4100 | 5100 |
| 6 | **Rumah Tangga** | Pembersih, Tisu, Penyimpanan, Alat Makan, Lampu, Furnitur | 4100 | 5100 |
| 7 | **Personal Care** | Sabun, Sampo, Perawatan Wajah, Riasan, Deodoran | 4100 | 5100 |
| 8 | **Kesehatan** | Obat, Vitamin, Alat Kesehatan, Hand Sanitizer | 4100 | 5100 |
| 9 | **Ibu & Anak** | Popok, Susu Formula, Bubur, Perlengkapan Mandi Anak | 4100 | 5100 |
| 10 | **Lifestyle & ATK** | Mainan, Buku, Alat Tulis, Amplop, Gift | 4100 | 5100 |
| 11 | **Otomotif & Elektronik** | Pembersih Mobil, Parfum, Kompor, Timbangan, Speaker | 4100 | 5100 |
| 12 | **Jasa & Digital** | Ojek (`4130`), Kurir (`4120`), Jastip (`4140`), E-Wallet (`2140`), Donasi (`4150`) | 4120–4150 | 5200–5210 |

Catatan:
- `Komoditas` dipakai untuk barang dagang umum yang belum masuk kategori ritel di atas.
- Produk hasil export lama akan di-re-import ke root 3–11 berdasarkan `categ_id` lama yang dipetakan ke taxonomy baru.
- Produk jasa ojek/kurir (`NAMLAH-JASA-OJEK`, `NAMLAH-JASA-KURIR`) dibuat ulang secara eksplisit di root 12.

---

## 5. Template accounting

### 5.1 Company

| Company | Perlakuan |
|---|---|
| 1 — Namlah Institute | CoA & jurnal dihapus, lalu rebuild: template lokal `id` + overlay namlah |
| 2 — PT Lokal Karya Bakti | Template lokal `id` + overlay namlah (sebelumnya masih kosong) |

### 5.2 Chart of accounts

1. Pastikan modul inti `l10n_id` terinstall.
2. Muat template lokal dengan  
   `env['account.chart.template'].try_loading('id', company)` untuk company 1 dan 2.
3. Overlay akun namlah 4-digit berikut (kode sama di kedua company, karena unik per company):

| Kode | Nama | Tipe |
|---|---|---|
| 1100 | Kas Kecil Koloni | asset_cash |
| 1110 | Bank | asset_cash |
| 1120 | Piutang Usaha — Pembeli | asset_receivable |
| 1130 | Piutang Kasir / Agen | asset_current |
| 1140 | Piutang Jasa Driver/Kurir | asset_current |
| 1145 | PPN Masukan (nonaktif s.d. 2026) | asset_current |
| 1150 | Persediaan Barang Dagang | asset_current |
| 1160 | Uang Muka Supplier | asset_prepayments |
| 1190 | Aset Lancar Lain | asset_current |
| 1500 | Aset Tetap | asset_fixed |
| 2100 | Utang Usaha — Supplier/UMKM | liability_payable |
| 2110 | Utang Setoran Kasir | liability_current |
| 2120 | Utang Insentif Driver/Kurir | liability_current |
| 2130 | Uang Muka Pelanggan | liability_current |
| 2140 | Liabilitas E-Wallet Namlah | liability_current |
| 2195 | PPN Keluaran (nonaktif s.d. 2026) | liability_current |
| 2190 | Utang Pajak | liability_current |
| 2200 | Liabilitas Donasi Terikat | liability_current |
| 3100 | Modal Namlah Institute / Koperasi-Yayasan | equity |
| 3200 | Laba Ditahan | equity_retained |
| 3300 | Laba Berjalan | equity_unaffected |
| 3400 | Prive / Penarikan Ratu | equity |
| 4100 | Penjualan Barang Koloni | income |
| 4110 | Penjualan Kasir / Agen | income |
| 4120 | Pendapatan Jasa Kurir | income |
| 4130 | Pendapatan Jasa Ojek/Angkutan | income |
| 4140 | Pendapatan Komisi Jastip | income |
| 4150 | Pendapatan Donasi | income |
| 4190 | Pendapatan Lain | income_other |
| 5100 | HPP Barang Dagang | expense_direct_cost |
| 5200 | Beban Ongkir / Jasa Kirim | expense |
| 5210 | Beban BBM & Operasional Driver | expense |
| 5300 | Beban Promosi Koloni | expense |
| 5400 | Beban Insentif Kasir / Ratu | expense |
| 5500 | Beban Operasional Koloni | expense |
| 5600 | Beban Program Donasi | expense |
| 5900 | Beban Lain | expense_other |

Akun `1145`/`2195` tetap `active=False` sampai 1 Jan 2027 sesuai keputusan Y-5.

### 5.3 Jurnal

| Kode | Nama | Tipe | Company |
|---|---|---|---|
| `INV` | Faktur Namlah / Lokalmart | sale | 1 dan 2 |
| `RKAS` | Rekap Kasir Namlah | general | 1 dan 2 |
| `BNK1` | Bank (dari template lokal) | bank | 1 dan 2 |
| `BNK2` | Kas Kecil (dari template lokal) | cash | 1 dan 2 |

`trip_invoice.py` mencari jurnal `INV` di `company_id = env.company.id`, jadi invoice trip Lokalmart akan otomatis memakai jurnal company 2 bila company context = 2.

### 5.4 Partner property

- `property_account_receivable_id` → `1120`
- `property_account_payable_id` → `2100`
- Diterapkan ke partner operasional baru; 20 partner dilindungi tidak diubah kecuali memang perlu.

---

## 6. Template analytic multi-company

> Status: historical/superseded oleh ADR-002 §11.1 (30 Nov 2026) — `LokalMart Entity`
> per-company bukan pembeda koloni; satu ledger Namlah dengan analytic koloni.

Dua plan tetap dipertahankan, satu ditambahkan:

| Plan | Sifat | Isi |
|---|---|---|
| `Namlah Koloni` | shared (`company_id=False`) | `KOLONI_PUSAT`, `KOLONI_KALIWATES`, `KOLONI_LOCALPILOT`, dst. — satu analytic per `x_namlah_koloni_code` |
| `LokalMart Entity` | per-company | `LM-NI` (company 1), `LM-LKB` (company 2) |
| `LokalMart Channel` | shared | `LM-KASIR`, `LM-ONLINE`, `LM-JASTIP`, `LM-OJEK`, `LM-KURIR`, `LM-DONASI` |

Transaksi memakai kombinasi `Namlah Koloni` + `LokalMart Channel`; `LokalMart Entity` dipakai untuk konsolidasi antar-company.

---

## 7. Perubahan kode yang diperlukan

1. Modul baru `namlah_lokalmart_accounting` 20.0.1.0.0, depends:
   `namlah_accounting`, `l10n_id`, `account_usability`.
2. Data module:
   - XMLID binding company 2 (`company_lkb`),
   - taxonomy `product.category` (12 root + subkategori),
   - overlay CoA + jurnal untuk company 2,
   - analytic plan/account Lokalmart.
3. `post_init_hook` untuk:
   - `try_loading('id', company)` bila company belum punya akun,
   - set partner property,
   - re-import produk dari CSV hasil export (opsional, dikontrol ICP `namlah.reset.reimport_products`).
4. `namlah_accounting` tetap menjadi sumber CoA company 1; tidak dihapus dari `depends`.

---

## 8. Validasi setelah rebuild

| Pemeriksaan | Ekspektasi |
|---|---|
| `product.template` | 0 bila tidak re-import, atau == jumlah CSV bila re-import |
| `product.category` | 12 root + subkategori |
| `sale.order`, `account.move`, `stock.picking` | 0 |
| `project.task`, `project.project` | 0 |
| `res.partner` | 20 (yang dilindungi) + partner baru hasil re-import |
| `account.account` company 1/2 | template lokal + 37 akun namlah (35 aktif + 2 nonaktif) per company |
| `account.journal` company 1/2 | minimal `INV`, `RKAS`, `BNK1`, `BNK2` |
| `account.analytic.account` | 7 koloni lama diganti template baru; entitas & channel terisi |
| `/api/odoo/health` | 200 |
| Menu Accounting admin | terlihat (OCA `account_usability`) |

---

## 9. Risiko & rollback

- **Risiko:** partner user/company ikut terhapus → login gagal. Mitigasi: daftar 20 ID dilindungi di atas.
- **Risiko:** produk masih direferensikan task/SO → gagal hapus. Mitigasi: urutan hapus di atas.
- **Risiko:** CoA namlahXMLID lama bentrok saat rebuild. Mitigasi: hapus `ir.model.data` untuk record namlah sebelum module data di-reload, atau `UPDATE` module data via `-u namlah_accounting`.
- **Rollback penuh:** restore dump `backup-full-namlah-reset-<timestamp>.dump`, lalu restart service.

---

## 10. Keputusan yang masih diminta

- [ ] Eksekusi hapus + rebuild dengan **export & re-import produk lama** ke taxonomy baru, **atau** katalog dibiarkan kosong?
- [ ] Perintah final `GO` untuk menjalankan phase 3–5.
