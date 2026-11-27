{
    'name': 'LokalMart Company — LokalMart',
    'version': '20.0.1.0.0',
    'category': 'Sales/CRM',
    'summary': 'Struktur company LokalMart: company branches (wilayah), koloni, dan grup PIC',
    'description': """
LokalMart Company menyediakan struktur company LokalMart yang terpisah dari Namlah
(koperasi):

* `res.company`: `x_lokalmart_kind` (`institute` / `pt` / `wilayah` / `koloni`),
  `x_lokalmart_level` (wilayah: 1 parent..4 kecamatan; 0 untuk bukan wilayah),
  `x_lokal_wilayah_code` (rename dari `x_namlah_wilayah_code`, keputusan 14 Nov 2026).
* Grup internal PIC LokalMart: PIC Koloni (`group_lokalmart_pic`, CRU),
  PIC Wilayah (`group_lokalmart_pic_wilayah`, read-only L2-L4),
  PIC Nasional (`group_lokalmart_pic_nasional`, satu-satunya penulis aliansi/mega),
  dan grup operasional (kasir/kurir/umkm/surveyor/koperasi).
* Record rule multi-company standar untuk model `x_namlah.*` (company_id required).
* `post_init`: membuat struktur company pilot (Namlah Institute -> PT Lokal Karya Bakti
  -> Jawa Timur -> Kabupaten Jember -> Kecamatan Kaliwates + koloni) dan 3 akun pilot
  (admin Institute, PIC Nasional, PIC Kecamatan Kaliwates).

Implementasi keputusan owner (14 Nov 2026) di Docs/Perencanaan-Lokalmart.md.
""",
    'depends': ['namlah_core'],
    'data': [
        'security/groups.xml',
        'security/ir.access.csv',
        'data/mail_templates.xml',
        'data/pricelist_default.xml',
    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'website': 'https://lokal.or.id',
    'application': False,
    'installable': True,
    'post_init_hook': 'post_init',
}
