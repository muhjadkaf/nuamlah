{
    'name': 'Semut Academy Bridge',
    'summary': 'Jembatan Semut Academy → Odoo: akun native, multi-origin, karma & badge',
    'description': "Menyediakan endpoint login/token, sinkronisasi progres, dan profil untuk "
                   "Semut Academy (https://belajar.lokal.or.id dan https://akademi.lokal.or.id). "
                   "Progres belajar musik dan bahasa menjadi karma Odoo "
                   "(gamification.karma.tracking) dan badge (gamification.badge) pada akun native. "
                   "Kursus, chapter, lesson, dan forum memakai website_slides/website_forum; "
                   "modul ini hanya jembatan dan tidak membuat modul kursus baru.",
    'category': 'Localization',
    'version': '20.0.2.0.0',
    'author': 'PT Lokal Karya Bakti',
    'license': 'LGPL-3',
    'depends': ['gamification', 'namlah_api', 'website_slides', 'website_forum'],
    'data': [
        'data/config.xml',
        'data/badges.xml',
    ],
    'installable': True,
}
