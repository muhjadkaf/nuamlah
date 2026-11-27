{
    'name': 'Semut Academy Bridge',
    'summary': 'Jembatan Semut Academy → eLearning Odoo: karma + badge untuk belajar musik & bahasa',
    'description': "Menyediakan endpoint login/token dan sinkronisasi progres dari web app Semut Academy "
                   "(https://belajar.lokal.or.id) ke akun Odoo pengguna: akumulasi XP menjadi karma "
                   "(gamification.karma.tracking) dan pemberian badge (gamification.badge). "
                   "Tidak membuat modul kursus baru; tidak bergantung pada website_slides.",
    'category': 'Localization',
    'version': '20.0.1.0.0',
    'author': 'PT Lokal Karya Bakti',
    'license': 'LGPL-3',
    'depends': ['gamification', 'namlah_api'],
    'data': [
        'data/badges.xml',
    ],
    'installable': True,
}
