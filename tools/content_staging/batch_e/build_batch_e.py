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
