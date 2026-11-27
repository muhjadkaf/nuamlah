{
    'name': 'Namlah HR — Lokalmart',
    'version': '20.0.1.0.0',
    'category': 'Localization/Other',
    'summary': 'HR adoption Namlah: field x_namlah_* di hr.department & hr.employee',
    'description': """
Namlah HR memberi field keterkaitan koloni di modul HR Odoo:

* `hr.department.x_namlah_koloni_code` — departemen = koloni
  (hierarki: Administration → Mega Koloni → koloni anak), menggantikan
  provisioning `provision-employee-department.mjs`.
* `hr.employee.x_namlah_semut_id`, `x_namlah_koloni_code`, `x_namlah_role_code` —
  karyawan = portal user Semut-ID.

Modul ini TIDAK membuat department/employee data — seeding tetap skrip pilot
(`scripts/provision-employee-department.mjs` di superapp), agar install modul
tidak memaksa struktur organisasi tertentu.
""",
    'depends': ['hr', 'namlah_core'],
    'data': [
        'views/hr_department_views.xml',
        'views/hr_employee_views.xml',
    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'application': False,
    'installable': True,
}
