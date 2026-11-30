{
    'name': 'Namlah Web Backend',
    'version': '20.0.1.0.0',
    'category': 'Website/Website',
    'summary': 'Webapp Namlah di /web untuk Ratu koloni — scope ACL transisi + per-role views',
    'description': """
Namlah Web Backend — lapisan keamanan & tampilan untuk backend /web Suite Namlah
(scope: **Namlah Koloni + Misi Project dulu**, sesuai keputusan 14 Nov 2026).

Policy akses (WAJIB dipahami sebelum mengubah):

* **Ratu (internal)** HANYA melihat record yang `company_id`-nya ada di
  `user.company_ids` — yaitu koloni yang ditugaskan padanya (biasanya satu koloni).
  Ini adalah **restriction transisi** (ADR-002 §7.5); pembeda koloni kanonik
  adalah `hr.department.x_namlah_koloni_code` + ACL membership aktif.
* **Administrator Namlah Institute** (company root Namlah Institute, umumnya
  `base.group_system`) satu-satunya pihak yang bisa mengakses record di LUAR
  kode koloni: ia memegang root + semua company pilot.
* Enforcement memakai **restriction global** (`ir.access` tanpa grup, pola
  `project_comp_rule` Odoo 20 diketatkan: `company_ids + [False]` → `company_ids`).
  Tidak ada record `company_id = NULL` di scope ini; record tanpa kode koloni
  dimiliki root Namlah Institute.
* Portal user: tidak mendapat perluasan akses; tiap user aktif ber-partner
  berkode koloni ditambahkan company koloni-nya di post_init agar tetap bisa
  melihat data koloninya. Hasrat portal ke luar koloni hilang.
* `namlah_api` menulis dengan `su=True` (user 2) → seluruh rules ini TIDAK
  menyentuh aplikasi Flutter/API; enforcement hanya untuk sesi /web (dan RPC
  non-su lainnya).

Mekanisme scope (keputusan §4.5 `Docs/Perencanaan-Namlah.md`):

* Pemetaan lama: koloni dicerminkan ke `res.company` (`kind=koloni`, anak root
  Namlah Institute) untuk restriction /web. Sesuai ADR-002 D1/§11.1 ini hanya
  transisi; koloni kanonik adalah `hr.department` dan ada satu company pembukuan.
* `x_namlah.*` company_id menjadi **stored computed** yang diturunkan dari
  `x_koloni_code` (atau `x_from_koloni_code` / `x_source_koloni_code` untuk
  `koloni.link` / `mega.catalog.pick`); tanpa kode → root Institute.
* `project.project` company_id diwarisi (computed) dengan prioritas pemetaan
  koloni-code; tanpa kode → root Institute. `project.task` mengikuti project;
  `project.milestone` memakai `project_id.company_id` (model tidak punya company_id).

Tampilan per peran (menu):

* **Ratu/koloni**: menu lintas-koloni disembunyikan — Koloni Link, Kurasi Mega,
  Kurasi Katalog, WhatsApp Log, Telegram Log. Sisa menu Namlah Koloni tetap tampil;
  kontennya di-scope restriction di atas.
* **Institute (group_system)**: semua menu tampil.
* `Namlah Role Ratu` / `Namlah Role Admin` mendapat implied `project.group_project_user`
  agar menu **Misi Namlah** (Project) bisa dipakai.

Lihat README.md modul ini untuk detail, keterbatasan, dan langkah verifikasi.
""",
    'author': 'PT Lokal Karya Bakti',
    'website': 'https://namlah.lokal.or.id',
    'license': 'LGPL-3',
    'depends': [
        'namlah_core',
        'namlah_security',
        'namlah_views',
        'namlah_project',
        'namlah_catalog',
        'namlah_telegram',
        'project',
    ],
    'data': [
        'security/restrictions.xml',
        'views/menu_groups.xml',
    ],
    'post_init_hook': 'post_init',
    'installable': True,
    'application': False,
}
