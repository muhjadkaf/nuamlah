#!/usr/bin/env python3
import json, os, re, zipfile, hashlib, html, textwrap, subprocess, tempfile, shutil
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
OUT = BASE
MANIFEST_PATH = BASE / "manifest.json"

def slug(s):
    s = re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_')
    return s[:80] or 'book'

def ensure_dir(p):
    Path(p).parent.mkdir(parents=True, exist_ok=True)

def fetch_text(url, timeout=90, retries=3):
    last = None
    for i in range(retries):
        r = subprocess.run(['curl','-sL','--max-time',str(timeout),url], capture_output=True, text=True, timeout=timeout+15)
        if r.returncode == 0 and len(r.stdout) > 1000:
            return r.stdout
        last = f"rc={r.returncode} stderr={r.stderr[-200:]} len={len(r.stdout)}"
    raise RuntimeError(f'fetch failed: {url}: {last}')

def strip_gutenberg(text):
    # normalize line endings
    text = text.replace('\r\n','\n').replace('\r','\n')
    start_markers = ['*** START OF THE PROJECT GUTENBERG EBOOK', '*** START OF THIS PROJECT GUTENBERG EBOOK', '***START OF THE PROJECT GUTENBERG EBOOK']
    end_markers = ['*** END OF THE PROJECT GUTENBERG EBOOK', '*** END OF THIS PROJECT GUTENBERG EBOOK', '***END OF THE PROJECT GUTENBERG EBOOK']
    start = 0
    for m in start_markers:
        i = text.find(m)
        if i != -1:
            # skip to end of that line
            nl = text.find('\n', i)
            start = nl+1 if nl != -1 else i+len(m)
            break
    end = len(text)
    for m in end_markers:
        i = text.find(m)
        if i != -1:
            end = i
            break
    return text[start:end].strip()

def text_to_paragraphs(txt):
    # split on blank lines, keep reasonable chunks
    blocks = re.split(r'\n\s*\n', txt.strip())
    paras = []
    for b in blocks:
        b = re.sub(r'\s+', ' ', b).strip()
        if b:
            paras.append('<p>' + xhtml_escape(b) + '</p>')
    return '\n'.join(paras)

def gutenberg_chapters(url, chapter_regex=r'^CHAPTER\b|^Chapter\b|^[IVXLC]+\.\s|^PART\b|^BOOK\b', max_chapters=30, min_chars=400):
    raw = strip_gutenberg(fetch_text(url))
    lines = raw.split('\n')
    chapters = []
    cur_title = 'Preface'
    cur = []
    pat = re.compile(chapter_regex)
    for line in lines:
        l = line.strip()
        if pat.match(l) and len(l) < 120:
            if cur and len('\n'.join(cur)) >= min_chars:
                chapters.append((cur_title, text_to_paragraphs('\n'.join(cur))))
            cur_title = re.sub(r'\s+', ' ', l).strip()
            cur = []
        else:
            cur.append(line)
    if cur and len('\n'.join(cur)) >= min_chars:
        chapters.append((cur_title, text_to_paragraphs('\n'.join(cur))))
    # drop very front matter if tiny
    if chapters and len(chapters[0][1]) < 500 and len(chapters) > 1:
        chapters = chapters[1:]
    if max_chapters and len(chapters) > max_chapters:
        # keep first max_chapters but merge rest into last
        head = chapters[:max_chapters-1]
        tail_body = '\n'.join(c[1] for c in chapters[max_chapters-1:])
        head.append((chapters[max_chapters-1][0] + ' and Further Chapters', tail_body))
        chapters = head
    return chapters

def xhtml_escape(s):
    return html.escape(s, quote=True)

def chapter_xhtml(title, body_html, lang='en'):
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{xhtml_escape(lang)}">
<head>
  <meta charset="utf-8"/>
  <title>{xhtml_escape(title)}</title>
  <link rel="stylesheet" type="text/css" href="styles.css"/>
</head>
<body>
  <section>
    <h1>{xhtml_escape(title)}</h1>
    {body_html}
  </section>
</body>
</html>'''

CSS = '''
body { font-family: serif; line-height: 1.6; margin: 1.2em; color: #111; }
h1,h2,h3 { font-family: serif; line-height: 1.3; margin-top: 1.2em; }
p { margin: 0 0 0.9em 0; text-align: justify; }
blockquote { margin: 0.8em 1.2em; padding-left: 0.8em; border-left: 3px solid #999; }
ul,ol { margin: 0.5em 0 1em 1.4em; }
li { margin: 0.2em 0; }
.title-page { text-align: center; margin-top: 20%; }
.title-page h1 { font-size: 2em; margin-bottom: 0.2em; }
.title-page .author { font-size: 1.2em; margin: 0.5em 0; }
.title-page .meta { color: #444; margin-top: 1em; }
.note { font-size: 0.95em; color: #333; }
'''

def resolve_chapters(book):
    # returns list of (title, body_html)
    if book.get('chapters'):
        return book['chapters']
    ft = book.get('fetch_type')
    url = book.get('fetch_url')
    if ft == 'gutenberg':
        return gutenberg_chapters(url, chapter_regex=book.get('chapter_regex', r'^CHAPTER\b|^Chapter\b|^[IVXLC]+\.\s|^PART\b|^BOOK\b'), max_chapters=book.get('max_chapters', 30), min_chars=book.get('min_chars', 400))
    if ft == 'archive_djvu':
        raw = fetch_text(url)
        raw = raw.replace('\r\n','\n').replace('\r','\n')
        # remove archive header garbage roughly
        # split by CHAPTER markers
        lines = raw.split('\n')
        chapters = []
        cur_title = 'Introduction'
        cur = []
        pat = re.compile(book.get('chapter_regex', r'^CHAPTER\b'))
        for line in lines:
            l = line.strip()
            if pat.match(l) and len(l) < 120:
                if cur and len('\n'.join(cur).strip()) > 500:
                    chapters.append((cur_title, text_to_paragraphs('\n'.join(cur))))
                cur_title = re.sub(r'\s+', ' ', l).strip()
                cur = []
            else:
                # clean djvu artifacts
                l2 = re.sub(r'[_]{2,}', '', line)
                l2 = re.sub(r'\s+', ' ', l2).rstrip()
                cur.append(l2)
        if cur and len('\n'.join(cur).strip()) > 500:
            chapters.append((cur_title, text_to_paragraphs('\n'.join(cur))))
        # filter junky tiny chapters
        chapters = [(t,b) for t,b in chapters if len(re.sub('<[^>]+>','',b)) > 400]
        max_ch = book.get('max_chapters', 30)
        if len(chapters) > max_ch:
            head = chapters[:max_ch-1]
            tail_body='\n'.join(c[1] for c in chapters[max_ch-1:])
            head.append((chapters[max_ch-1][0]+' and Further Chapters', tail_body))
            chapters=head
        return chapters
    raise ValueError('No chapters or fetch_type for book ' + str(book.get('id')))

def make_epub(book, chapters, out_path):
    # chapters: list of (title, body_html)
    book_id = f"pustaka-{book['id']}-{slug(book['name'])}"
    tmp = Path(tempfile.mkdtemp())
    try:
        oebps = tmp / 'OEBPS'
        meta_inf = tmp / 'META-INF'
        oebps.mkdir(parents=True)
        meta_inf.mkdir(parents=True)
        (tmp / 'mimetype').write_bytes(b'application/epub+zip')
        (meta_inf / 'container.xml').write_text('''<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>''', encoding='utf-8')
        (oebps / 'styles.css').write_text(CSS, encoding='utf-8')

        manifest_items = ['<item id="css" href="styles.css" media-type="text/css"/>', '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>']
        spine_items = []
        nav_lis = []

        # title page
        title_body = f'''<div class="title-page">
  <h1>{xhtml_escape(book['name'])}</h1>
  <p class="author">{xhtml_escape(book['author'])}</p>
  <p class="meta">{xhtml_escape(str(book.get('year','')))} · {xhtml_escape(book.get('language','en').upper())}</p>
  <p class="meta">PUSTAKA NUAMLAH</p>
  <p class="meta note">Source: {xhtml_escape(book.get('source','Public Domain'))}<br/>License: {xhtml_escape(book.get('license','Public Domain'))}</p>
</div>'''
        (oebps / 'title.xhtml').write_text(chapter_xhtml(book['name'], title_body, book.get('language','en')), encoding='utf-8')
        manifest_items.append('<item id="titlepage" href="title.xhtml" media-type="application/xhtml+xml"/>')
        spine_items.append('<itemref idref="titlepage"/>')
        nav_lis.append(f'<li><a href="title.xhtml">Title Page</a></li>')

        for i, (ctitle, cbody) in enumerate(chapters, 1):
            fname = f'chapter{i}.xhtml'
            (oebps / fname).write_text(chapter_xhtml(ctitle, cbody, book.get('language','en')), encoding='utf-8')
            item_id = f'chap{i}'
            manifest_items.append(f'<item id="{item_id}" href="{fname}" media-type="application/xhtml+xml"/>')
            spine_items.append(f'<itemref idref="{item_id}"/>')
            nav_lis.append(f'<li><a href="{fname}">{xhtml_escape(ctitle)}</a></li>')

        nav_xhtml = f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{xhtml_escape(book.get('language','en'))}">
<head><meta charset="utf-8"/><title>Navigation</title><link rel="stylesheet" type="text/css" href="styles.css"/></head>
<body>
<nav epub:type="toc" id="toc">
  <h1>Table of Contents</h1>
  <ol>
    {''.join(nav_lis)}
  </ol>
</nav>
</body>
</html>'''
        (oebps / 'nav.xhtml').write_text(nav_xhtml, encoding='utf-8')

        desc = xhtml_escape(book.get('description',''))
        authors = xhtml_escape(book.get('author',''))
        lang = xhtml_escape(book.get('language','en'))
        title = xhtml_escape(book.get('name',''))
        year = str(book.get('year',''))
        modified = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        opf = f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="bookid" version="3.0">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="bookid">{xhtml_escape(book_id)}</dc:identifier>
    <dc:title>{title}</dc:title>
    <dc:creator>{authors}</dc:creator>
    <dc:language>{lang}</dc:language>
    <dc:description>{desc}</dc:description>
    <dc:publisher>PUSTAKA NUAMLAH</dc:publisher>
    <dc:date>{xhtml_escape(year)}</dc:date>
    <meta property="dcterms:modified">{modified}</meta>
  </metadata>
  <manifest>
    {''.join(manifest_items)}
  </manifest>
  <spine>
    {''.join(spine_items)}
  </spine>
</package>'''
        (oebps / 'content.opf').write_text(opf, encoding='utf-8')

        with zipfile.ZipFile(out_path, 'w') as z:
            z.writestr('mimetype', b'application/epub+zip', compress_type=zipfile.ZIP_STORED)
            for p in sorted(tmp.rglob('*')):
                if p.is_file() and p.name != 'mimetype':
                    z.write(p, p.relative_to(tmp).as_posix(), compress_type=zipfile.ZIP_DEFLATED)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def make_cover(book, out_path):
    W, H = 1200, 1800
    # deterministic palette based on id
    palettes = [
        ((24, 58, 96), (236, 196, 96), (245,245,240)),
        ((74, 30, 60), (214, 164, 86), (245,240,235)),
        ((20, 70, 64), (200, 180, 120), (242,245,240)),
        ((90, 45, 30), (220, 190, 140), (248,244,238)),
        ((40, 40, 70), (180, 210, 230), (245,245,248)),
        ((60, 70, 35), (220, 210, 150), (245,246,238)),
    ]
    bg, accent, textc = palettes[book['id'] % len(palettes)]
    img = Image.new('RGB', (W, H), bg)
    d = ImageDraw.Draw(img)
    # border
    d.rectangle([40,40,W-40,H-40], outline=accent, width=6)
    d.rectangle([60,60,W-60,H-60], outline=accent, width=2)
    # top ornament
    d.line([120,220,W-120,220], fill=accent, width=3)
    d.line([120, H-280, W-120, H-280], fill=accent, width=3)

    def load_font(size, bold=False):
        candidates = [
            '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
            '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf' if bold else '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf',
        ]
        for c in candidates:
            if os.path.exists(c):
                return ImageFont.truetype(c, size)
        return ImageFont.load_default()

    title_font = load_font(72, bold=True)
    author_font = load_font(42, bold=False)
    small_font = load_font(32, bold=False)
    brand_font = load_font(38, bold=True)

    def wrap_text(text, font, max_width):
        words = text.split()
        lines, cur = [], ''
        for w in words:
            test = (cur + ' ' + w).strip()
            bbox = d.textbbox((0,0), test, font=font)
            if bbox[2]-bbox[0] <= max_width:
                cur = test
            else:
                if cur: lines.append(cur)
                cur = w
        if cur: lines.append(cur)
        return lines or [text]

    # Brand
    brand = 'PUSTAKA NUAMLAH'
    bb = d.textbbox((0,0), brand, font=brand_font)
    d.text(((W-(bb[2]-bb[0]))/2, 110), brand, fill=accent, font=brand_font)

    # Title
    max_w = W - 200
    tlines = []
    for line in wrap_text(book['name'], title_font, max_w):
        tlines.append(line)
    # shrink if too many
    if len(tlines) > 8:
        title_font = load_font(58, bold=True)
        tlines = wrap_text(book['name'], title_font, max_w)
    y = 360
    for line in tlines[:10]:
        bb = d.textbbox((0,0), line, font=title_font)
        d.text(((W-(bb[2]-bb[0]))/2, y), line, fill=textc, font=title_font)
        y += (bb[3]-bb[1]) + 18

    # Author
    y += 30
    alines = wrap_text(book['author'], author_font, max_w)
    for line in alines[:3]:
        bb = d.textbbox((0,0), line, font=author_font)
        d.text(((W-(bb[2]-bb[0]))/2, y), line, fill=accent, font=author_font)
        y += (bb[3]-bb[1]) + 12

    # Year / meta
    meta = f"{book.get('year','')}".strip()
    if book.get('language'):
        meta = (meta + ' · ' + book['language'].upper()).strip(' ·')
    if meta:
        bb = d.textbbox((0,0), meta, font=small_font)
        d.text(((W-(bb[2]-bb[0]))/2, H-360), meta, fill=textc, font=small_font)

    # footer
    footer = 'Public Domain Edition'
    bb = d.textbbox((0,0), footer, font=small_font)
    d.text(((W-(bb[2]-bb[0]))/2, H-170), footer, fill=accent, font=small_font)

    img.save(out_path, format='JPEG', quality=92, subsampling=0, optimize=True)


def make_pdf(book, chapters, out_path):
    lang = book.get('language','en')
    parts = []
    parts.append(f'''<!DOCTYPE html><html lang="{xhtml_escape(lang)}"><head><meta charset="utf-8"/>
<title>{xhtml_escape(book['name'])}</title>
<style>
@page {{ size: A4; margin: 20mm 18mm 22mm 18mm; }}
body {{ font-family: "DejaVu Serif", Georgia, serif; font-size: 11.2pt; line-height: 1.55; color: #111; }}
h1 {{ font-size: 20pt; margin: 0 0 0.6em 0; page-break-after: avoid; }}
h2 {{ font-size: 14pt; margin: 1em 0 0.4em; page-break-after: avoid; }}
p {{ margin: 0 0 0.7em 0; text-align: justify; }}
blockquote {{ margin: 0.8em 1em; padding-left: 0.8em; border-left: 3px solid #999; }}
.cover {{ height: 250mm; display:flex; flex-direction:column; justify-content:center; align-items:center; text-align:center; page-break-after: always; }}
.cover h1 {{ font-size: 30pt; margin-bottom: 0.3em; }}
.cover .author {{ font-size: 16pt; margin: 0.3em 0; }}
.cover .meta {{ font-size: 11pt; color: #333; margin-top: 0.8em; }}
.chapter {{ page-break-before: always; }}
.chapter:first-of-type {{ page-break-before: auto; }}
.toc {{ page-break-after: always; }}
.toc ul {{ list-style:none; padding:0; }}
.toc li {{ margin: 0.25em 0; }}
.note {{ font-size: 10pt; color:#333; }}
</style></head><body>
<div class="cover">
  <div style="font-size:14pt;letter-spacing:2px;margin-bottom:30px;">PUSTAKA NUAMLAH</div>
  <h1>{xhtml_escape(book['name'])}</h1>
  <div class="author">{xhtml_escape(book['author'])}</div>
  <div class="meta">{xhtml_escape(str(book.get('year','')))} · {xhtml_escape(lang.upper())}</div>
  <div class="meta note" style="margin-top:30px;max-width:140mm;">Source: {xhtml_escape(book.get('source','Public Domain'))}<br/>License: {xhtml_escape(book.get('license','Public Domain'))}</div>
</div>
<div class="toc"><h1>Table of Contents</h1><ul>
''')
    for i, (ctitle, _) in enumerate(chapters, 1):
        parts.append(f'<li>{i}. {xhtml_escape(ctitle)}</li>')
    parts.append('</ul></div>')
    for ctitle, cbody in chapters:
        parts.append(f'<div class="chapter"><h1>{xhtml_escape(ctitle)}</h1>{cbody}</div>')
    parts.append('</body></html>')
    html_doc = '\n'.join(parts)

    with tempfile.TemporaryDirectory() as td:
        html_path = Path(td) / 'book.html'
        html_path.write_text(html_doc, encoding='utf-8')
        cmd = ['chromium', '--headless', '--no-sandbox', '--disable-gpu', '--print-to-pdf=' + str(out_path), '--no-pdf-header-footer', html_path.as_uri()]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if r.returncode != 0 or not Path(out_path).exists():
            # fallback soffice not great for HTML; retry chromium-browser/google-chrome
            for binname in ['chromium-browser', 'google-chrome', 'google-chrome-stable']:
                if shutil.which(binname):
                    cmd[0] = binname
                    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
                    if r.returncode == 0 and Path(out_path).exists():
                        return
            raise RuntimeError(f'PDF generation failed: {r.stderr[-500:] if r.stderr else r.stdout[-500:]}')


def pdf_page_count(path):
    r = subprocess.run(['pdfinfo', str(path)], capture_output=True, text=True)
    if r.returncode == 0:
        m = re.search(r'^Pages:\s+(\d+)', r.stdout, re.M)
        if m:
            return int(m.group(1))
    # fallback rough
    data = Path(path).read_bytes()
    return max(1, len(re.findall(br'/Type\s*/Page[^s]', data)))

def build_all():
    from books_data import BOOKS
    manifest = []
    for book in BOOKS:
        bid = book['id']
        slugname = f"{bid}_{slug(book['name'])}"
        epub_path = OUT / f"{slugname}.epub"
        pdf_path = OUT / f"{slugname}.pdf"
        cover_path = OUT / f"{slugname}.cover.jpg"
        print(f"[{bid}] {book['name']}", flush=True)
        if epub_path.exists() and pdf_path.exists() and cover_path.exists():
            page_count = pdf_page_count(pdf_path)
            manifest.append({
                "id": bid, "name": book['name'], "author": book['author'], "year": book.get('year',''),
                "isbn": book.get('isbn',''), "description": book.get('description',''), "language": book.get('language','en'),
                "source": book.get('source',''), "license": book.get('license','Public Domain'), "page_count": page_count,
                "epub_path": str(epub_path), "pdf_path": str(pdf_path), "cover_path": str(cover_path),
            })
            print(f"  skip existing pages={page_count}", flush=True)
            continue
        chapters = resolve_chapters(book)
        if not chapters:
            raise RuntimeError(f'No chapters for {bid}')
        make_epub(book, chapters, epub_path)
        make_pdf(book, chapters, pdf_path)
        make_cover(book, cover_path)
        page_count = pdf_page_count(pdf_path)
        manifest.append({
            "id": bid,
            "name": book['name'],
            "author": book['author'],
            "year": book.get('year', ''),
            "isbn": book.get('isbn', ''),
            "description": book.get('description', ''),
            "language": book.get('language', 'en'),
            "source": book.get('source', ''),
            "license": book.get('license', 'Public Domain'),
            "page_count": page_count,
            "epub_path": str(epub_path),
            "pdf_path": str(pdf_path),
            "cover_path": str(cover_path),
        })
        print(f"  epub={epub_path.name} pdf={pdf_path.name} cover={cover_path.name} pages={page_count} chapters={len(chapters)}", flush=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"Wrote manifest: {MANIFEST_PATH} ({len(manifest)} books)")
    return manifest

if __name__ == '__main__':
    build_all()
