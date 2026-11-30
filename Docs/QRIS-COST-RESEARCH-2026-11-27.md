# Riset Biaya & Jalur Integrasi QRIS — Sarang Semut / NUAMLAH

> Tanggal riset: 2026-11-27. Sumber: halaman resmi Bank Indonesia, bank/acquirer, dan payment gateway yang berhasil diakses langsung.
> Seluruh angka bersifat **fakta bersumber** bila ditandai `[FAKTA]`; analisis/rekomendasi ditandai `[REKOMENDASI]`.
> Tarif penyedia bersifat kontraktual — **wajib dikonfirmasi tertulis** sebelum dipakai untuk pricing produksi.
> Tidak ada kredensial, token, atau kunci API yang disimpan di dokumen ini.

## 1. Ringkasan eksekutif

- `[FAKTA]` Mulai **1 Oktober 2026**, MDR QRIS untuk transaksi kecil adalah **0%**:
  - **UMI** (usaha mikro/individual): **0% sampai Rp500.000**, 0,3% di atasnya.
  - **UKE/UME/UBE**, Pendidikan, SPBU: **0% sampai Rp100.000**, berturut-turut 0,7% / 0,6% / 0,4% di atasnya.
  - BLU/PSO/G2P/P2G/donasi nirlaba: **0%** tanpa batas.
- `[FAKTA]` MDR ditanggung **merchant**, dilarang dibebankan ke pembeli, dan **BI tidak mengambil bagian** dari MDR.
- `[FAKTA]` Untuk transaksi tipikal kasir Sarang Semut **Rp25.000**, MDR = **Rp0** (baik UMI maupun UKE/UME/UBE).
- `[FAKTA]` Biaya yang masih muncul bukan MDR, melainkan **biaya gateway/acquirer dan settlement**.
- `[REKOMENDASI]` Biaya terendah diraih dengan **klasifikasi merchant UMI + acquirer bank langsung** (kandidat utama **BRI** karena API QRIS dinamisnya paling terdokumentasi). Untuk rilis cepat, jalur yang sudah ada (`/api/checkout` + Xendit) bisa dipakai sementara, lalu dievaluasi saat volume naik.
- `[REKOMENDASI]` Method klien `/api/qris/create-invoice` dan `/api/qris/check-status` saat ini **tidak punya route backend** — jangan dibiarkan tampak aktif. Arahkan ke `/api/checkout` atau hapus di fase 1.

## 2. Tarif resmi Bank Indonesia `[FAKTA]`

Sumber: [Cerita BI — MDR QRIS](https://www.bi.go.id/id/publikasi/ruang-media/cerita-bi/Pages/mdr-qris.aspx), [Siaran Pers 28/159/DKom](https://www.bi.go.id/id/publikasi/ruang-media/news-release/Pages/sp_2815926.aspx), [Kanal Layanan QRIS](https://www.bi.go.id/id/fungsi-utama/sistem-pembayaran/ritel/kanal-layanan/qris/default.aspx). Diakses 2026-11-27.

| Kategori merchant | ≤ batas | > batas |
| --- | ---: | ---: |
| UMI | **0%** s.d. Rp500.000 | 0,3% |
| UKE / UME / UBE | **0%** s.d. Rp100.000 | 0,7% |
| Pendidikan | **0%** s.d. Rp100.000 | 0,6% |
| SPBU | **0%** s.d. Rp100.000 | 0,4% |
| BLU / PSO / G2P / P2G / donasi nirlaba | **0%** | **0%** |

Catatan:
- Nomor PBI/KEP-DDR spesifik untuk kebijakan ini **tidak ditemukan** pada teks halaman yang terbaca; tidak diarang-ang.
- Halaman QRIS default BI masih memuat ringkasan lama "0,7%" tanpa jenjang Rp100.000, sehingga tidak dipakai sebagai acuan tarif berlaku.
- BI mengingatkan bukti transfer/gambar bisa dipalsukan: andalkan **notifikasi masuk ke akun merchant** + cek mutasi, dan **tunggu notifikasi sebelum menyerahkan barang** ([cara memastikan pembayaran QRIS masuk](https://www.bi.go.id/id/publikasi/ruang-media/cerita-bi/Pages/cara-memastikan-pembayaran-qris-benar-benar-masuk.aspx)).

## 3. Bank / acquirer langsung `[FAKTA]`

| Bank / acquirer | MDR & biaya | API QRIS dinamis | Catatan |
| --- | --- | --- | --- |
| **BRI** | UMI 0% ≤Rp500.000, 0,3% >nya; UKE 0% ≤Rp100.000, 0,7% >nya. Biaya setup/bulanan/API **tidak dipublikasikan** | **Tersedia**: QRIS MPM Dinamis berbasis SNAP, create QR + status, sandbox, Partner ID/MID/TID | Limit Rp10 juta/transaksi, Rp20 juta/hari. Butuh RM, legalitas usaha, NPWP, PIC, PKS. [QRIS BRI](https://bri.co.id/in/qris), [developer BRI](https://developers.bri.co.id/id/product/qris) |
| **Mandiri** | Sama seperti BRI di halaman EN; halaman ID masih menampilkan tarif lama (diskrepansi) | QRIS API untuk Web/Apps/POS; report H+1 | DevSite sedang maintenance; onboarding disebut "beberapa hari". Verifikasi tarif & endpoint ke RM. [Mandiri QRIS](https://bankmandiri.co.id/qris) |
| **BCA** | Sama seperti BRI; limit Rp10 juta/transaksi. Biaya API per-hit + minimum disebut, **nominal tidak dipublikasikan** | Tersedia: Generate QR, Inquiry, Notification, Refund (SNAP, sandbox) | Tunda integrasi API sampai biaya tertulis. [BCA QRIS Bisnis](https://www.bca.co.id/id/qrisbisnis), [developer BCA](https://developer.bca.co.id/id/Fitur-API) |
| **BNI** | MDR **tidak ditemukan** di halaman QRIS; EDC menyebut "gratis admin" untuk pengajuan awal EDC (bukan eksplisit QRIS) | QRIS dinamis via EDC dan "BNI API QRIS"; dokumentasi publik tidak ditemukan | Cocok bila sudah punya rekening BNI. [BNI QRIS](https://www.bni.co.id/id-id/e-banking/qris) |
| **BSI** | PDF tarif masih lama (UMI 0,3%, UKE 0,7%); **belum memuat jenjang 0% ≤Rp100.000** | QRIS dinamis di **BSI Merchant App**; API publik untuk merchant **tidak ditemukan** | Registrasi online tersedia; wajib konfirmasi tarif 1 Okt 2026. [BSI QRIS](https://www.bankbsi.co.id/produk&layanan/tipe/digital-banking/parent/produk/bsi-qris) |
| **InterActive** | Tarif **tidak dipublikasikan** | **Create Invoice + webhook/status**; mID/NMID ±2 hari kerja | Cocok sebagai alternatif; konfirmasi komersial. [API doc](https://qris.id/api-doc) |
| **Bank Sampoerna** | Merchant direct disebut "gratis"; fee aggregator **tidak dipublikasikan** | SNAP generate/status/refund | Konfirmasi via email. [API Merchant QRIS](https://www.banksampoerna.com/article/API-Merchant-QRIS) |
| **Jago / SeaBank / Saqu** | Tidak ditemukan | Hanya QRIS untuk **scan/bayar**; produk acquirer/API tidak ditemukan | **Tidak direkomendasikan sebagai acquirer**. |

Sumber yang gagal/perlu dicatat: `developer.bri.co.id` akses langsung error (dokumen ditemukan lewat domain sama), `developer.bankmandiri.co.id/qris` sedang maintenance, beberapa URL QRIS bank 404.

## 4. Payment gateway `[FAKTA]`

| Penyedia | Tarif QRIS | Setup / bulanan | API dinamis | Catatan |
| --- | --- | --- | --- | --- |
| **iPaymu** | **H+2: 0,5% ≤Rp100.000, 0,7% >nya**. H+0: tarif + 1,8%. QRIS statis offline 0–0,3% | **Tanpa biaya aktivasi/bulanan**; tarik H+0 BI-Fast Rp3.000 / online Rp7.500; min Rp100.000, maks Rp2,5 juta | `POST /api/v2/payment/direct`, `paymentMethod="qris"`, `paymentChannel="mpm"`, `notifyUrl` wajib; production butuh IP statis & domain terdaftar | Paling murah secara eksplisit, tapi dana cair H+2. [harga](https://ipaymu.com/harga/), [docs](https://docs.ipaymu.com/) |
| **Duitku** | **0,7%**, PPN **sudah termasuk** | Biaya setup/bulanan tidak ditemukan; penarikan instan tersedia (biaya perlu konfirmasi) | V2 inquiry (`paymentMethod` QRIS: `SP`/`NQ`/`SQ`), `transactionStatus`, callback; POP `createInvoice` | Perkiraan biaya paling pasti untuk margin. [harga](https://www.duitku.com/harga/), [docs](https://docs.duitku.com/api/id/) |
| **Midtrans** | **0,7%**; tarif gaming/digital bisa beda. **Konflik pernyataan PPN** di halaman resmi (header EN: QRIS termasuk PPN; narasi ID: semua biaya belum termasuk PPN) | Setup/Core API gratis; payout bank Rp5.000 | `POST /v2/charge` `payment_type="qris"`, QR via `/v2/qris/{id}/qr-code`, status `/v2/{order}/status`, webhook | Dokumentasi paling lengkap; konfirmasi PPN tertulis. [pricing](https://midtrans.com/pricing), [docs QRIS](https://docs.midtrans.com/docs/qris) |
| **Xendit** | Tarif QRIS tidak公开 di halaman yang bisa diakses (403). Sumber lain menyebut 0,7% termasuk PPN hanya >Rp100.000 + **processing fee Rp4.000**; **perlu konfirmasi kontrak** | **Minimum bulanan USD50 / Rp900.000** (kecuali bulan pertama; pengecualian tertentu). Legacy API maintenance USD250 per 1 Okt 2026 | `POST /v3/payment_requests` `channel_code="QRIS"`, status `GET /v3/payment_requests/{id}`, refund didukung, settlement T+1 | Jalur yang **sudah dipakai kode** (`/api/checkout`). [docs QRIS](https://docs.xendit.co/docs/qris.md), [biaya](https://www.xendit.co/id/biaya/) |
| **TriPay** | Tarif tidak ditemukan | — | — | Footer situs: pendaftaran pengguna baru **ditutup sementara**. [situs](https://tripay.co.id/) |
| **DOKU** | Tidak ada halaman resmi yang berhasil dibuka (404) | — | — | Tidak bisa dinilai. |

## 5. Hitungan biaya per transaksi Rp25.000

| Jalur | MDR BI | Biaya penyedia | Total perkiraan |
| --- | ---: | --- | ---: |
| **Acquirer bank, merchant UMI** (BRI/Mandiri/BCA) | **Rp0** | Settlement/acquirer: **tidak dipublikasikan**, minta penawaran | **Rp0 + biaya acquirer** |
| **Acquirer bank, UKE/UME/UBE** | **Rp0** (≤Rp100.000) | Sama | **Rp0 + biaya acquirer** |
| **Gateway iPaymu H+2** | Rp0 | 0,5% × Rp25.000 = Rp125 (+ tarik Rp3.000 bila dicairkan) | **± Rp125** + penarikan |
| **Gateway Duitku** | Rp0 | 0,7% × Rp25.000 = Rp175 (PPN termasuk) | **± Rp175** |
| **Gateway Midtrans** | Rp0 | 0,7% × Rp25.000 = Rp175 (PPN perlu konfirmasi) | **± Rp175** |
| **Xendit (jalur saat ini)** | Rp0 | Processing fee Rp4.000; bila belum termasuk PPN +11% = Rp440 | **± Rp4.000–Rp4.440** + kemungkinan minimum bulanan |
| **QR statis + konfirmasi manual** | Rp0 | Rp0 | Rp0, tetapi **risiko tertinggi** (bukti palsu, salah nominal) |

Rumus: `MDR = nominal × tarif kategori`; `biaya gateway = nominal × tarif + fee tetap`; PPN efektif Xendit = 11% (12% dengan basis 11/12).

## 6. QR statis vs dinamis untuk Kasir `[FAKTA + ANALISIS]`

| Model | Cocok untuk | Konsekuensi |
| --- | --- | --- |
| **Statis** | Konter/stiker; pembeli memasukkan nominal | Integrasi ≈ nol, tapi nominal bisa salah dan wajib konfirmasi manual |
| **Dinamis** | Kasir/e-commerce/invoice; merchant memasukkan nominal | Butuh create invoice + cek status/webhook — **sesuai Kasir Sarang Semut** |
| **CPM** | Merchant scan QR pembeli | Butuh scanner; tidak perlu stiker |

`[REKOMENDASI]` Gunakan **QRIS dinamis**: nominal setiap transaksi Kasir berbeda, sehingga QR statis rawan salah nominal.

## 7. Rekomendasi implementasi untuk Sarang Semut

### Fase 1 — rilis cepat, perubahan kode terkecil `[REKOMENDASI]`

1. Pakai `/api/checkout` yang sudah ada di `namlah-odoo-addons/namlah_api/controllers/checkout.py` dengan `paymentMethod=qris` / `xendit` lewat Odoo `payment_xendit`; **tidak perlu endpoint baru**.
2. Simpan kredensial di environment/Odoo settings, **jangan hardcode token** di Flutter web maupun di repo.
3. Pertahankan perilaku yang ada: order `qris`/`xendit` mendapat `redirectUrl`; driver ditolak 409 sebelum lunas.
4. Bersihkan klien mati: `createQrisInvoice()` / `checkQrisStatus()` di `packages/namlah_shared/lib/src/namlah_api_parts/catalog_kasir.dart` memanggil `/api/qris/*` yang **tidak ada di inventaris 281 route/102 file per 30 Nov 2026** (252 adalah angka historis). Arahkan ke `/api/checkout` atau hapus.
5. Simpan keputusan ini di `Docs/menus/kasir.md`: Fase 1 memakai Xendit, fase 2 evaluasi acquirer langsung.

### Fase 2 — biaya terendah, saat volume naik `[REKOMENDASI]`

1. Pastikan **klasifikasi merchant UMI** agar MDR Rp0 sampai Rp500.000; ini faktor biaya paling menentukan.
2. Onboarding acquirer bank: **BRI** sebagai kandidat utama (API SNAP dinamis + create/status terdokumentasi), atau bank yang sudah dipakai Sarang Semut (BNI/Mandiri/BCA) bila rekonsiliasi lebih mudah.
3. Minta **penawaran tertulis** untuk biaya setup/API/settlement — data ini tidak dipublikasikan.
4. Baru bangun `/api/qris/create-invoice`, `/api/qris/check-status`, dan webhook + rekonsiliasi mutasi sesuai peringatan BI.
5. Jangan pernah menjanjikan "gratis" tanpa syarat: MDR 0% tidak menghapus biaya acquirer/gateway.

## 8. Keputusan owner yang tercatat

- Pilihan owner 2026-11-27: **cari opsi API QRIS dengan biaya minimal dari penyedia/bank mana pun**.
- Rekomendasi dokumen ini: **UMI + BRI (acquirer langsung) untuk jangka panjang**; **Xendit lewat `/api/checkout` untuk fase 1**.
- Yang masih perlu keputusan: apakah Sarang Semut sudah memiliki rekening merchant UMI di bank tertentu, dan apakah biaya API/settlement bank disetujui.

## 9. Sumber

- Bank Indonesia: `bi.go.id/id/publikasi/ruang-media/cerita-bi/Pages/mdr-qris.aspx`, `sp_2815926.aspx`, `kanal-layanan/qris`, `cara-memastikan-pembayaran-qris-benar-benar-masuk.aspx`
- BRI: `bri.co.id/in/qris`, `developers.bri.co.id/id/product/qris`, dokumen MPM Dinamis v1.1
- Mandiri: `bankmandiri.co.id/qris`, `bankmandiri.co.id/en/mandiri-api`
- BCA: `bca.co.id/id/qrisbisnis`, `developer.bca.co.id/id/Fitur-API`
- BNI: `bni.co.id/id-id/e-banking/qris`
- BSI: `bankbsi.co.id/.../bsi-qris`
- InterActive: `qris.id/api-doc`, `qris.id/homepage/fee/`
- Midtrans: `midtrans.com/pricing`, `docs.midtrans.com/docs/qris`
- Duitku: `duitku.com/harga/`, `docs.duitku.com/api/id/`
- iPaymu: `ipaymu.com/harga/`, `docs.ipaymu.com/`
- Xendit: `docs.xendit.co/docs/qris.md`, `xendit.co/id/biaya/`
- TriPay: `tripay.co.id/`

Semua diakses 2026-11-27. Tarif dapat berubah; konfirmasi ulang sebelum produksi.
