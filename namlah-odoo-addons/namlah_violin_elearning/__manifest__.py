{
    'name': 'eLearning Biola: Dari Nol hingga Mahir',
    'summary': 'Kursus biola interaktif berbasis website_slides murni Ã¢â‚¬â€ konten rich-HTML, kuis bawaan Odoo, tanpa halaman kustom.',
    'description': '''
eLearning Biola Ã¢â‚¬â€ Lokalmart
===========================

Modul Odoo murni (website_slides) Ã¢â‚¬â€ tidak ada controller, view, atau halaman kustom.
Seluruh pengalaman belajar mengikuti alur eLearning bawaan Odoo:

* 21 pelajaran (Level 1 Fondasi Ã¢â€ â€™ Level 4 Tingkat Lanjut) Ã¢â‚¬â€ konten rich interactive HTML
  (kuis kilat klik-jawab langsung di artikel, accordion latihan, checklist, gambar edukatif SVG)
* 3 video tutorial native (tipe YouTube bawaan Odoo) di Level 1, 2, 3
* Bonus: Play-Along & Notasi Live Ã¢â‚¬â€ deteksi pitch mic via Odoo website interaction native
  (Tuner Bebas, Tes Nada dengan skor tersimpan, Play-Along Ode to Joy / Hijaz / Twinkle Twinkle)
* 5 kuis per level + kuis akhir (10 soal) Ã¢â‚¬â€ penilaian & progres resmi via website_slides
* Buku saku "Ringkasan & Cheatsheet Kursus" sebagai materi bonus
* Gambar edukatif SVG (anatomi biola, postur, posisi jari, tangga nada, notasi kunci G) di static/src/img/

Konten interaktivitasnya ditulis murni dalam HTML+CSS (details/summary, radio + :checked, checkbox),
sehingga sanitizer website_slides bisa menerimanya Ã¢â‚¬â€ tampilan terasa native Odoo.
''',
    'category': 'Website/eLearning',
    'version': '20.0.6.0.1',
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'website': 'https://lokal.or.id',
    'depends': ['website_slides', 'website'],
    'assets': {
        'web.assets_frontend': [
            'namlah_violin_elearning/static/src/css/violin_mic.css',
            'namlah_violin_elearning/static/src/js/violin_mic_interaction.js',
        ],
    },
    'data': [
        'data/course.xml',
    ],
    'installable': True,
    'application': False,
}
