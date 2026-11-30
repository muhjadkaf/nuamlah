{
    'name': 'Alkaff Catalog — Fondasi Import Parfum',
    'version': '20.0.5.2.0',
    'category': 'Sales/Catalog',
    'summary': 'Fondasi katalog parfum Toko Alkaff: kategori, field aroma, dan wizard import CSV.',
    'description': """
Fondasi modul katalog Toko Alkaff.

Isi awal:

* Kategori produk Parfum dan subkategorinya (termasuk Bahan Baku / Bibit Parfum).
* Field tambahan pada product.template untuk keluarga aroma, notes, dan deskripsi e-commerce.
* Model log hasil import.
* Wizard Import Katalog Parfum yang membaca CSV dengan header:
  Name, Internal Reference, Product Category, Product Type, Sales Price,
  Cost Price, Can be Sold, Can be Purchased, Active, Description,
  Description for E-commerce.
* Endpoint baca-saja /alkaff/api/health, /themes, dan /recommendations untuk
  web app theater. Harga mentah dan supplier tidak dikembalikan.
* Tag klasifikasi parfum (warna per grup, emoji per nilai), field keluarga
  utama untuk grouping kanban, dan wizard klasifikasi idempoten.
* Ikon simbol per tag (tanpa teks) di kartu kanban produk.

Harga kosong sengaja tidak diisi, dan data supplier tidak disentuh oleh import ini.
""",
    'depends': ['base', 'sale'],
    'data': [
        'security/ir.access.csv',
        'data/product_category.xml',
        'data/product_tag.xml',
        'data/product_tag_icons.xml',
        'data/bottle_templates.xml',
        'views/product_template_views.xml',
        'wizards/catalog_import_wizard_views.xml',
        'wizards/classify_perfume_wizard_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'alkaff_catalog/static/src/css/alkaff_tag_icons.css',
        ],
    },
    'license': 'LGPL-3',
    'author': 'Toko Alkaff',
    'application': False,
    'installable': True,
}
