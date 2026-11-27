#!/usr/bin/env python3
import os, json, zipfile, html, re, subprocess, tempfile, shutil
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path("/home/mintbag/Desktop/NUAMLAH/tools/content_staging/batch_d")
BOOKS_JSON = BASE / "books.json"
MANIFEST_JSON = BASE / "manifest.json"

def esc(s):
    return html.escape(str(s), quote=True)

def slug(s):
    return re.sub(r'[^a-z0-9]+','-', str(s).lower()).strip('-') or 'item'

def wrap_text(draw, text, font, max_width):
    words = str(text).split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        bbox = draw.textbbox((0,0), test, font=font)
        if bbox[2]-bbox[0] <= max_width or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines or [""]

def font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()

def make_cover(book, out_path):
    W, H = 1200, 1800
    palettes = [
        ((20,40,80),(240,245,255),(200,170,80)),
        ((60,20,40),(255,245,245),(200,160,120)),
        ((20,60,50),(245,255,250),(180,200,120)),
        ((50,30,70),(248,245,255),(190,170,220)),
        ((70,45,20),(255,250,240),(210,180,120)),
        ((30,30,30),(250,250,250),(180,180,180)),
        ((15,50,70),(240,250,255),(160,200,210)),
    ]
    bg, fg, accent = palettes[book['id'] % len(palettes)]
    img = Image.new('RGB', (W,H), bg)
    draw = ImageDraw.Draw(img)
    margin = 60
    draw.rectangle([margin, margin, W-margin, H-margin], outline=accent, width=4)
    draw.rectangle([margin+15, margin+15, W-margin-15, H-margin-15], outline=accent, width=2)
    draw.rectangle([margin+40, 180, W-margin-40, 186], fill=accent)
    brand_font = font(34, True)
    author_font = font(42, False)
    small_font = font(30, False)
    brand = "PUSTAKA NUAMLAH"
    bb = draw.textbbox((0,0), brand, font=brand_font)
    draw.text(((W-(bb[2]-bb[0]))/2, 110), brand, fill=accent, font=brand_font)
    title = book['name']
    max_w = W - 200
    tf = font(72, True)
    for size in [72,64,56,48,42,36]:
        tf = font(size, True)
        lines = wrap_text(draw, title, tf, max_w)
        if len(lines) <= 7:
            break
    line_h = (draw.textbbox((0,0), "Ag", font=tf)[3] - draw.textbbox((0,0), "Ag", font=tf)[1]) + 18
    y = 560 - (len(lines)*line_h)/2
    for line in lines:
        bb = draw.textbbox((0,0), line, font=tf)
        draw.text(((W-(bb[2]-bb[0]))/2, y), line, fill=fg, font=tf)
        y += line_h
    draw.rectangle([int(W/2-120), 820, int(W/2+120), 824], fill=accent)
    author = book.get('author','')
    ay = 870
    for line in wrap_text(draw, author, author_font, max_w):
        bb = draw.textbbox((0,0), line, font=author_font)
        draw.text(((W-(bb[2]-bb[0]))/2, ay), line, fill=fg, font=author_font)
        ay += 55
    meta = []
    if book.get('year'): meta.append(str(book['year']))
    lang = book.get('lang','').upper()
    if lang: meta.append('Indonesian' if lang=='ID' else 'English')
    if meta:
        ms = ' • '.join(meta)
        bb = draw.textbbox((0,0), ms, font=small_font)
        draw.text(((W-(bb[2]-bb[0]))/2, H-260), ms, fill=accent, font=small_font)
    footer = "Pustaka Digital NUAMLAH"
    bb = draw.textbbox((0,0), footer, font=small_font)
    draw.text(((W-(bb[2]-bb[0]))/2, H-170), footer, fill=fg, font=small_font)
    img.save(out_path, 'JPEG', quality=92, optimize=True)

def chapter_from_paragraphs(title, paragraphs, file=None):
    if file is None:
        file = slug(title)[:40] + '.xhtml'
    content = f'<h1 class="chapter-title">{esc(title)}</h1>\n'
    for p in paragraphs:
        p = str(p).strip()
        if not p: continue
        if p.startswith('<'):
            content += p + '\n'
        else:
            content += f'<p>{esc(p)}</p>\n'
    return {'title': title, 'file': file, 'content_html': content}

def paras(text):
    blocks = re.split(r'\n\s*\n', str(text).strip())
    return [re.sub(r'\s+', ' ', b).strip() for b in blocks if b.strip()]

def build_epub(book, chapters, out_path):
    uid = f"urn:uuid:pustaka-nuamlah-{book['id']}"
    title = book['name']
    author = book.get('author','Unknown')
    lang = book.get('lang','en')
    css = """
body { font-family: serif; line-height: 1.6; margin: 1em; color: #222; }
h1,h2,h3 { font-family: serif; color: #222; line-height: 1.3; }
h1 { font-size: 1.8em; margin-top: 1.5em; }
h2 { font-size: 1.4em; margin-top: 1.2em; }
p { margin: 0.8em 0; text-align: justify; }
.chapter-title { page-break-before: always; margin-top: 2em; }
.toc ul { list-style: none; padding-left: 0; }
.toc li { margin: 0.5em 0; }
.toc a { text-decoration: none; color: #333; }
blockquote { margin: 1em 1.5em; font-style: italic; }
"""
    nav_items = ''.join(f'<li><a href="{esc(ch["file"])}">{esc(ch["title"])}</a></li>' for ch in chapters)
    nav_xhtml = f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{esc(lang)}">
<head><meta charset="utf-8"/><title>Table of Contents</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<nav epub:type="toc" id="toc" class="toc">
<h1>Daftar Isi / Table of Contents</h1>
<ul>{nav_items}</ul>
</nav>
</body></html>'''
    manifest_items = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
                      '<item id="css" href="style.css" media-type="text/css"/>']
    spine_items = []
    for i, ch in enumerate(chapters):
        item_id = f"chap{i+1}"
        manifest_items.append(f'<item id="{item_id}" href="{esc(ch["file"])}" media-type="application/xhtml+xml"/>')
        spine_items.append(f'<itemref idref="{item_id}"/>')
    opf = f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="bookid" version="3.0" xml:lang="{esc(lang)}">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="bookid">{esc(uid)}</dc:identifier>
    <dc:title>{esc(title)}</dc:title>
    <dc:creator>{esc(author)}</dc:creator>
    <dc:language>{esc(lang)}</dc:language>
    <dc:publisher>Pustaka NUAMLAH</dc:publisher>
    <meta property="dcterms:modified">{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}</meta>
  </metadata>
  <manifest>
    {''.join(manifest_items)}
  </manifest>
  <spine>
    {''.join(spine_items)}
  </spine>
</package>'''
    container = '''<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>'''
    with zipfile.ZipFile(out_path, 'w') as z:
        z.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml', container, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr('OEBPS/content.opf', opf, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr('OEBPS/nav.xhtml', nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr('OEBPS/style.css', css, compress_type=zipfile.ZIP_DEFLATED)
        for ch in chapters:
            ch_xhtml = f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" lang="{esc(lang)}">
<head><meta charset="utf-8"/><title>{esc(ch['title'])}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
{ch['content_html']}
</body></html>'''
            z.writestr(f"OEBPS/{ch['file']}", ch_xhtml, compress_type=zipfile.ZIP_DEFLATED)

def build_pdf_html(book, chapters):
    lang = book.get('lang','en')
    title = esc(book['name'])
    author = esc(book.get('author',''))
    body_html = '\n'.join(ch['content_html'] for ch in chapters)
    return f'''<!DOCTYPE html>
<html lang="{esc(lang)}">
<head>
<meta charset="utf-8"/>
<title>{title}</title>
<style>
@page {{ size: A4; margin: 20mm 18mm 20mm 18mm; }}
body {{ font-family: "DejaVu Serif", Georgia, serif; font-size: 11pt; line-height: 1.6; color: #222; }}
h1 {{ font-size: 20pt; margin: 0 0 0.4em 0; page-break-before: always; }}
h1:first-of-type {{ page-break-before: auto; }}
h2 {{ font-size: 14pt; margin-top: 1.2em; }}
p {{ margin: 0.6em 0; text-align: justify; }}
.cover {{ page-break-after: always; text-align: center; padding-top: 35%; }}
.cover h1 {{ font-size: 28pt; page-break-before: auto; margin-bottom: 0.5em; }}
.cover .author {{ font-size: 16pt; margin: 1em 0; }}
.cover .brand {{ font-size: 12pt; letter-spacing: 2px; color: #555; margin-top: 3em; }}
blockquote {{ margin: 1em 1.5em; font-style: italic; }}
</style>
</head>
<body>
<div class="cover">
  <div class="brand">PUSTAKA NUAMLAH</div>
  <h1>{title}</h1>
  <div class="author">{author}</div>
  <div class="brand">Pustaka Digital NUAMLAH</div>
</div>
{body_html}
</body></html>'''

def html_to_pdf(html_str, out_path):
    with tempfile.TemporaryDirectory(dir='/tmp/opencode') as td:
        html_path = os.path.join(td, 'book.html')
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_str)
        cmds = [
            ['chromium','--headless','--no-sandbox','--disable-gpu','--print-to-pdf=' + str(out_path),'--no-pdf-header-footer', html_path],
            ['google-chrome-stable','--headless','--no-sandbox','--disable-gpu','--print-to-pdf=' + str(out_path),'--no-pdf-header-footer', html_path],
            ['soffice','--headless','--norestore','--convert-to','pdf','--outdir',td, html_path],
        ]
        for cmd in cmds:
            exe = shutil.which(cmd[0])
            if not exe: continue
            cmd = [exe] + cmd[1:]
            try:
                subprocess.run(cmd, capture_output=True, text=True, timeout=180)
                if cmd[0].endswith('soffice'):
                    gen = os.path.join(td, 'book.pdf')
                    if os.path.exists(gen):
                        shutil.move(gen, out_path)
                if os.path.exists(out_path) and os.path.getsize(out_path) > 1000:
                    return True
            except Exception as e:
                print('pdf err', cmd[0], e)
    return False

def pdf_page_count(path):
    try:
        r = subprocess.run(['pdfinfo', str(path)], capture_output=True, text=True, timeout=30)
        for line in r.stdout.splitlines():
            if line.startswith('Pages:'):
                return int(line.split(':')[1].strip())
    except Exception:
        pass
    return None

def description_for(book):
    lang = book.get('lang','en')
    name = book['name']
    author = book.get('author','')
    if lang == 'id':
        return f"{name} oleh {author}. Edisi digital lengkap untuk Pustaka NUAMLAH, disusun dengan bahasa yang jelas dan mudah dipahami."
    return f"{name} by {author}. A complete, readable digital edition for Pustaka NUAMLAH."

def source_for(book):
    bid = book['id']
    if bid in (2,3,4,5,6,7,8,9,58,59,60,61,68,69,70,71,72,73,74):
        return "Public domain source text (curated/complete edition for Pustaka NUAMLAH)"
    return "Original educational content created for Pustaka NUAMLAH (user-licensed)"

def license_for(book):
    bid = book['id']
    if bid in (2,3,4,5,6,7,8,9,58,59,60,61,68,69,70,71,72,73,74):
        return "Public Domain"
    return "User-licensed / original content for Pustaka NUAMLAH"

def main():
    from content_data import get_book_content
    books = json.loads(BOOKS_JSON.read_text(encoding='utf-8'))
    manifest = []
    failures = []
    for book in books:
        bid = book['id']
        print(f"=== {bid}: {book['name']}")
        try:
            chapters = get_book_content(book)
            if not chapters or sum(len(c.get('content_html','')) for c in chapters) < 1200:
                raise ValueError('Content too short/incomplete')
            epub_path = str(BASE / f"{bid}.epub")
            pdf_path = str(BASE / f"{bid}.pdf")
            cover_path = str(BASE / f"{bid}.cover.jpg")
            build_epub(book, chapters, epub_path)
            make_cover(book, cover_path)
            pdf_html = build_pdf_html(book, chapters)
            ok = html_to_pdf(pdf_html, pdf_path)
            if not ok:
                raise RuntimeError('PDF generation failed')
            pages = pdf_page_count(pdf_path) or book.get('pages') or 0
            manifest.append({
                'id': bid,
                'name': book['name'],
                'author': book.get('author',''),
                'year': book.get('year', 0),
                'isbn': book.get('isbn',''),
                'description': description_for(book),
                'language': 'id' if book.get('lang')=='id' else 'en',
                'source': source_for(book),
                'license': license_for(book),
                'page_count': pages,
                'epub_path': epub_path,
                'pdf_path': pdf_path,
                'cover_path': cover_path,
            })
            print(f"  OK pages={pages}")
        except Exception as e:
            print(f"  FAIL {e}")
            failures.append({'id': bid, 'name': book['name'], 'error': str(e)})
    MANIFEST_JSON.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"Manifest: {len(manifest)} ok, {len(failures)} failed")
    if failures:
        print(json.dumps(failures, ensure_ascii=False, indent=2))
    return 0 if not failures else 1

if __name__ == '__main__':
    raise SystemExit(main())
