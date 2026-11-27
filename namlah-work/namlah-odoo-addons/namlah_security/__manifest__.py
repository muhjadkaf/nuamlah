{
    'name': 'Namlah Security — Lokalmart',
    'version': '20.0.1.4.0',
    'category': 'Localization/Other',
    'summary': 'Grup peran Namlah + ACL model custom per SaaS edu-lokalmart',
    'description': """
Namlah Security melengkapi `namlah_core` dengan:

* Kategori modul + privilege "Namlah Koloni" di pengaturan user.
* 8 grup peran Namlah: Member, Surveyor, Kurir, Kasir, UMKM, Koperasi, Ratu, Admin
  (semua meng-imply `base.group_portal`, sama seperti provisioning SaaS).
* `ir.access` (Odoo 20) untuk grup-grup tersebut pada model custom `x_namlah.*`:

  - `base.group_portal`     : baca (r) pada semua model custom, kecuali Chat &
                              Komentar (ruc = baca/tulis/buat) — mengikuti provisioning SaaS.
  - `Namlah Role Ratu`      : ruc pada membership + moderasi (submission, image, review).
  - `Namlah Role Admin`     : crud pada semua model custom.

Catatan desain: modul ini TIDAK menambah ACL ke model standar Odoo
(`sale.order`, `res.partner`, dst.). Di Odoo 20, baris `ir.access` dengan grup bersifat
*memberi* akses (bukan membatasi) — menambahkan permission ke portal pada model bisnis
akan melebarkan kebocoran data antar koloni. Pembatasan antar koloni dilakukan di layer
Superapp (service account + domain di bridge), sama seperti instance SaaS.
""",
    'depends': ['namlah_core'],
    'data': [
        'security/groups.xml',
        'security/ir.access.csv',
        'security/rate_limit_cron.xml',
    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'application': False,
    'installable': True,
}
