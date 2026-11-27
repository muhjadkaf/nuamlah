# Namlah Jastip — Toko Eksternal (`namlah_jastip`)

Jastip = **perjanjian beli-titip**, bukan jual-beli. Namlah/koloni tidak pernah memiliki
barang; kurir membeli di toko eksternal (Mr DIY / Indomaret / lainnya) atas nama pembeli,
lalu mengantar ke alamat. Barang **tidak pernah** masuk stok (`is_storable=False`,
tanpa `stock.picking`).

## Komponen

- **Konfigurasi tunggal** (`x_namlah.jastip.config`, singleton) — menu
  `Namlah Koloni ▸ Jastip ▸ Pengaturan Jastip`:
  program on/off, chain yang diizinkan, **model transaksi** (`cod`/`prepaid`),
  **fee** (`fee_jastip` flat + `fee_jastip_percent` % barang), **fee antar** (fare kurir),
  **`max_order_total`** batas subtotal barang per order (default Rp 5.000.000),
  **`require_store_permit`** (gerbang izin), syarat & ketentuan (tampil di `/jastip`).
- **Gerbang izin toko** — setiap toko adalah `res.partner` `x_namlah_partner_kind='toko_jastip'`
  dengan field: `x_jastip_chain` (mr_diy/indomaret/other), `x_jastip_active`,
  **`x_jastip_permit_status`** (`none|lisan|tertulis|mou`), `x_jastip_permit_date/ref/note`,
  **`x_jastip_permit_file`** (scan/foto bukti, attachment) + tercatat otomatis siapa & kapan
  mencatat izinnya. Pesanan **ditolak** dari toko nonaktif atau (bila gerbang aktif)
  berstatus `none`. Bukti lisan/tertulis/MOU WAJIB sebelum diaktifkan.
- **Order** — `POST /api/jastip/order`: membuat `sale.order` (alur eCommerce native;
  baris item estimasi + `Jasa Titip` + `Kurir Antar`) + `project.task`
  `driver_jobs` kind `jastip` (dibuat on-demand bila belum ada; pickup=toko, dropoff=pembeli,
  link `x_namlah_sale_order_id`, foto struk via `/api/jastip/jobs/<id>/receipt`).
  Idempotensi via `clientRef`.
- **API** — `GET /api/jastip/config`, `GET /api/jastip/stores`,
  `POST /api/jastip/order`, `POST /api/jastip/jobs/<id>/receipt`.
- **Web** — `/jastip` (publik, menu **Toko ▸ Jastip — Toko Eksternal**): alur, fee,
  S&K, daftar toko + badge izin. Menu **Toko** dibuat oleh post-init hook
  (`hooks._namlah_jastip_post_install`, juga menautkan submission demo `DEMO-*`).
- **Kurir** — `/api/driver/jobs` & portal driver sudah termasuk job kind `jastip`.

## Status harga

SO memuat **estimasi** (harga snapshot). Final mengikuti **struk toko** (`priceModel: struk`).
`cod` dibayar ke kurir (struk + fee). `prepaid` = bayar di muka via QRIS/Xendit
(`payment_xendit` terpasang; transaksi ter-link ke SO via `sale_order_ids`;
bila belum lunas, kurir **tidak bisa** menandai Selesai — guard 409 di
`/api/driver/jobs/<id>/complete`). `both` = pembeli pilih per order.
Tanpa API key provider, pengiriman link QRIS gagal dengan `status: error`
(order tetap terkonfirmasi) — isi `secret_key` + `webhook_token` di
Settings ▸ Payment Providers untuk mengaktifkan.

## Data DEMO (aman)

Modul membawa produk & submission bertanda `[DEMO]` (harga estimasi, tidak dijual di LokalMart)
dan 2 toko DEMO **nonaktif** tanpa izin — keduanya TIDAK bisa dipakai sebelum diverifikasi.
Ganti dengan data riil toko & katalog (pipeline import + kurasi) sebelum go-live publik.
