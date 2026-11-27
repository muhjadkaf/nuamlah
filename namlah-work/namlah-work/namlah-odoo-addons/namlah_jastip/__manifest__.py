{
    'name': 'Namlah Jastip — Toko Eksternal',
    'version': '20.0.2.1.0',
    'category': 'Sales/Sales',
    'summary': 'Jastip Namlah — produk toko eksternal (Mr DIY, Indomaret) dibeli kurir di toko lalu diantar; fee, model transaksi & gerbang izin toko dapat diatur',
    'description': """
Namlah Jastip — Toko Eksternal.

Jastip (jasa titip) = perjanjian **beli-titip**, bukan jual-beli barang:

* Barang **bukan** milik Namlah/koloni dan **tidak pernah** masuk stok
  (`is_storable=false`, tidak ada `stock.picking`). Namlah menjual jasa:
  **Fee Jasa Titip** (flat + opsional % dari barang) + **Fee Antar** (fare kurir).
* Harga barang = **estimasi** (snapshot); harga final **mengikuti struk toko**.
  Selisih > 10 % -> kurir konfirmasi pembeli via WA/Telegram dulu (lanjut/batal).
* Gerbang izin toko: pesanan hanya bisa dibuat dari toko dengan
  `x_jastip_permit_status` != `none` (bila `require_store_permit` aktif) dan
  `x_jastip_active` = True. Bukti izin per toko disimpan di partner
  (status: lisan / tertulis / MOU + tanggal + rujukan + file scan/foto).
* Batas nilai order `max_order_total` (default Rp 5.000.000).
* Model transaksi: `cod` (bayar ke kurir: struk + fee) atau `prepaid`
  (QRIS/Xendit — harga estimasi; butuh Xendit terkonfigurasi).

Alur order -> `sale.order` (alur eCommerce native; baris item + baris Jasa
Titip + baris Kurir Antar) -> `project.task` template `driver_jobs`,
`x_namlah_job_kind='jastip'` (pickup = toko, dropoff = alamat pembeli) ->
kurir Ambil -> beli + foto struk -> antar -> Selesai.

Web: `/jastip` (program, fee, syarat, daftar toko + badge izin) tertaut dari
menu **Toko** di website Namlah (dibuat post-init hook `_namlah_jastip_post_install`).
API: `GET /api/jastip/config`, `GET /api/jastip/stores`, `POST /api/jastip/order`,
`POST /api/jastip/jobs/<id>/receipt`.
""",
    'depends': ['namlah_core', 'namlah_security', 'namlah_project', 'namlah_catalog', 'namlah_api', 'sale', 'website'],
    'data': [
        'security/ir.access.csv',
        'data/jasa_jastip.xml',
        'data/jastip_config.xml',
        'views/jastip_config_views.xml',
        'views/partner_jastip_views.xml',
        'views/sale_order_jastip_views.xml',
        'views/menu_views.xml',
        'views/jastip_page.xml',
    ],
    'post_init_hook': '_namlah_jastip_post_install',
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'website': 'https://namlah.lokal.or.id',
    'installable': True,
    'application': False,
}
