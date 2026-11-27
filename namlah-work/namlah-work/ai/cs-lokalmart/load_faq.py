#!/usr/bin/env python3
"""Seed FAQ CS LokalMart ke model Odoo `x_namlah.telegram.faq` (idempoten by `question`).

Pakai:
  set ODOO_URL=http://127.0.0.1:8069
  set ODOO_DB=namlah
  set ODOO_USER=admin
  set ODOO_PASSWORD=...        # password admin Odoo (JANGAN commit)
  python load_faq.py                     # dry-run (hanya menampilkan)
  python load_faq.py --apply             # tulis ke Odoo
"""
import csv
import os
import sys
import xmlrpc.client

HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, 'faq_seed.csv')
MODEL = 'x_namlah.telegram.faq'


def main():
    apply = '--apply' in sys.argv
    url = os.environ.get('ODOO_URL', 'http://127.0.0.1:8069').rstrip('/')
    db = os.environ.get('ODOO_DB', 'namlah')
    user = os.environ.get('ODOO_USER', 'admin')
    password = os.environ.get('ODOO_PASSWORD', '')

    with open(CSV_PATH, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    print(f'{len(rows)} entri FAQ di {CSV_PATH}')

    if not apply:
        for r in rows:
            print(f"  [{r['sequence']:>3}] {r['question']}")
        print('\nDry-run. Tambahkan --apply untuk menulis ke Odoo.')
        return

    if not password:
        sys.exit('ODOO_PASSWORD belum di-set.')
    common = xmlrpc.client.ServerProxy(f'{url}/xmlrpc/2/common')
    uid = common.authenticate(db, user, password, {})
    if not uid:
        sys.exit('Autentikasi Odoo gagal — cek ODOO_URL/ODOO_DB/ODOO_USER/ODOO_PASSWORD.')
    models = xmlrpc.client.ServerProxy(f'{url}/xmlrpc/2/object')

    created = updated = 0
    for r in rows:
        vals = {
            'sequence': int(r['sequence'] or 10),
            'question': r['question'].strip(),
            'answer': r['answer'].strip(),
            'keyword': (r.get('keyword') or '').strip(),
            'active': True,
        }
        ids = models.execute_kw(db, uid, password, MODEL, 'search', [[('question', '=', vals['question'])]], {'limit': 1})
        if ids:
            models.execute_kw(db, uid, password, MODEL, 'write', [ids, vals])
            updated += 1
        else:
            models.execute_kw(db, uid, password, MODEL, 'create', [vals])
            created += 1
    print(f'Selesai: {created} dibuat, {updated} diperbarui.')


if __name__ == '__main__':
    main()
