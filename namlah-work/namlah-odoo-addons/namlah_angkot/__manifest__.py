{
    'name': 'Namlah Angkot',
    'version': '20.0.1.0.0',
    'category': 'Website/Website',
    'summary': 'Peta jalur angkot Jember — interaktif, ber-branding Namlah',
    'description': """
Namlah Angkot — halaman publik /angkot dengan peta interaktif (Leaflet + OpenStreetMap)
menampilkan 12 jalur angkot Jember.

* Data rute: Wikimedia Commons (ODbL), sama dengan aplikasi Android/Flutter Namlah.
* Tampilan ber-branding Namlah (cream/deep/gold), konsisten dengan website publik.
* Toggle tampilkan/sembunyikan per jalur, chip warna rute, attribution OSM & ODbL.
""",
    'author': 'PT LokalKaryaBakti',
    'website': 'https://namlah.lokal.or.id',
    'license': 'LGPL-3',
    'depends': ['website'],
    'data': [
        'views/angkot.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'namlah_angkot/static/src/css/angkot.css',
        ],
    },
    'installable': True,
    'application': False,
}
