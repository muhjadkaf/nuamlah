{
    'name': 'LokalMart Company — LokalMart',
    'version': '20.0.1.1.0',
    'category': 'Sales/CRM',
    'summary': 'Satu company pembukuan LokalMart; koloni = hr.department + kode koloni',
    'description': """
ADR-002 §11.1: lokalmart_company tidak lagi memetakan koloni ke `res.company`.
`res.company` adalah satu ledger Yayasan; struktur dan ACL koloni memakai
`hr.department`, `x_namlah_koloni_code`, dan membership aktif.

Modul ini menyediakan:

* Satu `res.company` pembukuan ("Namlah Institute") yang dinormalisasi `post_init`.
  Tidak ada company baru per koloni/wilayah; `company_id`/`company_ids` hanya
  mirror transisional ADR-002 §7.5 (sunset 2026-12-31), bukan discriminator koloni.
* Grup internal PIC LokalMart: PIC Koloni (`group_lokalmart_pic`, CRU),
  PIC Wilayah (`group_lokalmart_pic_wilayah`, read-only L2-L4),
  PIC Nasional (`group_lokalmart_pic_nasional`, penulis aliansi/mega),
  dan grup operasional (kasir/kurir/umkm/surveyor/koperasi).
* Record rule berbasis `x_lokalmart_koloni_code` / `x_namlah_koloni_code`
  dengan fallback global; rule company-based lama tidak dipakai sebagai scope koloni.
* Pricelist default global (tanpa kode koloni) dan backfill sekali dari mirror
  company lama ke `x_lokalmart_koloni_code` bila tersedia.
* Bootstrap admin/root via gate `request_semut` + `action_approve` bila
  `namlah_membership` terpasang; fallback seed sekali pakai diberi anotasi
  eksplisit bila modul gate belum terpasang.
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
