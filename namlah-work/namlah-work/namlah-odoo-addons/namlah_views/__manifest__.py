{
    'name': 'Namlah Views — Lokalmart',
    'version': '20.0.2.0.0',
    'category': 'Localization/Other',
    'summary': 'Inherit view native Odoo non-Project: tampilkan field x_namlah_*',
    'description': """
Namlah Views mewarisi view form/list bawaan Odoo (non-Project) dan menambahkan
field `x_namlah_*` yang relevan.

Sejak Fase 3 ADR-001, view Project (`project.project/task/task.type/milestone`)
dipindah ke `namlah_project` sebagai owner domain project.*.

* Page **Namlah** di form `res.partner`, `res.users`, `sale.order`,
  `account.move`.
* Kolom/field Namlah pendukung di view non-Project.
""",
    'depends': ['namlah_core', 'namlah_project', 'project', 'sale', 'account'],
    'data': [
        'views/res_partner_views.xml',
        'views/res_users_views.xml',
        'views/sale_views.xml',
        'views/account_views.xml',
        'views/res_company_views.xml',
    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'application': False,
    'installable': True,
}
