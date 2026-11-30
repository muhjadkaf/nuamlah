{
    'name': 'Namlah Portal Driver',
    'summary': 'Portal pengemudi (Kurir/Driver) — daftar job koloni, ambil job, selesaikan',
    'description': """
Namlah Portal Driver.

Halaman portal untuk pengemudi koloni (role `kurir`/`driver`):
ringkasan job (Menunggu / Diantar / Selesai), daftar job dari project
`driver_jobs` koloni yang sama, tombol Ambil / Selesaikan, dan detail job.
Server-rendered QWeb; data langsung dari `project.task` Odoo.
""",
    'version': '20.0.4.1.0',
    'author': 'Namlah',
    'category': 'Website/Website',
    'license': 'LGPL-3',
    'depends': ['namlah_portal', 'namlah_api', 'namlah_project', 'project', 'mail'],
    'data': [
        'views/templates.xml',
        'views/assets.xml',
    ],
    'installable': True,
    'application': False,
}
