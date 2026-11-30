# Rancangan Produk & Struktur Katalog Namlah — Draf 20 Nov 2026

> **Catatan versi (26 Nov 2026):** angka versi modul di dokumen ini adalah catatan historis pada saat penulisan, **bukan sumber kebenaran**. Versi aktual: [`VERSIONS.md`](VERSIONS.md) (turunan `__manifest__.py`).


**Status: DRAF UNTUK KEPUTUSAN OWNER & PEDOMAN IMPLEMENTASI.** Sebagian alur sudah berjalan
di kode, sebagian lagi masih target F1–F3. Dokumen ini **bukan** laporan hasil audit dan
**bukan** perubahan data produksi.

> **ADR-002 §11.1 (30 Nov 2026) menggantikan bagian company/koloni di bawah:**
> satu `res.company` pembukuan; koloni = `hr.department` + `x_namlah_koloni_code`
> + membership `active`, bukan `res.company` dan bukan sekadar `res.partner`.
> `company_id`/`company_ids` hanya transitional (§7.5, sunset 2026-12-31).

Dibaca oleh:

- **User (semut, surveyor, UMKM, kasir, kurir, Ratu koloni):** bagian 1–3, 5, 9.
- **Administrator / developer Odoo:** seluruh bagian, terutama 4, 6–8, 10–12.

Sumber acuan:

- `Docs/AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md` — keputusan Y-1…Y-7, CoA, analytic.
- `Docs/Spesifikasi-Namlah-Yayasan.md` §16 — glosarium entitas (koloni, koperasi, yayasan).
- `Docs/PRODUK-KATALOG-2026-11-16.md` — audit katalog & temuan kualitas data.
- Kode: `namlah_core/models/x_namlah_product_submission.py`,
  `namlah_catalog/models/{product_submission,product_category,koloni_dashboard}.py`,
  `namlah_api/controllers/{products,catalog,colonies,phototasks}.py`,
  `namlah_catalog/data/jasa_templates.xml`.
- Snapshot DB lokal `namlah` per 20 Nov 2026 (query read-only di §11). Angka berubah
  mengikuti import/seed — jangan dianggap mutlak.

---

## 1. Ringkasan satu halaman

Namlah memakai **satu katalog master** di Odoo. Satu produk hanya dibuat **satu kali**
(di `product.product`), lalu **banyak koloni** memakai produk itu dengan cara **memilih**
("Mega pick" / mengaktifkan penjualan), **bukan menyalin**produk.

Alur hidup sebuah produk:

```
Pengajuan (submission, pending)
   → Task kurasi otomatis untuk Ratu koloni (+ notifikasi WA)
   → Ratu: Terbitkan (published) atau Tolak (rejected + alasan)
   → Product master dibuat/diupdate dari SKU/barcode yang sama
   → (opsional) Ratu Mega memilih produk itu untuk katalog nasional
   → Produk tampil di LokalMart sesuai scope koloni
   → Transaksi ditulis Odoo: SO → invoice/rekap → analytic Koloni + Produk
```

Tiga aturan emas:

1. **Kategori diambil dari tree yang disetujui** (`x_namlah_status = approved`), bukan teks
   bebas dari supplier, bukan `search(ilike)` + `create` otomatis.
2. **SKU (`default_code`) adalah identitas abadi.** Barcode hanya untuk EAN/UPC yang valid.
3. **Koloni adalah dimensi, bukan salinan database.** Secara teknis Odoo memakai
   `x_namlah_koloni_code` dan `hr.department` + membership `active` (ADR-002 §11.1;
   `res.company` hanya pembukuan); dalam bahasa manusia tetap disebut *koloni*.

---

## 2. Istilah yang dipakai

| Istilah | Arti di Odoo |
|---|---|
| **Produk master** | `product.template` / `product.product` — satu baris per SKU, dipakai bersama semua koloni (`company_id` kosong). |
| **Submission** | `x_namlah.product.submission` — antrean usulan/foto/harga sebelum menjadi produk master. |
| **Kind** | Jenis usulan: `survey`, `umkm`, `koloni`, `usedgoods`, `jastip`. |
| **Koloni** | `hr.department` + `x_namlah_koloni_code` + membership `active` (ADR-002 §11.1). `res.partner` dengan `x_namlah_is_koloni = True` adalah mirror komersial; bukan `res.company` (satu company pembukuan). |
| **Ratu** | Pengkurasi koloni; satu-satunya yang boleh terbitkan/tolak usulan di koloninya. |
| **Mega pick** | `x_namlah.mega.catalog.pick` — kurasi Ratu Mega atas produk yang sudah terbit di koloni lain. Tidak menyalin data produk. |
| **Jastip** | `kind = jastip` — barang dari toko eksternal; boleh tanpa kode koloni (global). |
| **SKU** | `default_code` pada produk / `x_sku` pada submission. Unik, tidak diubah setelah terbit. |
| **PLU** | Kode internal kasir (usulan field baru `x_namlah_plu`), **bukan** barcode EAN. |
| **LokalMart** | Etalase pembeli; menampilkan submission `published` + `x_sell_on_lokalmart = True` sesuai scope koloni. |

---

## 3. Produk apa saja yang boleh diinput

### 3.1 Matriks jenis produk

| Jenis | Representasi Odoo | `x_kind` / tipe | Siapa boleh mengajukan | Keterangan |
|---|---|---|---|---|
| Barang kelontong / ritel (makanan, minuman, personal care, rumah tangga, dll.) | `product.product`, `type = consu` (`is_storable` target = True setelah F0) | `survey`, `umkm`, `koloni` | Surveyor/UMKM/Ratu; `koloni` hanya Ratu/admin | Wajib SKU, kategori approved, harga > 0, foto. |
| Barang bekas | `product.product`, `type = consu` | `usedgoods` | Semua semut terhubung | Toko = pengaju sendiri; wajib diperiksa Ratu. |
| Barang jastip (toko luar) | `product.product`, `type = consu` | `jastip` | Surveyor, Ratu, admin | Boleh `x_koloni_code` kosong = katalog nasional. Harga 0 hanya untuk template jasa, bukan barang. |
| Jasa koloni | `product.product`, `type = service`, kategori `Jasa Koloni` | template tetap | Ratu/admin (boleh submit varian) | 6 template bawaan: Kurir Paket, Kurir Makanan, Pijat & Refleksi, Antar Jemput Sekolah, Jasa Titip (Jastip), Perbaikan Rumah Ringan. |
| Jasa platform | `product.product`, `type = service` | bukan submission | Sistem/seed | `Standard delivery` (kategori Deliveries), `Gift Card`, `Top-up eWallet`, `E-Wallet Namlah`. |
| E-book / Pustaka | `x_namlah.ebook` (model sendiri) | — | Pengelola pustaka | **Bukan** `product.product`; wajib file PDF/EPUB sebelum `x_published = True`; boleh global atau per koloni. Tidak masuk keranjang LokalMart kecuali diputuskan terpisah. |
| Kursus / eLearning | `slide.channel` + `slide.slide` | — | Pengelola eLearning | Konten program, bukan produk jualan. |
| Donasi / program | Bukan produk | — | Koperasi/Ratu | Dicatat sebagai jurnal 4150 / 2200 (lihat dokumen akuntansi §3–§4), bukan submission produk. |

**Yang tidak boleh diinput sebagai produk:** nama/nomor telepon partner, task, kategori,
akun, jurnal, dan snapshot scrape (`stok=`, `diskon=`, tanggal scrape) ke dalam `x_notes`.

### 3.2 Field wajib saat pengajuan (untuk user)

| Field | Aturan |
|---|---|
| Nama (`x_name`) | Minimal 2 karakter, atau scan barcode yang dikenal. Bersih: tanpa spasi ganda, tanpa `#`, tanpa prefix supplier (`858*`, `AQ*`, `BMW `…). |
| Harga (`x_price`) | Angka ≥ 0. Harga 0 hanya untuk template jasa yang memang ditentukan; barang wajib > 0. |
| Kategori (`x_category_id`) | **Pilih dari tree**, bukan diketik bebas. Harus berstatus `approved`. |
| SKU (`x_sku`) | Wajib untuk barang; pola disarankan `<PREFIX>-<NOMOR>` (mis. `KD-91173`, `MITRA-264`). Unik. |
| Barcode (`x_barcode`) | Hanya EAN-8/EAN-13/UPC-A yang lolos checksum. Kode PLU masuk field terpisah (usulan). |
| UoM (`x_uom` → `uom_id`) | Default `Unit`. Untuk barang segar kg/ikat/sisir **tunggu keputusan harga per-kg vs per-pack**. |
| Foto (`x_image_1920`) | JPEG/PNG/WebP, ≤ 4 MB, disimpan di filestore Odoo. Dilarang hotlink URL supplier. |
| Koloni (`x_koloni_code`) | Diisi otomatis dari sesi user. Hanya Ratu/admin yang boleh mengubah, dan hanya ke koloninya sendiri (admin boleh lintas). |
| Toko (`x_store_partner_id`) | `survey` wajib memilih UMKM dalam koloni yang sama; `usedgoods`/`jastip` = pengaju; `umkm` = partner UMKM bersangkutan. |

---

## 4. Struktur data (untuk administrator)

### 4.1 Peta model

> Status: "7 company" di peta bawah adalah snapshot 20 Nov 2026, bukan desain
> koloni (ADR-002 §11.1: satu company pembukuan; koloni = `hr.department` +
> kode + membership `active`).

```
res.company (7; mesin scoping teknis, bukan "koloni" dalam bahasa user)
└── res.partner  x_namlah_is_koloni=True, x_namlah_koloni_code  ← Koloni
     ├── x_namlah.product.submission  ← antrean (pending/published/rejected)
     │    ├── x_category_id ──────────► product.category (tree approved)
     │    ├── x_product_id ───────────► product.product       ← MASTER (1 SKU = 1 baris)
     │    ├── x_task_id ──────────────► project.task (Kurasi: ...)
     │    ├── x_namlah.product.image   ← galeri, butuh approval Ratu
     │    ├── x_namlah.product.review  ← ulasan 1–5, butuh moderasi
     │    └── x_namlah.mega.catalog.pick ← kurasi Mega (tanpa salin produk)
     └── sale.order / account.move     ← x_namlah_koloni_code, analytic Koloni + Produk
```

### 4.2 `product.category` — tree kategori

- Kedalaman maksimal **3 level**; root yang dipakai saat ini antara lain: Makanan,
  Minuman, Kebutuhan Dapur, Kebutuhan Rumah, Kebutuhan Ibu & Anak, Produk Segar & Beku,
  Personal Care, Kebutuhan Kesehatan, Lifestyle, Pet Foods, Rokok & Tembakau,
  Rumah Tangga, Lainnya, Services.
- Field tambahan Namlah: `x_namlah_status` (`approved`/`pending`),
  `x_namlah_koloni_code`, `x_namlah_proposed_by_partner_id`.
- **Ratu koloni boleh mengusulkan kategori baru (pending); Institute/admin yang menyetujui**
  lewat `action_approve_category()`. Kategori pending tidak boleh dipakai produk terbit.
- Nama kategori = nama simpul, **bukan path** (`"Penyimpanan"`, bukan
  `"Rumah Tangga / Penyimpanan & Organizer / Penyimpanan"`).
- Setiap kategori yang dipakai produk harus dipetakan ke akun pendapatan/beban
  (`income_account`/`expense_account`) dan akun analitik kategori — lihat §8.

### 4.3 `x_namlah.product.submission` — antrean

Field utama: `x_name`, `x_sku`, `x_barcode`, `x_category_id` (+ `x_category` teks warisan),
`x_price`, `x_uom`, `x_notes`, `x_image_1920`, `x_kind`, `x_status`,
`x_rejection_reason`, `x_koloni_code`, `x_store_partner_id`,
`x_submitted_by_partner_id`, `x_reviewed_by_partner_id`, `x_sell_on_lokalmart`,
`x_product_id`, `x_task_id`.

Status:

| Status | Arti | Bisa diedit? | Bisa dipublish? |
|---|---|---|---|
| `pending` | Menunggu kurasi Ratu | Ya, oleh pemilik (sebelum divalidasi) atau Ratu/admin | Ya |
| `published` | Sudah jadi produk master & tampil di katalog | Tidak lewat form submission | Tidak (idempoten) |
| `rejected` | Ditolak, wajib ada `x_rejection_reason` | Tidak | Tidak |

Saat dibuat, `namlah_catalog` otomatis:
- menautkan `x_product_id` bila SKU sudah ada (cocok exact, case-insensitive);
- membuat `project.task` di project "Kurasi Katalog — <koloni>", stage "Diusulkan",
  assignee Ratu/admin koloni, + notifikasi WA (best-effort).

### 4.4 `product.product` — master

| Field | Aturan target |
|---|---|
| `name` | Nama customer-facing, sudah dibersihkan. Nama mentah supplier disimpan di `x_notes`/field raw. |
| `default_code` | SKU abadi, unik. Dipakai struk, POS, impor, dan analytic account produk. |
| `barcode` | EAN/UPC valid saja. 1 barcode = 1 varian. |
| `categ_id` | Kategori `approved` dari tree; wajib. |
| `type` | `consu` untuk barang, `service` untuk jasa. |
| `is_storable` | Target `True` untuk barang setelah keputusan stok/POS (F0). |
| `uom_id` | `Unit` default; mapping segar menunggu keputusan harga. |
| `list_price` | Harga acuan malam. Harga siang = pricelist (formula belum final). |
| `sale_ok`, `purchase_ok`, `active` | `True` untuk produk jualan. |
| `image_1920` | Filestore, bukan URL. |
| `company_id` | **Kosong (NULL)** untuk master bersama. Hak akses koloni diatur lewat `x_koloni_code` di submission, bukan dengan menyalin produk per company. |

---

## 5. Alur kerja & siapa boleh apa

### 5.1 Pengajuan → terbit

1. **Pengaju** buat submission lewat aplikasi/API `/api/products/submissions` (atau form
   Odoo). Role check: `survey` → surveyor, `umkm` → UMKM, `usedgoods` → semua semut,
   `jastip` → surveyor/Ratu/admin, `koloni` → Ratu/admin.
2. Sistem mengisi `x_koloni_code` dari sesi, membuat task kurasi, mengirim WA ke Ratu.
3. **Ratu** membuka `Kurasi Katalog — <koloni>` (dashboard/antrean), memeriksa nama,
   harga, foto, kategori, dan keaslian barang.
4. Ratu memilih:
   - **Terbitkan** → `x_status = published`, product master dibuat/diupdate,
     `x_reviewed_by_partner_id` diisi, task dipindah ke stage "Terbit".
   - **Tolak** → `x_status = rejected`, `x_rejection_reason` wajib, task ke "Ditolak".
   - SLA: maksimal **2 hari kerja** (target; belum diimplementasikan sebagai timer).

   **Sinkronisasi stage ↔ status bersifat dua arah.** Memindahkan task kurasi ke
   "Terbit" menjalankan aksi terbit lengkap (product master dibuat/diupdate,
   `x_status = published`, reviewer diisi); ke "Ditolak" menjalankan aksi tolak
   (`x_status = rejected`, alasan wajib). Membawa task yang ditolak (belum punya
   produk) kembali ke "Diusulkan"/"Validasi Ratu" mengembalikannya ke `pending`.
   Produk yang sudah `published` **tidak pernah diundur** hanya karena stage
   dimundurkan. Semua jalur kini menghasilkan hasil yang sama: tombol di task,
   drag kanban / `/api/tasks/<id>/status`, Dashboard Koloni, `/api/kurasi/...`,
   maupun `/api/products/submissions/...` (`namlah_catalog/models/project_task.py`
   `write()` + flag anti-loop; `namlah_api/controllers/products.py` `_sync_kurasi_stage`).
5. Setelah terbit, perubahan data tidak lagi lewat form submission. Gunakan
   `/api/products/move` (Ratu/admin: pindah koloni, ubah kind, ubah kategori) atau
   edit langsung di master oleh admin.

### 5.2 Katalog & koloni

- `scope = mega`: hanya submission koloni `mega_lokalkaryabakti`, `published`, bukan jastip.
- `scope = koloni`: koloni aktif + basis (`mega_lokalkaryabakti`, `koloni_mitramart`)
  + data tanpa koloni; tidak termasuk jastip.
- `scope = jastip`: khusus `x_kind = jastip`.
- Ratu/admin tanpa koloni aktif melihat semua (admin) atau koloni sendiri + global jastip.
- **Mega pick**: Ratu Mega memilih submission terbit dari koloni lain →
  `x_namlah.mega.catalog.pick` aktif. Koloni lain tetap merujuk ke `x_product_id` yang sama;
  tidak ada baris produk baru.

### 5.3 Penjualan, stok, akuntansi

- Checkout → `sale.order` membawa `x_namlah_koloni_code`.
- Invoice/rekap harian kasir (Y-3: **satu `account.move` per hari per koloni per kasir**,
  bukan auto-invoice per SO) membawa akun CoA dari kategori produk + analytic
  **Koloni** dan **Produk**.
- Tidak ada jurnal manual dari controller. Controller hanya memastikan field dimensi terisi.

### 5.4 Matriks akses ringkas

| Aksi | Semut | Surveyor | UMKM | Kasir | Ratu | Admin/Institute |
|---|---|---|---|---|---|---|
| Ajukan `survey` | — | Ya | — | — | Ya | Ya |
| Ajukan `umkm` | — | — | Ya | — | Ya | Ya |
| Ajukan `usedgoods` | Ya | Ya | Ya | Ya | Ya | Ya |
| Ajukan `jastip` | — | Ya | — | — | Ya | Ya |
| Terbit/tolak usulan | — | — | — | — | Ya (koloninya) | Ya (semua) |
| Usulkan kategori baru | — | — | — | — | Ya (pending) | Ya (approve) |
| Ubah koloni produk | — | — | — | — | Ya (koloninya) | Ya |
| Edit master langsung | — | — | — | — | — | Ya |
| Mega pick | — | — | — | — | Ratu Mega | Ya |

---

## 6. Aturan kategori (khusus admin)

1. **Sumber kebenaran = tree `product.category`, bukan field teks.** `x_category` hanya
   turunan (`complete_name`) untuk kompatibilitas lama/API.
2. Dilarang membuat kategori dari `search([('name','ilike', teks)])` + `create` saat publish.
   Teks yang tidak cocok masuk **karantina** (`pending` / kategori `Lainnya` sementara),
   bukan jadi root baru.
3. Maksimal 3 level. Nama unik per induk. Tidak boleh mengandung `/`, `>`, spasi
   berlebih, atau seluruh path.
4. Kategori baru dari Ratu = `x_namlah_status = pending`, `x_namlah_koloni_code` terisi;
   Institute menyetujui → `approved`.
5. Kategori untuk produk non-grocery (ATK, peralatan/kaki meja, dll.) harus dibuat sebagai
   **cabang baru yang disengaja** (mis. root `Peralatan & ATK`), bukan dipaksa masuk
   Makanan/Minuman atau dibuang ke `Lainnya`.
6. `Lainnya` bukan tempat akhir: setiap produk di sana harus diberi kategori atau
   diberi status karantina dengan alasan.
7. Mapping kategori → akun pendapatan/beban + akun analitik kategori wajib sebelum
   kategori dipakai transaksi (F1).

---

## 7. Aturan koloni & multi-company

> ADR-002 §11.1 (30 Nov 2026): `res.company`/`company_ids` di bagian ini adalah
> satu-ledger/transitional (§7.5, sunset 2026-12-31), bukan company per koloni;
> tidak ada rencana menaikkan koloni menjadi `res.company` baru.

- **Satu master, banyak koloni.** Produk tidak disalin per koloni. Yang berbeda antar
  koloni adalah: `x_koloni_code` di submission, `x_sell_on_lokalmart`, harga/stok milik
  koloni (via pricelist/warehouse bila diperlukan), dan analytic koloni di jurnal.
- `res.company` tetap dipakai Odoo untuk hak akses/pemisahan data teknis, tetapi menurut
  `Spesifikasi-Namlah-Yayasan.md` §16, **dalam bahasa produk/UI disebut koloni/koperasi**.
- Snapshot lokal: **7 company** tapi hanya **5 partner koloni** dengan kode. Bersihkan
  partner koloni duplikat/kosong pada F0 sebelum analytic dibuat.
- Sesuai **Y-1 hybrid / ADR-002 D1**: koloni memakai **analytic account** pada satu
  ledger; tidak ada koloni yang dinaikkan menjadi `res.company` baru.
- Sesuai **Y-2**: buku besar induk sementara = **Namlah Institute** (komunitas masyarakat),
  bukan PT. Master produk tetap `company_id = NULL`.
- Produk tanpa koloni (`x_koloni_code` kosong) **hanya sah untuk jastip nasional**;
  submission impor/manual tanpa koloni dari kind lain harus ditolak/didata ulang.

---

## 8. Hubungan dengan akuntansi & analytic (ringkas)

Rincian penuh ada di `Docs/AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md`.

| Konsep | Penerapan pada produk |
|---|---|
| CoA | `product.category` → akun pendapatan (4100/4110/4120/4130/4140) dan HPP/beban (5100/5210/5500). Tidak ada jurnal manual. |
| Analytic Koloni | `account.analytic.account` per `x_namlah_koloni_code`, `company_id = False` agar dipakai semua company. |
| Analytic Produk | `account.analytic.account` per SKU (`SKU-<default_code>`), juga shared. Tiap baris jurnal membawa `{koloni, produk}: 100`. |
| Cara isi otomatis | `account.analytic.distribution.model` dengan filter `product_id`, `product_categ_id`, `company_id`; SO line dan invoice line mengisi `analytic_distribution` sendiri. |
| Rekap kasir Y-3 | Karena rekap move dibuat tanpa SO line, `analytic_distribution` di-set eksplisit per baris rekap (pecah per produk/kategori). |
| PPN | Aktif 1 Jan 2027 (Y-5); akun 1145/2195 disiapkan, belum dipakai. |

---

## 9. Checklist input & validasi (untuk user)

Sebelum menekan **Ajukan**:

- [ ] Nama sudah bersih (tanpa `#`, prefix supplier, atau spasi ganda).
- [ ] Harga angka, ≥ 0; barang > 0.
- [ ] Kategori **dipilih** dari tree, bukan diketik; statusnya disetujui.
- [ ] SKU ada & unik; barcode hanya EAN/UPC valid (PLU bukan barcode).
- [ ] Satuan sudah benar (Unit/kg/ikat — ikuti keputusan harga yang berlaku).
- [ ] Foto asli, ≤ 4 MB, bukan hotlink.
- [ ] `x_notes` berisi deskripsi/catatan kurasi, **bukan** `stok=`/`diskon=` hasil scrape.
- [ ] Koloni sudah sesuai sesi (jangan minta Ratu/admin memindahkan kemudian).

Setelah terbit:

- [ ] Cek muncul di katalog dengan scope yang benar (mega/koloni/jastip).
- [ ] Cek kategori di master produk (bukan "Lainnya"/kosong).
- [ ] Cek foto utama & harga tampil.
- [ ] Cek akun kategori & analytic koloni/produk sudah terisi (admin, F1).

---

## 10. Kondisi saat ini & utang teknis

Snapshot 20 Nov 2026 (DB lokal `namlah`): **17.551 produk master**, **17.747 submission**
(mayoritas `jastip`, 204 tanpa koloni), **280 kategori / 24 root**, **5 partner koloni**,
**7 company**, galeri/ulasan/Mega pick masih 0 baris, **CoA 0 akun**, **analytic 0 akun &
0 rule**. Artinya struktur alur sudah ada, tapi kualitas data dan F1 belum selesai.

| # | Temuan | Bukti/kode | Dampak | Prioritas |
|---|---|---|---|---|
| 1 | Kategori dibuat otomatis dari teks `ilike` saat publish | `namlah_api/controllers/products.py:335-338`, `phototasks.py:367-370` | Duplikat kategori, nama = path, kategori tak-approved | **P0** |
| 2 | Publish lewat dashboard tidak mengisi `categ_id`, UoM, tipe, company, analytic | `namlah_catalog/models/koloni_dashboard.py:158-171` | Produk baru tanpa kategori; tidak bisa dilaporkan | **P0** |
| 3 | Publish lewat API mengisi kategori dari teks, bukan `x_category_id` | `namlah_api/controllers/products.py:332-357` | Kategori angular dengan tree | **P0** |
| 4 | 3 root kategori bernama path lengkap; `Lainnya` ±130 produk; 50 kategori kosong | snapshot DB | Kategori mustahil dipakai konsisten | P1 |
| 5 | Mayoritas submission ber-`kind = jastip` & milik mega (efek migrasi import) | snapshot DB | Scope katalog & SLA kurasi jadi bias | P1, perlu konfirmasi owner |
| 6 | Barcode PLU internal, UoM segar = `Unit`, `is_storable` hampir semua false | audit 16 Nov | Kasir/stok/PPN tidak akurat | P1 |
| 7 | Belum ada CoA, akun kategori, analytic account/rule | snapshot DB | Jurnal & laba-rugi koloni/produk belum jalan | **P0 (F1)** |
| 8 | Foto/ulasan/Mega pick belum dipakai meski modelnya ada | snapshot DB | Fitur ada tetapi tidak terlihat user | P2 |

### Urutan perbaikan yang disarankan

1. **P0 — F0/F1:** backup → bersihkan partner/kategori duplikat → import CoA → set akun
   kategori → buat analytic Koloni + Produk (shared) → rule distribusi.
2. **P0 — kode:** ganti dua jalur publish agar memakai `x_category_id` yang `approved`,
   mengisi `categ_id`/`uom_id`/`type`/`company_id`, dan menolak kategori baru langsung.
3. **P1 — data:** kategorikan ulang `Lainnya`, hapus kategori path/root ad-hoc, putuskan
   nasib 204 submission tanpa koloni, validasi barcode (PLU → field baru).
4. **P2 — operasional:** aktifkan galeri/ulasan/Mega pick, SLA kurasi 2 hari, dashboard
   kualitas (tanpa foto, barcode invalid, harga stale, kategori pending).

Setiap operasi massal wajib: dump dulu → dry-run → eksekusi saat traffic rendah →
verifikasi dengan query §11. Pola ini mengikuti `Docs/PRODUK-KATALOG-2026-11-16.md` §6.

---

## 11. Query verifikasi (read-only)

Jalankan pada DB `namlah` untuk memperbarui angka di dokumen ini:

```sql
-- Ringkasan
SELECT (SELECT count(*) FROM product_template) AS produk,
       (SELECT count(*) FROM x_namlah_product_submission) AS submission,
       (SELECT count(*) FROM product_category) AS kategori,
       (SELECT count(*) FROM product_category WHERE parent_id IS NULL) AS root,
       (SELECT count(*) FROM res_company) AS company,
       (SELECT count(*) FROM res_partner WHERE x_namlah_is_koloni) AS koloni;

-- Jenis & status submission
SELECT x_kind, x_status, count(*)
FROM x_namlah_product_submission GROUP BY 1,2 ORDER BY 1,2;

-- Kategori bermasalah
SELECT id, name->>'en_US' AS nama
FROM product_category
WHERE name->>'en_US' ~ '[/>]' OR x_namlah_status <> 'approved';

-- Produk tanpa kategori / di Lainnya
SELECT count(*) FILTER (WHERE t.categ_id IS NULL) AS tanpa_kategori,
       count(*) FILTER (WHERE c.parent_path LIKE '269/%') AS di_lainnya
FROM product_template t LEFT JOIN product_category c ON c.id = t.categ_id;

-- Kesiapan akuntansi & analytic
SELECT (SELECT count(*) FROM account_account) AS coa,
       (SELECT count(*) FROM account_analytic_plan) AS plan,
       (SELECT count(*) FROM account_analytic_account) AS akun_analitik,
       (SELECT count(*) FROM account_analytic_distribution_model) AS rule_analitik;
```

---

## 12. Keputusan yang masih dibutuhkan owner

1. Nasib 204 submission `jastip` tanpa kode koloni: katalog nasional sah atau data impor
   yang harus dikategorikan ulang? (§5.2, §10)
2. Harga barang segar: **per kg atau per pack**? (menentukan UoM & stok)
3. Formula final **harga siang**, batas markup, label transparansi, dan perlakuan PPN.
4. Field baru `x_namlah_plu` + barcode hanya EAN valid — setuju?
5. Kapan `is_storable = True` diaktifkan untuk barang (dampak POS/stok).
6. Root kategori baru untuk produk non-grocery (ATK/peralatan) atau kah produk tersebut
   tidak dijual di LokalMart?
7. Apakah analytic per SKU dibuat untuk **semua** 17,5 ribu produk atau bertahap
   (kategori dulu, SKU prioritas dulu)? (§8)
8. SLA kurasi 2 hari + batas nominal approver Y-7 (Ratu vs PIC Koperasi).

---

## 13. Referensi

- `Docs/AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md` (CoA, analytic, Y-1…Y-7, F1–F4)
- `Docs/Spesifikasi-Namlah-Yayasan.md` (entitas & tata kelola, glosarium §16)
- `Docs/PRODUK-KATALOG-2026-11-16.md` (audit & renovasi katalog)
- `Docs/BERANDA-KPI-NOTIFIKASI-2026-11-20.md` (role-aware Beranda, temuan #9)
- `namlah-odoo-addons/namlah_catalog/README.md`, `namlah-odoo-addons/namlah_api/controllers/catalog.py`

---

## 14. F1 lanjutan — urutan teknis & seed aman (22 Nov 2026)

> **Baca dulu:** dokumen akuntansi menyatakan F1–F4 sudah *live* di produksi
> (21 Nov 2026). DB lokal `namlah` masih tertinggal (6 analytic account,
> 0 rule). Konfirmasi DB target sebelum menulis apa pun.

### 14.1 Urutan teknis

1. **Konfirmasi target & backup.** Pastikan DB yang dimaksud (lokal `namlah`
   atau produksi) dan ambil dump DB + filestore. Tidak ada perubahan produksi
   yang dilakukan tanpa keputusan owner.
2. **Perbaiki pembuatan analytic di kode.** `namlah_accounting/models/res_partner.py`
   kini membuat analytic koloni dengan `company_id=False`. Partner yang
   company-specific tidak dijadikan `partner_id` analytic (constraint
   `check_company`), namanya tetap disimpan di `name` dan relasinya ada di rule.
   Versi modul naik ke `20.0.4.1.0`.
3. **Dry-run** `scripts/one-off/seed_analytic_f1.py --db <db> --dry-run`.
   Semua ORM write dijalankan lalu di-rollback, sehingga constraint Odoo tetap
   teruji tanpa menyimpan data.
4. **Uji idempotensi di DB salinan.** Jalankan `--apply --i-have-backup` dua
   kali pada dump/salinan; run kedua harus membuat 0 record baru.
5. **Apply di DB target** hanya setelah owner menyetujui target dan backup ada.
6. **Verifikasi** (read-only): jumlah plan/account/rule, `company_id IS NULL`,
   dan `_get_distribution()` menghasilkan satu kunci JSON berisi dua plan,
   mis. `{"1,446": 100}` = koloni + kategori.
7. **Lanjutan terpisah** (butuh keputusan owner): pembersihan 5 kategori
   bernama path, 130 produk di `Lainnya`, 3 produk tanpa kategori, 210
   submission tanpa kode koloni, serta pilihan analytic per SKU untuk 17,5 ribu
   produk. Skrip tidak menyentuh data ini.

### 14.2 Isi seed

| Bagian | Aksi |
|---|---|
| `koloni` | Samakan 6 analytic account existing ke `company_id=False` (aman hanya bila belum punya analytic line), buat rule partner → koloni 100% |
| `kategori` | Plan baru **`Produk`**, 1 analytic per kategori (`kategori_<id>`), 1 rule per kategori + fallback `produk_lainnya` |
| `mapping` | Isi akun pendapatan/beban 287 kategori memakai aturan keyword + pewarisan parent; default 4100/5100, `Lainnya` → 4190/5200. Opsi `--valuation` mengisi 1150 hanya untuk kategori barang |
| `--product-level` | Opt-in: analytic + rule per SKU (sequence 5, mengalahkan kategori). Berat → bukan default |

Rule memakai format native Odoo 20: satu kunci JSON berisi beberapa id plan,
mis. `{"<koloni_aa>,<kategori_aa>": 100}`. Tidak ada analytic line maupun jurnal
yang ditulis skrip; `x_namlah_role_code` di `account.move.line` tetap dipakai
Beranda seperti sebelumnya.

### 14.3 Cara pakai

```powershell
# Dry-run penuh (default, rollback)
python scripts\one-off\seed_analytic_f1.py --db namlah --dry-run

# Hanya mapping, dengan valuasi stok
python scripts\one-off\seed_analytic_f1.py --db namlah --dry-run --scope mapping --valuation

# Eksekusi (backup dulu!)
python scripts\one-off\seed_analytic_f1.py --db namlah --apply --i-have-backup
```

### 14.4 Hasil uji (22 Nov 2026)

- Dry-run DB `namlah`: 288 analytic dibuat, 6 di-shared, 294 rule, 278 mapping
  kategori ditulis — lalu **di-rollback**, DB utama tidak berubah.
- DB salinan `namlah_f1_seed_check`: run pertama commit, run kedua membuat
  **0 record baru**; akhir: 3 plan, 294 analytic, 294 rule, 0 analytic
  company-specific.
- Uji fungsional `_get_distribution()`: `{"1,446": 100}` — koloni dan kategori
  masuk dalam satu distribusi.
- Perbaikan `res_partner.py` diuji dengan partner company-specific: analytic
  baru tetap `company_id=False`, dan backfill mengubah analytic lama 1 → False.
