#!/usr/bin/env python3
r"""Seed aman F1 lanjutan: analytic shared, dimensi Produk, dan mapping akun kategori.

AMAN SECARA DEFAULT
-------------------
Tanpa --apply, skrip ini berjalan dalam satu transaksi lalu di-ROLLBACK. Jadi
semua ORM create/write benar-benar dieksekusi (supaya constraint Odoo teruji),
tetapi tidak ada satu baris pun yang tersimpan. Mode --apply baru commit, dan
mewajibkan --db eksplisit + --i-have-backup.

CARA PAKAI (disarankan: standalone, argumen CLI asli)
-----------------------------------------------------
  # 1) Dry-run penuh (default)
  python scripts/one-off/seed_analytic_f1.py --db namlah --dry-run

  # 2) Hanya cek satu bagian
  python scripts/one-off/seed_analytic_f1.py --db namlah --dry-run --scope koloni

  # 3) Eksekusi (setelah backup DB + filestore!)
  python scripts/one-off/seed_analytic_f1.py --db namlah --apply --i-have-backup

  # Opsi tambahan:
  #   --product-level       analytic + rule per SKU (~17.500 records, opt-in)
  #   --valuation           isi property_stock_valuation_account_id (1150)
  #   --product-limit 500   batasi jumlah SKU saat uji --product-level

Bisa juga dijalankan lewat odoo shell (argumen lewat env var):
  $env:NAMLAH_F1_ARGS='--dry-run --scope mapping'
  Get-Content scripts\one-off\seed_analytic_f1.py -Raw | `
    python "C:\Users\semua\odoo\venv\Scripts\python.exe" -m odoo shell `
      -c "C:\Users\semua\odoo\odoo.conf" -d namlah --no-http --log-level=warn

RUANG LINGKUP
-------------
- scope koloni  : analytic account koloni -> company_id=False + rule per partner
- scope kategori: plan "Produk" + analytic account per kategori + rule native
- scope mapping : akun pendapatan/beban (dan opsional valuasi) per kategori
- scope all     : ketiganya (default)

TIDAK melakukan: tulis analytic line, tulis jurnal, ubah status submission,
ubah nama/kategori produk, hapus data. x_namlah_role_code di account.move.line
tetap dipertahankan apa adanya.

CATATAN PENTING
---------------
Dokumen akuntansi menyatakan F1-F4 sudah live di produksi (21 Nov 2026),
sedangkan DB lokal `namlah` masih tertinggal (6 analytic account, 0 rule).
Konfirmasi DB target sebelum --apply.
"""

from __future__ import annotations

import argparse
import os
import re
import shlex
import sys
from collections import Counter

PLAN_KOLONI = 'Namlah Koloni'
PLAN_PRODUK = 'Produk'

ACC = {
    '4110': 'Penjualan Kasir / Agen',
    '4120': 'Pendapatan Jasa Kurir',
    '4130': 'Pendapatan Jasa Ojek/Angkutan',
    '4140': 'Pendapatan Komisi Jastip',
    '4150': 'Pendapatan Donasi',
    '4190': 'Pendapatan Lain',
    '4100': 'Penjualan Barang Koloni',
    '5100': 'HPP Barang Dagang',
    '5200': 'Beban Ongkir / Jasa Kirim',
    '5210': 'Beban BBM & Operasional Driver',
    '5600': 'Beban Program Donasi',
    '1150': 'Persediaan Barang Dagang',
}

# Urutan penting: keyword yang lebih spesifik diuji lebih dulu.
KEYWORD_MAP = [
    (('jastip', 'titip', 'eksternal'), '4140', '5200'),
    (('kurir', 'kirim', 'ongkir', 'ekspedisi', 'delivery'), '4120', '5200'),
    (('ojek', 'angkot', 'angkutan', 'transport', 'bbm'), '4130', '5210'),
    (('donasi', 'sedekah', 'zakat', 'wakaf', 'program'), '4150', '5600'),
    (('kasir', 'agen', 'retail'), '4110', '5100'),
    (('jasa', 'service', 'layanan'), '4120', '5200'),
]
SERVICE_WORDS = tuple(
    word for group in KEYWORD_MAP[:5] for word in group[0]
) + ('jasa', 'service', 'layanan')
FALLBACK_WORDS = ('lainnya', 'lain-lain', 'uncategorized', 'lain lain')


# ─────────────────────────────────────────────────────────────
# Bootstrap: standalone atau odoo shell
# ─────────────────────────────────────────────────────────────

def parse_args():
    if 'env' in globals():  # dijalankan lewat `odoo shell`
        raw = os.environ.get('NAMLAH_F1_ARGS', '--dry-run')
        return build_parser().parse_args(shlex.split(raw))
    return build_parser().parse_args()


def build_parser():
    p = argparse.ArgumentParser(description='Seed analytic + mapping F1 lanjutan Namlah')
    p.add_argument('--db', help='Nama database. Wajib saat --apply.')
    p.add_argument('--config', default=os.environ.get(
        'ODOO_CONF', r'C:\Users\semua\odoo\odoo.conf'), help='Path odoo.conf')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--dry-run', action='store_true', help='Default: rollback semua perubahan')
    mode.add_argument('--apply', action='store_true', help='Commit perubahan')
    p.add_argument('--i-have-backup', action='store_true',
                   help='Wajib saat --apply: konfirmasi backup DB + filestore sudah ada')
    p.add_argument('--scope', nargs='+', default=['all'],
                   choices=['all', 'koloni', 'kategori', 'mapping'])
    p.add_argument('--product-level', action='store_true',
                   help='Buat analytic account + rule per SKU (berat, ~17.5k record)')
    p.add_argument('--product-limit', type=int, default=0,
                   help='Batasi SKU saat uji --product-level (0 = semua)')
    p.add_argument('--valuation', action='store_true',
                   help='Isi akun valuasi stok 1150 untuk kategori barang')
    return p


def get_environment(args):
    if 'env' in globals():
        env = globals()['env']
        return env, env.cr, False

    source = os.environ.get('ODOO_SOURCE', r'C:\Users\semua\odoo\odoo-20.0.post20261111')
    if source not in sys.path:
        sys.path.insert(0, source)
    import odoo  # noqa: F401  (modul lain diimplit oleh odoo)
    import odoo.modules.registry  # noqa: F401  (mendaftarkan odoo.registry via Registry)
    from odoo.tools import config

    if not args.db:
        raise SystemExit('ERROR: --db wajib diisi saat dijalankan standalone.')
    config.parse_config(['-c', args.config, '-d', args.db, '--no-http'])
    registry = odoo.modules.registry.Registry(args.db)
    cr = registry.cursor()
    env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
    return env, cr, True


# ─────────────────────────────────────────────────────────────
# Helper
# ─────────────────────────────────────────────────────────────

class Report:
    def __init__(self):
        self.counts = Counter()
        self.notes = []
        self.blocks = []

    def add(self, key, n=1):
        self.counts[key] += n

    def note(self, text):
        if text not in self.notes:
            self.notes.append(text)

    def block(self, text):
        if text not in self.blocks:
            self.blocks.append(text)

    def dump(self, scope, apply, db):
        print('\n' + '=' * 72)
        print(f'RINGKASAN — db={db} — scope={",".join(scope)} — '
              f'mode={"APPLY (commit)" if apply else "DRY-RUN (rollback)"}')
        for key in sorted(self.counts):
            print(f'  {key:<34} {self.counts[key]:>7,}')
        for text in self.notes:
            print(f'  CATATAN: {text}')
        for text in self.blocks:
            print(f'  DILEWATI: {text}')


def get_plan(env, name, description, report):
    Plan = env['account.analytic.plan'].sudo()
    plan = Plan.search([('name', '=', name)], limit=1)
    if plan:
        return plan
    plan = Plan.create({'name': name, 'description': description})
    report.add('plan dibuat')
    return plan


def get_account(env, code, report):
    Account = env['account.account'].sudo()
    acc = Account.search([('code', '=', code)], limit=1)
    if not acc:
        report.block(f'akun CoA {code} ({ACC.get(code, "?")}) tidak ditemukan')
    return acc


def analytic_has_lines(env, account):
    """Cek analytic line lintas kolom plan dinamis Odoo 20 (x_planN_id)."""
    env.cr.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = 'account_analytic_line'
          AND column_name ~ '^x_plan[0-9]+_id$'
    """)
    columns = [row[0] for row in env.cr.fetchall()] + ['account_id']
    if not columns:
        return False
    where = ' OR '.join(f'{col} = %s' for col in columns)  # nama dari information_schema
    env.cr.execute(f'SELECT 1 FROM account_analytic_line WHERE {where} LIMIT 1',
                   [account.id] * len(columns))
    return bool(env.cr.fetchone())


def partner_for_shared(partner, report):
    """Analytic account shared (company_id=False) tidak boleh menaut partner
    yang company-specific — check_company Odoo akan menolak. Nama partner sudah
    disimpan di field name; relasi partner tetap ada di distribution rule."""
    if not partner:
        return None
    if partner.company_id:
        report.note(f'partner "{partner.name}" company-specific; tautan partner '
                    'pada analytic dilepas agar account bisa di-shared')
        return None
    return partner


def ensure_analytic(env, plan, code, name, partner=None, report=None):
    Analytic = env['account.analytic.account'].sudo()
    shared_partner = partner_for_shared(partner, report)
    rec = Analytic.search([('code', '=', code), ('plan_id', '=', plan.id)], limit=1)
    vals = {}
    if rec:
        if rec.company_id:
            if analytic_has_lines(env, rec):
                report.block(
                    f'analytic {code} tidak di-shared: sudah punya analytic line '
                    f'di company {rec.company_id.name}')
            else:
                vals['company_id'] = False
                report.add('analytic diubah jadi shared')
        wanted_partner = shared_partner.id if shared_partner else False
        if rec.partner_id.id != wanted_partner:
            vals['partner_id'] = wanted_partner
            report.add('analytic partner diperbarui')
        if not rec.active:
            vals['active'] = True
            report.add('analytic diaktifkan')
        if vals:
            rec.write(vals)
        return rec

    create_vals = {
        'name': (name or code)[:200],
        'code': code,
        'plan_id': plan.id,
        'company_id': False,
        'active': True,
    }
    if shared_partner:
        create_vals['partner_id'] = shared_partner.id
    rec = Analytic.create(create_vals)
    report.add('analytic dibuat')
    return rec


def upsert_rule(env, distribution, sequence, partner=None, product=None,
                category=None, report=None):
    """Native account.analytic.distribution.model — idempoten by kriteria + isi."""
    # _check_company_accounts() adalah constraint SQL: ia membaca company_id
    # analytic langsung dari DB. Perubahan company_id di atas harus di-flush
    # dulu, kalau tidak rule akan ditolak meski nilai di cache sudah False.
    env['account.analytic.account'].sudo().flush_model(['company_id'])
    Rule = env['account.analytic.distribution.model'].sudo()
    domain = [
        ('company_id', '=', False),
        ('partner_id', '=', partner.id if partner else False),
        ('product_id', '=', product.id if product else False),
        ('product_categ_id', '=', category.id if category else False),
    ]
    existing = Rule.search(domain)
    for rec in existing:
        if (rec.analytic_distribution or {}) == distribution:
            if rec.sequence != sequence:
                rec.write({'sequence': sequence})
                report.add('rule sequence diperbarui')
            return rec
    if existing:
        existing[0].write({'analytic_distribution': distribution, 'sequence': sequence})
        report.add('rule diperbarui')
        return existing[0]
    rec = Rule.create({
        'company_id': False,
        'analytic_distribution': distribution,
        'sequence': sequence,
        'partner_id': partner.id if partner else False,
        'product_id': product.id if product else False,
        'product_categ_id': category.id if category else False,
    })
    report.add('rule dibuat')
    return rec


def category_mapping(env, category, report):
    """Turunkan mapping dari nama kategori sendiri lalu lewat parent."""
    names = []
    cur = category
    seen = set()
    while cur and cur.id not in seen:
        seen.add(cur.id)
        names.append((cur.name or '').lower())
        cur = cur.parent_id
    haystack = ' '.join(names)

    for words, income, expense in KEYWORD_MAP:
        if any(word in haystack for word in words):
            return income, expense
    if any(word in haystack for word in FALLBACK_WORDS):
        return '4190', '5200'
    return '4100', '5100'


def is_service_category(category):
    names = []
    cur = category
    seen = set()
    while cur and cur.id not in seen:
        seen.add(cur.id)
        names.append((cur.name or '').lower())
        cur = cur.parent_id
    return any(word in ' '.join(names) for word in SERVICE_WORDS)


# ─────────────────────────────────────────────────────────────
# Scope implementations
# ─────────────────────────────────────────────────────────────

def seed_koloni(env, report):
    plan = get_plan(env, PLAN_KOLONI,
                    'Dimensi koloni Namlah — satu analytic account per x_namlah_koloni_code',
                    report)
    Partner = env['res.partner'].sudo()
    partners = Partner.search([
        '|', ('x_namlah_is_koloni', '=', True),
        ('x_namlah_koloni_code', '!=', False),
    ])
    codes = {}
    for partner in partners:
        code = (partner.x_namlah_koloni_code or '').strip()
        if not code:
            report.note(f'partner koloni tanpa kode: id={partner.id} '
                        f'"{partner.name}" (tidak dibuat analytic)')
            continue
        if code not in codes or partner.x_namlah_is_koloni:
            codes[code] = partner

    # Kode yang dipakai submission tapi belum punya partner koloni.
    subs = env['x_namlah.product.submission'].sudo()
    env.cr.execute('''
        SELECT DISTINCT x_koloni_code FROM x_namlah_product_submission
        WHERE x_koloni_code IS NOT NULL AND btrim(x_koloni_code) <> ''
    ''')
    for (code,) in env.cr.fetchall():
        code = code.strip()
        if code not in codes:
            codes[code] = None

    for code, partner in codes.items():
        analytic = ensure_analytic(env, plan, code,
                                   partner.name if partner else code,
                                   partner=partner, report=report)
        if analytic and analytic.company_id:
            continue  # sudah punya line lintas company → tidak bisa di-shared
        # Tanpa partner, rule akan menjadi fallback global: jangan dibuat.
        # Analytic account-nya tetap tersedia untuk dipakai eksplisit.
        if partner:
            upsert_rule(env, {str(analytic.id): 100}, 10,
                        partner=partner, report=report)
    report.add('kode koloni diproses', len(codes))


def seed_kategori(env, report, product_level=False, product_limit=0):
    plan = get_plan(env, PLAN_PRODUK,
                    'Dimensi produk Namlah — analytic per kategori (opsional per SKU)',
                    report)
    Category = env['product.category'].sudo()
    categories = Category.search([])

    fallback = ensure_analytic(env, plan, 'produk_lainnya',
                               'Produk — Tanpa Kategori / Lainnya', report=report)
    upsert_rule(env, {str(fallback.id): 100}, 100, report=report)

    for category in categories:
        analytic = ensure_analytic(
            env, plan, f'kategori_{category.id}',
            category.display_name or category.name, report=report)
        upsert_rule(env, {str(analytic.id): 100}, 20,
                    category=category, report=report)

    if product_level:
        kwargs = {'limit': product_limit} if product_limit else {}
        products = env['product.product'].sudo().search([], **kwargs)
        if len(products) > 1000:
            report.note(
                f'--product-level aktif: {len(products):,} SKU akan dibuatkan '
                'analytic + rule. Pertimbangkan kategori dulu (A8Decisions #7).')
        for product in products:
            analytic = ensure_analytic(
                env, plan, f'sku_{product.id}', product.name, report=report)
            upsert_rule(env, {str(analytic.id): 100}, 5,
                        product=product, report=report)

    report.add('kategori diproses', len(categories))


def seed_mapping(env, report, valuation=False):
    Category = env['product.category'].sudo()
    categories = Category.search([])
    cache = {}
    for code in set(ACC):
        cache[code] = get_account(env, code, report)
    missing = {code for code, acc in cache.items() if not acc}
    if missing:
        report.block(f'CoA belum lengkap, mapping dilewati untuk: {sorted(missing)}')
        return

    for category in categories:
        income, expense = category_mapping(env, category, report)
        vals = {
            'property_account_income_categ_id': cache[income].id,
            'property_account_expense_categ_id': cache[expense].id,
        }
        if valuation and not is_service_category(category) and \
                not any(w in (category.name or '').lower() for w in FALLBACK_WORDS):
            vals['property_stock_valuation_account_id'] = cache['1150'].id
        changed = {k: v for k, v in vals.items() if category[k].id != v}
        if changed:
            category.write(changed)
            report.add('kategori mapping ditulis')
    report.add('kategori mapping dicek', len(categories))


def show_context(env, report):
    env.cr.execute('''
        SELECT count(*) FILTER (WHERE t.categ_id IS NULL) AS tanpa_kategori,
               count(*) FILTER (WHERE c.name->>'en_US' = 'Lainnya') AS di_lainnya,
               count(*) FILTER (WHERE c.name->>'en_US' ~ '[/>]') AS nama_path
        FROM product_template t LEFT JOIN product_category c ON c.id = t.categ_id
    ''')
    row = env.cr.fetchone()
    report.note(f'produk tanpa kategori={row[0]}, di Lainnya={row[1]}, '
                f'kategori bernama path={row[2]} (pembersihan data terpisah)')
    env.cr.execute('''
        SELECT count(*) FROM x_namlah_product_submission
        WHERE x_koloni_code IS NULL OR btrim(x_koloni_code) = ''
    ''')
    report.note(f'submission tanpa kode koloni={env.cr.fetchone()[0]} '
                '(butuh keputusan owner)')


# ─────────────────────────────────────────────────────────────

def main():
    args = parse_args()
    apply = bool(args.apply)
    scope = args.scope
    if 'all' in scope:
        scope = ['koloni', 'kategori', 'mapping']

    env, cr, owned_cursor = get_environment(args)
    if apply and not args.i_have_backup:
        cr.rollback()
        if owned_cursor:
            cr.close()
        raise SystemExit('ERROR: --apply wajib disertai --i-have-backup '
                         '(backup DB + filestore). Tidak ada perubahan yang dibuat.')
    report = Report()
    try:
        print(f'DB target        : {env.cr.dbname}')
        print(f'Mode             : {"APPLY — AKAN MENULIS" if apply else "DRY-RUN — rollback di akhir"}')
        print(f'Scope            : {", ".join(scope)}')
        if apply:
            print('BACKUP           : pastikan dump DB + filestore sudah ada SEBELUM ini!')
        show_context(env, report)

        if 'koloni' in scope:
            seed_koloni(env, report)
        if 'kategori' in scope:
            seed_kategori(env, report, args.product_level, args.product_limit)
        if 'mapping' in scope:
            seed_mapping(env, report, args.valuation)

        report.dump(scope, apply, env.cr.dbname)
        if apply:
            cr.commit()
            print('\nCOMMITTED.')
        else:
            cr.rollback()
            print('\nROLLED BACK — tidak ada perubahan tersimpan.')
    except Exception:
        cr.rollback()
        print('\nERROR — transaksi di-rollback. Tidak ada perubahan tersimpan.')
        raise
    finally:
        if owned_cursor:
            cr.close()


if __name__ == '__main__' or 'env' in globals():
    main()
