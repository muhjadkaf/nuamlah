# Konfirmasi Ulang Biaya Resmi BI (QRIS/MDR) & Status Penawaran Tertulis — 2026-11-27

> `[FAKTA]` Tindak lanjut dari `Docs/QRIS-COST-RESEARCH-2026-11-27.md` (dokumen lama **tidak diubah**).
> `[FAKTA]` Setiap klaim ditandai `[FAKTA]`, `[PERLU KONFIRMASI TERTULIS]`, atau `[TIDAK DITEMUKAN]`.
> `[FAKTA]` Harga yang dipublikasikan secara publik **bukan** penawaran tertulis/kontrak.

## 1. Ringkasan

1. `[FAKTA]` Angka lama untuk **tarif resmi BI tetap valid**: MDR berlaku efektif **1 Oktober 2026** (surat **28/159/DKom**, 17 Agustus 2026). UMI **0% s.d. Rp500.000** lalu **0,3%**; UKE/UME/UBE **0% s.d. Rp100.000** lalu **0,7%**; Pendidikan **0% s.d. Rp100.000** lalu **0,6%**; SPBU **0% s.d. Rp100.000** lalu **0,4%**; BLU/PSO/G2P/P2G/donasi sosial nirlaba **0%**. Satu catatan: halaman QRIS default BI masih memuat ringkasan lama tanpa jenjang 0% ≤Rp100.000 untuk kategori non-UMI, sehingga halaman itu tidak dipakai sebagai acuan tarif berlaku.
2. `[FAKTA]` BI menyatakan **tidak mengambil bagian dari MDR**; MDR ditanggung merchant dan dilarang dibebankan ke konsumen. `[TIDAK DITEMUKAN]` Biaya tambahan bernama **“FBI”** maupun biaya BI lain di luar pembagian MDR **tidak ditemukan** pada halaman BI yang dibaca — ini berarti “tidak ada bukti”, bukan jaminan bahwa kontrak penyedia tidak memuat biaya lain.
3. `[FAKTA]` Berhasil dibaca ulang: BCA, Mandiri (ID dan EN), iPaymu, Duitku, Midtrans, dan Xendit. `[TIDAK DITEMUKAN]` BRI dan BNI gagal dibaca pada sesi ini (redirect loop / halaman Incapsula), sehingga angka lama BRI/BNI **tidak dianggap terkonfirmasi ulang**.
4. `[FAKTA]` Xendit kini terbaca: baris QRIS Indonesia IDR **0,70%**, bercatatan *“Termasuk PPN, untuk transaksi di atas IDR 100,000”*, plus **Xendit Processing Fee IDR 4.000**. `[FAKTA]` Minimum bulanan **USD50 / Rp900.000** dan *Monthly Maintenance Fee* legacy **USD250 / Rp4.500.000** efektif **1 Oktober 2026**. `[PERLU KONFIRMASI TERTULIS]` Status legacy API, penerapan processing fee, dan minimum bulanan wajib dikonfirmasi dalam kontrak.
5. `[PERLU KONFIRMASI TERTULIS]` **Belum ada penawaran tertulis baru** dari BRI, BCA, Mandiri, BNI, iPaymu, Duitku, Midtrans, maupun Xendit; semua harga publik tetap bukan kontrak. `[FAKTA]` Rekomendasi Fase 1 (`/api/checkout`, `paymentMethod=qris` via Xendit) dan Fase 2 (UMI + acquirer bank langsung) **tidak direvisi** di dokumen ini; keduanya menunggu konfirmasi tertulis sebelum dipakai sebagai keputusan biaya final.

## 2. Tabel fakta hasil konfirmasi ulang

| No | Fakta | Sumber ringkas | Status |
| ---: | --- | --- | --- |
| 1 | MDR QRIS berlaku efektif **1 Oktober 2026**; surat BI **28/159/DKom** tanggal **17 Agustus 2026**. | Cerita BI MDR QRIS; Siaran Pers `sp_2815926.aspx` | `[FAKTA]` |
| 2 | **UMI**: **0%** sampai Rp500.000, **0,3%** di atasnya. | Cerita BI MDR QRIS | `[FAKTA]` |
| 3 | **UKE/UME/UBE**: 0% sampai Rp100.000 lalu **0,7%**; **Pendidikan**: 0% sampai Rp100.000 lalu **0,6%**; **SPBU**: 0% sampai Rp100.000 lalu **0,4%**. | Cerita BI MDR QRIS | `[FAKTA]` |
| 4 | **BLU / PSO / G2P / P2G / donasi sosial nirlaba**: **0%** tanpa batas nominal. | Cerita BI MDR QRIS | `[FAKTA]` |
| 5 | MDR ditanggung **merchant**, **dilarang** dibebankan ke konsumen; **BI tidak mengambil bagian** dari MDR. | Cerita BI MDR QRIS; Siaran Pers | `[FAKTA]` |
| 6 | FAQ BI menyatakan tidak ada biaya tambahan yang dibebankan ke konsumen. | Halaman QRIS default BI | `[FAKTA]` |
| 7 | Halaman QRIS default BI masih memuat ringkasan lama **0,7% / 0,6% / 0,4% / 0%** tanpa jenjang 0% ≤Rp100.000 untuk UKE/Pendidikan/SPBU; ini adalah diskrepansi tampilan, bukan perubahan tarif. | `.../ritel/kanal-layanan/qris/default.aspx` | `[FAKTA]` |
| 8 | Istilah **“FBI”** sebagai komponen biaya QRIS/MDR dan biaya BI tambahan di luar MDR **tidak ditemukan** pada sumber BI yang dibaca. Pencarian web juga tidak menghasilkan sumber resmi yang relevan. | Halaman BI; pencarian web | `[TIDAK DITEMUKAN]` |
| 9 | Nomor **PADG/KEP-DDR** spesifik untuk kebijakan MDR 1 Oktober 2026 **tidak ditemukan** pada teks halaman BI yang dibaca; nomor tidak dibuat. | Halaman BI | `[TIDAK DITEMUKAN]` |
| 10 | BCA menampilkan tabel MDR baru dengan keterangan **“Perubahan terakhir: 01-10-2026”**; limit **Rp10.000.000 per transaksi**; surcharge ke pembeli dilarang. | `bca.co.id/id/qrisbisnis` | `[FAKTA]` |
| 11 | BCA menyediakan API QRIS MPM: **Generate QR, Inquiry, Notification, Refund**. | `developer.bca.co.id/id/Informasi-Produk-API` | `[FAKTA]` |
| 12 | Angka **Rp300/hit + Rp500.000/bulan** di halaman developer BCA adalah **simulasi**; teksnya eksplisit “tidak merujuk pada biaya API yang akan dikenakan”. | `developer.bca.co.id/id/Informasi-Produk-API` | `[FAKTA]` |
| 13 | Mandiri ID dan EN menampilkan **tabel MDR baru yang sama**; FAQ masih memuat surat lama **25/316/DKSP/Srt/B** tanggal **26 Juni 2023** (diskrepansi konten). | `bankmandiri.co.id/qris`, `bankmandiri.co.id/en/qris` | `[FAKTA]` |
| 14 | API QRIS Mandiri tersedia untuk **Web/Apps/POS**; settlement dan laporan **H+1 kalender**, notifikasi **near-realtime**. | `bankmandiri.co.id/qris`, `bankmandiri.co.id/en/qris` | `[FAKTA]` |
| 15 | iPaymu: **tanpa biaya aktivasi/bulanan**; QRIS **H+2 0,5% ≤Rp100.000** dan **0,7% >Rp100.000**; **H+0 tambah 1,8%**; QRIS statis offline **0%–0,3%**. | `ipaymu.com/harga/` | `[FAKTA]` |
| 16 | iPaymu: tarik dana **BI-Fast Rp3.000**, **online transfer Rp7.500**. | `ipaymu.com/harga/` | `[FAKTA]` |
| 17 | Duitku: QRIS **0,7% per transaksi**; FAQ menyatakan **semua harga termasuk PPN**. | `duitku.com/harga/` | `[FAKTA]` |
| 18 | Duitku: penarikan **real time/<1 jam** pada jam kerja, atau **real time 24/7** via *instant withdraw*; **refund tidak disediakan**. | `duitku.com/harga/` | `[FAKTA]` |
| 19 | Midtrans: QRIS **0,7%**; Core API **gratis**; payout bank **Rp5.000**. | `midtrans.com/pricing` | `[FAKTA]` |
| 20 | Midtrans masih konflik PPN: header EN menyatakan QRIS **termasuk VAT**, narasi ID menyatakan **“Semua biaya belum termasuk PPN”**. | `midtrans.com/pricing` | `[FAKTA]` |
| 21 | Xendit: baris **QRIS QR Code** Indonesia IDR **0,70%**, catatan **“Termasuk PPN, untuk transaksi di atas IDR 100,000”**, plus **Xendit Processing Fee IDR 4.000**. | `xendit.co/id/biaya/` | `[FAKTA]` |
| 22 | Xendit QRIS: nominal **min 1 / maks 10.000.000**, settlement **T+1 business days**, **refund didukung**. | `docs.xendit.co/docs/qris.md` | `[FAKTA]` |
| 23 | Xendit: **Monthly Minimum Fee USD50 / Rp900.000**; **Monthly Maintenance Fee legacy API USD250 / Rp4.500.000** efektif **1 Oktober 2026**; processing fee LPM hanya pada transaksi sukses. | `docs/transaction-fees.md`; `help/.../Xendit-Pricing-Policy` | `[FAKTA]` |
| 24 | Xendit PPN Indonesia: tarif **12%** dengan dasar **11/12** ⇒ efektif **11%**; dokumen umum menyatakan biaya umumnya *VAT-exclusive*, tetapi baris QRIS di halaman biaya menyebut **“Termasuk PPN”**. | `docs/value-added-tax-vat.md`; `xendit.co/id/biaya/` | `[FAKTA]` |
| 25 | BRI: `bri.co.id/in/qris` dan `www.bri.co.id/in/qris` mengalami **redirect loop** (`curl: (47) Maximum (50) redirects followed`). | URL BRI | `[TIDAK DITEMUKAN]` |
| 26 | BRI developer dan BNI QRIS mengembalikan halaman **Incapsula/iframe** pendek; konten tarif tidak bisa dibaca pada sesi ini. | `developers.bri.co.id/id/product/qris`; `bni.co.id/id-id/e-banking/qris` | `[TIDAK DITEMUKAN]` |

## 3. Yang masih perlu konfirmasi tertulis

| Penyedia | Yang sudah terbaca (publik) | Yang wajib dikonfirmasi tertulis | Status |
| --- | --- | --- | --- |
| **BRI** | Angka lama UMI 0% ≤Rp500.000 / 0,3%, UKE 0% ≤Rp100.000 / 0,7%; API QRIS MPM dinamis. | Tarif MDR berlaku 1 Okt 2026, biaya setup/API/settlement, limit, dan PKS. Halaman gagal dibaca saat konfirmasi ulang. | `[PERLU KONFIRMASI TERTULIS]` |
| **BCA** | Tabel MDR baru per 01-10-2026; limit Rp10 juta; API Generate/Inquiry/Notification/Refund. | Biaya API aktual (simulasi Rp300/hit + Rp500.000/bulan **bukan** penawaran), settlement, minimum, dan kontrak merchant. | `[PERLU KONFIRMASI TERTULIS]` |
| **Mandiri** | Tabel MDR baru di ID/EN; API Web/Apps/POS; settlement H+1. | FAQ masih memuat surat 2023 — konfirmasi tarif berlaku, biaya API/settlement, endpoint produksi ke RM. | `[PERLU KONFIRMASI TERTULIS]` |
| **BNI** | Halaman tidak terbaca; dokumen lama menyebut MDR tidak dipublikasikan. | Tarif MDR, availability API QRIS dinamis, biaya onboarding/settlement. | `[PERLU KONFIRMASI TERTULIS]` |
| **iPaymu** | 0,5% ≤Rp100.000 / 0,7% >nya (H+2), +1,8% H+0, tanpa aktivasi/bulanan, tarik Rp3.000/Rp7.500. | Kontrak harga produksi, IP statis/domain terdaftar, batas nominal, dan perlakuan PPN. | `[PERLU KONFIRMASI TERTULIS]` |
| **Duitku** | 0,7%, PPN termasuk, penarikan instan, refund tidak tersedia. | Biaya setup/bulanan, biaya *instant withdraw*, dan kontrak merchant. | `[PERLU KONFIRMASI TERTULIS]` |
| **Midtrans** | 0,7%, Core API gratis, payout Rp5.000. | Konflik pernyataan PPN harus diputus tertulis; tarif final dan kontrak produksi. | `[PERLU KONFIRMASI TERTULIS]` |
| **Xendit** | QRIS 0,70% + processing fee IDR 4.000; minimum USD50/Rp900.000; maintenance legacy USD250/Rp4.500.000; T+1; refund didukung. | Status legacy API yang dipakai `/api/checkout`, penerapan fee/minimum, dan penawaran tertulis untuk volume NAMLAH. | `[PERLU KONFIRMASI TERTULIS]` |
| **Penyedia lain di dokumen lama** (BSI, InterActive, Bank Sampoerna, TriPay, DOKU) | `[TIDAK DITEMUKAN]` tidak diperiksa ulang pada sesi ini; status lama tetap tercatat di dokumen lama. | Semua angka/ketersediaan harus dikonfirmasi tertulis bila dipertimbangkan. | `[PERLU KONFIRMASI TERTULIS]` |

## 4. Daftar URL & tanggal akses

| URL | Kegunaan | Hasil | Tanggal akses |
| --- | --- | --- | --- |
| `https://www.bi.go.id/id/publikasi/ruang-media/cerita-bi/Pages/mdr-qris.aspx` | Tarif MDR & kategori merchant | `[FAKTA]` terbaca | 2026-11-27 |
| `https://www.bi.go.id/id/publikasi/ruang-media/news-release/Pages/sp_2815926.aspx` | Siaran Pers 28/159/DKom | `[FAKTA]` terbaca | 2026-11-27 |
| `https://www.bi.go.id/id/fungsi-utama/sistem-pembayaran/ritel/kanal-layanan/qris/default.aspx` | Ringkasan QRIS & FAQ konsumen | `[FAKTA]` terbaca (memuat ringkasan lama) | 2026-11-27 |
| `https://www.bca.co.id/id/qrisbisnis` | Tarif MDR BCA, limit, larangan surcharge | `[FAKTA]` terbaca | 2026-11-27 |
| `https://developer.bca.co.id/id/Informasi-Produk-API` | API QRIS & catatan simulasi biaya | `[FAKTA]` terbaca | 2026-11-27 |
| `https://bankmandiri.co.id/qris` | Tarif & API Mandiri (ID) | `[FAKTA]` terbaca | 2026-11-27 |
| `https://bankmandiri.co.id/en/qris` | Tarif & API Mandiri (EN) | `[FAKTA]` terbaca | 2026-11-27 |
| `https://ipaymu.com/harga/` | Tarif QRIS & penarikan iPaymu | `[FAKTA]` terbaca | 2026-11-27 |
| `https://www.duitku.com/harga/` | Tarif QRIS, PPN, penarikan, refund Duitku | `[FAKTA]` terbaca | 2026-11-27 |
| `https://midtrans.com/pricing` | Tarif QRIS, PPN, payout Midtrans | `[FAKTA]` terbaca | 2026-11-27 |
| `https://www.xendit.co/id/biaya/` | Baris biaya QRIS & processing fee | `[FAKTA]` terbaca | 2026-11-27 |
| `https://docs.xendit.co/docs/qris.md` | Min/maks, settlement, refund QRIS | `[FAKTA]` terbaca | 2026-11-27 |
| `https://docs.xendit.co/docs/transaction-fees.md` | Minimum & maintenance fee | `[FAKTA]` terbaca | 2026-11-27 |
| `https://docs.xendit.co/docs/value-added-tax-vat.md` | Perlakuan PPN Indonesia | `[FAKTA]` terbaca | 2026-11-27 |
| `https://help.xendit.co/hc/en-us/articles/59516240127129-Xendit-Pricing-Policy` | Kebijakan harga & fee legacy | `[FAKTA]` terbaca | 2026-11-27 |
| `https://bri.co.id/in/qris` | Halaman QRIS BRI | `[TIDAK DITEMUKAN]` redirect loop (50 redirect) | 2026-11-27 |
| `https://www.bri.co.id/in/qris` | Halaman QRIS BRI (www) | `[TIDAK DITEMUKAN]` redirect loop (50 redirect) | 2026-11-27 |
| `https://developers.bri.co.id/id/product/qris` | Dokumentasi API BRI | `[TIDAK DITEMUKAN]` halaman Incapsula/iframe | 2026-11-27 |
| `https://www.bni.co.id/id-id/e-banking/qris` | Halaman QRIS BNI | `[TIDAK DITEMUKAN]` halaman Incapsula/iframe | 2026-11-27 |

## 5. Catatan metodologi

- `[FAKTA]` Konfirmasi dilakukan dengan mengakses langsung URL di atas pada **2026-11-27**. Konten yang berhasil dibaca dicatat sebagai `[FAKTA]`; konten yang gagal (403/redirect loop/Incapsula) dicatat sebagai `[TIDAK DITEMUKAN]`, bukan dianggap tidak ada produknya.
- `[FAKTA]` Angka yang tampil di halaman publik dicatat sebagai **fakta tampilan**, bukan penawaran; status komersialnya diberi `[PERLU KONFIRMASI TERTULIS]` sampai ada email/kontrak resmi.
- `[TIDAK DITEMUKAN]` Pencarian istilah **“FBI”** dalam konteks biaya QRIS/MDR tidak menemukan sumber resmi; `websearch` mengembalikan tanpa hasil, dan hasil Bing hanya menampilkan SITB yang tidak relevan.
- `[TIDAK DITEMUKAN]` Nomor PADG/KEP-DDR untuk kebijakan 1 Oktober 2026 tidak ditemukan pada halaman BI yang dibaca; nomor tidak direkayasa.
- `[FAKTA]` Tidak ada kredensial, token, kunci API, password, atau akun uji yang ditulis dalam dokumen ini. Kode, file Pustaka/ebook, dan dokumen lama tidak diubah oleh sesi ini.
- `[FAKTA]` `Docs/QRIS-COST-RESEARCH-2026-11-27.md` tetap tidak berubah; dokumen ini adalah satu-satunya file yang dibuat oleh sesi ini. Tidak ada `git commit` atau `git push` yang dilakukan.
