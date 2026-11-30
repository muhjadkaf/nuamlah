# Audit & Perbaikan Produk (Katalog LokalMart) + Tata Kelola sebagai Namlah

> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


Tanggal: 2026-11-16 · Basis: DB `namlah` (pilot, 17.531 template / 17.523 submission) ·
DB kembar `namlah_stage` · DB baru `namlah_v2` (reset 16 Nov 2026, 1 template, katalog kosong).
Sumber kebenaran dulu: `Spesifikasi-Namlah-Yayasan.md`; status fitur app: `FULL-FEATURE-PLAN-2026-11-16.md`.

> Ringkas: **1 perbaikan aman sudah diterapkan** (160 nama produk dengan spasi ganda,
> tabel `product_template` + `x_namlah_product_submission`, DB `namlah` & `namlah_stage`,
> backup sebelum & sesudah, lihat §6). Sisanya **butuh keputusan owner atau sumber data
> tambahan** — tidak diubah hari ini (§3–§5). Audit ini read-only di luar 160 baris itu.

## 1. Yang sudah diperbaiki (16 Nov 2026)

| Perbaikan | DB | Jumlah | Cara |
|---|---|---|---|
| Nama produk dengan spasi ganda (artefak impor Mitramart, mis. `BMW Baskom 18cm  WS03-18 @12/240bh`) | `namlah`, `namlah_stage` | 160 template + 160 submission | `UPDATE … regexp_replace(…, ' +', ' ', 'g')` dalam 1 transaksi (`--single-transaction`) |

Backup sebelum perbaikan: `<backup_dir>/backup-pre-produkfix-20261116-061545.dump`
(dan `…-stage-…dump` untuk stage). Dump penuh 13,7 MB **tidak** memuat gambar — gambar ada di
filestore Odoo; backup filestore per CODING-GUIDE bila perlu migrasi.

Tidak ada baris lain yang diubah. Sisa temuan di bawah **belum** diperbaiki.

## 2. Potret katalog saat ini (DB `namlah`, 16 Nov 2026)

| Metrik | Nilai |
|---|---|
| Template produk / varian | 17.531 / 17.531 (tanpa varian) |
| `type=consu` (termasuk 6 produk kurir/jasa-nya `service` = 7) | 17.524 `consu`, 7 `service` |
| `is_storable=true` | **1** (stok belum aktif) |
| Company pemilik template | NULL semua (katalog master bersama — benar) |
| Submission `x_namlah_product_submission` | 17.523, semua `x_status=published`, `x_sell_on_lokalmart=true`, `x_kind=koloni`, **milik satu koloni: `mega_lokalkaryabakti`** |
| Barcode terisi | 6.505 (≈37 %) |
| — di antaranya valid sebagai EAN-13 / EAN-8 / UPC-A | 235 / 647 / 15 |
| — **tidak valid sebagai EAN** (kebanyakan kode PLU internal Alfagift, awalan 1/2, 8 digit) | **≈5.608** (5.594 EAN-8 + 14 EAN-13) |
| Tanpa barcode sama sekali | 11.026 (≈63 %) |
| Gambar `image_1920` tersedia | 14.186 produk; **tanpa gambar: 3.345** (3.338 `consu` + 7 service); dari itu **3.337 produk `published`** (muncul di katalog tanpa foto) |
| — sumber produk tanpa gambar | Amigoo Jember **3.097** (tidak ada URL gambar di sumber), Mitramart ≈**210** (path relatif `PRODUK/*.jpg`, folder-nya tidak ada di mesin ini), klikindomaret 1 |
| — 12 gagal saat backfill | 4 Alfagift HTTP-404 · 2 Klik CDN HTTP-403 · 6 Campina `XML-RPC fault` (lihat `backfill_failed.json`) |
| Kategori | 272 kategori, 17 root, kedalaman maks 3 — struktur rapi |
| Nama unik, SKU unik | Ya — 0 duplikat `default_code`, 0 SKU ganda, 0 orphan submission↔product |
| Grup nama kembar lintas sumber | **30 kelompok** (±60 produk; mis. `Akurat Strip Uji Kehamilan` Alfagift vs Klik) |
| UoM | **Semua 17.531 produk = `Unit`** — termasuk ±185 produk segar bersatuan `kg`/`0,25 kg`/`ikat`/`sisir`/`gram` dari Mitramart |
| Harga | min Rp500, maks wajar, 0 negatif; 2 × Rp0 (`Jasa Titip` — kemungkinan disengaja, perlu konfirmasi; `Standard delivery` bawaan) |
| Mismatch harga template vs submission | 1 (SKU Amigoo `003046`: sumber 13.466,25 → DB 13.466,00; presisi desimal IDR = 0, **wajar**) |
| Nama dengan penanda `#` (notasi Mitramart, arti tidak terdokumentasi) | 779 |
| Prefix pemasok di nama (`858*`, `AQ*`, `BMW `, `JP*`, `MITRA-`, dst.) | ratusan (Mitramart + Amigoo) |
| `x_notes` berisi snapshot scrape (`stok=`, `diskon=`) | ada — data stok/kondisi **basi** (tanggal scrape), jangan ditampilkan ke pembeli |
| `company_id` pricelist | 21 pricelist siang/malam (seed `lokalmart_company`) masih **0 item** → harga siang = `list_price` |

**Baca singkat:** katalog besar, bersih secara struktur (kategori, SKU, relasi rapi),
tapi **kotor di data barcode, gambar, UoM segar, dan penanda internal Mitramart**, dan
**belum siap jadi katalog hidup**: belum ada stok, harga siang/malam belum aktif, dan
seluruhnya tercatat sebagai submission koloni mega (`mega_lokalkaryabakti`) — belum ada
tata laksana "siapa boleh jual apa, di koloni mana".

## 3. Masalah & usulan perbaikan (urut prioritas)

### P0 — putuskan sebelum katalog dipakai/ditayangkan ulang

1. **Nasib katalog vs `namlah_v2` (keputusan owner).** Reset 16 Nov membuat `namlah_v2`
   kosong (1 template); `namlah`/`namlah_stage` masih 17.5 ribu. Jangan mengisi `namlah_v2`
   dengan ketik manual — mustahil. Opsi: **(a)** impor ulang tervalidasi dari
   `import_normalized.json` (skrip `import_lokalmart.cjs` + validator baru, lihat §4.2);
   **(b)** bersihkan & restore tabel katalog `namlah` → `namlah_v2` via dump
   (cara cepat, tapi ikut serta data basi — perlu bersih-bersih dulu); **(c)** tunda reset,
   perbaiki in-place di `namlah` (backup sudah ada).
   *Rekomendasi: (a) bila reset memang diputuskan, (b) bila deadline dekat — (b) paling sedikit kerja, (a) paling bersih.*

2. **Gambar 3.337 produk terbit yang tanpa foto.** Tiga sumber, tiga solusi berbeda:
   - *Amigoo (3.097)*: minta file gambar asli dari supplier (Amigoo Jember) — satu-satunya
     sumber sah; fallback: placeholder standar LokalMart (logo + nama produk, ditandai
     "gambar ilustrasi"), **bukan** foto brand orang lain yang diunduh dari internet.
   - *Mitramart (±210)*: minta folder `PRODUK/` asli dari MitraMart Jember; nama file sudah
     tercatat di kolom `x_notes`/image path (`PRODUK/Air Kelapa-1.jpg`, dst.).
   - *Backfill gagal 12*: 4 Alfagift 404 → cari URL pengganti dari supplier; 2 Klik 403 →
     CDN menolak hotlink, ganti sumber gambar atau kosongkan gambar; 6 Campina XML-RPC →
     retry via `backfill_images.cjs` dengan gambar yang sudah di-downscale (< 5 MB) atau via
     `ir_attachment` langsung (ORM), bukan base64 besar lewat RPC.

3. **Kebijakan barcode (keputusan owner + modul `namlah_catalog`).** Field `barcode`
   terisi ≈5.608 kode internal yang bukan EAN — scanner kasir akan membaca mereka sebagai
   digit biasa (tidak cocok dengan EAN apa pun; tidak berbahaya tapi menyesatkan).
   Usul: barcode hanya untuk **EAN/UPC valid** (checksum lolos, 235+647+15 = 897 saat ini);
   kode internal/PLU dipindah ke field baru `x_namlah_plu` (char, indexed) — dipakai kasir
   untuk pencarian internal, tidak diekspor ke struk/etiket seolah-olah EAN.
   Migrasi: 1 field baru + 1 migration ORM di `namlah_catalog` + update `namlah_api`
   (search barcode → OR `x_namlah_plu`). *Jangan* clear massal tanpa field pengganti —
   data supplier hilang.

### P1 — lakukan minggu ini/2 minggu

4. **UoM segar Mitramart (±185 produk)** masih `Unit`. Usul mapping minimal (kolom
   `x_namlah_raw_uom` → `uom_id`): `KG`/`kg`/`0,5 kg`/… → `kg` (harga per kg — **keputusan
   harga: per kg atau per pack?** Mitramart menjual "Apel Rb 0,5 kg" Rp18.000 — kemungkinan
   per pack 0,5 kg, bukan per kg); `ikat`/`IKAT`, `sisir`, `besek`, `ekor` → UoM `unit`
   kategori `Units` (rename jadi `Ikat`/`Sisir` bila ingin laporan stok per ikat);
   `Gram`/`0,001 kg` → `kg`; sisanya tetap `Unit`. Cek ulang dampak ke pricelist & POS.
   *Jangan* mengubah UoM sebelum keputusan harga — UoM menentukan cara stok dihitung.

5. **30 kelompok nama kembar lintas sumber** (Alfagift vs Klik untuk produk fisik yang
   sama, mis. `Campina Concerto Es Krim Choco Passion 110 ml` ×2 dengan SKU berbeda).
   Usul: merge hanya bila **barcode sama** atau supplier menyatakan identik — jika tidak,
   pertahankan 2 baris (harga/stok bisa beda) tapi beri `x_namlah_notes` "kembar dari
   <sumber>" + sembunyikan salah satu dari katalog (`sale_ok=false`). Report daftar 30
   kelompok tersedia dari audit ini; jangan auto-merge.

6. **Kurasi terbit memang hidup?** Semua 17.523 submission milik `mega_lokalkaryabakti`,
   status `published`, terbit tanpa melalui antrean Ratu (import langsung). Itu sah untuk
   *master import*, tetapi ke depan: produk baru dari UMKM harus lewat
   `Kurasi Katalog — <koloni>` → Ratu terbit — jangan lagi bilang "terbit" untuk hasil scrape.
   Tambahkan `x_kind='koloni_umkm'` vs `'mega_master'` agar SLA & laporan beda.

7. **`is_storable=true` (17.5 ribu produk)** — backfill `scripts/one-off/backfill_products_storable.py`
   masih menunggu persetujuan owner. Tanpa ini stok tidak terlacak & POS/checkout bisa jual
   barang kosong. Jalankan dry-run dulu, lalu `NAMLAH_APPLY=1` saat traffic rendah, **setelah**
   item 1 (nasib katalog) diputuskan — sia-sia menandai stok untuk DB yang akan direset.

### P2 — kebersihan berkelanjutan

8. **Harga siang/malam**: formula final belum diputuskan (lihat `Perencanaan-Lokalmart.md §10`
   — krisis markup 0 % vs +48 %). Pricelist siang masih kosong → "harga siang" belum ada
   efeknya. Butuh: batas % markup maksimum + keputusan label transparan (UU PK) + skema PPN.
   Jangan isi pricelist sebelum formula disetujui.

9. **Penanda internal Mitramart** di nama (`#` ×779; prefix `858*`, `BMW `, `AQ*`, `AL*`,
   `SW*`, `JP*`, `MITRA-`). Usul: dokumentasikan artinya (tanya Mitramart — kemungkinan
   penanda konsinyasi/non-stok), lalu bersihkan nama terbit (`x_name` customer-facing) dari
   prefix/`#`, simpan versi mentah di `x_notes`. Perlu write tervalidasi per prefix — bukan regex global tanpa daftar putih.

10. **Snapshot basi** di `x_notes` (`stok=2`, `diskon=0%`, tanggal scrape Nov 2026).
    Usul: jangan pernah ditampilkan ke pembeli; kosongkan saat re-import (validator menolak
    field berisi `stok=`/`diskon=`).

11. **Nama kembar case-only / spacing lain** — sudah bersih hari ini (§1). Cek berkala di CI.

## 4. Usulan tata kelola katalog "sebagai Namlah"

### 4.1 Posisi entitas (selaras Spesifikasi-Namlah-Yayasan, sumber kebenaran 15 Nov 2026)

- **LokalMart** (`mart.lokal.or.id`) = etalase pembeli; **Namlah** = superapp platform
  (koloni, kurasi, ops, kasir). Satu DB, satu katalog master.
- **Koloni = entitas** (bukan "company"; migrasi M0→M3 PT→Koperasi sesuai spec). Katalog
  master milik **Koloni Mega PT LKB** (`mega_lokalkaryabakti`) adalah *single source of
  truth* produk nasional. Koloni lain tidak menyalin produk — mereka **memilih dari mega**
  (konsep "Mega pick" di `DASHBOARD-RATU.md`) lalu mengaktifkan jual di LokalMart
  (`x_sell_on_lokalmart`) dan atur harga/stok milik koloni.
- UMKM/koloni sendiri submit produk → `x_namlah_product_submission` (`x_kind=koloni_umkm`)
  → antrean Ratu → `product.product` untuk koloni itu, dengan analytic koloni pada
  satu ledger (ADR-002 D1/§11.1 — **bukan** `company_id = koloni`).

### 4.2 Pipeline impor yang sehat (cegah masalah ini terulang)

```
scrape → normalize (ada: import_normalized.json) → VALIDATE → staging → Ratu → terbit
```
`validate_import` (skrip baru, pola repo `scripts/one-off/*.cjs`), gagal = ditolak:

- barcode: hanya EAN-8/13/UPC-A checksum valid, atau kosong; PLU internal wajib masuk `x_namlah_plu`, bukan `barcode`;
- nama: regex tanpa `\s{2,}`, tanpa `#` di nama terbit, tanpa prefix pemasok (daftar putih di SKU-map);
- harga: `list_price > 0` untuk `kind=mega_master`; nol hanya untuk jasa (dikonfirmasi owner);
- gambar: URL harus HTTP-200 + content-type image/* + < 5 MB — dicek **saat import**, bukan sesudah;
- kategori: `path` wajib ada & cocok di `product_category` (gagal = masuk karantina, bukan auto "Lainnya");
- dedupe: nama sama + barcode sama → skip & lapor;
- output: `import_report.json` + exit code != 0 bila ada pelanggaran (CI-able).

Arsip pola import lama (`import_lokalmart.cjs`, `retry_failed.cjs`, `backfill_images.cjs`)
menjadi **referensi saja** (sesuai aturan `scripts/one-off/README.md`).

### 4.3 Kebijakan data & operasional

- **SKU** (`default_code`) = identitas internal abadi (JANGAN diubah — dipakai Struk/POS/import).
  **Barcode** = hanya untuk item yang discan di kasir/gudang (lihat P0-3). **Nama terbit**
  rapi & customer-facing; **nama mentah pemasok** disimpan di `x_notes`/`x_namlah_raw_name`.
- **UoM**: satu sumber → mapping table (lampiran usulan §5) tersimpan di repo
  (`scripts/one-off/uom_map.json`), dipakai import berikutnya.
- **Gambar**: simpan di filestore (bukan URL hotlink supplier — link mati = katalog rusak).
  URL hotlink hanya untuk preview saat staging; saat terbit, wajib `ir_attachment`.
- **Harga**: list_price = acuan (malam). Siang = pricelist/formula sesudah formula final
  diputuskan owner; **jangan** edit list_price langsung untuk "naik harga sementara".
- **Kurasi & SLA**: Ratu terbit/tolak maks 2 hari kerja; reject wajib `x_rejection_reason`;
  audit bulanan: produk terbit tanpa gambar / tanpa harga / barcode invalid → dashboard Ratu.
- **Kualitas berkala**: lapisan monitoring di `DASHBOARD-RATU` — 4 angka wajib:
  `produk tanpa gambar`, `barcode invalid`, `harga stale > 30 hari`, `submission pending > 2 hari`.
- **Backup**: setiap operasi massal katalog → dump dulu + catat checksum (pola §6). Filestore
  dicadangkan bersama dump saat re-import skala besar.
- **Legal**: data Alfagift/Klik (nama, harga, gambar) = data pihak ketiga — pakai sebagai
  referensi kurasi/pencocokan, bukan klaim kepemilikan; gambar supplier wajib berizin
  (DPIA-ROPA §foto produk = merchant/filestore 2 thn tetap berlaku walau supplier sendiri).

### 4.4 Alur kerja sehari-hari (target, pasca perbaikan)

1. **Pelanggan (LokalMart)**: katalog → hanya produk `published` + `x_sell_on_lokalmart` milik
   koloni aktif + harga server-side (pricelist siang/malam koloni) → checkout → SO → struk + WA.
2. **UMKM koloni**: submit → pending → task kurasi → Ratu → terbit (owner koloni).
3. **Koloni mega (PT LKB)**: kurasi nasional — terbitkan master, semua koloni mewarisi.
4. **Kasir**: scan barcode (EAN) atau ketik nama/PLU → SO idempoten → struk.
5. **Ratu**: dashboard harian (antrean, terbit, tolak, jual-di-LM toggle per produk).

## 5. Lampiran — usulan mapping UoM mentah → UoM Odoo (Mitramart/amigoo)

| Raw (contoh) | Usul UoM | Catatan |
|---|---|---|
| `Unit`, `PCS`, `PCS (1 pcs)`, `PCK (1 pcs)`, `BTL (1 pcs)`, … | `Units` | kemasan = 1 pcs; biarkan |
| `KG`, `0,5 kg`, `0,25 kg`, `0,1 kg`, `0,05 kg`, `0,001 kg`, `0,015 kg`, `0,03 kg`, `0,3 kg`, `0.5 KG`, `½ KG`, `0,05 KG (kering)` | `kg` | **harga per kg?** keputusan owner |
| `1000 gr`, `Gram`, `pack 80 grm` | `kg` | konversi ke kg |
| `IKAT`, `ikat`, `1 ikat` | `Units` (nama "Ikat" bila perlu) | hitung per ikat |
| `SISIR` | `Units` (nama "Sisir") | buah/pisang per sisir |
| `BESEK`, `EKOR`, `TAS`, `BH`, `KTK`, `LBR`, `ROL`, `ROLL`, `METER`, `EXP`, `RCG`, `BTG` | `Units` | per buah/lembar/meter; cek satuan harga |
| `IKAT`/`KG (BASAH)` | `kg` | eksplisit per kg |
| `PACK`, `1 pack`, `pack`, `1 PACK`, `Pack` | `Units` | per pack |
| `WHL (1000 pcs)` | `Units` | per 1000 (konfirmasi) |
| aneh/typo (`0,05 jg`, `-,5 kg`) | karantina + tanya supplier | jangan ditebak |

Jangan terapkan mapping sebelum keputusan **harga per-kg vs per-pack** — salah UoM mengubah
cara stok terhitung di kasir.

## 6. Lampiran — bukti & artefak

- Backup sebelum fix: `<backup_dir>/backup-pre-produkfix-20261116-061545.dump`
  (`namlah`) dan `<backup_dir>/backup-pre-produkfix-stage-20261116-061959.dump` (`namlah_stage`).
- SQL verifikasi (jalankan pasca-fix): `select count(*) from product_template where name->>'en_US' ~ '  ';` → `0`.
- Angka audit: §2 — semua `select` read-only; dua `UPDATE` dijalankan dalam
  `--single-transaction` (aman/rollback-able).
- Temuan lain: `import_report.json` (14.033 dibuat, sisanya retry), `import_retry_report.json`
  (3.489), `backfill_report.json` (dirawat 14.186/14.198), `backfill_failed.json` (12),
  `import_normalized.json` (17.523 baris sumber, git-ignored).
- Inkonsistensi remah: SKU `003046` harga 13.466,25 → 13.466,00 (presisi IDR, **biarkan**).

## 7. Keputusan yang dibutuhkan owner (berurutan)

1. Nasib katalog: perbaiki in-place di `namlah`, atau impor ulang bersih ke `namlah_v2`? (P0-1)
2. Sumber gambar Amigoo & `PRODUK/` Mitramart — siapa yang menghubungi supplier? (P0-2)
3. Setuju field baru `x_namlah_plu` + barcode hanya EAN valid? (P0-3)
4. Harga segar: per kg atau per pack? (P1-4)
5. Formula harga siang final + batas % & label transparansi + PPN (P2-8)
6. Aktivasi `is_storable` — bila & kapan (P1-7)
7. Merge 30 kelompok nama kembar — daftar & keputusan per kasus (P1-5)
8. Arti penanda `#` & prefix pemasok di nama Mitramart (P2-9)
9. Apakah `namlah_stage` jadi environment rehearsal resmi untuk bulk-fix berikutnya?

Setelah (1)–(3) diputuskan, perbaikan sisanya bisa dieksekusi 1–2 sesi kerja dengan
dry-run + backup tiap langkah, pola §6.
