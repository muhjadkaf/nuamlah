{
    'name': 'Namlah eWallet',
    'version': '20.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': 'E-Wallet pribadi Namlah - saldo via modul loyalty Odoo + top-up via kasir/agen',
    'description': """
Namlah eWallet.

Saldo eWallet pribadi disimpan dengan fitur native Odoo `loyalty`
(`loyalty.program` program_type=ewallet + `loyalty.card` + buku besar
`loyalty.history`), BUKAN jurnal akuntansi. Pin points = satuan currency
(1 poin = 1 IDR).

Modul ini menambahkan:

* Program **E-Wallet Namlah** (portal_visible, point name "Rp") + rule top-up
  (produk *Top-up eWallet*, reward_point_mode=money) + reward pembayaran
  (discount per_point=1, applicability order). Dibuat eksplisit di data XML.
* Model `x_namlah.wallet.topup` - permintaan top-up dari anggota; disetujui
  oleh kasir/agen/Ratu/admin (via API `/api/wallet/topups/<id>/approve`),
  saldo masuk sebagai `loyalty.history` issued.
* ACL: user internal CRUD; portal hanya read (semua mutasi lewat API sudo).
""",
    'author': 'Lokalmart',
    'website': 'https://namlah.lokal.or.id',
    'license': 'LGPL-3',
    'depends': ['loyalty', 'sale_loyalty', 'namlah_core', 'mail'],
    'data': [
        'security/ir.access.csv',
        'data/ewallet_program.xml',
    ],
    'installable': True,
    'application': False,
}
