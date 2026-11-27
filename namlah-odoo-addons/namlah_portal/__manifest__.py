{
    'name': 'Namlah Portal',
    'summary': 'Portal web Namlah â€” home koloni, navigasi per-role, aktivitas live dari Odoo',
    'description': """
Namlah Portal (Phase 3).

Halaman portal untuk Semut-ID: sapaan personal, identitas koloni,
menu per-role (Member, Kurir, Kasir, UMKM, Surveyor, Ratu/Admin),
serta aktivitas terbaru koloni yang di-render langsung dari data Odoo
(`project.task` + `sale.order`). Menggantikan surface Next.js PWA secara bertahap.
""",
    'version': '20.0.2.0.0',
    'author': 'Namlah',
    'category': 'Website/Website',
    'license': 'LGPL-3',
    'depends': ['portal', 'website', 'namlah_core'],
    'data': [
        'views/templates.xml',
        'views/assets.xml',
    ],
    'installable': True,
    'application': False,
}
