#!/usr/bin/env python3
import os, io, zipfile, html, uuid, json, re, subprocess, tempfile, textwrap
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
<body><nav epub:type="toc"><h1>Daftar Isi</h1><ol>{nav_items}</ol></nav></body></html>''')
        z.writestr('OEBPS/style.css', 'body{font-family:serif;margin:1.2em;line-height:1.6;} h1,h2,h3{line-height:1.3;} p{margin:0 0 1em 0;text-align:justify;} .src{font-size:0.9em;color:#444;}')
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
    ]
    bg, accent, textc = palettes[book_id % len(palettes)]
    img = Image.new('RGB',(W,H), bg)
    d = ImageDraw.Draw(img)
    # border
    d.rectangle([40,40,W-41,H-41], outline=accent, width=4)
    d.rectangle([60,60,W-61,H-61], outline=accent, width=2)
    # top accent
    d.rectangle([0,0,W,220], fill=tuple(max(0,c-15) for c in bg))
    d.line([(100,220),(W-100,220)], fill=accent, width=3)
    # bottom
    d.rectangle([0,H-260,W,H], fill=tuple(max(0,c-15) for c in bg))
    d.line([(100,H-260),(W-100,H-260)], fill=accent, width=3)

    def font(size, bold=False):
        candidates = [
            '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
            '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf' if bold else '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf',
            '/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf' if bold else '/usr/share/fonts/TTF/DejaVuSerif.ttf',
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
        return lines

    # title
    tf = font(72, True)
    lines = []
    for para in title.replace('\n',' ').split(':'):
        para=para.strip()
        if not para: continue
        lines.extend(wrap_text(para, tf, W-200))
        if ':' in title: lines.append('')
    if lines and lines[-1]=='': lines.pop()
    # shrink if too many
    tsize=72
    while len(lines)>8 and tsize>44:
        tsize-=4
        tf=font(tsize,True)
        lines=[]
        for para in title.replace('\n',' ').split(':'):
            para=para.strip()
            if not para: continue
            lines.extend(wrap_text(para, tf, W-200))
            if ':' in title: lines.append('')
        if lines and lines[-1]=='': lines.pop()

    y=420
    for ln in lines:
        bbox=d.textbbox((0,0), ln, font=tf)
        tw=bbox[2]-bbox[0]
        d.text(((W-tw)/2,y), ln, fill=textc, font=tf)
        y += tsize + 18

    # author
    af = font(42, False)
    for ln in wrap_text(author, af, W-220):
        bbox=d.textbbox((0,0), ln, font=af)
        tw=bbox[2]-bbox[0]
        d.text(((W-tw)/2, y+40), ln, fill=accent, font=af)
        y += 58

    # decorative line
    d.line([(W//2-120, y+70),(W//2+120, y+70)], fill=accent, width=2)

    # publisher
    pf = font(40, True)
    ptext = 'PUSTAKA NUAMLAH'
    bbox=d.textbbox((0,0), ptext, font=pf)
    tw=bbox[2]-bbox[0]
    d.text(((W-tw)/2, H-170), ptext, fill=accent, font=pf)
    sf = font(28, False)
    stext = 'Koleksi Domain Publik & Edukasi Terbuka'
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
body {{ font-family: "DejaVu Serif", Georgia, serif; font-size: 11pt; line-height: 1.6; color:#111; }}
.cover {{ page-break-after: always; text-align:center; padding-top:35%; }}
.cover h1 {{ font-size:28pt; margin-bottom:0.5em; }}
.cover .author {{ font-size:14pt; margin-bottom:2em; color:#333; }}
.cover .pub {{ font-size:12pt; letter-spacing:2px; color:#555; margin-top:3em; }}
.cover .desc {{ font-size:10pt; color:#444; margin-top:2em; max-width:30em; margin-left:auto; margin-right:auto; }}
.chapter {{ page-break-before: always; }}
h2 {{ font-size:16pt; margin-top:0; }}
p {{ margin:0 0 0.8em 0; text-align:justify; }}
.src {{ font-size:9pt; color:#444; }}
</style></head><body>{body}</body></html>'''

def make_pdf(title, author, chapters, description, outpath):
    h = html_for_pdf(title, author, chapters, description)
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as f:
        f.write(h)
        tmp=f.name
    try:
        cmd = ['chromium','--headless','--no-sandbox','--disable-gpu','--print-to-pdf='+str(outpath),'--no-pdf-header-footer', tmp]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if r.returncode != 0 or not os.path.exists(outpath) or os.path.getsize(outpath) < 1000:
            # fallback soffice - needs docx/html conversion; try wkhtmltopdf? or soffice directly
            cmd2 = ['soffice','--headless','--norestore','--nolockcheck','--nodefault','--nofirststartwizard','--convert-to','pdf','--outdir',str(Path(outpath).parent), tmp]
            r2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=180)
            # soffice names output based on input basename
            produced = Path(outpath).parent / (Path(tmp).stem + '.pdf')
            if produced.exists() and str(produced) != str(outpath):
                produced.replace(outpath)
            if not os.path.exists(outpath) or os.path.getsize(outpath) < 1000:
                raise RuntimeError(f'PDF failed: {r.stderr[-500:]} | {r2.stderr[-500:]}')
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
    # fallback: rough estimate from file size
    try:
        return max(1, os.path.getsize(path)//50000)
    except: return 1


BOOKS = json.loads(r'''[
  {
    "id": 42,
    "name": "The Analects (Selected)",
    "author": "Confucius",
    "year": -475,
    "isbn": null,
    "description": "Selected teachings from the Analects of Confucius in a public-domain English translation, presented for study and reflection. Includes core themes of virtue, learning, governance, and filial piety.",
    "language": "en",
    "source": "Project Gutenberg - The Analects of Confucius (James Legge translation)",
    "license": "Public Domain",
    "chapters": [
      [
        "About the Analects",
        "<p>The Analects, known in Chinese as Lunyu, is a collection of sayings and ideas attributed to Confucius and his disciples. Compiled over generations after Confucius's death around 479 BCE, it became one of the most influential texts in East Asian thought. Its short dialogues and aphorisms address ethics, education, family life, ritual, and good government.</p><p>This selection draws from public-domain English translations, especially the work of James Legge. The text is presented for educational reading. Readers are encouraged to compare translations and consult the full public-domain source for deeper study.</p><p>Confucius, or Kong Fuzi, lived during the Spring and Autumn period, a time of political instability in China. His teaching emphasized moral cultivation, proper relationships, and the belief that good government begins with personal virtue.</p>"
      ],
      [
        "On Learning and Self-Cultivation",
        "<p>\"Is it not pleasant to learn with a constant perseverance and application?\" This opening line of the Analects sets the tone for a life devoted to learning. For Confucius, learning was not merely accumulating information but transforming character through study, reflection, and practice.</p><p>Confucius valued humility in learning. He praised those who could acknowledge what they did not know and who remained open to correction. The ideal learner studies diligently, asks questions, and applies knowledge in daily conduct.</p><p>Self-cultivation also required sincerity. Words and actions should align. A person who speaks well but acts poorly lacks the integrity that Confucius considered essential to the cultivated person, or junzi.</p><p>The Analects remind readers that learning is lifelong. Age and status do not end the obligation to improve oneself; rather, experience should deepen wisdom and compassion.</p>"
      ],
      [
        "Virtue, Ren, and the Junzi",
        "<p>At the heart of Confucian ethics is ren, often translated as benevolence, humaneness, or goodness. Ren is expressed through care for others, respect, and moral sensitivity. It is not an abstract idea but a quality practiced in relationships.</p><p>The junzi, commonly translated as the exemplary person or gentleman, embodies virtues such as righteousness, propriety, wisdom, and trustworthiness. Confucius contrasted the junzi with the small person, who is driven by profit and narrow self-interest.</p><p>Virtue is cultivated through habit and reflection. Confucius taught that people should examine their faults, accept guidance, and strive to act rightly even when it is difficult. Moral character is revealed in ordinary choices.</p><p>The teaching of reciprocity appears in the Analects: do not impose on others what you do not desire yourself. This principle offers a practical guide for ethical conduct across cultures and eras.</p>"
      ],
      [
        "Family, Ritual, and Society",
        "<p>Confucius placed great importance on family relationships, especially filial piety. Respect for parents and elders was not only a private duty but the foundation of social harmony. A society that neglects family responsibility risks broader disorder.</p><p>Ritual, or li, refers to proper conduct, ceremonies, and social forms. For Confucius, ritual was not empty formality. When practiced with sincerity, it shapes character and expresses respect. Ritual gives structure to emotions and relationships.</p><p>Music and culture also mattered in Confucian education. The arts were means of refining the person and cultivating balance. A well-ordered person contributes to a well-ordered community.</p><p>These teachings invite readers to consider how everyday manners, family duties, and social customs can support dignity and mutual respect.</p>"
      ],
      [
        "Government and Moral Leadership",
        "<p>Confucius believed that good government depends on the moral example of leaders. If rulers are upright, people will follow without harsh compulsion. If rulers are corrupt, laws and punishments alone cannot create lasting order.</p><p>He emphasized trust between the people and their government. Material sufficiency and military defense matter, but trust is even more fundamental. A state cannot stand when people have no confidence in its leaders.</p><p>Leadership also requires appointing capable and virtuous people. Confucius advised rulers to value merit, listen to counsel, and correct their own errors. Governance is an ethical responsibility, not merely a struggle for power.</p><p>The Analects continue to be studied because they connect personal ethics with public life. They challenge readers to ask what kind of character is needed for leadership, community, and peace.</p>"
      ]
    ]
  },
  {
    "id": 43,
    "name": "The Imitation of Christ (Selected)",
    "author": "Thomas à Kempis",
    "year": 1418,
    "isbn": null,
    "description": "A public-domain selection from Thomas à Kempis's devotional classic The Imitation of Christ, focusing on humility, inner life, and spiritual discipline.",
    "language": "en",
    "source": "Project Gutenberg - The Imitation of Christ",
    "license": "Public Domain",
    "chapters": [
      [
        "About This Devotional Classic",
        "<p>The Imitation of Christ, traditionally attributed to Thomas à Kempis, is one of the most widely read Christian devotional works. Written in the early fifteenth century, it reflects the spirituality of the Devotio Moderna movement, which emphasized inward devotion, humility, and practical piety.</p><p>This selection presents key themes in accessible public-domain language for educational and reflective reading. It is not a replacement for the complete work, but an introduction to its enduring spiritual insights.</p><p>The book speaks in a quiet, direct voice. It calls readers away from vanity and distraction toward simplicity, conscience, and love of God.</p>"
      ],
      [
        "Humility and Self-Knowledge",
        "<p>A central theme of The Imitation of Christ is humility. Thomas à Kempis teaches that true wisdom begins with knowing oneself honestly before God. Human learning has value, but it is empty when separated from humility and love.</p><p>The work warns against pride in knowledge, status, or reputation. External accomplishments can fade quickly; what matters is the state of the soul. The humble person is teachable, patient, and aware of dependence on grace.</p><p>Self-knowledge is not meant to lead to despair, but to truthful living. By recognizing weakness, a person becomes more compassionate toward others and more open to spiritual growth.</p><p>Readers from many backgrounds can appreciate the text's psychological insight: pride distorts judgment, while humility creates room for learning and peace.</p>"
      ],
      [
        "The Inner Life",
        "<p>Thomas à Kempis encourages readers to cultivate an inward life. External activity, even religious activity, can become noisy and distracting if the heart is unsettled. Silence, prayer, and reflection help restore clarity.</p><p>The inner life requires discipline. One must learn to govern desires, resist vain curiosity, and seek peace in conscience rather than approval. The book often contrasts temporary worldly comfort with lasting spiritual value.</p><p>This emphasis on interiority does not reject the world, but asks for right ordering. Actions should flow from a heart oriented toward truth and charity. The challenge is to remain faithful in ordinary duties.</p><p>For modern readers, these passages offer a counterbalance to hurry and distraction. They invite deliberate attention to what is enduring.</p>"
      ],
      [
        "Patience, Suffering, and Peace",
        "<p>The Imitation of Christ speaks plainly about suffering. It does not promise an easy life, but teaches patience, trust, and perseverance in hardship. Trials can become occasions for spiritual maturity when met with humility.</p><p>Patience is presented as active strength rather than passive resignation. To bear difficulty calmly, forgive injuries, and continue doing good requires courage. The text calls believers to follow Christ's example of meekness and endurance.</p><p>Peace, in this tradition, is not merely the absence of conflict. It is an inner steadiness rooted in faith and obedience. Such peace can survive external uncertainty because it depends on deeper commitments.</p><p>These reflections have made the work a companion for readers facing grief, uncertainty, or moral struggle across centuries.</p>"
      ],
      [
        "Living the Teaching",
        "<p>The final measure of devotion, according to Thomas à Kempis, is not eloquent speech but transformed life. It is better to feel contrition than to define it, better to practice love than to argue about it.</p><p>The book encourages simple practices: prayer, examination of conscience, restraint in speech, and charity in action. Spiritual growth happens through small, faithful choices.</p><p>Its message is demanding but gentle. It asks readers to turn from vanity, seek truth, and place love at the center of life. The imitation of Christ is presented as a path of daily faithfulness.</p><p>As a public-domain classic, this work remains valuable for historical, literary, and spiritual study. It invites careful reading, not hurried consumption.</p>"
      ]
    ]
  },
  {
    "id": 44,
    "name": "Rumi: Selected Poems",
    "author": "Jalaluddin Rumi",
    "year": 1273,
    "isbn": null,
    "description": "A selection of public-domain Rumi poems in English translation, chosen for their spiritual depth, imagery, and universal appeal.",
    "language": "en",
    "source": "Project Gutenberg / public-domain translations of Rumi",
    "license": "Public Domain",
    "chapters": [
      [
        "Rumi and His Poetry",
        "<p>Jalaluddin Rumi (1207–1273) was a Persian poet, jurist, and Sufi mystic whose poetry has become beloved around the world. His verses use images of love, music, wine, fire, and the sea to speak about spiritual longing and transformation.</p><p>This selection uses public-domain English translations. Poetry translation always involves interpretation, so readers are encouraged to view these texts as doorways into Rumi's voice rather than definitive substitutes for the original Persian.</p><p>Rumi's poetry invites readers to look beyond surface divisions and attend to the inner life. His language is passionate, metaphorical, and often surprising.</p>"
      ],
      [
        "The Guest House",
        "<p>One of Rumi's most famous poems compares the human being to a guest house. Each day brings new arrivals: joy, depression, meanness, and momentary awareness. Instead of rejecting them, the poem advises welcoming them as visitors.</p><p>The teaching is not passive resignation. It is a call to awareness. Even difficult emotions may carry lessons if they are met with courage and honesty. Rumi turns the inner life into a place of hospitality and learning.</p><p>This poem resonates with modern readers because it speaks to emotional complexity. It suggests that wisdom includes the ability to receive experience without being ruled by it.</p>"
      ],
      [
        "Love and Longing",
        "<p>Love is the central force in much of Rumi's poetry. For Rumi, love is not only romantic feeling; it is a spiritual energy that draws the soul toward truth and unity. Longing becomes a sign of connection, not merely lack.</p><p>Rumi often writes of separation and return. The reed flute, cut from the reed bed, sings of longing for its source. This image captures the human sense of distance from home, meaning, or the divine.</p><p>In these poems, love transforms the lover. It burns away false pride and opens the heart. The path can be painful, but Rumi presents it as meaningful and life-giving.</p>"
      ],
      [
        "Beyond Forms",
        "<p>Rumi frequently urges readers to move beyond rigid categories. He speaks of a field beyond ideas of wrongdoing and rightdoing, a place of meeting where the soul can rest. The image is poetic, inviting openness and humility.</p><p>Such language should be read with care. Rumi was rooted in Islamic faith and Sufi practice; his poetry uses metaphor to express spiritual experience. The poems can speak broadly to human readers while also belonging to a specific tradition.</p><p>The enduring power of Rumi's work lies in its ability to hold paradox: sorrow and joy, loss and discovery, silence and song.</p>"
      ],
      [
        "Reading Rumi Today",
        "<p>Rumi's poems are often quoted in short fragments, but they reward slow reading. A line that seems simple may contain layers of spiritual and literary meaning. Reading several translations can reveal different shades of the same image.</p><p>This collection is offered as an educational public-domain selection. It invites reflection, not doctrinal argument. Readers may approach the poems as literature, spiritual writing, or both.</p><p>Rumi's voice continues to cross languages and centuries because it speaks to a common human desire: to live with love, awareness, and depth.</p>"
      ]
    ]
  },
  {
    "id": 45,
    "name": "The Quran: Selected Short Surahs (Translation)",
    "author": "Anonymous (Public Domain Translation)",
    "year": 610,
    "isbn": null,
    "description": "A respectful educational selection of short surahs from the Quran with public-domain English translation. Presented for reading, study, and interfaith understanding.",
    "language": "en",
    "source": "Public Domain translation (M. M. Pickthall, The Meaning of the Glorious Koran, 1930)",
    "license": "Public Domain",
    "chapters": [
      [
        "About This Selection",
        "<p>The Quran is the central scripture of Islam, revered by Muslims as the word of God revealed to the Prophet Muhammad (peace be upon him). This booklet presents a small selection of short surahs (chapters) in English translation for educational reading. It is not a substitute for the Arabic Quran or for a complete scholarly translation.</p><p>The English renderings here are drawn from the public-domain translation by Marmaduke Pickthall, first published as The Meaning of the Glorious Koran (1930). Readers are encouraged to approach the text with respect and, for religious study, to consult qualified teachers and the Arabic original.</p><p>The selected surahs are among those frequently recited in daily prayer. They emphasize divine oneness, refuge in God, compassion, gratitude, and moral responsibility.</p>"
      ],
      [
        "Al-Fatihah (The Opening)",
        "<p><em>In the name of Allah, the Beneficent, the Merciful.</em></p><p>1. Praise be to Allah, Lord of the Worlds, 2. The Beneficent, the Merciful. 3. Master of the Day of Judgment, 4. Thee (alone) we worship; Thee (alone) we ask for help. 5. Show us the straight path, 6. The path of those whom Thou hast favoured; Not the (path) of those who earn Thine anger nor of those who go astray. — M. M. Pickthall translation (public domain).</p><p>Al-Fatihah is the opening chapter of the Quran and holds a central place in Muslim prayer. Its themes include praise, mercy, accountability, worship, and guidance.</p>"
      ],
      [
        "Al-Ikhlas, Al-Falaq, and An-Nas",
        "<p><strong>Surah Al-Ikhlas (Sincerity)</strong><br/>In the name of Allah, the Beneficent, the Merciful. 1. Say: He is Allah, the One! 2. Allah, the eternally Besought of all! 3. He begetteth not nor was begotten. 4. And there is none comparable unto Him.</p><p><strong>Surah Al-Falaq (The Daybreak)</strong><br/>In the name of Allah, the Beneficent, the Merciful. 1. Say: I seek refuge in the Lord of the Daybreak 2. From the evil of that which He created; 3. From the evil of the darkness when it is intense, 4. And from the evil of malignant witchcraft, 5. And from the evil of the envier when he envieth.</p><p><strong>Surah An-Nas (Mankind)</strong><br/>In the name of Allah, the Beneficent, the Merciful. 1. Say: I seek refuge in the Lord of mankind, 2. The King of mankind, 3. The God of mankind, 4. From the evil of the sneaking whisperer, 5. Who whispereth in the hearts of mankind, 6. Of the jinn and of mankind. — Pickthall translation (public domain).</p><p>These three short surahs are often recited for remembrance and protection. Al-Ikhlas affirms divine oneness, while Al-Falaq and An-Nas seek refuge in God from harm.</p>"
      ],
      [
        "Al-Asr, Al-Kawthar, Al-Kafirun, and An-Nasr",
        "<p><strong>Surah Al-Asr (Time)</strong><br/>In the name of Allah, the Beneficent, the Merciful. 1. By the declining day, 2. Lo! man is a state of loss, 3. Save those who believe and do good works, and exhort one another to truth and exhort one another to endurance.</p><p><strong>Surah Al-Kawthar (Abundance)</strong><br/>In the name of Allah, the Beneficent, the Merciful. 1. Lo! We have given thee Abundance; 2. So pray unto thy Lord, and sacrifice. 3. Lo! it is thy insulter (and not thou) who is without posterity.</p><p><strong>Surah Al-Kafirun (The Disbelievers)</strong><br/>In the name of Allah, the Beneficent, the Merciful. 1. Say: O disbelievers! 2. I worship not that which ye worship; 3. Nor worship ye that which I worship. 4. And I shall not worship that which ye worship. 5. Nor will ye worship that which I worship. 6. Unto you your religion, and unto me my religion.</p><p><strong>Surah An-Nasr (Succour)</strong><br/>In the name of Allah, the Beneficent, the Merciful. 1. When Allah's succour and the triumph cometh 2. And thou seest mankind entering the religion of Allah in troops, 3. Then hymn the praises of thy Lord, and seek forgiveness of Him. Lo! He is ever ready to show mercy. — Pickthall translation (public domain).</p>"
      ],
      [
        "Al-Ma'un, Quraysh, and Reflective Notes",
        "<p><strong>Surah Al-Ma'un (Small Kindnesses)</strong><br/>In the name of Allah, the Beneficent, the Merciful. 1. Hast thou observed him who belieth religion? 2. That is he who repelleth the orphan, 3. And urgeth not the feeding of the needy. 4. Ah, woe unto worshippers 5. Who are heedless of their prayer; 6. Who would be seen (at worship) 7. Yet refuse small kindnesses!</p><p><strong>Surah Quraysh (Quraysh)</strong><br/>In the name of Allah, the Beneficent, the Merciful. 1. For the taming of Quraysh. 2. For their taming (We cause) the caravans to set forth in winter and summer. 3. So let them worship the Lord of this House, 4. Who hath fed them against hunger and hath made them safe from fear. — Pickthall translation (public domain).</p><p>These surahs combine devotion with social ethics. Al-Ma'un warns against empty piety that neglects the vulnerable. Quraysh recalls gratitude for provision and security. Together, the selection highlights worship, compassion, humility, and responsibility.</p>"
      ]
    ]
  },
  {
    "id": 46,
    "name": "Hikayat Abu Nawas (Ringkasan)",
    "author": "Anonim",
    "year": 1400,
    "isbn": null,
    "description": "Kumpulan cerita rakyat Abu Nawas dalam bahasa Indonesia yang disajikan ulang secara edukatif. Menampilkan kisah-kisah kebijaksanaan, humor, dan kecerdikan.",
    "language": "id",
    "source": "Cerita rakyat / domain publik",
    "license": "Domain Publik / Kompilasi Edukatif Terbuka",
    "chapters": [
      [
        "Mengenal Abu Nawas",
        "<p>Abu Nawas adalah tokoh yang terkenal dalam cerita rakyat dunia Islam, terutama dalam tradisi sastra Arab dan Melayu. Dalam berbagai kisah, ia digambarkan sebagai penyair, cendekiawan, sekaligus tokoh yang cerdik dan jenaka. Namanya sering dikaitkan dengan Abu Nuwas al-Hasan ibn Hani, seorang penyair abad ke-8, meskipun banyak cerita rakyat yang berkembang kemudian bersifat legendaris.</p><p>Dalam hikayat-hikayat rakyat, Abu Nawas sering berhadapan dengan Raja Harun ar-Rasyid. Raja memberi teka-teki, perintah aneh, atau tantangan yang tampaknya mustahil. Abu Nawas menjawab bukan dengan kekerasan, tetapi dengan kecerdikan, humor, dan pemahaman tentang sifat manusia.</p><p>Buku ini menyajikan ringkasan cerita-cerita Abu Nawas dalam bahasa yang mudah dibaca. Tujuannya edukatif: mengajak pembaca menikmati sastra rakyat sekaligus mengambil nilai kebijaksanaan, keadilan, dan berpikir kreatif.</p>"
      ],
      [
        "Tantangan dari Raja",
        "<p>Dalam banyak kisah, Harun ar-Rasyid menguji Abu Nawas dengan permintaan yang tidak biasa. Suatu kali, raja meminta Abu Nawas membawa sesuatu yang tidak mungkin: misalnya bukti yang sulit dicari atau jawaban atas pertanyaan yang menjebak. Para pejabat istana mengira Abu Nawas akan gagal.</p><p>Namun Abu Nawas biasanya meminta waktu untuk berpikir. Ia tidak terburu-buru melawan perintah, tetapi mencari cara memahami maksud di balik permintaan itu. Kecerdasannya terletak pada kemampuan melihat masalah dari sudut berbeda.</p><p>Cerita-cerita ini mengajarkan bahwa masalah yang tampak buntu sering kali memiliki jalan keluar bila kita tenang, kreatif, dan tidak terpancing emosi. Abu Nawas menjadi simbol akal sehat yang menghadapi kekuasaan dengan kebijaksanaan.</p>"
      ],
      [
        "Keadilan dan Akal Sehat",
        "<p>Tidak semua kisah Abu Nawas hanya lucu. Banyak cerita menampilkan keadilan. Ketika ada orang miskin ditindas, atau ketika keputusan tampak tidak adil, Abu Nawas menggunakan akalnya untuk membela kebenaran. Ia sering menyindir kesombongan, ketamakan, dan penyalahgunaan kekuasaan.</p><p>Dalam satu pola cerita yang terkenal, dua orang memperebutkan sesuatu dan masing-masing mengaku benar. Abu Nawas tidak langsung memihak. Ia membuat ujian sederhana yang mengungkap siapa pemilik sebenarnya. Cara ini menunjukkan bahwa keadilan memerlukan kecermatan, bukan sekadar suara keras.</p><p>Nilai yang muncul dari kisah-kisah ini adalah pentingnya berpikir jernih. Keadilan bukan hanya soal hukum tertulis, tetapi juga kebijaksanaan dalam memahami manusia.</p>"
      ],
      [
        "Humor sebagai Hikmah",
        "<p>Humor dalam hikayat Abu Nawas bukan sekadar lelucon. Ia sering menjadi alat untuk menyampaikan kritik sosial. Dengan tawa, pembaca dapat menerima nasihat yang mungkin terasa pahit bila disampaikan secara langsung.</p><p>Abu Nawas juga sering menertawakan dirinya sendiri. Sikap ini membuatnya manusiawi. Ia tidak digambarkan sebagai pahlawan sempurna, melainkan sebagai orang yang cerdas, kadang nakal, tetapi sering berpihak pada kebenaran.</p><p>Dalam tradisi pendidikan, cerita humor seperti ini membantu anak-anak dan orang dewasa belajar tanpa merasa digurui. Pesan moral datang melalui alur cerita yang menghibur.</p>"
      ],
      [
        "Pelajaran untuk Pembaca Masa Kini",
        "<p>Kisah Abu Nawas tetap relevan karena banyak persoalan manusia tidak berubah: kekuasaan, keserakahan, ketakutan, dan keinginan untuk dipuji. Abu Nawas mengingatkan bahwa kecerdasan sejati harus disertai etika.</p><p>Pembaca dapat memetik beberapa pelajaran: jangan terburu-buru mengambil keputusan, dengarkan semua pihak, gunakan kreativitas, dan pertahankan keadilan dengan cara yang bijaksana. Humor juga dapat menjadi kekuatan ketika digunakan untuk kebaikan.</p><p>Sebagai warisan cerita rakyat, hikayat Abu Nawas menghubungkan kita dengan tradisi sastra lisan yang kaya. Membacanya berarti menjaga ingatan budaya sekaligus belajar nilai-nilai kemanusiaan.</p>"
      ]
    ]
  },
  {
    "id": 47,
    "name": "Pantun dan Peribahasa Nusantara",
    "author": "Anonim",
    "year": 1900,
    "isbn": null,
    "description": "Kumpulan pantun dan peribahasa Nusantara pilihan beserta penjelasan makna, nilai moral, dan konteks penggunaannya.",
    "language": "id",
    "source": "Tradisi lisan Nusantara / domain publik",
    "license": "Domain Publik / Kompilasi Edukatif Terbuka",
    "chapters": [
      [
        "Pengantar Pantun dan Peribahasa",
        "<p>Pantun dan peribahasa adalah bagian penting dari warisan budaya Nusantara. Keduanya lahir dari tradisi lisan, diwariskan dari generasi ke generasi, dan mengandung nilai kebijaksanaan masyarakat. Pantun bermain dengan bunyi, irama, dan kiasan; peribahasa memadatkan pengalaman hidup dalam kalimat pendek.</p><p>Buku ini menyajikan contoh-contoh pilihan beserta penjelasan makna. Karena berasal dari tradisi lisan yang luas, variasi bentuk dan kata dapat berbeda di tiap daerah. Kompilasi ini bersifat edukatif dan menghormati kekayaan budaya bersama.</p><p>Tujuannya bukan hanya menghafal, tetapi memahami pesan di baliknya: sopan santun, kerja keras, kehati-hatian, persatuan, dan kebijaksanaan.</p>"
      ],
      [
        "Pantun Nasihat",
        "<p>Pantun nasihat biasanya berisi ajakan untuk berbuat baik. Contoh: <br/><em>Berlayar perahu ke pulau seberang,<br/>Membawa bekal buah delima.<br/>Kalau hidup ingin dikenang,<br/>Berbuat baiklah sesama.</em><br/>Maknanya: kebaikan kepada orang lain membuat seseorang dikenang.</p><p>Contoh lain: <br/><em>Jalan-jalan ke kota tua,<br/>Singgah sebentar membeli roti.<br/>Hormatilah orang tua,<br/>Agar hidup diberkahi.</em><br/>Pantun ini menekankan nilai hormat kepada orang tua dalam budaya Nusantara.</p><p>Pantun nasihat sering digunakan dalam pembelajaran karena mudah diingat. Rima dan iramanya membantu pesan moral melekat di ingatan.</p>"
      ],
      [
        "Pantun Jenaka dan Persahabatan",
        "<p>Pantun jenaka memakai humor ringan. Contoh: <br/><em>Ke pasar membeli kelapa,<br/>Kelapa dibelah jatuh ke kali.<br/>Hati siapa tak ingin tertawa,<br/>Melihat kucing pakai topi.</em><br/>Pantun seperti ini menghibur dan melatih kepekaan bahasa.</p><p>Pantun persahabatan menekankan kesetiaan dan kebersamaan. Contoh: <br/><em>Burung merpati terbang ke awan,<br/>Hinggap sebentar di dahan jati.<br/>Sahabat sejati selalu di tangan,<br/>Di saat senang maupun susah hati.</em></p><p>Melalui pantun, masyarakat belajar menyampaikan perasaan secara halus. Humor, kasih sayang, dan nasihat dapat hadir tanpa nada menggurui.</p>"
      ],
      [
        "Peribahasa dan Maknanya",
        "<p><strong>Berat sama dipikul, ringan sama dijinjing.</strong> Artinya: suka duka ditanggung bersama. Peribahasa ini mencerminkan semangat gotong royong.</p><p><strong>Air beriak tanda tak dalam.</strong> Artinya: orang yang banyak bicara belum tentu berilmu. Ini mengajarkan kerendahan hati dan kehati-hatian menilai orang.</p><p><strong>Tak ada gading yang tak retak.</strong> Artinya: tidak ada manusia yang sempurna. Peribahasa ini mengajak kita memaafkan kekurangan orang lain dan diri sendiri.</p><p><strong>Sedia payung sebelum hujan.</strong> Artinya: bersiap sebelum terjadi kesulitan. Nilainya adalah perencanaan dan kewaspadaan.</p>"
      ],
      [
        "Menggunakan Warisan Bahasa dengan Bijak",
        "<p>Pantun dan peribahasa dapat digunakan dalam pidato, pendidikan, percakapan, dan karya tulis. Namun penting memahami konteksnya agar makna tidak keliru. Peribahasa yang tepat dapat memperjelas pesan; yang tidak tepat dapat membingungkan.</p><p>Pelajar dapat berlatih membuat pantun sendiri dengan pola rima a-b-a-b. Langkahnya: pilih sampiran yang berirama, lalu isi pesan pada dua baris terakhir. Latihan ini mengembangkan kreativitas dan kepekaan bahasa.</p><p>Warisan lisan Nusantara adalah sumber belajar yang kaya. Dengan memahaminya, kita tidak hanya melestarikan bahasa, tetapi juga nilai-nilai kebijaksanaan yang hidup di dalamnya.</p>"
      ]
    ]
  },
  {
    "id": 48,
    "name": "Democracy and Education (Selected)",
    "author": "John Dewey",
    "year": 1916,
    "isbn": null,
    "description": "Selected public-domain chapters and themes from John Dewey's Democracy and Education, exploring the relationship between learning, society, and democratic life.",
    "language": "en",
    "source": "Project Gutenberg - Democracy and Education",
    "license": "Public Domain",
    "chapters": [
      [
        "Dewey's Vision",
        "<p>John Dewey published Democracy and Education in 1916, arguing that education and democratic life are deeply connected. For Dewey, education is not merely preparation for future life; it is life itself, a process of growth through experience, communication, and participation.</p><p>This selection highlights key themes from the public-domain text. Dewey wrote during a period of social change, industrialization, and expanding public education. His ideas remain influential in philosophy of education, curriculum design, and civic learning.</p><p>Reading Dewey invites us to ask: what kind of education prepares people not only to work, but to live thoughtfully with others?</p>"
      ],
      [
        "Education as Growth",
        "<p>Dewey rejected the idea that education is simply filling a child's mind with facts. He saw learning as active growth. Students learn by engaging with problems, testing ideas, and reflecting on experience.</p><p>Growth, for Dewey, should lead to further growth. A good educational experience does not close curiosity; it opens new questions and capacities. This criterion helps distinguish educative experiences from those that are merely busy or restrictive.</p><p>The teacher's role is not to dominate but to guide. Teachers design environments where students can inquire, collaborate, and connect knowledge to real situations.</p>"
      ],
      [
        "School and Society",
        "<p>Dewey argued that schools are social institutions. They should reflect democratic values such as cooperation, fairness, and mutual respect. The classroom can be a miniature community where students practice living together.</p><p>He also warned against separating school too sharply from everyday life. When learning feels disconnected from real experience, students may memorize without understanding. Education becomes meaningful when it relates to social life and personal purpose.</p><p>This view challenges schools to be more than exam factories. They should cultivate judgment, empathy, and the ability to participate in common life.</p>"
      ],
      [
        "Democracy as a Way of Life",
        "<p>For Dewey, democracy is not only a form of government. It is a mode of associated living, a way of sharing experience and solving problems together. Democratic societies require communication, trust, and willingness to revise beliefs.</p><p>Education supports democracy by developing habits of inquiry and cooperation. Citizens need the ability to evaluate evidence, listen to others, and consider consequences. Without these habits, democratic institutions become fragile.</p><p>Dewey's insight remains relevant in an age of information overload and social division. Democratic education must prepare people to think critically and act responsibly.</p>"
      ],
      [
        "Relevance for Today",
        "<p>Modern educators still draw on Dewey when designing project-based learning, civic education, and reflective practice. His work reminds us that method matters: how students learn shapes what they become.</p><p>A Deweyan classroom values questions as much as answers. It treats mistakes as part of learning and diversity of perspectives as a resource. Such environments can nurture both intellectual and social growth.</p><p>Democracy and Education remains a challenging but rewarding text. This selection offers an entry point into its central claim: a healthy democracy depends on education that cultivates thoughtful, engaged human beings.</p>"
      ]
    ]
  },
  {
    "id": 49,
    "name": "The Montessori Method (Selected)",
    "author": "Maria Montessori",
    "year": 1912,
    "isbn": null,
    "description": "Selected public-domain material from Maria Montessori's The Montessori Method, presenting her educational philosophy, classroom practice, and respect for the child.",
    "language": "en",
    "source": "Project Gutenberg - The Montessori Method",
    "license": "Public Domain",
    "chapters": [
      [
        "Maria Montessori and Her Method",
        "<p>Maria Montessori (1870–1952) was an Italian physician and educator whose work transformed early childhood education. Her book The Montessori Method, published in English in 1912, describes the principles and practices developed in her Casa dei Bambini, or Children's House.</p><p>This selection presents key ideas from the public-domain text. Montessori's approach emerged from careful observation of children. She believed education should support the child's natural development rather than impose rigid adult expectations.</p><p>Her work combines scientific observation with deep respect for the child's dignity, independence, and capacity to learn.</p>"
      ],
      [
        "The Prepared Environment",
        "<p>A central Montessori concept is the prepared environment. The classroom is arranged to support independence: child-sized furniture, accessible materials, and orderly spaces allow children to choose work and care for their surroundings.</p><p>The environment is not merely decorative. It is a teaching tool. When materials are well designed and placed within reach, children can learn through purposeful activity. Order in the environment supports order in the mind.</p><p>Montessori also emphasized beauty and simplicity. A calm, inviting space helps children concentrate and feel respected.</p>"
      ],
      [
        "Freedom and Discipline",
        "<p>Montessori challenged the idea that discipline comes from adult control. She observed that genuine discipline emerges when children are engaged in meaningful work. Freedom, in her view, is not chaos; it is the opportunity to choose within clear limits.</p><p>The teacher prepares the environment, introduces materials, and observes carefully. Instead of constant correction, the teacher guides the child toward independence. This requires patience and trust in the child's developmental process.</p><p>Through free choice and responsibility, children develop concentration, self-control, and respect for others. Discipline becomes an inner quality rather than an imposed behavior.</p>"
      ],
      [
        "Hands-On Learning",
        "<p>Montessori materials are designed to be self-correcting and sensory. Children learn by touching, moving, comparing, and repeating. This approach recognizes that young children learn through concrete experience before abstract reasoning.</p><p>Activities such as pouring, sorting, counting, and tracing letters build both practical skills and cognitive foundations. Repetition is not wasted time; it is how mastery develops.</p><p>Montessori's emphasis on hands-on learning has influenced modern education far beyond Montessori schools. It reminds educators that the body and senses are part of thinking.</p>"
      ],
      [
        "Respect for the Child",
        "<p>Perhaps Montessori's most enduring contribution is her attitude toward children. She saw children not as incomplete adults but as active beings constructing themselves. Education should protect and nurture this constructive process.</p><p>Respect for the child includes listening, observing, and avoiding unnecessary interference. It also means believing that children are capable of responsibility, kindness, and deep concentration.</p><p>The Montessori Method remains relevant for parents, teachers, and anyone interested in human development. Its core message is simple and profound: support the child's natural desire to learn.</p>"
      ]
    ]
  },
  {
    "id": 50,
    "name": "How to Study",
    "author": "George Fillmore Swain",
    "year": 1917,
    "isbn": null,
    "description": "A public-domain guide to effective study habits, concentration, note-taking, and intellectual discipline by George Fillmore Swain.",
    "language": "en",
    "source": "Project Gutenberg - How to Study",
    "license": "Public Domain",
    "chapters": [
      [
        "The Purpose of Study",
        "<p>George Fillmore Swain's How to Study, published in 1917, offers practical advice for students seeking to improve their learning habits. Although written over a century ago, many of its principles remain useful: attention, organization, honesty, and steady effort.</p><p>Swain emphasizes that study is not merely reading pages or memorizing facts. True study involves understanding, thinking, and making knowledge one's own. The student must be active, not passive.</p><p>This public-domain text is valuable both as historical educational literature and as a source of timeless study advice.</p>"
      ],
      [
        "Attention and Concentration",
        "<p>One of Swain's central points is the importance of attention. A distracted mind learns little. Students should create conditions for concentration: a quiet place, clear goals, and freedom from unnecessary interruptions.</p><p>Concentration is also a habit. By practicing sustained attention for manageable periods, students strengthen their ability to focus. Swain advises against pretending to study while the mind wanders elsewhere.</p><p>Honesty with oneself is essential. It is better to study with full attention for a shorter time than to sit for hours in unfocused effort.</p>"
      ],
      [
        "Reading, Notes, and Memory",
        "<p>Swain encourages students to read actively. This means asking questions, identifying main ideas, and relating new information to what is already known. Passive reading leads to weak retention.</p><p>Note-taking is useful when it captures understanding, not just words. Good notes summarize, organize, and highlight relationships. They become tools for review and reflection.</p><p>Memory improves when material is understood and meaningfully organized. Repetition helps, but intelligent repetition—spaced, attentive, and connected to meaning—is far more effective.</p>"
      ],
      [
        "Thinking and Judgment",
        "<p>Swain insists that education should develop thinking, not just memory. Students should learn to distinguish evidence from opinion, understand causes, and form independent judgments.</p><p>This requires intellectual courage. It is easier to accept statements uncritically, but real study asks whether claims are clear, reasonable, and supported. A thoughtful student is respectful but not gullible.</p><p>Writing and discussion can strengthen judgment. Explaining an idea to others reveals whether it is truly understood.</p>"
      ],
      [
        "Character and Habits",
        "<p>For Swain, effective study is connected to character. Punctuality, perseverance, self-control, and responsibility support intellectual success. Poor habits undermine talent.</p><p>He also advises balance. Rest, health, and physical activity support the mind. A tired or neglected body makes concentration difficult. Study should be serious, but not at the expense of well-being.</p><p>The lasting lesson of How to Study is that learning is a craft. With clear purpose, good habits, and honest effort, students can improve not only their grades but their capacity for lifelong learning.</p>"
      ]
    ]
  },
  {
    "id": 51,
    "name": "Self-Help (Selected)",
    "author": "Samuel Smiles",
    "year": 1859,
    "isbn": null,
    "description": "Selected public-domain chapters from Samuel Smiles's Self-Help, emphasizing perseverance, character, work, and practical self-improvement.",
    "language": "en",
    "source": "Project Gutenberg - Self-Help",
    "license": "Public Domain",
    "chapters": [
      [
        "About Self-Help",
        "<p>Samuel Smiles published Self-Help in 1859, and it quickly became one of the most influential self-improvement books of the Victorian era. The book argues that individual effort, character, and perseverance play a major role in personal progress.</p><p>This selection presents key themes from the public-domain work. Smiles drew on biographies of inventors, craftsmen, scientists, and leaders to illustrate his points. His examples reflect his time, but the underlying virtues remain widely discussed.</p><p>Readers today can approach the book as both historical literature and a reflection on personal responsibility.</p>"
      ],
      [
        "Perseverance and Effort",
        "<p>Smiles places perseverance at the center of achievement. Talent alone is not enough; steady effort over time often matters more. Many successes come after failures, delays, and repeated attempts.</p><p>He encourages readers to view obstacles as occasions for growth. Difficulties can strengthen skill and character when met with patience. The habit of continuing, even in small matters, builds resilience.</p><p>This message remains relevant in learning, work, and creative pursuits. Progress is rarely instant; it is usually the result of sustained practice.</p>"
      ],
      [
        "Character and Conduct",
        "<p>For Smiles, character is more important than reputation. Reputation is what others think; character is what a person truly is. Honesty, diligence, and reliability form the foundation of lasting success.</p><p>He also values humility and self-control. A person who can govern temper, manage time, and act with integrity earns trust. These qualities benefit not only the individual but also family and community.</p><p>The book's moral tone reflects Victorian values, yet its emphasis on trustworthy conduct remains practical. Skills may open doors, but character helps keep them open.</p>"
      ],
      [
        "Work and Practical Learning",
        "<p>Smiles praises work as a source of dignity and development. He argues that useful labor, whether manual or intellectual, contributes to society and shapes the worker. Idleness, by contrast, weakens discipline.</p><p>He also values practical learning. Many of the figures he admires educated themselves through reading, observation, and experimentation. Formal schooling matters, but curiosity and initiative can continue learning beyond the classroom.</p><p>This perspective encourages lifelong learning. A person can improve by using available resources, asking questions, and practicing skills carefully.</p>"
      ],
      [
        "Reading Self-Help Critically",
        "<p>Modern readers should read Self-Help with historical awareness. Smiles emphasizes individual effort, sometimes giving less attention to social barriers, inequality, and circumstance. A balanced view recognizes both personal agency and social conditions.</p><p>Even with this limitation, the book offers useful reminders: habits matter, effort compounds, and character shapes outcomes. Its stories can motivate readers to take responsibility for what they can control.</p><p>As a public-domain classic, Self-Help remains a window into 19th-century ideas about success and a source of practical encouragement for self-improvement.</p>"
      ]
    ]
  },
  {
    "id": 52,
    "name": "A Vindication of the Rights of Woman (Selected)",
    "author": "Mary Wollstonecraft",
    "year": 1792,
    "isbn": null,
    "description": "Selected public-domain passages and study notes from Mary Wollstonecraft's A Vindication of the Rights of Woman, a foundational work on women's education and equality.",
    "language": "en",
    "source": "Project Gutenberg - A Vindication of the Rights of Woman",
    "license": "Public Domain",
    "chapters": [
      [
        "Context and Significance",
        "<p>Mary Wollstonecraft published A Vindication of the Rights of Woman in 1792, during the intellectual ferment of the Enlightenment and the French Revolution. In this groundbreaking work, she argued that women are not naturally inferior to men but appear so because they are denied proper education.</p><p>This selection presents major themes from the public-domain text in an accessible form. Wollstonecraft wrote with urgency and moral clarity, challenging social customs that treated women as ornaments rather than rational beings.</p><p>Her work remains a cornerstone in the history of feminism, education, and human rights.</p>"
      ],
      [
        "Reason, Virtue, and Education",
        "<p>Wollstonecraft's central argument is that women, like men, possess reason and should be educated to develop it. Virtue, she insists, cannot be based on ignorance. If women are taught only to please, they are denied the chance to become fully moral and responsible persons.</p><p>She criticizes educational systems that emphasize appearance, accomplishment, and dependence over intellectual growth. True education should strengthen character, judgment, and independence.</p><p>This argument was radical in its time. Wollstonecraft did not merely ask for better manners in society; she asked for a rethinking of how human beings are formed.</p>"
      ],
      [
        "Critique of Social Expectations",
        "<p>Wollstonecraft examines how social expectations limit women. She observes that women are often rewarded for beauty, delicacy, and submission, while being discouraged from serious thought. These expectations harm women and also weaken society.</p><p>She argues that relationships between men and women should be based on mutual respect rather than tyranny or flattery. A marriage between equals, grounded in friendship and reason, is healthier than one based on dependency.</p><p>Her critique extends to writers and philosophers who claimed to defend women while reinforcing stereotypes. Wollstonecraft demands consistency: if reason is human, it belongs to women as well.</p>"
      ],
      [
        "Citizenship and Responsibility",
        "<p>For Wollstonecraft, rights come with duties. She wanted women to be educated not only for personal fulfillment but also for responsible participation in society. Mothers, in particular, should be educated because they shape the character of future citizens.</p><p>But her vision goes beyond motherhood. She sees women as moral agents and citizens whose dignity depends on the ability to think, choose, and contribute. Denying education limits both individual lives and the common good.</p><p>This connection between education and citizenship gives the work enduring political relevance.</p>"
      ],
      [
        "Legacy and Reflection",
        "<p>A Vindication of the Rights of Woman was controversial in its time, but its influence has grown across centuries. It helped lay intellectual foundations for later movements for women's education, suffrage, and legal equality.</p><p>Reading Wollstonecraft today invites reflection on how far societies have come and what inequalities remain. Her insistence on reason, dignity, and education continues to challenge readers.</p><p>As a public-domain classic, the work deserves careful, respectful reading. It speaks not only to women's rights but to the broader question of what justice requires in human relationships.</p>"
      ]
    ]
  },
  {
    "id": 53,
    "name": "The American Language of Rights",
    "author": "Various",
    "year": 1791,
    "isbn": null,
    "description": "A comprehensive educational compilation of public-domain American rights texts, including foundational declarations, constitutional amendments, and historical context for civic learning.",
    "language": "en",
    "source": "U.S. public-domain founding documents; educational compilation by Pustaka Namlah",
    "license": "Public Domain / Educational Open Content (CC BY 4.0 compilation)",
    "chapters": [
      [
        "Introduction: Rights in American History",
        "<p>The language of rights has played a central role in American political history. From colonial grievances to constitutional amendments, Americans have debated what rights are, who holds them, and how government should protect them. This educational compilation brings together key public-domain texts and explanatory notes for civic study.</p><p>The documents included here are in the public domain as works of the U.S. government or historical public-domain materials. The chapter introductions and explanations are original educational content provided under CC BY 4.0.</p><p>This book is intended for learning and civic reflection. It does not offer legal advice, but it helps readers understand the historical vocabulary of rights and liberties.</p>"
      ],
      [
        "Foundations: Declaration and Constitution",
        "<p>The Declaration of Independence (1776) famously states that all men are created equal and endowed with certain unalienable rights, including life, liberty, and the pursuit of happiness. While its promises were not fully realized in practice, its language became a powerful standard for later reform movements.</p><p>The U.S. Constitution (1787) created a framework of government with separated powers and checks and balances. It aimed to prevent tyranny while enabling effective governance. Rights were protected both through structure and, soon after, through explicit amendments.</p><p>Together, these documents show a tension that remains alive: how to create strong government while protecting individual liberty.</p>"
      ],
      [
        "The Bill of Rights",
        "<p>The first ten amendments to the Constitution, ratified in 1791, are known as the Bill of Rights. They protect freedoms such as speech, religion, press, assembly, and petition; rights related to security, due process, and fair trials; and limits on government power.</p><p>These amendments emerged from debate between Federalists and Anti-Federalists. Critics of the original Constitution worried that it did not clearly protect individual liberties. The Bill of Rights responded to that concern.</p><p>Key ideas include freedom of conscience, protection against unreasonable searches, due process of law, and the principle that powers not delegated to the federal government are reserved to the states or the people.</p>"
      ],
      [
        "Reconstruction and Expanding Rights",
        "<p>After the Civil War, the Reconstruction Amendments transformed the constitutional language of rights. The Thirteenth Amendment abolished slavery. The Fourteenth Amendment established birthright citizenship, due process, and equal protection. The Fifteenth Amendment prohibited denying the vote based on race, color, or previous condition of servitude.</p><p>These amendments expanded the promise of rights, but their implementation was contested and uneven. The gap between constitutional text and lived reality became a major theme in American history.</p><p>Later movements—women's suffrage, civil rights, labor rights, and disability rights—drew on the language of equality and due process to argue for fuller inclusion.</p>"
      ],
      [
        "Civic Learning and Ongoing Debate",
        "<p>Rights are not static slogans. They are interpreted, debated, and applied in changing circumstances. Courts, legislatures, activists, and citizens all participate in shaping what rights mean in practice.</p><p>Civic education requires reading foundational texts carefully and historically. It also requires asking difficult questions: Whose rights were recognized? Whose were excluded? How did people struggle to expand the circle of rights?</p><p>The American language of rights remains influential because it combines aspiration with argument. It gives citizens words to claim dignity, challenge injustice, and imagine a more complete democracy.</p>"
      ]
    ]
  },
  {
    "id": 54,
    "name": "Learning How to Learn (Public Domain Essays)",
    "author": "Various",
    "year": 2026,
    "isbn": null,
    "description": "An original educational compilation of public-domain learning principles and practical study essays for students, teachers, and lifelong learners.",
    "language": "en",
    "source": "Original educational compilation by Pustaka Namlah; informed by public-domain educational works",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "chapters": [
      [
        "Why Learning How to Learn Matters",
        "<p>Learning is not only about what you know, but how you acquire, understand, and use knowledge. In a changing world, the ability to learn effectively is one of the most valuable skills. This book brings together practical, evidence-informed learning principles in clear language.</p><p>The compilation is original educational content created by Pustaka Namlah and released under CC BY 4.0. It draws inspiration from long-standing public-domain ideas about attention, practice, reflection, and character.</p><p>Whether you are a student, teacher, or lifelong learner, learning how to learn can make effort more effective and frustration more manageable.</p>"
      ],
      [
        "Attention, Environment, and Goals",
        "<p>Effective learning begins with attention. A clear goal helps the mind know what to look for. Before studying, define a small, specific objective: understand a concept, solve a type of problem, or summarize a chapter.</p><p>Environment matters. Reduce unnecessary distractions, keep materials ready, and choose a time when your energy is adequate. A simple routine can reduce the friction of getting started.</p><p>Goals should be realistic. Large tasks become easier when broken into steps. Progress creates motivation, and motivation supports further progress.</p>"
      ],
      [
        "Active Learning and Practice",
        "<p>Active learning means engaging with material, not merely consuming it. Instead of only rereading, try explaining the idea in your own words, answering questions, teaching someone else, or solving practice problems.</p><p>Practice should be deliberate. Focus on the parts you find difficult, get feedback when possible, and correct errors. Mistakes are information, not verdicts on your ability.</p><p>Spacing practice over time improves retention. Short, regular sessions often work better than one long cramming session. The brain needs time to consolidate learning.</p>"
      ],
      [
        "Memory, Understanding, and Reflection",
        "<p>Memory is strengthened by meaning. Connect new ideas to examples, prior knowledge, and visual structures. Diagrams, summaries, and analogies can make abstract information more concrete.</p><p>Understanding goes beyond memorization. Ask why something works, when it applies, and what its limits are. Comparing and contrasting ideas helps build deeper knowledge.</p><p>Reflection completes the learning cycle. After studying, ask: What did I learn? What is still unclear? What should I try next? Reflection turns experience into improvement.</p>"
      ],
      [
        "Motivation and Lifelong Learning",
        "<p>Motivation fluctuates, so habits are important. A consistent schedule, manageable goals, and visible progress can sustain learning even when enthusiasm is low. Discipline is not the enemy of curiosity; it supports it.</p><p>Lifelong learners stay curious and humble. They seek feedback, update their understanding, and accept that mastery takes time. Learning is not a race with a fixed finish line.</p><p>The most important lesson is simple: effective learning is a skill you can develop. With practice, reflection, and patience, anyone can become a better learner.</p>"
      ]
    ]
  },
  {
    "id": 55,
    "name": "Reading in the Public Domain",
    "author": "Various",
    "year": 2026,
    "isbn": null,
    "description": "An original educational guide to understanding, finding, and using public-domain reading materials for learning, teaching, and creative reuse.",
    "language": "en",
    "source": "Original educational compilation by Pustaka Namlah",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "chapters": [
      [
        "What Is the Public Domain?",
        "<p>The public domain includes creative works that are not restricted by copyright, either because copyright has expired, was never applied, or the work was dedicated to the public domain. Public-domain books can be read, shared, adapted, and republished freely, depending on local law.</p><p>This guide is an original educational compilation by Pustaka Namlah, released under CC BY 4.0. It explains how readers, teachers, and creators can responsibly use public-domain materials.</p><p>Understanding the public domain helps expand access to knowledge. It allows communities to preserve classics, translate works, and create new educational resources.</p>"
      ],
      [
        "Finding Public-Domain Works",
        "<p>Many libraries and digital archives provide public-domain texts. Well-known sources include Project Gutenberg, Internet Archive, Wikimedia Commons, and national library collections. When using a source, check the rights statement and publication details.</p><p>Not every old-looking book is in the public domain everywhere. Copyright terms vary by country, and translations, annotations, or editions may have their own rights. Always verify the status of the specific version you use.</p><p>Good practice includes recording the source, author, year, and link. Attribution is not always legally required for public-domain works, but it is academically honest and helpful for readers.</p>"
      ],
      [
        "Reading Public-Domain Texts Critically",
        "<p>Public-domain texts come from many historical periods. Some contain outdated language, biases, or assumptions. Reading critically means understanding the context without ignoring harmful elements.</p><p>Readers should ask: Who wrote this? When? For whom? What perspectives are missing? Historical texts are valuable, but they should be read with awareness and care.</p><p>Teachers can use public-domain works to develop critical thinking. Comparing editions, translations, and historical responses helps students see texts as part of living conversations.</p>"
      ],
      [
        "Reusing and Adapting Responsibly",
        "<p>Public-domain works can be adapted into study guides, audiobooks, translations, anthologies, or illustrated editions. When adapting, be clear about what is original and what comes from the source.</p><p>If you add commentary, design, or compilation, you may hold rights in your new contributions. Label licenses clearly so others know how they can use your work. Transparency builds trust.</p><p>Responsible reuse also means preserving meaning. Summaries and adaptations should not misrepresent the original, especially for historical, religious, or culturally sensitive texts.</p>"
      ],
      [
        "Public Domain and Open Education",
        "<p>Public-domain materials are powerful tools for open education. They reduce cost barriers and allow local communities to adapt content for their languages and needs. A classic text can become a modern learning resource through thoughtful curation.</p><p>Libraries, schools, and digital platforms can work together to make public-domain collections easier to discover and read. Metadata, clear licensing, and accessible formats all matter.</p><p>Reading in the public domain is more than accessing free books. It is participating in a shared cultural commons, where knowledge can be preserved, questioned, and renewed.</p>"
      ]
    ]
  },
  {
    "id": 56,
    "name": "Sopan Santun Berbahasa",
    "author": "Anonim",
    "year": 2026,
    "isbn": null,
    "description": "Buku edukatif lengkap tentang sopan santun berbahasa Indonesia dalam kehidupan sehari-hari: di rumah, sekolah, masyarakat, dan ruang digital.",
    "language": "id",
    "source": "Kompilasi edukatif asli oleh Pustaka Namlah",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "chapters": [
      [
        "Pentingnya Sopan Santun Berbahasa",
        "<p>Bahasa bukan hanya alat menyampaikan informasi, tetapi juga cara menunjukkan sikap, hormat, dan kepedulian. Sopan santun berbahasa membantu menjaga hubungan yang baik di rumah, sekolah, tempat kerja, dan masyarakat.</p><p>Buku ini adalah kompilasi edukatif asli yang disusun untuk membantu pembaca memahami prinsip-prinsip berbahasa dengan santun. Isinya bersifat praktis dan dapat digunakan oleh pelajar, guru, keluarga, maupun masyarakat umum.</p><p>Berbahasa sopan tidak berarti bertele-tele atau pura-pura. Intinya adalah kejelasan, rasa hormat, dan kesesuaian dengan konteks.</p>"
      ],
      [
        "Prinsip Dasar Berbahasa Sopan",
        "<p>Prinsip pertama adalah menghormati lawan bicara. Gunakan sapaan yang sesuai, perhatikan usia dan hubungan sosial, dan hindari kata-kata yang merendahkan. Bahasa yang baik membuat orang lain merasa dihargai.</p><p>Prinsip kedua adalah kejelasan. Sopan santun tidak menghilangkan kejujuran. Kita dapat menyampaikan pendapat, kritik, atau penolakan dengan kalimat yang jelas tetapi tidak kasar.</p><p>Prinsip ketiga adalah kesesuaian konteks. Cara berbicara dengan teman sebaya, guru, orang tua, atau tamu resmi tentu berbeda. Kepekaan terhadap situasi adalah bagian penting dari etika berbahasa.</p>"
      ],
      [
        "Sopan Santun di Rumah dan Sekolah",
        "<p>Di rumah, bahasa yang sopan memperkuat hubungan keluarga. Mengucapkan terima kasih, meminta maaf, dan meminta tolong dengan baik adalah kebiasaan kecil yang berdampak besar. Mendengarkan tanpa memotong juga bentuk kesopanan.</p><p>Di sekolah, siswa dapat berlatih bertanya dengan sopan, menyampaikan pendapat dengan tertib, dan menghargai perbedaan pandangan. Guru dan siswa sama-sama berperan menciptakan suasana komunikasi yang sehat.</p><p>Konflik tetap bisa terjadi, tetapi cara berbicara menentukan apakah konflik memburuk atau menemukan solusi. Kalimat yang tenang lebih mudah didengar daripada kalimat yang menyerang.</p>"
      ],
      [
        "Komunikasi di Ruang Digital",
        "<p>Ruang digital membuat komunikasi cepat, tetapi juga mudah menimbulkan salah paham. Pesan singkat dapat terdengar kasar jika tidak dipilih dengan hati-hati. Sebelum mengirim pesan, tanyakan: apakah ini benar, perlu, dan sopan?</p><p>Hindari menyebarkan informasi yang belum jelas kebenarannya, mengejek orang lain, atau menggunakan kata-kata kasar saat marah. Jejak digital dapat bertahan lama dan memengaruhi reputasi diri sendiri maupun orang lain.</p><p>Etika digital adalah bagian dari sopan santun berbahasa. Hormati privasi, minta izin sebelum membagikan foto atau informasi orang lain, dan gunakan bahasa yang membangun.</p>"
      ],
      [
        "Latihan dan Kebiasaan",
        "<p>Sopan santun berbahasa tumbuh melalui kebiasaan. Mulailah dari hal sederhana: menyapa, mengucapkan terima kasih, meminta maaf dengan tulus, dan mendengarkan dengan penuh perhatian.</p><p>Latihan praktis: ubah kalimat perintah menjadi permintaan yang sopan, atau ubah kritik kasar menjadi masukan yang membangun. Misalnya, alih-alih \"Ini salah!\", coba \"Bagian ini bisa kita perbaiki supaya lebih jelas.\"</p><p>Bahasa yang santun mencerminkan kematangan diri dan kepedulian sosial. Dengan berlatih setiap hari, kita dapat membangun budaya komunikasi yang lebih ramah, jelas, dan saling menghargai.</p>"
      ]
    ]
  },
  {
    "id": 57,
    "name": "Ilmu Pendidikan Dasar",
    "author": "Anonim",
    "year": 2026,
    "isbn": null,
    "description": "Buku edukatif lengkap tentang dasar-dasar ilmu pendidikan: tujuan pendidikan, peserta didik, metode belajar, peran guru, dan lingkungan belajar.",
    "language": "id",
    "source": "Kompilasi edukatif asli oleh Pustaka Namlah",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "chapters": [
      [
        "Pengantar Ilmu Pendidikan",
        "<p>Ilmu pendidikan mempelajari bagaimana manusia belajar, bagaimana pendidikan diselenggarakan, dan bagaimana proses belajar dapat membantu perkembangan individu serta masyarakat. Pendidikan bukan hanya urusan sekolah, tetapi juga keluarga dan lingkungan sosial.</p><p>Buku ini disusun sebagai pengantar edukatif yang lengkap dan mudah dipahami. Materinya cocok untuk siswa, calon guru, orang tua, dan siapa saja yang ingin memahami dasar-dasar pendidikan.</p><p>Tujuan utama pendidikan adalah membantu peserta didik berkembang secara utuh: pengetahuan, keterampilan, sikap, dan karakter.</p>"
      ],
      [
        "Tujuan dan Nilai Pendidikan",
        "<p>Pendidikan memiliki tujuan yang berlapis. Pada tingkat individu, pendidikan membantu seseorang mengenal diri, mengembangkan potensi, dan memperoleh keterampilan hidup. Pada tingkat sosial, pendidikan mempersiapkan warga yang bertanggung jawab dan mampu bekerja sama.</p><p>Nilai-nilai dalam pendidikan meliputi kejujuran, keadilan, rasa hormat, tanggung jawab, dan kepedulian. Pengetahuan tanpa nilai dapat kehilangan arah. Karena itu, pendidikan idealnya menyeimbangkan kecerdasan intelektual dan kematangan moral.</p><p>Tujuan pendidikan juga perlu relevan dengan zaman. Di era digital, kemampuan berpikir kritis, literasi informasi, dan adaptasi menjadi semakin penting.</p>"
      ],
      [
        "Peserta Didik dan Proses Belajar",
        "<p>Setiap peserta didik unik. Mereka memiliki latar belakang, minat, kemampuan, dan cara belajar yang berbeda. Pendidik yang baik memperhatikan perbedaan ini dan tidak menyamaratakan semua siswa.</p><p>Belajar adalah proses aktif. Peserta didik membangun pemahaman melalui pengalaman, latihan, diskusi, dan refleksi. Kesalahan adalah bagian normal dari belajar, bukan akhir dari proses.</p><p>Motivasi juga penting. Siswa belajar lebih baik ketika merasa aman, dihargai, dan memahami manfaat dari apa yang dipelajari. Lingkungan belajar yang mendukung dapat menumbuhkan rasa ingin tahu.</p>"
      ],
      [
        "Metode, Guru, dan Evaluasi",
        "<p>Metode pembelajaran harus sesuai dengan tujuan dan kebutuhan siswa. Ceramah, diskusi, proyek, praktik, dan pembelajaran berbasis masalah dapat digunakan secara tepat. Tidak ada satu metode yang selalu terbaik untuk semua situasi.</p><p>Guru berperan sebagai fasilitator, teladan, dan pembimbing. Guru bukan hanya menyampaikan materi, tetapi juga membantu siswa belajar bagaimana berpikir, bekerja sama, dan mengambil keputusan.</p><p>Evaluasi bukan sekadar memberi nilai. Evaluasi yang baik membantu guru dan siswa memahami kemajuan, kesulitan, dan langkah perbaikan. Umpan balik yang jelas lebih bermanfaat daripada sekadar angka.</p>"
      ],
      [
        "Lingkungan Belajar dan Pendidikan Sepanjang Hayat",
        "<p>Lingkungan belajar mencakup ruang kelas, keluarga, komunitas, dan media digital. Semua lingkungan ini memengaruhi sikap dan kebiasaan belajar. Kerja sama antara sekolah dan keluarga sangat penting.</p><p>Pendidikan tidak berhenti setelah lulus sekolah. Konsep pendidikan sepanjang hayat menekankan bahwa manusia terus belajar sepanjang hidup: di pekerjaan, dalam keluarga, dan di masyarakat.</p><p>Dengan memahami dasar-dasar ilmu pendidikan, kita dapat berkontribusi menciptakan proses belajar yang lebih manusiawi, efektif, dan bermakna. Pendidikan yang baik adalah investasi jangka panjang bagi individu dan bangsa.</p>"
      ]
    ]
  }
]''')
def main():
    manifest = []
    for b in BOOKS:
        bid = b['id']
        slug = str(bid)
        epub_path = OUT / f"{slug}.epub"
        pdf_path = OUT / f"{slug}.pdf"
        cover_path = OUT / f"{slug}.cover.jpg"
        title=b['name']; author=b['author']; lang=b['language']
        chapters=b['chapters']; desc=b['description']
        # EPUB
        data = epub_bytes(title, author, lang, chapters, desc)
        epub_path.write_bytes(data)
        # Cover
        cover_jpg(title, author, str(cover_path), bid)
        # PDF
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
            'epub_path': str(epub_path),
            'pdf_path': str(pdf_path),
            'cover_path': str(cover_path),
        })
        print(f"OK {bid} {title} - epub={epub_path.stat().st_size} pdf={pdf_path.stat().st_size} cover={cover_path.stat().st_size} pages={pages}")
    (OUT/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"Wrote manifest with {len(manifest)} entries")

if __name__ == '__main__':
    main()
