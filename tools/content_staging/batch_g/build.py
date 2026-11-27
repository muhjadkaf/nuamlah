#!/usr/bin/env python3
import json, os, zipfile, subprocess, tempfile, shutil, html, re, textwrap
from datetime import datetime
from pathlib import Path

BASE = Path("/home/mintbag/Desktop/NUAMLAH/tools/content_staging/batch_g")
CHROMIUM = "/usr/bin/chromium"
PDFINFO = "/usr/bin/pdfinfo"
SOFFICE = "/usr/bin/soffice"

def slug(s):
    return re.sub(r'[^a-zA-Z0-9]+','-', s).strip('-').lower()

def esc(s):
    return html.escape(str(s), quote=True)

def ensure_dir(p):
    Path(p).parent.mkdir(parents=True, exist_ok=True)

def make_cover(book, out_path):
    from PIL import Image, ImageDraw, ImageFont
    W,H = 1200,1800
    # color scheme by category-ish hash
    palettes = [
        ((20,60,90),(240,245,250),(200,170,80)),
        ((60,30,70),(245,240,248),(210,180,90)),
        ((30,70,50),(240,248,244),(200,170,80)),
        ((80,40,30),(250,244,240),(210,180,90)),
        ((25,45,75),(242,246,252),(190,165,75)),
        ((70,55,25),(252,248,240),(180,150,70)),
    ]
    bg, fg, accent = palettes[book['id'] % len(palettes)]
    img = Image.new('RGB',(W,H),bg)
    d = ImageDraw.Draw(img)
    # decorative borders
    d.rectangle([40,40,W-41,H-41], outline=accent, width=4)
    d.rectangle([60,60,W-61,H-61], outline=accent, width=2)
    # top accent bar
    d.rectangle([0,0,W,18], fill=accent)
    d.rectangle([0,H-18,W,H], fill=accent)
    # publisher
    def font(size, bold=False):
        paths = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        ]
        for p in paths:
            if os.path.exists(p):
                try: return ImageFont.truetype(p, size)
                except: pass
        return ImageFont.load_default()

    fp = font(34, True)
    fs = font(28, False)
    ft = font(64, True)
    fa = font(36, False)
    fsm = font(26, False)

    def wrap_text(text, fnt, max_w):
        words = text.split()
        lines=[]; cur=''
        for w in words:
            test = (cur+' '+w).strip()
            bbox = d.textbbox((0,0), test, font=fnt)
            if bbox[2]-bbox[0] <= max_w or not cur:
                cur=test
            else:
                lines.append(cur); cur=w
        if cur: lines.append(cur)
        return lines

    # publisher top
    pub = "PUSTAKA NUAMLAH"
    bb = d.textbbox((0,0), pub, font=fp)
    d.text(((W-(bb[2]-bb[0]))/2, 120), pub, font=fp, fill=accent)
    d.line([(200,180),(W-200,180)], fill=accent, width=2)

    # title
    title = book['name']
    lines = wrap_text(title, ft, W-160)
    # reduce font if too many lines
    tfont = ft
    if len(lines) > 6:
        tfont = font(52, True)
        lines = wrap_text(title, tfont, W-160)
    if len(lines) > 7:
        tfont = font(44, True)
        lines = wrap_text(title, tfont, W-160)
    y = 420
    for ln in lines:
        bb = d.textbbox((0,0), ln, font=tfont)
        d.text(((W-(bb[2]-bb[0]))/2, y), ln, font=tfont, fill=fg)
        y += (bb[3]-bb[1]) + 18

    # author
    y += 30
    d.line([(350,y),(W-350,y)], fill=accent, width=1)
    y += 30
    author = book['author']
    alines = wrap_text(author, fa, W-180)
    for ln in alines[:3]:
        bb = d.textbbox((0,0), ln, font=fa)
        d.text(((W-(bb[2]-bb[0]))/2, y), ln, font=fa, fill=fg)
        y += (bb[3]-bb[1]) + 12

    # year/lang
    meta = f"{book.get('year','')}  •  {book.get('lang','').upper()}"
    bb = d.textbbox((0,0), meta, font=fs)
    d.text(((W-(bb[2]-bb[0]))/2, H-320), meta, font=fs, fill=accent)

    # bottom publisher
    bb = d.textbbox((0,0), "Pustaka Namlah", font=fsm)
    d.text(((W-(bb[2]-bb[0]))/2, H-140), "Pustaka Namlah", font=fsm, fill=fg)
    tagline = "Koleksi Edukasi & Literasi"
    bb = d.textbbox((0,0), tagline, font=fsm)
    d.text(((W-(bb[2]-bb[0]))/2, H-105), tagline, font=fsm, fill=accent)

    img.save(out_path, 'JPEG', quality=92, optimize=True)


CSS = r'''
body { font-family: Georgia, "Times New Roman", serif; line-height: 1.7; margin: 1.2em; color: #222; }
h1,h2,h3 { font-family: "Helvetica Neue", Arial, sans-serif; color: #1a3a5a; line-height:1.3; }
h1 { font-size: 1.8em; margin-top: 0.5em; border-bottom: 2px solid #c9a84c; padding-bottom: .3em; }
h2 { font-size: 1.35em; margin-top: 1.4em; }
h3 { font-size: 1.1em; margin-top: 1.1em; }
p { margin: .7em 0; text-align: justify; }
blockquote { margin: .8em 1.2em; padding: .4em .8em; border-left: 3px solid #c9a84c; background:#f8f6f0; }
ul,ol { margin: .6em 0 .6em 1.4em; }
li { margin: .25em 0; }
.note { background:#f3f7fb; border:1px solid #cdd; padding:.7em; margin:1em 0; border-radius:4px; }
.footer { margin-top:2em; font-size:.85em; color:#555; border-top:1px solid #ccc; padding-top:.6em; }
'''

def xhtml_page(title, body, lang='en'):
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{esc(lang)}" xml:lang="{esc(lang)}">
<head>
  <meta charset="utf-8"/>
  <title>{esc(title)}</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
{body}
</body>
</html>'''

def build_epub(book, chapters, out_path):
    # chapters: list of {id,title,body_html}
    uid = f"urn:uuid:pustaka-namlah-{book['id']}"
    opf_items = ['    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
                 '    <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
                 '    <item id="css" href="style.css" media-type="text/css"/>',
                 '    <item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>']
    opf_spine = ['    <itemref idref="cover"/>']
    nav_items = ['      <li><a href="cover.xhtml">Cover</a></li>']
    ncx_nav = []
    for i,ch in enumerate(chapters, start=1):
        cid = ch.get("id") or f"ch{i:02d}"
        ch["_cid"] = cid
        opf_items.append(f'    <item id="{cid}" href="{cid}.xhtml" media-type="application/xhtml+xml"/>')
        opf_spine.append(f'    <itemref idref="{cid}"/>')
        nav_items.append(f'      <li><a href="{cid}.xhtml">{esc(ch["title"])}</a></li>')
        ncx_nav.append(f'''    <navPoint id="navPoint-{i+1}" playOrder="{i+1}">
      <navLabel><text>{esc(ch["title"])}</text></navLabel>
      <content src="{cid}.xhtml"/>
    </navPoint>''')

    cover_body = f'''<section epub:type="cover">
  <h1>{esc(book["name"])}</h1>
  <p><strong>{esc(book["author"])}</strong></p>
  <p>{esc(str(book.get("year","")))}</p>
  <p class="note">Diterbitkan oleh Pustaka Namlah untuk tujuan edukasi dan literasi.</p>
</section>'''
    cover_xhtml = xhtml_page(book['name'], cover_body, book.get('lang','en'))

    nav_body = f'''<nav epub:type="toc" id="toc">
  <h1>Daftar Isi</h1>
  <ol>
{chr(10).join(nav_items)}
  </ol>
</nav>'''
    nav_xhtml = xhtml_page('Daftar Isi', nav_body, book.get('lang','en'))

    opf = f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="bookid" version="3.0" xml:lang="{esc(book.get('lang','en'))}">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="bookid">{esc(uid)}</dc:identifier>
    <dc:title>{esc(book['name'])}</dc:title>
    <dc:creator>{esc(book['author'])}</dc:creator>
    <dc:language>{esc(book.get('lang','en'))}</dc:language>
    <dc:publisher>Pustaka Namlah</dc:publisher>
    <dc:date>{esc(str(book.get('year','')))}</dc:date>
    <dc:description>{esc(book.get('description',''))}</dc:description>
    <meta property="dcterms:modified">{datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')}</meta>
  </metadata>
  <manifest>
{chr(10).join(opf_items)}
  </manifest>
  <spine toc="ncx">
{chr(10).join(opf_spine)}
  </spine>
</package>'''

    ncx = f'''<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="{esc(uid)}"/>
    <meta name="dtb:depth" content="1"/>
    <meta name="dtb:totalPageCount" content="0"/>
    <meta name="dtb:maxPageNumber" content="0"/>
  </head>
  <docTitle><text>{esc(book['name'])}</text></docTitle>
  <navMap>
    <navPoint id="navPoint-1" playOrder="1">
      <navLabel><text>Cover</text></navLabel>
      <content src="cover.xhtml"/>
    </navPoint>
{chr(10).join(ncx_nav)}
  </navMap>
</ncx>'''

    container = '''<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>'''

    ensure_dir(out_path)
    with zipfile.ZipFile(out_path, 'w') as z:
        z.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml', container, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr('OEBPS/content.opf', opf, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr('OEBPS/nav.xhtml', nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr('OEBPS/toc.ncx', ncx, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr('OEBPS/style.css', CSS, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr('OEBPS/cover.xhtml', cover_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        for i,ch in enumerate(chapters, start=1):
            cid = ch.get("_cid") or ch.get("id") or f"ch{i:02d}"
            page = xhtml_page(ch['title'], ch['body_html'], book.get('lang','en'))
            z.writestr(f'OEBPS/{cid}.xhtml', page, compress_type=zipfile.ZIP_DEFLATED)

def build_pdf_html(book, chapters):
    body_parts = [f'''<div class="cover-page">
  <div class="pub">PUSTAKA NUAMLAH</div>
  <h1>{esc(book['name'])}</h1>
  <div class="author">{esc(book['author'])}</div>
  <div class="meta">{esc(str(book.get('year','')))} • {esc(book.get('lang','').upper())}</div>
  <div class="desc">{esc(book.get('description',''))}</div>
</div>
<div class="page-break"></div>
<div class="toc"><h2>Daftar Isi / Table of Contents</h2><ol>''']
    for ch in chapters:
        body_parts.append(f'<li>{esc(ch["title"])}</li>')
    body_parts.append('</ol></div><div class="page-break"></div>')
    for ch in chapters:
        body_parts.append(f'<section class="chapter">{ch["body_html"]}</section><div class="page-break"></div>')
    body = '\n'.join(body_parts)
    return f'''<!DOCTYPE html>
<html lang="{esc(book.get('lang','en'))}">
<head>
<meta charset="utf-8"/>
<title>{esc(book['name'])}</title>
<style>
@page {{ size: A5; margin: 20mm 16mm 20mm 16mm; }}
body {{ font-family: Georgia, "Times New Roman", serif; font-size: 11pt; line-height: 1.65; color:#222; }}
h1 {{ font-size: 22pt; color:#1a3a5a; margin:0 0 10mm 0; }}
h2 {{ font-size: 15pt; color:#1a3a5a; margin-top:1.2em; border-bottom:1px solid #c9a84c; padding-bottom:2px; }}
h3 {{ font-size: 12pt; color:#1a3a5a; margin-top:1em; }}
p {{ margin: .55em 0; text-align: justify; }}
blockquote {{ margin:.7em 1em; padding:.4em .8em; border-left:3px solid #c9a84c; background:#f8f6f0; }}
ul,ol {{ margin:.5em 0 .5em 1.3em; }} li {{ margin:.2em 0; }}
.note {{ background:#f3f7fb; border:1px solid #ccd; padding:.6em; margin:.8em 0; }}
.cover-page {{ text-align:center; padding-top:35mm; }}
.cover-page .pub {{ font-size:12pt; letter-spacing:2px; color:#8a6d1d; font-weight:bold; margin-bottom:18mm; }}
.cover-page .author {{ font-size:13pt; margin:8mm 0; color:#333; }}
.cover-page .meta {{ font-size:11pt; color:#666; margin-bottom:10mm; }}
.cover-page .desc {{ font-size:10.5pt; color:#444; max-width:110mm; margin:0 auto; text-align:center; }}
.page-break {{ page-break-after: always; }}
.toc ol {{ font-size:11pt; }}
.chapter {{ page-break-inside: auto; }}
.footer {{ margin-top:2em; font-size:9pt; color:#666; border-top:1px solid #ccc; padding-top:4px; }}
</style>
</head>
<body>
{body}
</body>
</html>'''

def build_pdf(book, chapters, out_path):
    html_content = build_pdf_html(book, chapters)
    with tempfile.TemporaryDirectory() as td:
        html_path = os.path.join(td, 'book.html')
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        cmd = [CHROMIUM, '--headless', '--no-sandbox', '--disable-gpu', '--print-to-pdf=' + out_path, '--no-pdf-header-footer', html_path]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if r.returncode != 0 or not os.path.exists(out_path):
            # fallback soffice - write odt-like html? easier to try soffice on html
            cmd2 = [SOFFICE, '--headless', '--norestore', '--convert-to', 'pdf', '--outdir', td, html_path]
            subprocess.run(cmd2, capture_output=True, text=True, timeout=120)
            cand = os.path.join(td, 'book.pdf')
            if os.path.exists(cand):
                shutil.copy(cand, out_path)
            else:
                raise RuntimeError(f'PDF generation failed: {r.stderr[-500:]}')

def pdf_page_count(path):
    try:
        r = subprocess.run([PDFINFO, path], capture_output=True, text=True, timeout=30)
        for line in r.stdout.splitlines():
            if line.startswith('Pages:'):
                return int(line.split(':')[1].strip())
    except Exception:
        pass
    return None

import importlib.util
spec = importlib.util.spec_from_file_location('content_data', str(BASE / 'content_data.py'))
content_data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(content_data)
BOOKS = content_data.BOOKS

def build_book(book_meta):
    bid = book_meta['id']
    entry = BOOKS.get(bid)
    if not entry:
        return {'id': bid, 'title': book_meta['name'], 'status': 'FAILED', 'error': 'No content'}
    chapters = entry['chapters']
    desc = entry.get('description', book_meta.get('name',''))
    book = dict(book_meta)
    book['description'] = desc
    # determine source/license
    is_original = book_meta['year'] >= 2026 or 'kompilasi' in book_meta['author'].lower() or 'original educational' in book_meta['author'].lower()
    if is_original:
        source = 'Original educational compilation by Pustaka Namlah / Tim Pustaka Namlah'
        license_str = 'All rights reserved by Pustaka Namlah (user licensed for Pustaka)'
    else:
        source = f"Based on public-domain work: {book_meta['name'].split(':')[0].strip()} by {book_meta['author'].split('(')[0].strip()}"
        license_str = 'Public domain source; this educational adaptation/guide is user-licensed for Pustaka Namlah'

    epub_path = str(BASE / f"{bid}.epub")
    pdf_path = str(BASE / f"{bid}.pdf")
    cover_path = str(BASE / f"{bid}.cover.jpg")

    try:
        make_cover(book, cover_path)
    except Exception as e:
        return {'id': bid, 'title': book_meta['name'], 'status': 'FAILED', 'error': f'cover: {e}'}
    try:
        build_epub(book, chapters, epub_path)
    except Exception as e:
        return {'id': bid, 'title': book_meta['name'], 'status': 'FAILED', 'error': f'epub: {e}'}
    try:
        build_pdf(book, chapters, pdf_path)
    except Exception as e:
        return {'id': bid, 'title': book_meta['name'], 'status': 'FAILED', 'error': f'pdf: {e}'}

    pages = pdf_page_count(pdf_path)
    manifest_entry = {
        'id': bid,
        'name': book_meta['name'],
        'author': book_meta['author'],
        'year': book_meta['year'],
        'isbn': book_meta.get('isbn',''),
        'description': desc,
        'language': book_meta.get('lang','en'),
        'source': source,
        'license': license_str,
        'page_count': pages if pages is not None else 0,
        'epub_path': epub_path,
        'pdf_path': pdf_path,
        'cover_path': cover_path,
    }
    return {'id': bid, 'title': book_meta['name'], 'pages': pages, 'status': 'OK', 'manifest': manifest_entry}

def main():
    with open(BASE / 'books.json','r',encoding='utf-8') as f:
        books = json.load(f)
    manifest = []
    results = []
    for b in books:
        print(f"Building {b['id']} {b['name']}...", flush=True)
        r = build_book(b)
        results.append(r)
        if r['status'] == 'OK':
            manifest.append(r['manifest'])
            print(f"  OK pages={r['pages']}", flush=True)
        else:
            print(f"  FAILED {r.get('error')}", flush=True)
    with open(BASE / 'manifest.json','w',encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    # summary
    print("\nSUMMARY")
    print(f"{'ID':<5} {'Pages':<6} {'Status':<8} Title")
    for r in results:
        print(f"{r['id']:<5} {str(r.get('pages','-')):<6} {r['status']:<8} {r['title']}")
    print(f"\nManifest: {BASE / 'manifest.json'} ({len(manifest)} entries)")

if __name__ == '__main__':
    main()
