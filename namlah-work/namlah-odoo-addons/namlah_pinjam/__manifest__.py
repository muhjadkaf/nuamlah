{
    'name': 'Namlah Pinjam — Barang Pinjaman & Gratis Koloni',
    'version': '20.0.1.0.1',
    'category': 'Localization/Namlah',
    'summary': 'Pinjam & barang gratis antar koloni: QR per unit, task project per transaksi, bukti foto & jaminan',
    'description': """
Pintu masuknya adalah menu **Barang Bekas**: submission dengan koin
`x_tawaran` = `jual` / `gratis` / `pinjam`. Modul ini adalah mesin transaksi
untuk dua alur barang milik koloni:

* **Dipinjam** — aset koloni dipinjamkan ke anggota (atau anggota koloni beraliansi /
  customer LokalMart yang punya Semut-ID), wajib bukti foto saat ambil, jatuh tempo,
  follow-up, dan bukti foto saat kembali.
* **Gratis** — mainan/barang koloni diberikan (milik penerima), keluar sekali dengan
  bukti foto dan jaminan opsional.

Keputusan implementasi (21 Nov 2026):

* Stok ditanggung koloni. Lokasi virtual `Namlah Virtual ▸ Virtual — <koloni>`
  diberi turunan `Pinjaman — <koloni>`, `Dipinjam — <koloni>`, dan
  `Mainan Gratis — <koloni>`. Perpindahan stok dicatat via `stock.move`.
* Serial `x_namlah.qr.unit` (`namlah_qr_trace`) dipakai untuk QR per unit;
  setiap ambil/kembali menulis `x_namlah.qr.ledger` (append-only).
* **Satu transaksi = satu `project.task`** di project `Pinjam — <koloni>`
  (auto-create per koloni, pola `namlah_catalog`). Tiap task punya
  `mail.activity` wajib foto + follow-up untuk peminjam dan kasir/ratu koloni.
* Akses lintas koloni hanya lewat `x_namlah.koloni.link` berstatus `approved`
  (aliasi yang dicabut tidak berlaku).
* Endpoint JSON: `/api/pinjam/*` dengan identitas actor dari session Odoo.
    """,
    'depends': [
        'namlah_core',
        'namlah_security',
        'namlah_project',
        'namlah_catalog',
        'namlah_api',
        'namlah_whatsapp',
        'namlah_qr_trace',
        'stock',
        'project',
        'mail',
    ],
    'data': [
        'security/ir.access.csv',
        'views/pinjam_views.xml',
        'views/project_task_views.xml',
        'views/menu_views.xml',
    ],
    'license': 'LGPL-3',
    'author': 'Lokalmart',
    'website': 'https://lokal.or.id',
    'application': False,
    'installable': True,
}
