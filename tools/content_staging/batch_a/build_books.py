#!/usr/bin/env python3
import os, json, zipfile, uuid, datetime, html, re, subprocess, textwrap, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path("/home/mintbag/Desktop/NUAMLAH/tools/content_staging/batch_a")
BASE.mkdir(parents=True, exist_ok=True)

def slug(s):
    return re.sub(r'[^A-Za-z0-9]+','_', s).strip('_')

def ensure_font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines=[]; cur=''
    for w in words:
        test = (cur+' '+w).strip()
        bbox = draw.textbbox((0,0), test, font=font)
        if bbox[2]-bbox[0] <= max_width or not cur:
            cur=test
        else:
            lines.append(cur); cur=w
    if cur: lines.append(cur)
    return lines

def make_cover(book, out_path):
    W,H=1200,1800
    # color scheme based on id
    palettes = [
        ((20,40,80),(40,80,140),(240,245,255),(200,170,80)),
        ((30,60,50),(50,110,90),(240,255,250),(200,180,90)),
        ((60,30,50),(110,60,90),(255,245,250),(210,180,100)),
        ((50,45,30),(100,90,60),(255,252,240),(190,160,70)),
        ((25,35,60),(55,75,120),(245,248,255),(180,200,220)),
    ]
    bg1,bg2,fg,accent = palettes[book['id'] % len(palettes)]
    img = Image.new('RGB',(W,H),bg1)
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t=y/H
        r=int(bg1[0]*(1-t)+bg2[0]*t)
        g=int(bg1[1]*(1-t)+bg2[1]*t)
        b=int(bg1[2]*(1-t)+bg2[2]*t)
        draw.line([(0,y),(W,y)], fill=(r,g,b))
    # border
    draw.rectangle([60,60,W-60,H-60], outline=accent, width=6)
    draw.rectangle([80,80,W-80,H-80], outline=accent, width=2)
    # top label
    f_small = ensure_font(36, bold=True)
    f_title = ensure_font(72, bold=True)
    f_author = ensure_font(44)
    f_footer = ensure_font(34, bold=True)
    f_meta = ensure_font(30)
    label = "PUSTAKA NUAMLAH"
    bbox = draw.textbbox((0,0), label, font=f_small)
    draw.text(((W-(bbox[2]-bbox[0]))/2,140), label, fill=accent, font=f_small)
    draw.line([(150,210),(W-150,210)], fill=accent, width=2)
    # title
    lines = []
    for part in book['name'].replace(':',':\n').split('\n'):
        part=part.strip()
        if not part: continue
        lines.extend(wrap_text(draw, part, f_title, W-220))
    # shrink if too many
    title_font = f_title
    if len(lines)>6:
        title_font = ensure_font(58, bold=True)
        lines=[]
        for part in book['name'].replace(':',':\n').split('\n'):
            part=part.strip()
            if not part: continue
            lines.extend(wrap_text(draw, part, title_font, W-220))
    y=420
    for ln in lines[:8]:
        bbox=draw.textbbox((0,0),ln,font=title_font)
        draw.text(((W-(bbox[2]-bbox[0]))/2,y), ln, fill=fg, font=title_font)
        y += (bbox[3]-bbox[1]) + 18
    # author
    draw.line([(300,y+40),(W-300,y+40)], fill=accent, width=2)
    author = book['author']
    alines = wrap_text(draw, author, f_author, W-240)
    ay = y+80
    for ln in alines[:3]:
        bbox=draw.textbbox((0,0),ln,font=f_author)
        draw.text(((W-(bbox[2]-bbox[0]))/2,ay), ln, fill=fg, font=f_author)
        ay += (bbox[3]-bbox[1])+10
    # meta
    meta = f"{book.get('year','')}" if book.get('year') else ''
    if book.get('isbn'):
        meta = (meta + ' • ' if meta else '') + f"ISBN {book['isbn']}"
    if meta:
        bbox=draw.textbbox((0,0),meta,font=f_meta)
        draw.text(((W-(bbox[2]-bbox[0]))/2,H-320), meta, fill=accent, font=f_meta)
    # footer
    footer='PUSTAKA NUAMLAH'
    bbox=draw.textbbox((0,0),footer,font=f_footer)
    draw.text(((W-(bbox[2]-bbox[0]))/2,H-220), footer, fill=fg, font=f_footer)
    sub='Koleksi Buku Digital'
    bbox=draw.textbbox((0,0),sub,font=f_meta)
    draw.text(((W-(bbox[2]-bbox[0]))/2,H-170), sub, fill=accent, font=f_meta)
    img.save(out_path, 'JPEG', quality=92, optimize=True)

def xhtml_escape(s):
    return html.escape(s, quote=True)

def build_epub(book, chapters, out_path, cover_path):
    # chapters: list of {title, content_html}
    uid = f"urn:uuid:{uuid.uuid4()}"
    now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    lang = book.get('language','en')
    opf_items = []
    opf_itemrefs = []
    manifest_files = []

    def add(name, data, media, item_id, spine=False, props=None):
        manifest_files.append((name,data))
        prop_attr = f' properties="{props}"' if props else ''
        opf_items.append(f'    <item id="{item_id}" href="{xhtml_escape(name)}" media-type="{media}"{prop_attr}/>')
        if spine:
            opf_itemrefs.append(f'    <itemref idref="{item_id}"/>')

    # cover image
    with open(cover_path,'rb') as f: cover_bytes=f.read()
    add('Images/cover.jpg', cover_bytes, 'image/jpeg', 'cover-image', spine=False, props='cover-image')

    css = b"""body{font-family:Georgia,serif;margin:5%;line-height:1.7;color:#222;}h1,h2,h3{color:#1a3a5c;line-height:1.3;}h1{font-size:1.8em;margin-top:1em;}h2{font-size:1.4em;margin-top:1.2em;}p{text-align:justify;margin:0.8em 0;} .title-page{text-align:center;padding-top:20%;} .title-page h1{font-size:2em;} .meta{color:#555;font-size:0.95em;} .toc a{text-decoration:none;color:#1a3a5c;} .toc li{margin:0.4em 0;} blockquote{margin:1em 1.5em;padding-left:1em;border-left:3px solid #ccc;color:#444;} hr{border:none;border-top:1px solid #ccc;margin:2em 0;}"""
    add('Styles/style.css', css, 'text/css', 'css')

    title_page = f"""<?xml version='1.0' encoding='utf-8'?>
<!DOCTYPE html>
<html xmlns='http://www.w3.org/1999/xhtml' xml:lang='{lang}'>
<head><meta charset='utf-8'/><title>{xhtml_escape(book['name'])}</title><link rel='stylesheet' type='text/css' href='../Styles/style.css'/></head>
<body><div class='title-page'>
<p class='meta'>PUSTAKA NUAMLAH</p>
<h1>{xhtml_escape(book['name'])}</h1>
<p class='meta'>{xhtml_escape(book['author'])}</p>
<p class='meta'>{xhtml_escape(str(book.get('year','')))}</p>
{f"<p class='meta'>ISBN {xhtml_escape(book['isbn'])}</p>" if book.get('isbn') else ''}
<p class='meta'>{xhtml_escape(book.get('license',''))}</p>
</div></body></html>""".encode('utf-8')
    add('Text/title.xhtml', title_page, 'application/xhtml+xml', 'titlepage', spine=True)

    nav_items = ''
    chapter_files = []
    for i, ch in enumerate(chapters, start=1):
        fname = f'Text/ch{i:02d}.xhtml'
        ch_html = f"""<?xml version='1.0' encoding='utf-8'?>
<!DOCTYPE html>
<html xmlns='http://www.w3.org/1999/xhtml' xml:lang='{lang}'>
<head><meta charset='utf-8'/><title>{xhtml_escape(ch['title'])}</title><link rel='stylesheet' type='text/css' href='../Styles/style.css'/></head>
<body>
<section>
<h1>{xhtml_escape(ch['title'])}</h1>
{ch['content_html']}
</section>
</body></html>""".encode('utf-8')
        add(fname, ch_html, 'application/xhtml+xml', f'ch{i:02d}', spine=True)
        nav_items += f'        <li><a href="{fname}">{xhtml_escape(ch["title"])}</a></li>\n'
        chapter_files.append(fname)

    nav = f"""<?xml version='1.0' encoding='utf-8'?>
<!DOCTYPE html>
<html xmlns='http://www.w3.org/1999/xhtml' xmlns:epub='http://www.idpf.org/2007/ops' xml:lang='{lang}'>
<head><meta charset='utf-8'/><title>Daftar Isi</title><link rel='stylesheet' type='text/css' href='Styles/style.css'/></head>
<body>
<nav epub:type='toc' id='toc'><h1>Daftar Isi</h1><ol class='toc'>
<li><a href='Text/title.xhtml'>Halaman Judul</a></li>
{nav_items}</ol></nav>
</body></html>""".encode('utf-8')
    add('nav.xhtml', nav, 'application/xhtml+xml', 'nav', spine=False, props='nav')

    opf = f"""<?xml version='1.0' encoding='utf-8'?>
<package xmlns='http://www.idpf.org/2007/opf' unique-identifier='bookid' version='3.0' xml:lang='{lang}'>
  <metadata xmlns:dc='http://purl.org/dc/elements/1.1/'>
    <dc:identifier id='bookid'>{xhtml_escape(uid)}</dc:identifier>
    <dc:title>{xhtml_escape(book['name'])}</dc:title>
    <dc:creator>{xhtml_escape(book['author'])}</dc:creator>
    <dc:language>{xhtml_escape(lang)}</dc:language>
    <dc:publisher>Pustaka Nuamlah</dc:publisher>
    <dc:date>{xhtml_escape(str(book.get('year','')))}</dc:date>
    <dc:description>{xhtml_escape(book.get('description',''))}</dc:description>
    <dc:rights>{xhtml_escape(book.get('license',''))}</dc:rights>
    {f"<dc:identifier>ISBN:{xhtml_escape(book['isbn'])}</dc:identifier>" if book.get('isbn') else ''}
    <meta property='dcterms:modified'>{now}</meta>
    <meta name='cover' content='cover-image'/>
  </metadata>
  <manifest>
{chr(10).join(opf_items)}
  </manifest>
  <spine>
{chr(10).join(opf_itemrefs)}
  </spine>
</package>""".encode('utf-8')
    add('content.opf', opf, 'application/oebps-package+xml', 'opf')

    container = b"""<?xml version='1.0' encoding='utf-8'?>
<container version='1.0' xmlns='urn:oasis:names:tc:opendocument:xmlns:container'>
  <rootfiles>
    <rootfile full-path='content.opf' media-type='application/oebps-package+xml'/>
  </rootfiles>
</container>"""

    with zipfile.ZipFile(out_path, 'w') as z:
        z.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml', container, compress_type=zipfile.ZIP_DEFLATED)
        for name,data in manifest_files:
            z.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)

def build_pdf_html(book, chapters, cover_path):
    lang = book.get('language','en')
    body = f"""<div class='cover'><img src='file://{cover_path}' style='width:100%;height:100%;object-fit:cover;'/></div>
<div class='title-page'><p class='pub'>PUSTAKA NUAMLAH</p><h1>{xhtml_escape(book['name'])}</h1><p class='author'>{xhtml_escape(book['author'])}</p><p class='meta'>{xhtml_escape(str(book.get('year','')))}</p>{f"<p class='meta'>ISBN {xhtml_escape(book['isbn'])}</p>" if book.get('isbn') else ''}<p class='meta'>{xhtml_escape(book.get('license',''))}</p></div>
<div class='toc'><h2>Daftar Isi</h2><ol>{''.join(f"<li>{xhtml_escape(ch['title'])}</li>" for ch in chapters)}</ol></div>
"""
    for ch in chapters:
        body += f"<div class='chapter'><h1>{xhtml_escape(ch['title'])}</h1>{ch['content_html']}</div>"
    return f"""<!DOCTYPE html><html lang='{lang}'><head><meta charset='utf-8'/>
<style>
@page {{ size: A4; margin: 20mm 18mm 20mm 18mm; }}
body {{ font-family: Georgia, 'Times New Roman', serif; font-size: 11pt; line-height: 1.7; color:#222; }}
.cover {{ page-break-after: always; margin: -20mm -18mm -20mm -18mm; height: 297mm; }}
.cover img {{ display:block; }}
.title-page {{ page-break-after: always; text-align:center; padding-top: 35%; }}
.title-page h1 {{ font-size: 28pt; color:#1a3a5c; margin-bottom:0.5em; }}
.pub {{ font-weight:bold; color:#7a6530; letter-spacing:2px; }}
.author {{ font-size: 16pt; margin:1em 0; }}
.meta {{ color:#555; }}
.toc {{ page-break-after: always; }}
.toc h2 {{ color:#1a3a5c; }}
.chapter {{ page-break-before: always; }}
h1 {{ color:#1a3a5c; font-size: 22pt; margin-top:0; }}
h2 {{ color:#1a3a5c; font-size: 15pt; }}
p {{ text-align: justify; margin: 0.7em 0; }}
blockquote {{ margin: 1em 1.5em; padding-left: 1em; border-left: 3px solid #ccc; color:#444; }}
</style></head><body>{body}</body></html>"""

def html_to_pdf(html_path, pdf_path):
    cmd = ["chromium","--headless","--no-sandbox","--disable-gpu","--print-to-pdf="+str(pdf_path),"--no-pdf-header-footer", str(html_path)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if r.returncode != 0 or not os.path.exists(pdf_path) or os.path.getsize(pdf_path) < 1000:
        # fallback soffice
        tmpdir = Path(pdf_path).parent / '_soffice_tmp'
        tmpdir.mkdir(exist_ok=True)
        r2 = subprocess.run(["soffice","--headless","--norestore","--convert-to","pdf","--outdir",str(tmpdir),str(html_path)], capture_output=True, text=True, timeout=240)
        produced = tmpdir / (Path(html_path).stem + '.pdf')
        if produced.exists():
            shutil.move(str(produced), str(pdf_path))
        shutil.rmtree(tmpdir, ignore_errors=True)
    return os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 1000

def count_pdf_pages(pdf_path):
    try:
        r = subprocess.run(['pdfinfo', str(pdf_path)], capture_output=True, text=True, timeout=30)
        for line in r.stdout.splitlines():
            if line.startswith('Pages:'):
                return int(line.split(':')[1].strip())
    except Exception:
        pass
    # fallback: count /Type /Page
    try:
        data = Path(pdf_path).read_bytes()
        return max(1, data.count(b'/Type /Page') - data.count(b'/Type /Pages'))
    except Exception:
        return 1

def make_book(book, chapters):
    bid = book['id']
    base_name = f"{bid}_{slug(book['name'])[:60]}"
    cover_path = BASE / f"{base_name}.cover.jpg"
    epub_path = BASE / f"{base_name}.epub"
    pdf_path = BASE / f"{base_name}.pdf"
    html_path = BASE / f"{base_name}.html"
    make_cover(book, cover_path)
    build_epub(book, chapters, epub_path, cover_path)
    html_doc = build_pdf_html(book, chapters, cover_path.resolve())
    html_path.write_text(html_doc, encoding='utf-8')
    ok = html_to_pdf(html_path.resolve(), pdf_path.resolve())
    if not ok:
        raise RuntimeError(f'PDF generation failed for {bid}')
    pages = count_pdf_pages(pdf_path)
    html_path.unlink(missing_ok=True)
    return {
        'id': bid,
        'name': book['name'],
        'author': book['author'],
        'year': book.get('year',''),
        'isbn': book.get('isbn',''),
        'description': book.get('description',''),
        'language': book.get('language','en'),
        'source': book.get('source',''),
        'license': book.get('license',''),
        'page_count': pages,
        'epub_path': str(epub_path),
        'pdf_path': str(pdf_path),
        'cover_path': str(cover_path),
    }

if __name__ == '__main__':
    print('builder ready')
