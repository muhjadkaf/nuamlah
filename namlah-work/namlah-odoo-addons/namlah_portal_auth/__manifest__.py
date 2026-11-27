{
    'name': 'Namlah Portal Auth',
    'summary': 'Login PIN untuk portal (pengganti password)',
    'description': """
Namlah Portal Auth.

Login portal Odoo dengan PIN 6 digit — seperti aplikasi superapp, tanpa password.
Verifikasi PIN via konfigurasi ir.config_parameter ('namlah.pin.<uid>'), sesi
disimpan via mekanisme authenticate() Odoo (cookie session_id).

v20.0.2.1.0:

* Login & lupa PIN portal web (/namlah/pin, /namlah/pin/forgot) kini menerima nomor
  telepon sebagai identifier (selain email / Semut-ID) — cocok dengan login customer
  LokalMart yang memakai nomor telepon.

v20.0.2.0.0:

* Pemulihan PIN via OTP email (/namlah/pin/forgot → /namlah/pin/reset)
* Tambah/setel email + verifikasi email dari halaman PIN Settings (/namlah/auth/pin)
""",
    'version': '20.0.3.0.0',
    'author': 'Namlah',
    'category': 'Website/Website',
    'license': 'LGPL-3',
    'depends': ['portal', 'website', 'namlah_core', 'namlah_api', 'namlah_email'],
    'data': [
        'views/templates.xml',
        'views/assets.xml',
    ],
    'installable': True,
    'application': False,
}
