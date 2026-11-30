{
    'name': 'Namlah Transport — Katalog & Jadwal (Fase 1)',
    'version': '20.0.1.0.0',
    'category': 'Localization/Other',
    'summary': 'Model dan API baca katalog rute, tarif estimasi, stasiun, kereta, dan jadwal Namlah',
    'description': """
Fase 1 (read + seed) untuk menu Transportasi dan Tiket Kereta.

* Model `x_namlah.transport.*` dan `x_namlah.rail.*` menyimpan data referensi global
  (`company_id=False`, `x_koloni_code` kosong).
* ACL hanya memberi akses; pembatasan koloni WAJIB dilakukan di controller.
* Tidak ada model booking / endpoint tulis / klaim kursi (Fase 2 belum aktif).
* Semua angka tarif diberi label ESTIMASI, bukan tarif resmi operator.
""",
    'depends': ['namlah_api', 'namlah_security'],
    'data': [
        'security/ir.access.csv',
    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'website': 'https://lokal.or.id',
    'application': False,
    'installable': True,
}
