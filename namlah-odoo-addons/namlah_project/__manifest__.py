{
    'name': 'Namlah Project — Lokalmart',
    'version': '20.0.4.0.0',
    'category': 'Localization/Other',
    'summary': 'Owner domain project.* Namlah: schema, view, guard, Service API, event misi',
    'description': """
Namlah Project adalah pemilik tunggal domain `project.*` Namlah (ADR-001, Fase 3).

* **Schema owner:** field `x_namlah_*` di `project.project`, `project.task`,
  `project.task.type`, `project.milestone` didefinisikan di modul ini.
* **View owner:** inherit view form/list/kanban Project Namlah dipindah dari
  `namlah_views` ke modul ini.
* **Access rule owner:** rule multi-company `project.*` (dan deaktivasi rule
  bawaan) pindah dari `namlah_web_backend` ke modul ini (Fase 4).
* **Guard stage lipat (server-side):** task TIDAK boleh masuk stage `fold=True`
  selama `x_namlah_proof_status` dalam {'required','pending'}.
  Dikecualikan bila caller memakai context `namlah_force_fold=True` (mis. aksi Ratu).
* **Service API:** `namlah_create_mission/assign/set_stage/submit_proof/decide_proof`.
* **Event:** menerbitkan `x_namlah.event` (misi.dibuat/diambil/selesai) via hook.
* **Menu "Misi Namlah"** di bawah Project > Tasks.
""",
    'depends': ['namlah_core', 'project'],
    'data': [
        'security/project_rules.xml',
        'security/ir.access.csv',
        'data/work_templates.xml',
        'views/project_views.xml',
        'views/menu_views.xml',
    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'application': False,
    'installable': True,
}
