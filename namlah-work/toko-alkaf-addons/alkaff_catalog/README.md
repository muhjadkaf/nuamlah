# Alkaff Catalog — Katalog Parfum Lengkap (Portabel)

Modul Odoo **20.0** ini adalah paket portabel: sekali salin ke `addons_path`
server lain lalu *Install*, seluruh data parfum Alkaff langsung tersedia.
Tidak perlu mengunggah CSV atau menjalankan wizard manual.

## Isi yang sudah terpasang saat instalasi

| Item | Jumlah | Sumber |
|---|---|---|
| Produk (`product.template`) | 164 | `data/katalog_parfum_alkaff_odoo.csv` (+ `.xlsx` untuk audit) |
| Kategori produk | 6 | `data/product_category.xml` |
| Tag klasifikasi (`product.tag`) + ikon | 77 | `data/product_tag.xml`, `product_tag_icons.xml` |
| Klasifikasi tag per produk | 164 | `data/product_classification.xml` |
| Pengetahuan parfum | 411 | `data/pengetahuan-parfum.json` -> `data/knowledge.xml` |
| Supplier / brand owner | 12 | `data/suppliers.xml` |
| Field aroma & notes pada produk | 6 | `models/product_template.py` |
| Endpoint API baca-saja | 3 | `controllers/catalog.py` |

Rincian pengetahuan: 14 keluarga aroma, 135 note + alias, 78 deskriptor,
56 resep accord, 40 tema layanan, 70 frasa sensorik, 18 pagar klaim.

## Cara pindah & install di server lain

1. Salin folder `alkaff_catalog/` (atau ekstrak `alkaff_catalog_portable.zip`)
   ke dalam `addons_path` Odoo tujuan, mis. `/opt/odoo/addons/alkaff_catalog`.
2. Pastikan dependensi `base` dan `sale` tersedia (Odoo 20).
3. Restart Odoo, lalu **Apps -> Update Modules List**.
4. Cari **Alkaff Catalog — Katalog Parfum Lengkap (Portabel)** lalu *Install*.
   Via CLI:
   ```bash
   odoo -d <database_tujuan> -i alkaff_catalog --stop-after-init
   ```
5. Cek: **Sales -> Products** (164 produk), menu **Alkaff -> Pengetahuan Parfum**
   dan **Alkaff -> Supplier / Brand Parfum**, serta kanban Products untuk tag.

Versi modul: `20.0.5.0.0`, lisensi LGPL-3. Kompatibel dengan Odoo 20.
Untuk Odoo 17/18/19, sesuaikan ACL (`security/ir.access.csv`), widget warna
tag, dan sintaks view (`<list>` vs `<tree>`) sebelum install.

## Konsep penting

- **Warna = grup tag**, **emoji = nilai**. Widget yang dipakai
  `many2many_tags_color_dot` karena `product.tag.color` berupa hex di Odoo 20.
- **Satu produk = satu kartu kanban**: group-by memakai `family_utama`,
  bukan `product_tag_ids` yang many2many.
- Tag, keluarga, dan notes adalah **gambaran edukatif** dari teks katalog,
  **bukan komposisi resmi pabrik** dan bukan klaim identik brand asli.
- Harga yang kosong di CSV sengaja dibiarkan 0; tidak mengarang harga jual
  maupun modal. Data supplier perlu diverifikasi ulang sebelum transaksi.
- `data/products.xml` memakai `noupdate="1"` agar edit lokal (misal harga)
  tidak ditimpa saat modul di-upgrade. Data referensi lain dapat diperbarui.

## Wizard & API (tetap disertakan)

- **Alkaff -> Import Katalog Parfum**: impor ulang CSV jika diperlukan
  (idempoten berdasarkan `Internal Reference`). CSV sudah ikut di `data/`.
- **Alkaff -> Klasifikasi Tag Parfum**: terapkan ulang tag klasifikasi
  (idempoten, tidak menghapus tag buatan user).
- `GET /alkaff/api/health`, `/alkaff/api/themes`,
  `/alkaff/api/recommendations?keyword=...&limit=...` — baca-saja, tidak
  mengembalikan harga/supplier. CORS default `https://alkaff.lokal.or.id`;
  ubah lewat environment variable `ALKAFF_CORS_ORIGIN` di server tujuan bila
  memakai domain lain (mis. `ALKAFF_CORS_ORIGIN=https://toko.example.com`).

## Catatan privasi & akurasi

- Data supplier memuat alamat, telepon/WhatsApp, dan email kontak publik.
  Tinjau ulang sebelum membagikan modul ke pihak luar.
- Harga (`Cost Price`) adalah harga pembelian historis/referensi, bukan harga
  jual final. Kosong tetap kosong.
- Notes, keluarga, dan pagar klaim bersifat edukatif; bukan komposisi resmi
  pabrik atau klaim identik dengan brand asli. Verifikasi sebelum dipakai
  sebagai klaim penjualan.

## Validasi sebelum rilis

Jalankan pengecekan sintaks (tanpa server Odoo):

```bash
python3 -m py_compile alkaff_catalog/__manifest__.py alkaff_catalog/models/*.py \
  alkaff_catalog/wizards/*.py alkaff_catalog/controllers/*.py
python3 - <<'PY'
import glob, xml.etree.ElementTree as ET
for f in glob.glob('alkaff_catalog/**/*.xml', recursive=True):
    ET.parse(f)
print('XML OK')
PY
```
