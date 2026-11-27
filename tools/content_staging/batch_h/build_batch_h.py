#!/usr/bin/env python3
import json, os, re, zipfile, subprocess, tempfile, shutil, textwrap, html
from pathlib import Path
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

BASE = Path('/home/mintbag/Desktop/NUAMLAH/tools/content_staging/batch_h')
BOOKS_JSON = BASE / 'books.json'
MANIFEST_PATH = BASE / 'manifest.json'

def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

def ensure_dir(p):
    Path(p).parent.mkdir(parents=True, exist_ok=True)

def xhtml_escape(s):
    return html.escape(s, quote=True)

def para_html(text):
    parts = [p.strip() for p in re.split(r'\n\s*\n', text.strip()) if p.strip()]
    out = []
    for p in parts:
        if p.startswith('<'):
            out.append(p)
        else:
            out.append('<p>' + xhtml_escape(p).replace('\n', '<br/>') + '</p>')
    return '\n'.join(out)

CSS = '''
body { font-family: Georgia, "Times New Roman", serif; line-height: 1.6; margin: 5%; color: #222; }
h1,h2,h3 { font-family: Arial, Helvetica, sans-serif; color: #1a3a5c; line-height: 1.3; }
h1 { font-size: 1.8em; margin-top: 0; border-bottom: 2px solid #c9a227; padding-bottom: 0.3em; }
h2 { font-size: 1.3em; margin-top: 1.5em; }
h3 { font-size: 1.1em; margin-top: 1.2em; }
p { margin: 0.8em 0; text-align: justify; }
blockquote { margin: 1em 1.5em; padding: 0.5em 1em; border-left: 3px solid #c9a227; background: #faf8f0; font-style: italic; }
ul,ol { margin: 0.8em 0 0.8em 1.5em; }
li { margin: 0.3em 0; }
.cover { text-align: center; margin-top: 20%; }
.cover h1 { border: none; font-size: 2em; }
.cover .author { font-size: 1.2em; color: #444; margin-top: 1em; }
.cover .publisher { margin-top: 3em; font-size: 0.95em; color: #666; letter-spacing: 0.1em; }
.note { font-size: 0.9em; color: #555; background: #f5f5f5; padding: 0.8em; border-radius: 4px; }
'''

def build_epub(book, chapters, out_path):
    book_id = f"pustaka-namlah-{book['id']}"
    title = book['name']
    author = book['author']
    lang = book.get('lang','id')
    year = str(book.get('year',''))
    desc = book.get('description','')
    ensure_dir(out_path)
    if os.path.exists(out_path):
        os.remove(out_path)
    with zipfile.ZipFile(out_path, 'w') as z:
        z.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml', '''<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>''')
        z.writestr('OEBPS/style.css', CSS)
        # title page
        title_xhtml = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="{lang}">
<head><title>{xhtml_escape(title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body><div class="cover">
<h1>{xhtml_escape(title)}</h1>
<p class="author">{xhtml_escape(author)}</p>
<p class="publisher">PUSTAKA NUAMLAH</p>
</div></body></html>'''
        z.writestr('OEBPS/title.xhtml', title_xhtml)

        manifest_items = [
            '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
            '<item id="css" href="style.css" media-type="text/css"/>',
            '<item id="titlepage" href="title.xhtml" media-type="application/xhtml+xml"/>',
        ]
        spine_items = ['<itemref idref="titlepage"/>']
        nav_items = [f'<li><a href="title.xhtml">Halaman Judul</a></li>' if lang=='id' else f'<li><a href="title.xhtml">Title Page</a></li>']

        for i, ch in enumerate(chapters, 1):
            fname = f'chapter{i}.xhtml'
            ch_title = ch['title']
            body = para_html(ch['content'])
            ch_xhtml = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="{lang}">
<head><title>{xhtml_escape(ch_title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<h1>{xhtml_escape(ch_title)}</h1>
{body}
</body></html>'''
            z.writestr(f'OEBPS/{fname}', ch_xhtml)
            item_id = f'ch{i}'
            manifest_items.append(f'<item id="{item_id}" href="{fname}" media-type="application/xhtml+xml"/>')
            spine_items.append(f'<itemref idref="{item_id}"/>')
            nav_items.append(f'<li><a href="{fname}">{xhtml_escape(ch_title)}</a></li>')

        nav_xhtml = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="{lang}">
<head><title>Navigation</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<nav epub:type="toc" id="toc"><h1>{"Daftar Isi" if lang=="id" else "Table of Contents"}</h1><ol>
{''.join(nav_items)}
</ol></nav>
</body></html>'''
        z.writestr('OEBPS/nav.xhtml', nav_xhtml)

        opf = f'''<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="bookid" version="3.0">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="bookid">{book_id}</dc:identifier>
    <dc:title>{xhtml_escape(title)}</dc:title>
    <dc:creator>{xhtml_escape(author)}</dc:creator>
    <dc:language>{lang}</dc:language>
    <dc:publisher>Pustaka Namlah</dc:publisher>
    <dc:description>{xhtml_escape(desc)}</dc:description>
    <dc:date>{year}</dc:date>
    <meta property="dcterms:modified">{datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')}</meta>
  </metadata>
  <manifest>
    {''.join(manifest_items)}
  </manifest>
  <spine>
    {''.join(spine_items)}
  </spine>
</package>'''
        z.writestr('OEBPS/content.opf', opf)
    return out_path

def build_pdf(book, chapters, out_path):
    lang = book.get('lang','id')
    title = book['name']
    author = book['author']
    desc = book.get('description','')
    parts = [f'''<!DOCTYPE html><html lang="{lang}"><head><meta charset="UTF-8"><title>{xhtml_escape(title)}</title>
<style>
@page {{ size: A5; margin: 20mm 18mm 22mm 18mm; }}
body {{ font-family: Georgia, "Times New Roman", serif; font-size: 11pt; line-height: 1.55; color: #222; }}
h1,h2,h3 {{ font-family: Arial, Helvetica, sans-serif; color: #1a3a5c; }}
.title-page {{ page-break-after: always; text-align: center; padding-top: 35%; }}
.title-page h1 {{ font-size: 28pt; border: none; margin-bottom: 0.4em; }}
.title-page .author {{ font-size: 14pt; color: #444; margin: 1em 0; }}
.title-page .publisher {{ font-size: 11pt; color: #666; letter-spacing: 2px; margin-top: 3em; }}
.title-page .desc {{ font-size: 10pt; color: #555; margin-top: 2em; padding: 0 10%; }}
.chapter {{ page-break-before: always; }}
.chapter h1 {{ font-size: 20pt; border-bottom: 2px solid #c9a227; padding-bottom: 0.2em; }}
h2 {{ font-size: 14pt; margin-top: 1.4em; }}
h3 {{ font-size: 12pt; margin-top: 1.1em; }}
p {{ margin: 0.7em 0; text-align: justify; orphans: 3; widows: 3; }}
blockquote {{ margin: 1em 1.2em; padding: 0.5em 0.8em; border-left: 3px solid #c9a227; background: #faf8f0; font-style: italic; }}
ul,ol {{ margin: 0.7em 0 0.7em 1.4em; }}
li {{ margin: 0.25em 0; }}
.note {{ font-size: 9.5pt; color: #555; background: #f5f5f5; padding: 0.7em; border-radius: 4px; }}
.toc {{ page-break-after: always; }}
.toc h1 {{ font-size: 20pt; }}
.toc ul {{ list-style: none; margin-left: 0; padding-left: 0; }}
.toc li {{ margin: 0.4em 0; }}
</style></head><body>
<div class="title-page">
  <h1>{xhtml_escape(title)}</h1>
  <div class="author">{xhtml_escape(author)}</div>
  <div class="publisher">PUSTAKA NUAMLAH</div>
  <div class="desc">{xhtml_escape(desc)}</div>
</div>
<div class="toc"><h1>{"Daftar Isi" if lang=="id" else "Table of Contents"}</h1><ul>
''']
    for i,ch in enumerate(chapters,1):
        parts.append(f'<li>{i}. {xhtml_escape(ch["title"])}</li>')
    parts.append('</ul></div>')
    for ch in chapters:
        body = para_html(ch['content'])
        parts.append(f'<div class="chapter"><h1>{xhtml_escape(ch["title"])}</h1>{body}</div>')
    parts.append('</body></html>')
    html_str = '\n'.join(parts)
    ensure_dir(out_path)
    with tempfile.TemporaryDirectory() as td:
        html_path = os.path.join(td, 'book.html')
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_str)
        cmd = ['chromium', '--headless', '--no-sandbox', '--disable-gpu', '--print-to-pdf=' + out_path, '--no-pdf-header-footer', html_path]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if r.returncode != 0 or not os.path.exists(out_path):
            # fallback soffice - convert html to pdf via writer not great; try soffice directly
            cmd2 = ['soffice', '--headless', '--norestore', '--nolockcheck', '--nodefault', '--convert-to', 'pdf', '--outdir', td, html_path]
            r2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=180)
            cand = os.path.join(td, 'book.pdf')
            if os.path.exists(cand):
                shutil.copy(cand, out_path)
            else:
                raise RuntimeError(f'PDF generation failed: {r.stderr[:500]} | {r2.stderr[:500]}')
    return out_path

def get_page_count(pdf_path):
    try:
        r = subprocess.run(['pdfinfo', pdf_path], capture_output=True, text=True, timeout=30)
        for line in r.stdout.splitlines():
            if line.startswith('Pages:'):
                return int(line.split(':')[1].strip())
    except Exception:
        pass
    return None

def find_font(bold=False):
    candidates = [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/TTF/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/TTF/DejaVuSans.ttf',
        '/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf',
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    # fallback: any ttf
    for root in ['/usr/share/fonts']:
        for dp, dn, fn in os.walk(root):
            for f in fn:
                if f.lower().endswith('.ttf') and ('DejaVu' in f or 'Liberation' in f):
                    if bold and 'Bold' in f: return os.path.join(dp,f)
                    if not bold and 'Regular' in f: return os.path.join(dp,f)
    return candidates[0]

def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines, cur = [], ''
    for w in words:
        test = (cur + ' ' + w).strip()
        bbox = draw.textbbox((0,0), test, font=font)
        if bbox[2]-bbox[0] <= max_width:
            cur = test
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines or [text]

def build_cover(book, out_path):
    W,H = 1200,1800
    palettes = [
        ((26,58,92),(201,162,39),(245,241,232)),
        ((45,62,45),(180,150,80),(242,239,230)),
        ((70,30,30),(200,170,100),(245,240,235)),
        ((30,45,70),(170,190,210),(240,244,248)),
        ((60,40,70),(200,170,120),(245,242,245)),
        ((20,60,60),(180,200,160),(240,245,242)),
    ]
    bg, accent, textc = palettes[book['id'] % len(palettes)]
    img = Image.new('RGB', (W,H), bg)
    draw = ImageDraw.Draw(img)
    # accent borders
    draw.rectangle([60,60,W-60,H-60], outline=accent, width=4)
    draw.rectangle([75,75,W-75,H-75], outline=accent, width=1)
    # top ornament
    draw.rectangle([100,120,W-100,126], fill=accent)
    draw.rectangle([100,H-126,W-100,H-120], fill=accent)

    font_b = find_font(True)
    font_r = find_font(False)
    # title
    title = book['name']
    size = 72
    while size > 36:
        font = ImageFont.truetype(font_b, size)
        lines = wrap_text(draw, title, font, W-200)
        if len(lines) <= 5:
            break
        size -= 4
    font_title = ImageFont.truetype(font_b, size)
    lines = wrap_text(draw, title, font_title, W-200)
    y = 420
    for line in lines:
        bbox = draw.textbbox((0,0), line, font=font_title)
        tw = bbox[2]-bbox[0]
        draw.text(((W-tw)/2, y), line, fill=textc, font=font_title)
        y += bbox[3]-bbox[1] + 18

    # author
    font_author = ImageFont.truetype(font_r, 38)
    author = book['author']
    alines = wrap_text(draw, author, font_author, W-240)
    y = max(y+40, 820)
    for line in alines:
        bbox = draw.textbbox((0,0), line, font=font_author)
        tw = bbox[2]-bbox[0]
        draw.text(((W-tw)/2, y), line, fill=accent, font=font_author)
        y += bbox[3]-bbox[1] + 12

    # publisher
    font_pub = ImageFont.truetype(font_b, 34)
    pub = 'PUSTAKA NUAMLAH'
    bbox = draw.textbbox((0,0), pub, font=font_pub)
    tw = bbox[2]-bbox[0]
    draw.text(((W-tw)/2, H-220), pub, fill=accent, font=font_pub)

    # small line
    draw.rectangle([W//2-120, H-250, W//2+120, H-247], fill=accent)

    ensure_dir(out_path)
    img.save(out_path, 'JPEG', quality=92, optimize=True)
    return out_path
