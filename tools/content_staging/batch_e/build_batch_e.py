#!/usr/bin/env python3
import os, io, zipfile, html, uuid, json, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).parent
OUT = BASE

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
        z.writestr('OEBPS/style.css', 'body{font-family:serif;margin:1.2em;line-height:1.7;} h1,h2,h3{line-height:1.3;} p{margin:0 0 1em 0;text-align:justify;} .src{font-size:0.9em;color:#444;} blockquote{margin:0 0 1em 1.2em;padding-left:0.8em;border-left:3px solid #999;}')
        for i,(h,body) in enumerate(chapters):
            z.writestr(f'OEBPS/ch{i}.xhtml', f'''<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>{html.escape(h)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body><h1>{html.escape(h)}</h1>{body}</body></html>''')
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
        ((85,45,30),(220,185,120),(250,244,238)),
        ((35,35,70),(190,170,220),(244,244,250)),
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
        words = text.split()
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

    tf = font(68, True)
    lines = wrap_text(title, tf, W-200)
    tsize=68
    while len(lines)>8 and tsize>42:
        tsize-=4
        tf=font(tsize,True)
        lines=wrap_text(title, tf, W-200)
    y=430
    for ln in lines:
        bbox=d.textbbox((0,0), ln, font=tf)
        tw=bbox[2]-bbox[0]
        d.text(((W-tw)/2,y), ln, fill=textc, font=tf)
        y += tsize + 18
    af = font(40, False)
    y += 20
    for ln in wrap_text(author, af, W-220):
        bbox=d.textbbox((0,0), ln, font=af)
        tw=bbox[2]-bbox[0]
        d.text(((W-tw)/2, y), ln, fill=accent, font=af)
        y += 56
    d.line([(W//2-120, y+40),(W//2+120, y+40)], fill=accent, width=2)
    pf = font(40, True)
    ptext = 'PUSTAKA NUAMLAH'
    bbox=d.textbbox((0,0), ptext, font=pf)
    tw=bbox[2]-bbox[0]
    d.text(((W-tw)/2, H-170), ptext, fill=accent, font=pf)
    sf = font(28, False)
    stext = 'Koleksi Edukasi & Domain Publik'
    bbox=d.textbbox((0,0), stext, font=sf)
    tw=bbox[2]-bbox[0]
    d.text(((W-tw)/2, H-120), stext, fill=textc, font=sf)
    img.save(path, 'JPEG', quality=92, optimize=True)

def html_for_pdf(title, author, chapters, description=''):
    body = f'<div class="cover"><h1>{html.escape(title)}</h1><p class="author">{html.escape(author)}</p><p class="pub">PUSTAKA NUAMLAH</p><p class="desc">{html.escape(description)}</p></div>'
    for h,c in chapters:
        body += f'<div class="chapter"><h2>{html.escape(h)}</h2>{c}</div>'
    return f'''<!DOCTYPE html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>
@page {{ size: A4; margin: 20mm 18mm 20mm 18mm; }}
body {{ font-family: "DejaVu Serif", Georgia, serif; font-size: 11pt; line-height: 1.65; color:#111; }}
.cover {{ page-break-after: always; text-align:center; padding-top:35%; }}
.cover h1 {{ font-size:28pt; margin-bottom:0.5em; }}
.cover .author {{ font-size:14pt; margin-bottom:2em; color:#333; }}
.cover .pub {{ font-size:12pt; letter-spacing:2px; color:#555; margin-top:3em; }}
.cover .desc {{ font-size:10pt; color:#444; margin-top:2em; max-width:32em; margin-left:auto; margin-right:auto; }}
.chapter {{ page-break-before: always; }}
h2 {{ font-size:16pt; margin-top:0; }}
p {{ margin:0 0 0.8em 0; text-align:justify; }}
blockquote {{ margin:0 0 0.8em 1.2em; padding-left:0.8em; border-left:3px solid #999; color:#333; }}
.src {{ font-size:9pt; color:#444; }}
</style></head><body>{body}</body></html>'''

def make_pdf(title, author, chapters, description, outpath):
    h = html_for_pdf(title, author, chapters, description)
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as f:
        f.write(h)
        tmp=f.name
    try:
        cmd = ['chromium','--headless','--no-sandbox','--disable-gpu','--print-to-pdf='+str(outpath),'--no-pdf-header-footer', tmp]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if r.returncode != 0 or not os.path.exists(outpath) or os.path.getsize(outpath) < 1000:
            cmd2 = ['soffice','--headless','--norestore','--nolockcheck','--nodefault','--nofirststartwizard','--convert-to','pdf','--outdir',str(Path(outpath).parent), tmp]
            r2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=240)
            produced = Path(outpath).parent / (Path(tmp).stem + '.pdf')
            if produced.exists() and str(produced) != str(outpath):
                produced.replace(outpath)
            if not os.path.exists(outpath) or os.path.getsize(outpath) < 1000:
                raise RuntimeError(f'PDF failed: {r.stderr[-400:]} | {getattr(r2,"stderr","")[-400:]}')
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
    return max(1, os.path.getsize(path)//50000)

BOOKS = []

BOOKS.append({
  "id": 76, "name": "Dasar-Dasar Kewirausahaan", "author": "Tim Pustaka Namlah", "year": 2026, "isbn": None,
  "description": "Panduan edukatif lengkap tentang dasar-dasar kewirausahaan: pola pikir wirausaha, peluang usaha, perencanaan, pemasaran, keuangan sederhana, dan etika bisnis.",
  "language": "id", "source": "Kompilasi edukatif asli oleh Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Mengenal Kewirausahaan", """<p>Kewirausahaan adalah kemampuan untuk melihat peluang, mengorganisasi sumber daya, dan menciptakan nilai bagi orang lain. Seorang wirausahawan tidak hanya mencari keuntungan, tetapi juga memecahkan masalah nyata di masyarakat. Dalam skala kecil, kewirausahaan bisa dimulai dari usaha rumahan, jasa sederhana, atau produk yang menjawab kebutuhan lingkungan sekitar.</p>
<p>Pola pikir wirausaha mencakup keberanian mencoba, kemauan belajar, ketekunan, dan tanggung jawab. Kegagalan bukan akhir, melainkan bagian dari proses belajar. Banyak usaha yang berhasil melewati tahap percobaan, revisi, dan perbaikan berulang kali.</p>
<p>Buku ini disusun untuk pembaca pemula. Tujuannya bukan menjanjikan kesuksesan instan, tetapi memberikan dasar yang kuat: memahami pelanggan, merencanakan usaha, mengelola uang, dan menjalankan bisnis dengan etika.</p>"""),
    ("Melihat Peluang dan Memahami Pelanggan", """<p>Peluang usaha sering muncul dari masalah sehari-hari. Pertanyaan sederhana dapat menjadi awal: apa yang menyulitkan orang di sekitar saya? Produk atau jasa apa yang bisa membuat pekerjaan mereka lebih mudah, cepat, atau nyaman? Pengamatan yang cermat lebih berharga daripada sekadar meniru tren.</p>
<p>Memahami pelanggan berarti mengenal kebutuhan, kebiasaan, dan kemampuan beli mereka. Seorang penjual makanan perlu tahu rasa yang disukai, jam ramai, dan harga yang masuk akal. Penyedia jasa perlu memahami kualitas, kecepatan, dan kepercayaan yang diharapkan pelanggan.</p>
<p>Riset sederhana dapat dilakukan dengan wawancara singkat, survei kecil, atau mencoba menawarkan produk dalam jumlah terbatas. Umpan balik awal membantu memperbaiki produk sebelum usaha diperbesar. Pelanggan yang merasa didengar lebih mungkin menjadi pendukung setia.</p>"""),
    ("Perencanaan Usaha Sederhana", """<p>Rencana usaha tidak harus rumit, tetapi harus jelas. Komponen dasar meliputi: produk atau jasa yang ditawarkan, target pelanggan, cara pemasaran, perkiraan biaya, harga jual, dan tujuan usaha. Rencana tertulis membantu pengusaha tetap fokus.</p>
<p>Mulailah dari skala yang dapat dikelola. Usaha kecil memungkinkan pengujian ide dengan risiko lebih rendah. Tentukan sumber daya yang dibutuhkan: bahan baku, alat, waktu, tempat, dan modal. Hitung juga biaya tersembunyi seperti transportasi, kemasan, atau biaya layanan digital.</p>
<p>Tujuan usaha sebaiknya spesifik dan terukur. Misalnya, "menjual 30 porsi dalam dua minggu" lebih jelas daripada "ingin laku banyak". Tujuan yang jelas memudahkan evaluasi dan perbaikan.</p>"""),
    ("Pemasaran dan Layanan Pelanggan", """<p>Pemasaran adalah cara memperkenalkan nilai produk kepada calon pelanggan. Pemasaran yang baik tidak harus mahal. Foto produk yang jelas, deskripsi jujur, testimoni pelanggan, dan pelayanan ramah dapat membangun kepercayaan.</p>
<p>Kenali keunggulan produk Anda. Apakah lebih cepat, lebih terjangkau, lebih sehat, lebih tahan lama, atau lebih dekat dengan pelanggan? Keunggulan ini harus disampaikan dengan jujur dan konsisten.</p>
<p>Layanan pelanggan adalah bagian penting dari pemasaran. Menjawab pertanyaan dengan sopan, mengakui kesalahan, dan memberikan solusi dapat mengubah keluhan menjadi kepercayaan. Pelanggan yang puas sering merekomendasikan usaha kepada orang lain.</p>"""),
    ("Keuangan Dasar dan Etika Usaha", """<p>Pengelolaan keuangan sederhana sangat penting. Catat semua pemasukan dan pengeluaran. Pisahkan uang usaha dari uang pribadi agar kondisi usaha terlihat jelas. Tanpa pencatatan, pengusaha bisa merasa untung padahal sebenarnya rugi.</p>
<p>Harga jual harus memperhitungkan biaya produksi, waktu, tenaga, dan margin yang wajar. Jangan menetapkan harga terlalu rendah hanya untuk bersaing, jika itu membuat usaha tidak berkelanjutan. Keberlanjutan lebih penting daripada keuntungan sesaat.</p>
<p>Etika usaha meliputi kejujuran dalam promosi, kualitas yang sesuai janji, pembayaran yang adil, dan kepedulian terhadap lingkungan. Usaha yang beretika membangun reputasi jangka panjang. Kepercayaan adalah modal yang sulit dibangun tetapi mudah hilang.</p>"""),
    ("Belajar, Bertumbuh, dan Bertahan", """<p>Wirausaha perlu terus belajar. Pasar berubah, teknologi berkembang, dan kebutuhan pelanggan bergeser. Evaluasi rutin membantu menemukan apa yang berhasil dan apa yang perlu diperbaiki. Catatan penjualan, umpan balik pelanggan, dan pengamatan kompetitor dapat menjadi sumber belajar.</p>
<p>Bertumbuh tidak selalu berarti menjadi besar dengan cepat. Terkadang bertumbuh berarti meningkatkan kualitas, menata sistem, atau memperkuat hubungan pelanggan. Pertumbuhan yang sehat memperhatikan kapasitas tim, arus kas, dan kesejahteraan pelaku usaha.</p>
<p>Kewirausahaan adalah perjalanan. Ada masa ramai dan masa sepi. Yang penting adalah menjaga integritas, merawat pelanggan, mengelola keuangan dengan bijak, dan terus memperbaiki diri. Dengan dasar yang kuat, usaha kecil pun dapat memberi manfaat nyata.</p>"""),
  ]
})

BOOKS.append({
  "id": 77, "name": "Manajemen Usaha Kecil dan Tim", "author": "Tim Pustaka Namlah", "year": 2026, "isbn": None,
  "description": "Panduan praktis mengelola usaha kecil dan tim kerja: perencanaan, pembagian tugas, komunikasi, pelayanan, keuangan, dan evaluasi kinerja.",
  "language": "id", "source": "Kompilasi edukatif asli oleh Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Dasar Manajemen Usaha Kecil", """<p>Manajemen usaha kecil adalah seni mengatur sumber daya terbatas agar menghasilkan nilai maksimal. Sumber daya itu bisa berupa uang, waktu, tenaga, alat, dan kepercayaan pelanggan. Usaha kecil sering memiliki keunggulan dalam kecepatan dan kedekatan dengan pelanggan, tetapi juga rentan jika tidak dikelola dengan rapi.</p>
<p>Manajemen yang baik dimulai dari tujuan yang jelas. Apa yang ingin dicapai bulan ini? Berapa target penjualan? Layanan apa yang harus dijaga kualitasnya? Tanpa arah, tim akan bekerja keras tetapi tidak selalu maju ke tujuan yang sama.</p>
<p>Pemilik usaha kecil perlu merangkap banyak peran. Namun seiring bertumbuh, kemampuan mengatur orang dan proses menjadi sama pentingnya dengan kemampuan membuat produk.</p>"""),
    ("Menyusun Peran dan Tanggung Jawab", """<p>Tim yang efektif memahami siapa mengerjakan apa. Pembagian tugas yang jelas mengurangi kebingungan, pekerjaan ganda, dan saling menyalahkan. Dalam usaha kecil, satu orang bisa memegang beberapa peran, tetapi tanggung jawab utamanya tetap perlu ditulis.</p>
<p>Deskripsi tugas sederhana dapat mencakup: tujuan peran, tugas harian, batas wewenang, dan tolok ukur keberhasilan. Misalnya, bagian kasir bertanggung jawab atas pencatatan transaksi, bukan menentukan harga tanpa persetujuan.</p>
<p>Pembagian tugas juga harus adil. Beban kerja yang tidak seimbang menimbulkan kelelahan dan konflik. Pemimpin perlu memantau distribusi tugas dan menyesuaikannya saat kondisi berubah.</p>"""),
    ("Komunikasi Tim yang Sehat", """<p>Komunikasi adalah perekat tim. Instruksi yang tidak jelas menyebabkan kesalahan yang sebenarnya bisa dihindari. Gunakan bahasa sederhana, pastikan pesan dipahami, dan beri ruang untuk pertanyaan.</p>
<p>Rapat singkat dan rutin dapat membantu menyamakan arah. Tidak perlu lama, yang penting fokus: apa yang sudah selesai, apa hambatan, dan apa prioritas berikutnya. Catatan rapat membantu tim mengingat keputusan.</p>
<p>Komunikasi sehat juga mencakup mendengarkan. Anggota tim yang merasa didengar lebih berani menyampaikan masalah sebelum menjadi krisis. Kritik sebaiknya diarahkan pada proses atau hasil kerja, bukan menyerang pribadi.</p>"""),
    ("Pelayanan, Operasional, dan Standar Kerja", """<p>Usaha kecil bertahan karena pelanggan percaya. Standar kerja membantu menjaga kualitas layanan. Standar bisa sederhana: waktu respon pesan, cara menyapa pelanggan, prosedur kebersihan, atau langkah penanganan keluhan.</p>
<p>Operasional yang rapi menghemat waktu dan mengurangi stres. Simpan bahan di tempat yang sama, gunakan daftar periksa, dan catat prosedur penting. Ketika ada anggota tim baru, standar kerja memudahkan pelatihan.</p>
<p>Keluhan pelanggan harus ditangani dengan tenang. Dengarkan, minta maaf bila perlu, dan tawarkan solusi yang masuk akal. Penanganan keluhan yang baik sering meninggalkan kesan lebih kuat daripada layanan yang biasa-biasa saja.</p>"""),
    ("Mengelola Keuangan dan Risiko", """<p>Keuangan usaha kecil harus dicatat setiap hari atau minimal secara rutin. Pisahkan modal, pendapatan, biaya operasional, dan laba. Catatan sederhana di buku atau spreadsheet sudah jauh lebih baik daripada mengandalkan ingatan.</p>
<p>Kenali risiko umum: persediaan menumpuk, piutang tidak tertagih, ketergantungan pada satu pelanggan besar, atau biaya mendadak. Siapkan dana cadangan bila memungkinkan. Keputusan pembelian sebaiknya didasarkan pada kebutuhan nyata, bukan dorongan sesaat.</p>
<p>Transparansi keuangan dalam batas yang wajar juga membangun kepercayaan tim. Anggota tim tidak harus tahu semua detail, tetapi mereka perlu memahami bagaimana kinerja usaha memengaruhi keberlanjutan pekerjaan.</p>"""),
    ("Evaluasi dan Pengembangan Tim", """<p>Evaluasi bukan untuk mencari siapa yang salah, tetapi untuk memperbaiki cara kerja. Lakukan evaluasi berkala: apa yang berjalan baik, apa yang boros waktu, dan apa yang membuat pelanggan puas atau kecewa.</p>
<p>Pengembangan tim dapat dilakukan melalui pelatihan sederhana, pendampingan, atau rotasi tugas. Anggota tim yang berkembang akan memberi nilai lebih bagi usaha. Apresiasi atas kerja yang baik juga penting, baik berupa pujian, bonus kecil, atau kesempatan belajar.</p>
<p>Usaha kecil yang sehat adalah usaha yang terus belajar. Dengan peran yang jelas, komunikasi baik, standar kerja, keuangan rapi, dan evaluasi rutin, tim kecil dapat menghasilkan dampak besar.</p>"""),
  ]
})

BOOKS.append({
  "id": 78, "name": "Keuangan Pribadi: Menabung, Anggaran, dan Tujuan", "author": "Tim Pustaka Namlah", "year": 2026, "isbn": None,
  "description": "Panduan lengkap dan praktis tentang keuangan pribadi: mencatat pemasukan-pengeluaran, membuat anggaran, menabung, mengelola utang, dan merencanakan tujuan keuangan.",
  "language": "id", "source": "Kompilasi edukatif asli oleh Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Mengapa Keuangan Pribadi Penting", """<p>Keuangan pribadi bukan hanya soal memiliki banyak uang, tetapi soal mengelola uang yang ada dengan bijak. Banyak orang merasa pendapatan mereka tidak cukup, padahal masalah utamanya adalah tidak adanya catatan, prioritas, dan rencana. Dengan pengelolaan yang baik, uang dapat membantu memenuhi kebutuhan, mengurangi stres, dan mencapai tujuan hidup.</p>
<p>Literasi keuangan adalah keterampilan dasar. Ia mencakup kemampuan membaca kondisi keuangan sendiri, membuat keputusan belanja, menabung, dan menghindari jebakan utang. Keterampilan ini penting untuk pelajar, pekerja, orang tua, maupun pelaku usaha kecil.</p>
<p>Buku ini memberikan langkah-langkah praktis. Anda tidak perlu langsung sempurna. Mulailah dari kebiasaan kecil yang konsisten.</p>"""),
    ("Mencatat Pemasukan dan Pengeluaran", """<p>Langkah pertama adalah mencatat. Tanpa catatan, kita mudah lupa ke mana uang pergi. Catat semua pemasukan: gaji, uang saku, hasil usaha, atau hadiah. Catat juga semua pengeluaran, termasuk yang kecil seperti jajan, parkir, atau pulsa tambahan.</p>
<p>Kategorikan pengeluaran menjadi kebutuhan, keinginan, dan tabungan/dana darurat. Kebutuhan mencakup makanan pokok, transportasi penting, tempat tinggal, dan kesehatan. Keinginan mencakup hal-hal yang menyenangkan tetapi tidak mendesak. Pemisahan ini membantu saat harus membuat pilihan.</p>
<p>Gunakan alat yang nyaman: buku catatan, spreadsheet, atau aplikasi. Yang terpenting bukan alatnya, tetapi konsistensi. Evaluasi catatan setiap minggu untuk melihat pola pengeluaran.</p>"""),
    ("Membuat Anggaran yang Realistis", """<p>Anggaran adalah rencana penggunaan uang. Anggaran yang baik realistis, bukan terlalu ketat sampai sulit dijalani. Mulailah dengan pendapatan bersih, lalu alokasikan untuk kebutuhan pokok, kewajiban, tabungan, dan keinginan.</p>
<p>Salah satu pendekatan sederhana adalah membagi pendapatan ke beberapa pos: kebutuhan, tabungan, dan keinginan. Persentasenya dapat disesuaikan dengan kondisi. Orang dengan biaya tetap tinggi mungkin perlu porsi kebutuhan lebih besar, tetapi tetap menyisihkan tabungan sekecil apa pun.</p>
<p>Anggaran juga perlu fleksibel. Ada bulan dengan pengeluaran tak terduga. Jika anggaran jebol, jangan menyerah. Periksa penyebabnya, lalu sesuaikan rencana bulan berikutnya.</p>"""),
    ("Menabung, Dana Darurat, dan Utang", """<p>Menabung adalah membayar diri sendiri untuk masa depan. Simpan tabungan di awal setelah menerima uang, bukan menunggu sisa. Prinsip "sisihkan dulu, baru belanja" membantu membangun kebiasaan.</p>
<p>Dana darurat penting untuk kejadian tak terduga seperti sakit, perbaikan mendesak, atau kehilangan pendapatan sementara. Besarannya berbeda-beda sesuai kondisi, tetapi memiliki cadangan memberi rasa aman dan mencegah utang konsumtif.</p>
<p>Utang perlu dikelola hati-hati. Bedakan utang produktif dan konsumtif. Hindari meminjam untuk gaya hidup yang tidak perlu. Jika memiliki utang, buat daftar utang, bunga, dan tenggat waktu. Prioritaskan pembayaran yang paling membebani dan hindari menambah utang baru.</p>"""),
    ("Tujuan Keuangan dan Kebiasaan Jangka Panjang", """<p>Tujuan keuangan memberi arah. Tujuan bisa jangka pendek seperti membeli buku atau memperbaiki alat, jangka menengah seperti dana pendidikan, atau jangka panjang seperti modal usaha. Tuliskan tujuan, perkiraan biaya, dan waktu yang dibutuhkan.</p>
<p>Tujuan yang jelas membuat menabung terasa lebih bermakna. Alih-alih "ingin hemat", Anda memiliki alasan konkret. Pantau kemajuan secara berkala dan rayakan pencapaian kecil.</p>
<p>Kebiasaan keuangan yang baik tumbuh dari tindakan kecil: mencatat, menunda pembelian impulsif, membandingkan harga, dan mengevaluasi anggaran. Dengan konsistensi, keuangan pribadi dapat menjadi alat untuk hidup yang lebih tenang dan terencana.</p>"""),
  ]
})

BOOKS.append({
  "id": 79, "name": "Perdagangan, Pasar, dan Etika Bisnis", "author": "Tim Pustaka Namlah", "year": 2026, "isbn": None,
  "description": "Buku edukatif tentang dasar perdagangan, cara kerja pasar, persaingan sehat, kontrak sederhana, hak konsumen, dan etika bisnis.",
  "language": "id", "source": "Kompilasi edukatif asli oleh Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Apa Itu Perdagangan dan Pasar", """<p>Perdagangan adalah kegiatan pertukaran barang atau jasa antara pihak-pihak yang saling membutuhkan. Sejak lama, perdagangan membantu masyarakat memperoleh barang yang tidak dapat mereka hasilkan sendiri. Pasar adalah tempat—fisik maupun digital—di mana penjual dan pembeli bertemu.</p>
<p>Dalam pasar, harga dipengaruhi oleh banyak faktor: biaya produksi, ketersediaan barang, permintaan, kualitas, dan persaingan. Harga bukan sekadar angka, tetapi sinyal yang memengaruhi keputusan produsen dan konsumen.</p>
<p>Memahami pasar membantu pelaku usaha membuat keputusan lebih baik. Ia juga membantu konsumen menjadi lebih cermat dalam memilih produk dan layanan.</p>"""),
    ("Penawaran, Permintaan, dan Persaingan Sehat", """<p>Permintaan menggambarkan seberapa banyak konsumen ingin membeli pada tingkat harga tertentu. Penawaran menggambarkan seberapa banyak produsen bersedia menjual. Ketika permintaan tinggi dan penawaran terbatas, harga cenderung naik. Ketika penawaran melimpah, harga dapat turun.</p>
<p>Persaingan sehat mendorong pelaku usaha meningkatkan kualitas, pelayanan, dan efisiensi. Persaingan menjadi tidak sehat ketika ada kecurangan, penipuan, atau upaya merusak pesaing secara tidak etis. Bisnis yang baik bersaing dengan nilai, bukan dengan kebohongan.</p>
<p>Bagi konsumen, persaingan sehat memberi pilihan. Bagi pelaku usaha, persaingan menjadi pendorong inovasi dan perbaikan.</p>"""),
    ("Kepercayaan, Kontrak, dan Catatan Transaksi", """<p>Kepercayaan adalah fondasi perdagangan. Pembeli percaya barang sesuai deskripsi; penjual percaya pembayaran akan diterima. Untuk menjaga kepercayaan, catatan transaksi sangat penting. Nota, faktur, atau pesan kesepakatan tertulis membantu mencegah salah paham.</p>
<p>Kontrak sederhana menjelaskan hak dan kewajiban kedua pihak: apa yang dijual, harga, jumlah, waktu pengiriman, dan cara penyelesaian jika ada masalah. Kontrak tidak harus rumit, tetapi harus jelas.</p>
<p>Kebiasaan mendokumentasikan kesepakatan melindungi semua pihak. Dalam usaha kecil, dokumentasi yang rapi juga membantu evaluasi bisnis dan perencanaan pajak atau modal di masa depan.</p>"""),
    ("Hak Konsumen dan Tanggung Jawab Pelaku Usaha", """<p>Konsumen berhak mendapatkan informasi yang benar, produk yang aman, dan layanan yang sesuai janji. Mereka juga berhak menyampaikan keluhan. Pelaku usaha bertanggung jawab memberikan deskripsi jujur, menjaga kualitas, dan menangani masalah dengan adil.</p>
<p>Tanggung jawab tidak hanya pada saat penjualan. Layanan purna jual, garansi yang jelas, dan respons terhadap keluhan menunjukkan integritas bisnis. Mengabaikan konsumen setelah transaksi merusak reputasi.</p>
<p>Konsumen juga memiliki tanggung jawab: membaca informasi produk, menggunakan produk sesuai petunjuk, dan berkomunikasi secara jujur. Hubungan dagang yang sehat dibangun oleh kedua pihak.</p>"""),
    ("Etika Bisnis dalam Praktik", """<p>Etika bisnis adalah prinsip moral dalam menjalankan usaha. Ini mencakup kejujuran, keadilan, tanggung jawab, dan rasa hormat terhadap orang lain. Etika bukan hiasan, tetapi dasar keberlanjutan bisnis.</p>
<p>Contoh praktik etis: tidak melebih-lebihkan manfaat produk, tidak menyembunyikan biaya, membayar pemasok tepat waktu, memperlakukan pekerja dengan layak, dan tidak merusak lingkungan. Keputusan etis kadang terasa mahal dalam jangka pendek, tetapi membangun kepercayaan jangka panjang.</p>
<p>Dalam dunia digital, etika juga mencakup perlindungan data pelanggan, transparansi iklan, dan penolakan terhadap ulasan palsu. Bisnis yang etis menciptakan pasar yang lebih sehat bagi semua.</p>"""),
  ]
})

BOOKS.append({
  "id": 80, "name": "Grimm's Fairy Tales (Selected)", "author": "Jacob and Wilhelm Grimm", "year": 1812, "isbn": None,
  "description": "A selection of classic fairy tales from the Brothers Grimm in public-domain English translations, presented with short introductions for modern readers.",
  "language": "en", "source": "Project Gutenberg - Grimm's Fairy Tales (public-domain translations)", "license": "Public Domain",
  "chapters": [
    ("About the Brothers Grimm", """<p>Jacob and Wilhelm Grimm were German scholars and storytellers who collected and published folk tales in the early nineteenth century. Their collection, <em>Children's and Household Tales</em> (1812), preserved stories that had been shared orally for generations. These tales include wonder, danger, humor, and moral lessons.</p>
<p>This selection uses public-domain English translations. The stories reflect their historical origins; some contain old-fashioned ideas or frightening moments. They are presented here for literary and educational reading.</p>
<p>Fairy tales endure because they speak to enduring human themes: courage, kindness, cleverness, justice, and the hope that hardship can be overcome.</p>"""),
    ("Hansel and Gretel", """<p>Hansel and Gretel tells of two children lost in a forest who discover a house made of bread, cake, and sugar. The house belongs to a witch who intends to harm them, but the children use courage and quick thinking to escape.</p>
<p>In a public-domain translation, the story begins: <blockquote>"Hard by a great forest dwelt a poor wood-cutter with his wife and his two children. The boy was called Hansel and the girl Gretel. He had little to bite and to break, and once when great dearth fell on the land, he could no longer procure even daily bread."</blockquote></p>
<p>The tale moves from fear to resourcefulness. Gretel's bravery at the climax—pushing the witch into the oven—shows that even the smallest person can act decisively. The children return home with treasures, and their hardship ends. The story acknowledges hunger and danger, but it also affirms intelligence, sibling loyalty, and survival.</p>"""),
    ("Rumpelstiltskin", """<p>Rumpelstiltskin is a tale about promises, names, and clever escape. A miller's daughter is forced to spin straw into gold, an impossible task. A strange little man helps her, but demands her first child in return. When the time comes, she can save her child only by discovering his name.</p>
<p>The public-domain tale captures the moment of discovery: <blockquote>"The devil has told you that! the devil has told you that!" cried the little man, and in his anger he plunged his right foot so deep into the earth that his whole leg went in.</blockquote></p>
<p>The story explores the danger of rash promises and the power of knowledge. It also reminds readers that boastfulness—the miller's false claim—can create serious trouble for others. Like many Grimm tales, it blends the magical with a moral warning.</p>"""),
    ("The Fisherman and His Wife", """<p>This tale follows a poor fisherman who catches a magical flounder that grants wishes. At first, his wife asks for a modest cottage. But each wish leads to another: a castle, kingship, emperorship, and finally the desire to control the sun and moon.</p>
<p>The sea changes with each greedy request, from clear green to dark and stormy. The repeated refrain underscores the growing danger of dissatisfaction. In the end, the couple is returned to their original poor hut.</p>
<p>The story is a clear lesson about greed and contentment. It does not condemn ambition itself, but it warns against the endless desire for more. The fisherman's discomfort contrasts with his wife's escalating demands, inviting readers to consider where enough lies.</p>"""),
    ("Snow White (Selected)", """<p>Snow White is one of the most famous Grimm tales. A queen envies the beauty of her stepdaughter and repeatedly tries to harm her. Snow White finds refuge with seven dwarfs, but danger follows her until a prince's arrival breaks the spell.</p>
<p>The public-domain opening sets the iconic scene: <blockquote>"It was the middle of winter, when the broad flakes of snow were falling around, that the queen sat at a window sewing, and the frame of the window was made of black ebony. And whilst she was sewing and looking out of the window at the snow, she pricked her finger with the needle, and three drops of blood fell upon the snow."</blockquote></p>
<p>Beneath the magical elements lies a story about envy, vulnerability, and kindness. The dwarfs' hospitality gives Snow White safety, while the queen's jealousy destroys her. The tale has been retold many times, but the Grimm version retains a stark, memorable power.</p>"""),
  ]
})

BOOKS.append({
  "id": 81, "name": "Hans Christian Andersen's Fairy Tales (Selected)", "author": "Hans Christian Andersen", "year": 1837, "isbn": None,
  "description": "A public-domain selection of Hans Christian Andersen's fairy tales, including beloved stories of compassion, imagination, and resilience.",
  "language": "en", "source": "Project Gutenberg - Andersen's Fairy Tales (public-domain translations)", "license": "Public Domain",
  "chapters": [
    ("Hans Christian Andersen", """<p>Hans Christian Andersen (1805–1875) was a Danish author whose fairy tales became part of world literature. Unlike collectors who mainly recorded folk tales, Andersen wrote original stories with distinctive voice, emotion, and imagination. His tales often combine wonder with sadness, humor, and moral insight.</p>
<p>This selection includes public-domain translations of some of his best-known stories. Andersen's characters—mermaids, ugly ducklings, steadfast tin soldiers—have become cultural symbols. Yet the stories remain fresh because they speak honestly about longing, difference, and hope.</p>"""),
    ("The Ugly Duckling", """<p><em>The Ugly Duckling</em> tells of a bird who is mocked and rejected because he looks different. He suffers through loneliness and winter, but in spring discovers he has grown into a beautiful swan.</p>
<p>A public-domain translation conveys his transformation: <blockquote>"He bent his head towards the water, and saw his own image reflected; but what did he see? He beheld his own form, no longer that of a plump, ugly, grey bird—it was that of a swan."</blockquote></p>
<p>The story is often read as a tale about self-worth and belonging. It reminds readers that growth takes time and that harsh judgments can be wrong. Andersen gives dignity to the outsider and suggests that true identity may not be immediately visible.</p>"""),
    ("The Little Mermaid (Selected)", """<p>Andersen's <em>The Little Mermaid</em> is more bittersweet than many later adaptations. The mermaid longs for an immortal soul and for the love of a human prince. She makes a painful bargain to gain human legs, knowing every step will hurt.</p>
<p>The story explores longing, sacrifice, and the cost of desire. Andersen does not give the mermaid an easy happy ending; instead, he offers a conclusion shaped by spiritual yearning and compassion. This complexity is part of the tale's enduring power.</p>
<p>Readers can appreciate the story as a fantasy and as a reflection on identity. The mermaid stands between worlds, unable to fully belong to either, yet persistent in her hope.</p>"""),
    ("The Emperor's New Clothes", """<p>In this famous tale, two swindlers convince an emperor they can weave cloth invisible to anyone unfit for office or foolish. No one dares admit they see nothing—until a child speaks the truth.</p>
<p>The public-domain story captures the moment: <blockquote>"But he has nothing on!" said a little child. "Listen to the voice of innocence!" exclaimed his father; and what the child had said was whispered from one to another.</blockquote></p>
<p>The tale is a sharp satire of pride, fear, and social conformity. It shows how people can participate in falsehood because they are afraid of looking foolish. The child's honesty breaks the spell, reminding readers of the value of plain truth.</p>"""),
    ("The Steadfast Tin Soldier", """<p>This tale follows a one-legged tin soldier who loves a paper ballerina. He endures many accidents—a fall from a window, a ride in a paper boat, and a encounter with a fish—yet remains steadfast in his feelings.</p>
<p>Andersen gives the soldier quiet dignity. Even when he cannot speak or move freely, he remains constant. The ending is poignant rather than triumphant, which is characteristic of Andersen's emotional honesty.</p>
<p>The story invites reflection on loyalty, courage, and fate. Its melancholy beauty has made it one of Andersen's most memorable works, showing that fairy tales can hold both tenderness and sorrow.</p>"""),
  ]
})

BOOKS.append({
  "id": 82, "name": "Alice's Adventures in Wonderland (Selected)", "author": "Lewis Carroll", "year": 1865, "isbn": None,
  "description": "Selected chapters and episodes from Lewis Carroll's Alice's Adventures in Wonderland, a public-domain classic of imagination, nonsense, and curiosity.",
  "language": "en", "source": "Project Gutenberg - Alice's Adventures in Wonderland", "license": "Public Domain",
  "chapters": [
    ("About Alice's Adventures", """<p><em>Alice's Adventures in Wonderland</em> was published in 1865 by Lewis Carroll, the pen name of Charles Lutwidge Dodgson. The story follows Alice as she falls down a rabbit hole into a world where logic is turned upside down. Its playful language, absurd characters, and dreamlike episodes have delighted readers for generations.</p>
<p>This edition presents selected public-domain episodes with brief context. Carroll's original text is known for wit and nonsense; readers are encouraged to enjoy its strangeness rather than demand ordinary logic.</p>"""),
    ("Down the Rabbit-Hole", """<p>The story begins with one of the most famous openings in English literature: <blockquote>"Alice was beginning to get very tired of sitting by her sister on the bank, and of having nothing to do: once or twice she had peeped into the book her sister was reading, but it had no pictures or conversations in it, 'and what is the use of a book,' thought Alice 'without pictures or conversation?'"</blockquote></p>
<p>Alice follows a White Rabbit with a waistcoat-pocket and watch, then falls down a deep well. The fall becomes a strange, floating moment where she wonders about geography, cats, and whether she might arrive on the other side of the world. Carroll immediately establishes the blend of childlike curiosity and absurd reasoning that defines the book.</p>"""),
    ("The Mad Tea-Party", """<p>At the Mad Tea-Party, Alice meets the March Hare, the Hatter, and the Dormouse. Their conversation circles around riddles, time, and manners, but never settles into ordinary sense. The Hatter's famous riddle—"Why is a raven like a writing-desk?"—has no intended answer in the story, which frustrates Alice and amuses readers.</p>
<p>The scene satirizes social conventions. Alice expects polite tea-party behavior, but Wonderland turns etiquette into confusion. Carroll uses nonsense to expose how arbitrary rules can feel, especially to a child.</p>
<p>Alice eventually leaves in annoyance, saying it is "the stupidest tea-party I ever was at in all my life." Her reaction grounds the absurdity: she is curious, but not endlessly patient.</p>"""),
    ("The Queen's Croquet-Ground", """<p>The Queen of Hearts dominates this episode with her furious cry, "Off with his head!" The croquet game is absurd: the mallets are flamingos, the balls are hedgehogs, and the arches are card-soldiers who keep moving.</p>
<p>Alice observes the chaos with increasing confidence. Though the Queen is terrifying, the threats are often empty. Carroll plays with the idea of authority—loud, dramatic, and irrational. Alice learns to navigate a world where power does not always make sense.</p>
<p>The episode also highlights Alice's growth. She becomes less intimidated and more willing to question what she sees, even in a place ruled by nonsense.</p>"""),
    ("Who Stole the Tarts?", """<p>Near the end, Alice attends a trial where the Knave of Hearts is accused of stealing tarts. The courtroom is chaotic, the evidence is ridiculous, and the King acts as a poor judge. Alice grows larger and more confident, finally objecting to the nonsense.</p>
<p>When she declares, "You're nothing but a pack of cards!", the whole world rises up and she wakes up on the riverbank. The dream ends, but the story leaves a lasting impression of imagination's freedom.</p>
<p>Carroll's Wonderland remains powerful because it respects a child's intelligence while celebrating play. It invites readers to question rules, enjoy language, and follow curiosity wherever it leads.</p>"""),
  ]
})

BOOKS.append({
  "id": 83, "name": "The Wonderful Wizard of Oz (Selected)", "author": "L. Frank Baum", "year": 1900, "isbn": None,
  "description": "Selected episodes from L. Frank Baum's The Wonderful Wizard of Oz, a public-domain American classic about courage, friendship, and the journey home.",
  "language": "en", "source": "Project Gutenberg - The Wonderful Wizard of Oz", "license": "Public Domain",
  "chapters": [
    ("A Journey to Oz", """<p>L. Frank Baum published <em>The Wonderful Wizard of Oz</em> in 1900. It tells the story of Dorothy, a girl from Kansas who is carried by a cyclone to the magical Land of Oz. Her desire to return home drives the adventure, but along the way she discovers friendship and inner strength.</p>
<p>This selection presents key public-domain episodes. Baum's story is imaginative and accessible, combining fantasy with simple human truths.</p>"""),
    ("The Cyclone and the Yellow Brick Road", """<p>The story opens in gray Kansas, where Dorothy lives with Uncle Henry and Aunt Em. A cyclone lifts her house into the sky and carries it to Oz. When Dorothy steps out, she finds a colorful land and learns that her house has landed on the Wicked Witch of the East.</p>
<p>The Good Witch of the North gives Dorothy the silver shoes and advises her to follow the Yellow Brick Road to the Emerald City. There, the Wizard of Oz may help her return home. The road becomes the story's central symbol: a path forward through uncertainty.</p>
<p>Dorothy's journey begins with loss and confusion, but also with wonder. Baum quickly establishes the contrast between ordinary life and magical possibility.</p>"""),
    ("Companions on the Road", """<p>Dorothy meets three companions: the Scarecrow, who wants brains; the Tin Woodman, who wants a heart; and the Cowardly Lion, who wants courage. Each believes he lacks something essential.</p>
<p>As they travel, their actions reveal what they already possess. The Scarecrow solves problems, the Tin Woodman shows deep compassion, and the Lion faces danger despite fear. Baum gently suggests that qualities like intelligence, love, and courage are demonstrated through action, not granted by magic.</p>
<p>The friendship among the travelers is the heart of the story. They support one another through dangers, proving that shared purpose can make a difficult journey possible.</p>"""),
    ("The Wizard Revealed", """<p>In the Emerald City, the Wizard appears mighty and terrifying. But when Dorothy and her friends return after defeating the Wicked Witch of the West, they discover he is an ordinary man from Omaha hidden behind tricks and devices.</p>
<p>The revelation is disappointing yet meaningful. The Wizard cannot give magical brains, heart, or courage, but he can offer symbols—a diploma, a silk heart, a drink of "courage"—that help the characters recognize their own qualities.</p>
<p>Baum's point is not that the Wizard is merely a fraud. It is that confidence and self-recognition often come from within. The companions already had what they sought.</p>"""),
    ("There's No Place Like Home", """<p>Dorothy's final lesson comes from Glinda, the Good Witch of the South. The silver shoes had the power to take her home all along. Dorothy only needed to know how to use them.</p>
<p>When she clicks her heels and says farewell to Oz, she returns to Kansas. The ending affirms the value of home, but it does not erase the importance of the journey. Dorothy comes back wiser, having learned about friendship, courage, and self-trust.</p>
<p>The story remains beloved because it balances adventure with emotional warmth. Oz is marvelous, but Dorothy's heart knows where she belongs.</p>"""),
  ]
})

BOOKS.append({
  "id": 84, "name": "The Adventures of Pinocchio (Selected)", "author": "Carlo Collodi", "year": 1883, "isbn": None,
  "description": "Selected episodes from Carlo Collodi's Pinocchio, a public-domain classic about choices, consequences, honesty, and growing up.",
  "language": "en", "source": "Project Gutenberg - The Adventures of Pinocchio (public-domain translation)", "license": "Public Domain",
  "chapters": [
    ("Pinocchio and Geppetto", """<p>Carlo Collodi's <em>The Adventures of Pinocchio</em> was first published in Italy in the early 1880s. It tells the story of a wooden puppet carved by Geppetto who dreams of becoming a real boy. Pinocchio's journey is funny, chaotic, and sometimes harsh, but it carries strong lessons about responsibility and love.</p>
<p>This selection presents key public-domain episodes. Collodi's Pinocchio is more mischievous and impulsive than many modern versions, which makes his growth more meaningful.</p>"""),
    ("A Puppet with a Mind of His Own", """<p>From the beginning, Pinocchio is lively and disobedient. As soon as he can walk, he runs away from Geppetto, causing trouble for himself and others. His curiosity and impatience lead him into danger again and again.</p>
<p>Collodi does not present Pinocchio as evil; he presents him as childish and untested. The puppet wants fun, freedom, and easy rewards. But the world responds with consequences. The story's humor keeps the lessons from feeling heavy-handed.</p>
<p>Geppetto's patience and love remain constant. Even when Pinocchio causes pain, the old woodcarver continues to care for him, showing that love can be firm without giving up.</p>"""),
    ("Temptation and Consequences", """<p>Pinocchio repeatedly meets characters who tempt him with shortcuts. The promise of easy pleasure often leads to trouble. One of the most famous episodes is his visit to Toyland, where boys can play all day but pay a terrible price for neglecting responsibility.</p>
<p>The story also includes the well-known detail of Pinocchio's nose growing when he lies. The nose becomes a visible sign that dishonesty cannot be hidden forever. Collodi uses fantasy to make a moral truth memorable.</p>
<p>These episodes teach that freedom without judgment can become a trap. Pinocchio must learn to distinguish between fun that nourishes life and pleasure that destroys it.</p>"""),
    ("The Search for Geppetto", """<p>As Pinocchio matures, his concern shifts from himself to others. When he learns that Geppetto has been lost at sea while searching for him, Pinocchio sets out to find his father. This marks a turning point in his character.</p>
<p>The journey is dangerous, but Pinocchio persists. He shows courage, loyalty, and willingness to sacrifice. The puppet who once ran away now runs toward responsibility.</p>
<p>Collodi's story suggests that growing up is not merely about age or form. It is about learning to care, to work, and to keep promises.</p>"""),
    ("Becoming Real", """<p>In the end, Pinocchio's devotion and hard work lead to his transformation into a real boy. The change is not a random reward; it reflects the inner change he has already made.</p>
<p>The moral of Pinocchio is clear but not simple. It acknowledges that children make mistakes, that temptation is real, and that growth takes time. It also affirms that love, effort, and honesty can redeem failure.</p>
<p>More than a century after its publication, Pinocchio remains powerful because it speaks to the difficult, hopeful process of becoming human.</p>"""),
  ]
})

BOOKS.append({
  "id": 85, "name": "Malin Kundang", "author": "Cerita Rakyat Minangkabau", "year": 1900, "isbn": None,
  "description": "Retelling edukatif cerita rakyat Minangkabau Malin Kundang, disajikan secara lengkap dan hormat dengan penekanan pada nilai keluarga, kerendahan hati, dan tanggung jawab moral.",
  "language": "id", "source": "Cerita rakyat Nusantara / domain publik", "license": "Domain Publik / Kompilasi Edukatif Terbuka",
  "chapters": [
    ("Asal Usul Cerita", """<p>Malin Kundang adalah salah satu cerita rakyat paling dikenal dari Minangkabau, Sumatra Barat. Kisah ini telah diwariskan secara lisan selama bergenerasi dan memiliki banyak variasi. Inti ceritanya hampir sama: seorang anak miskin merantau, menjadi berhasil, lalu melupakan asal-usulnya.</p>
<p>Dalam versi yang populer, Malin Kundang dikutuk menjadi batu karena durhaka kepada ibunya. Di pantai Air Manis, Padang, terdapat batu yang dikaitkan dengan legenda ini. Terlepas dari detail lokal yang berbeda-beda, cerita ini hidup sebagai pengingat tentang bakti kepada orang tua.</p>
<p>Retelling ini disajikan secara edukatif dan hormat terhadap budaya Minangkabau. Cerita rakyat bukan hanya hiburan, tetapi juga sarana nilai dan ingatan kolektif.</p>"""),
    ("Ibu dan Anak di Pesisir", """<p>Di sebuah desa pesisir, hiduplah seorang janda miskin bersama anaknya, Malin Kundang. Sang ibu bekerja keras mencari nafkah, sementara Malin tumbuh sebagai anak yang kuat dan cerdas. Kehidupan mereka sederhana, tetapi penuh kasih.</p>
<p>Malin sering membantu ibunya dan memandang laut dengan rasa ingin tahu. Kapal-kapal yang datang dan pergi membuatnya bermimpi tentang kehidupan di negeri jauh. Ia ingin mengubah nasib, bukan hanya untuk dirinya, tetapi juga untuk ibunya.</p>
<p>Sang ibu mendukung impian anaknya, meski hatinya berat. Ia tahu merantau adalah bagian dari tradisi dan harapan, tetapi juga berarti berpisah.</p>"""),
    ("Merantau dan Berhasil", """<p>Suatu hari, kesempatan datang. Sebuah kapal besar berlabuh, dan Malin memohon izin untuk ikut merantau. Dengan air mata, ibunya melepasnya. "Jaga dirimu, Nak. Jangan lupakan ibumu dan kampung halamanmu," pesannya.</p>
<p>Tahun demi tahun berlalu. Malin bekerja keras, belajar berdagang, dan menghadapi badai kehidupan di perantauan. Ketekunannya membuahkan hasil. Ia menjadi pedagang kaya, memiliki kapal, dan menikah dengan seorang perempuan dari keluarga terpandang.</p>
<p>Kabar tentang keberhasilan Malin akhirnya sampai ke kampung halamannya. Sang ibu sangat bahagia. Setiap hari ia menatap laut, berdoa agar anaknya pulang dengan selamat.</p>"""),
    ("Pertemuan yang Menyakitkan", """<p>Akhirnya kapal Malin berlabuh di pantai kampung halamannya. Penduduk desa mengenalinya dan segera memberitahu ibunya. Dengan penuh harap, sang ibu berlari ke pelabuhan. Pakaiannya sederhana, wajahnya telah menua oleh kerja keras dan penantian.</p>
<p>Ia memeluk Malin dan memanggil namanya dengan haru. Namun Malin merasa malu di hadapan istrinya dan awak kapal. Ia menolak mengakui perempuan tua itu sebagai ibunya. Ia berkata dengan keras bahwa ibunya bukan orang miskin seperti itu.</p>
<p>Hati sang ibu hancur. Ia tidak meminta kekayaan, hanya pengakuan dan kasih seorang anak. Dalam kesedihannya, ia berdoa kepada Tuhan agar keadilan ditegakkan.</p>"""),
    ("Pelajaran dari Legenda", """<p>Dalam legenda, doa sang ibu dikabulkan. Badai datang, kapal Malin hancur, dan ia berubah menjadi batu. Bagian cerita ini sering dipahami sebagai simbol akibat moral dari kedurhakaan. Terlepas dari cara setiap orang memaknai unsur legenda, pesan utamanya jelas: keberhasilan tidak boleh membuat seseorang melupakan asal-usul dan orang tua.</p>
<p>Cerita Malin Kundang mengajarkan kerendahan hati, bakti, dan tanggung jawab moral. Orang tua adalah bagian dari perjalanan hidup kita. Mengakui mereka, terutama dalam keadaan sederhana, adalah bentuk kemanusiaan.</p>
<p>Sebagai cerita rakyat, Malin Kundang terus relevan. Ia mengingatkan bahwa nilai seseorang tidak diukur oleh kekayaan atau status, tetapi oleh sikapnya terhadap kasih yang pernah membesarkannya.</p>"""),
  ]
})

BOOKS.append({
  "id": 86, "name": "Sangkuriang", "author": "Cerita Rakyat Sunda", "year": 1900, "isbn": None,
  "description": "Retelling edukatif legenda Sangkuriang dari tradisi Sunda, disajikan dengan hormat sebagai warisan cerita rakyat tentang janji, takdir, dan pengendalian diri.",
  "language": "id", "source": "Cerita rakyat Sunda / domain publik", "license": "Domain Publik / Kompilasi Edukatif Terbuka",
  "chapters": [
    ("Legenda dari Tatar Sunda", """<p>Sangkuriang adalah legenda terkenal dari Jawa Barat yang berkaitan dengan asal-usul Gunung Tangkuban Parahu. Seperti banyak cerita rakyat, kisah ini memiliki berbagai versi. Unsur-unsur utamanya meliputi Dayang Sumbi, Sangkuriang, syarat mustahil, dan perubahan alam yang dramatis.</p>
<p>Legenda ini menggabungkan unsur manusia, keajaiban, dan alam. Ia bukan catatan sejarah literal, melainkan warisan budaya yang menyimpan nilai tentang janji, kesabaran, dan akibat dari tindakan tergesa-gesa.</p>
<p>Retelling ini disusun untuk pembaca modern dengan sikap hormat terhadap tradisi Sunda. Tujuannya adalah mengenalkan cerita, bukan mengklaim satu versi sebagai satu-satunya yang benar.</p>"""),
    ("Dayang Sumbi dan Sangkuriang", """<p>Dalam kisah ini, Dayang Sumbi adalah seorang perempuan cantik dan bijaksana yang hidup di hutan. Ia memiliki seekor anjing setia bernama Tumang, yang dalam beberapa versi dipercaya memiliki asal-usul istimewa. Suatu hari, karena sebuah kejadian yang menyakitkan, Tumang mati, dan Dayang Sumbi sangat berduka.</p>
<p>Dayang Sumbi memiliki seorang anak bernama Sangkuriang. Karena keadaan tertentu, Sangkuriang tumbuh tanpa mengetahui seluruh kisah masa lalunya. Ia menjadi pemuda yang kuat, berani, dan suka berburu.</p>
<p>Waktu berlalu. Dayang Sumbi dianugerahi awet muda dalam legenda, sementara Sangkuriang pergi mengembara dan mengalami banyak petualangan. Takdir kemudian mempertemukan mereka kembali tanpa saling mengenali.</p>"""),
    ("Janji yang Mustahil", """<p>Sangkuriang jatuh cinta kepada Dayang Sumbi, tidak menyadari siapa perempuan itu sebenarnya. Dayang Sumbi akhirnya mengenali tanda pada kepala Sangkuriang dan menyadari kenyataan yang mengejutkan. Ia berusaha menolak lamaran dengan cara yang bijak, tetapi Sangkuriang tetap memaksa.</p>
<p>Dayang Sumbi kemudian mengajukan syarat yang tampaknya mustahil: Sangkuriang harus membuat sebuah perahu besar dan sebuah telaga dalam satu malam, sebelum fajar tiba. Syarat ini dimaksudkan untuk menghentikan pernikahan yang tidak mungkin itu.</p>
<p>Sangkuriang menerima tantangan. Dengan kesaktian dan bantuan makhluk gaib dalam versi legenda, ia hampir menyelesaikan pekerjaan itu. Malam terasa terlalu cepat bagi Dayang Sumbi.</p>"""),
    ("Fajar yang Dipercepat", """<p>Melihat perahu hampir selesai, Dayang Sumbi berusaha menggagalkan usaha Sangkuriang. Ia memukul lesung dan mengibaskan kain merah, menciptakan suasana seolah fajar telah tiba. Ayam berkokok, dan penduduk terbangun.</p>
<p>Sangkuriang marah karena merasa ditipu. Dalam amarahnya, ia menendang perahu besar yang hampir selesai itu. Perahu itu terbalik dan dalam legenda menjadi Gunung Tangkuban Parahu, yang bentuknya menyerupai perahu terbalik.</p>
<p>Bagian ini menunjukkan bagaimana amarah dapat mengubah keadaan. Sangkuriang yang kuat secara fisik gagal mengendalikan emosinya. Dayang Sumbi, di sisi lain, bertindak untuk mencegah kesalahan besar.</p>"""),
    ("Makna dan Warisan Budaya", """<p>Legenda Sangkuriang dapat dibaca dari berbagai sudut: sebagai cerita asal-usul alam, kisah tragedi, atau pengingat tentang pengendalian diri. Ia mengajarkan bahwa kekuatan tanpa kebijaksanaan dapat membawa kerusakan.</p>
<p>Cerita ini juga menunjukkan pentingnya berpikir sebelum bertindak. Janji, keputusan, dan emosi memiliki konsekuensi. Dalam kehidupan nyata, "perahu terbalik" bisa berarti kesempatan yang rusak karena amarah.</p>
<p>Sebagai warisan budaya Sunda, Sangkuriang tetap hidup dalam ingatan masyarakat. Membacanya dengan hormat membantu kita memahami bagaimana leluhur menjelaskan alam, nilai, dan pengalaman manusia melalui cerita.</p>"""),
  ]
})

BOOKS.append({
  "id": 87, "name": "Timun Mas", "author": "Cerita Rakyat Jawa", "year": 1900, "isbn": None,
  "description": "Retelling lengkap dan ramah pembaca dari cerita rakyat Jawa Timun Mas, tentang keberanian, kecerdikan, dan harapan.",
  "language": "id", "source": "Cerita rakyat Jawa / domain publik", "license": "Domain Publik / Kompilasi Edukatif Terbuka",
  "chapters": [
    ("Doa Seorang Ibu", """<p>Timun Mas adalah cerita rakyat Jawa yang dikenal luas oleh anak-anak Indonesia. Kisah ini mengisahkan seorang perempuan tua yang sangat ingin memiliki anak. Meskipun hidup sederhana, ia tidak berhenti berdoa dan berharap.</p>
<p>Suatu hari, raksasa datang dan memberinya biji timun ajaib. Raksasa itu berjanji bahwa dari biji tersebut akan lahir seorang anak, tetapi dengan syarat: ketika anak itu dewasa, ia harus diserahkan kembali. Dalam keputusasaan dan harapan, sang perempuan menerima biji itu.</p>
<p>Cerita ini sering dibacakan sebagai dongeng pengantar tidur, tetapi juga mengandung nilai tentang keberanian, kecerdikan, dan kasih sayang orang tua.</p>"""),
    ("Lahirnya Timun Mas", """<p>Sang perempuan menanam biji timun itu di kebunnya. Tak lama kemudian, tumbuhlah sebuah timun besar berwarna keemasan. Ketika dibelah, di dalamnya terdapat seorang bayi perempuan yang cantik dan sehat. Ia diberi nama Timun Mas.</p>
<p>Timun Mas tumbuh menjadi anak yang rajin, baik hati, dan pemberani. Ibunya sangat menyayanginya dan berusaha memberikan kehidupan yang bahagia. Namun, bayangan janji kepada raksasa selalu ada di hati sang ibu.</p>
<p>Setiap kali mengingat perjanjian itu, sang ibu mencari cara untuk melindungi anaknya. Ia tahu suatu hari raksasa akan datang menagih janji.</p>"""),
    ("Raksasa Menagih Janji", """<p>Ketika Timun Mas beranjak remaja, raksasa datang menagih janji. Sang ibu ketakutan, tetapi ia tidak ingin menyerahkan anaknya. Ia meminta waktu, lalu menyiapkan bekal ajaib untuk Timun Mas: biji mentimun, jarum, garam, dan terasi.</p>
<p>Sang ibu menyuruh Timun Mas berlari menyelamatkan diri. Dengan berat hati, Timun Mas berpamitan. Air mata mengalir, tetapi keberanian harus lebih kuat daripada takut.</p>
<p>Raksasa mengejar Timun Mas ke hutan. Kejar-kejaran ini menjadi bagian paling menegangkan dalam cerita, sekaligus menunjukkan kecerdikan Timun Mas dalam menghadapi bahaya.</p>"""),
    ("Empat Bekal Ajaib", """<p>Ketika raksasa hampir menangkapnya, Timun Mas melempar biji mentimun. Ajaib, biji itu tumbuh menjadi ladang mentimun lebat yang menghalangi raksasa. Namun raksasa berhasil melewatinya.</p>
<p>Timun Mas kemudian melempar jarum. Jarum berubah menjadi hutan bambu yang tajam dan rapat. Raksasa terluka, tetapi terus mengejar. Timun Mas melempar garam, yang berubah menjadi lautan luas. Raksasa berenang dengan susah payah dan tetap bertahan.</p>
<p>Bekal terakhir adalah terasi. Ketika dilempar, terasi berubah menjadi lautan lumpur panas yang mendidih. Raksasa terperangkap dan tidak dapat mengejar lagi. Timun Mas selamat.</p>"""),
    ("Keberanian dan Kasih Ibu", """<p>Timun Mas kembali ke rumah dan memeluk ibunya. Mereka bersyukur karena dapat berkumpul kembali. Cerita ini biasanya berakhir bahagia, menegaskan bahwa keberanian dan kecerdikan dapat mengalahkan ancaman besar.</p>
<p>Nilai penting dalam Timun Mas adalah kasih ibu yang tidak menyerah. Sang ibu tidak hanya pasrah pada janji, tetapi mencari cara melindungi anaknya. Timun Mas juga belajar bahwa dalam bahaya, ia harus tetap tenang dan menggunakan bekal yang dimiliki.</p>
<p>Sebagai cerita rakyat, Timun Mas mengajarkan anak-anak untuk berani, cerdas, dan percaya bahwa harapan dapat bertahan bahkan dalam keadaan sulit.</p>"""),
  ]
})

BOOKS.append({
  "id": 88, "name": "Bawang Merah dan Bawang Putih", "author": "Cerita Rakyat Melayu", "year": 1900, "isbn": None,
  "description": "Retelling edukatif cerita rakyat Melayu Bawang Merah dan Bawang Putih, tentang kebaikan hati, kesabaran, dan akibat dari iri hati.",
  "language": "id", "source": "Cerita rakyat Melayu / Nusantara / domain publik", "license": "Domain Publik / Kompilasi Edukatif Terbuka",
  "chapters": [
    ("Dua Saudara Tiri", """<p>Bawang Merah dan Bawang Putih adalah cerita rakyat yang dikenal di berbagai daerah Nusantara, terutama dalam tradisi Melayu dan Indonesia. Kisah ini bercerita tentang dua saudara tiri yang memiliki sifat sangat berbeda: Bawang Putih lembut dan rajin, sedangkan Bawang Merah pemalas dan iri.</p>
<p>Cerita rakyat seperti ini sering digunakan untuk mengajarkan nilai moral kepada anak-anak. Namun, ia juga dapat dibaca oleh orang dewasa sebagai cermin tentang sifat manusia: kebaikan, keserakahan, dan keadilan.</p>
<p>Retelling ini menyajikan versi yang ramah dan edukatif, dengan fokus pada pesan bahwa kebaikan hati memiliki nilai yang bertahan.</p>"""),
    ("Kehidupan di Rumah Tiri", """<p>Setelah ayah Bawang Putih meninggal, kehidupan berubah. Ibu tiri dan Bawang Merah memperlakukan Bawang Putih dengan tidak adil. Ia harus mengerjakan pekerjaan rumah sendirian: memasak, mencuci, membersihkan, dan mengambil air.</p>
<p>Meski diperlakukan keras, Bawang Putih tetap sabar dan tidak membalas dengan kebencian. Ia melakukan pekerjaannya dengan hati yang tulus. Kesabaran ini bukan tanda lemah, tetapi kekuatan untuk tetap baik dalam keadaan sulit.</p>
<p>Bawang Merah, sebaliknya, terbiasa dimanja. Ia sering memerintah dan jarang menghargai kerja keras orang lain. Perbedaan sikap ini menjadi inti cerita.</p>"""),
    ("Selendang yang Hanyut", """<p>Suatu hari, saat mencuci di sungai, selendang ibu tiri hanyut terbawa arus. Bawang Putih sangat takut pulang tanpa selendang itu. Ia mengikuti aliran sungai dan bertemu seorang nenek tua yang baik hati.</p>
<p>Nenek itu bersedia mengembalikan selendang dengan syarat Bawang Putih membantu membersihkan rumahnya. Bawang Putih bekerja dengan rajin dan sopan, tanpa mengeluh. Nenek itu terkesan dan memberinya hadiah: sebuah labu.</p>
<p>Ketika pulang, Bawang Putih dimarahi, tetapi saat labu dibelah, ternyata berisi emas dan perhiasan. Ibu tiri dan Bawang Merah terkejut, lalu merasa iri.</p>"""),
    ("Keserakahan Bawang Merah", """<p>Karena ingin hadiah yang sama, Bawang Merah sengaja menghanyutkan selendang dan menemui nenek tua itu. Namun, sikapnya berbeda. Ia bekerja dengan malas, kasar, dan tidak sabar. Ia hanya menginginkan hadiah besar tanpa mau bersikap baik.</p>
<p>Nenek tua memberi Bawang Merah sebuah labu besar, sesuai keinginannya. Bawang Merah pulang dengan gembira, membayangkan kekayaan. Tetapi ketika labu dibelah, isinya bukan emas, melainkan lumpur, ular, atau binatang yang menakutkan dalam berbagai versi cerita.</p>
<p>Bagian ini menunjukkan bahwa niat dan sikap penting. Hadiah yang sama dapat menghasilkan akibat berbeda karena cara seseorang memperlakukan orang lain.</p>"""),
    ("Kebaikan yang Meninggalkan Jejak", """<p>Cerita Bawang Merah dan Bawang Putih mengajarkan bahwa kebaikan, kesabaran, dan kerendahan hati memiliki nilai. Bawang Putih tidak baik karena ingin hadiah, tetapi karena memang hatinya baik. Itulah sebabnya kebaikan itu terasa tulus.</p>
<p>Sementara itu, iri hati dan keserakahan merugikan diri sendiri. Bawang Merah tidak gagal karena kurang pintar, tetapi karena sikapnya tidak mau menghargai orang lain.</p>
<p>Cerita rakyat ini tetap relevan karena mengajarkan etika sederhana yang abadi: perlakukan orang lain dengan baik, bahkan ketika tidak ada yang melihat.</p>"""),
  ]
})

BOOKS.append({
  "id": 89, "name": "Keong Mas", "author": "Cerita Rakyat Jawa Timur", "year": 1900, "isbn": None,
  "description": "Retelling edukatif legenda Keong Mas dari tradisi Jawa Timur, sebuah cerita tentang kesabaran, kebaikan, dan keadilan.",
  "language": "id", "source": "Cerita rakyat Jawa Timur / domain publik", "license": "Domain Publik / Kompilasi Edukatif Terbuka",
  "chapters": [
    ("Latar Legenda Keong Mas", """<p>Keong Mas adalah cerita rakyat yang populer di Jawa Timur dan sering dikaitkan dengan tradisi Panji. Seperti banyak cerita rakyat Nusantara, terdapat beberapa versi. Unsur yang umum adalah seorang putri yang disihir menjadi keong emas, lalu ditolong oleh orang yang berhati baik.</p>
<p>Cerita ini memadukan keajaiban, penderitaan, dan harapan. Ia mengajarkan bahwa kebaikan yang dilakukan dengan tulus dapat membawa perubahan, bahkan ketika keadaan tampak mustahil.</p>
<p>Retelling ini disusun secara hormat dan edukatif, agar pembaca dapat menikmati cerita sekaligus memahami nilai-nilai di dalamnya.</p>"""),
    ("Putri yang Disihir", """<p>Dalam salah satu versi, Candra Kirana adalah seorang putri yang baik hati. Karena iri hati dan sihir dari pihak yang ingin mencelakakannya, ia berubah menjadi keong emas dan hanyut di sungai. Kehidupan istana yang indah tiba-tiba berubah menjadi kesepian dan ketidakpastian.</p>
<p>Keong emas itu ditemukan oleh seorang nenek tua yang miskin tetapi berhati baik. Nenek itu membawa keong tersebut pulang dan merawatnya dengan penuh kasih, tanpa tahu bahwa keong itu sebenarnya seorang putri.</p>
<p>Kebaikan nenek menjadi awal perubahan nasib. Dalam banyak cerita rakyat, orang sederhana sering menjadi tempat keajaiban muncul.</p>"""),
    ("Keajaiban di Rumah Nenek", """<p>Setiap hari, nenek pulang dari mencari ikan atau bekerja dan mendapati rumahnya bersih, makanan telah tersedia, dan pekerjaan rumah selesai. Ia heran, tetapi bersyukur. Suatu hari, ia pura-pura pergi dan mengintip dari balik jendela.</p>
<p>Ia melihat keong emas berubah menjadi seorang perempuan cantik yang memasak dan membersihkan rumah. Nenek segera masuk dan memecahkan cangkang keong agar sihir tidak dapat mengembalikan putri ke bentuk keong.</p>
<p>Candra Kirana kemudian menceritakan siapa dirinya. Nenek menerima dengan hangat. Hubungan mereka menjadi gambaran kasih sayang yang melampaui status sosial.</p>"""),
    ("Perjuangan Kembali", """<p>Sementara itu, Raden Inu Kertapati, tunangan atau tokoh yang mencari Candra Kirana dalam versi Panji, terus berusaha menemukannya. Perjalanan ini penuh rintangan, penyamaran, dan ujian kesetiaan.</p>
<p>Cerita ini menunjukkan bahwa kebaikan sering harus bertahan menghadapi waktu. Candra Kirana tidak langsung bebas dari penderitaan, tetapi ia tetap menjaga harapan. Nenek tua tetap menolong meski tidak mendapat keuntungan apa pun.</p>
<p>Pada akhirnya, kebenaran terungkap. Sihir kalah oleh kesabaran, keberanian, dan kebaikan.</p>"""),
    ("Pesan Moral", """<p>Keong Mas mengajarkan beberapa nilai: jangan iri terhadap orang lain, tolonglah sesama tanpa pamrih, dan jangan kehilangan harapan dalam kesulitan. Nenek tua dalam cerita ini adalah pahlawan yang sering terlupakan—ia menunjukkan bahwa kebaikan sederhana dapat menyelamatkan hidup.</p>
<p>Cerita ini juga mengingatkan bahwa penampilan luar bisa menipu. Seekor keong yang tampak biasa ternyata menyimpan kisah besar. Dalam kehidupan, kita perlu memperlakukan makhluk dan orang lain dengan hormat.</p>
<p>Sebagai warisan budaya, Keong Mas terus diceritakan karena keindahan dan pesan moralnya tetap relevan bagi anak-anak maupun orang dewasa.</p>"""),
  ]
})

BOOKS.append({
  "id": 90, "name": "Petualangan di Hutan Bakau", "author": "Tim Pustaka Namlah", "year": 2026, "isbn": None,
  "description": "Cerita edukatif asli untuk anak-anak tentang petualangan di hutan bakau, persahabatan, kerja tim, dan kepedulian terhadap lingkungan pesisir.",
  "language": "id", "source": "Karya asli edukatif oleh Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original work)",
  "chapters": [
    ("Rencana ke Pesisir", """<p>Alya, Bima, dan Sinta adalah tiga sahabat di kelas lima. Sekolah mereka mengadakan kunjungan belajar ke kawasan hutan bakau di dekat pesisir. Alya suka mencatat, Bima senang bertualang, dan Sinta pandai memperhatikan hal-hal kecil yang sering terlewat.</p>
<p>Sebelum berangkat, Bu Rani, guru mereka, menjelaskan bahwa hutan bakau bukan sekadar hutan di tepi laut. Akar-akarnya menahan abrasi, menjadi rumah bagi kepiting, ikan kecil, dan burung, serta melindungi pantai dari gelombang besar.</p>
<p>Ketiga sahabat itu berjanji untuk menjaga sikap: tidak membuang sampah, tidak merusak tanaman, dan selalu mendengarkan pemandu. Mereka tidak tahu bahwa kunjungan itu akan menjadi petualangan yang tak terlupakan.</p>"""),
    ("Jejak di Atas Jembatan Kayu", """<p>Sesampainya di hutan bakau, mereka berjalan di atas jembatan kayu yang membelah pepohonan. Di bawahnya, akar-akar bakau menjulur seperti jari-jari raksasa. Air payau berkilau, dan kepiting kecil berlari cepat di antara lumpur.</p>
<p>Sinta melihat seekor burung kecil dengan paruh panjang. Pemandu menjelaskan bahwa burung itu mencari makan di lumpur. Bima ingin memotret lebih dekat, tetapi Alya mengingatkan agar tidak meninggalkan jalur.</p>
<p>Di tengah perjalanan, mereka melihat kantong plastik tersangkut di akar bakau. "Kalau dibiarkan, ini bisa berbahaya bagi hewan," kata Sinta. Dengan hati-hati, pemandu membantu mengambil sampah itu. Anak-anak belajar bahwa menjaga alam bisa dimulai dari tindakan kecil.</p>"""),
    ("Misteri Bunyi di Bakau", """<p>Saat kelompok berhenti untuk minum, Alya mendengar bunyi aneh, seperti ketukan pelan dari arah rumpun bakau yang lebih rapat. Bima penasaran, tetapi Bu Rani mengingatkan agar tidak sembarangan masuk.</p>
<p>Pemandu memeriksa dari jarak aman. Ternyata bunyi itu berasal dari sepotong kayu yang terbentur akar karena arus air. Namun di dekat kayu itu, mereka melihat seekor kepiting terjebak dalam jaring nilon bekas.</p>
<p>Anak-anak merasa sedih. Pemandu menggunakan alat dan sarung tangan untuk membebaskan kepiting itu dengan hati-hati. Setelah lepas, kepiting itu bergerak cepat kembali ke lumpur. Ketiga sahabat merasa lega.</p>"""),
    ("Kerja Tim Menjaga Pesisir", """<p>Setelah kejadian itu, Alya mengusulkan membuat poster sederhana tentang bahaya sampah plastik di hutan bakau. Bima menawarkan membuat gambar, dan Sinta menuliskan pesan singkat yang mudah dipahami.</p>
<p>Sepulang sekolah, mereka bekerja sama. Posternya berisi gambar bakau, hewan pesisir, dan kalimat: "Jaga Bakau, Jaga Rumah Kita." Mereka juga menambahkan tiga aturan: bawa pulang sampah, jangan merusak akar, dan amati dengan hormat.</p>
<p>Bu Rani sangat bangga. Poster itu ditempel di mading sekolah. Beberapa siswa lain ikut tertarik membuat kampanye serupa. Petualangan kecil di bakau berubah menjadi aksi nyata.</p>"""),
    ("Pelajaran dari Hutan Bakau", """<p>Beberapa minggu kemudian, kelas mereka kembali ke pesisir untuk kegiatan bersih-bersih bersama komunitas lokal. Alya, Bima, dan Sinta melihat bahwa sebagian area lebih bersih. Mereka tahu perubahan besar butuh waktu, tetapi langkah kecil tetap berarti.</p>
<p>Di perjalanan pulang, Bima berkata, "Aku pikir petualangan itu harus jauh dan berbahaya. Ternyata petualangan juga bisa tentang menjaga tempat tinggal makhluk lain."</p>
<p>Sinta menambahkan, "Dan kita tidak harus sendiri. Kalau bekerja sama, kita bisa melakukan lebih banyak." Alya mencatat kalimat itu di buku jurnalnya. Hutan bakau telah memberi mereka pelajaran: alam melindungi manusia, dan manusia juga harus melindungi alam.</p>"""),
  ]
})

BOOKS.append({
  "id": 91, "name": "Notes on Nursing (Selections)", "author": "Florence Nightingale", "year": 1859, "isbn": None,
  "description": "Selected public-domain passages from Florence Nightingale's Notes on Nursing, presented for educational reading on hygiene, observation, and compassionate care.",
  "language": "en", "source": "Project Gutenberg - Notes on Nursing by Florence Nightingale", "license": "Public Domain",
  "chapters": [
    ("Florence Nightingale and Nursing", """<p>Florence Nightingale (1820–1910) was a pioneering nurse, reformer, and writer. Her 1859 book <em>Notes on Nursing: What It Is, and What It Is Not</em> transformed public understanding of care. Nightingale argued that nursing is not merely giving medicine; it is managing the environment so that nature can support recovery.</p>
<p>This selection presents public-domain passages for educational use. Some language reflects the nineteenth century, but the core principles—clean air, cleanliness, observation, and compassion—remain influential.</p>"""),
    ("Ventilation and Warming", """<p>Nightingale placed great importance on fresh air. She wrote: <blockquote>"The very first canon of nursing, the first and the last thing upon which a nurse's attention must be fixed, is this: TO KEEP THE AIR HE BREATHES AS PURE AS THE EXTERNAL AIR, WITHOUT CHILLING HIM."</blockquote></p>
<p>For Nightingale, stale air was not a minor inconvenience. She believed that poor ventilation harmed recovery and health. Her emphasis on air, light, and warmth helped shape modern ideas about healthy environments.</p>
<p>She also warned against extremes. Fresh air should not mean cold drafts that weaken the patient. Good nursing requires balance, attention, and common sense.</p>"""),
    ("Cleanliness and Health of Houses", """<p>Nightingale connected nursing to ordinary domestic life. Cleanliness, drainage, water, and light were not separate from care; they were part of it. She observed that disease often spread where hygiene was neglected.</p>
<p>In <em>Notes on Nursing</em>, she urged careful attention to bedding, rooms, and personal cleanliness. A nurse should notice what others overlook: dampness, dust, odors, and stagnant water. These details affect health.</p>
<p>Her approach was practical. She did not rely on mystery, but on observation and disciplined habits. This made her work valuable not only for hospitals but also for homes.</p>"""),
    ("Observation of the Sick", """<p>Nightingale insisted that nurses must observe carefully. She wrote that the most important practical lesson is to learn what to observe and how to observe. Symptoms, appetite, sleep, breathing, and mood all matter.</p>
<p>She criticized careless reporting. A vague statement that a patient "had a good night" was not enough. What counted as good? How many hours of sleep? Was the patient restless? Accurate observation supports better care.</p>
<p>This emphasis on attentive, honest observation remains central to nursing and caregiving. It respects the patient as a person, not just a case.</p>"""),
    ("Care, Dignity, and Common Sense", """<p>Nightingale's writing combines technical insight with moral seriousness. She believed care should be thoughtful, calm, and respectful. Noise, hurry, and careless conversation could harm a patient's rest and confidence.</p>
<p>She also valued common sense. Rules were useful, but a nurse had to think, adapt, and notice the particular needs of each patient. Care is both knowledge and character.</p>
<p><em>Notes on Nursing</em> remains a landmark text because it broadened the meaning of nursing. It taught that health depends on environment, habits, attention, and humane care—lessons still relevant today.</p>"""),
  ]
})

BOOKS.append({
  "id": 92, "name": "Dasar Gizi Seimbang untuk Kehidupan Sehari-hari", "author": "Tim Edukasi Pustaka Namlah", "year": 2026, "isbn": None,
  "description": "Panduan edukatif lengkap tentang gizi seimbang: kelompok zat gizi, porsi makan, kebiasaan sehat, membaca label pangan, dan mitos gizi umum.",
  "language": "id", "source": "Kompilasi edukatif asli oleh Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Mengenal Gizi Seimbang", """<p>Gizi seimbang adalah susunan makanan sehari-hari yang mengandung zat gizi dalam jenis dan jumlah sesuai kebutuhan tubuh. Tubuh membutuhkan energi untuk bergerak, berpikir, dan menjaga fungsi organ. Kebutuhan setiap orang berbeda, tergantung usia, jenis kelamin, aktivitas, dan kondisi kesehatan.</p>
<p>Prinsip gizi seimbang bukan berarti makan mahal atau mengikuti tren tertentu. Makanan lokal yang beragam dapat memenuhi kebutuhan gizi. Nasi, jagung, singkong, ikan, tempe, telur, sayur, dan buah-buahan adalah contoh pangan yang mudah ditemukan.</p>
<p>Buku ini bersifat edukatif umum. Untuk kondisi kesehatan khusus, konsultasikan dengan tenaga kesehatan atau ahli gizi.</p>"""),
    ("Zat Gizi Utama", """<p>Karbohidrat adalah sumber energi utama. Sumbernya meliputi nasi, roti, kentang, jagung, dan umbi-umbian. Pilih sumber karbohidrat yang lebih utuh bila memungkinkan, seperti nasi merah atau jagung, karena mengandung serat.</p>
<p>Protein membantu pertumbuhan dan perbaikan jaringan. Sumber protein hewani meliputi ikan, telur, ayam, dan susu; sumber nabati meliputi tempe, tahu, kacang-kacangan, dan biji-bijian. Lemak juga diperlukan, tetapi pilih lemak sehat dan batasi lemak jenuh serta lemak trans.</p>
<p>Vitamin dan mineral dibutuhkan dalam jumlah kecil tetapi penting untuk fungsi tubuh. Sayur dan buah berwarna-warni membantu memenuhi kebutuhan ini. Air juga termasuk komponen penting: tubuh membutuhkan cairan cukup setiap hari.</p>"""),
    ("Porsi, Pola Makan, dan Kebiasaan", """<p>Porsi makan yang tepat membantu menjaga energi dan berat badan sehat. Satu cara sederhana adalah mengisi piring dengan kombinasi makanan pokok, lauk sumber protein, sayur, dan buah. Sayur dan buah sebaiknya mendapat porsi yang cukup besar.</p>
<p>Kebiasaan makan teratur membantu tubuh mengenali ritme lapar dan kenyang. Sarapan dapat memberikan energi awal hari, tetapi yang terpenting adalah pola makan keseluruhan yang seimbang. Hindari melewatkan makan lalu makan berlebihan.</p>
<p>Makan dengan sadar juga penting. Kurangi gangguan saat makan, kunyah perlahan, dan perhatikan rasa kenyang. Kebiasaan ini membantu mencegah makan berlebihan.</p>"""),
    ("Label Pangan dan Pilihan Sehat", """<p>Membaca label pangan membantu kita membuat keputusan lebih baik. Perhatikan ukuran sajian, jumlah kalori, gula, garam, dan lemak. Produk yang tampak kecil bisa mengandung lebih dari satu sajian.</p>
<p>Batasi gula tambahan, garam berlebih, dan makanan tinggi lemak jenuh. Minuman manis, camilan kemasan, dan makanan cepat saji dapat dinikmati sesekali, tetapi tidak sebaiknya menjadi kebiasaan utama.</p>
<p>Pilih makanan segar bila memungkinkan. Memasak di rumah memberi kendali atas bahan dan cara pengolahan. Metode seperti merebus, mengukus, memanggang, atau menumis dengan sedikit minyak dapat menjadi pilihan lebih sehat.</p>"""),
    ("Mitos Gizi dan Langkah Nyata", """<p>Banyak mitos gizi beredar. Contohnya, "karbohidrat selalu buruk" atau "makanan sehat pasti mahal". Faktanya, karbohidrat adalah sumber energi penting, dan banyak makanan sehat lokal terjangkau. Yang perlu diperhatikan adalah jenis, jumlah, dan keseimbangan.</p>
<p>Mitos lain adalah bahwa suplemen dapat menggantikan pola makan. Suplemen mungkin diperlukan dalam kondisi tertentu, tetapi makanan utuh biasanya memberikan kombinasi zat gizi dan serat yang lebih lengkap. Gunakan suplemen sesuai anjuran tenaga kesehatan.</p>
<p>Langkah nyata untuk memulai: tambah satu porsi sayur hari ini, minum air lebih cukup, kurangi minuman manis, dan perhatikan porsi. Perubahan kecil yang konsisten lebih efektif daripada diet ketat yang sulit dipertahankan.</p>"""),
  ]
})

BOOKS.append({
  "id": 93, "name": "Pertolongan Pertama Dasar untuk Situasi Sehari-hari", "author": "Tim Edukasi Pustaka Namlah", "year": 2026, "isbn": None,
  "description": "Panduan edukatif pertolongan pertama dasar untuk situasi umum: luka, tersedak, pingsan, luka bakar ringan, dan kapan harus mencari bantuan medis.",
  "language": "id", "source": "Kompilasi edukatif asli oleh Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Prinsip Pertolongan Pertama", """<p>Pertolongan pertama adalah bantuan awal yang diberikan kepada orang yang sakit atau cedera sebelum mendapat bantuan medis profesional. Tujuannya adalah menjaga keselamatan, mencegah kondisi memburuk, dan memberikan kenyamanan.</p>
<p>Prinsip utama: pastikan tempat aman, periksa kondisi korban, minta bantuan, dan lakukan tindakan sesuai kemampuan. Jangan melakukan tindakan yang tidak Anda kuasai. Pertolongan pertama bukan pengganti dokter atau layanan darurat.</p>
<p>Selalu utamakan keselamatan diri sendiri. Penolong yang ikut cedera tidak dapat membantu. Jika situasi berbahaya, menjauh dan hubungi layanan darurat.</p>"""),
    ("Luka, Lecet, dan Perdarahan Ringan", """<p>Untuk luka ringan, cuci tangan sebelum membantu bila memungkinkan. Hentikan perdarahan dengan menekan area luka menggunakan kain bersih atau kasa. Setelah perdarahan berhenti, bersihkan area sekitar luka dengan air bersih.</p>
<p>Hindari menggunakan bahan yang tidak bersih pada luka terbuka. Tutup luka dengan perban bersih. Ganti perban jika basah atau kotor. Perhatikan tanda infeksi seperti kemerahan meluas, bengkak, nyeri meningkat, atau nanah.</p>
<p>Untuk perdarahan hebat, tekan terus area luka, minta bantuan darurat segera, dan jangan mencabut benda yang menancap dalam. Penanganan profesional sangat penting dalam kasus berat.</p>"""),
    ("Luka Bakar Ringan dan Keseleo", """<p>Luka bakar ringan akibat panas biasanya ditangani dengan mendinginkan area terkena menggunakan air mengalir bersuhu biasa selama beberapa menit. Jangan gunakan es langsung, mentega, pasta gigi, atau bahan rumahan lain pada luka bakar karena dapat memperburuk cedera.</p>
<p>Lepaskan perhiasan atau pakaian longgar di sekitar area luka bakar sebelum bengkak, selama tidak menempel pada kulit. Tutup longgar dengan kain bersih. Jika luka bakar luas, dalam, atau mengenai wajah/sendi, segera cari bantuan medis.</p>
<p>Untuk keseleo, prinsip umum adalah istirahatkan, dinginkan area dengan kompres dingin terbungkus kain, dan hindari memaksa gerak. Jika nyeri hebat, bentuk sendi berubah, atau tidak bisa menopang beban, periksakan ke tenaga kesehatan.</p>"""),
    ("Tersedak, Pingsan, dan Keadaan Darurat Umum", """<p>Tersedak terjadi ketika jalan napas tersumbat. Jika orang masih bisa batuk kuat, dorong ia untuk terus batuk. Jika tidak bisa bernapas, berbicara, atau batuk, minta bantuan darurat dan lakukan manuver sesuai pelatihan yang Anda miliki. Untuk bayi, anak, orang hamil, atau kondisi khusus, tekniknya berbeda; pelatihan resmi sangat disarankan.</p>
<p>Seseorang yang pingsan biasanya membaik setelah dibaringkan dan mendapat udara segar. Longgarkan pakaian ketat dan pastikan ia bernapas. Jika tidak sadar lama, tidak bernapas normal, atau mengalami cedera, hubungi layanan darurat.</p>
<p>Dalam keadaan darurat, tetap tenang membantu Anda berpikir jernih. Catat waktu kejadian, gejala, dan tindakan yang sudah dilakukan untuk disampaikan kepada petugas medis.</p>"""),
    ("Kapan Mencari Bantuan Medis", """<p>Tidak semua kondisi dapat ditangani di rumah. Segera cari bantuan medis jika ada nyeri dada berat, kesulitan bernapas, perdarahan yang tidak berhenti, perubahan kesadaran, tanda stroke, reaksi alergi berat, luka bakar luas, atau cedera kepala serius.</p>
<p>Siapkan informasi penting: lokasi, kondisi korban, usia jika diketahui, dan kronologi singkat. Jika ada alergi obat atau kondisi medis tertentu, sampaikan kepada petugas.</p>
<p>Pelatihan pertolongan pertama dari lembaga resmi sangat dianjurkan. Buku ini memberi dasar edukatif, tetapi keterampilan praktis terbaik diperoleh melalui latihan di bawah instruktur yang kompeten.</p>"""),
  ]
})

BOOKS.append({
  "id": 94, "name": "Kesehatan Mental Sehari-hari: Panduan Edukatif", "author": "Tim Edukasi Pustaka Namlah", "year": 2026, "isbn": None,
  "description": "Panduan edukatif tentang kesehatan mental sehari-hari: mengenali stres, emosi, dukungan sosial, kebiasaan sehat, dan kapan mencari bantuan profesional.",
  "language": "id", "source": "Kompilasi edukatif asli oleh Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Memahami Kesehatan Mental", """<p>Kesehatan mental adalah bagian penting dari kesehatan secara keseluruhan. Ia mencakup cara kita berpikir, merasa, mengelola stres, berhubungan dengan orang lain, dan membuat keputusan. Sehat secara mental bukan berarti selalu bahagia, tetapi mampu menghadapi tantangan hidup dengan cara yang adaptif.</p>
<p>Setiap orang dapat mengalami stres, sedih, cemas, atau lelah secara emosional. Perasaan-perasaan ini manusiawi. Yang perlu diperhatikan adalah intensitas, lamanya, dan dampaknya terhadap kehidupan sehari-hari.</p>
<p>Buku ini bersifat edukatif dan tidak menggantikan diagnosis atau terapi profesional. Jika Anda atau orang terdekat mengalami kesulitan berat, carilah bantuan tenaga kesehatan mental.</p>"""),
    ("Stres dan Emosi", """<p>Stres adalah respons tubuh terhadap tuntutan atau tekanan. Stres ringan dapat memotivasi, tetapi stres berlebihan dan berkepanjangan dapat memengaruhi tidur, konsentrasi, nafsu makan, dan suasana hati. Mengenali pemicu stres adalah langkah awal untuk mengelolanya.</p>
<p>Emosi bukan musuh. Marah, takut, sedih, dan kecewa memberi informasi tentang kebutuhan kita. Yang penting adalah cara mengekspresikannya. Menekan emosi terus-menerus dapat melelahkan, tetapi meluapkannya secara merusak juga bermasalah.</p>
<p>Latihan sederhana seperti bernapas perlahan, menulis jurnal, berjalan sebentar, atau berbicara dengan orang terpercaya dapat membantu mengatur emosi. Tidak ada satu cara yang cocok untuk semua orang.</p>"""),
    ("Kebiasaan yang Mendukung Kesehatan Mental", """<p>Kebiasaan harian memengaruhi kesehatan mental. Tidur cukup, makan teratur, bergerak aktif, dan membatasi paparan berita negatif berlebihan dapat membantu menjaga keseimbangan. Tubuh dan pikiran saling terhubung.</p>
<p>Rutinitas sederhana memberi rasa kendali. Menyusun daftar tugas yang realistis, memecah pekerjaan besar menjadi langkah kecil, dan memberi jeda istirahat dapat mengurangi rasa kewalahan.</p>
<p>Aktivitas yang bermakna juga penting: hobi, ibadah atau refleksi sesuai keyakinan, waktu di alam, atau membantu orang lain. Makna memberi daya tahan saat hidup terasa berat.</p>"""),
    ("Dukungan Sosial dan Komunikasi", """<p>Manusia membutuhkan hubungan yang suportif. Berbicara dengan teman, keluarga, guru, atau komunitas dapat meringankan beban. Dukungan sosial bukan berarti orang lain harus menyelesaikan semua masalah kita, tetapi kehadiran mereka membuat kita tidak sendirian.</p>
<p>Komunikasi yang sehat mencakup jujur tentang perasaan, mendengarkan dengan empati, dan menghormati batas. Kalimat seperti "Aku sedang merasa kewalahan" dapat membuka percakapan yang membantu.</p>
<p>Jika seseorang bercerita tentang kesulitannya, dengarkan tanpa buru-buru menghakimi. Kadang yang dibutuhkan bukan nasihat cepat, tetapi perhatian yang tulus.</p>"""),
    ("Kapan Mencari Bantuan Profesional", """<p>Mencari bantuan profesional adalah langkah berani, bukan tanda lemah. Pertimbangkan bantuan jika kesedihan, cemas, atau stres berlangsung lama, mengganggu tidur, pekerjaan, sekolah, hubungan, atau menimbulkan pikiran untuk menyakiti diri sendiri.</p>
<p>Psikolog, psikiater, konselor, atau tenaga kesehatan lain dapat membantu dengan pendekatan yang sesuai. Dukungan profesional dapat melengkapi dukungan keluarga dan teman.</p>
<p>Jagalah harapan. Kesehatan mental bisa diperkuat dengan dukungan, kebiasaan baik, dan penanganan yang tepat. Merawat pikiran sama pentingnya dengan merawat tubuh.</p>"""),
  ]
})

BOOKS.append({
  "id": 95, "name": "Aktivitas Fisik dan Kebugaran untuk Semua Usia", "author": "Tim Edukasi Pustaka Namlah", "year": 2026, "isbn": None,
  "description": "Panduan edukatif tentang aktivitas fisik, kebugaran, pemanasan, pendinginan, dan cara bergerak aktif secara aman untuk berbagai usia.",
  "language": "id", "source": "Kompilasi edukatif asli oleh Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Mengapa Bergerak Itu Penting", """<p>Aktivitas fisik membantu menjaga kesehatan jantung, otot, tulang, berat badan, dan suasana hati. Bergerak teratur juga dapat meningkatkan energi, kualitas tidur, dan kemampuan berkonsentrasi. Manfaatnya tidak hanya untuk atlet, tetapi untuk semua orang.</p>
<p>Tubuh manusia dirancang untuk bergerak. Gaya hidup modern sering membuat kita duduk terlalu lama di depan layar. Mengurangi waktu duduk dan menambah gerakan sederhana sudah memberi manfaat.</p>
<p>Mulailah dari kemampuan Anda sendiri. Aktivitas fisik yang baik adalah yang aman, konsisten, dan dapat dipertahankan.</p>"""),
    ("Jenis Aktivitas Fisik", """<p>Aktivitas aerobik seperti berjalan cepat, bersepeda, berenang, atau menari membantu kesehatan jantung dan paru-paru. Latihan kekuatan seperti mengangkat beban ringan, latihan dinding, atau menggunakan berat badan membantu otot dan tulang.</p>
<p>Latihan kelenturan dan keseimbangan juga penting, terutama untuk lansia. Peregangan, yoga ringan, atau latihan keseimbangan sederhana dapat membantu mencegah jatuh dan menjaga mobilitas.</p>
<p>Kombinasi berbagai jenis aktivitas memberikan manfaat lebih lengkap. Pilih aktivitas yang Anda nikmati agar lebih mudah dijalankan.</p>"""),
    ("Pemanasan, Inti, dan Pendinginan", """<p>Pemanasan menyiapkan tubuh untuk bergerak. Lakukan 5–10 menit gerakan ringan seperti jalan di tempat, mengayun lengan, atau peregangan dinamis. Pemanasan membantu meningkatkan aliran darah dan mengurangi risiko cedera.</p>
<p>Bagian inti adalah aktivitas utama sesuai tujuan Anda. Jaga intensitas yang sesuai: Anda masih bisa berbicara, tetapi terasa lebih aktif dari biasa. Tingkatkan intensitas secara bertahap, bukan mendadak.</p>
<p>Pendinginan membantu tubuh kembali ke kondisi normal. Turunkan intensitas perlahan, lalu lakukan peregangan ringan. Pendinginan juga memberi waktu untuk merasakan bagaimana tubuh merespons latihan.</p>"""),
    ("Aktivitas Aman untuk Berbagai Usia", """<p>Anak-anak perlu bergerak aktif melalui bermain, berlari, melompat, dan olahraga yang menyenangkan. Remaja dapat mengombinasikan olahraga, latihan kekuatan ringan, dan aktivitas sosial. Orang dewasa dapat menyisipkan aktivitas fisik di rutinitas harian, seperti naik tangga atau berjalan kaki.</p>
<p>Lansia perlu aktivitas yang aman dan sesuai kondisi. Jalan kaki, latihan keseimbangan, dan penguatan otot ringan sangat bermanfaat. Konsultasikan dengan tenaga kesehatan jika ada kondisi medis tertentu.</p>
<p>Dengarkan tubuh. Nyeri tajam, pusing hebat, atau sesak napas tidak biasa adalah tanda untuk berhenti dan mencari bantuan. Bergerak aktif harus menyehatkan, bukan memaksakan diri secara berbahaya.</p>"""),
    ("Membangun Kebiasaan Aktif", """<p>Konsistensi lebih penting daripada intensitas sesaat. Mulailah dengan target kecil, misalnya 10–15 menit berjalan setiap hari, lalu tingkatkan bertahap. Jadwalkan aktivitas seperti janji penting.</p>
<p>Gunakan dukungan lingkungan: ajak teman, pilih aktivitas yang menyenangkan, atau catat kemajuan. Hambatan seperti cuaca atau kesibukan dapat diatasi dengan alternatif, misalnya latihan di rumah.</p>
<p>Kebugaran adalah perjalanan jangka panjang. Setiap langkah, peregangan, atau pilihan untuk bergerak lebih banyak adalah investasi bagi kesehatan masa depan.</p>"""),
  ]
})

BOOKS.append({
  "id": 96, "name": "Kebersihan Pribadi dan Lingkungan", "author": "Tim Edukasi Pustaka Namlah", "year": 2026, "isbn": None,
  "description": "Panduan edukatif tentang kebersihan pribadi, kebersihan rumah, pengelolaan sampah, dan perilaku hidup bersih untuk mencegah penyakit.",
  "language": "id", "source": "Kompilasi edukatif asli oleh Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Mengapa Kebersihan Penting", """<p>Kebersihan adalah upaya menjaga diri, lingkungan, dan barang-barang sekitar agar bebas dari kotoran dan sumber penyakit. Kebiasaan bersih tidak hanya membuat nyaman, tetapi juga melindungi kesehatan individu dan masyarakat.</p>
<p>Banyak penyakit menular dapat dicegah dengan perilaku sederhana: mencuci tangan, menjaga kebersihan makanan, mengelola sampah, dan menjaga sanitasi. Pencegahan sering lebih mudah dan murah daripada pengobatan.</p>
<p>Kebersihan juga mencerminkan kepedulian. Lingkungan yang bersih membuat ruang bersama lebih aman dan menyenangkan bagi semua.</p>"""),
    ("Kebersihan Pribadi", """<p>Kebersihan pribadi meliputi mandi teratur, mencuci tangan dengan sabun, menjaga kebersihan gigi dan mulut, memotong kuku, serta memakai pakaian bersih. Mencuci tangan sangat penting, terutama sebelum makan, setelah dari toilet, setelah menyentuh sampah, dan setelah batuk atau bersin.</p>
<p>Kebersihan gigi dilakukan dengan menyikat gigi setidaknya dua kali sehari dan membersihkan sela gigi bila memungkinkan. Kesehatan mulut memengaruhi kenyamanan makan dan kesehatan umum.</p>
<p>Barang pribadi seperti handuk, sikat gigi, dan alat makan sebaiknya tidak dipakai bergantian tanpa dibersihkan. Kebiasaan kecil ini mengurangi risiko penularan penyakit.</p>"""),
    ("Kebersihan Rumah dan Lingkungan", """<p>Rumah yang bersih tidak harus mewah. Yang penting adalah udara mengalir, cahaya cukup, lantai disapu, dan permukaan yang sering disentuh dibersihkan. Dapur dan kamar mandi perlu perhatian khusus karena mudah menjadi tempat kuman berkembang.</p>
<p>Kelola sampah dengan benar. Pisahkan sampah organik dan anorganik bila memungkinkan. Tutup tempat sampah, buang sampah secara teratur, dan jangan membuang sampah ke selokan atau sungai.</p>
<p>Lingkungan sekitar juga perlu dijaga. Genangan air dapat menjadi tempat nyamuk berkembang biak. Kerja bakti dan kebiasaan gotong royong memperkuat kebersihan lingkungan.</p>"""),
    ("Kebersihan Makanan dan Air", """<p>Makanan aman dimulai dari bahan yang bersih, penyimpanan yang benar, dan pengolahan yang higienis. Cuci tangan sebelum memasak, cuci bahan makanan, pisahkan bahan mentah dan matang, serta masak hingga matang.</p>
<p>Air untuk minum dan memasak harus aman. Simpan air dalam wadah bersih dan tertutup. Jika kualitas air diragukan, gunakan metode pengolahan yang sesuai seperti merebus atau penyaringan yang tepat.</p>
<p>Perhatikan juga kebersihan alat makan. Piring, gelas, dan sendok yang dicuci bersih mencegah kontaminasi silang.</p>"""),
    ("Membangun Budaya Hidup Bersih", """<p>Kebiasaan bersih dibentuk sejak kecil, tetapi tidak pernah terlambat untuk memulai. Contoh dari orang tua, guru, dan pemimpin komunitas sangat berpengaruh. Anak-anak lebih mudah meniru daripada hanya mendengar nasihat.</p>
<p>Buat kebiasaan bersih menjadi mudah: sediakan sabun, tempat sampah, air bersih, dan alat kebersihan. Ketika fasilitas tersedia, perilaku baik lebih mungkin terjadi.</p>
<p>Kebersihan adalah tanggung jawab bersama. Dengan menjaga diri dan lingkungan, kita melindungi kesehatan bersama dan menciptakan tempat hidup yang lebih layak.</p>"""),
  ]
})

BOOKS.append({
  "id": 97, "name": "Dasar Kesehatan Masyarakat", "author": "Tim Edukasi Pustaka Namlah", "year": 2026, "isbn": None,
  "description": "Pengantar edukatif kesehatan masyarakat: pencegahan penyakit, sanitasi, imunisasi, promosi kesehatan, dan peran komunitas.",
  "language": "id", "source": "Kompilasi edukatif asli oleh Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Apa Itu Kesehatan Masyarakat", """<p>Kesehatan masyarakat berfokus pada kesehatan kelompok atau populasi, bukan hanya individu. Tujuannya adalah mencegah penyakit, memperpanjang hidup sehat, dan meningkatkan kualitas hidup melalui upaya bersama.</p>
<p>Pendekatan ini mencakup air bersih, sanitasi, vaksinasi, pendidikan kesehatan, gizi, pengendalian penyakit menular, dan kebijakan yang mendukung lingkungan sehat. Banyak keberhasilan kesehatan terbesar berasal dari pencegahan, bukan hanya pengobatan.</p>
<p>Kesehatan masyarakat membutuhkan kerja sama: pemerintah, tenaga kesehatan, sekolah, keluarga, dan komunitas.</p>"""),
    ("Pencegahan dan Promosi Kesehatan", """<p>Pencegahan dapat dilakukan pada berbagai tingkat. Pencegahan primer mencegah penyakit sebelum terjadi, misalnya imunisasi, cuci tangan, dan pola makan sehat. Pencegahan sekunder mendeteksi masalah lebih awal, seperti pemeriksaan kesehatan rutin. Pencegahan tersier mengurangi dampak penyakit yang sudah ada.</p>
<p>Promosi kesehatan adalah upaya membantu orang memiliki pengetahuan, sikap, dan lingkungan yang mendukung perilaku sehat. Informasi saja tidak cukup; fasilitas dan norma sosial juga penting.</p>
<p>Pesan kesehatan harus jelas, jujur, dan mudah dipahami. Komunikasi yang baik meningkatkan kepercayaan masyarakat.</p>"""),
    ("Sanitasi, Air, dan Lingkungan", """<p>Air bersih dan sanitasi layak adalah fondasi kesehatan masyarakat. Air yang tercemar dan pembuangan limbah yang buruk dapat menyebarkan penyakit diare, tifus, dan infeksi lainnya.</p>
<p>Pengelolaan sampah, drainase, dan ventilasi rumah juga berpengaruh. Lingkungan yang sehat mengurangi risiko penyakit dan meningkatkan kenyamanan hidup.</p>
<p>Peran komunitas sangat penting. Gotong royong membersihkan lingkungan, menjaga sumber air, dan melaporkan masalah sanitasi adalah bentuk partisipasi kesehatan masyarakat.</p>"""),
    ("Data, Edukasi, dan Kepercayaan", """<p>Kesehatan masyarakat bergantung pada data: jumlah kasus penyakit, cakupan imunisasi, kondisi gizi, dan akses layanan. Data membantu pengambil keputusan memahami masalah dan merencanakan tindakan.</p>
<p>Edukasi kesehatan harus membangun kepercayaan. Masyarakat perlu informasi yang akurat dan dapat dipahami. Menghormati budaya lokal dan mendengarkan kekhawatiran warga membuat program kesehatan lebih efektif.</p>
<p>Informasi yang salah dapat membahayakan. Karena itu, literasi kesehatan dan sumber informasi terpercaya sangat penting.</p>"""),
    ("Peran Kita dalam Masyarakat Sehat", """<p>Setiap orang dapat berkontribusi pada kesehatan masyarakat. Tindakan sederhana seperti menjaga kebersihan, mengikuti imunisasi sesuai anjuran, tidak menyebarkan hoaks kesehatan, dan mendukung tetangga yang sakit memiliki dampak nyata.</p>
<p>Sekolah dapat menjadi pusat edukasi kesehatan. Tempat kerja dapat mendukung lingkungan sehat. Keluarga dapat membiasakan pola hidup bersih dan makan bergizi.</p>
<p>Kesehatan masyarakat adalah investasi bersama. Ketika lingkungan sehat dan informasi benar tersedia, semua orang memiliki kesempatan lebih baik untuk hidup sehat.</p>"""),
  ]
})

BOOKS.append({
  "id": 98, "name": "Sleep, Rest, and Daily Recovery", "author": "Pustaka Namlah Educational Team", "year": 2026, "isbn": None,
  "description": "An educational guide to healthy sleep, rest, daily recovery habits, and routines that support well-being for students and families.",
  "language": "en", "source": "Original educational compilation by Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Why Sleep Matters", """<p>Sleep is not wasted time. It is an active process that supports memory, mood, attention, immune function, and physical recovery. When we sleep well, we think more clearly and handle stress better.</p>
<p>Rest also includes short breaks during the day. A healthy routine balances effort and recovery. Without recovery, productivity and well-being decline.</p>
<p>This book offers general educational guidance. People with persistent sleep problems should consult a qualified health professional.</p>"""),
    ("How Sleep Works", """<p>Sleep follows cycles that include lighter and deeper stages. These stages help the body and brain recover in different ways. A regular sleep schedule supports the body's internal clock.</p>
<p>Adults often need around 7–9 hours of sleep, while children and teenagers usually need more. Individual needs vary, but consistent poor sleep is a sign to review habits or seek advice.</p>
<p>Quality matters as well as quantity. Frequent interruptions, late caffeine, or irregular schedules can reduce sleep quality even when time in bed seems adequate.</p>"""),
    ("Healthy Sleep Habits", """<p>Good sleep habits include keeping a regular bedtime and wake time, creating a calm bedroom environment, and limiting bright screens before bed. A dark, quiet, and comfortable room supports rest.</p>
<p>Avoid heavy meals, caffeine, or intense exercise too close to bedtime. Calming routines—reading, gentle stretching, or quiet reflection—can signal the body that it is time to wind down.</p>
<p>If you cannot sleep, getting up for a quiet activity and returning to bed when sleepy can be more helpful than forcing sleep while anxious.</p>"""),
    ("Rest During the Day", """<p>Daily recovery is not only nighttime sleep. Short breaks, stretching, hydration, and time away from screens can restore focus. The brain works better when effort is balanced with pause.</p>
<p>Students and workers often try to push through fatigue, but breaks can improve learning and performance. Even a short walk or a few minutes of quiet can help.</p>
<p>Rest should not be confused with avoidance. Healthy rest restores energy for meaningful activity.</p>"""),
    ("When to Seek Help", """<p>Occasional poor sleep is normal, especially during stress. But persistent insomnia, loud snoring with breathing pauses, extreme daytime sleepiness, or ongoing nightmares may require professional evaluation.</p>
<p>Keep a simple sleep diary if problems continue: bedtime, wake time, caffeine, screen use, and how you feel. This information can help a health professional.</p>
<p>Healthy sleep is a foundation for healthy living. Protecting it is one of the most practical investments you can make in daily well-being.</p>"""),
  ]
})

BOOKS.append({
  "id": 99, "name": "Clean Water, Sanitation, and Hygiene", "author": "Pustaka Namlah Educational Team", "year": 2026, "isbn": None,
  "description": "An educational guide to clean water, sanitation, hygiene, and community habits that prevent disease and support healthy living.",
  "language": "en", "source": "Original educational compilation by Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Water and Health", """<p>Clean water is essential for drinking, cooking, cleaning, and health. Contaminated water can spread diseases such as diarrhea, cholera, and other infections. Access to safe water is both a health issue and a social responsibility.</p>
<p>Households can protect water by using clean containers, covering storage, and avoiding contamination during handling. Communities benefit when water sources are protected and maintained.</p>
<p>This guide provides general educational principles. Local health authorities should be consulted for specific water safety guidance.</p>"""),
    ("Sanitation Basics", """<p>Sanitation includes safe toilets, waste management, and drainage. Poor sanitation allows germs to spread through water, food, hands, and insects. Improving sanitation protects entire communities, not just individual households.</p>
<p>Simple actions matter: use and maintain clean toilets, dispose of waste properly, and prevent sewage from contaminating water sources. Children should be taught safe sanitation habits early.</p>
<p>Community sanitation projects are most effective when residents participate in planning and maintenance.</p>"""),
    ("Hygiene Habits", """<p>Handwashing with soap is one of the most effective ways to prevent infection. Key moments include before eating, before preparing food, after using the toilet, after cleaning a child, and after handling waste.</p>
<p>Personal hygiene also includes bathing, oral care, clean clothing, and safe menstrual hygiene management. These practices support dignity as well as health.</p>
<p>Hygiene products should be accessible. When soap, water, or clean facilities are unavailable, communities need practical solutions and advocacy for better infrastructure.</p>"""),
    ("Food and Household Cleanliness", """<p>Safe food handling prevents illness. Wash hands and surfaces, separate raw and cooked foods, cook thoroughly, and store food at safe temperatures when possible. Clean utensils and covered containers reduce contamination.</p>
<p>Household cleanliness includes managing trash, reducing standing water, and keeping living spaces ventilated. Small routines, done consistently, prevent larger problems.</p>
<p>Cleanliness should be practical, not perfectionist. The goal is to reduce risk and create healthy habits.</p>"""),
    ("Community Action", """<p>Clean water, sanitation, and hygiene—often called WASH—require shared action. Schools, religious centers, health clinics, and neighborhood groups can promote habits and maintain facilities.</p>
<p>Education campaigns work best when they respect local context and involve community members. Clear messages, visible facilities, and regular routines make behavior change easier.</p>
<p>A healthy community is built through daily practices. Every clean hand, safe water container, and maintained facility contributes to public health.</p>"""),
  ]
})

BOOKS.append({
  "id": 100, "name": "Nutrition for Growing Families", "author": "Pustaka Namlah Educational Team", "year": 2026, "isbn": None,
  "description": "An educational guide for families on balanced nutrition, meal planning, healthy snacks, and positive food habits for children and adults.",
  "language": "en", "source": "Original educational compilation by Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Family Nutrition Basics", """<p>Good nutrition supports growth, energy, learning, and long-term health. Families do not need expensive foods to eat well. A balanced pattern includes a variety of grains, protein foods, vegetables, fruits, and adequate fluids.</p>
<p>Children learn food habits by watching adults. Shared meals, positive conversation, and regular routines can make healthy eating easier.</p>
<p>This book provides general educational information. For specific medical or dietary needs, consult a health professional.</p>"""),
    ("Building Balanced Meals", """<p>A balanced meal combines energy, protein, and micronutrients. Whole grains or starchy staples provide energy; beans, fish, eggs, tofu, or lean meats provide protein; vegetables and fruits provide vitamins, minerals, and fiber.</p>
<p>Portions vary by age and activity. Children need enough nutrients for growth, while adults need balance for maintenance and health. Listening to hunger and fullness cues helps prevent overeating.</p>
<p>Colorful plates are a simple guide. Different colors often indicate different nutrients.</p>"""),
    ("Smart Snacks and Drinks", """<p>Snacks can be part of a healthy diet when chosen well. Fresh fruit, yogurt, nuts where appropriate, boiled eggs, or simple homemade snacks are better options than sugary drinks and highly processed foods.</p>
<p>Water should be the main drink. Sugary beverages add calories without much nutrition and can affect dental health. Reading labels helps families spot added sugars and excess salt.</p>
<p>Treats are not forbidden. The goal is balance: everyday foods nourish the body, while occasional treats are enjoyed mindfully.</p>"""),
    ("Meal Planning on a Budget", """<p>Planning meals saves money and reduces stress. Start with simple menus, a shopping list, and ingredients that can be used in multiple meals. Beans, eggs, seasonal vegetables, and local staples are often affordable and nutritious.</p>
<p>Cooking at home allows control over salt, sugar, and oil. Batch cooking and safe leftovers can save time on busy days.</p>
<p>Involve children in age-appropriate tasks like washing vegetables or setting the table. Participation increases interest in healthy foods.</p>"""),
    ("Positive Food Habits", """<p>Avoid turning meals into battles. Encourage children to try foods, but respect appetite cues. Pressure and punishment can create negative associations with eating.</p>
<p>Make mealtimes pleasant. Turn off screens when possible, talk together, and model balanced choices. Consistency matters more than perfection.</p>
<p>Healthy family nutrition is built over time. Small, steady habits—more water, more vegetables, regular meals—create lasting benefits.</p>"""),
  ]
})

BOOKS.append({
  "id": 101, "name": "Literasi Kesehatan dan Informasi yang Terpercaya", "author": "Tim Edukasi Pustaka Namlah", "year": 2026, "isbn": None,
  "description": "Panduan edukatif untuk mengenali informasi kesehatan yang terpercaya, memahami klaim medis, dan mengambil keputusan kesehatan secara bijak.",
  "language": "id", "source": "Kompilasi edukatif asli oleh Pustaka Namlah", "license": "Educational Open Content / CC BY 4.0 (original compilation)",
  "chapters": [
    ("Apa Itu Literasi Kesehatan", """<p>Literasi kesehatan adalah kemampuan mencari, memahami, menilai, dan menggunakan informasi kesehatan untuk membuat keputusan yang tepat. Di era digital, informasi kesehatan sangat banyak, tetapi tidak semuanya akurat.</p>
<p>Literasi kesehatan membantu kita membedakan fakta, opini, iklan, dan hoaks. Kemampuan ini penting untuk melindungi diri sendiri, keluarga, dan masyarakat.</p>
<p>Buku ini memberikan panduan praktis untuk menjadi pembaca informasi kesehatan yang lebih kritis.</p>"""),
    ("Mengenali Sumber Terpercaya", """<p>Sumber terpercaya biasanya menyebutkan penulis, kualifikasi, tanggal, dan rujukan. Situs resmi lembaga kesehatan, jurnal ilmiah, dan tenaga kesehatan profesional cenderung lebih dapat dipercaya daripada akun anonim yang menjual produk.</p>
<p>Waspadai klaim "ajaib", "pasti sembuh", atau "tanpa efek samping". Kesehatan jarang sesederhana itu. Klaim yang terlalu indah perlu diperiksa lebih jauh.</p>
<p>Periksa juga apakah informasi diperbarui. Panduan kesehatan dapat berubah seiring bukti baru.</p>"""),
    ("Memahami Klaim dan Bukti", """<p>Tidak semua bukti memiliki kekuatan yang sama. Kesaksian pribadi bisa menarik, tetapi tidak selalu berlaku umum. Penelitian yang baik memiliki metode jelas, sampel memadai, dan dapat ditinjau oleh pihak lain.</p>
<p>Perhatikan perbedaan antara korelasi dan sebab-akibat. Dua hal yang terjadi bersamaan belum tentu saling menyebabkan. Judul berita juga sering menyederhanakan hasil penelitian.</p>
<p>Jika ragu, cari sumber kedua atau ketiga dari lembaga terpercaya. Jangan mengambil keputusan kesehatan penting hanya dari satu unggahan media sosial.</p>"""),
    ("Berkomunikasi dengan Tenaga Kesehatan", """<p>Literasi kesehatan juga mencakup kemampuan bertanya saat berkonsultasi. Siapkan pertanyaan: apa diagnosisnya, apa pilihan penanganannya, apa manfaat dan risikonya, dan kapan perlu kontrol kembali.</p>
<p>Sampaikan informasi dengan jujur kepada tenaga kesehatan: gejala, obat yang digunakan, alergi, dan riwayat penyakit. Informasi yang lengkap membantu keputusan yang lebih aman.</p>
<p>Jika tidak paham, minta penjelasan ulang dengan bahasa sederhana. Memahami kondisi sendiri adalah hak pasien.</p>"""),
    ("Menjadi Warga Digital yang Sehat", """<p>Sebelum membagikan informasi kesehatan, periksa kebenarannya. Hoaks dapat menyebabkan kepanikan, penolakan terhadap tindakan medis yang tepat, atau penggunaan pengobatan berbahaya.</p>
<p>Bagikan informasi dari sumber terpercaya dan sertakan konteks. Hindari menyebarkan tangkapan layar tanpa sumber jelas. Jika teman membagikan hoaks, tanggapi dengan sopan dan berikan sumber yang benar.</p>
<p>Literasi kesehatan adalah keterampilan hidup. Dengan sikap kritis, empati, dan kehati-hatian, kita dapat melindungi diri dan membantu masyarakat mendapatkan informasi yang benar.</p>"""),
  ]
})

def main():
    manifest = []
    errors = []
    for b in BOOKS:
        bid = b['id']
        slug = str(bid)
        epub_path = OUT / f"{slug}.epub"
        pdf_path = OUT / f"{slug}.pdf"
        cover_path = OUT / f"{slug}.cover.jpg"
        title=b['name']; author=b['author']; lang=b['language']
        chapters=b['chapters']; desc=b['description']
        try:
            data = epub_bytes(title, author, lang, chapters, desc)
            epub_path.write_bytes(data)
            cover_jpg(title, author, str(cover_path), bid)
            make_pdf(title, author, chapters, desc, str(pdf_path))
            pages = count_pdf_pages(str(pdf_path))
            manifest.append({
                'id': bid,
                'name': title,
                'author': author,
                'year': b['year'],
                'isbn': b.get('isbn'),
                'description': desc,
                'language': lang,
                'source': b.get('source',''),
                'license': b.get('license',''),
                'page_count': pages,
                'epub_path': str(epub_path.resolve()),
                'pdf_path': str(pdf_path.resolve()),
                'cover_path': str(cover_path.resolve()),
            })
            print(f"OK {bid} | {title} | epub={epub_path.stat().st_size} pdf={pdf_path.stat().st_size} cover={cover_path.stat().st_size} pages={pages}")
        except Exception as e:
            errors.append({'id': bid, 'title': title, 'error': str(e)})
            print(f"FAIL {bid} | {title} | {e}")
    (OUT/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"\nWrote manifest with {len(manifest)} entries, {len(errors)} errors")
    if errors:
        print(json.dumps(errors, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
