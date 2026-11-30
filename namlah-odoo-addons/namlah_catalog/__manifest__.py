{
    'name': 'Namlah Katalog Ã¢â‚¬â€ Lokalmart',
    'version': '20.0.5.0.0',
    'category': 'Sales/Localization',
    'summary': 'Katalog & kurasi produk/jasa Namlah: usulan Ã¢â€ â€™ task kurasi per koloni Ã¢â€ â€™ terbit master otomatis',
    'description': """
Namlah Katalog mengimplementasikan alur *asal-usul produk* Namlah:

* **Dashboard Koloni Saya** (menu seq 6, client action fullscreen, per-koloni) —
  alat kerja Ratu/Admin koloninya sendiri: KPI (antrean/terbit/dijual LM/task
  kurasi/aliansi/Mega pick), aksi Terbitkan/Tolak langsung dari antrean terlama,
  tabel produk terbit dengan tombol Edit (form submission) dan toggle
  jual-di-LokalMart. Scope dihitung server-side dari ACL Namlah
  (`hr.department` + role membership aktif, ADR-002 D6), bukan `company_ids`
  (`x_namlah.koloni.dashboard`), bukan sekadar restriction ir.access.
* **Dashboard Produk Koloni** (menu seq 5, client action fullscreen) Ã¢â‚¬â€ pusat kendali
  Institute: KPI global katalog, tabel produk per koloni (antrean/terbit/dijual LM/ditolak),
  antrean validasi terlama dengan tombol langsung ke form, dan akses cepat ke semua menu
  katalog (`namlah_catalog.koloni_product_dashboard`).

* **Submission Ã¢â€ â€™ Task Kurasi otomatis** Ã¢â‚¬â€ setiap `x_namlah.product.submission` yang dibuat
  langsung dibuatkan task kurasi di project khusus koloni (auto-created,
  `Kurasi Katalog Ã¢â‚¬â€ <koloni>`), assignee = user koloni tersebut (fallback: ratu/admin
  terhubung koloni), dengan stage **Diusulkan Ã¢â€ â€™ Validasi Ratu Ã¢â€ â€™ Terbit / Ditolak**.
* **Tombol Terbitkan Master** di task: membuat/menghubungkan `product.product`,
  menyalin nama/SKU/harga/foto, mengubah submission jadi `published` + `x_product_id`,
  dan memindahkan task ke stage Terbit.
* **Tombol Tolak Usulan**: submission jadi `rejected` (dengan alasan), task pindah ke Ditolak.
* **Menu "Kurasi Katalog"** di Namlah Koloni: semua task kurasi lintas koloni untuk
  oversight Namlah Institute (read dashboard proyek koloni).
* **Aliansi antar Ratu** (`x_namlah.koloni.link`): tambah status `revoked` + tombol
  *Cabut Aliansi* (memutus kedua arah sekaligus), kelola dari backend Odoo.
* Notifikasi WA ke ratu koloni saat usulan baru masuk (lewat `namlah_whatsapp`, opsional).
* **Lokasi virtual & titipan (fase b)**: tombol "Buat Lokasi Titipan" di form partner
  membuat struktur `Namlah Virtual Ã¢â€“Â¸ Virtual Ã¢â‚¬â€ <koloni> Ã¢â€“Â¸ Titipan Ã¢â‚¬â€ <Partner>` (usage
  inventory) + `Dalam Kurir Ã¢â‚¬â€ <koloni>` (usage transit).
* **Moderasi kategori (fase c)**: `product.category` punya `x_namlah_status`
  (pending Ã¢â€ â€™ approved), `x_namlah_koloni_code`, pengusul; tombol *Setujui Kategori*
  untuk Institute. Kategori resmi default approved.
* **Jasa template (fase d)**: 6 produk jasa dasar (Kurir Paket, Kurir Makanan,
  Pijat & Refleksi, Antar Jemput, Jasa Titip, Perbaikan Rumah Ringan) di kategori
  *Jasa Koloni*; ratu koloni boleh submit jasa varian sendiri via submission.

Project per koloni satu-satunya sumber kebenaran progress kurasi; Institute tidak perlu
tombol approval Ã¢â‚¬â€ cukup dashboard.
""",
    'depends': ['namlah_core', 'namlah_security', 'namlah_project', 'namlah_whatsapp', 'namlah_theme', 'namlah_hr', 'sale', 'stock'],
    'data': [
        'security/ir.access.csv',
        'data/jasa_templates.xml',
        'views/product_submission_views.xml',
        'views/product_category_views.xml',
        'views/project_task_views.xml',
        'views/koloni_link_views.xml',
        'views/partner_views.xml',
        'views/dashboard_assets.xml',
        'views/dashboard_views.xml',
        'views/dashboard_ratu_assets.xml',
        'views/dashboard_ratu_views.xml',
        'views/menu_views.xml',
    ],
    'license': 'LGPL-3',
    'author': 'Namlah',
    'website': 'https://lokal.or.id',
    'application': False,
    'installable': True,
}
