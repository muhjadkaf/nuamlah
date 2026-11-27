{
    "name": "Namlah Theme — Sarang Semut",
    "version": "20.0.4.1.0",
    "category": "Theme",
    "summary": "Tema backend Odoo ala Superapp Namlah: retheme kontras tinggi + Home View Namlah bergaya Sarang Semut",
    "description": """
Tema backend Odoo Lokalmart bergaya Namlah (Sarang Semut), palet seragam dengan website publik:

* Retheme gaya neo-brutalist "Sarang Semut": halaman login, navbar/app, form, kanban, list, modal, chatter, scrollbar.
* Home View Namlah (fullscreen): hero Sarang Semut, KPI (anggota terdaftar, antrean validasi, order hari ini, tugas saya),
  grid SEMUA APLIKASI ala Home View Enterprise (ikon + nama, pencarian tombol `/`, hotkey 1-9, Enter untuk buka),
  dan akses cepat peran. Menggantikan Beranda Namlah sebagai Home Action default user internal yang belum memilih
  home action (atau yang masih memakai default Apps `base.open_module_tree`); bisa diganti di Preferences.
* Field Home Action ditambahkan ke Preferences agar bisa dipilih oleh setiap akun (aksi lokal/default setelahnya).
* Palet: cream #FFF3C9, gold #F0B848, ink #102017, green #31A866 (selaras dengan website publik Namlah).
* Font: Space Grotesk & Inter (versi Namlah), selaras dengan website publik.
""",
    "depends": ["web", "namlah_core"],
    "data": [
        "security/ir.access.csv",
        "views/assets.xml",
        "views/namlah_dashboard.xml",
        "views/res_users_views.xml",
        "data/home_action.xml",
    ],
    "license": "LGPL-3",
    "author": "Lokalmart",
    "application": True,
    "installable": True,
}

