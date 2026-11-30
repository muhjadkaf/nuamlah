{
    'name': 'Namlah Membership — Activation Workflow',
    'version': '20.0.1.0.0',
    'category': 'Localization/Other',
    'summary': 'Activation gate, approval, renewal dan reminder bulanan x_namlah.membership (ADR-002).',
    'description': """
ADR-002 D3/D5: `x_namlah.membership` menjadi activation gate untuk Semut-ID dan
role-ID, bukan sekadar flag `x_active`. Modul ini menyediakan:

* `request_semut` / `request_koloni` — pendaftaran pending (koloni BUTUH approval
  admin Namlah; department dibuat draft dan tidak diaktifkan di sini).
* `action_activate` — hanya aktif bila gate fee (satu ledger + analytic koloni),
  course (`slide.channel.partner.member_status='completed'`) dan approval terpenuhi.
* `action_approve` / `action_reject` — audit keputusan + efek koloni (department
  aktif, analytic, grup Ratu, role employee/partner, QR role lewat hook dinamis).
* `action_renew`, `cron_membership_reminder`, `cron_membership_renewal_state`.

Satu ledger (D1): koloni dibedakan oleh `hr.department.x_namlah_koloni_code`,
BUKAN `company_ids`. Modul ini sengaja TIDAK bergantung pada `namlah_api` maupun
`namlah_qr` agar tidak circular; hook QR/API dipanggil secara dinamis bila modul
tersebut terpasang. Tidak ada akses langsung ke database Odoo/live saat test.
""",
    'author': 'Namlah',
    'license': 'LGPL-3',
    'website': 'https://lokal.or.id',
    'depends': [
        'namlah_core',
        'namlah_hr',
        'namlah_project',
        'namlah_accounting',
        'namlah_security',
    ],
    'data': [
        'security/ir.access.csv',
        'views/membership_views.xml',
        'views/menu_views.xml',
        'data/membership_cron.xml',
    ],
    'installable': True,
    'application': False,
}
