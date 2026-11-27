#!/usr/bin/env python3
"""Import completed ebook content from staging manifests into Odoo nml DB.

Usage from Odoo shell:
  exec(open('/home/mintbag/Desktop/NUAMLAH/tools/pustaka_import_content.py').read(), globals())
  stats = run(env, manifests=[...])  # or run(env) for default batch_a/b/c
"""
from __future__ import annotations
import base64, json, os, subprocess, mimetypes
from pathlib import Path

DEFAULT_MANIFESTS = [
    '/home/mintbag/Desktop/NUAMLAH/tools/content_staging/batch_a/manifest.json',
    '/home/mintbag/Desktop/NUAMLAH/tools/content_staging/batch_b/manifest.json',
    '/home/mintbag/Desktop/NUAMLAH/tools/content_staging/batch_c/manifest.json',
]

def _read_bytes(path):
    p = Path(path)
    return p.read_bytes() if p.exists() else None

def _pdf_pages(path):
    try:
        out = subprocess.check_output(['pdfinfo', str(path)], text=True, stderr=subprocess.DEVNULL, timeout=30)
        for line in out.splitlines():
            if line.startswith('Pages:'):
                return int(line.split(':',1)[1].strip())
    except Exception:
        pass
    return 0

def _set_binary(env, rec, field, data, filename, mimetype=None):
    if not data:
        return False
    mt = mimetype or mimetypes.guess_type(filename or '')[0] or 'application/octet-stream'
    # Odoo 20 binary: write base64 bytes via ORM on the field works for binary fields stored as attachment
    rec.sudo().write({field: base64.b64encode(data).decode('ascii')})
    # set filename if the model has corresponding *_name/filename field
    name_field = field + '_name'
    if name_field in rec._fields:
        rec.sudo().write({name_field: filename})
    elif field == 'x_file_epub' and 'x_file_epub_name' in rec._fields:
        rec.sudo().write({'x_file_epub_name': filename})
    elif field == 'x_file_pdf' and 'x_file_pdf_name' in rec._fields:
        rec.sudo().write({'x_file_pdf_name': filename})
    return True

def run(env, manifests=None, ids=None, dry_run=False):
    manifests = manifests or DEFAULT_MANIFESTS
    stats = {'books':0,'cover':0,'epub':0,'pdf':0,'meta':0,'page_count':0,'missing':0,'errors':[]}
    Book = env['x_namlah.ebook'].sudo()
    for mpath in manifests:
        mp = Path(mpath)
        if not mp.exists():
            stats['errors'].append(f'missing manifest: {mp}')
            continue
        entries = json.loads(mp.read_text())
        for e in entries:
            bid = int(e['id'])
            if ids and bid not in ids:
                continue
            rec = Book.browse(bid)
            if not rec.exists():
                stats['missing'] += 1
                stats['errors'].append(f'book {bid} not found')
                continue
            try:
                vals = {}
                for src, dst in [('name','name'),('author','x_author'),('isbn','x_isbn'),('year','x_year'),
                                 ('description','x_description'),('language','x_language'),('source','x_source'),
                                 ('license','x_license'),('publisher','x_publisher')]:
                    v = e.get(src)
                    if v and dst in rec._fields:
                        cur = rec[dst]
                        # don't overwrite good existing metadata except description/source/license if empty or we have better
                        if dst in ('x_description','x_source','x_license','x_publisher') and not cur and v:
                            vals[dst] = v
                        elif dst == 'name' and v and cur != v:
                            pass  # keep existing name
                        elif dst in ('x_author','x_isbn','x_year','x_language') and v and not cur:
                            vals[dst] = v
                if vals and not dry_run:
                    rec.write(vals)
                    stats['meta'] += 1
                # cover
                cover = _read_bytes(e.get('cover_path'))
                if cover and not dry_run:
                    rec.write({'x_cover': base64.b64encode(cover).decode('ascii')})
                    stats['cover'] += 1
                # epub
                epub = _read_bytes(e.get('epub_path'))
                if epub and not dry_run:
                    epub_name = Path(e['epub_path']).name
                    rec.write({'x_file_epub': base64.b64encode(epub).decode('ascii'), 'x_file_epub_name': epub_name})
                    stats['epub'] += 1
                # pdf
                pdf = _read_bytes(e.get('pdf_path'))
                if pdf and not dry_run:
                    pdf_name = Path(e['pdf_path']).name
                    rec.write({'x_file_pdf': base64.b64encode(pdf).decode('ascii'), 'x_file_pdf_name': pdf_name})
                    stats['pdf'] += 1
                # page count
                pdf_path = e.get('pdf_path')
                pages = _pdf_pages(pdf_path) if pdf_path else 0
                if not pages:
                    pages = int(e.get('page_count') or 0)
                if pages > 0 and not dry_run:
                    rec.write({'x_page_count': pages})
                    stats['page_count'] += 1
                if not dry_run:
                    env.cr.commit()
                stats['books'] += 1
                print('OK', bid, rec.name[:50], 'pages=', pages)
            except Exception as ex:
                env.cr.rollback()
                stats['errors'].append(f'{bid}: {ex}')
                print('ERR', bid, ex)
    return stats
