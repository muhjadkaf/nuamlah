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
    """Build substantial study guide chapters from config."""
    is_id = cfg.get('is_id', False)
    ch = []
    if cfg.get('chapters_override'):
        ch.extend(cfg['chapters_override'])
        # still add questions/glossary/closing if present
        qs = cfg.get('questions', [])
        if qs:
            body = '<p>' + ('Gunakan pertanyaan berikut untuk diskusi atau refleksi pribadi:' if is_id else 'Use these questions for discussion or personal reflection:') + '</p><ol>'
            for q in qs: body += f'<li>{html.escape(q)}</li>'
            body += '</ol>'
            ch.append(("Pertanyaan Diskusi" if is_id else "Discussion Questions", body))
        gl = cfg.get('glossary', [])
        if gl:
            body = '<dl>'
            for term, definition in gl: body += f'<dt><strong>{html.escape(term)}</strong></dt><dd>{html.escape(definition)}</dd>'
            body += '</dl>'
            ch.append(("Glosarium" if is_id else "Glossary", body))
        closing = cfg.get('closing','')
        if closing: ch.append(("Penutup" if is_id else "Closing Notes", wrap_ps(closing)))
        return ch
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

BOOK_CONFIGS = []

BOOK_CONFIGS.append({
  "id":102, "name":"Frankenstein: Panduan Belajar dan Ringkasan", "author":"Mary Shelley (adaptasi edukatif oleh Tim Pustaka Namlah)",
  "year":1818, "isbn":"", "lang":"id", "description":"Panduan belajar lengkap untuk Frankenstein karya Mary Shelley. Berisi ringkasan, konteks sejarah, kutipan teks domain publik, analisis tema, dan pertanyaan diskusi untuk pembaca Indonesia.",
  "source":"Project Gutenberg #84 - Frankenstein; or, The Modern Prometheus by Mary Wollstonecraft Shelley (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #84 - Frankenstein (Mary Shelley, 1818)",
  "source_file":"frankenstein.txt", "is_id":True,
  "about":"Frankenstein; or, The Modern Prometheus adalah novel karya Mary Shelley yang pertama kali terbit anonim pada 1818. Karya ini sering dianggap sebagai salah satu fondasi fiksi ilmiah modern sekaligus novel Gotik yang mendalam. Panduan ini disusun untuk membantu pembaca Indonesia memahami alur, tokoh, tema, dan pertanyaan etis dalam novel tersebut. Edisi ini memuat kutipan asli dari teks domain publik berbahasa Inggris disertai penjelasan dan materi belajar dalam bahasa Indonesia.",
  "context":"Mary Shelley menulis Frankenstein ketika berusia 18 tahun, dalam suasana kompetisi cerita hantu bersama Percy Bysshe Shelley, Lord Byron, dan John Polidori di Jenewa tahun 1816. Latar ilmiah abad ke-19, termasuk diskusi tentang galvanisme, listrik, dan batas-batas ilmu pengetahuan, memengaruhi imajinasi novel ini. Novel ini juga lahir dari kegelisahan Romantik: kekaguman pada alam, perhatian pada emosi, dan kritik terhadap ambisi manusia yang melampaui batas.",
  "themes":[
    ("Ambisi dan tanggung jawab","Victor Frankenstein mengejar pengetahuan tanpa mempertimbangkan tanggung jawab moral atas ciptaannya."),
    ("Isolasi dan penolakan","Makhluk yang diciptakan Victor mengalami kesepian dan penolakan, yang kemudian membentuk kemarahannya."),
    ("Penciptaan dan akibat","Novel menanyakan siapa yang bertanggung jawab ketika sebuah ciptaan menyebabkan penderitaan."),
    ("Alam dan yang sublim","Lanskap pegunungan Alpen dan Arktik mencerminkan keadaan batin tokoh serta kekuatan alam."),
    ("Etika ilmu pengetahuan","Karya ini relevan dengan perdebatan modern tentang batas eksperimen, teknologi, dan kecerdasan buatan."),
  ],
  "excerpt_specs":[
    ("Kutipan: Surat Walton dan Awal Petualangan", r"Letter 1", r"Letter 4", 11000, "Bagian pembuka novel disampaikan melalui surat-surat Robert Walton. Kutipan ini memperkenalkan kerangka naratif dan ambisi penjelajahan."),
    ("Kutipan: Victor Frankenstein dan Pendidikan Sains", r"Chapter 2", r"Chapter 4", 11000, "Victor menceritakan masa mudanya, minat pada filsafat alam, dan dorongan yang membawanya pada eksperimen penciptaan."),
    ("Kutipan: Penciptaan dan Penyesalan", r"Chapter 5", r"Chapter 7", 11000, "Momen penciptaan makhluk menjadi titik balik. Victor tidak menemukan kejayaan, melainkan ketakutan dan penyesalan."),
    ("Kutipan: Suara Sang Makhluk", r"Chapter 11", r"Chapter 13", 12000, "Bagian ini penting karena memberikan suara kepada sang makhluk. Pembaca diajak memahami penderitaan, pembelajaran, dan keinginannya diterima."),
    ("Kutipan: Konfrontasi dan Tuntutan", r"Chapter 17", r"Chapter 20", 11000, "Sang makhluk menuntut tanggung jawab dari penciptanya. Konflik moral antara Victor dan ciptaannya mencapai ketegangan baru."),
  ],
  "analysis_sections":[
    ("Analisis Tokoh", "<p><strong>Victor Frankenstein</strong> adalah ilmuwan ambisius yang tergoda oleh kemungkinan melampaui batas manusia. Tragedinya bukan hanya kegagalan ilmiah, tetapi kegagalan moral: ia menolak tanggung jawab atas makhluk yang ia hidupkan.</p><p><strong>Sang Makhluk</strong> sering disalahpahami sebagai monster semata. Dalam novel, ia menunjukkan kemampuan berpikir, belajar bahasa, dan merasakan kasih sayang. Kekerasannya tumbuh dari penolakan sosial yang berulang.</p><p><strong>Robert Walton</strong> berfungsi sebagai cermin bagi Victor. Ia juga memiliki ambisi besar, tetapi masih memiliki kesempatan untuk belajar dari kisah Victor.</p>"),
    ("Nilai dan Relevansi untuk Pembaca", "<p>Frankenstein mengajak pembaca bertanya: apakah segala sesuatu yang dapat dilakukan harus dilakukan? Pertanyaan ini relevan dalam diskusi tentang bioteknologi, kecerdasan buatan, dan rekayasa genetika. Novel ini juga mengajarkan empati: penilaian berdasarkan rupa dapat menghasilkan ketidakadilan yang menghancurkan.</p><p>Dalam konteks pendidikan, karya ini melatih kemampuan membaca kritis, memahami sudut pandang ganda, dan mengaitkan sastra klasik dengan persoalan etika masa kini.</p>"),
  ],
  "questions":[
    "Mengapa Victor merasa ngeri setelah makhluk ciptaannya hidup? Apa yang diungkapkan reaksi ini tentang dirinya?",
    "Apakah sang makhluk sepenuhnya bertanggung jawab atas tindak kekerasannya? Jelaskan dengan bukti dari cerita.",
    "Bagaimana novel ini menggambarkan hubungan antara ilmu pengetahuan dan tanggung jawab moral?",
    "Apa peran alam dalam mencerminkan emosi tokoh-tokoh utama?",
    "Jika Anda berada di posisi Walton, keputusan apa yang akan Anda ambil setelah mendengar kisah Victor?"
  ],
  "glossary":[
    ("Gotik","Genre sastra yang menonjolkan suasana misterius, ketakutan, dan emosi kuat."),
    ("Galvanisme","Teori/eksperimen abad ke-18/19 tentang rangsangan listrik pada otot makhluk hidup."),
    ("Sublim","Pengalaman estetis yang menimbulkan kekaguman bercampur takut, sering terkait alam besar."),
    ("Naratif bingkai","Cerita di dalam cerita; Frankenstein memakai surat Walton dan kisah Victor."),
    ("Etika","Kajian tentang apa yang benar, salah, dan tanggung jawab moral dalam tindakan manusia."),
  ],
  "closing":"Panduan ini tidak menggantikan novel lengkap, tetapi membantu pembaca memasuki dunia Frankenstein dengan lebih percaya diri. Bacalah kutipan asli dengan saksama, perhatikan perubahan sudut pandang, dan gunakan pertanyaan diskusi untuk memperdalam pemahaman."
})

BOOK_CONFIGS.append({
  "id":103, "name":"The Strange Case of Dr Jekyll and Mr Hyde: Study Guide", "author":"Robert Louis Stevenson (educational adaptation by Pustaka Namlah Team)",
  "year":1886, "isbn":"", "lang":"en", "description":"A comprehensive study guide to Stevenson's Strange Case of Dr Jekyll and Mr Hyde, with public-domain excerpts, context, analysis, and discussion questions.",
  "source":"Project Gutenberg #43 - The Strange Case of Dr. Jekyll and Mr. Hyde (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #43 - Strange Case of Dr Jekyll and Mr Hyde (R. L. Stevenson, 1886)",
  "source_file":"jekyll_hyde.txt", "is_id":False,
  "about":"Robert Louis Stevenson's Strange Case of Dr Jekyll and Mr Hyde is a classic novella about duality, reputation, and the hidden sides of human nature. This study guide combines public-domain excerpts with educational commentary to help readers understand the story's narrative structure, Victorian context, and enduring ethical questions.",
  "context":"Published in 1886, the novella reflects Victorian anxieties about respectability, science, crime, and the divided self. London in the story is both a real city and a symbolic landscape: foggy streets, locked doors, and respectable facades conceal unsettling truths. Stevenson wrote the tale rapidly, and its tight structure contributes to its lasting power.",
  "themes":[
    ("Duality of human nature","Jekyll and Hyde dramatize the coexistence of good and evil impulses within one person."),
    ("Reputation and secrecy","Victorian respectability pressures characters to hide desire, shame, and transgression."),
    ("Science and ethics","Jekyll's experiment raises questions about scientific ambition and moral accountability."),
    ("Urban mystery","The London setting amplifies suspense and symbolizes hidden moral darkness."),
    ("Addiction and loss of control","Jekyll's transformations suggest how repeated surrender to desire can erode freedom."),
  ],
  "excerpt_specs":[
    ("Excerpt: Story of the Door", r"STORY OF THE DOOR", r"SEARCH FOR MR. HYDE", 11000, "The opening chapter introduces Mr. Utterson and the mysterious door, establishing suspense and moral unease."),
    ("Excerpt: Search for Mr. Hyde", r"SEARCH FOR MR. HYDE", r"DR. JEKYLL WAS QUITE AT EASE", 11000, "Utterson's investigation deepens the mystery around Hyde and his connection to Jekyll."),
    ("Excerpt: Dr. Jekyll Was Quite at Ease / The Carew Murder Case", r"DR. JEKYLL WAS QUITE AT EASE", r"INCIDENT OF THE LETTER", 12000, "These chapters show the tension between public calm and hidden violence, including the shocking murder case."),
    ("Excerpt: Incident of the Letter and Remarkable Incident", r"INCIDENT OF THE LETTER", r"INCIDENT OF DR. LANYON", 11000, "The narrative tightens as evidence, letters, and strange behavior complicate the case."),
    ("Excerpt: Henry Jekyll's Full Statement", r"HENRY JEKYLL'S FULL STATEMENT", r"\*\*\* END OF", 14000, "Jekyll's confession reveals the philosophical and moral meaning behind the transformations."),
  ],
  "analysis_sections":[
    ("Narrative Design", "<p>Stevenson tells the story largely through Mr. Utterson, a lawyer who values reason and restraint. This choice delays the full truth and makes the final revelations more powerful. The reader discovers the horror through documents, testimonies, and gradual clues, mirroring a legal investigation.</p><p>The fragmented structure also reflects the theme of divided identity: the truth cannot be seen from one perspective alone.</p>"),
    ("Moral and Psychological Reading", "<p>Jekyll does not create evil from nothing; he creates a way to separate and indulge it. The novella therefore asks whether evil can be compartmentalized safely. Jekyll's failure suggests that moral responsibility cannot be outsourced to another self.</p><p>Hyde's physical repulsiveness symbolizes moral corruption, but Stevenson also suggests that evil may be disturbing because it is recognizably human.</p>"),
  ],
  "questions":[
    "Why does Stevenson choose Utterson, rather than Jekyll, as the primary focal character for much of the story?",
    "Is Jekyll a victim of Hyde, or responsible for creating him? Defend your view.",
    "How does the setting of London contribute to the novella's themes?",
    "What does the story suggest about the relationship between reputation and morality?",
    "Can the novella be read as a critique of scientific ambition? Why or why not?"
  ],
  "glossary":[
    ("Novella","A work of fiction longer than a short story but shorter than a full novel."),
    ("Duality","The condition of having two contrasting parts or aspects."),
    ("Victorian","Relating to the reign of Queen Victoria (1837-1901), often associated with strict social norms."),
    ("Allegory","A story in which characters and events symbolize deeper moral or political meanings."),
    ("Foreshadowing","A narrative technique that hints at events to come."),
  ],
  "closing":"Stevenson's novella remains powerful because it turns an inner moral struggle into a gripping mystery. Readers can use this guide to trace clues, examine character motives, and reflect on the dangers of dividing conscience from action."
})

BOOK_CONFIGS.append({
  "id":104, "name":"The Adventures of Tom Sawyer: Panduan Edukasi", "author":"Mark Twain (adaptasi edukatif oleh Tim Pustaka Namlah)",
  "year":1876, "isbn":"", "lang":"id", "description":"Panduan edukasi untuk The Adventures of Tom Sawyer karya Mark Twain. Menyajikan kutipan domain publik, ringkasan, analisis karakter, dan kegiatan belajar.",
  "source":"Project Gutenberg #74 - The Adventures of Tom Sawyer (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #74 - The Adventures of Tom Sawyer (Mark Twain, 1876)",
  "source_file":"tom_sawyer.txt", "is_id":True,
  "about":"The Adventures of Tom Sawyer adalah novel klasik Mark Twain tentang masa kanak-kanak, petualangan, dan pertumbuhan moral di kota kecil St. Petersburg, Missouri. Panduan ini membantu pembaca Indonesia menikmati humor, konflik, dan nilai-nilai dalam cerita, sambil tetap membaca kutipan asli teks domain publik.",
  "context":"Mark Twain menerbitkan novel ini pada 1876. Cerita berlatar sebelum Perang Saudara Amerika, di komunitas tepi Sungai Mississippi. Twain menggunakan pengalaman masa kecilnya dan gaya bahasa yang hidup untuk menggambarkan dunia anak-anak dengan jujur, lucu, dan kadang kritis terhadap masyarakat dewasa.",
  "themes":[
    ("Petualangan dan imajinasi","Tom melihat dunia melalui permainan, fantasi, dan keberanian khas anak-anak."),
    ("Persahabatan","Hubungan Tom, Huck, dan Joe Harper menunjukkan kesetiaan dan solidaritas."),
    ("Hati nurani dan keberanian moral","Tom belajar mengambil keputusan benar meski takut, terutama dalam kasus Muff Potter."),
    ("Kebebasan dan aturan sosial","Tokoh anak-anak sering berhadapan dengan aturan orang dewasa, sekolah, dan gereja."),
    ("Pertumbuhan karakter","Humor Twain tidak menghilangkan proses belajar tentang tanggung jawab dan empati."),
  ],
  "excerpt_specs":[
    ("Kutipan: Tom dan Pagar yang Terkenal", r"CHAPTER I", r"CHAPTER IV", 11000, "Bagian awal memperkenalkan Tom, Bibi Polly, dan episode terkenal mengecat pagar."),
    ("Kutipan: Petualangan dan Dunia Anak-anak", r"CHAPTER VI", r"CHAPTER IX", 11000, "Kutipan ini menampilkan kehidupan sekolah, permainan, dan hubungan sosial Tom."),
    ("Kutipan: Malam di Kuburan", r"CHAPTER IX", r"CHAPTER XII", 12000, "Peristiwa di kuburan mengubah cerita dari petualangan ringan menjadi misteri yang menegangkan."),
    ("Kutipan: Hati Nurani Tom", r"CHAPTER XXIII", r"CHAPTER XXVI", 11000, "Tom menghadapi dilema moral terkait Muff Potter dan kebenaran yang ia ketahui."),
    ("Kutipan: Gua dan Penutup Petualangan", r"CHAPTER XXXI", r"CONCLUSION", 12000, "Bagian akhir membawa ketegangan, keberanian, dan penyelesaian petualangan Tom dan Becky."),
  ],
  "analysis_sections":[
    ("Humor dan Kritik Sosial", "<p>Mark Twain memakai humor untuk mengkritik kebiasaan masyarakat tanpa menjadi menggurui. Adegan Tom mengecat pagar, misalnya, bukan hanya lucu tetapi juga cerdas secara psikologis: Tom membuat pekerjaan tampak menarik sehingga anak lain ingin melakukannya.</p><p>Twain juga menampilkan dunia dewasa yang kadang keras, munafik, atau takut pada perbedaan, terlihat dari perlakuan terhadap Huck Finn.</p>"),
    ("Pelajaran untuk Pembaca Muda", "<p>Novel ini dapat dibaca sebagai cerita petualangan, tetapi juga sebagai kisah pembentukan karakter. Tom membuat kesalahan, takut, dan kadang mencari perhatian, namun ia juga mampu bertindak berani demi kebenaran. Pembaca dapat belajar bahwa keberanian bukan berarti tidak takut, melainkan tetap melakukan hal yang benar meskipun takut.</p>"),
  ],
  "questions":[
    "Apa yang membuat adegan pagar menjadi begitu berkesan dan lucu?",
    "Bagaimana Twain menggambarkan perbedaan antara dunia anak-anak dan dunia orang dewasa?",
    "Mengapa keputusan Tom dalam kasus Muff Potter penting bagi perkembangan karakternya?",
    "Bagaimana sikap masyarakat terhadap Huck Finn mencerminkan nilai sosial pada masa itu?",
    "Pelajaran apa yang masih relevan dari novel ini untuk pembaca masa kini?"
  ],
  "glossary":[
    ("Satire","Gaya menyindir untuk mengkritik perilaku atau kebiasaan sosial."),
    ("Dialek","Variasi bahasa yang digunakan kelompok tertentu, sering dipakai Twain untuk realistis."),
    ("Protagonis","Tokoh utama dalam cerita."),
    ("Dilema moral","Situasi ketika seseorang harus memilih antara tindakan yang sama-sama sulit secara etis."),
    ("Narasi","Cara cerita disampaikan oleh penulis atau pencerita."),
  ],
  "closing":"Tom Sawyer tetap hidup karena memadukan tawa, ketegangan, dan kehangatan. Panduan ini mengajak pembaca melihat bahwa cerita petualangan klasik juga dapat menjadi ruang belajar tentang keberanian, kejujuran, dan empati."
})

BOOK_CONFIGS.append({
  "id":105, "name":"Little Women: Study Guide and Learning Companion", "author":"Louisa May Alcott (educational adaptation by Pustaka Namlah Team)",
  "year":1868, "isbn":"", "lang":"en", "description":"A study companion for Louisa May Alcott's Little Women, featuring public-domain excerpts, historical context, character analysis, and learning activities.",
  "source":"Project Gutenberg #514 - Little Women (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #514 - Little Women (Louisa May Alcott, 1868)",
  "source_file":"little_women.txt", "is_id":False,
  "about":"Little Women follows the four March sisters—Meg, Jo, Beth, and Amy—as they grow up during and after the American Civil War. This guide offers selected public-domain excerpts, background, and study support for readers exploring the novel's themes of family, ambition, gender, and moral growth.",
  "context":"Louisa May Alcott drew on her own family experiences in creating the March household. Published in 1868, the novel reflects nineteenth-century American domestic life, women's limited social options, and the pressures of poverty, duty, and personal aspiration. Its enduring appeal comes from its warm characterization and honest portrayal of growing up.",
  "themes":[
    ("Family and sisterhood","The bond among the March sisters shapes their choices, conflicts, and growth."),
    ("Ambition and creativity","Jo's writing and Amy's art show different forms of female ambition."),
    ("Moral growth","The novel values kindness, patience, humility, and self-knowledge."),
    ("Gender and society","The sisters navigate expectations about womanhood, work, and marriage."),
    ("Poverty and generosity","The March family has little money but practices empathy and generosity."),
  ],
  "excerpt_specs":[
    ("Excerpt: Playing Pilgrims", r"CHAPTER ONE", r"CHAPTER THREE", 12000, "The opening introduces the March sisters, their personalities, and family values."),
    ("Excerpt: Jo Meets Apollyon / Good Deeds", r"CHAPTER SEVEN", r"CHAPTER TEN", 11000, "These chapters show temper, friendship, and moral lessons in everyday family life."),
    ("Excerpt: Castles in the Air", r"CHAPTER THIRTEEN", r"CHAPTER FIFTEEN", 11000, "The sisters' dreams reveal their individual ambitions and inner lives."),
    ("Excerpt: Dark Days", r"CHAPTER EIGHTEEN", r"CHAPTER TWENTY", 12000, "Illness and fear bring the family together and test their resilience."),
    ("Excerpt: Literary Lessons and New Impressions", r"CHAPTER TWENTY-SEVEN", r"CHAPTER THIRTY", 11000, "Jo's literary efforts and social experiences show the tension between ambition and integrity."),
  ],
  "analysis_sections":[
    ("Character Portraits", "<p><strong>Jo March</strong> is independent, creative, and impatient with social expectations. Her desire to write makes her one of literature's memorable portraits of artistic ambition. <strong>Meg</strong> struggles between admiration for comfort and loyalty to simple values. <strong>Beth</strong> represents gentleness and quiet moral strength, while <strong>Amy</strong> grows from vanity toward maturity and artistic purpose.</p>"),
    ("Why the Novel Endures", "<p>Little Women endures because it treats domestic life as meaningful. The novel does not need epic battles to explore courage; it finds drama in family relationships, personal flaws, and moral choices. Readers can still recognize the sisters' hopes, jealousies, generosity, and desire to become themselves.</p>"),
  ],
  "questions":[
    "How does each March sister define success differently?",
    "In what ways does the novel challenge or accept nineteenth-century gender expectations?",
    "Why is Jo's writing important to her identity?",
    "How does the family respond to hardship, and what values guide them?",
    "Which sister changes the most over the course of the selected chapters? Explain."
  ],
  "glossary":[
    ("Domestic novel","A novel focused on home, family, and everyday relationships."),
    ("Coming of age","A story about growing up and developing maturity."),
    ("Civil War","The American war (1861-1865) between the Union and the Confederacy."),
    ("Moral didacticism","Teaching moral lessons through literature."),
    ("Ambition","A strong desire to achieve something, such as success or recognition."),
  ],
  "closing":"This guide is meant to help readers see Little Women not only as a beloved family story but also as a thoughtful exploration of character, creativity, and social expectation."
})

BOOK_CONFIGS.append({
  "id":106, "name":"The Count of Monte Cristo: Ringkasan dan Kajian", "author":"Alexandre Dumas (adaptasi edukatif oleh Tim Pustaka Namlah)",
  "year":1844, "isbn":"", "lang":"id", "description":"Panduan kajian untuk The Count of Monte Cristo karya Alexandre Dumas. Memuat kutipan domain publik, ringkasan alur, analisis tokoh, dan refleksi etis.",
  "source":"Project Gutenberg #1184 - The Count of Monte Cristo (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #1184 - The Count of Monte Cristo (Alexandre Dumas, 1844)",
  "source_file":"monte_cristo.txt", "is_id":True,
  "about":"The Count of Monte Cristo adalah novel petualangan dan balas dendam karya Alexandre Dumas. Kisah Edmond Dantès, seorang pelaut muda yang dikhianati dan dipenjara secara tidak adil, telah menjadi salah satu cerita paling terkenal dalam sastra dunia. Panduan ini menyajikan kutipan teks domain publik, ringkasan, dan kajian untuk pembaca Indonesia.",
  "context":"Novel ini terbit sebagai serial pada 1844-1846. Dumas menulis di Prancis abad ke-19, masa pergolakan politik setelah era Napoleon. Latar sejarah ini penting karena harapan, ketakutan, dan intrik politik memengaruhi nasib Edmond Dantès. Novel ini memadukan aksi, misteri, transformasi identitas, dan pertanyaan moral tentang keadilan.",
  "themes":[
    ("Ketidakadilan dan balas dendam","Pengkhianatan terhadap Dantès memicu pencarian pembalasan yang rumit."),
    ("Identitas dan transformasi","Edmond berubah menjadi Count of Monte Cristo, menyembunyikan masa lalu dan kekuatannya."),
    ("Keadilan ilahi dan manusia","Novel mempertanyakan apakah balas dendam manusia dapat menjadi keadilan."),
    ("Kesabaran dan kecerdasan","Pelarian dan rencana Dantès menunjukkan perencanaan panjang dan disiplin."),
    ("Pengampunan","Di balik balas dendam, novel juga menyentuh batas dan biaya dari kebencian."),
  ],
  "excerpt_specs":[
    ("Kutipan: Marseilles dan Kedatangan Pharaon", r"Chapter 1\.", r"Chapter 5\.", 11000, "Awal cerita memperkenalkan Edmond Dantès, harapan hidupnya, dan bibit iri yang akan menghancurkannya."),
    ("Kutipan: Pengkhianatan dan Penangkapan", r"Chapter 5\.", r"Chapter 8\.", 11000, "Bagian ini menunjukkan bagaimana surat dan fitnah mengubah nasib Dantès secara tragis."),
    ("Kutipan: Château d'If", r"Chapter 8\.", r"Chapter 15\.", 12000, "Penjara menjadi ruang penderitaan sekaligus pendidikan bagi Dantès, terutama melalui pertemuan dengan Abbé Faria."),
    ("Kutipan: Harta dan Kelahiran Kembali", r"Chapter 20\.", r"Chapter 24\.", 11000, "Setelah melarikan diri, Dantès menemukan harta Monte Cristo dan mulai merancang identitas barunya."),
    ("Kutipan: Kembalinya Sang Count", r"Chapter 30\.", r"Chapter 34\.", 11000, "Kemunculan Count of Monte Cristo di Paris menandai dimulainya tahap baru: penyelidikan dan rencana balas dendam."),
  ],
  "analysis_sections":[
    ("Mengapa Cerita Ini Begitu Kuat?", "<p>Daya tarik Monte Cristo terletak pada transformasi total tokoh utamanya. Edmond Dantès bukan hanya lolos dari penjara; ia membangun kembali dirinya dengan pengetahuan, kekayaan, dan kendali diri. Pembaca merasakan kepuasan saat ketidakadilan terungkap, tetapi juga diajak bertanya: kapan balas dendam menjadi terlalu jauh?</p>"),
    ("Kajian Etis", "<p>Novel ini menempatkan pembaca dalam ketegangan moral. Kita ingin para pengkhianat dihukum, tetapi metode Dantès sering merugikan orang lain yang tidak bersalah. Dumas menunjukkan bahwa kebencian yang lama dipelihara dapat menggerogoti kemanusiaan, bahkan ketika alasannya dapat dipahami.</p>"),
  ],
  "questions":[
    "Siapa tokoh yang paling bertanggung jawab atas penderitaan Edmond Dantès? Mengapa?",
    "Bagaimana pengalaman di penjara mengubah Dantès?",
    "Apakah Count of Monte Cristo bertindak sebagai agen keadilan atau pelaku balas dendam?",
    "Apa risiko moral dari menyamakan balas dendam dengan keadilan?",
    "Bagaimana identitas baru membantu dan sekaligus membatasi Edmond?"
  ],
  "glossary":[
    ("Balas dendam","Tindakan membalas kesalahan dengan kerugian atau penderitaan terhadap pelaku."),
    ("Intrik politik","Rencana tersembunyi yang melibatkan kekuasaan atau pemerintahan."),
    ("Identitas samaran","Kepribadian atau nama palsu yang digunakan untuk menyembunyikan jati diri."),
    ("Transformasi","Perubahan besar dalam diri, bentuk, atau keadaan seseorang."),
    ("Keadilan","Prinsip memberi hak, hukuman, atau perlakuan yang setara dan layak."),
  ],
  "closing":"Monte Cristo adalah kisah yang mendebarkan sekaligus menggugah. Panduan ini membantu pembaca menelusuri lapisan petualangan, penderitaan, kecerdasan, dan pertanyaan moral yang membuat novel ini abadi."
})

BOOK_CONFIGS.append({
  "id":107, "name":"Leviathan: Selected Chapters Study Guide", "author":"Thomas Hobbes (educational adaptation by Pustaka Namlah Team)",
  "year":1651, "isbn":"", "lang":"en", "description":"A study guide to selected chapters of Hobbes's Leviathan, with public-domain excerpts, context, and political philosophy analysis.",
  "source":"Project Gutenberg #3207 - Leviathan (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #3207 - Leviathan (Thomas Hobbes, 1651)",
  "source_file":"leviathan.txt", "is_id":False,
  "about":"Thomas Hobbes's Leviathan is a foundational work of political philosophy. Written during the turmoil of the English Civil War, it argues for a strong common authority to prevent conflict and insecurity. This guide selects key public-domain passages and explains their arguments for modern readers.",
  "context":"Hobbes lived through civil war, political instability, and fear of violent disorder. These experiences shaped his view that without a common power to keep people in awe, life becomes insecure. Leviathan examines human nature, the social contract, sovereignty, and the relationship between religion and political authority.",
  "themes":[
    ("State of nature","Hobbes imagines life without government as insecure and conflict-prone."),
    ("Social contract","Individuals authorize a sovereign to secure peace and order."),
    ("Sovereignty","A common power must be strong enough to prevent return to conflict."),
    ("Fear and security","Fear of violent death motivates political agreement."),
    ("Law and authority","Civil laws depend on the authority that enforces them."),
  ],
  "excerpt_specs":[
    ("Excerpt: Of Man and Human Nature", r"CHAPTER I\.|CHAPTER I\b", r"CHAPTER VI\.|CHAPTER VI\b", 12000, "Hobbes begins by examining sense, imagination, and human thought as the basis of political theory."),
    ("Excerpt: Of the Passions and Speech", r"CHAPTER VI\.|CHAPTER VI\b", r"CHAPTER X\.|CHAPTER X\b", 11000, "These chapters explore desires, aversions, and communication, showing how Hobbes builds politics from psychology."),
    ("Excerpt: Of the Natural Condition of Mankind", r"CHAPTER XIII\.|CHAPTER XIII\b", r"CHAPTER XV\.|CHAPTER XV\b", 12000, "One of the most famous sections of Leviathan, describing the state of nature and insecurity."),
    ("Excerpt: Of the First and Second Natural Laws", r"CHAPTER XIV\.|CHAPTER XIV\b", r"CHAPTER XVI\.|CHAPTER XVI\b", 12000, "Hobbes argues that reason points toward seeking peace and making covenants."),
    ("Excerpt: Of Commonwealth", r"CHAPTER XVII\.|CHAPTER XVII\b", r"CHAPTER XIX\.|CHAPTER XIX\b", 12000, "Hobbes explains why people create a commonwealth and authorize a sovereign."),
  ],
  "analysis_sections":[
    ("Understanding Hobbes's Argument", "<p>Hobbes's argument moves step by step: from human nature, to conflict in the absence of authority, to the rational need for a social contract. He is often remembered for the phrase describing life in the state of nature as solitary, poor, nasty, brutish, and short. But his larger aim is to explain why peace requires political authority.</p>"),
    ("Modern Relevance and Critiques", "<p>Leviathan remains relevant to debates about security, rights, and state power. Critics argue that Hobbes underestimates cooperation and overstates the need for absolute sovereignty. Supporters note his realism about fear, instability, and the value of civil peace. A balanced reading considers both the power and limits of his model.</p>"),
  ],
  "questions":[
    "What does Hobbes mean by the 'state of nature'?",
    "Why does Hobbes think individuals would agree to a sovereign authority?",
    "Is Hobbes too pessimistic about human nature? Give reasons.",
    "How does Hobbes connect security with liberty?",
    "What criticisms can be made of Hobbes's view of sovereignty?"
  ],
  "glossary":[
    ("Sovereign","The supreme authority in a political community."),
    ("Social contract","An agreement among individuals to form political authority or accept obligations."),
    ("State of nature","A hypothetical condition without government or common authority."),
    ("Commonwealth","A political community organized for common peace and defense."),
    ("Covenant","A binding agreement or promise."),
  ],
  "closing":"Hobbes challenges readers to think seriously about order, fear, and obligation. Even those who disagree with his conclusions can learn from the clarity and force of his political reasoning."
})

BOOK_CONFIGS.append({
  "id":108, "name":"Utilitarianism: Panduan Memahami Etika Kebahagiaan", "author":"John Stuart Mill (adaptasi edukatif oleh Tim Pustaka Namlah)",
  "year":1863, "isbn":"", "lang":"id", "description":"Panduan berbahasa Indonesia untuk memahami Utilitarianism karya John Stuart Mill, dengan kutipan domain publik, penjelasan konsep, dan pertanyaan refleksi.",
  "source":"Project Gutenberg #11224 - Utilitarianism (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #11224 - Utilitarianism (John Stuart Mill, 1863)",
  "source_file":"utilitarianism.txt", "is_id":True,
  "about":"Utilitarianism adalah esai filsafat moral karya John Stuart Mill yang membela prinsip utilitas: tindakan yang benar adalah tindakan yang cenderung meningkatkan kebahagiaan. Panduan ini membantu pembaca Indonesia memahami argumen Mill melalui kutipan teks domain publik, penjelasan istilah, dan contoh reflektif.",
  "context":"John Stuart Mill menulis di Inggris abad ke-19, dalam tradisi utilitarian yang juga dikaitkan dengan Jeremy Bentham. Mill tidak sekadar mengulang Bentham; ia menegaskan bahwa kualitas kesenangan juga penting, bukan hanya kuantitas. Esai ini menjawab kritik umum terhadap utilitarianisme, seperti tuduhan bahwa teori ini merendahkan manusia menjadi pengejar kesenangan semata.",
  "themes":[
    ("Prinsip kebahagiaan","Tindakan dinilai dari kecenderungannya menghasilkan kebahagiaan atau mengurangi penderitaan."),
    ("Kualitas vs kuantitas kesenangan","Mill membedakan kesenangan yang lebih tinggi dan lebih rendah."),
    ("Keadilan dan utilitas","Mill berusaha menunjukkan bahwa keadilan tidak bertentangan dengan utilitas."),
    ("Moralitas sosial","Etika tidak hanya soal individu, tetapi juga dampak pada kesejahteraan orang lain."),
    ("Tanggung jawab praktis","Utilitarianisme menuntut pertimbangan konsekuensi dalam keputusan nyata."),
  ],
  "excerpt_specs":[
    ("Kutipan: Pengantar tentang Prinsip Utilitas", r"CHAPTER I|GENERAL REMARKS", r"CHAPTER II|WHAT UTILITARIANISM IS", 11000, "Mill membuka dengan menjelaskan mengapa dasar moralitas masih menjadi perdebatan filosofis."),
    ("Kutipan: Apa Itu Utilitarianisme", r"CHAPTER II|WHAT UTILITARIANISM IS", r"CHAPTER III|OF THE ULTIMATE SANCTION", 13000, "Bagian inti yang menjelaskan prinsip kebahagiaan dan menjawab salah paham umum."),
    ("Kutipan: Sanksi Terakhir dari Prinsip Utilitas", r"CHAPTER III|OF THE ULTIMATE SANCTION", r"CHAPTER IV|OF WHAT SORT OF PROOF", 11000, "Mill membahas dasar psikologis dan sosial mengapa orang peduli pada moralitas."),
    ("Kutipan: Pembuktian Prinsip Utilitas", r"CHAPTER IV|OF WHAT SORT OF PROOF", r"CHAPTER V|ON THE CONNEXION", 11000, "Mill menjelaskan jenis pembuktian yang mungkin dalam etika dan filsafat moral."),
    ("Kutipan: Kaitan Antara Keadilan dan Utilitas", r"CHAPTER V|ON THE CONNEXION", r"\*\*\* END OF", 13000, "Bagian penting yang menghubungkan rasa keadilan dengan prinsip utilitas."),
  ],
  "analysis_sections":[
    ("Ide Kunci Mill", "<p>Mill membela utilitarianisme dari tuduhan bahwa teori ini 'rendah'. Ia berargumen bahwa manusia mampu menikmati kesenangan intelektual, moral, dan estetis yang lebih tinggi daripada sekadar kesenangan fisik. Dengan demikian, utilitarianisme tidak mengabaikan martabat manusia.</p><p>Mill juga menekankan bahwa standar moral tidak selalu menuntut orang menghitung semua konsekuensi dari nol setiap saat; pengalaman manusia telah membentuk pedoman moral yang berguna.</p>"),
    ("Kekuatan dan Kritik", "<p>Kekuatan utilitarianisme adalah perhatiannya pada dampak nyata dan kesejahteraan. Namun, kritik sering muncul: apakah tindakan yang menghasilkan kebahagiaan mayoritas selalu adil bagi minoritas? Bagaimana mengukur kebahagiaan? Mill mencoba menjawab sebagian kritik ini, terutama dalam pembahasan keadilan.</p>"),
  ],
  "questions":[
    "Apa yang dimaksud Mill dengan prinsip kebahagiaan terbesar?",
    "Mengapa Mill membedakan kesenangan tinggi dan rendah?",
    "Apakah utilitarianisme dapat melindungi hak individu? Jelaskan pandangan Anda.",
    "Bagaimana Mill menghubungkan keadilan dengan utilitas?",
    "Berikan contoh keputusan sehari-hari yang dapat dianalisis dengan pendekatan utilitarian."
  ],
  "glossary":[
    ("Utilitas","Prinsip yang menilai tindakan berdasarkan manfaat atau kebahagiaan yang dihasilkan."),
    ("Hedonisme","Pandangan yang menempatkan kesenangan sebagai nilai penting; Mill memodifikasi pandangan ini."),
    ("Konsekuensialisme","Pendekatan etika yang menilai tindakan dari akibatnya."),
    ("Keadilan","Prinsip moral tentang hak, kewajiban, dan perlakuan yang layak."),
    ("Sanksi moral","Dorongan internal atau eksternal yang membuat seseorang mematuhi norma moral."),
  ],
  "closing":"Panduan ini memperkenalkan utilitarianisme sebagai teori yang serius tentang kebahagiaan, tanggung jawab, dan kehidupan bersama. Pembaca diajak menilai bukan hanya slogan 'kebahagiaan terbesar', tetapi juga argumen dan batas-batasnya."
})

BOOK_CONFIGS.append({
  "id":109, "name":"The Problems of Philosophy: A Beginner's Guide", "author":"Bertrand Russell (educational adaptation by Pustaka Namlah Team)",
  "year":1912, "isbn":"", "lang":"en", "description":"A beginner-friendly study guide to Bertrand Russell's The Problems of Philosophy, with public-domain excerpts, explanations, and discussion prompts.",
  "source":"Project Gutenberg #5827 - The Problems of Philosophy (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #5827 - The Problems of Philosophy (Bertrand Russell, 1912)",
  "source_file":"problems_philosophy.txt", "is_id":False,
  "about":"Bertrand Russell's The Problems of Philosophy is a clear and accessible introduction to central philosophical questions: appearance and reality, knowledge, induction, and the value of philosophy. This study guide uses public-domain excerpts and explanatory notes to support first-time philosophy readers.",
  "context":"Published in 1912, Russell's book was intended as an introduction rather than a technical treatise. It reflects his analytic style—careful, direct, and concerned with clarifying problems. The book remains popular because it treats difficult questions without unnecessary obscurity.",
  "themes":[
    ("Appearance and reality","What we perceive may not be the same as what things are in themselves."),
    ("Knowledge by acquaintance and description","Russell distinguishes direct awareness from knowledge through descriptions."),
    ("Induction","We rely on patterns from experience, but their justification is philosophically puzzling."),
    ("Limits of knowledge","Philosophy examines what we can know and how certain we can be."),
    ("Value of philosophy","Russell argues philosophy enriches life by enlarging our sense of possibility."),
  ],
  "excerpt_specs":[
    ("Excerpt: Appearance and Reality", r"CHAPTER I\. APPEARANCE AND REALITY|APPEARANCE AND REALITY", r"CHAPTER II\. THE EXISTENCE OF MATTER|THE EXISTENCE OF MATTER", 12000, "Russell opens with a simple table example to show the gap between appearance and reality."),
    ("Excerpt: The Existence of Matter", r"CHAPTER II\. THE EXISTENCE OF MATTER|THE EXISTENCE OF MATTER", r"CHAPTER III\. THE NATURE OF MATTER|THE NATURE OF MATTER", 11000, "Russell asks whether matter exists and what reasons we have for believing in it."),
    ("Excerpt: Knowledge by Acquaintance and Knowledge by Description", r"CHAPTER V\. KNOWLEDGE BY ACQUAINTANCE|KNOWLEDGE BY ACQUAINTANCE", r"CHAPTER VI\. ON INDUCTION|ON INDUCTION", 12000, "A key distinction in Russell's epistemology, explaining how we know things directly and indirectly."),
    ("Excerpt: On Induction", r"CHAPTER VI\. ON INDUCTION|ON INDUCTION", r"CHAPTER VII\. ON OUR KNOWLEDGE OF GENERAL PRINCIPLES|ON OUR KNOWLEDGE OF GENERAL PRINCIPLES", 12000, "Russell examines why we expect the future to resemble the past."),
    ("Excerpt: The Value of Philosophy", r"CHAPTER XV\. THE VALUE OF PHILOSOPHY|THE VALUE OF PHILOSOPHY", r"\*\*\* END OF", 12000, "Russell's famous defense of philosophy as a practice that enlarges the self."),
  ],
  "analysis_sections":[
    ("How to Read Russell", "<p>Russell writes with examples that appear simple but open deep questions. When he discusses a table, he is not really interested in furniture; he is asking how perception relates to reality. Readers should slow down, identify the question each chapter asks, and track how Russell tests possible answers.</p>"),
    ("Why These Problems Matter", "<p>Philosophical problems can seem abstract, but they shape everyday thinking. Assumptions about knowledge, evidence, certainty, and reality affect science, law, religion, and personal decisions. Russell shows that philosophy's value is not only in final answers but in disciplined questioning.</p>"),
  ],
  "questions":[
    "What is the difference between appearance and reality in Russell's table example?",
    "Why is induction philosophically problematic?",
    "Explain Russell's distinction between knowledge by acquaintance and knowledge by description.",
    "Do you agree with Russell that philosophy has value even without definite answers?",
    "How can philosophical skepticism be useful without becoming paralyzing?"
  ],
  "glossary":[
    ("Epistemology","The branch of philosophy concerned with knowledge and belief."),
    ("Induction","Reasoning from observed cases to general conclusions or expectations."),
    ("Skepticism","Questioning whether certain knowledge is possible."),
    ("Sense-data","Things immediately known in perception, such as colors and sounds."),
    ("Analytic philosophy","A philosophical style emphasizing clarity, argument, and logical analysis."),
  ],
  "closing":"Russell invites beginners into philosophy not by simplifying away difficulty, but by making difficult questions clear. This guide aims to help readers take that invitation seriously."
})

BOOK_CONFIGS.append({
  "id":110, "name":"Beyond Good and Evil: Panduan Bacaan Kritis", "author":"Friedrich Nietzsche (adaptasi edukatif oleh Tim Pustaka Namlah)",
  "year":1886, "isbn":"", "lang":"id", "description":"Panduan bacaan kritis untuk Beyond Good and Evil karya Friedrich Nietzsche. Menyajikan kutipan domain publik, konteks, penjelasan konsep, dan pertanyaan diskusi.",
  "source":"Project Gutenberg #4363 - Beyond Good and Evil (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #4363 - Beyond Good and Evil (Friedrich Nietzsche, 1886)",
  "source_file":"beyond_good_evil.txt", "is_id":True,
  "about":"Beyond Good and Evil adalah salah satu karya penting Friedrich Nietzsche yang menantang asumsi moral, filsafat, dan kebenaran. Buku ini tidak mudah, tetapi sangat berpengaruh. Panduan ini membantu pembaca Indonesia mendekati teksnya secara kritis melalui kutipan domain publik, konteks, dan penjelasan istilah.",
  "context":"Nietzsche menulis pada akhir abad ke-19, masa perubahan besar dalam budaya, agama, dan ilmu pengetahuan Eropa. Ia mengkritik kecenderungan filsuf untuk menyamarkan prasangka sebagai kebenaran objektif. Gaya aforistiknya sengaja tajam dan provokatif, sehingga pembaca perlu membedakan antara provokasi retoris dan argumen filosofis.",
  "themes":[
    ("Kritik moral tradisional","Nietzsche mempertanyakan asal-usul nilai baik dan buruk."),
    ("Kehendak untuk berkuasa","Konsep yang sering disalahpahami; dalam teks ini berkaitan dengan dorongan, interpretasi, dan kehidupan."),
    ("Perspektivisme","Nietzsche menantang gagasan bahwa ada satu sudut pandang netral mutlak."),
    ("Filsuf dan prasangka","Ia mengkritik filsuf yang tidak jujur terhadap motivasi mereka sendiri."),
    ("Kebebasan berpikir","Buku ini mengajak pembaca menguji nilai-nilai yang diterima begitu saja."),
  ],
  "excerpt_specs":[
    ("Kutipan: Prasangka Para Filsuf", r"CHAPTER I\. PREJUDICES OF PHILOSOPHERS|PREJUDICES OF PHILOSOPHERS", r"CHAPTER II\. THE FREE SPIRIT|THE FREE SPIRIT", 12000, "Nietzsche membuka dengan kritik terhadap para filsuf dan pencarian kebenaran."),
    ("Kutipan: Semangat Bebas", r"CHAPTER II\. THE FREE SPIRIT|THE FREE SPIRIT", r"CHAPTER III\. THE RELIGIOUS MOOD|THE RELIGIOUS MOOD", 11000, "Bagian ini membahas tipe pemikir yang berani mempertanyakan nilai lama."),
    ("Kutipan: Watak Religius", r"CHAPTER III\. THE RELIGIOUS MOOD|THE RELIGIOUS MOOD", r"CHAPTER IV\. APOPHTHEGMS AND INTERLUDES|APOPHTHEGMS AND INTERLUDES", 11000, "Nietzsche mengamati psikologi religius dengan nada kritis dan analitis."),
    ("Kutipan: Tentang Moralitas", r"CHAPTER V\. THE NATURAL HISTORY OF MORALS|NATURAL HISTORY OF MORALS", r"CHAPTER VI\. WE SCHOLARS|WE SCHOLARS", 12000, "Nietzsche menelusuri moralitas sebagai fenomena historis dan psikologis."),
    ("Kutipan: Apa yang Mulia?", r"CHAPTER IX\. WHAT IS NOBLE\?|WHAT IS NOBLE", r"\*\*\* END OF", 12000, "Bagian akhir membahas gagasan kemuliaan, nilai, dan hierarki dalam arti filosofis Nietzsche."),
  ],
  "analysis_sections":[
    ("Membaca Nietzsche dengan Hati-hati", "<p>Nietzsche sering ditulis dengan gaya tajam, ironis, dan penuh provokasi. Pembaca perlu berhati-hati agar tidak mengambil kutipan lepas dari konteks. Panduan ini mendorong pembacaan kritis: apa yang dikritik Nietzsche, mengapa ia mengkritiknya, dan apakah argumennya kuat?</p>"),
    ("Relevansi dan Bahaya Salah Baca", "<p>Nietzsche berpengaruh besar, tetapi juga sering disalahpahami atau disalahgunakan. Membaca secara kritis berarti menolak penyederhanaan. Kita dapat mempelajari keberaniannya mempertanyakan nilai, sekaligus mengevaluasi keterbatasan dan risiko dari pandangannya.</p>"),
  ],
  "questions":[
    "Apa yang dimaksud Nietzsche dengan 'prasangka para filsuf'?",
    "Bagaimana perspektivisme menantang gagasan objektivitas mutlak?",
    "Mengapa gaya aforistik Nietzsche dapat membantu sekaligus menyulitkan pembaca?",
    "Nilai moral apa yang paling kuat dikritik Nietzsche dalam kutipan yang Anda baca?",
    "Bagaimana cara membaca Nietzsche secara kritis tanpa langsung menerima atau menolak semuanya?"
  ],
  "glossary":[
    ("Aforisme","Pernyataan singkat yang padat makna."),
    ("Perspektivisme","Pandangan bahwa pengetahuan selalu terkait dengan sudut pandang."),
    ("Genealogi moral","Pendekatan menelusuri asal-usul dan sejarah nilai moral."),
    ("Nilai","Keyakinan tentang apa yang penting, baik, atau layak dikejar."),
    ("Kritik filosofis","Pemeriksaan argumen, asumsi, dan konsep secara sistematis."),
  ],
  "closing":"Beyond Good and Evil bukan buku untuk dibaca secara pasif. Panduan ini mengajak pembaca berdialog dengan teks, menguji argumen, dan mengembangkan kebiasaan membaca filsafat secara kritis."
})

BOOK_CONFIGS.append({
  "id":111, "name":"The Nicomachean Ethics: A Practical Study Guide", "author":"Aristotle (educational adaptation by Pustaka Namlah Team)",
  "year":0, "isbn":"", "lang":"en", "description":"A practical study guide to Aristotle's Nicomachean Ethics, featuring public-domain excerpts, key concepts, and reflection questions.",
  "source":"Project Gutenberg #8438 - The Nicomachean Ethics (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #8438 - Nicomachean Ethics (Aristotle, trans. W. D. Ross)",
  "source_file":"nicomachean_ethics.txt", "is_id":False,
  "about":"Aristotle's Nicomachean Ethics is one of the most important works in moral philosophy. It asks what it means to live well and argues that human flourishing, or eudaimonia, is achieved through virtuous activity. This guide presents selected public-domain excerpts with explanations for students and general readers.",
  "context":"Written in the fourth century BCE, the Nicomachean Ethics reflects Aristotle's interest in practical wisdom. Unlike rule-only systems, Aristotle emphasizes character, habit, and context. Ethics is not merely knowing what is good, but becoming the kind of person who acts well.",
  "themes":[
    ("Eudaimonia","Human flourishing is the highest good and aim of life."),
    ("Virtue as habit","Moral virtues are formed through repeated action and practice."),
    ("The golden mean","Virtue often lies between excess and deficiency."),
    ("Practical wisdom","Phronesis helps us judge how to act in particular situations."),
    ("Friendship and community","A good life is lived with others, not in isolation."),
  ],
  "excerpt_specs":[
    ("Excerpt: The Good and Human Flourishing", r"BOOK I", r"BOOK II", 13000, "Aristotle begins by asking what the highest human good is and argues for eudaimonia."),
    ("Excerpt: Moral Virtue and Habit", r"BOOK II", r"BOOK III", 13000, "Aristotle explains how virtues are acquired through habituation and shaped by the mean."),
    ("Excerpt: Choice, Deliberation, and Responsibility", r"BOOK III", r"BOOK IV", 12000, "This section explores voluntary action, choice, and moral responsibility."),
    ("Excerpt: Justice and the Mean", r"BOOK V", r"BOOK VI", 12000, "Aristotle examines justice as a virtue and its relation to fairness and law."),
    ("Excerpt: Friendship and the Good Life", r"BOOK VIII", r"BOOK X", 12000, "Friendship is presented as essential to human flourishing and ethical life."),
  ],
  "analysis_sections":[
    ("Practical Ethics", "<p>Aristotle's ethics is practical. He does not expect mathematical precision in moral matters because human situations vary. Instead, he trains readers to develop judgment. Virtue requires learning, practice, and reflection—much like developing a skill.</p>"),
    ("Applying Aristotle Today", "<p>Aristotle's ideas can be applied to leadership, education, professional conduct, and personal development. Asking 'What kind of person am I becoming through my habits?' shifts ethics from isolated decisions to long-term character formation.</p>"),
  ],
  "questions":[
    "What does Aristotle mean by eudaimonia, and why is it not the same as pleasure?",
    "Why does Aristotle think virtue requires habit?",
    "How does the doctrine of the mean work? Can you give an example?",
    "What role does friendship play in the good life?",
    "How is Aristotle's approach different from rule-based ethics?"
  ],
  "glossary":[
    ("Eudaimonia","Human flourishing or living well."),
    ("Virtue","A stable character trait that enables good action."),
    ("Phronesis","Practical wisdom; good judgment in action."),
    ("Golden mean","The virtuous balance between excess and deficiency."),
    ("Habituation","Developing character through repeated practice."),
  ],
  "closing":"Aristotle reminds us that ethics is lived, not just studied. This guide invites readers to reflect on habits, choices, and the kind of life they are building."
})

BOOK_CONFIGS.append({
  "id":112, "name":"The History of the Peloponnesian War: Study Guide", "author":"Thucydides (educational adaptation by Pustaka Namlah Team)",
  "year":0, "isbn":"", "lang":"en", "description":"A study guide to Thucydides' History of the Peloponnesian War, with public-domain excerpts, historical context, and analysis of power, conflict, and leadership.",
  "source":"Project Gutenberg #7142 - The History of the Peloponnesian War (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #7142 - History of the Peloponnesian War (Thucydides)",
  "source_file":"peloponnesian_war.txt", "is_id":False,
  "about":"Thucydides' History of the Peloponnesian War is a foundational work of history and political thought. It recounts the conflict between Athens and Sparta in the fifth century BCE with a sharp eye for power, fear, human nature, and political decision-making. This guide provides selected public-domain excerpts and study support.",
  "context":"The Peloponnesian War (431-404 BCE) reshaped the Greek world. Thucydides, an Athenian general and eyewitness to parts of the war, sought to write a lasting analysis rather than a mere chronicle. His work is valued for its realism, its speeches, and its exploration of how states behave under pressure.",
  "themes":[
    ("Power and fear","The growth of Athenian power and Spartan fear are central causes in Thucydides' analysis."),
    ("War and human nature","The war exposes ambition, panic, pride, and cruelty."),
    ("Leadership and rhetoric","Speeches reveal how leaders persuade citizens during crisis."),
    ("Justice vs. interest","The Melian Dialogue famously tests moral argument against power."),
    ("Historical evidence","Thucydides emphasizes careful inquiry and critical judgment."),
  ],
  "excerpt_specs":[
    ("Excerpt: Thucydides' Method and Purpose", r"BOOK I", r"BOOK II", 13000, "Thucydides explains his approach to history and the causes of the war."),
    ("Excerpt: The Funeral Oration Context and Early War", r"BOOK II", r"BOOK III", 13000, "The early years of war reveal Athenian ideals, plague, and political strain."),
    ("Excerpt: Civil Strife and Human Conduct", r"BOOK III", r"BOOK IV", 12000, "Thucydides reflects on how war transforms language, values, and civic life."),
    ("Excerpt: The Melian Dialogue and Athenian Power", r"BOOK V", r"BOOK VI", 12000, "A key passage on power politics, justice, and imperial ambition."),
    ("Excerpt: The Sicilian Expedition and Tragedy", r"BOOK VI", r"BOOK VII", 12000, "Athens' decision to invade Sicily becomes a turning point with disastrous consequences."),
  ],
  "analysis_sections":[
    ("Thucydides as Political Thinker", "<p>Thucydides is not only recounting events; he is analyzing patterns. He shows how fear, honor, and interest shape state behavior. His work is often read alongside political realism because it resists simple moralizing and examines how power operates in crisis.</p>"),
    ("Reading Ancient History Critically", "<p>Students should read Thucydides both as a source and as an author with choices. His speeches may not be verbatim transcripts, but they convey what he judged to be appropriate to the occasion. This makes the text both historical and literary.</p>"),
  ],
  "questions":[
    "What does Thucydides identify as the underlying cause of the Peloponnesian War?",
    "How does the Melian Dialogue challenge ideas about justice in international relations?",
    "Why is the Sicilian Expedition a major turning point?",
    "What does Thucydides suggest about the effect of war on civic values?",
    "How should readers evaluate speeches in Thucydides' history?"
  ],
  "glossary":[
    ("City-state","An independent political city, such as Athens or Sparta."),
    ("Realism","A political approach emphasizing power, security, and interest."),
    ("Rhetoric","The art of persuasive speech."),
    ("Siege","Military blockade of a city or fortress to force surrender."),
    ("Primary source","A document or account created near the time of events studied."),
  ],
  "closing":"Thucydides remains a demanding but rewarding author. His history invites readers to think carefully about power, conflict, and the consequences of political decisions."
})

BOOK_CONFIGS.append({
  "id":113, "name":"The Communist Manifesto: Historical Study Guide", "author":"Karl Marx and Friedrich Engels (educational adaptation by Pustaka Namlah Team)",
  "year":1848, "isbn":"", "lang":"en", "description":"A historical and educational study guide to The Communist Manifesto, with public-domain excerpts, context, and critical discussion questions.",
  "source":"Project Gutenberg #61 - The Communist Manifesto (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #61 - The Communist Manifesto (Marx & Engels, 1848)",
  "source_file":"communist_manifesto.txt", "is_id":False,
  "about":"The Communist Manifesto, written by Karl Marx and Friedrich Engels, is one of the most influential political texts of the nineteenth century. This study guide presents public-domain excerpts in a historical and educational frame, helping readers understand its arguments, context, and legacy without treating it as a partisan call to action.",
  "context":"Published in 1848, a year of revolutions across Europe, the Manifesto responded to industrial capitalism, class conflict, and rapid social change. It was a polemical document designed to persuade. Reading it today requires historical awareness: understanding what it argued, why it resonated, and how it has been interpreted and criticized.",
  "themes":[
    ("Class struggle","Marx and Engels interpret history through conflicts between social classes."),
    ("Bourgeoisie and proletariat","The manifesto describes the rise of industrial capitalism and wage labor."),
    ("Historical change","Economic and social conditions are seen as drivers of political transformation."),
    ("Critique of capitalism","The text criticizes exploitation, instability, and alienation in capitalist society."),
    ("Political program","The authors propose measures and goals, which must be read in historical context."),
  ],
  "excerpt_specs":[
    ("Excerpt: Preamble and Bourgeoisie/Proletarians", r"I\. BOURGEOIS AND PROLETARIANS|BOURGEOIS AND PROLETARIANS", r"II\. PROLETARIANS AND COMMUNISTS|PROLETARIANS AND COMMUNISTS", 13000, "The famous opening section frames history as class struggle and analyzes capitalism's development."),
    ("Excerpt: Proletarians and Communists", r"II\. PROLETARIANS AND COMMUNISTS|PROLETARIANS AND COMMUNISTS", r"III\. SOCIALIST AND COMMUNIST LITERATURE|SOCIALIST AND COMMUNIST LITERATURE", 12000, "This section explains the Communist position in relation to the proletariat and existing property relations."),
    ("Excerpt: Socialist and Communist Literature", r"III\. SOCIALIST AND COMMUNIST LITERATURE|SOCIALIST AND COMMUNIST LITERATURE", r"IV\. POSITION OF THE COMMUNISTS|POSITION OF THE COMMUNISTS", 11000, "Marx and Engels distinguish their views from other socialist currents of their time."),
    ("Excerpt: Position of the Communists", r"IV\. POSITION OF THE COMMUNISTS|POSITION OF THE COMMUNISTS", r"\*\*\* END OF", 9000, "The concluding section outlines political positions and alliances in the context of 1848."),
  ],
  "analysis_sections":[
    ("Reading as Historical Document", "<p>The Manifesto should be read as a historical primary source. Its language is forceful and rhetorical. Students can analyze its claims, evidence, and assumptions while also examining how different societies responded to it over time. Understanding the text does not require agreement with it.</p>"),
    ("Influence and Critique", "<p>The Manifesto influenced labor movements, political theory, revolutions, and academic debates. It has also been criticized for economic determinism, political outcomes associated with later regimes, and its treatment of pluralism and rights. A responsible study guide presents both influence and critique.</p>"),
  ],
  "questions":[
    "What do Marx and Engels mean by 'class struggle'?",
    "How does the Manifesto describe the role of the bourgeoisie in history?",
    "What criticisms of capitalism appear in the text?",
    "Why is it important to read the Manifesto in its 1848 historical context?",
    "What questions or criticisms would you raise about the text's assumptions?"
  ],
  "glossary":[
    ("Bourgeoisie","The capitalist class owning means of production in Marxist theory."),
    ("Proletariat","Wage workers who sell labor in capitalist economies."),
    ("Means of production","Resources and facilities used to produce goods, such as factories and land."),
    ("Polemic","A forceful argument attacking or defending a position."),
    ("Historical materialism","A theory emphasizing economic conditions in shaping history."),
  ],
  "closing":"This guide approaches The Communist Manifesto as a significant historical text. Its value in education lies in careful reading, contextual understanding, and critical discussion."
})

BOOK_CONFIGS.append({
  "id":114, "name":"Hak-Hak Manusia: Panduan Sejarah The Rights of Man", "author":"Thomas Paine (adaptasi edukatif oleh Tim Pustaka Namlah)",
  "year":1791, "isbn":"", "lang":"id", "description":"Panduan sejarah dan edukasi untuk The Rights of Man karya Thomas Paine, dengan kutipan domain publik, konteks Revolusi, dan diskusi hak asasi.",
  "source":"Project Gutenberg #3742 - Rights of Man (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg - Rights of Man (Thomas Paine, 1791)",
  "source_file":"rights_of_man.txt", "is_id":True,
  "about":"Rights of Man karya Thomas Paine adalah pembelaan kuat terhadap hak-hak manusia dan kritik terhadap pemerintahan turun-temurun. Ditulis sebagai tanggapan terhadap kritik Edmund Burke atas Revolusi Prancis, karya ini menjadi salah satu teks politik paling berpengaruh di era modern awal. Panduan ini menyajikan kutipan domain publik dan penjelasan dalam bahasa Indonesia.",
  "context":"Paine menulis Rights of Man pada 1791-1792, saat Eropa terbelah dalam menilai Revolusi Prancis. Ia menolak gagasan bahwa hak politik berasal dari warisan leluhur atau monarki. Bagi Paine, hak manusia bersifat alami dan universal. Teks ini beredar luas, tetapi juga memicu kontroversi dan penindasan politik di Inggris.",
  "themes":[
    ("Hak alamiah","Hak manusia tidak diberikan oleh pemerintah, tetapi dimiliki karena kemanusiaan."),
    ("Kritik monarki turun-temurun","Paine menentang legitimasi kekuasaan berdasarkan kelahiran."),
    ("Konstitusi dan pemerintahan","Pemerintahan sah harus didasarkan pada persetujuan dan konstitusi."),
    ("Revolusi dan reformasi","Paine membela perubahan politik yang berpihak pada hak rakyat."),
    ("Keadilan sosial","Ia juga membahas kemiskinan, pajak, dan tanggung jawab sosial pemerintah."),
  ],
  "excerpt_specs":[
    ("Kutipan: Hak Manusia dan Warisan Kekuasaan", r"RIGHTS OF MAN|Part the First|PART THE FIRST", r"Part the Second|PART THE SECOND", 13000, "Paine menolak gagasan bahwa satu generasi dapat mengikat generasi berikutnya melalui kekuasaan turun-temurun."),
    ("Kutipan: Konstitusi dan Pemerintahan", r"CHAPTER III|CONSTITUTION", r"CHAPTER V|WAYS AND MEANS", 12000, "Paine menjelaskan perbedaan antara masyarakat, pemerintah, dan konstitusi."),
    ("Kutipan: Prinsip dan Praktik Lama", r"CHAPTER I|INTRODUCTION", r"CHAPTER III|CONSTITUTION", 11000, "Bagian ini memperlihatkan gaya polemik Paine dalam membandingkan sistem lama dan prinsip hak."),
    ("Kutipan: Proposal Kesejahteraan Sosial", r"CHAPTER V|WAYS AND MEANS", r"\*\*\* END OF", 12000, "Paine tidak hanya mengkritik; ia juga mengusulkan kebijakan untuk mengurangi kemiskinan dan ketidakadilan."),
  ],
  "analysis_sections":[
    ("Paine dan Bahasa Politik Populer", "<p>Paine menulis dengan gaya yang tajam dan mudah dipahami dibanding banyak penulis politik sezamannya. Ia ingin gagasan hak asasi tidak hanya menjadi urusan elite, tetapi juga publik luas. Inilah salah satu alasan teksnya sangat berpengaruh.</p>"),
    ("Relevansi Kontemporer", "<p>Perdebatan Paine tentang hak, konstitusi, kemiskinan, dan legitimasi kekuasaan masih relevan. Pembaca dapat membandingkan argumennya dengan perkembangan hak asasi manusia modern, sambil tetap memperhatikan konteks sejarah abad ke-18.</p>"),
  ],
  "questions":[
    "Mengapa Paine menolak hak kekuasaan berdasarkan keturunan?",
    "Apa perbedaan antara masyarakat dan pemerintah menurut Paine?",
    "Bagaimana Paine menghubungkan hak politik dengan keadilan sosial?",
    "Mengapa Rights of Man dianggap kontroversial pada zamannya?",
    "Bagian argumen Paine mana yang masih relevan untuk diskusi hak asasi hari ini?"
  ],
  "glossary":[
    ("Hak alamiah","Hak yang dianggap melekat pada manusia, bukan pemberian negara."),
    ("Monarki turun-temurun","Sistem kekuasaan yang diwariskan melalui garis keluarga."),
    ("Konstitusi","Kerangka hukum dasar yang mengatur pemerintahan."),
    ("Persetujuan rakyat","Prinsip bahwa legitimasi pemerintah berasal dari rakyat."),
    ("Polemik","Tulisan atau argumen yang menyerang pandangan lain secara tajam."),
  ],
  "closing":"Rights of Man mengingatkan bahwa hak asasi manusia memiliki sejarah perjuangan intelektual dan politik. Panduan ini membantu pembaca memahami argumen Paine secara kritis dan kontekstual."
})

BOOK_CONFIGS.append({
  "id":115, "name":"Democracy in America: Selected Themes Study Guide", "author":"Alexis de Tocqueville (educational adaptation by Pustaka Namlah Team)",
  "year":1835, "isbn":"", "lang":"en", "description":"A thematic study guide to Alexis de Tocqueville's Democracy in America, with public-domain excerpts and analysis of democracy, equality, and civil society.",
  "source":"Project Gutenberg #815 - Democracy in America, Volume 1 (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #815 - Democracy in America (Alexis de Tocqueville)",
  "source_file":"democracy_in_america.txt", "is_id":False,
  "about":"Alexis de Tocqueville's Democracy in America is a landmark study of democratic society. Based on his travels in the United States, it examines equality, liberty, civil associations, majority rule, and the cultural habits that support democracy. This guide selects public-domain excerpts and frames them for study.",
  "context":"Tocqueville visited the United States in 1831 and published his observations in the 1830s. He admired aspects of American democracy but also warned about its risks, including the tyranny of the majority and the tension between equality and freedom. His work remains influential in political science and civic education.",
  "themes":[
    ("Equality","The growth of social equality shapes democratic life."),
    ("Liberty and democracy","Democracy can support liberty, but also threaten it under certain conditions."),
    ("Civil associations","Voluntary associations help citizens solve problems and limit state power."),
    ("Tyranny of the majority","Majority opinion can suppress minority rights and independent thought."),
    ("Local self-government","Local institutions train citizens in democratic practice."),
  ],
  "excerpt_specs":[
    ("Excerpt: Origins and Social Condition", r"CHAPTER II|CHAPTER III", r"CHAPTER VI|CHAPTER VII", 13000, "Tocqueville examines the social conditions that made democracy develop in America."),
    ("Excerpt: Political Associations and Civil Life", r"CHAPTER XII|POLITICAL ASSOCIATION", r"CHAPTER XIV|CHAPTER XV", 12000, "A key theme: associations help democracy function beyond formal government."),
    ("Excerpt: Advantages of Democracy", r"CHAPTER XIII|CHAPTER XIV", r"CHAPTER XVI|CHAPTER XVII", 12000, "Tocqueville considers how democratic institutions affect public life."),
    ("Excerpt: Tyranny of the Majority", r"CHAPTER XV|UNLIMITED POWER OF THE MAJORITY|TYRANNY OF THE MAJORITY", r"CHAPTER XVII|CHAPTER XVIII", 13000, "One of Tocqueville's most famous warnings about democratic societies."),
    ("Excerpt: Religion, Manners, and Democracy", r"CHAPTER XVII|CHAPTER XVIII", r"\*\*\* END OF", 12000, "Tocqueville explores the cultural supports that shape democratic behavior."),
  ],
  "analysis_sections":[
    ("Balanced Observation", "<p>Tocqueville is valuable because he does not simply praise or condemn democracy. He observes its strengths—participation, civic energy, local initiative—and its dangers. This balanced approach makes his work useful for readers across political perspectives.</p>"),
    ("Why Tocqueville Still Matters", "<p>Questions about majority rule, civic participation, polarization, and civil society remain urgent. Tocqueville offers concepts that help readers analyze democratic culture, not just democratic institutions.</p>"),
  ],
  "questions":[
    "What does Tocqueville mean by the 'tyranny of the majority'?",
    "How do civil associations support democracy?",
    "Why does Tocqueville think local government is important?",
    "What tensions exist between equality and liberty in his analysis?",
    "Which of Tocqueville's observations still feels relevant today?"
  ],
  "glossary":[
    ("Civic association","A voluntary group formed by citizens for social or political purposes."),
    ("Majority rule","A principle where decisions are made by the greater number."),
    ("Civil society","The sphere of associations and relationships outside formal government."),
    ("Democratic culture","Habits, values, and practices that support democratic life."),
    ("Tyranny of the majority","When majority power harms rights or freedoms of minorities."),
  ],
  "closing":"Tocqueville teaches that democracy is not only a system of government but a way of life. This guide helps readers examine both its promise and its risks."
})

BOOK_CONFIGS.append({
  "id":116, "name":"The Souls of Black Folk: Panduan Kajian Sejarah", "author":"W. E. B. Du Bois (adaptasi edukatif oleh Tim Pustaka Namlah)",
  "year":1903, "isbn":"", "lang":"id", "description":"Panduan kajian untuk The Souls of Black Folk karya W. E. B. Du Bois, dengan kutipan domain publik, konteks sejarah, dan pertanyaan refleksi.",
  "source":"Project Gutenberg #408 - The Souls of Black Folk (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #408 - The Souls of Black Folk (W. E. B. Du Bois, 1903)",
  "source_file":"souls_of_black_folk.txt", "is_id":True,
  "about":"The Souls of Black Folk adalah karya klasik W. E. B. Du Bois yang memadukan sejarah, sosiologi, kritik sosial, dan sastra. Buku ini mengkaji pengalaman orang Afrika-Amerika setelah emansipasi, rasisme, pendidikan, dan pencarian martabat. Panduan ini menyajikan kutipan domain publik dengan penjelasan edukatif untuk pembaca Indonesia.",
  "context":"Du Bois menerbitkan buku ini pada 1903, dalam konteks Amerika Serikat pasca-Perang Saudara dan era segregasi Jim Crow. Ia menulis dengan suara yang intelektual dan puitis, menantang rasisme struktural serta menawarkan konsep penting seperti 'the veil' dan 'double-consciousness'.",
  "themes":[
    ("Kerudung (the veil)","Metafora pemisahan rasial dan pengalaman hidup yang terhalang oleh rasisme."),
    ("Kesadaran ganda","Ketegangan melihat diri sendiri melalui mata masyarakat yang merendahkan."),
    ("Pendidikan dan kepemimpinan","Du Bois menekankan pentingnya pendidikan, termasuk perdebatan tentang pendidikan tinggi."),
    ("Rasisme struktural","Diskriminasi bukan hanya sikap individu, tetapi juga sistem sosial dan ekonomi."),
    ("Martabat dan suara","Karya ini menegaskan kemanusiaan, sejarah, dan suara komunitas kulit hitam."),
  ],
  "excerpt_specs":[
    ("Kutipan: Of Our Spiritual Strivings", r"The Forethought|Of Our Spiritual Strivings", r"Of the Dawn of Freedom|II\. Of the Dawn of Freedom", 13000, "Bab pembuka yang memperkenalkan konsep veil dan double-consciousness."),
    ("Kutipan: Of the Dawn of Freedom", r"Of the Dawn of Freedom|II\. Of the Dawn of Freedom", r"Of Mr. Booker T\. Washington|III\. Of Mr. Booker T\. Washington", 12000, "Du Bois membahas harapan dan kekecewaan setelah emansipasi."),
    ("Kutipan: Of Mr. Booker T. Washington", r"Of Mr. Booker T\. Washington|III\. Of Mr. Booker T\. Washington", r"Of the Meaning of Progress|IV\. Of the Meaning of Progress", 12000, "Du Bois mengkritik pendekatan tertentu dalam pendidikan dan politik rasial pada zamannya."),
    ("Kutipan: Of the Training of Black Men", r"Of the Training of Black Men|VI\. Of the Training of Black Men", r"Of the Black Belt|VII\. Of the Black Belt", 12000, "Bab penting tentang pendidikan, kepemimpinan, dan kesempatan intelektual."),
    ("Kutipan: Of the Sorrow Songs", r"Of the Sorrow Songs|XIV\. Of the Sorrow Songs|The Sorrow Songs", r"\*\*\* END OF", 12000, "Penutup puitis yang menempatkan musik spiritual sebagai warisan budaya dan sejarah."),
  ],
  "analysis_sections":[
    ("Membaca dengan Kepekaan Sejarah", "<p>Du Bois menulis dalam konteks sejarah yang spesifik: perbudakan, emansipasi, dan segregasi di Amerika Serikat. Pembaca Indonesia perlu membaca teks ini dengan kepekaan terhadap pengalaman yang dibahas, tanpa menyederhanakan penderitaan atau mereduksi kompleksitas sejarahnya.</p>"),
    ("Kekuatan Gaya Du Bois", "<p>Du Bois memadukan data, argumen, dan keindahan bahasa. Ia tidak hanya menyajikan fakta sosial, tetapi juga mengajak pembaca merasakan beban manusia di balik fakta itu. Inilah yang membuat The Souls of Black Folk tetap kuat sebagai karya sejarah dan sastra.</p>"),
  ],
  "questions":[
    "Apa yang dimaksud Du Bois dengan 'the veil' dan 'double-consciousness'?",
    "Bagaimana Du Bois menilai masa setelah emansipasi?",
    "Mengapa pendidikan menjadi tema penting dalam buku ini?",
    "Apa perbedaan pendekatan Du Bois dan Booker T. Washington yang muncul dalam teks?",
    "Bagaimana gaya penulisan Du Bois memperkuat pesan bukunya?"
  ],
  "glossary":[
    ("Emansipasi","Pembebasan dari perbudakan."),
    ("Segregasi","Pemisahan kelompok rasial dalam kehidupan sosial dan hukum."),
    ("Double-consciousness","Kesadaran ganda; melihat diri melalui pandangan masyarakat yang menindas."),
    ("Jim Crow","Sistem hukum dan praktik segregasi rasial di Amerika Serikat."),
    ("Spirituals","Lagu-lagu religius dan budaya yang lahir dari pengalaman komunitas Afrika-Amerika."),
  ],
  "closing":"Karya Du Bois menuntut pembaca untuk mendengar dengan serius suara yang sering ditekan sejarah. Panduan ini diharapkan membantu pembacaan yang hormat, kritis, dan reflektif."
})

BOOK_CONFIGS.append({
  "id":117, "name":"The Chemical History of a Candle: Panduan Sains Klasik", "author":"Michael Faraday (adaptasi edukatif oleh Tim Pustaka Namlah)",
  "year":1861, "isbn":"", "lang":"id", "description":"Panduan sains klasik berdasarkan kuliah Michael Faraday tentang lilin, dengan kutipan domain publik, penjelasan konsep, dan kegiatan belajar.",
  "source":"Project Gutenberg #14474 - The Chemical History of a Candle (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #14474 - The Chemical History of a Candle (Michael Faraday, 1861)",
  "source_file":"candle.txt", "is_id":True,
  "about":"The Chemical History of a Candle adalah rangkaian kuliah sains populer oleh Michael Faraday. Melalui benda sederhana yaitu lilin, Faraday menjelaskan pembakaran, udara, air, karbon, dan prinsip-prinsip kimia dasar. Panduan ini membawa kutipan domain publik dan penjelasan berbahasa Indonesia agar pembaca dapat belajar sains klasik dengan cara yang menyenangkan.",
  "context":"Faraday menyampaikan kuliah ini pada musim Natal 1860-1861 di Royal Institution, London. Ia terkenal sebagai ilmuwan besar sekaligus komunikator sains yang luar biasa. Pendekatannya menunjukkan bahwa fenomena sehari-hari dapat menjadi pintu masuk ke pemahaman ilmiah yang mendalam.",
  "themes":[
    ("Sains dari hal sederhana","Lilin menjadi alat untuk menjelaskan banyak prinsip kimia dan fisika."),
    ("Observasi eksperimen","Faraday menekankan melihat, mencoba, dan memahami bukti."),
    ("Pembakaran dan udara","Lilin membantu menjelaskan oksigen, karbon dioksida, dan proses pembakaran."),
    ("Air dan perubahan materi","Faraday menunjukkan hubungan antara pembakaran dan produk seperti air."),
    ("Komunikasi sains","Kuliah ini adalah contoh klasik bagaimana sains dijelaskan kepada publik."),
  ],
  "excerpt_specs":[
    ("Kutipan: Lilin sebagai Objek Ilmiah", r"LECTURE I\.|LECTURE I", r"LECTURE II\.|LECTURE II", 13000, "Faraday memulai dengan pengamatan sederhana tentang lilin, nyala, dan bahan bakarnya."),
    ("Kutipan: Nyala dan Udara", r"LECTURE II\.|LECTURE II", r"LECTURE III\.|LECTURE III", 12000, "Kuliah ini membahas struktur nyala dan peran udara dalam pembakaran."),
    ("Kutipan: Produk Pembakaran", r"LECTURE III\.|LECTURE III", r"LECTURE IV\.|LECTURE IV", 12000, "Faraday menunjukkan bahwa pembakaran menghasilkan zat-zat baru yang dapat diuji."),
    ("Kutipan: Air dari Pembakaran", r"LECTURE IV\.|LECTURE IV", r"LECTURE V\.|LECTURE V", 12000, "Salah satu demonstrasi terkenal: pembakaran lilin menghasilkan air."),
    ("Kutipan: Karbon dan Udara", r"LECTURE V\.|LECTURE V", r"LECTURE VI\.|LECTURE VI", 12000, "Faraday menjelaskan karbon, karbon dioksida, dan hubungan lilin dengan kehidupan."),
  ],
  "analysis_sections":[
    ("Mengapa Pendekatan Faraday Efektif", "<p>Faraday tidak memulai dengan rumus rumit. Ia memulai dengan rasa ingin tahu. Dengan mengamati lilin, ia mengajarkan metode ilmiah: mengamati, bertanya, menguji, dan menarik kesimpulan. Pendekatan ini sangat baik untuk pendidikan sains dasar.</p>"),
    ("Kegiatan Belajar yang Disarankan", "<p>Pembaca dapat membuat catatan observasi saat menyalakan lilin di bawah pengawasan orang dewasa: bentuk nyala, bagian terang dan gelap, panas, dan asap saat dipadamkan. Bandingkan pengamatan dengan penjelasan Faraday. Selalu utamakan keselamatan saat eksperimen.</p><div class='note'><strong>Catatan keselamatan:</strong> Eksperimen lilin harus dilakukan dengan pengawasan, di tempat aman, jauh dari bahan mudah terbakar.</div>"),
  ],
  "questions":[
    "Mengapa Faraday memilih lilin sebagai topik kuliah sains?",
    "Apa yang dibutuhkan agar nyala lilin tetap menyala?",
    "Bagaimana Faraday menunjukkan bahwa pembakaran menghasilkan air?",
    "Apa peran oksigen dan karbon dioksida dalam pembahasan Faraday?",
    "Apa pelajaran tentang komunikasi sains yang bisa dipetik dari kuliah ini?"
  ],
  "glossary":[
    ("Pembakaran","Reaksi kimia bahan bakar dengan oksigen yang menghasilkan panas dan cahaya."),
    ("Oksigen","Gas di udara yang diperlukan untuk banyak proses pembakaran."),
    ("Karbon dioksida","Gas hasil pembakaran yang mengandung karbon dan oksigen."),
    ("Observasi","Pengamatan cermat terhadap fenomena atau eksperimen."),
    ("Demonstrasi ilmiah","Peragaan untuk menjelaskan prinsip atau fakta ilmiah."),
  ],
  "closing":"Faraday menunjukkan bahwa sains tidak selalu dimulai dari laboratorium rumit. Kadang, sebuah lilin cukup untuk membuka pintu ke pemahaman tentang alam."
})

BOOK_CONFIGS.append({
  "id":118, "name":"The Fairy-Land of Science: An Educational Guide", "author":"Arabella B. Buckley (educational adaptation by Pustaka Namlah Team)",
  "year":1879, "isbn":"", "lang":"en", "description":"An educational guide to Arabella Buckley's The Fairy-Land of Science, featuring public-domain excerpts, explanations of scientific concepts, and learning activities.",
  "source":"Archive.org / Public Domain - The Fairy-Land of Science (Arabella B. Buckley)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"The Fairy-Land of Science (Arabella B. Buckley, 1879, public domain)",
  "source_file":"fairyland_science.txt", "is_id":False,
  "about":"Arabella Buckley's The Fairy-Land of Science invites readers to see science not as dry facts but as a wonder-filled way of understanding the world. Written for young readers and general audiences, it explains natural phenomena with clarity and imagination. This guide presents public-domain excerpts and learning support.",
  "context":"Buckley was a science writer and popularizer in Victorian Britain. At a time when science education was expanding, she sought to make scientific thinking accessible, especially to younger audiences. Her metaphor of 'fairy-land' suggests that real natural laws can be as marvelous as fantasy.",
  "themes":[
    ("Wonder in science","Scientific understanding can deepen, not reduce, a sense of wonder."),
    ("Observation","Careful observation is the starting point of scientific knowledge."),
    ("Nature's laws","Natural phenomena follow patterns that can be studied and explained."),
    ("Science education","Complex ideas can be taught clearly through stories and examples."),
    ("Interconnectedness","Sun, air, water, and life are connected through natural processes."),
  ],
  "excerpt_specs":[
    ("Excerpt: How to Enter Fairy-Land", r"LECTURE I|HOW TO ENTER|SUNBEAMS", r"LECTURE II|SUNBEAMS", 12000, "Buckley introduces the idea that science reveals hidden wonders in everyday life."),
    ("Excerpt: Sunbeams and Their Work", r"LECTURE II|SUNBEAMS", r"LECTURE III|AIR", 12000, "The sun's energy drives many natural processes; Buckley explains this with vivid imagery."),
    ("Excerpt: The Aerial Ocean", r"LECTURE III|AIR", r"LECTURE IV|DROP OF WATER", 12000, "Air is presented as an active, life-supporting ocean around us."),
    ("Excerpt: A Drop of Water", r"LECTURE IV|DROP OF WATER", r"LECTURE V|ICE|SOUND", 12000, "Water cycles through forms and landscapes, connecting earth, sky, and life."),
    ("Excerpt: The Voices of Nature", r"LECTURE VII|LIFE|VOICES", r"\*\*\* END OF|$ ", 11000, "Buckley draws together scientific observation and appreciation for living nature."),
  ],
  "analysis_sections":[
    ("Science Communication", "<p>Buckley's writing shows that good science communication uses metaphor, narrative, and clear examples. She respects her readers' curiosity and intelligence. Modern educators can still learn from her ability to connect facts with meaning.</p>"),
    ("Learning Activities", "<p>Try a 'science walk': observe sunlight, shadows, wind, water, plants, or clouds. Write down what you see, then ask what scientific processes might be involved. Buckley's approach encourages this movement from wonder to inquiry.</p>"),
  ],
  "questions":[
    "What does Buckley mean by calling science a 'fairy-land'?",
    "How does observation lead to scientific understanding?",
    "Choose one natural phenomenon from the excerpts and explain it in your own words.",
    "Why is metaphor useful in science education?",
    "How can scientific knowledge increase, rather than diminish, wonder?"
  ],
  "glossary":[
    ("Popular science","Science writing intended for general audiences."),
    ("Phenomenon","An observable event or fact in nature."),
    ("Water cycle","The movement of water through evaporation, condensation, and precipitation."),
    ("Atmosphere","The layer of gases surrounding Earth."),
    ("Inquiry","The process of asking questions and investigating."),
  ],
  "closing":"Buckley's classic reminds us that science begins with attention. The world becomes more interesting when we learn how to look at it carefully."
})

BOOK_CONFIGS.append({
  "id":119, "name":"Faraday as a Discoverer: Study Guide", "author":"John Tyndall (educational adaptation by Pustaka Namlah Team)",
  "year":1868, "isbn":"", "lang":"en", "description":"A study guide to John Tyndall's Faraday as a Discoverer, with public-domain excerpts, scientific context, and reflection on discovery.",
  "source":"Project Gutenberg #1225 - Faraday as a Discoverer (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #1225 - Faraday as a Discoverer (John Tyndall, 1868)",
  "source_file":"faraday_discoverer.txt", "is_id":False,
  "about":"John Tyndall's Faraday as a Discoverer is both a biography and a study of scientific thinking. It traces Michael Faraday's path from humble beginnings to major discoveries in electricity and magnetism. This guide uses public-domain excerpts to highlight Faraday's methods, character, and scientific legacy.",
  "context":"Faraday made foundational contributions to electromagnetism and electrochemistry, including electromagnetic induction. Tyndall, himself a physicist, wrote this account to explain Faraday's discoveries and to portray the discipline behind scientific insight. The book is valuable for both history of science and character education.",
  "themes":[
    ("Scientific perseverance","Faraday's discoveries came through sustained effort and careful experimentation."),
    ("Imagination and evidence","Scientific insight requires imagination, but must be tested by evidence."),
    ("Humility and character","Faraday's personal integrity shaped his scientific life."),
    ("Electromagnetism","The book explains key discoveries that transformed physics and technology."),
    ("Public science","Faraday valued clear communication and education."),
  ],
  "excerpt_specs":[
    ("Excerpt: Early Life and Character", r"Chapter 1|I\.|Parentage", r"Chapter 2|II\.|Early Researches", 12000, "Tyndall introduces Faraday's background, character, and early development."),
    ("Excerpt: Early Researches and Magnetic Rotations", r"Early Researches|magnetic rotations|Chapter 2|II\.", r"Discovery of Magneto|Chapter 3|III\.", 12000, "Faraday's early experimental work shows curiosity disciplined by method."),
    ("Excerpt: Discovery of Magneto-electricity", r"Magneto-electricity|Induction|Chapter 3|III\.", r"Identity of Electricities|Chapter 4|IV\.", 12000, "A central scientific breakthrough: electricity generated from magnetism."),
    ("Excerpt: Identity of Electricities and Laws", r"Identity of Electricities|Chapter 4|IV\.", r"Magnetism of Light|Chapter 6|VI\.", 12000, "Faraday works to unify different forms of electrical phenomena."),
    ("Excerpt: Magnetism of Light and Later Reflections", r"Magnetism of Light|Chapter 6|VI\.", r"\*\*\* END OF", 12000, "Faraday's later investigations and the broader meaning of his scientific life."),
  ],
  "analysis_sections":[
    ("Faraday's Method", "<p>Faraday combined careful observation with bold hypotheses. He did not treat experiments as random trials; he used them to test ideas. Tyndall's account shows that discovery is rarely a single moment of genius—it is a process of patience, revision, and courage.</p>"),
    ("Lessons for Learners", "<p>Faraday's story is inspiring not because he never failed, but because he worked carefully through uncertainty. Students can learn from his notebook habits, experimental discipline, and willingness to question assumptions.</p>"),
  ],
  "questions":[
    "What qualities made Faraday an effective scientific discoverer?",
    "How did Faraday's experiments contribute to electromagnetism?",
    "Why does Tyndall emphasize both imagination and evidence?",
    "What can students learn from Faraday's approach to failure and uncertainty?",
    "How did Faraday's discoveries influence later technology?"
  ],
  "glossary":[
    ("Electromagnetic induction","The generation of electric current by changing magnetic fields."),
    ("Electrochemistry","The study of chemical processes involving electricity."),
    ("Experimental method","Learning through controlled tests and observation."),
    ("Hypothesis","A proposed explanation to be tested."),
    ("Legacy","Lasting impact left by a person or work."),
  ],
  "closing":"Tyndall's portrait of Faraday shows science as a human endeavor: rigorous, imaginative, and morally serious. It is a valuable read for anyone interested in discovery."
})

BOOK_CONFIGS.append({
  "id":120, "name":"Side-Lights on Astronomy: Panduan Memahami Langit", "author":"Simon Newcomb (adaptasi edukatif oleh Tim Pustaka Namlah)",
  "year":1906, "isbn":"", "lang":"id", "description":"Panduan berbahasa Indonesia untuk Side-Lights on Astronomy karya Simon Newcomb, dengan kutipan domain publik, penjelasan astronomi, dan pertanyaan belajar.",
  "source":"Project Gutenberg #4065 - Side-Lights on Astronomy (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #4065 - Side-Lights on Astronomy (Simon Newcomb, 1906)",
  "source_file":"sidelights_astronomy.txt", "is_id":True,
  "about":"Side-Lights on Astronomy karya Simon Newcomb adalah kumpulan tulisan populer tentang astronomi dan ilmu terkait. Newcomb menjelaskan topik-topik besar seperti alam semesta, bintang, tata surya, dan tempat manusia di kosmos dengan gaya yang dapat dipahami pembaca umum. Panduan ini menyajikan kutipan domain publik dan materi belajar dalam bahasa Indonesia.",
  "context":"Simon Newcomb adalah astronom dan matematikawan Amerika yang berpengaruh pada akhir abad ke-19 dan awal abad ke-20. Bukunya ditulis untuk publik, bukan hanya ilmuwan. Ia menggabungkan data ilmiah dengan refleksi filosofis tentang pengetahuan manusia dan luasnya alam semesta.",
  "themes":[
    ("Skala alam semesta","Astronomi memperluas pemahaman manusia tentang ruang dan waktu."),
    ("Metode ilmiah","Pengetahuan astronomi dibangun melalui observasi, matematika, dan inferensi."),
    ("Kerendahan hati intelektual","Luasnya kosmos mengingatkan batas pengetahuan manusia."),
    ("Ilmu populer","Topik kompleks dapat dijelaskan dengan jelas kepada masyarakat."),
    ("Hubungan sains dan filsafat","Astronomi sering memunculkan pertanyaan tentang makna dan posisi manusia."),
  ],
  "excerpt_specs":[
    ("Kutipan: Masalah-Masalah Tak Terpecahkan", r"UNSOLVED PROBLEMS|CHAPTER I", r"CHAPTER II|THE STRUCTURE", 12000, "Newcomb membahas pertanyaan astronomi besar yang masih menantang pada zamannya."),
    ("Kutipan: Struktur Alam Semesta", r"THE STRUCTURE OF THE UNIVERSE|CHAPTER II", r"CHAPTER III|EXTENT", 12000, "Pembahasan tentang susunan bintang dan kosmos."),
    ("Kutipan: Luas Alam Semesta", r"EXTENT OF THE UNIVERSE|CHAPTER III", r"CHAPTER IV|MAKING OF WORLDS", 12000, "Newcomb mengajak pembaca membayangkan skala ruang yang sangat besar."),
    ("Kutipan: Pembentukan Dunia", r"MAKING OF WORLDS|CHAPTER V|LIFE IN THE UNIVERSE", r"CHAPTER VI|LIFE IN THE UNIVERSE", 11000, "Diskusi tentang asal-usul dunia dan hipotesis ilmiah."),
    ("Kutipan: Kehidupan di Alam Semesta", r"LIFE IN THE UNIVERSE|CHAPTER VI", r"\*\*\* END OF", 12000, "Newcomb mempertimbangkan kemungkinan kehidupan di luar Bumi dengan hati-hati ilmiah."),
  ],
  "analysis_sections":[
    ("Astronomi sebagai Pendidikan Berpikir", "<p>Astronomi melatih imajinasi sekaligus disiplin. Kita membayangkan jarak jutaan kilometer, tetapi juga harus tunduk pada bukti dan perhitungan. Newcomb menunjukkan bahwa sains yang baik menggabungkan spekulasi yang bertanggung jawab dengan kerendahan hati.</p>"),
    ("Membaca Sains Klasik", "<p>Beberapa detail ilmiah dalam buku ini telah diperbarui oleh astronomi modern. Namun nilai utamanya tetap: cara bertanya, cara menimbang bukti, dan cara menjelaskan sains kepada publik. Pembaca dapat menggunakan panduan ini untuk membedakan antara konsep abadi dan data yang berubah.</p>"),
  ],
  "questions":[
    "Apa yang membuat astronomi memunculkan rasa takjub sekaligus kerendahan hati?",
    "Bagaimana Newcomb menjelaskan skala alam semesta kepada pembaca umum?",
    "Mengapa penting membedakan hipotesis ilmiah dari kepastian?",
    "Topik apa dalam buku ini yang masih relevan dengan astronomi modern?",
    "Bagaimana sikap ilmiah Newcomb dapat dicontoh dalam belajar sains?"
  ],
  "glossary":[
    ("Kosmos","Alam semesta sebagai keseluruhan yang teratur."),
    ("Hipotesis","Penjelasan sementara yang perlu diuji."),
    ("Observasi astronomi","Pengamatan benda dan fenomena langit."),
    ("Tata surya","Sistem Matahari dan benda-benda yang mengorbitnya."),
    ("Inferensi","Kesimpulan yang ditarik dari bukti dan penalaran."),
  ],
  "closing":"Memandang langit dapat membuat manusia merasa kecil, tetapi juga mendorong rasa ingin tahu. Newcomb membantu pembaca mengubah rasa takjub itu menjadi pemahaman."
})

BOOK_CONFIGS.append({
  "id":121, "name":"The Fairyland of Geometry: Educational Essays in Mathematics", "author":"Pustaka Namlah Team (original educational compilation)",
  "year":2026, "isbn":"", "lang":"en", "description":"An original educational compilation introducing geometry through history, visual intuition, proofs, and real-world applications.",
  "source":"Original educational compilation by Pustaka Namlah Team (user licensed)", "license":"Original educational content (user licensed)",
  "source_name":"Original compilation by Pustaka Namlah Team", "source_file":"", "is_id":False,
  "about":"The Fairyland of Geometry is an original educational compilation created by the Pustaka Namlah Team. It introduces geometry as a way of seeing patterns, structure, and reasoning in the world. The book blends history, intuition, practical examples, and beginner-friendly explanations to make geometry welcoming for learners.",
  "context":"Geometry is one of humanity's oldest mathematical disciplines. From land measurement in ancient civilizations to modern design, architecture, computer graphics, and science, geometric thinking helps us describe space and solve problems. This compilation is designed for self-study, classroom enrichment, and general readers who want a friendly entry point.",
  "themes":[
    ("Shapes and space","Geometry studies points, lines, shapes, and the relationships between them."),
    ("Visual reasoning","Diagrams and spatial intuition help us understand mathematical ideas."),
    ("Proof and logic","Geometry teaches how to justify conclusions with clear reasoning."),
    ("Geometry in life","Design, art, maps, and technology all use geometric principles."),
    ("Mathematical confidence","Step-by-step exploration can make mathematics approachable."),
  ],
  "excerpt_specs":[],
  "analysis_sections":[],
  "questions":[
    "Where do you see geometry in everyday objects around you?",
    "Why is proof important in mathematics?",
    "How can visual intuition help, and when can it mislead?",
    "What is the difference between measuring and proving?",
    "Which geometric idea in this book felt most useful or surprising?"
  ],
  "glossary":[
    ("Point","A location in space with no size."),
    ("Line","A straight path extending infinitely in both directions."),
    ("Angle","The figure formed by two rays sharing a common endpoint."),
    ("Polygon","A closed flat shape made of straight line segments."),
    ("Proof","A logical argument showing why a statement is true."),
  ],
  "closing":"Geometry is not only about formulas; it is about learning to see structure and reason clearly. We hope this book makes that journey inviting."
})
# Add custom chapters for 121 (original)
BOOK_CONFIGS[-1]["chapters_override"] = [
  ("Welcome to the Fairyland of Geometry", "<p>Geometry can feel intimidating when it is presented only as formulas and exams. But at its heart, geometry is a human way of exploring space: How big is this? How far is that? What fits here? Why does this shape work? This book invites you to enter geometry through curiosity.</p><p>You do not need advanced mathematics to begin. You need attention, patience, and a willingness to draw, imagine, and ask questions. Every theorem began as someone's question.</p>"),
  ("Points, Lines, and the Language of Space", "<p>Geometry starts with simple ideas. A <strong>point</strong> marks a location. A <strong>line</strong> extends straight in both directions. A <strong>line segment</strong> has two endpoints. A <strong>ray</strong> starts at one point and goes on forever in one direction.</p><p>These are abstractions. A dot on paper is not a true mathematical point, but it helps us think. Geometry uses simple objects to build complex understanding. When we define terms carefully, we make reasoning possible.</p><p><strong>Try it:</strong> Draw two points and connect them. How many straight lines can pass through both? The answer—one—is a simple but powerful geometric fact.</p>"),
  ("Angles and Turns", "<p>An angle measures a turn. When two rays share an endpoint, they form an angle. We measure angles in degrees: a full turn is 360°, a straight line is 180°, and a right angle is 90°.</p><p>Angles appear everywhere: corners of books, road intersections, clock hands, ramps, and folded paper. Learning to estimate angles builds spatial intuition. A right angle feels like a square corner. An acute angle is smaller; an obtuse angle is wider.</p><p>Angles also teach relationships. When two lines cross, opposite angles are equal. When a line crosses parallel lines, corresponding angles match. These patterns are not accidents—they follow from the structure of space.</p>"),
  ("Triangles: The Strongest Simple Shape", "<p>A triangle has three sides and three angles. Its angles add up to 180° in flat (Euclidean) geometry. Triangles are everywhere in engineering because they are rigid: unlike a four-sided frame, a triangle does not easily collapse when pushed.</p><p>There are many kinds of triangles. Equilateral triangles have three equal sides. Isosceles triangles have two equal sides. Scalene triangles have all sides different. Triangles can also be right, acute, or obtuse depending on their angles.</p><p>The Pythagorean theorem is a famous triangle fact: in a right triangle, <em>a² + b² = c²</em>, where c is the hypotenuse. This relation connects geometry, algebra, and real-world measurement.</p>"),
  ("Circles, Symmetry, and Patterns", "<p>A circle is the set of all points at the same distance from a center. That distance is the radius. The distance across through the center is the diameter, twice the radius. The circumference is the distance around the circle.</p><p>Circles introduce π (pi), the ratio of circumference to diameter. Pi is approximately 3.14159, but its decimal expansion never ends and never repeats. A simple shape leads to a deep number.</p><p>Symmetry gives geometry beauty and usefulness. A butterfly has reflective symmetry; a snowflake has rotational symmetry. Symmetry helps designers, artists, and scientists recognize patterns and predict structure.</p>"),
  ("Area, Perimeter, and Measurement", "<p>Perimeter measures the boundary of a shape. Area measures the surface it covers. These ideas sound similar but answer different questions. A fence around a garden relates to perimeter; the soil inside relates to area.</p><p>A rectangle's area is length times width. A triangle's area is half base times height. A circle's area is πr². These formulas are not magic—they come from reasoning about how shapes fill space.</p><p>Measurement also teaches humility. Real-world measurements have limits: tools have precision, edges are imperfect, and rounding matters. Geometry gives ideal models; measurement connects them to reality.</p>"),
  ("Proof: Why We Know It's True", "<p>In geometry, seeing is helpful but not enough. A drawing can be misleading. Proof is a logical argument that shows a statement must be true based on definitions, assumptions, and previously proven results.</p><p>A simple example: if two angles form a straight line, they add to 180°. If one is 70°, the other must be 110°. This is not just observation; it follows from definitions.</p><p>Proof teaches clear thinking. It asks us to state assumptions, define terms, and connect steps logically. This skill is useful beyond mathematics—in law, science, programming, and everyday decision-making.</p>"),
  ("Geometry in the Real World", "<p>Geometry shapes the built world. Architects use it to design stable structures. Mapmakers use it to represent land. Artists use perspective to create depth. Computer graphics use coordinates and transformations to render images. Engineers use geometric models to design machines.</p><p>Even nature uses geometric patterns: honeycombs, shells, crystals, leaves, and planetary orbits can be described through geometry. Learning geometry gives us a language for these patterns.</p><p>The next time you see a bridge, a tiled floor, a football field, or a phone screen, ask: what geometric ideas are at work here? The fairyland of geometry is not far away—it is all around you.</p>"),
]

BOOK_CONFIGS.append({
  "id":122, "name":"The Interior Castle: A Spiritual Study Guide", "author":"Teresa of Ávila (educational adaptation by Pustaka Namlah Team)",
  "year":1577, "isbn":"", "lang":"en", "description":"A respectful educational study guide to Teresa of Ávila's Interior Castle, with public-domain excerpts, historical context, and reflective questions.",
  "source":"Archive.org / Public Domain - The Interior Castle (Teresa of Ávila)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"The Interior Castle (St. Teresa of Ávila, public domain translation)",
  "source_file":"interior_castle.txt", "is_id":False,
  "about":"The Interior Castle, written by St. Teresa of Ávila in 1577, is a classic of Christian mystical literature. Teresa describes the soul as a crystal castle with many mansions, representing stages of spiritual growth and prayer. This guide presents selected public-domain excerpts with respectful educational commentary for readers studying spirituality, literature, or history.",
  "context":"Teresa of Ávila (1515-1582) was a Spanish Carmelite nun, reformer, and spiritual writer. She wrote The Interior Castle late in life, drawing on decades of prayer and spiritual guidance. The work reflects Catholic mystical tradition, but it has also been read widely for its psychological insight, vivid metaphors, and disciplined account of inner life.",
  "themes":[
    ("The soul as castle","Teresa uses the image of a castle with many mansions to describe spiritual depth."),
    ("Prayer and reflection","The work explores forms of prayer, attention, and interior discipline."),
    ("Humility and self-knowledge","Spiritual growth begins with honesty about oneself."),
    ("Perseverance","The path inward requires patience, courage, and faithfulness."),
    ("Love and transformation","Teresa presents spiritual maturity as movement toward deeper love."),
  ],
  "excerpt_specs":[
    ("Excerpt: The First Mansions", r"FIRST MANSIONS|FIRST DWELLING PLACES|CHAPTER I", r"SECOND MANSIONS|SECOND DWELLING PLACES", 13000, "Teresa introduces the image of the interior castle and the beginning of the spiritual journey."),
    ("Excerpt: The Second and Third Mansions", r"SECOND MANSIONS|SECOND DWELLING PLACES|THIRD MANSIONS", r"FOURTH MANSIONS|FOURTH DWELLING PLACES", 12000, "These stages describe growing discipline, perseverance, and challenges in prayer."),
    ("Excerpt: The Fourth Mansions", r"FOURTH MANSIONS|FOURTH DWELLING PLACES", r"FIFTH MANSIONS|FIFTH DWELLING PLACES", 12000, "Teresa distinguishes different kinds of spiritual consolation and inner quiet."),
    ("Excerpt: The Fifth Mansions", r"FIFTH MANSIONS|FIFTH DWELLING PLACES", r"SIXTH MANSIONS|SIXTH DWELLING PLACES", 12000, "A deeper stage of prayer and union is described through Teresa's symbolic language."),
    ("Excerpt: The Sixth and Seventh Mansions", r"SIXTH MANSIONS|SIXTH DWELLING PLACES|SEVENTH MANSIONS", r"\*\*\* END OF|$ ", 12000, "The later mansions discuss trials, maturity, and spiritual union with humility."),
  ],
  "analysis_sections":[
    ("Reading Mystical Literature Respectfully", "<p>Teresa's work belongs to a specific religious tradition and should be read with respect for that tradition. At the same time, readers from different backgrounds can study it as literature, history, and spiritual psychology. The guide does not ask readers to adopt a belief; it invites careful understanding.</p>"),
    ("Teresa's Lasting Insight", "<p>Teresa combines vivid imagination with practical counsel. She does not present spiritual life as easy or dramatic at every step. Instead, she emphasizes humility, discernment, and perseverance. Her metaphor of the castle remains powerful because it treats inner life as spacious, layered, and worthy of attention.</p>"),
  ],
  "questions":[
    "Why does Teresa use the image of a castle to describe the soul?",
    "What role does humility play in the early mansions?",
    "How does Teresa distinguish between superficial and deeper spiritual experience?",
    "What can readers learn from Teresa's emphasis on perseverance?",
    "How can this text be read respectfully in a diverse educational setting?"
  ],
  "glossary":[
    ("Mysticism","A spiritual tradition emphasizing direct experience or deep awareness of the divine."),
    ("Carmelite","A member of the Carmelite religious order."),
    ("Mansion","In Teresa's metaphor, a stage or dwelling place in the soul's journey."),
    ("Contemplation","Quiet, focused spiritual reflection or prayer."),
    ("Discernment","Careful judgment, especially in spiritual matters."),
  ],
  "closing":"Teresa's Interior Castle remains a profound work of spiritual literature. Read slowly, it offers not only historical insight but also a thoughtful vocabulary for inner life."
})

BOOK_CONFIGS.append({
  "id":123, "name":"The Practice of the Presence of God: Panduan Refleksi", "author":"Brother Lawrence (adaptasi edukatif oleh Tim Pustaka Namlah)",
  "year":1692, "isbn":"", "lang":"id", "description":"Panduan refleksi berbahasa Indonesia untuk The Practice of the Presence of God karya Brother Lawrence, dengan kutipan domain publik dan catatan edukatif yang menghormati.",
  "source":"Project Gutenberg #5657 - The Practice of the Presence of God (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Project Gutenberg #5657 - The Practice of the Presence of God (Brother Lawrence)",
  "source_file":"practice_presence.txt", "is_id":True,
  "about":"The Practice of the Presence of God adalah kumpulan percakapan dan surat dari Brother Lawrence, seorang biarawan Karmelit abad ke-17. Karya ini dikenal karena kesederhanaannya: menghadirkan kesadaran akan Tuhan dalam pekerjaan sehari-hari, bukan hanya dalam doa formal. Panduan ini menyajikan kutipan domain publik dan refleksi edukatif dengan nada hormat.",
  "context":"Brother Lawrence (Nicholas Herman, sekitar 1614-1691) hidup di Paris dan melayani di biara dengan tugas-tugas sederhana, termasuk bekerja di dapur. Ajarannya menekankan bahwa kehidupan spiritual tidak terbatas pada ritual besar; ia dapat hadir dalam tindakan kecil yang dilakukan dengan cinta dan perhatian.",
  "themes":[
    ("Kesadaran spiritual dalam keseharian","Doa dan kesadaran dapat hadir saat bekerja, memasak, atau melakukan tugas biasa."),
    ("Kesederhanaan","Kehidupan batin tidak harus rumit; ketulusan lebih penting daripada penampilan."),
    ("Ketekunan","Kehadiran spiritual adalah praktik yang terus diperbarui, bukan pencapaian sekali jadi."),
    ("Damai batin","Brother Lawrence menekankan ketenangan yang lahir dari kepercayaan dan kebiasaan."),
    ("Kerendahan hati","Kesadaran akan keterbatasan diri disertai harapan dan kasih."),
  ],
  "excerpt_specs":[
    ("Kutipan: Percakapan Pertama", r"First Conversation|FIRST CONVERSATION", r"Second Conversation|SECOND CONVERSATION", 9000, "Brother Lawrence menjelaskan bagaimana ia belajar menghadirkan Tuhan dalam hidup sehari-hari."),
    ("Kutipan: Percakapan Lanjutan", r"Second Conversation|SECOND CONVERSATION|Third Conversation", r"Fourth Conversation|FOURTH CONVERSATION", 10000, "Percakapan ini menunjukkan perkembangan praktik spiritual yang sederhana dan konsisten."),
    ("Kutipan: Surat-Surat", r"First Letter|FIRST LETTER", r"Tenth Letter|TENTH LETTER|Eighth Letter", 12000, "Surat-surat Brother Lawrence memberi nasihat praktis tentang doa, kegagalan, dan ketekunan."),
    ("Kutipan: Prinsip-Prinsip Spiritual", r"Spiritual Maxims|MAXIMS", r"\*\*\* END OF|$ ", 10000, "Ringkasan prinsip yang menekankan kehadiran, kasih, dan kesetiaan dalam hal kecil."),
  ],
  "analysis_sections":[
    ("Membaca dengan Sikap Hormat", "<p>Karya ini berasal dari tradisi Kristen dan ditulis sebagai kesaksian iman. Dalam panduan edukasi, kita dapat membacanya dengan hormat sebagai sumber sejarah spiritual, sastra religius, dan refleksi etis. Pembaca tidak harus berasal dari tradisi yang sama untuk menghargai nilai ketulusan dan kedisiplinan batin yang digambarkan.</p>"),
    ("Relevansi Praktis", "<p>Gagasan Brother Lawrence tentang perhatian penuh dalam tugas sederhana dapat berdialog dengan diskusi modern tentang mindfulness, etos kerja, dan ketenangan. Tentu ada perbedaan konteks teologis, tetapi banyak pembaca menemukan nilai universal dalam ajakan untuk hadir sepenuhnya dalam apa yang sedang dilakukan.</p>"),
  ],
  "questions":[
    "Apa yang dimaksud Brother Lawrence dengan 'menghadirkan Tuhan' dalam kehidupan sehari-hari?",
    "Bagaimana ia memandang pekerjaan sederhana di biara?",
    "Mengapa ketekunan penting dalam kehidupan spiritual menurut teks ini?",
    "Nilai apa yang dapat dipelajari pembaca dari kesederhanaan Brother Lawrence?",
    "Bagaimana kita dapat membaca karya religius dengan hormat dalam lingkungan belajar yang beragam?"
  ],
  "glossary":[
    ("Devosi","Praktik kesalehan atau doa dalam tradisi religius."),
    ("Karmelit","Ordo religius dalam tradisi Katolik."),
    ("Kontemplasi","Perhatian batin yang tenang dan mendalam."),
    ("Kerendahan hati","Sikap rendah hati dan sadar akan keterbatasan diri."),
    ("Refleksi","Proses memikirkan kembali pengalaman atau ajaran secara mendalam."),
  ],
  "closing":"Kesederhanaan Brother Lawrence adalah kekuatannya. Panduan ini mengajak pembaca melihat bahwa kebijaksanaan spiritual sering hadir dalam hal-hal kecil yang dilakukan dengan penuh perhatian."
})

BOOK_CONFIGS.append({
  "id":124, "name":"The Prophet: A Study Guide to Gibran's Wisdom", "author":"Kahlil Gibran (educational adaptation by Pustaka Namlah Team)",
  "year":1923, "isbn":"", "lang":"en", "description":"A study guide to Kahlil Gibran's The Prophet, with public-domain excerpts, thematic analysis, and reflective discussion questions.",
  "source":"Project Gutenberg - The Prophet (Public Domain)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"The Prophet (Kahlil Gibran, 1923, public domain)",
  "source_file":"prophet.txt", "is_id":False,
  "about":"Kahlil Gibran's The Prophet is a beloved book of poetic prose in which Almustafa, the prophet, shares reflections on life before leaving the city of Orphalese. Its chapters address love, work, joy, sorrow, freedom, and other human themes. This guide offers public-domain excerpts and study prompts for thoughtful reading.",
  "context":"Published in 1923, The Prophet made Kahlil Gibran one of the most widely read spiritual poets in the world. Gibran, a Lebanese-American writer and artist, drew from multiple cultural and spiritual influences. The book's simple structure—questions from people, answers in lyrical prose—gives it a timeless, universal tone.",
  "themes":[
    ("Love and relationship","Love is presented as generous, transformative, and not possessive."),
    ("Joy and sorrow","Gibran sees joy and sorrow as interconnected parts of human life."),
    ("Work and giving","Work can be an expression of love and contribution."),
    ("Freedom","True freedom involves inner awareness, not only external conditions."),
    ("Life transitions","The departure of Almustafa frames wisdom as something shared in moments of change."),
  ],
  "excerpt_specs":[
    ("Excerpt: The Coming of the Ship and On Love", r"The Coming of the Ship|On Love", r"On Marriage|On Children", 11000, "The opening sets the scene and introduces Gibran's lyrical voice on love."),
    ("Excerpt: On Marriage, Children, and Giving", r"On Marriage|On Children", r"On Work|On Joy and Sorrow", 11000, "These chapters explore family, generosity, and relationship with gentle philosophical insight."),
    ("Excerpt: On Work, Joy and Sorrow", r"On Work|On Joy and Sorrow", r"On Houses|On Clothes", 11000, "Gibran reflects on labor, meaning, and the emotional depth of life."),
    ("Excerpt: On Freedom, Reason and Passion", r"On Freedom|On Reason and Passion", r"On Pain|On Self-Knowledge", 11000, "The text explores inner balance and the nature of freedom."),
    ("Excerpt: On Death and The Farewell", r"On Death|The Farewell", r"\*\*\* END OF|$ ", 12000, "The closing reflections return to life's mystery, departure, and continuity."),
  ],
  "analysis_sections":[
    ("Gibran's Style", "<p>Gibran writes in poetic prose: language that feels like poetry but flows in sentences and paragraphs. His images are simple yet evocative. The Prophet is often read aloud because its rhythm and metaphors invite contemplation.</p>"),
    ("Reading Wisdom Literature", "<p>The Prophet can inspire readers, but it should also be read thoughtfully. Not every metaphor needs to be taken as a literal instruction. A good study approach asks: what human experience is Gibran trying to illuminate? Where do I agree, question, or interpret differently?</p>"),
  ],
  "questions":[
    "How does Gibran describe love, and what makes his description memorable?",
    "Why does Gibran connect joy and sorrow?",
    "What view of work emerges in the selected excerpts?",
    "How does the book's structure shape the reader's experience?",
    "Which chapter spoke most strongly to you, and why?"
  ],
  "glossary":[
    ("Poetic prose","Writing that uses poetic imagery and rhythm in prose form."),
    ("Metaphor","A figure of speech comparing one thing to another for meaning."),
    ("Wisdom literature","Texts that offer reflections on life, ethics, and meaning."),
    ("Contemplation","Thoughtful, calm reflection."),
    ("Almustafa","The prophet figure who speaks in Gibran's book."),
  ],
  "closing":"The Prophet endures because it speaks gently to enduring human questions. This guide encourages readers to receive its beauty while also reflecting critically and personally."
})

BOOK_CONFIGS.append({
  "id":125, "name":"Dark Night of the Soul: Panduan Studi Spiritual", "author":"St. John of the Cross (adaptasi edukatif oleh Tim Pustaka Namlah)",
  "year":1578, "isbn":"", "lang":"id", "description":"Panduan studi spiritual yang menghormati untuk Dark Night of the Soul karya St. John of the Cross, dengan kutipan domain publik dan penjelasan kontekstual.",
  "source":"Archive.org / Public Domain - Dark Night of the Soul (St. John of the Cross)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Dark Night of the Soul (St. John of the Cross, public domain translation)",
  "source_file":"dark_night.txt", "is_id":True,
  "about":"Dark Night of the Soul adalah karya mistik Kristen klasik oleh St. John of the Cross. Judulnya sering dipakai secara populer untuk menggambarkan masa sulit, tetapi dalam konteks aslinya istilah ini menunjuk pada proses spiritual yang mendalam tentang pemurnian, penyerahan, dan pertumbuhan batin. Panduan ini menyajikan kutipan domain publik dengan penjelasan yang hati-hati dan menghormati.",
  "context":"St. John of the Cross (1542-1591) adalah penyair dan teolog mistik Spanyol, serta tokoh penting dalam tradisi Karmelit. Karyanya lahir dari pengalaman pribadi, doa, dan tradisi teologis Katolik. Membaca teks ini memerlukan kesabaran karena bahasanya simbolis dan akarnya kuat dalam konteks religius abad ke-16.",
  "themes":[
    ("Malam gelap","Metafora proses spiritual yang melibatkan ketidakpastian, pemurnian, dan perubahan batin."),
    ("Pelepasan","Melepaskan keterikatan yang menghalangi pertumbuhan spiritual."),
    ("Kesabaran dalam pencarian","Pertumbuhan batin tidak selalu terasa terang atau nyaman."),
    ("Cinta dan transformasi","Bagi John, perjalanan ini diarahkan pada cinta dan persatuan dengan Tuhan."),
    ("Bahasa simbolis","Teks ini menggunakan puisi dan simbol untuk menjelaskan pengalaman batin."),
  ],
  "excerpt_specs":[
    ("Kutipan: Prolog dan Awal Malam Indra", r"PROLOGUE|BOOK I|CHAPTER I", r"CHAPTER V|CHAPTER VI", 12000, "Bagian awal menjelaskan makna 'malam' dan proses pemurnian pada tingkat indra."),
    ("Kutipan: Kesulitan dan Pertumbuhan", r"CHAPTER VI|CHAPTER VII", r"CHAPTER X|CHAPTER XI", 12000, "John menggambarkan pergulatan batin yang dapat muncul dalam perjalanan spiritual."),
    ("Kutipan: Malam Jiwa", r"BOOK II|CHAPTER I", r"CHAPTER V|CHAPTER VI", 12000, "Bagian ini masuk ke tahap yang lebih dalam dan lebih sulit dalam bahasa mistik John."),
    ("Kutipan: Pemurnian dan Harapan", r"CHAPTER VI|CHAPTER VII", r"CHAPTER X|CHAPTER XI", 11000, "Meskipun berat, 'malam' dipahami bukan sebagai kehancuran, tetapi proses menuju kedewasaan spiritual."),
    ("Kutipan: Penutup Reflektif", r"CHAPTER XX|CHAPTER XXI|CHAPTER XXIII", r"\*\*\* END OF|$ ", 11000, "Bagian akhir menekankan transformasi, cinta, dan ketenangan yang tumbuh melalui proses panjang."),
  ],
  "analysis_sections":[
    ("Membaca dengan Hati-hati", "<p>Istilah 'dark night of the soul' sering dipakai dalam bahasa sehari-hari untuk menggambarkan depresi atau masa sulit. Penting untuk membedakan penggunaan populer itu dari makna teologis asli dalam karya John of the Cross. Panduan ini membahas teks sebagai karya spiritual klasik, bukan sebagai diagnosis psikologis.</p>"),
    ("Nilai Edukatif", "<p>Bagi pembaca lintas tradisi, karya ini dapat dipelajari sebagai bagian sejarah sastra religius dan tradisi mistik. Nilai edukatifnya mencakup pemahaman simbol, konteks sejarah, dan cara sebuah tradisi berbicara tentang penderitaan, harapan, dan transformasi.</p>"),
  ],
  "questions":[
    "Apa makna 'malam gelap' dalam konteks asli karya John of the Cross?",
    "Mengapa John menggunakan bahasa simbolis dan puitis?",
    "Bagaimana teks ini membedakan kesulitan yang merusak dan kesulitan yang memurnikan dalam kerangka spiritualnya?",
    "Mengapa penting membaca karya ini dengan konteks sejarah dan religius?",
    "Apa pelajaran tentang kesabaran atau kerendahan hati yang dapat diperoleh dari bacaan ini?"
  ],
  "glossary":[
    ("Mistik","Tradisi spiritual yang menekankan pengalaman batin mendalam tentang yang ilahi."),
    ("Penyucian batin","Proses pemurnian diri dalam bahasa spiritual."),
    ("Simbolisme","Penggunaan simbol untuk menyampaikan makna yang lebih dalam."),
    ("Karmelit","Tradisi religius tempat John of the Cross berperan penting."),
    ("Kontemplasi","Perhatian spiritual yang mendalam dan hening."),
  ],
  "closing":"Dark Night of the Soul adalah teks yang menantang, tetapi juga kaya. Dibaca dengan kesabaran dan hormat, ia membuka jendela ke tradisi spiritual yang telah berbicara selama berabad-abad tentang harapan di tengah kegelapan."
})

BOOK_CONFIGS.append({
  "id":126, "name":"الأخلاق في الحياة اليومية: دليل تربوي مفتوح", "author":"فريق مكتبة ناملة التربوي", "year":2026, "isbn":"", "lang":"ar",
  "description":"دليل تربوي مفتوح باللغة العربية حول الأخلاق في الحياة اليومية، يقدّم قيمًا عملية وأنشطة تأملية للطلاب والقراء.",
  "source":"Original educational compilation by Pustaka Namlah Team (user licensed)", "license":"Original educational content (user licensed)",
  "source_name":"تأليف أصلي من فريق مكتبة ناملة التربوي", "source_file":"", "is_id":False,
  "about":"هذا الكتاب دليل تربوي مفتوح يهدف إلى مساعدة القارئ على فهم الأخلاق بوصفها ممارسة يومية، لا مجرد شعارات. يتناول موضوعات مثل الصدق، والأمانة، والاحترام، والمسؤولية، والتعاون، ورحمة الآخرين. الكتاب موجّه للطلاب والمعلمين والأسر، ويقدّم أمثلة عملية وأسئلة للتأمل.", 
  "context":"الأخلاق هي الأساس الذي تُبنى عليه العلاقات الإنسانية السليمة. في البيت والمدرسة والعمل والمجتمع، نحتاج إلى قيم واضحة تساعدنا على اتخاذ قرارات جيدة. هذا الدليل لا يهدف إلى الوعظ، بل إلى فتح باب التفكير والممارسة الواعية.",
  "themes":[("الصدق","قول الحقيقة بطريقة مسؤولة."),("الأمانة","حفظ الحقوق وأداء الواجبات."),("الاحترام","التعامل اللطيف مع الآخرين رغم الاختلاف."),("المسؤولية","تحمّل نتائج الأفعال والالتزامات.")],
  "excerpt_specs":[], "analysis_sections":[], "questions":[], "glossary":[], "closing":"",
  "chapters_override":[
    ("مقدمة الكتاب", "<p>الأخلاق ليست موضوعًا بعيدًا عن حياتنا اليومية، بل هي حاضرة في الكلمات التي نقولها، والقرارات التي نتخذها، والطريقة التي نتعامل بها مع الآخرين. يقدّم هذا الكتاب مدخلًا بسيطًا وعمليًا لفهم القيم الأخلاقية وتطبيقها في البيت والمدرسة والمجتمع.</p><p>الهدف من هذا الدليل هو مساعدة القارئ على التفكير: ما معنى أن أكون صادقًا؟ كيف أتحمل المسؤولية؟ كيف أحترم اختلاف الآخرين؟ الأخلاق ممارسة يومية تحتاج إلى وعي وتدريب.</p>"),
    ("الصدق والأمانة", "<p><strong>الصدق</strong> هو قول الحقيقة وعدم خداع الآخرين. لكنه أيضًا يتطلب حكمة في الأسلوب، فالصدق لا يعني القسوة أو إيذاء الناس بالكلمات. أما <strong>الأمانة</strong> فهي حفظ الحقوق، سواء كانت مالًا أو أسرارًا أو مسؤوليات أو وقتًا.</p><p>في المدرسة، الأمانة تعني عدم الغش وأداء الواجب بجهد شخصي. في البيت، تعني الاعتراف بالخطأ وإرجاع الأشياء إلى أصحابها. في العمل، تعني أداء المهمة بإتقان وعدم استغلال الثقة.</p><p><strong>نشاط:</strong> اذكر موقفًا كان فيه قول الحقيقة صعبًا، لكن نتائجه كانت أفضل على المدى الطويل.</p>"),
    ("الاحترام والتعاطف", "<p>الاحترام يعني أن نتعامل مع الآخرين بكرامة، حتى عندما نختلف معهم. الاختلاف في الرأي أو الثقافة أو العادة لا يبرر الإهانة أو السخرية. التعاطف هو محاولة فهم مشاعر الآخرين والتعامل معهم بلطف.</p><p>يمكن أن نظهر الاحترام من خلال الاستماع الجيد، وعدم المقاطعة، واختيار كلمات مهذبة، والاعتذار عند الخطأ. الاحترام لا يضعفنا، بل يجعل الحوار ممكنًا ويقلل النزاعات.</p><p><strong>قاعدة بسيطة:</strong> عامل الآخرين كما تحب أن يُعاملك الناس عندما تخطئ أو تحتاج إلى مساعدة.</p>"),
    ("المسؤولية والتعاون", "<p>المسؤولية هي أن نعرف واجباتنا ونقوم بها، وأن نعترف بنتائج أفعالنا. الشخص المسؤول لا يلوم الآخرين دائمًا، بل يسأل: ما دوري في هذه المشكلة؟ كيف يمكنني إصلاح ما أستطيع إصلاحه؟</p><p>التعاون قيمة مكملة للمسؤولية. عندما نعمل في فريق، نحتاج إلى توزيع المهام، والالتزام بالمواعيد، واحترام جهود الآخرين. التعاون لا يعني أن يفعل شخص واحد كل شيء، بل أن يساهم الجميع بصدق.</p><p><strong>مثال:</strong> في مشروع مدرسي، المسؤولية هي إنجاز الجزء الخاص بك، والتعاون هو مساعدة الفريق على النجاح دون إهمال دورك.</p>"),
    ("الأخلاق في العالم الرقمي", "<p>الحياة الرقمية جزء من حياتنا اليوم، ولذلك نحتاج إلى أخلاق رقمية. لا تنشر معلومات دون التحقق منها، ولا تشارك صور الآخرين دون إذن، ولا تستخدم الكلمات الجارحة خلف الشاشة. ما نكتبه على الإنترنت يمكن أن يؤثر في الناس حقيقة.</p><p>الأمانة الرقمية تعني عدم انتحال الشخصية، وعدم نسخ أعمال الآخرين دون نسبتها، واحترام الخصوصية. كما أن الاستخدام المتوازن للتقنية مسؤولية تجاه النفس والعائلة.</p><p><strong>اسأل نفسك قبل النشر:</strong> هل هذا الكلام صحيح؟ هل هو مفيد؟ هل هو محترم؟ هل أقبله لو قيل عني؟</p>"),
    ("خاتمة وأنشطة للتأمل", "<p>الأخلاق رحلة مستمرة. الجميع يخطئ أحيانًا، لكن المهم أن نتعلم ونعتذر ونحسن السلوك. القيم الأخلاقية لا تظهر في اللحظات السهلة فقط، بل في المواقف التي نحتاج فيها إلى صبر وشجاعة.</p><p><strong>أسئلة للتأمل:</strong></p><ol><li>ما القيمة الأخلاقية التي تحتاج إلى تقويتها في حياتك؟</li><li>كيف يمكن للصدق واللطف أن يجتمعا في كلام واحد؟</li><li>ما مسؤوليتك عندما ترى خطأً في محيطك؟</li><li>كيف يؤثر سلوكك الرقمي في الآخرين؟</li><li>ما الخطوة الصغيرة التي يمكنك القيام بها هذا الأسبوع لتكون أكثر تعاونًا واحترامًا؟</li></ol><p class='src'>هذا العمل تأليف تربوي أصلي من فريق مكتبة ناملة التربوي، ومخصص للاستخدام التعليمي.</p>"),
  ]
})

BOOK_CONFIGS.append({
  "id":127, "name":"Some Thoughts Concerning Education: Panduan Pendidikan Klasik", "author":"John Locke (adaptasi edukatif oleh Tim Pustaka Namlah)",
  "year":1693, "isbn":"", "lang":"id", "description":"Panduan pendidikan klasik berdasarkan Some Thoughts Concerning Education karya John Locke, dengan kutipan domain publik, konteks, dan refleksi untuk pendidik.",
  "source":"Archive.org / Public Domain - Some Thoughts Concerning Education (John Locke)", "license":"Public Domain / Educational adaptation (user licensed)",
  "source_name":"Some Thoughts Concerning Education (John Locke, 1693, public domain)",
  "source_file":"locke_education.txt", "is_id":True,
  "about":"Some Thoughts Concerning Education adalah karya John Locke tentang pendidikan anak, kebiasaan, karakter, dan pembelajaran. Walau ditulis pada abad ke-17, banyak gagasannya masih memicu diskusi: pentingnya kebiasaan baik, perhatian pada perkembangan anak, dan keseimbangan antara disiplin dan kebebasan. Panduan ini menyajikan kutipan domain publik dan penjelasan dalam bahasa Indonesia.",
  "context":"Locke menulis karya ini dalam bentuk surat-surat yang berisi nasihat pendidikan. Ia menekankan pembentukan karakter, kesehatan, kebiasaan, dan pengalaman belajar yang sesuai dengan anak. Beberapa bagian mencerminkan konteks sosial abad ke-17 dan perlu dibaca secara historis, tetapi banyak prinsip umumnya tetap relevan untuk diskusi pendidikan.",
  "themes":[
    ("Pendidikan karakter","Locke menekankan kebajikan, kebijaksanaan, dan pengendalian diri."),
    ("Kebiasaan","Kebiasaan yang dibentuk sejak dini sangat memengaruhi perkembangan."),
    ("Belajar sesuai perkembangan","Pendidikan harus memperhatikan kondisi dan kemampuan anak."),
    ("Kesehatan dan tubuh","Locke melihat kesehatan fisik sebagai bagian penting pendidikan."),
    ("Keteladanan","Anak belajar banyak dari contoh orang dewasa di sekitarnya."),
  ],
  "excerpt_specs":[
    ("Kutipan: Kesehatan dan Kebiasaan Awal", r"HEALTH|§\. 1|1\. A sound mind", r"§\. 20|20\.", 12000, "Locke memulai dengan perhatian pada kesehatan, kebiasaan, dan pembentukan dasar anak."),
    ("Kutipan: Disiplin dan Pembentukan Karakter", r"§\. 30|30\.|§\. 40|40\.", r"§\. 60|60\.", 12000, "Bagian ini membahas disiplin, kebiasaan, dan pengaruh teladan dalam pendidikan."),
    ("Kutipan: Belajar, Rasa Ingin Tahu, dan Bermain", r"§\. 70|70\.|§\. 80|80\.", r"§\. 110|110\.", 12000, "Locke menekankan bahwa belajar sebaiknya tidak membuat anak membenci pelajaran."),
    ("Kutipan: Membaca, Bahasa, dan Pengetahuan", r"§\. 150|150\.|Reading", r"§\. 180|180\.", 12000, "Locke memberikan pandangan tentang membaca, bahasa, dan metode belajar."),
    ("Kutipan: Kebajikan, Kebijaksanaan, dan Tujuan Pendidikan", r"§\. 200|200\.|Virtue", r"\*\*\* END OF|$ ", 12000, "Tujuan akhir pendidikan bagi Locke bukan hanya pengetahuan, tetapi karakter dan kebijaksanaan."),
  ],
  "analysis_sections":[
    ("Membaca Locke Secara Kritis", "<p>Locke menulis untuk konteks sosial tertentu, dan beberapa saran perlu dibaca secara historis. Namun, ide besarnya—bahwa pendidikan membentuk kebiasaan, sikap, dan karakter—masih relevan. Pembaca dapat mengambil prinsip yang sesuai sambil mengkritisi bagian yang tidak cocok dengan konteks modern.</p>"),
    ("Relevansi untuk Pendidikan Hari Ini", "<p>Pendidik masa kini dapat berdialog dengan Locke tentang pembelajaran yang menghormati perkembangan anak, pentingnya keteladanan, dan bahaya membuat belajar menjadi pengalaman yang menakutkan. Pendidikan yang baik bukan hanya transfer informasi, tetapi pembentukan manusia.</p>"),
  ],
  "questions":[
    "Mengapa Locke menempatkan kebiasaan dan karakter sebagai bagian penting pendidikan?",
    "Bagaimana pandangan Locke tentang disiplin dapat dibaca secara kritis di masa kini?",
    "Apa hubungan antara kesehatan fisik dan pembelajaran menurut Locke?",
    "Bagaimana keteladanan orang dewasa memengaruhi pendidikan anak?",
    "Prinsip Locke mana yang masih relevan, dan mana yang perlu disesuaikan?"
  ],
  "glossary":[
    ("Karakter","Sifat dan kebiasaan moral seseorang."),
    ("Kebiasaan","Pola perilaku yang dilakukan berulang hingga menjadi biasa."),
    ("Keteladanan","Contoh perilaku yang ditiru orang lain."),
    ("Pembelajaran perkembangan","Pendekatan belajar yang menyesuaikan tahap perkembangan anak."),
    ("Disiplin","Latihan atau aturan untuk membentuk perilaku dan tanggung jawab."),
  ],
  "closing":"Locke mengingatkan bahwa pendidikan bukan hanya soal mengisi pikiran, tetapi membentuk kebiasaan dan karakter. Panduan ini mengajak pembaca mengambil hikmah klasik sambil tetap berpikir kritis."
})

# Override book list from books.json for metadata consistency
BOOK_META = {b['id']: b for b in json.loads((BASE/'books.json').read_text(encoding='utf-8'))}

def build_one(cfg):
    bid = cfg['id']
    meta = BOOK_META.get(bid, {})
    title = meta.get('name', cfg['name'])
    author = meta.get('author', cfg['author'])
    year = meta.get('year', cfg.get('year', 0))
    lang = meta.get('lang', cfg.get('lang','en'))
    desc = cfg.get('description','')
    source = cfg.get('source','')
    license_str = cfg.get('license','Public Domain')

    chapters = study_guide_chapters(cfg)
    if not chapters:
        raise RuntimeError('No chapters generated')

    epub_path = OUT / f'{bid}.epub'
    pdf_path = OUT / f'{bid}.pdf'
    cover_path = OUT / f'{bid}.cover.jpg'

    # EPUB
    epub = epub_bytes(title, author, lang, chapters, desc)
    epub_path.write_bytes(epub)

    # Cover
    cover_jpg(title, author, cover_path, bid)

    # PDF
    make_pdf(title, author, chapters, desc, pdf_path)

    pages = count_pdf_pages(pdf_path)
    return {
        'id': bid,
        'name': title,
        'author': author,
        'year': year,
        'isbn': meta.get('isbn','') or '',
        'description': desc,
        'language': lang,
        'source': source,
        'license': license_str,
        'page_count': pages,
        'epub_path': str(epub_path.resolve()),
        'pdf_path': str(pdf_path.resolve()),
        'cover_path': str(cover_path.resolve()),
        'status': 'ok'
    }

def main():
    manifest = []
    results = []
    # build by config order
    cfg_by_id = {c['id']: c for c in BOOK_CONFIGS}
    for bid in sorted(cfg_by_id.keys()):
        cfg = cfg_by_id[bid]
        title = BOOK_META.get(bid, {}).get('name', cfg['name'])
        print(f'Building {bid}: {title}', flush=True)
        try:
            rec = build_one(cfg)
            manifest.append({k: rec[k] for k in ['id','name','author','year','isbn','description','language','source','license','page_count','epub_path','pdf_path','cover_path']})
            results.append({'id': bid, 'title': title, 'pages': rec['page_count'], 'status': 'ok'})
            print(f'  OK pages={rec["page_count"]}', flush=True)
        except Exception as e:
            err = str(e)
            print(f'  FAIL {err}', flush=True)
            results.append({'id': bid, 'title': title, 'pages': 0, 'status': f'FAIL: {err[:200]}'})
            # still try to include partial info? No, manifest should be for produced items; but easier to include what exists
    (OUT/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    # summary
    print('\nSUMMARY')
    print('ID | Pages | Status | Title')
    print('---|---:|---|---')
    for r in results:
        print(f"{r['id']} | {r['pages']} | {r['status']} | {r['title']}")
    return results

if __name__ == '__main__':
    main()
