#!/usr/bin/env python3
import os, json, zipfile, html, re, subprocess, tempfile, shutil, textwrap
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path("/home/mintbag/Desktop/NUAMLAH/tools/content_staging/batch_d")
BOOKS_JSON = BASE / "books.json"

def esc(s):
    return html.escape(str(s), quote=True)

def slug(s):
    return re.sub(r'[^a-z0-9]+','-', s.lower()).strip('-')

def ensure_dir(p):
    p.parent.mkdir(parents=True, exist_ok=True)

def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    cur = ""
    for w in words:
        test = (cur + " " + w).strip()
        bbox = draw.textbbox((0,0), test, font=font)
        if bbox[2]-bbox[0] <= max_width or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def make_cover(book, out_path):
    W, H = 1200, 1800
    # color scheme based on id
    palettes = [
        ((20,40,80),(240,245,255),(200,170,80)),
        ((60,20,40),(255,245,245),(200,160,120)),
        ((20,60,50),(245,255,250),(180,200,120)),
        ((50,30,70),(248,245,255),(190,170,220)),
        ((70,45,20),(255,250,240),(210,180,120)),
        ((30,30,30),(250,250,250),(180,180,180)),
    ]
    bg, fg, accent = palettes[book['id'] % len(palettes)]
    img = Image.new('RGB', (W,H), bg)
    draw = ImageDraw.Draw(img)
    # decorative border
    margin = 60
    draw.rectangle([margin, margin, W-margin, H-margin], outline=accent, width=4)
    draw.rectangle([margin+15, margin+15, W-margin-15, H-margin-15], outline=accent, width=2)
    # top accent bar
    draw.rectangle([margin+40, 180, W-margin-40, 186], fill=accent)
    # fonts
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

    title_font = font(72, True)
    author_font = font(42, False)
    small_font = font(30, False)
    brand_font = font(34, True)

    # brand
    brand = "PUSTAKA NUAMLAH"
    bb = draw.textbbox((0,0), brand, font=brand_font)
    draw.text(((W-(bb[2]-bb[0]))/2, 110), brand, fill=accent, font=brand_font)

    # title
    title = book['name']
    max_w = W - 200
    # shrink title font if needed
    tf = title_font
    for size in [72,64,56,48,42]:
        tf = font(size, True)
        lines = wrap_text(draw, title, tf, max_w)
        if len(lines) <= 6:
            break
    line_h = (draw.textbbox((0,0), "Ag", font=tf)[3] - draw.textbbox((0,0), "Ag", font=tf)[1]) + 18
    total_h = len(lines)*line_h
    y = 520 - total_h/2
    for line in lines:
        bb = draw.textbbox((0,0), line, font=tf)
        draw.text(((W-(bb[2]-bb[0]))/2, y), line, fill=fg, font=tf)
        y += line_h

    # author
    draw.rectangle([W/2-120, 760, W/2+120, 764], fill=accent)
    author = book.get('author','')
    alines = wrap_text(draw, author, author_font, max_w)
    ay = 820
    for line in alines:
        bb = draw.textbbox((0,0), line, font=author_font)
        draw.text(((W-(bb[2]-bb[0]))/2, ay), line, fill=fg, font=author_font)
        ay += 55

    # year/lang
    meta = []
    if book.get('year'):
        meta.append(str(book['year']))
    lang = book.get('lang','').upper()
    if lang:
        meta.append('Indonesian' if lang=='ID' else 'English')
    meta_s = ' • '.join(meta)
    if meta_s:
        bb = draw.textbbox((0,0), meta_s, font=small_font)
        draw.text(((W-(bb[2]-bb[0]))/2, H-260), meta_s, fill=accent, font=small_font)

    # bottom brand
    footer = "Pustaka Digital NUAMLAH"
    bb = draw.textbbox((0,0), footer, font=small_font)
    draw.text(((W-(bb[2]-bb[0]))/2, H-170), footer, fill=fg, font=small_font)

    img.save(out_path, 'JPEG', quality=92, optimize=True)


def build_epub(book, chapters, out_path, css_extra=""):
    """chapters: list of {title, content_html}"""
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
.frontmatter { margin-top: 2em; }
.toc ul { list-style: none; padding-left: 0; }
.toc li { margin: 0.5em 0; }
.toc a { text-decoration: none; color: #333; }
blockquote { margin: 1em 1.5em; font-style: italic; }
""" + css_extra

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
    <meta property="dcterms:modified">{datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')}</meta>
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
            z.writestr(f'OEBPS/{ch["file"]}', ch_xhtml, compress_type=zipfile.ZIP_DEFLATED)


def build_pdf_html(book, chapters):
    lang = book.get('lang','en')
    title = esc(book['name'])
    author = esc(book.get('author',''))
    body = []
    for ch in chapters:
        body.append(ch['content_html'])
    body_html = '\n'.join(body)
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
h3 {{ font-size: 12pt; margin-top: 1em; }}
p {{ margin: 0.6em 0; text-align: justify; }}
.cover {{ page-break-after: always; text-align: center; padding-top: 35%; }}
.cover h1 {{ font-size: 28pt; page-break-before: auto; margin-bottom: 0.5em; }}
.cover .author {{ font-size: 16pt; margin: 1em 0; }}
.cover .brand {{ font-size: 12pt; letter-spacing: 2px; color: #555; margin-top: 3em; }}
.toc {{ page-break-after: always; }}
.toc ul {{ list-style: none; padding: 0; }}
.toc li {{ margin: 0.4em 0; }}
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
            ['soffice','--headless','--norestore','--convert-to','pdf','--outdir',td, html_path],
        ]
        for cmd in cmds:
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                if cmd[0]=='soffice':
                    # soffice writes book.pdf in outdir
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


def chapter_from_paragraphs(title, paras, file=None):
    if file is None:
        file = slug(title)[:40] + '.xhtml'
    content = f'<h1 class="chapter-title">{esc(title)}</h1>\n'
    for p in paras:
        p = p.strip()
        if not p:
            continue
        if p.startswith('<'):
            content += p + '\n'
        else:
            content += f'<p>{esc(p)}</p>\n'
    return {'title': title, 'file': file, 'content_html': content}


def paras(text):
    # split on blank lines, preserve paragraphs
    blocks = re.split(r'\n\s*\n', text.strip())
    return [re.sub(r'\s+', ' ', b).strip() for b in blocks if b.strip()]

BOOK_CONTENT = {}
