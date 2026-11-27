# SOP Rutin: Membuat Quotation Promo Lokalmart di Odoo (10 Menit/Minggu)

Tujuan: **setiap minggu** member menerima PDF katalog berisi beragam produk + harga + foto, untuk dishare ke grup dan menjadi Status WhatsApp.

## Persiapan sekali (sudah selesai saat install template)

- [ ] Upload **foto produk** di `Inventory > Products` (maks 2 MB/foto).
- [ ] Isi **company** (`Settings > Companies`): logo, alamat, telepon/WA, website.
- [ ] Test print: buka 1 quotation lama → Print → **Katalog Promo** → cek foto & harga tampil.

## Alur Mingguan (Senin pagi)

1. **Duplikat quotation minggu lalu**
   - `Sales > Orders > Quotations` → buka quotation promo terakhir → tombol `⋮ > Duplicate` (atau `Action > Duplicate`).
   - Ubah: nama customer (atau "Member Koloni"), **No. Penawaran** (otomatis), **Tanggal**, **Berlaku sampai** (+7 hari).
   - Tab *Other Info* → isi/template: `Promo Member Lokalmart — Berlaku 7 hari`.

2. **Update produk & harga**
   - Hapus/tambah baris sesuai produk promo minggu ini.
   - Atur **Qty** (untuk penawaran katalog, qty boleh 1), **Harga Satuan** (tarik dari pricelist promo), **Diskon %** (untuk badge `DISKON` otomatis muncul).
   - Jika ingin harga coret menarik: pastikan diskon > 0, mis. 11–18%.

3. **Export PDF**
   - Klik **Print** (panah kanan atas) →
     - Pilih **Katalog Promo Lokalmart (Grid Foto)** → **Download** (ini yang dishare).
     - (Opsional) Pilih **Quotation Lokalmart (Tabel)** → Download (untuk arsip).
   - File tersimpan sebagai `LOKALMART-Sxxxxx.pdf` / `LOKALMART-KATALOG-Sxxxxx.pdf`.

4. **Share ke member**
   - Kirim PDF Katalog ke **grup WhatsApp member**.
   - **Screenshot halaman 1** PDF → upload sebagai **Status WhatsApp** admin. Member bisa screenshot ulang untuk status mereka (CTA footer sudah ada).
   - Caption ajakan, contoh:
     > Promo minggu ini Lokalmart! Beras 5kg Rp59.500, Minyak 2L Rp35.500 — berlaku s.d. Minggu. Order langsung WA 0812-3456-7890. Screenshot & share ke status WA kamu juga ya! 🙏

5. **(Opsional) Kirim via email Odoo**
   - Bilah `Send Message` / `Email` → pilih template **Quotation Lokalmart — Promo Member** → lampirkan PDF Katalog → Send.

## Tips biar Status WA member makin menyebar

- Katalog maksimal **9 produk per PDF** (3×3 grid). Kalau lebih, pecah jadi 2 quotation (mis. Koleksi 1 & 2).
- Produk **foto besar** (120px tinggi di PDF) paling enak dibaca di HP. Hindari teks terlalu panjang di kolom Produk.
- Nomor WA di footer diambil dari `company.phone`. Ganti sekali di Company — tidak perlu edit template.
- Standarkan hari tayang (mis. Senin) agar member hafal ritmenya.

## Validasi pasca-kirim

- Cek di Odoo bahwa PDF yang dikirim sesuai `Validity Date` (masa berlaku) — jika kedaluwarsa posting, perpanjang +7 hari dan re-print.
- Simpan PDF mingguan di Drive dengan nama `LOKALMART-2026-Www.pdf` untuk arsip & komplain harga.

## Jika ingin versi non-Odoo (PDF langsung dari Excel/JSON)

Di folder `Template-Quotation-Lokalmart/` tersedia `data-produk.json` dengan 9 produk dummy — bisa diedit untuk generate PDF manual. Tapi untuk operasional, **selalu dari Odoo** agar harga & foto tetap sinkron dengan stok/kasir (`sale.order`).
