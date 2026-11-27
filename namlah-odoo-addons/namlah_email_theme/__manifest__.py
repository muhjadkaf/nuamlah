{
    'name': 'Namlah Email Theme',
    'version': '20.0.1.0.0',
    'category': 'Theme',
    'summary': 'Layout email Odoo bertema Namlah — Sarang Semut (semua email notifikasi)',
    'description': """
Namlah Email Theme mengoverride layout email global Odoo
(`mail.mail_notification_layout`) dengan branding Namlah:
palet cream/gold/ink/hijau resmi, header "NAMLAH · SARANG SEMUT",
dan footer otomatis. Juga menyetel warna email tombol akses
(`email_primary_color` / `email_secondary_color`) di semua perusahan.

Catatan: edit langsung view via UI akan tertimpa saat modul `mail`
di-update — instal modul ini sebagai jalur resmi penggantian tema.
""",
    'depends': ['mail'],
    'data': [
        'views/mail_notification_layout.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'license': 'LGPL-3',
    'author': 'Namlah',
    'website': 'https://lokal.or.id',
    'installable': True,
}
