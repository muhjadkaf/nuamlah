# Template Quotation Lokalmart untuk Odoo 18 — PDF Katalog Produk

Template ini untuk **Sales > Orders > Quotations (sale.order)**. Tampilannya dirancang untuk **dicetak jadi PDF lalu dibagikan rutin ke member dan jadi Status WhatsApp** — ada foto produk, harga, diskon/harga coret, masa berlaku, dan kontak WA.

Kompatibel dengan **Odoo 18.0** (instance kamu: `edu-lokalmart.odoo.com`). Tidak perlu install modul tambahan.

---

## Isi folder

| File | Fungsi |
|------|--------|
| `lokalmart_quotation_all.xml` | **File utama untuk di-import 1x.** Berisi kop, tabel, katalog grid, paperformat, 2 action Print, dan email template. |
| `report_quotation_lokalmart.xml` | Versi pengembangan / addon (sama isi, dipisah). |
| `template_preview.html` | Preview tampilan di browser sebelum import (buka file ini). |
| `CARA-PAKAI-RUTIN.md` | SOP membuat quotation promo mingguan dari Odoo + share ke WA. |

---

## Cara 1 — Paling mudah: Import lewat Structured View / Studio (tanpa addon)

### A. Lewat menu JSON/XML (untuk semua edisi + Odoo Online)

1. Login Odoo sebagai **admin / user dengan hak Technical**.
2. Aktifkan **Developer Mode**: `Settings > General Settings > Developer Tools > Activate developer mode`.
3. Buka: `Settings > Technical > Views` → klik **Import**.
4. Upload file `lokalmart_quotation_all.xml` → **Import**.
5. Pastikan tidak ada error merah. Jika berhasil, record baru muncul di list.
6. Upload ulang jika kamu mengubah template (urutan: hapus dulu template lama dengan ID yang sama, atau klik gaya *Import & Override* sesuai versi Odoo kamu).

> **Catatan Odoo Online (SaaS)**: Jika menu Import XML tidak muncul, pakai Cara 2 (Studio).

### B. Lewat Odoo Studio > Reports (untuk Odoo Enterprise/Online dengan Studio)

Tidak perlu hapus bawaan Odoo — buat *Duplicate/custom*:

1. `Studio > Reports` → cari `Quotation / Sales Order` → **Custom**.
2. Salin isi template dari `lokalmart_quotation_all.xml` (template dengan `id="report_saleorder_lokalmart"` dan `id="report_saleorder_catalog_lokalmart"`) ke editor QWeb Studio.
3. Simpan. Renders baru akan memakai template kamu.
4. Untuk paperformat: `Studio > Reports > Paperformats` — buat `Lokalmart A4 Margin 12mm` (lihat isi `paperformat` di file XML).

### C. Cara 3 — Sebagai addon (untuk Odoo.sh / self-hosted)

1. Salin folder modul `lokalmart_quotation` (turunan dari file-file di sini) ke `addons/`.
2. Isi `__manifest__.py` bergantung `['sale']`, `data` berisi file XML ini.
3. Restart Odoo, update app list, install modul.
4. Atau kirim zip hasil ekspor Studio `Namlah Custom` sebagai backup resmi (sesuai SOP `docs/PANDUAN_ADMIN_ODOO.md`).

---

## Cara memakai setelah ter-install

1. Pastikan **foto produk** sudah ada: `Inventory > Products > (buka produk) > Photo`. Jika kosong, PDF menampilkan placeholder `FOTO PRODUK` (tetap rapi).
2. Buat/muka **Sales > Orders > Quotations** → pilih customer (member atau koloni). 
3. Tambah baris produk (seperti biasa). Atur **Qty, Harga Satuan, Diskon %**.
4. Isi **Quotation Template** di tab *Other Info* (bisa tulis "Promo Member Lokalmart — Berlaku 7 hari").
5. Klik tombol print di pojok kanan atas:
   - **Quotation Lokalmart (Tabel)** → PDF formal tabel (untuk arsip, di-print).
   - **Katalog Promo Lokalmart (Grid Foto)** → PDF katalog 3 kolom dengan foto besar (untuk **Status WA & grup member**).
6. Di Odoo 18, setelah pilih report, klik **Download** untuk mengunduh PDF. Pakai nama file otomatis `LOKALMART-S000xx.pdf`.
7. Screenshot halaman pertama **Katalog Promo** untuk **Status WhatsApp**, atau kirim langsung PDF-nya ke grup.

### Field yang otomatis tampil

- Kop **LOKALMART** + alamat/telp dari `Settings > Companies` (ganti di sana, jangan hardcode di template jika mau reusable).
- Nomor quotation `doc.name`, tanggal `doc.date_order`, berlaku sampai `doc.validity_date`, sales person `doc.user_id`, customer `doc.partner_id` + alamat pengiriman `doc.partner_shipping_id`.
- Tiap baris: **Foto produk (`product_id.image_1920`)**, nama, deskripsi `line.name`, kategori `line.product_id.categ_id`, satuan `line.product_uom_id`, qty `line.product_uom_qty`, harga `line.price_unit`, diskon `line.discount`, subtotal `line.price_subtotal`, pajak `line.tax_id`, barcode `line.product_id.barcode` (jika ada).
- Total: `amount_untaxed`, `amount_tax`, `amount_total`, `currency_id`.
- Footer: syarat pembayaran `doc.payment_term_id`, catatan `doc.note`, tanda tangan sales & customer.
- (Opsional) `x_namlah_*` — template memeriksa jika field ada; tidak error jika tidak ada. Ini menjaga kompatibilitas dengan schema Namlah kamu (`x_namlah_koloni_code`, dsb.).

---

## Personalisasi cepat

| Mau ganti | Di mana |
|-----------|---------|
| Logo, alamat, telp, website | `Settings > Companies > Nama Perusahaan` → isi **Logo, Street, Phone, Website, VAT**. Template membaca dari sana. |
| Nomor WA kontak | Ganti teks `WA: 0812-3456-7890` di template (`lokalmart_quotation_all.xml`, cari `0812-3456-7890`). |
| Warna | Cari `#0E7A3E` (hijau brand) dan `#F59E0B` (oranye aksen) di file XML → ganti hex-nya. |
| Teks promo | Cari `PROMO MEMBER LOKALMART` dan footer `Screenshot & share ke status WA kamu`. |
| Harga coret / hemat | Template menghitung hemat dari `discount` per baris. Jika ingin harga normal sejak awal, isikan `Harga Normal` di deskripsi produk atau buat 2 pricelist. |

---

## Troubleshooting

- **Foto tidak muncul** → produk belum punya foto. Upload foto di produk, lalu ukurannya maksimal lebar ~400px agar PDF ringan. Template memakai `image_1920` (resolusi tinggi) — pastikan ukuran tidak > 2MB per foto.
- **Error `field x_namlah_* not found`** → field kamu belum ada di instance itu. Template ini sudah aman (pakai cek `in doc` / `t-if`), tapi jika kamu pakai template versi addon yang memanggil langsung, pastikan field dibuat lewat Studio dulu (lihat `docs/WEEK1_AUTH_AND_ODOO_SETUP.md` §5-6).
- **Font berantakan** → Odoo Online hanya mengizinkan font bundel. Template memakai font sistem (`DejaVu Sans`, `Helvetica`) agar aman.
- **Dua tombol print muncul** → normal. Dua report action itu sengaja: satu tabel + satu katalog grid.

---

## Saran alur rutin mingguan

Lihat `CARA-PAKAI-RUTIN.md` — SOP 10 menit: duplikat quotation minggu lalu, update harga/produk, export Katalog Promo PDF, share ke grup + status WA member.

*Versi: 2026-11-09 · Odoo 18.0 · Lokalmart / Namlah*
