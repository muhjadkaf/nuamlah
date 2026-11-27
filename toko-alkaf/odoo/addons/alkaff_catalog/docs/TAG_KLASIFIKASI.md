# Tag Klasifikasi Parfum Alkaff

## Prinsip

- **Warna = grup**, **emoji = nilai**. Warna disimpan di `product.tag.color`
  sebagai hex (Odoo 20), sehingga harus dipasangkan dengan widget
  `many2many_tags_color_dot` — widget `many2many_tags` biasa mengharapkan
  warna integer.
- Satu produk = satu kartu. Group kanban memakai `family_utama` (satu nilai),
  bukan `product_tag_ids` (many2many).
- Tag hanya dipakai untuk chip, filter, dan pencarian.

## Grup tag

| Grup | Prefix XML ID | Warna | Contoh |
|---|---|---|---|
| Penanda | `tag_cat_` | `#CDD110` | 💠 Parfum, 🇮🇩 Lokal Indonesia |
| Keluarga | `tag_fam_` | `#8E7DBE` | 🌸 Floral Putih, 🍫 Gourmand |
| Gender | `tag_gen_` | `#56A5DB` | ♀ Wanita, ♂ Pria, ⚥ Unisex |
| Konsentrasi | `tag_conc_` | `#F7A440` | 💎 Extrait, 🧴 EDP |
| Waktu | `tag_time_` | `#FCCF00` | 🌙 Malam, 🏢 Kantor |
| Musim | `tag_season_` | `#71BF44` | 🌧️ Hujan, 🏖️ Panas |
| Bagian note | `tag_note_` | `#36C5AD` | 🔺 Top, ❤️ Heart, 🔻 Base |
| Material | `tag_mat_` | `#FF7BA9` | 🌹 Rose, 🍦 Vanilla |

## Sumber klasifikasi

`models/classification_data.py` berisi hasil klasifikasi 164 produk oleh
empat agen paralel, divalidasi terhadap:

- `data/pengetahuan-parfum/01_keluarga_aroma.csv` (14 keluarga kanonik)
- `data/pengetahuan-parfum/02_taksonomi_notes.csv` (135 note + alias)
- pola terstruktur pada kolom `Description` CSV katalog

Catatan: keluarga dan notes adalah gambaran edukatif berdasarkan teks
katalog, **bukan komposisi resmi pabrik**. Konsentrasi hanya diisi bila
eksplisit di nama; yang tidak diketahui sengaja dibiarkan tanpa tag.

## Cara pakai

1. Upgrade modul agar tag, field, dan view terpasang:
   `-u alkaff_catalog` pada database `nml`.
2. Buka menu **Alkaff → Klasifikasi Tag Parfum**, klik
   **Terapkan Tag Klasifikasi**.
3. Wizard idempoten: menjalankan ulang tidak membuat duplikat dan tidak
   menghapus tag yang dibuat manual oleh user.
4. Di kanban Products, tiap tag tampil sebagai **satu gambar ikon simbol**
   (tanpa teks), diurutkan menurut `sequence`. Nama lengkap tag tetap tersimpan
   di `product.tag.name` dan terlihat di form/list. List view tetap menampilkan
   chip teks berwarna.
   Gunakan `family_utama` untuk group-by agar tiap produk tetap satu kartu.

Ikon dibuat dari emoji di nama tag oleh `tools/generate_tag_icons.py`
(Noto Color Emoji + Pillow) dan disimpan ke `product.tag.image` lewat
`data/product_tag_icons.xml`.

## Batasan

- Notes dan klaim aroma tidak boleh dipakai sebagai klaim identik dengan
  brand asli atau klaim komposisi resmi.
- Harga kosong dalam katalog tetap kosong; wizard ini tidak menyentuh harga.
- 11 produk ber-`confidence` rendah tercatat di log untuk tinjauan admin.
