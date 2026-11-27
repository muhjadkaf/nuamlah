"""Petakan akun CoA yang sudah ada ke XML-ID sebelum data XML dimuat.

Data lama di DB `nml` dibuat manual (tanpa external ID `namlah_accounting.coa_*`).
Saat modul di-upgrade, Odoo mencoba membuat ulang akun dengan kode yang sama
dan menolak karena kode akun wajib unik per perusahaan. Migration ini mencari
akun berdasarkan kode Company-1 lalu menautkan XML-ID yang diharapkan XML data,
sehingga `account_account.xml` meng-update record yang sudah ada.
"""

import re
from pathlib import Path

from odoo import SUPERUSER_ID, api

_DATA = Path(__file__).resolve().parents[2] / 'data'
_ACCOUNT_XML = _DATA / 'account_account.xml'
_JOURNAL_XML = _DATA / 'journal.xml'
_ACCOUNT_RECORD = re.compile(
    r'<record\s+id="(?P<xid>coa_\d+)"\s+model="account\.account">\s*'
    r'<field\s+name="code">(?P<code>\d+)</field>'
)
_JOURNAL_RECORD = re.compile(
    r'<record\s+id="(?P<xid>[^"]+)"\s+model="account\.journal">\s*'
    r'<field\s+name="name">[^<]+</field>\s*'
    r'<field\s+name="code">(?P<code>[^<]+)</field>'
)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    data = env['ir.model.data'].sudo()
    company_key = str(env.company.id)
    for match in _ACCOUNT_RECORD.finditer(_ACCOUNT_XML.read_text(encoding='utf-8')):
        xid, code = match.group('xid'), match.group('code')
        if data.search_count([('module', '=', 'namlah_accounting'), ('name', '=', xid)]):
            continue
        # Odoo 20 menyimpan kode per company di JSONB `code_store`,
        # bukan lagi kolom `company_id`.
        cr.execute("""
            SELECT id FROM account_account
             WHERE code_store ? %s AND code_store->>%s = %s
             ORDER BY id LIMIT 1
        """, (company_key, company_key, code))
        row = cr.fetchone()
        if not row:
            continue
        data.create({
            'module': 'namlah_accounting',
            'name': xid,
            'model': 'account.account',
            'res_id': row[0],
            'noupdate': False,
        })

    # Jurnal rekap/faktur juga sudah ada di DB lama tanpa XML-ID. Kode jurnal
    # unik per company, jadi petakan dulu supaya XML tidak menciptakan duplikat.
    for match in _JOURNAL_RECORD.finditer(_JOURNAL_XML.read_text(encoding='utf-8')):
        xid, code = match.group('xid'), match.group('code')
        if data.search_count([('module', '=', 'namlah_accounting'), ('name', '=', xid)]):
            continue
        cr.execute("""
            SELECT id FROM account_journal
             WHERE company_id = %s AND code = %s
             ORDER BY id LIMIT 1
        """, (env.company.id, code))
        row = cr.fetchone()
        if not row:
            continue
        data.create({
            'module': 'namlah_accounting',
            'name': xid,
            'model': 'account.journal',
            'res_id': row[0],
            'noupdate': False,
        })
