{
    'name': 'Pandu ABI — PROKERCAB',
    'version': '20.0.1.0.0',
    'category': 'Localization/Other',
    'summary': 'Program Kerja Cabang Pandu ABI Jember 2025–2030 sebagai koloni & aktivitas Odoo',
    'description': """
Modul ini mengubah dokumen PROGRAM KERJA CABANG (PROKERCAB) Pimpinan Cabang
Pandu Ahlulbait Indonesia Kabupaten Jember Periode 2025–2030 menjadi data Odoo:

* **Koloni Pandu** — `hr.department` + `res.partner` dengan kode
  `x_namlah_koloni_code = koloni_pandu_jember` (kode yang sama dengan fallback
  koloni Pandu Jember di Namlah Superapp).
* **Project PROKERCAB** — `project.project` dengan kode koloni yang sama,
  sehingga menjadi wadah kanban aktivitas koloni Pandu.
* **Aktivitas koloni** — `project.task` untuk Departemen dan Program, dengan
  `x_namlah_koloni_code = koloni_pandu_jember` (sumber feed `/api/activity/koloni`),
  `x_namlah_plan_code`, serta field terstruktur `x_pabi_output` / `x_pabi_outcome`.

Data di-seed sekali (`noupdate="1"`) agar edit pengguna tidak ditimpa saat update.
""",
    'depends': ['project', 'hr', 'namlah_core', 'namlah_hr'],
    'data': [
        'views/prokercab_views.xml',
        'data/prokercab_data.xml',
    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'website': 'https://lokal.or.id',
    'application': False,
    'installable': True,
}
