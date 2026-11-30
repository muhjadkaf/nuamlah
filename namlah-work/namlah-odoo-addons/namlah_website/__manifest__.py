{
    'name': 'Namlah Website Ã¢â‚¬â€ Sarang Semut',
    'version': '20.0.1.6.0',
    'category': 'Website/Website',
    'summary': 'Website publik Lokalmart ber-brand Namlah: home Sarang Semut, Katalog publik, Tentang Namlah',
    'description': """
Namlah Website Ã¢â‚¬â€ brand publik Namlah (Sarang Semut).

* Beranda Namlah: hero queen-ant, cara kerja koloni, peran dalam koloni, CTA.
* Halaman /tentang Ã¢â‚¬â€ cerita Namlah (koloni/semut/Ratu), prinsip & app.
* Halaman /katalog Ã¢â‚¬â€ produk koloni terbit (x_namlah.product.submission published + sell_on_lokalmart).
* Global: header Namlah (logo queen-ant + wordmark), footer Sarang Semut, palet game
  (cream/gold/ink/green), font Space Grotesk + Inter (versi Namlah).
* Semua halaman (Home, Namlah, Katalog, Tentang, Forum, Blog, Courses, Contactus)
  mewarisi tampilan global.
""",
    'author': 'PT LokalKaryaBakti',
    'website': 'https://namlah.lokal.or.id',
    'license': 'LGPL-3',
    'depends': ['website', 'namlah_core'],
    'assets': {
        'web.assets_frontend': [
            'namlah_website/static/src/scss/website.scss',
        ],
    },
    'data': [
        'views/header.xml',
        'views/footer.xml',
        'views/homepage.xml',
        'views/tentang.xml',
        'views/katalog.xml',
        'views/kontak.xml',
        'views/call.xml',
        'views/privasi.xml',
    ],
    'installable': True,
    'application': False,
}
