# Taksonomi Produk & Jasa Sarang Semut

> Status: **DRAFT usulan** (30 Nov 2026)  
> Dasar: wawancara Bagian 6, `namlah_catalog`, kebutuhan multi-organisasi/aliansi.

## 1. Prinsip

- Katalog inti harus generik untuk **semua barang, jasa, digital, dan aset**.
- **Kategori global dikunci platform**; unit dapat mengusulkan kategori baru lewat kurasi.
- Semua publikasi penting lewat **template/task kurasi**.
- Produk default milik unit; visibilitas lintas unit mengikuti **aliansi**.
- Keuangan/pajak/analytic dipisah sesuai aturan koloni/aliansi.

## 2. Taksonomi kategori tingkat atas

| Kode | Nama | Tipe | Stok | Kirim | Jadwal | Catatan |
|---|---|---|---:|---:|---:|---|
| G-FOOD | Pangan & Minuman | goods | Ya | Ya | Opsional | Segar, kemasan, bahan baku. |
| G-RETAIL | Ritel & Rumah Tangga | goods | Ya | Ya | Tidak | Sembako, kebersihan, perlengkapan. |
| G-HEALTH | Kesehatan & Kecantikan | goods | Ya | Ya | Opsional | Regulasi/izin bisa ditambah. |
| G-FARM | Pertanian & Perikanan | goods | Ya | Ya | Opsional | Hasil tani, bibit, pakan. |
| G-BUILD | Material & Bangunan | goods | Ya | Ya | Opsional | Material, alat bangunan. |
| G-FASHION | Fashion & Aksesoris | goods | Ya | Ya | Tidak | Pakaian, kerajinan. |
| G-ELECTRO | Elektronik & Perangkat | goods | Ya | Ya | Opsional | Gadget, suku cadang. |
| G-ASSET | Aset & Peralatan | goods/rental | Opsional | Opsional | Ya | Bisa disewa/dipinjam. |
| S-LOG | Logistik & Pengiriman | service | Tidak | Ya | Ya | Kurir, jastip, antar jemput. |
| S-PRO | Jasa Profesional | service | Tidak | Tidak | Ya | Konsultasi, desain, legal, admin. |
| S-CARE | Kebersihan & Perawatan | service | Tidak | Opsional | Ya | Bersih-bersih, perbaikan, pijat. |
| S-EDU | Pendidikan & Pelatihan | service/digital | Tidak | Tidak | Ya | Kelas, workshop, mentoring. |
| S-EVENT | Event & Tiket | service/digital | Opsional | Tidak | Ya | Tiket, penyelenggaraan. |
| D-CONTENT | Produk Digital | digital | Tidak | Tidak | Tidak | Ebook, template, lisensi. |
| D-SUB | Langganan | subscription | Tidak | Tidak | Ya | Membership premium, SaaS, konten. |
| F-DONATE | Donasi & Sosial | donation | Tidak | Tidak | Opsional | Donasi, wakaf, kampanye sosial. |

## 3. Template produk standar

| Template | Tipe Odoo | Stok | Kirim | Jadwal | Contoh |
|---|---|---|---:|---:|---:|
| Barang stok | `consu`/storable sesuai kebijakan | Ya | Ya | Tidak | sembako, suku cadang |
| Barang non-stok | `consu` | Tidak | Ya | Tidak | barang pesanan |
| Jasa per kunjungan | `service` | Tidak | Opsional | Ya | perbaikan, pijat |
| Jasa per jam | `service` | Tidak | Opsional | Ya | konsultasi, desain |
| Jasa pengiriman | `service` | Tidak | Ya | Ya | kurir, jastip |
| Produk digital | `service`/digital | Tidak | Tidak | Tidak | ebook, lisensi |
| Langganan | `service` | Tidak | Tidak | Ya | membership premium |
| Tiket/event | `service` | Opsional | Tidak | Ya | kelas, event |
| Sewa/aset | `service`/rental | Opsional | Opsional | Ya | alat, ruang |
| Donasi | `service` | Tidak | Tidak | Tidak | kampanye sosial |
| Bundling | combo/bundle | Tergantung | Tergantung | Opsional | paket produk |

## 4. Atribut minimum `product.product` / template

| Atribut | Tujuan |
|---|---|
| `x_namlah_kind` / tipe bisnis | goods/service/digital/subscription/rental/donation/bundle |
| `categ_id` | kategori global/lokal tervalidasi |
| `x_namlah_owner_unit_id` | unit pemilik |
| `x_namlah_visibility` | private/unit/aliansi/public |
| `x_namlah_publish_state` | draft/submitted/review/published/rejected/archived |
| `x_namlah_template_code` | asal template produk |
| `x_namlah_fulfillment_mode` | pickup/delivery/digital/schedule/on-site |
| `x_namlah_requires_stock` | stok wajib/tidak |
| `x_namlah_requires_schedule` | perlu jadwal |
| `x_namlah_analytic_account_id` | pemisahan keuangan |
| `x_namlah_channel_tags` | katalog, marketplace, komunitas, internal |
| `x_namlah_alliance_shareable` | bisa dibeli lintas aliansi |

## 5. Alur kurasi

1. **Usulan** — Semut/peran mengajukan submission (dari template kurasi).
2. **Review Ratu/Admin** — cek data, kategori, harga, foto, kepatuhan.
3. **Revisi** — jika kurang lengkap.
4. **Publish** — produk aktif sesuai visibilitas.
5. **Monitor** — audit perubahan harga/stok/status.

Semua transisi penting menghasilkan task/event/audit.

## 6. Aturan multi-organisasi & aliansi

- **Milik unit**: `owner_unit` wajib.
- **Aliansi**: jika aktif, produk `alliance_shareable` dapat dilihat/dibeli oleh koloni aliansi.
- **Harga**: bisa global platform, per unit, atau per aliansi; default per unit.
- **Stok**: milik unit/lokasi unit; tidak otomatis gabung kecuali aturan eksplisit.
- **Fulfillment**: unit pemilik bertanggung jawab, kecuali dialihkan lewat task/logistik.
- **Keuangan**: tetap terpisah per analytic account koloni.

## 7. Seed awal yang perlu dibuat

- Kategori tingkat atas 16 grup.
- Subkategori prioritas untuk pangan, ritel, logistik, pendidikan, digital, donasi.
- 11 template produk standar.
- Template kurasi produk, kurasi kategori, dan publikasi massal.