{
    'name': 'Namlah Portal Ratu',
    'summary': 'Halaman Ratu/Admin koloni: dashboard, antrean tugas foto, validasi foto surveyor',
    'description': 'Halaman portal Ratu/Admin koloni: dashboard (/namlah/ratu), antrean tugas foto (/namlah/ratu/foto), dan antrean foto surveyor (/namlah/survey/foto).',
    'version': '20.0.3.0.1',
    'author': 'Namlah',
    'category': 'Website/Website',
    'license': 'LGPL-3',
    'depends': ['namlah_portal', 'namlah_core', 'namlah_project', 'project'],
    'data': [
        'views/templates.xml',
        'views/assets.xml',
    ],
    'installable': True,
    'application': False,
}
