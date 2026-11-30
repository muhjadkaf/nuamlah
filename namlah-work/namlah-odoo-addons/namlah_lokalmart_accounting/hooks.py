"""Post-init hook untuk template accounting Lokalmart pasca reset produksi.

Semua fungsi di sini idempoten: aman dijalankan ulang dengan
`-i namlah_lokalmart_accounting` maupun `-u namlah_lokalmart_accounting`.
"""
import logging

from odoo import Command

_logger = logging.getLogger(__name__)

# (code, name, account_type, reconcile, active)
NAMLAH_ACCOUNTS = [
    ('1100', 'Kas Kecil Koloni', 'asset_cash', False, True),
    ('1110', 'Bank', 'asset_cash', True, True),
    ('1120', 'Piutang Usaha — Pembeli', 'asset_receivable', True, True),
    ('1130', 'Piutang Kasir / Agen', 'asset_current', True, True),
    ('1140', 'Piutang Jasa Driver/Kurir', 'asset_current', True, True),
    ('1145', 'PPN Masukan (aktif 1 Jan 2027)', 'asset_current', False, False),
    ('1150', 'Persediaan Barang Dagang', 'asset_current', False, True),
    ('1160', 'Uang Muka Supplier', 'asset_prepayments', False, True),
    ('1190', 'Aset Lancar Lain', 'asset_current', False, True),
    ('1500', 'Aset Tetap', 'asset_fixed', False, True),
    ('2100', 'Utang Usaha — Supplier/UMKM', 'liability_payable', True, True),
    ('2110', 'Utang Setoran Kasir', 'liability_current', True, True),
    ('2120', 'Utang Insentif Driver/Kurir', 'liability_current', True, True),
    ('2130', 'Uang Muka Pelanggan', 'liability_current', False, True),
    ('2140', 'Liabilitas E-Wallet Namlah', 'liability_current', True, True),
    ('2190', 'Utang Pajak', 'liability_current', False, True),
    ('2195', 'PPN Keluar (aktif 1 Jan 2027)', 'liability_current', False, False),
    ('2200', 'Liabilitas Donasi Terikat', 'liability_current', False, True),
    ('3100', 'Modal Namlah Institute / Koperasi-Yayasan', 'equity', False, True),
    ('3200', 'Laba Ditahan', 'equity_retained', False, True),
    ('3300', 'Laba Berjalan', 'equity_unaffected', False, True),
    ('3400', 'Prive / Penarikan Ratu', 'equity', False, True),
    ('4100', 'Penjualan Barang Koloni', 'income', False, True),
    ('4110', 'Penjualan Kasir / Agen', 'income', False, True),
    ('4120', 'Pendapatan Jasa Kurir', 'income', False, True),
    ('4130', 'Pendapatan Jasa Ojek/Angkutan', 'income', False, True),
    ('4140', 'Pendapatan Komisi Jastip', 'income', False, True),
    ('4150', 'Pendapatan Donasi', 'income', False, True),
    ('4190', 'Pendapatan Lain', 'income_other', False, True),
    ('5100', 'HPP Barang Dagang', 'expense_direct_cost', False, True),
    ('5200', 'Beban Ongkir / Jasa Kirim', 'expense', False, True),
    ('5210', 'Beban BBM & Operasional Driver', 'expense', False, True),
    ('5300', 'Beban Promosi Koloni', 'expense', False, True),
    ('5400', 'Beban Insentif Kasir / Ratu', 'expense', False, True),
    ('5500', 'Beban Operasional Koloni', 'expense', False, True),
    ('5600', 'Beban Program Donasi', 'expense', False, True),
    ('5900', 'Beban Lain', 'expense_other', False, True),
]

JOURNALS = [
    ('INV', 'Faktur Namlah / Lokalmart', 'sale'),
    ('RKAS', 'Rekap Kasir Namlah', 'general'),
]

# root -> (akun pendapatan, akun beban, [subkategori])
TAXONOMY = {
    'Seluruh Produk': ('4100', '5100', []),
    'Komoditas': ('4100', '5100', [
        'Pet Foods & Hewan', 'Tekstil & Kain', 'Logam & Konstruksi',
        'Komoditas Lainnya',
    ]),
    'Makanan & Minuman': ('4100', '5100', [
        'Makanan Ringan', 'Minuman Ringan', 'Susu & Olahan Susu',
        'Kopi & Teh', 'Roti, Selai & Sereal', 'Permen & Cokelat',
    ]),
    'Dapur & Bahan Masakan': ('4100', '5100', [
        'Beras & Serealia', 'Minyak Masak', 'Bumbu & Pelengkap',
        'Mie & Bihun', 'Tepung & Bahan Kue', 'Keju & Mentega',
    ]),
    'Segar & Beku': ('4100', '5100', [
        'Buah', 'Sayur', 'Daging & Olahan', 'Ikan & Seafood',
        'Telur', 'Makanan Beku', 'Es Krim', 'Makanan Siap Saji',
        'Tempe & Tahu',
    ]),
    'Rumah Tangga': ('4100', '5100', [
        'Pembersih & Perawatan', 'Tisu', 'Penyimpanan & Organizer',
        'Alat Makan & Minum', 'Dapur & Masak', 'Lampu & Listrik',
        'Furnitur & Dekorasi', 'Alat Tidur',
    ]),
    'Personal Care': ('4100', '5100', [
        'Sabun & Sampo', 'Perawatan Wajah', 'Perawatan Rambut',
        'Perawatan Tubuh', 'Riasan Wajah & Tubuh', 'Perawatan Pria',
        'Perawatan Gigi & Mulut', 'Parfum & Cologne',
    ]),
    'Kesehatan': ('4100', '5100', [
        'Obat-Obatan', 'Vitamin & Suplemen', 'Alat Kesehatan',
        'Produk Higienis', 'Masker Kesehatan',
    ]),
    'Ibu & Anak': ('4100', '5100', [
        'Popok Bayi & Anak', 'Susu Formula', 'Bubur & Makanan Bayi',
        'Perlengkapan Mandi Anak', 'Perlengkapan Makan Anak',
        'Kebutuhan Ibu Hamil & Menyusui',
    ]),
    'Lifestyle & ATK': ('4100', '5100', [
        'Mainan & Hiburan', 'Buku & Kertas', 'Alat Tulis',
        'Amplop & Materai', 'Gift', 'Perlengkapan Kantor & Sekolah',
    ]),
    'Otomotif & Elektronik': ('4100', '5100', [
        'Pembersih Mobil & Motor', 'Pengharum Mobil',
        'Perawatan Mobil & Motor', 'Elektronik', 'Kompor & Regulator',
        'Timbangan', 'Speaker',
    ]),
    'Jasa & Digital': ('4120', '5210', [
        'Jasa Ojek / Angkutan', 'Jasa Kurir', 'Jastip',
        'E-Wallet & Gift Card', 'Donasi',
    ]),
}

KOLONI_CODES = ['KOLONI_PUSAT', 'KOLONI_KALIWATES', 'KOLONI_LOCALPILOT']
CHANNEL_CODES = [
    'LM-KASIR', 'LM-ONLINE', 'LM-JASTIP', 'LM-OJEK', 'LM-KURIR', 'LM-DONASI',
]


def _companies(env):
    return env['res.company'].sudo().search([('id', 'in', [1, 2])])


def _bind_company_xmlid(env, company, name):
    Data = env['ir.model.data'].sudo()
    if not Data.search_count([
        ('module', '=', 'namlah_lokalmart_accounting'), ('name', '=', name),
    ]):
        Data.create({
            'module': 'namlah_lokalmart_accounting',
            'name': name,
            'model': 'res.company',
            'res_id': company.id,
            'noupdate': True,
        })


def _ensure_chart_template(env, company):
    Account = env['account.account'].sudo()
    # Akun lokal Indonesia memakai kode 8 digit; akun overlay namlah 4 digit.
    if Account.search_count([
        ('code', '=', '11110001'), ('company_ids', 'in', [company.id]),
    ]):
        return False
    _logger.info('Lokalmart: memuat chart template id untuk company %s', company.id)
    env['account.chart.template'].sudo().try_loading('id', company)
    return True


def _accounts_shared(env, root_company):
    """Satu set akun namlah untuk company 1 dan 2.

    Odoo 20 menyimpan kode per company lewat ``code_mapping_ids``. Akun cukup
    dimiliki company root agar terlihat di company anak; membuat akun terpisah
    dengan kode yang sama akan ditolak karena kode harus unik dalam hierarki.
    """
    Account = env['account.account'].sudo().with_context(
        skip_auto_account_journal_creation=True,
        allowed_company_ids=[1, 2],
    )
    result = {}
    for code, name, account_type, reconcile, active in NAMLAH_ACCOUNTS:
        acc = Account.with_context(active_test=False).search(
            [('code', '=', code)], limit=1)
        vals = {
            'code': code,
            'name': name,
            'account_type': account_type,
            'reconcile': reconcile,
            'active': active,
            'company_ids': [Command.set([root_company.id])],
        }
        if acc:
            acc.with_company(root_company).write(vals)
        else:
            acc = Account.create(vals)
        result[code] = acc
    return result


def _ensure_journals(env, company):
    Journal = env['account.journal'].sudo()
    for code, name, jtype in JOURNALS:
        journal = Journal.search([
            ('code', '=', code), ('company_id', '=', company.id),
        ], limit=1)
        if not journal:
            Journal.create({
                'name': name, 'code': code, 'type': jtype,
                'company_id': company.id,
            })


def _ensure_plan(env, name, description):
    Plan = env['account.analytic.plan'].sudo()
    plan = Plan.search([('name', '=', name)], limit=1)
    if not plan:
        plan = Plan.create({'name': name, 'description': description})
    return plan


def _ensure_analytic(env, code, name, plan, company=False):
    Analytic = env['account.analytic.account'].sudo()
    acc = Analytic.search([('code', '=', code), ('plan_id', '=', plan.id)], limit=1)
    vals = {'name': name, 'plan_id': plan.id, 'company_id': company.id if company else False, 'active': True}
    if acc:
        if any(acc[f] != v for f, v in vals.items()):
            acc.write(vals)
        return acc
    return Analytic.create(dict(vals, code=code))


def _ensure_analytics(env):
    koloni = _ensure_plan(
        env, 'Namlah Koloni',
        'Dimensi koloni Namlah — satu analytic account per x_namlah_koloni_code',
    )
    entity = _ensure_plan(
        env, 'LokalMart Entity',
        'Dimensi entitas/badan hukum untuk konsolidasi multi-company',
    )
    channel = _ensure_plan(
        env, 'LokalMart Channel',
        'Dimensi kanal transaksi Lokalmart (kasir, online, jastip, ojek, kurir, donasi)',
    )
    for code in KOLONI_CODES:
        _ensure_analytic(env, code, code.replace('_', ' ').title(), koloni)
    _ensure_analytic(env, 'LM-NI', 'Namlah Institute', entity, env['res.company'].sudo().browse(1))
    _ensure_analytic(env, 'LM-LKB', 'PT Lokal Karya Bakti', entity, env['res.company'].sudo().browse(2))
    for code in CHANNEL_CODES:
        _ensure_analytic(env, code, code, channel)


def _ensure_taxonomy(env, accounts):
    Category = env['product.category'].sudo()
    for root, (income_code, expense_code, subs) in TAXONOMY.items():
        parent = Category.search([('name', '=', root), ('parent_id', '=', False)], limit=1)
        if not parent:
            parent = Category.create({'name': root})
        for cid in [1, 2]:
            parent.with_company(cid).write({
                'property_account_income_categ_id': accounts[income_code].id,
                'property_account_expense_categ_id': accounts[expense_code].id,
            })
        for sub in subs:
            child = Category.search([('name', '=', sub), ('parent_id', '=', parent.id)], limit=1)
            if not child:
                child = Category.create({'name': sub, 'parent_id': parent.id})
            for cid in [1, 2]:
                child.with_company(cid).write({
                    'property_account_income_categ_id': accounts[income_code].id,
                    'property_account_expense_categ_id': accounts[expense_code].id,
                })


def _ensure_partner_properties(env, accounts):
    Partner = env['res.partner'].sudo()
    receivable = accounts['1120'].sudo()
    payable = accounts['2100'].sudo()
    allowed_companies = set(receivable.company_ids.ids) & set(payable.company_ids.ids)
    for cid in [1, 2]:
        if cid not in allowed_companies:
            _logger.warning(
                'Lokalmart: lewati property partner company %s (akun 1120/2100 '
                'tidak tersedia untuk company ini)', cid)
            continue
        partners = Partner.with_company(cid).search([('company_id', '=', cid)])
        partners.with_company(cid).write({
            'property_account_receivable_id': receivable.id,
            'property_account_payable_id': payable.id,
        })


def post_init_hook(env):
    companies = _companies(env)
    company2 = companies.filtered(lambda c: c.id == 2)[:1]
    if company2:
        _bind_company_xmlid(env, company2, 'company_lkb')

    for company in companies:
        _ensure_chart_template(env, company)
        _ensure_journals(env, company)

    root_company = companies.filtered(lambda c: c.id == 1)[:1] or companies[:1]
    accounts = _accounts_shared(env, root_company)
    _ensure_analytics(env)
    _ensure_taxonomy(env, accounts)
    _ensure_partner_properties(env, accounts)
    _logger.info('Lokalmart accounting template siap untuk company %s', companies.ids)
