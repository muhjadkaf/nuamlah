{
    'name': 'Namlah Akademi',
    'summary': 'Kurikulum multi-course interaktif berbasis website_slides, forum, dan gamification Odoo',
    'description': (
        'Menambah soal interaktif, attempt append-only, mastery, dan prasyarat lintas course '
        'di atas website_slides. Semua konten awalnya draft; publish hanya setelah reviewer '
        'dan admin Odoo menandatangani.'
    ),
    'category': 'Localization',
    'version': '20.0.1.0.0',
    'author': 'PT Lokal Karya Bakti',
    'license': 'LGPL-3',
    'depends': [
        'website_slides',
        'website_forum',
        'gamification',
        'namlah_api',
        'namlah_security',
    ],
    'data': [
        'security/groups.xml',
        'security/ir.access.csv',
        'security/record_rules.xml',
        'data/flags.xml',
        'data/forum.xml',
        'views/portal_templates.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'akademi_core/static/src/css/akademi.css',
            'akademi_core/static/src/js/akademi.js',
        ],
    },
    'post_init_hook': 'append_allowed_origins',
    'installable': True,
}
