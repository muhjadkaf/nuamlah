{
    'name': 'Namlah Lokalmart Accounting Template',
    'version': '20.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Template CoA lokal Indonesia + overlay namlah, taxonomy produk, dan analytic multi-company untuk Lokalmart/PT Lokal Karya Bakti.',
    'description': """
Dipasang setelah reset produksi (26 Nov 2026). Modul ini bersifat idempoten:

- memastikan chart template lokal `id` terpasang di company 1 dan 2,
- membuat satu set overlay 37 akun namlah yang dimiliki company root dan
  terlihat di company 2 lewat `code_mapping_ids` (Odoo 20 menolak duplikat
  kode akun lintas company dalam satu hierarki),
- membuat jurnal `INV` dan `RKAS` di kedua company,
- membuat taxonomy 12 root `product.category` beserta pemetaan akun,
- membuat analytic plan `Namlah Koloni`, `LokalMart Entity`, dan
  `LokalMart Channel`,
- mengarahkan property receivable/payable partner ke akun namlah.
""",
    'author': 'Namlah',
    'license': 'AGPL-3',
    'depends': ['namlah_accounting', 'l10n_id', 'account_usability'],
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
}
