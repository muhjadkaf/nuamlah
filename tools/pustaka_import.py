#!/usr/bin/env python3
"""Bulk import legal/open-access ebooks into Namlah Pustaka (Odoo nml).

Usage inside Odoo shell:
  cd /home/mintbag/odoo-dev/odoo-20.0.post20261114
  PYTHONPATH=. /home/mintbag/odoo-dev/venv/bin/python -m odoo shell \
    -c /home/mintbag/odoo-dev/odoo-nml.conf -d nml --no-http < /path/to/script.py

Or import this module's helpers from a script run by odoo shell.
"""
import base64, io, zipfile, html, uuid, json

def make_epub(title, author, chapters, lang='en'):
    uid = str(uuid.uuid4())
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml', '''<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>''')
        manifest = ''.join(f'<item id="ch{i}" href="ch{i}.xhtml" media-type="application/xhtml+xml"/>' for i in range(len(chapters)))
        spine = ''.join(f'<itemref idref="ch{i}"/>' for i in range(len(chapters)))
        z.writestr('OEBPS/content.opf', f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="uid" version="3.0">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="uid">{uid}</dc:identifier>
    <dc:title>{html.escape(title)}</dc:title>
    <dc:creator>{html.escape(author)}</dc:creator>
    <dc:language>{lang}</dc:language>
  </metadata>
  <manifest>
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
    {manifest}
  </manifest>
  <spine>{spine}</spine>
</package>''')
        nav_items = ''.join(f'<li><a href="ch{i}.xhtml">{html.escape(h)}</a></li>' for i,(h,_) in enumerate(chapters))
        z.writestr('OEBPS/nav.xhtml', f'''<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head><title>Nav</title></head><body><nav epub:type="toc"><ol>{nav_items}</ol></nav></body></html>''')
        for i,(h,body) in enumerate(chapters):
            z.writestr(f'OEBPS/ch{i}.xhtml', f'''<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>{html.escape(h)}</title></head>
<body><h1>{html.escape(h)}</h1>{body}</body></html>''')
    return buf.getvalue()

def import_books(env, books, dry_run=False):
    Cat = env['x_namlah.ebook.category']
    Book = env['x_namlah.ebook']
    cat_map = {c.name: c.id for c in Cat.search([])}
    ok = skip = fail = 0
    errors = []
    for i, b in enumerate(books, 1):
        title = b['title']
        if Book.search([('name', '=', title)], limit=1):
            skip += 1
            print(f'SKIP {i} {title}')
            continue
        try:
            data = b.get('epub_bytes') or make_epub(title, b.get('author',''), b.get('chapters',[]), b.get('lang','en'))
            vals = {
                'name': title,
                'x_author': b.get('author', ''),
                'x_year': max(0, int(b.get('year', 0))),
                'x_language': b.get('lang','en') if b.get('lang','en') in ('id','ar','en','jv','su') else 'en',
                'x_category_id': cat_map.get(b.get('cat',''), False),
                'x_access': b.get('access','public'),
                'x_published': bool(b.get('published', True)),
                'x_file_epub': base64.b64encode(data).decode('ascii'),
                'x_file_epub_name': f"{title[:60].replace(' ','_')}.epub",
                'x_description': f"<p>{b.get('desc') or title}</p>",
            }
            for key, field in (
                ('source', 'x_source'),
                ('source_url', 'x_source_url'),
                ('license', 'x_license'),
                ('license_url', 'x_license_url'),
            ):
                if key in b:
                    vals[field] = b.get(key) or ''
            if dry_run:
                print(f'DRY {i} {title}')
                ok += 1
                continue
            Book.create(vals)
            env.cr.commit()
            ok += 1
            print(f'OK {i} {title} ({len(data)} bytes)')
        except Exception as e:
            env.cr.rollback()
            fail += 1
            msg = f'ERR {i} {title}: {e}'
            errors.append(msg)
            print(msg)
    print(f'DONE ok={ok} skip={skip} fail={fail} total={len(books)}')
    return {'ok': ok, 'skip': skip, 'fail': fail, 'errors': errors}
