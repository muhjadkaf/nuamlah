{
    'name': 'Namlah Portal Komunitas',
    'summary': 'Komunitas koloni Ã¢â‚¬â€ Kabar Koloni, direktori anggota, pesan langsung antar anggota',
    'description': """
Namlah Portal Komunitas.

Fitur komunitas koloni di portal: "Kabar Koloni" (artikel blog Odoo + komentar),
"Diskusi" (forum koloni via website_forum), "Anggota" (direktori anggota koloni dengan badge peran), dan "Pesan"
(obrolan langsung antar anggota via x_namlah.chat.message).
Semua query dibatasi ke koloni anggota yang login.
""",
    'version': '20.0.3.0.1',
    'author': 'Namlah',
    'category': 'Website/Website',
    'license': 'LGPL-3',
    'depends': ['namlah_portal', 'website_blog', 'website_forum', 'namlah_api', 'namlah_core'],
    'data': [
        'views/templates.xml',
        'views/assets.xml',
    ],
    'installable': True,
    'application': False,
}
