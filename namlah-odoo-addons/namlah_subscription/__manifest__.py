{
    'name': 'Namlah Langganan — Status Langganan Anggota',
    'version': '20.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': 'Addon langganan Namlah untuk Odoo 20 Community — sumber status langganan di Kartu Identitas Semut',
    'description': """
Namlah Langganan menyimpan paket/status langganan anggota Namlah tanpa
ketergantungan fitur Enterprise. Status ini dipakai oleh `namlah_qr`
pada landing `/q/<kode>` dan `/api/identity/*`:

* Model `x_namlah.subscription` — satu baris per langganan (partner, paket,
  status, periode, nominal, catatan).
* Status `active` yang masih dalam periode berlaku ditampilkan sebagai
  "langganan aktif" di kartu; status lain tampil sebagai paket terakhir.
* ACL: internal CRUD, portal baca milik sendiri. Semua payload kartu tetap
  dihitung di backend (`namlah_qr/controllers/identity_shared.py`).
""",
    'author': 'PT Lokal Karya Bakti',
    'website': 'https://lokal.or.id',
    'license': 'LGPL-3',
    'depends': ['namlah_core'],
    'data': [
        'security/ir.access.csv',
        'views/namlah_subscription_views.xml',
    ],
    'installable': True,
    'application': False,
}
