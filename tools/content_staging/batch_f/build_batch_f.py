#!/usr/bin/env python3
import os, io, zipfile, html, uuid, json, re, subprocess, tempfile, textwrap, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).parent
SRC = BASE / 'sources'
OUT = BASE

def clean_gutenberg(text):
    # strip gutenberg header/footer
    m1 = re.search(r'\*\*\* START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK .* \*\*\*', text)
    m2 = re.search(r'\*\*\* END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK .* \*\*\*', text)
    if m1: text = text[m1.end():]
    if m2: text = text[:m2.start()]
    text = text.replace('\r\n','\n').replace('\r','\n')
    # collapse excessive blank lines
    text = re.sub(r'\n{4,}', '\n\n\n', text)
    return text.strip()

def load_src(name):
    p = SRC / name
    return clean_gutenberg(p.read_text(encoding='utf-8', errors='ignore'))

def paras(text):
    # split into paragraphs
    blocks = re.split(r'\n\s*\n', text.strip())
    out = []
    for b in blocks:
        b = re.sub(r'\s+', ' ', b).strip()
        if b:
            out.append(b)
    return out

def html_paras(text, limit=None):
    ps = paras(text)
    if limit: ps = ps[:limit]
    return ''.join(f'<p>{html.escape(p)}</p>' for p in ps if p)

def extract_between(text, start_pat, end_pat, max_chars=12000):
    ms = re.search(start_pat, text, re.I|re.M)
    if not ms: return ''
    rest = text[ms.start():]
    me = re.search(end_pat, rest[ms.end()-ms.start():], re.I|re.M)
    chunk = rest[:(ms.end()-ms.start()+me.start())] if me else rest[:max_chars]
    return chunk.strip()[:max_chars]

def chunk_paras(text, max_chars=8000):
    ps = paras(text)
    out, cur, n = [], [], 0
    for p in ps:
        if n + len(p) > max_chars and cur:
            out.append('\n\n'.join(cur))
            cur, n = [], 0
        cur.append(p); n += len(p)
    if cur: out.append('\n\n'.join(cur))
    return out

def epub_bytes(title, author, lang, chapters, description=''):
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
        nav_items = ''.join(f'<li><a href="ch{i}.xhtml">{html.escape(h)}</a></li>' for i,(h,_) in enumerate(chapters))
        z.writestr('OEBPS/content.opf', f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="uid" version="3.0">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="uid">{uid}</dc:identifier>
    <dc:title>{html.escape(title)}</dc:title>
    <dc:creator>{html.escape(author)}</dc:creator>
    <dc:language>{lang}</dc:language>
    <dc:description>{html.escape(description)}</dc:description>
    <meta property="dcterms:modified">2026-11-27T00:00:00Z</meta>
  </metadata>
  <manifest>
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
    <item id="css" href="style.css" media-type="text/css"/>
    {manifest}
  </manifest>
  <spine>{spine}</spine>
</package>''')
        z.writestr('OEBPS/nav.xhtml', f'''<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head><title>Nav</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body><nav epub:type="toc"><h1>Daftar Isi / Contents</h1><ol>{nav_items}</ol></nav></body></html>''')
        z.writestr('OEBPS/style.css', '''body{font-family:Georgia,serif;margin:1.2em;line-height:1.65;color:#111;} 
h1,h2,h3{line-height:1.3;margin-top:1em;} p{margin:0 0 0.9em 0;text-align:justify;} 
blockquote{margin:1em 1.5em;padding-left:1em;border-left:3px solid #999;color:#333;}
.src{font-size:0.9em;color:#444;font-style:italic;} ul,ol{margin:0 0 1em 1.5em;}
.note{background:#f7f7f7;padding:0.8em;border-left:4px solid #666;}''')
        for i,(h,body) in enumerate(chapters):
            z.writestr(f'OEBPS/ch{i}.xhtml', f'''<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><meta charset="utf-8"/><title>{html.escape(h)}</title>
<link rel="stylesheet" type="text/css" href="style.css"/></head>
<body><section><h1>{html.escape(h)}</h1>{body}</section></body></html>''')
    return buf.getvalue()

def cover_jpg(title, author, path, book_id):
    W,H = 1200,1800
    palettes = [
        ((30,58,95),(201,162,39),(245,240,230)),
        ((62,39,35),(212,175,55),(245,240,230)),
        ((20,60,60),(200,170,80),(240,245,242)),
        ((70,30,50),(210,170,90),(248,242,244)),
        ((25,45,75),(180,200,220),(240,244,250)),
        ((45,65,45),(200,180,100),(242,245,240)),
        ((50,35,70),(195,170,110),(245,242,248)),
        ((75,45,30),(210,185,130),(248,244,238)),
    ]
    bg, accent, textc = palettes[book_id % len(palettes)]
    img = Image.new('RGB',(W,H), bg)
    d = ImageDraw.Draw(img)
    d.rectangle([40,40,W-41,H-41], outline=accent, width=4)
    d.rectangle([60,60,W-61,H-61], outline=accent, width=2)
    d.rectangle([0,0,W,220], fill=tuple(max(0,c-15) for c in bg))
    d.line([(100,220),(W-100,220)], fill=accent, width=3)
    d.rectangle([0,H-260,W,H], fill=tuple(max(0,c-15) for c in bg))
    d.line([(100,H-260),(W-100,H-260)], fill=accent, width=3)

    def font(size, bold=False):
        candidates = [
            '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
            '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf' if bold else '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf',
        ]
        for c in candidates:
            if os.path.exists(c):
                try: return ImageFont.truetype(c, size)
                except: pass
        return ImageFont.load_default()

    def wrap_text(text, fnt, max_w):
        words = text.replace('\n',' ').split()
        lines, cur = [], ''
        for w in words:
            test = (cur + ' ' + w).strip()
            bbox = d.textbbox((0,0), test, font=fnt)
            if bbox[2]-bbox[0] <= max_w:
                cur = test
            else:
                if cur: lines.append(cur)
                cur = w
        if cur: lines.append(cur)
        return lines or [text]

    tsize=68
    tf=font(tsize, True)
    lines = wrap_text(title, tf, W-200)
    while len(lines)>9 and tsize>38:
        tsize-=4; tf=font(tsize,True); lines=wrap_text(title, tf, W-200)
    y=430
    for ln in lines:
        bbox=d.textbbox((0,0), ln, font=tf)
        tw=bbox[2]-bbox[0]
        d.text(((W-tw)/2,y), ln, fill=textc, font=tf)
        y += tsize + 16

    af = font(40, False)
    for ln in wrap_text(author, af, W-220):
        bbox=d.textbbox((0,0), ln, font=af)
        tw=bbox[2]-bbox[0]
        d.text(((W-tw)/2, y+40), ln, fill=accent, font=af)
        y += 56
    d.line([(W//2-120, y+70),(W//2+120, y+70)], fill=accent, width=2)

    pf = font(40, True)
    ptext = 'PUSTAKA NUAMLAH'
    bbox=d.textbbox((0,0), ptext, font=pf)
    d.text(((W-bbox[2]+bbox[0])/2, H-170), ptext, fill=accent, font=pf)
    sf = font(28, False)
    stext = 'Koleksi Domain Publik & Edukasi Terbuka'
    bbox=d.textbbox((0,0), stext, font=sf)
    d.text(((W-bbox[2]+bbox[0])/2, H-120), stext, fill=textc, font=sf)
    img.save(path, 'JPEG', quality=92, optimize=True)

def html_for_pdf(title, author, chapters, description=''):
    body = f'''<div class="cover"><h1>{html.escape(title)}</h1>
<p class="author">{html.escape(author)}</p>
<p class="pub">PUSTAKA NUAMLAH</p>
<p class="desc">{html.escape(description)}</p></div>'''
    toc = '<div class="chapter"><h2>Daftar Isi / Contents</h2><ol>' + ''.join(f'<li>{html.escape(h)}</li>' for h,_ in chapters) + '</ol></div>'
    body += toc
    for h,c in chapters:
        body += f'<div class="chapter"><h2>{html.escape(h)}</h2>{c}</div>'
    return f'''<!DOCTYPE html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>
@page {{ size: A4; margin: 20mm 18mm 20mm 18mm; }}
body {{ font-family: "DejaVu Serif", Georgia, serif; font-size: 11pt; line-height: 1.6; color:#111; }}
.cover {{ page-break-after: always; text-align:center; padding-top:35%; }}
.cover h1 {{ font-size:28pt; margin-bottom:0.5em; }}
.cover .author {{ font-size:14pt; margin-bottom:2em; color:#333; }}
.cover .pub {{ font-size:12pt; letter-spacing:2px; color:#555; margin-top:3em; }}
.cover .desc {{ font-size:10pt; color:#444; margin-top:2em; max-width:32em; margin-left:auto; margin-right:auto; }}
.chapter {{ page-break-before: always; }}
h2 {{ font-size:16pt; margin-top:0; }} h3 {{ font-size:13pt; }}
p {{ margin:0 0 0.8em 0; text-align:justify; }}
blockquote {{ margin:0.8em 1.2em; padding-left:0.8em; border-left:3px solid #999; color:#333; }}
.src {{ font-size:9pt; color:#444; font-style:italic; }}
.note {{ background:#f7f7f7; padding:0.8em; border-left:4px solid #666; margin:1em 0; }}
ul,ol {{ margin:0 0 1em 1.4em; }}
</style></head><body>{body}</body></html>'''

def make_pdf(title, author, chapters, description, outpath):
    htm = html_for_pdf(title, author, chapters, description)
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as f:
        f.write(htm)
        tmp=f.name
    try:
        cmd = ['chromium','--headless','--no-sandbox','--disable-gpu','--print-to-pdf='+str(outpath),'--no-pdf-header-footer', tmp]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if r.returncode != 0 or not os.path.exists(outpath) or os.path.getsize(outpath) < 1000:
            cmd2 = ['soffice','--headless','--norestore','--nolockcheck','--nodefault','--nofirststartwizard','--convert-to','pdf','--outdir',str(Path(outpath).parent), tmp]
            subprocess.run(cmd2, capture_output=True, text=True, timeout=180)
            produced = Path(outpath).parent / (Path(tmp).stem + '.pdf')
            if produced.exists() and str(produced) != str(outpath):
                produced.replace(outpath)
        if not os.path.exists(outpath) or os.path.getsize(outpath) < 1000:
            raise RuntimeError(f'PDF generation failed for {outpath}')
    finally:
        try: os.unlink(tmp)
        except: pass

def count_pdf_pages(path):
    try:
        r = subprocess.run(['pdfinfo', str(path)], capture_output=True, text=True, timeout=30)
        for line in r.stdout.splitlines():
            if line.startswith('Pages:'):
                return int(line.split(':')[1].strip())
    except: pass
    return 1

def wrap_ps(text):
    return html_paras(text)

def study_guide_chapters(cfg):
    """Build substantial study guide chapters from config.
    cfg keys: title, author, lang, is_id(bool), source_name, source_file, about, themes, 
              excerpt_specs: list of (heading, start_pat, end_pat, max_chars, intro)
              analysis_sections: list of (heading, body_html)
              questions: list[str]
              glossary: list of (term, def)
    """
    is_id = cfg.get('is_id', False)
    ch = []
    # About / Front matter
    about = cfg.get('about','')
    src_note = f"<p class='src'>Sumber teks domain publik / Public domain source: {html.escape(cfg.get('source_name',''))}</p>" if cfg.get('source_name') else ""
    ch.append(("Tentang Buku Ini" if is_id else "About This Edition", f"{wrap_ps(about)}{src_note}"))

    # Context
    ctx = cfg.get('context','')
    if ctx:
        ch.append(("Konteks dan Latar Belakang" if is_id else "Context and Background", wrap_ps(ctx)))

    # Themes
    themes = cfg.get('themes', [])
    if themes:
        body = '<p>' + ('Buku ini mengangkat beberapa tema utama:' if is_id else 'This work explores several major themes:') + '</p><ul>'
        for t,d in themes:
            body += f'<li><strong>{html.escape(t)}</strong>: {html.escape(d)}</li>'
        body += '</ul>'
        ch.append(("Tema Utama" if is_id else "Major Themes", body))

    # Excerpts from PD source
    src_text = load_src(cfg['source_file']) if cfg.get('source_file') else ''
    for spec in cfg.get('excerpt_specs', []):
        heading, start_pat, end_pat, max_chars, intro = spec
        excerpt = extract_between(src_text, start_pat, end_pat, max_chars=max_chars) if src_text else ''
        if not excerpt:
            # fallback: take a chunk
            excerpt = src_text[:max_chars] if src_text else ''
        body = ''
        if intro:
            body += f'<p><em>{html.escape(intro)}</em></p>'
        body += '<div class="note"><p class="src">' + ('Kutipan dari teks domain publik:' if is_id else 'Excerpt from public domain text:') + '</p></div>'
        # render excerpt as paragraphs, preserve some breaks
        for p in paras(excerpt):
            if len(p) < 5: continue
            body += f'<p>{html.escape(p)}</p>'
        ch.append((heading, body))

    # Analysis sections
    for heading, body_html in cfg.get('analysis_sections', []):
        ch.append((heading, body_html))

    # Discussion questions
    qs = cfg.get('questions', [])
    if qs:
        body = '<p>' + ('Gunakan pertanyaan berikut untuk diskusi atau refleksi pribadi:' if is_id else 'Use these questions for discussion or personal reflection:') + '</p><ol>'
        for q in qs:
            body += f'<li>{html.escape(q)}</li>'
        body += '</ol>'
        ch.append(("Pertanyaan Diskusi" if is_id else "Discussion Questions", body))

    # Glossary
    gl = cfg.get('glossary', [])
    if gl:
        body = '<dl>'
        for term, definition in gl:
            body += f'<dt><strong>{html.escape(term)}</strong></dt><dd>{html.escape(definition)}</dd>'
        body += '</dl>'
        ch.append(("Glosarium" if is_id else "Glossary", body))

    # Closing
    closing = cfg.get('closing','')
    if closing:
        ch.append(("Penutup" if is_id else "Closing Notes", wrap_ps(closing)))
    return ch
