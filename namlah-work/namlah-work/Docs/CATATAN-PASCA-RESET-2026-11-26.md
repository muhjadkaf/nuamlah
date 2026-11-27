# Catatan pasca-reset produksi Namlah — 26 Nov 2026

> **Catatan versi (26 Nov 2026):** angka versi modul di dokumen ini adalah catatan historis pada saat penulisan, **bukan sumber kebenaran**. Versi aktual: [`VERSIONS.md`](VERSIONS.md) (turunan `__manifest__.py`).


> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


## Hasil akhir (tervalidasi)

Reset produksi dan rebuild struktur akuntansi sudah selesai. Service `NamlahOdoo`
berstatus RUNNING dan endpoint tervalidasi:

- `GET /api/odoo/health` (Host `namlah.lokal.or.id`) → `200`, bridge live, writes enabled.
- `GET /app/` (Host `namlah.lokal.or.id`) → `200`; Host lain → `404` (isolasi host OK).

State database `namlah`:

| Objek | Jumlah |
|---|---|
| `product.template` / `product.product` | 0 / 0 |
| `product.category` | 82 (12 root) |
| `res.partner` | 21 (partner user/company/employee dilindungi) |
| `sale.order`, `account.move`, `stock.picking`, `project.task`, `project.project` | 0 |
| `account.analytic.account` / plan | 11 / 3 (plus `Project Plan` bawaan) |
| Akun company 1 (aktif) | 235 (200 lokal Indonesia + 35 namlah aktif) |
| Akun namlah nonaktif | `1145`, `2195` (PPN, aktif 1 Jan 2027) |
| Jurnal company 1 | termasuk `INV`, `RKAS` |
| Jurnal company 2 (`PT Lokal Karya Bakti`) | `INV`, `RKAS` |

Modul terpasang: `l10n_id`, `account_usability`, `namlah_accounting`,
`namlah_lokalmart_accounting` — semuanya `installed`.

`namlah_lokalmart_accounting` `20.0.1.0.0` adalah modul template baru yang
idempoten: CoA lokal `id` + overlay 37 akun namlah (shared via `code_mapping_ids`),
analytic plan/account, taxonomy 12 root, jurnal, dan property partner/kategori
untuk company 1 dan 2.

## Rollback

Backup penuh sebelum reset:
`<backup_dir>/backup-full-namlah-reset-20261126-032845.dump`

## Batasan penting — jangan `-u` modul legacy dulu

Reset menghapus XMLID lama milik modul berikut:

- `namlah_accounting`: `account.account`, `account.journal`, `product.category`,
  dan sebagian `product.product` (`product_jasa_ojek`, `product_jasa_kurir`).
- `namlah_catalog`: `product.category` / `product.template` (`jasa_templates.xml`).
- `namlah_jastip`: `product.category` / `product.template`
  (`jasa_jastip.xml`, `jastip_config.xml` demo).
- `product` (core): `product.product_category_goods`, `product.product_category_services`.

Konsekuensi: menjalankan `-u namlah_accounting`, `-u namlah_catalog`, atau
`-u namlah_jastip` **akan gagal** karena data XML masih mereferensikan XMLID yang
sudah tidak ada. Selain itu, update tersebut akan mengembalikan produk/kategori
lawas dan merusak taxonomy baru.

**Tindakan yang aman saat ini:**

1. Gunakan `-i` / `-u namlah_lokalmart_accounting` untuk rebuild atau menyelaraskan
   struktur akuntansi. Hook di modul ini idempoten dan sudah di-`py_compile`.
2. Jangan menjalankan update modul legacy di atas sebelum migrasi data XML selesai.
3. Jika suatu modul legacy wajib di-update, lakukan di database staging: netralisasi
   data produk/kategori lama, arahkan ke taxonomy baru, dan uji alur jastip/trip
   (karena `namlah_jastip/models/jastip_config.py` masih memakai
   `env.ref('namlah_jastip.jasa_jastip_fee' / '...antar')` secara strict).

## Berikutnya (butuh keputusan)

Apakah data produk jasa lama (kurir, ojek, jastip, demo) perlu di-seed ulang secara
sengaja? Katalog saat ini sengaja kosong sesuai keputusan "GO — katalog kosong".
Jika iya, seeding sebaiknya dibuat sebagai modul/data baru yang memakai taxonomy
`namlah_lokalmart_accounting`, bukan dengan mengaktifkan kembali file data legacy.
