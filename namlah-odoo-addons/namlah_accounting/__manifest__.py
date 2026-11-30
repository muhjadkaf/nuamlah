{
    'name': 'Namlah Accounting — CoA, Analytic & Jurnal',
    'version': '20.0.4.4.1',
    'category': 'Accounting',
    'summary': 'CoA, analytic koloni, rekap kasir, mapping Beranda & penutupan buku Namlah (F1–F4).',
    'description': """
F1 + F2 dari rancangan akuntansi Namlah (20 Nov 2026):

F1 — Chart of Accounts 1xxx-5xxx untuk Namlah Institute (Y-2), analytic plan
"Namlah Koloni" + satu analytic account per kode koloni (Y-1 hybrid), mapping
product.category ke akun pendapatan/beban (4100-4150, 5100-5600), e-wallet
sebagai liabilitas 2140 (Y-4), PPN disiapkan nonaktif sampai 1 Jan 2027 (Y-5),
insentif driver sebagai beban 5210 dengan pendapatan gross (Y-6).

F2 — Jurnal rekap harian kasir (Y-3): satu account.move per hari per koloni per
kasir untuk SO x_namlah_source_app=namlah-kasir. Marker x_namlah_rekap_move_id
di SO, analytic_distribution + x_namlah_role_code di account.move.line, accrual
insentif driver ke 2120, dan ambang approval Y-7 (namlah.journal_approval_limit,
default Rp 1.000.000): <= limit dipost ratu, > limit draft + mail.activity PIC.

Tidak ada auto-invoice per SO. QRIS/Xendit tetap dicatat saat webhook settle.

F3 — Mapping role -> akun Beranda lewat ir.config_parameter
`namlah.bills.role_accounts` (JSON, noupdate): tagihan kini dibaca dari
account.move.line berdasarkan kode akun + analytic koloni, bukan lagi menebak
dari move_type. Menambah cakupan UMKM/pedagang, surveyor, dan koperasi.
Helper P&L per koloni dipakai Ringkasan laba Beranda dan endpoint
`GET /api/beranda/pnl` di namlah_api.

F4 — Penutupan buku bulanan per koloni ke 3300 Laba Berjalan (dan ke 3200
Laba Ditahan setiap Desember), kunci idempotensi TUTUP-BULAN/TUTUP-TAHUN,
approval Y-7. PPN tetap nonaktif sampai 1 Jan 2027 (Y-5, akun 1145/2195
tidak pernah diaktifkan otomatis). Paket penyesuaian Koperasi/Yayasan M0–M3
hanya template/preview, belum dieksekusi (Y-2).

Integrasi OCA: modul `account_usability` (OCA/account-financial-tools)
menjadi dependency agar hierarki group accounting komuniti aktif —
`account.group_account_manager` meng-imply `group_account_user` (basic +
readonly). Seluruh jurnal/SO/invoice Namlah memakai model inti `account.move`
dan `sale.order`, sehingga langsung tampil di menu Accounting OCA tanpa
modul Enterprise `account_accountant`.
""",
    'author': 'Namlah',
    'license': 'AGPL-3',
    'depends': [
        'base', 'account', 'account_usability', 'product', 'namlah_core',
        'namlah_catalog',
    ],
    'data': [
        'data/analytic_plan.xml',
        # 'data/account_account.xml',  # TEMP WORKAROUND DB namlah: duplicate code 1100 conflicts with existing account; noupdate insufficient on upgrade.
        # 'data/product_category.xml',  # TEMP WORKAROUND DB namlah: depends on coa_* data above.
        # 'data/product_trip.xml',  # TEMP WORKAROUND DB namlah: depends on category_ojek.
        # 'data/journal.xml',  # TEMP WORKAROUND DB namlah: duplicate journal code RKAS.
        'data/config_parameter.xml',
        'data/mail_activity_type.xml',
        'data/ir_cron.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
}
