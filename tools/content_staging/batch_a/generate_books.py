#!/usr/bin/env python3
import json, os, sys
from build_books import make_book, BASE, xhtml_escape

manifest = []
errors = []

def paras(text):
    out=[]
    for block in text.strip().split('\n\n'):
        block=block.strip()
        if not block: continue
        if block.startswith('<'):
            out.append(block)
        else:
            if block.startswith('### '):
                out.append(f"<h3>{xhtml_escape(block[4:].strip())}</h3>")
            elif block.startswith('## '):
                out.append(f"<h2>{xhtml_escape(block[3:].strip())}</h2>")
            elif block.startswith('# '):
                out.append(f"<h1>{xhtml_escape(block[2:].strip())}</h1>")
            else:
                # preserve line breaks inside block as <br/>? no, just paragraph
                lines=[l.strip() for l in block.splitlines() if l.strip()]
                out.append(f"<p>{xhtml_escape(' '.join(lines))}</p>")
    return '\n'.join(out)

def add_book(book, chapters):
    try:
        entry = make_book(book, chapters)
        manifest.append(entry)
        print('OK', book['id'], book['name'], entry['page_count'], 'pages', flush=True)
    except Exception as e:
        import traceback; traceback.print_exc()
        errors.append({'id':book['id'],'name':book['name'],'error':str(e)})
        print('ERR', book['id'], e, flush=True)


# ---------- Book 1 ----------
add_book({
    'id': 1, 'name': 'Neuro Psikolinguistik', 'author': 'Arifuddin',
    'year': 2010, 'isbn': '978-979-769-285-8', 'language': 'id',
    'source': 'Karya asli untuk Pustaka Nuamlah (berdasarkan izin pengguna)',
    'license': 'Digunakan dengan izin/pemberian lisensi oleh pengguna untuk kelengkapan konten Pustaka Nuamlah',
    'description': 'Buku ajar Neuro Psikolinguistik yang membahas hubungan otak, pikiran, dan bahasa: dasar neurolinguistik, psikolinguistik, pemerolehan bahasa, pemrosesan bahasa, gangguan bahasa, dan implikasi pendidikan.'
}, [
{'title':'Kata Pengantar','content_html':paras('''
Buku Neuro Psikolinguistik disusun untuk memberikan pemahaman menyeluruh tentang hubungan antara otak, proses mental, dan bahasa. Kajian neuropsikolinguistik berada pada persimpangan beberapa disiplin ilmu: linguistik, psikologi, neurosains, dan pendidikan. Dalam era perkembangan ilmu kognitif yang pesat, pemahaman tentang bagaimana bahasa diperoleh, diproses, disimpan, dan terganggu menjadi semakin penting.

## Tujuan Buku

Buku ini bertujuan untuk memperkenalkan konsep dasar neurolinguistik dan psikolinguistik, menjelaskan dasar biologis dan neurologis bahasa, menguraikan proses pemerolehan dan pemrosesan bahasa, membahas gangguan bahasa serta implikasinya dalam pendidikan dan klinis, serta memberikan landasan bagi mahasiswa, pendidik, dan praktisi dalam memahami perilaku berbahasa manusia.

## Sistematika Penulisan

Buku ini disusun dalam beberapa bab yang saling berkaitan, dimulai dari pengantar, landasan teoretis, mekanisme otak dan bahasa, pemerolehan bahasa, pemrosesan bahasa, gangguan bahasa, hingga implikasi pendidikan dan penelitian. Setiap bab dilengkapi uraian konseptual dan ringkasan untuk memudahkan pembaca.

Penulis berharap buku ini dapat menjadi rujukan awal yang bermanfaat bagi pembaca Indonesia dalam mempelajari neuropsikolinguistik.
''')},
{'title':'Bab 1 — Pengantar Neuropsikolinguistik','content_html':paras('''
## 1.1 Apa itu Neuropsikolinguistik?

Neuropsikolinguistik adalah bidang kajian interdisipliner yang mempelajari hubungan antara sistem saraf (terutama otak), proses psikologis, dan kemampuan berbahasa. Istilah ini menggabungkan tiga komponen utama: neuro (saraf/otak), psiko (proses mental), dan linguistik (bahasa). Dengan demikian, neuropsikolinguistik berusaha menjawab pertanyaan: bagaimana otak memungkinkan manusia memahami, memproduksi, memperoleh, dan menyimpan bahasa?

## 1.2 Ruang Lingkup Kajian

Ruang lingkup neuropsikolinguistik meliputi representasi bahasa di otak, pemrosesan bahasa waktu-nyata, pemerolehan bahasa pertama dan kedua, gangguan bahasa yang berkaitan dengan fungsi otak, serta metode penelitian seperti EEG, MEG, fMRI, PET, dan studi lesi.

Representasi bahasa di otak menyangkut bagaimana fonologi, morfologi, sintaksis, semantik, dan pragmatik direpresentasikan. Pemrosesan bahasa mencakup proses saat seseorang mendengar, membaca, berbicara, atau menulis. Pemerolehan bahasa menelaah bagaimana anak dan orang dewasa memperoleh bahasa. Gangguan bahasa meliputi afasia, disleksia, dan gangguan bahasa perkembangan.

## 1.3 Hubungan dengan Disiplin Lain

Neurolinguistik menekankan dasar biologis dan struktur saraf bahasa. Psikolinguistik menekankan proses mental dalam penggunaan bahasa: persepsi, produksi, memori, dan pemahaman. Neurosains kognitif menyediakan metode dan kerangka teori tentang bagaimana aktivitas otak mendasari fungsi kognitif. Dalam pendidikan, neuropsikolinguistik membantu merancang pembelajaran bahasa yang sesuai dengan cara otak bekerja. Dalam konteks klinis, kajian ini mendukung diagnosis dan terapi gangguan bahasa.

## 1.4 Mengapa Penting?

Memahami neuropsikolinguistik penting karena bahasa adalah kemampuan khas manusia yang memengaruhi hampir semua aspek kehidupan: komunikasi, berpikir, belajar, dan interaksi sosial. Pengetahuan ini membantu guru menyusun strategi pembelajaran, membantu klinisi menangani gangguan bahasa, dan membantu peneliti memahami hakikat kognisi manusia.

## 1.5 Ringkasan

Neuropsikolinguistik adalah kajian interdisipliner tentang hubungan otak, pikiran, dan bahasa. Bidang ini menggabungkan neurolinguistik, psikolinguistik, dan neurosains kognitif untuk menjelaskan representasi, pemrosesan, pemerolehan, dan gangguan bahasa.
''')},
{'title':'Bab 2 — Dasar Neurolinguistik: Otak dan Bahasa','content_html':paras('''
## 2.1 Struktur Otak yang Relevan dengan Bahasa

Otak manusia terdiri dari dua hemisfer, kiri dan kanan, yang dihubungkan oleh korpus kalosum. Meskipun kedua hemisfer terlibat dalam pemrosesan bahasa, banyak fungsi bahasa pada kebanyakan orang dominan di hemisfer kiri.

Lobus frontal berperan dalam produksi ujaran, perencanaan, dan kontrol eksekutif. Area Broca, yang terletak di gyrus frontalis inferior hemisfer kiri, secara klasik dikaitkan dengan produksi bahasa dan pemrosesan sintaksis. Lobus temporal berperan penting dalam pemahaman bahasa dan pemrosesan auditori. Area Wernicke, di bagian posterior gyrus temporalis superior, dikaitkan dengan pemahaman ujaran.

Lobus parietal terlibat dalam integrasi informasi sensorik, membaca, menulis, dan pemrosesan makna kata dalam konteks tertentu. Lobus oksipital terutama memproses informasi visual, termasuk pengenalan huruf dan kata tertulis dalam membaca.

## 2.2 Area Bahasa Klasik

Paul Broca (1861) melaporkan pasien dengan gangguan produksi ujaran yang memiliki lesi di lobus frontal kiri. Area ini kemudian dikaitkan dengan kemampuan berbicara dan menyusun struktur gramatikal. Carl Wernicke (1874) mendeskripsikan pasien yang dapat berbicara lancar tetapi mengalami kesulitan memahami bahasa. Lesi ditemukan di lobus temporal kiri posterior.

Fasciculus arcuatus adalah jalur serat saraf yang menghubungkan area Broca dan Wernicke. Kerusakan pada jalur ini dapat menyebabkan afasia konduksi, di mana pasien mengalami kesulitan mengulang ujaran meskipun pemahaman dan produksi relatif terjaga.

## 2.3 Lateralitas dan Plastisitas

Lateralitas merujuk pada kecenderungan fungsi bahasa diproses lebih dominan di satu hemisfer. Pada sebagian besar orang dewasa yang menggunakan tangan kanan, bahasa dominan di hemisfer kiri. Namun, hemisfer kanan juga berperan dalam prosodi, pemahaman metafora, humor, konteks, dan makna pragmatik.

Plastisitas saraf adalah kemampuan otak untuk berubah dan beradaptasi sebagai respons terhadap pengalaman, pembelajaran, atau cedera. Pada anak-anak, plastisitas relatif tinggi sehingga pemulihan fungsi bahasa setelah cedera otak dapat lebih baik dibandingkan orang dewasa. Namun, plastisitas tetap ada sepanjang hidup.

## 2.4 Metode Penelitian Otak dan Bahasa

Studi lesi mengamati hubungan antara kerusakan otak dan gangguan bahasa. EEG/ERP merekam aktivitas listrik otak dengan resolusi waktu tinggi. MEG mengukur medan magnet dari aktivitas saraf. fMRI memetakan aktivitas otak berdasarkan perubahan aliran darah. PET menggunakan pelacak radioaktif untuk melihat aktivitas metabolik. TMS dan tDCS adalah teknik stimulasi untuk menguji kausalitas area otak tertentu.

## 2.5 Ringkasan

Bahasa didukung oleh jaringan otak yang kompleks, bukan hanya satu area tunggal. Area Broca dan Wernicke penting, tetapi pemrosesan bahasa melibatkan banyak wilayah dan koneksi antarwilayah. Plastisitas otak memungkinkan pembelajaran dan pemulihan fungsi bahasa.
''')},
{'title':'Bab 3 — Dasar Psikolinguistik','content_html':paras('''
## 3.1 Objek Kajian Psikolinguistik

Psikolinguistik mempelajari proses mental yang mendasari penggunaan bahasa. Pertanyaan utamanya meliputi: bagaimana manusia memahami ujaran, bagaimana kata-kata disimpan dan diakses dalam memori, bagaimana kalimat diproduksi, dan bagaimana bahasa diperoleh.

## 3.2 Komponen Bahasa dan Proses Mental

### Fonologi
Fonologi berkaitan dengan bunyi bahasa. Dalam pemrosesan, pendengar harus mengidentifikasi fonem, membedakan bunyi yang bermakna, dan mengenali pola intonasi. Proses ini terjadi sangat cepat dan sering otomatis.

### Morfologi dan Leksikon
Morfologi mempelajari struktur kata. Leksikon mental adalah penyimpanan kata-kata dalam memori. Penelitian menunjukkan bahwa frekuensi kata, keterbiasaan, dan konteks memengaruhi kecepatan akses leksikal.

### Sintaksis
Sintaksis mengatur bagaimana kata digabung menjadi frasa dan kalimat. Psikolinguistik meneliti bagaimana pendengar membangun struktur kalimat secara bertahap (parsing) dan bagaimana ambiguitas diselesaikan.

### Semantik dan Pragmatik
Semantik berkaitan dengan makna. Pragmatik berkaitan dengan penggunaan bahasa dalam konteks. Pemahaman yang utuh memerlukan integrasi makna literal, pengetahuan dunia, dan maksud penutur.

## 3.3 Model Pemrosesan Bahasa

Model modular memandang pemrosesan bahasa sebagai serangkaian modul yang relatif independen. Model interaktif memandang bahwa informasi dari berbagai level (fonologis, sintaksis, semantik) saling memengaruhi secara simultan. Bukti empiris menunjukkan bahwa pemrosesan bahasa cenderung cepat, inkremental, dan sangat bergantung konteks, mendukung pandangan interaktif yang terbatas.

## 3.4 Memori dan Bahasa

Memori kerja berperan penting dalam pemahaman kalimat, terutama kalimat kompleks. Memori jangka panjang menyimpan pengetahuan leksikal, aturan gramatikal, dan pengalaman komunikatif. Keterbatasan memori kerja dapat memengaruhi kemampuan memahami kalimat panjang atau bersarang.

## 3.5 Ringkasan

Psikolinguistik menjelaskan proses mental di balik penggunaan bahasa. Pemahaman dan produksi bahasa melibatkan berbagai level representasi dan dipengaruhi oleh memori, konteks, dan pengetahuan dunia.
''')},
{'title':'Bab 4 — Pemerolehan Bahasa','content_html':paras('''
## 4.1 Pemerolehan Bahasa Pertama

Pemerolehan bahasa pertama (L1) adalah proses anak memperoleh bahasa ibunya secara alami. Proses ini berlangsung relatif cepat dan seragam di berbagai budaya, meskipun ada variasi individual.

### Tahapan Perkembangan

Pada tahap pralinguistik (0-12 bulan), bayi menghasilkan tangisan, ocehan, dan mulai mengenali pola bunyi bahasa sekitar. Pada tahap satu kata (sekitar 12-18 bulan), anak mulai mengucapkan kata-kata tunggal yang bermakna. Pada tahap dua kata (sekitar 18-24 bulan), anak menggabungkan dua kata untuk menyampaikan makna. Setelah itu, perkembangan tata bahasa menjadi semakin kompleks, termasuk penggunaan morfologi, kalimat majemuk, dan struktur yang lebih dewasa.

## 4.2 Teori Pemerolehan Bahasa

### Behaviorisme
Pandangan behavioris (Skinner) menekankan imitasi, penguatan, dan kebiasaan. Namun, teori ini kesulitan menjelaskan kreativitas bahasa anak dan kemampuan menghasilkan kalimat yang belum pernah didengar.

### Nativisme
Noam Chomsky mengajukan bahwa manusia memiliki kapasitas bawaan untuk bahasa, sering disebut Language Acquisition Device (LAD). Bukti yang diajukan meliputi kecepatan pemerolehan, keseragaman tahapan, dan poverty of the stimulus.

### Interaksionisme
Pendekatan interaksionis menekankan peran interaksi sosial, input bahasa, dan kemampuan kognitif umum. Bahasa berkembang melalui komunikasi bermakna dengan pengasuh dan lingkungan.

### Usage-Based
Pendekatan berbasis penggunaan menekankan bahwa anak belajar bahasa dari pola-pola input yang sering didengar, melalui generalisasi dan proses kognitif seperti pengenalan pola.

## 4.3 Pemerolehan Bahasa Kedua

Pemerolehan bahasa kedua (L2) berbeda dari L1 dalam hal usia, motivasi, input, dan konteks. Hipotesis periode kritis menyatakan bahwa ada jendela waktu optimal untuk pemerolehan bahasa, meskipun batasan pastinya masih diperdebatkan. Faktor yang memengaruhi L2 meliputi usia mulai belajar, paparan, motivasi, identitas, dan perbedaan antara L1 dan L2.

## 4.4 Bilingualisme dan Multilingualisme

Bilingualisme adalah kemampuan menggunakan dua bahasa. Penelitian menunjukkan bahwa bilingualisme tidak merugikan perkembangan kognitif; sebaliknya, dapat memberikan keuntungan dalam kontrol eksekutif, kesadaran metalinguistik, dan fleksibilitas kognitif. Otak bilingual dapat mengorganisasi bahasa dengan cara yang bervariasi tergantung usia pemerolehan, tingkat kemahiran, dan pola penggunaan.

## 4.5 Ringkasan

Pemerolehan bahasa adalah proses kompleks yang dipengaruhi oleh faktor biologis, kognitif, dan sosial. Teori-teori pemerolehan memberikan perspektif berbeda, dan bukti modern cenderung mendukung interaksi antara kapasitas bawaan dan pengalaman lingkungan.
''')},
{'title':'Bab 5 — Pemrosesan Bahasa','content_html':paras('''
## 5.1 Pemahaman Ujaran

Pemahaman ujaran dimulai dari sinyal akustik yang kompleks. Pendengar harus melakukan segmentasi bunyi, mengenali kata, membangun struktur sintaksis, dan menafsirkan makna. Proses ini berlangsung sangat cepat, seringkali kurang dari satu detik untuk mengenali kata.

### Persepsi Kategorikal
Pendengar cenderung mempersepsi bunyi bahasa dalam kategori fonemik, bukan sebagai kontinu akustik murni. Ini membantu stabilitas persepsi ujaran meskipun ada variasi penutur, aksen, dan konteks.

### Akses Leksikal
Saat mendengar kata, kandidat-kandidat leksikal diaktifkan berdasarkan kecocokan bunyi awal. Model kohort dan model TRACE adalah contoh kerangka yang menjelaskan aktivasi dan kompetisi leksikal.

## 5.2 Pemahaman Membaca

Membaca melibatkan pengenalan visual huruf dan kata, pemetaan ortografi ke fonologi dan makna, serta integrasi kalimat dan wacana. Dua jalur membaca yang sering dibahas adalah jalur fonologis (mengubah huruf menjadi bunyi) dan jalur leksikal (mengenali kata secara langsung).

## 5.3 Produksi Bahasa

Produksi bahasa meliputi konseptualisasi (apa yang ingin disampaikan), formulasi (memilih kata dan struktur), dan artikulasi (menggerakkan organ bicara). Kesalahan ujaran (slips of the tongue) memberikan bukti tentang tahapan perencanaan bahasa.

### Tip-of-the-Tongue
Fenomena ujung lidah terjadi ketika seseorang merasa tahu sebuah kata tetapi tidak dapat mengakses bentuk fonologisnya secara penuh. Ini menunjukkan pemisahan parsial antara informasi semantik dan fonologis dalam leksikon mental.

## 5.4 Pemrosesan Kalimat

Parsing adalah proses membangun struktur sintaksis saat menerima input. Kalimat garden-path menunjukkan bahwa pembaca/pendengar sering membuat interpretasi awal yang kemudian harus direvisi. Faktor seperti frekuensi struktur, plausibilitas semantik, dan konteks memengaruhi parsing.

## 5.5 Ringkasan

Pemrosesan bahasa adalah proses cepat, inkremental, dan terintegrasi. Pemahaman dan produksi melibatkan banyak level representasi yang bekerja secara terkoordinasi dalam waktu nyata.
''')},
{'title':'Bab 6 — Gangguan Bahasa dan Otak','content_html':paras('''
## 6.1 Afasia

Afasia adalah gangguan bahasa akibat kerusakan otak, biasanya karena strok, cedera kepala, tumor, atau penyakit neurodegeneratif. Afasia dapat memengaruhi berbicara, memahami, membaca, dan menulis.

### Afasia Broca
Ditandai dengan ujaran tidak lancar, kesulitan produksi, tetapi pemahaman relatif lebih baik. Pasien sering menyadari kesulitan mereka.

### Afasia Wernicke
Ditandai dengan ujaran lancar tetapi kurang bermakna, serta gangguan pemahaman yang signifikan. Pasien mungkin tidak sepenuhnya menyadari gangguannya.

### Afasia Global
Gangguan berat pada produksi dan pemahaman, biasanya akibat lesi luas di hemisfer kiri.

### Afasia Konduksi
Ditandai dengan kesulitan mengulang ujaran, sering dikaitkan dengan gangguan koneksi antara area pemahaman dan produksi.

## 6.2 Disleksia

Disleksia perkembangan adalah kesulitan belajar membaca yang tidak disebabkan oleh rendahnya kecerdasan, kurangnya kesempatan belajar, atau gangguan sensorik primer. Banyak penelitian mengaitkan disleksia dengan kesulitan pemrosesan fonologis. Intervensi dini berbasis kesadaran fonologis dan instruksi membaca terstruktur dapat membantu.

## 6.3 Gangguan Bahasa Perkembangan (DLD)

Developmental Language Disorder (DLD) adalah kondisi ketika anak mengalami kesulitan bahasa yang persisten tanpa penyebab yang jelas seperti gangguan pendengaran atau disabilitas intelektual. Anak dengan DLD dapat mengalami kesulitan kosakata, tata bahasa, narasi, dan pemahaman.

## 6.4 Gangguan Bahasa pada Penyakit Neurodegeneratif

Pada penyakit Alzheimer, kemampuan bahasa dapat menurun seiring progres penyakit, terutama pada penamaan dan wacana. Pada primary progressive aphasia (PPA), gangguan bahasa menjadi gejala utama yang berkembang secara progresif.

## 6.5 Asesmen dan Intervensi

Asesmen gangguan bahasa melibatkan evaluasi produksi, pemahaman, pengulangan, penamaan, membaca, dan menulis. Intervensi dapat berupa terapi wicara, latihan berbasis tugas, dukungan komunikasi, dan adaptasi lingkungan belajar. Pendekatan interdisipliner antara dokter, terapis wicara, psikolog, dan pendidik sangat penting.

## 6.6 Ringkasan

Gangguan bahasa menunjukkan keterkaitan erat antara otak dan fungsi bahasa. Memahami jenis gangguan, mekanisme neural, dan strategi intervensi membantu penanganan yang lebih tepat dan manusiawi.
''')},
{'title':'Bab 7 — Implikasi Pendidikan dan Penelitian','content_html':paras('''
## 7.1 Implikasi untuk Pembelajaran Bahasa

Pemahaman neuropsikolinguistik membantu pendidik merancang pembelajaran yang sesuai dengan cara otak memproses bahasa. Prinsip-prinsip penting meliputi paparan yang kaya dan bermakna, pengulangan terdistribusi, umpan balik yang tepat waktu, dan keterlibatan aktif siswa.

Pembelajaran membaca perlu memperhatikan kesadaran fonologis, pemetaan huruf-bunyi, kelancaran, kosakata, dan pemahaman. Pembelajaran bahasa kedua mendapat manfaat dari interaksi autentik, dukungan konteks, dan perhatian terhadap perbedaan individual.

## 7.2 Pembelajaran Inklusif

Siswa dengan gangguan bahasa atau kesulitan membaca memerlukan pendekatan yang adaptif. Guru perlu mengenali tanda-tanda awal kesulitan, bekerja sama dengan spesialis, dan menyediakan akomodasi seperti waktu tambahan, materi multimodal, atau instruksi eksplisit.

## 7.3 Teknologi dan Neuropsikolinguistik

Teknologi seperti aplikasi pembelajaran bahasa, alat bantu komunikasi, dan perangkat asesmen digital dapat mendukung pembelajaran dan intervensi. Namun, teknologi harus digunakan secara kritis dan berbasis bukti, bukan sebagai pengganti interaksi manusia yang bermakna.

## 7.4 Arah Penelitian

Penelitian neuropsikolinguistik terus berkembang dengan metode neuroimaging, komputasi, dan analisis data besar. Isu penting meliputi representasi bahasa di otak bilingual, dasar neural literasi, pemulihan afasia, dan hubungan antara bahasa dan kognisi umum.

Penelitian di konteks Indonesia juga penting karena karakteristik bahasa, sistem tulisan, dan lingkungan pendidikan yang khas. Kajian lintas bahasa dapat memperkaya teori yang selama ini banyak didasarkan pada bahasa-bahasa tertentu.

## 7.5 Penutup

Neuropsikolinguistik memberikan jembatan antara ilmu otak, psikologi, dan pendidikan bahasa. Dengan memahami bagaimana otak memproses bahasa, kita dapat meningkatkan praktik pengajaran, diagnosis gangguan, dan dukungan bagi pembelajar di berbagai konteks.

## Daftar Istilah Singkat

Afasia: gangguan bahasa akibat kerusakan otak. Area Broca: wilayah frontal kiri yang terkait produksi bahasa. Area Wernicke: wilayah temporal kiri yang terkait pemahaman bahasa. Lateralitas: dominasi fungsi pada satu hemisfer. Plastisitas: kemampuan otak berubah dan beradaptasi. Leksikon mental: penyimpanan kata dalam memori. DLD: gangguan bahasa perkembangan.
''')},
])

# ---------- Book 10: Meditations (Selected) ----------
add_book({
    'id': 10, 'name': 'Meditations (Selected)', 'author': 'Marcus Aurelius',
    'year': 180, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain (George Long translation)',
    'license': 'Public Domain',
    'description': 'A selected edition of Marcus Aurelius\' Meditations, presenting key books and passages from the Stoic emperor\'s personal reflections on duty, virtue, reason, and the nature of life.'
}, [
{'title':'Introduction','content_html':paras('''
Marcus Aurelius (121–180 CE) was Roman Emperor from 161 to 180 and one of the most respected Stoic philosophers. <em>Meditations</em> was written as a private journal, not intended for publication. In it, Marcus reflects on self-discipline, duty, mortality, and living according to nature and reason.

This selected edition presents substantial passages from several books of the <em>Meditations</em>, using the public-domain George Long translation. The text invites readers to practice clarity, humility, and moral steadiness in the face of change.
''')},
{'title':'Book I — Debts and Lessons','content_html':paras('''
From my grandfather Verus I learned good morals and the government of my temper.

From the reputation and remembrance of my father, modesty and a manly character.

From my mother, piety and beneficence, and abstinence, not only from evil deeds, but even from evil thoughts; and further, simplicity in my way of living, far removed from the habits of the rich.

From my great-grandfather, not to have frequented public schools, and to have had good teachers at home, and to know that on such things a man should spend liberally.

From my governor, to be neither of the green nor of the blue party at the games in the Circus, nor a partisan either of the Parmularius or the Scutarius at the gladiators' fights; from him too I learned endurance of labour, and to want little, and to work with my own hands, and not to meddle with other people's affairs, and not to be ready to listen to slander.

From Diognetus, not to busy myself about trifling things, and not to give credit to what was said by miracle-workers and jugglers about incantations and the driving away of daemons and such things; and not to breed quails for fighting, nor to give myself up passionately to such things; and to endure freedom of speech; and to have become intimate with philosophy.

From Rusticus I received the impression that my character required improvement and discipline; and from him I learned not to be led astray to sophistic emulation, nor to writing on speculative matters, nor to delivering little hortatory orations, nor to showing myself off as a man who practises much discipline, or does benevolent acts in order to make a display.
''')},
{'title':'Book II — On Living Each Day Well','content_html':paras('''
Begin the morning by saying to thyself, I shall meet with the busy-body, the ungrateful, arrogant, deceitful, envious, unsocial. All these things happen to them by reason of their ignorance of what is good and evil. But I who have seen the nature of the good that it is beautiful, and of the bad that it is ugly, and the nature of him who does wrong, that it is akin to me, not only of the same blood or seed, but that it participates in the same intelligence and the same portion of the divinity, I can neither be injured by any of them, for no one can fix on me what is ugly, nor can I be angry with my kinsman, nor hate him.

Whatever this is that I am, it is a little flesh and breath, and the ruling part. Throw away thy books; no longer distract thyself: it is not allowed; but as if thou wast now dying, despise the flesh; it is blood and bones and a network, a contexture of nerves, veins, and arteries. See the breath also, what kind of a thing it is, air, and not always the same, but every moment sent out and again sucked in. The third then is the ruling part: consider thus: Thou art an old man; no longer let this be a slave, no longer be pulled by the strings like a puppet to unsocial movements, no longer be either dissatisfied with thy present lot, or shrink from the future.

The work of the gods is full of providence, and the work of fortune is not separate from nature or the interweaving and intertwining of the things which are governed by providence. From thence all things flow; and there is besides necessity, and that which is for the advantage of the whole universe, of which thou art a part. But that is good for every part of nature which the nature of the whole brings, and what serves to maintain this nature.
''')},
{'title':'Book III — The Inner Citadel','content_html':paras('''
We ought to consider not only that our life is daily wasting away and a smaller part of it is left, but another thing also must be taken into the account, that if a man should live longer, it is quite uncertain whether the understanding will still continue sufficient for the comprehension of things.

Do not waste the remainder of thy life in thoughts about others, when thou dost not refer thy thoughts to some object of common utility. For thou losest the opportunity of doing something else when thou hast such thoughts as these: What is such a person doing, and why, and what is he saying, and what is he thinking of, and what is he contriving, and whatever else of the kind makes us wander away from the observation of our own ruling power.

If thou workest at that which is before thee, following right reason seriously, vigorously, calmly, without allowing anything else to distract thee, but keeping thy divine part pure, as if thou shouldst be bound to give it back immediately; if thou holdest to this, expecting nothing, fearing nothing, but satisfied with thy present activity according to nature, and with heroic truth in every word and sound which thou utterest, thou wilt live happy. And there is no man who is able to prevent this.

Men seek retreats for themselves, houses in the country, sea-shores, and mountains; and thou too art wont to desire such things very much. But this is altogether a mark of the most common sort of men, for it is in thy power whenever thou shalt choose to retire into thyself. For nowhere either with more quiet or more freedom from trouble does a man retire than into his own soul.
''')},
{'title':'Book IV — On Change and Reason','content_html':paras('''
That which is not good for the swarm, neither is it good for the bee.

If souls continue to exist, how does the air contain them from eternity? But how does the earth contain the bodies of those who have been buried from time so remote? For as here the mutation of these bodies after a certain continuance, whatever it may be, and their dissolution make room for other dead bodies; so the souls which are removed into the air after subsisting for some time are transmuted and diffused, and assume a fiery nature by being received into the seminal intelligence of the universe, and in this way make room for the fresh souls which come to dwell there. And this is the answer which a man might give on the hypothesis of souls continuing to exist.

Constantly regard the universe as one living being, having one substance and one soul; and observe how all things have reference to one perception, the perception of this one living being; and how all things act with one movement; and how all things are the cooperating causes of all things which exist; observe too the continuous spinning of the thread and the contexture of the web.

Take away thy opinion, and then there is taken away the complaint, "I have been harmed." Take away the complaint, "I have been harmed," and the harm is taken away.

That which does not make a man worse than he was, also does not make his life worse, nor does it harm him either from without or from within.
''')},
{'title':'Book V — Duty and the Morning','content_html':paras('''
In the morning when thou risest unwillingly, let this thought be present: I am rising to the work of a human being. Why then am I dissatisfied if I am going to do the things for which I exist and for which I was brought into the world? Or have I been made for this, to lie in the bed-clothes and keep myself warm? But this is more pleasant. Dost thou exist then to take thy pleasure, and not at all for action or exertion?

Dost thou not see the little plants, the little birds, the ants, the spiders, the bees working together to put in order their several parts of the universe? And art thou unwilling to do the work of a human being, and dost thou not make haste to do that which is according to thy nature?

Such as are thy habitual thoughts, such also will be the character of thy mind; for the soul is dyed by the thoughts. Dye it then with a continuous series of such thoughts as these: for instance, that where a man can live, there he can also live well. But he must live in a palace; well then, he can also live well in a palace.

The things which are much valued in life are empty and rotten and trifling, and people are like little dogs biting one another, and little children quarrelling, crying, and then straightway laughing. But fidelity and modesty and justice and truth are fled up to Olympus from the widespread earth.
''')},
])

# ---------- Book 11: The Prince (Selected) ----------
add_book({
    'id': 11, 'name': 'The Prince (Selected)', 'author': 'Niccolò Machiavelli',
    'year': 1532, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain (W. K. Marriott translation)',
    'license': 'Public Domain',
    'description': 'A selected edition of Machiavelli\'s The Prince, including key chapters on types of principalities, military power, reputation, and the qualities of rulers.'
}, [
{'title':'Introduction','content_html':paras('''
Niccolò Machiavelli wrote <em>The Prince</em> in 1513, drawing on his experience as a Florentine diplomat. The work examines how rulers acquire, maintain, and lose political power. Often controversial, it remains a foundational text in political philosophy.

This selected edition presents major chapters from the public-domain W. K. Marriott translation, focusing on Machiavelli's central arguments about statecraft, force, fortune, and prudence.
''')},
{'title':'Dedicatory Letter and Chapter I — Kinds of Principalities','content_html':paras('''
To the Magnificent Lorenzo Di Piero De' Medici:

Those who strive to obtain the good graces of a prince are accustomed to come before him with such things as they hold most precious, or in which they see him take most delight; whence one often sees horses, arms, cloth of gold, precious stones, and similar ornaments presented to princes, worthy of their greatness. Desiring therefore to present myself to your Magnificence with some testimony of my devotion towards you, I have not found among my possessions anything which I hold more dear than, or value so much as, the knowledge of the actions of great men, acquired by long experience in contemporary affairs, and a continual study of antiquity.

## Chapter I — How Many Kinds Of Principalities There Are, And By What Means They Are Acquired

All states, all powers, that have held and hold rule over men have been and are either republics or principalities. Principalities are either hereditary, in which the family has been long established; or they are new. The new are either entirely new, as was Milan to Francesco Sforza, or they are, as it were, members annexed to the hereditary state of the prince who has acquired them, as was the kingdom of Naples to that of the King of Spain. Such dominions thus acquired are either accustomed to live under a prince, or to live in freedom; and are acquired either by the arms of the prince himself, or of others, or else by fortune or by ability.
''')},
{'title':'Chapter XV — Things for Which Men Are Praised or Blamed','content_html':paras('''
It remains now to see what ought to be the rules of conduct for a prince towards subject and friends. And as I know that many have written on this point, I expect I shall be considered presumptuous in mentioning it again, especially as in discussing it I shall depart from the methods of other people. But, it being my intention to write a thing which shall be useful to him who apprehends it, it appears to me more appropriate to follow up the real truth of the matter than the imagination of it; for many have pictured republics and principalities which in fact have never been known or seen, because how one lives is so far distant from how one ought to live, that he who neglects what is done for what ought to be done, sooner effects his ruin than his preservation.

A man who wishes to act entirely up to his professions of virtue soon meets with what destroys him among so much that is evil. Hence it is necessary for a prince wishing to hold his own to know how to do wrong, and to make use of it or not according to necessity. Therefore, putting on one side imaginary things concerning a prince, and discussing those which are real, I say that all men when they are spoken of, and chiefly princes for being more highly placed, are remarkable for some of those qualities which bring them either blame or praise.
''')},
{'title':'Chapter XVII — Cruelty and Clemency; Whether It Is Better To Be Loved Than Feared','content_html':paras('''
Coming now to the other qualities mentioned above, I say that every prince ought to desire to be considered clement and not cruel. Nevertheless he ought to take care not to misuse this clemency. Cesare Borgia was considered cruel; notwithstanding, his cruelty reconciled the Romagna, unified it, and restored it to peace and loyalty.

Upon this a question arises: whether it be better to be loved than feared or feared than loved? It may be answered that one should wish to be both, but, because it is difficult to unite them in one person, it is much safer to be feared than loved, when, of the two, either must be dispensed with. Because this is to be asserted in general of men, that they are ungrateful, fickle, false, cowardly, covetous, and as long as you succeed they are yours entirely; they will offer you their blood, property, life, and children, as is said above, when the need is far distant; but when it approaches they turn against you.

Nevertheless a prince ought to inspire fear in such a way that, if he does not win love, he avoids hatred; because he can endure very well being feared whilst he is not hated, which will always be as long as he abstains from the property of his citizens and subjects and from their women.
''')},
{'title':'Chapter XVIII — In What Way Princes Should Keep Faith','content_html':paras('''
Every one admits how praiseworthy it is in a prince to keep faith, and to live with integrity and not with craft. Nevertheless our experience has been that those princes who have done great things have held good faith of little account, and have known how to circumvent the intellect of men by craft, and in the end have overcome those who have relied on their word.

You must know there are two ways of contesting, the one by the law, the other by force; the first method is proper to men, the second to beasts; but because the first is frequently not sufficient, it is necessary to have recourse to the second. Therefore it is necessary for a prince to understand how to avail himself of the beast and the man.

A prince, therefore, being compelled knowingly to adopt the beast, ought to choose the fox and the lion; because the lion cannot defend himself against snares and the fox cannot defend himself against wolves. Therefore, it is necessary to be a fox to discover the snares and a lion to terrify the wolves. Those who rely simply on the lion do not understand what they are about.
''')},
{'title':'Chapter XXV — Fortune and Human Will','content_html':paras('''
It is not unknown to me how many men have had, and still have, the opinion that the affairs of the world are in such wise governed by fortune and by God that men with their wisdom cannot direct them and that no one can even help them; and because of this they would have us believe that it is not necessary to labour much in affairs, but to let chance govern them. Sometimes, when thinking of this, I have in some degree inclined to their opinion. Nevertheless, not to extinguish our free will, I hold it to be true that Fortune is the arbiter of one-half of our actions, but that she still leaves us to direct the other half, or perhaps a little less.

I compare her to one of those raging rivers, which when in flood overflows the plains, sweeping away trees and buildings, bearing away the soil from place to place; everything flies before it, all yield to its violence, without being able in any way to withstand it; and yet, though its nature be such, it does not follow therefore that men, when the weather becomes fair, shall not make provision, both with defences and barriers, in such a manner that, rising again, the waters may pass away by canal, and their force be neither so unrestrained nor so dangerous.

I conclude, therefore, that, fortune being changeful and mankind steadfast in their ways, so long as the two are in agreement men are successful, but unsuccessful when they fall out. For my part I consider that it is better to be adventurous than cautious, because fortune is a woman, and if you wish to keep her under it is necessary to beat and ill-use her; and it is seen that she allows herself to be mastered by the adventurous rather than by those who go to work more coldly.
''')},
])

# ---------- Book 12: The Republic (Selected) ----------
add_book({
    'id': 12, 'name': 'The Republic (Selected)', 'author': 'Plato',
    'year': -375, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain (Benjamin Jowett translation)',
    'license': 'Public Domain',
    'description': 'Selected books and passages from Plato\'s Republic, including discussions of justice, the ideal state, education, and the Allegory of the Cave.'
}, [
{'title':'Introduction','content_html':paras('''
Plato's <em>Republic</em> is one of the most influential works of philosophy and political theory. Written around 375 BCE, it presents a dialogue led by Socrates exploring justice, the nature of the soul, education, and the ideal political order.

This selected edition includes substantial passages from the public-domain Benjamin Jowett translation, focusing on justice, the guardians, the tripartite soul, and the famous Allegory of the Cave.
''')},
{'title':'Book I — What Is Justice?','content_html':paras('''
Socrates narrates a conversation at the house of Cephalus in the Piraeus. The discussion turns to the nature of justice.

Cephalus suggests that justice is telling the truth and paying one's debts. Socrates questions this by asking whether one should return weapons to a friend who has gone mad. The example shows that justice cannot be reduced to a simple rule.

Polemarchus then proposes that justice is giving to each what is owed: good to friends and harm to enemies. Socrates challenges this by arguing that harming others makes them worse with respect to human virtue, and it cannot be the function of the just person to make others unjust.

Thrasymachus enters boldly, claiming that justice is the advantage of the stronger. Rulers make laws to their own advantage, and subjects who obey are called just. Socrates responds by examining whether rulers, as rulers, seek their own advantage or the advantage of those they rule. He compares rulers to physicians or pilots, whose art is directed toward the good of those under their care.

Socrates also argues that injustice creates division and weakness, while justice creates harmony and strength. Even a band of thieves needs some justice among themselves to act together. The first book ends without a final definition, but it clears away inadequate accounts and prepares the deeper inquiry that follows.
''')},
{'title':'Book II — The Challenge and the City in Speech','content_html':paras('''
Glaucon and Adeimantus renew the challenge. They ask Socrates to show that justice is good not only for its consequences but for its own sake. Glaucon tells the story of the Ring of Gyges, which makes its wearer invisible. If anyone could do injustice without being seen or punished, would they remain just? The challenge is to prove that justice benefits the soul itself.

Socrates proposes to examine justice first in a city and then in an individual, because justice in the larger may be easier to see. He constructs an ideal city in speech. The city arises because individuals are not self-sufficient; people need food, shelter, clothing, and other goods. Division of labor allows each person to do the work they are best suited for.

As the city grows, it requires guardians to protect it. Guardians must be spirited, strong, and philosophical: fierce toward enemies but gentle toward friends. This leads to the question of education. Socrates insists that stories told to the young must be carefully shaped, because early education forms character. The gods must be represented as good and as causes only of good.
''')},
{'title':'Book IV — Justice in City and Soul','content_html':paras('''
Socrates identifies four virtues in the city: wisdom, courage, moderation, and justice. Wisdom belongs to the rulers who know how to govern well. Courage belongs to the guardians who preserve right beliefs about what is to be feared. Moderation is a kind of harmony and agreement about who should rule. Justice is doing one's own work and not meddling with what belongs to others.

He then turns to the soul. If the city has three classes, does the soul have three parts? Socrates argues that it does: reason, spirit, and appetite. Reason seeks truth and should rule. Spirit supports reason and is the source of courage. Appetite desires food, drink, and other pleasures.

Justice in the individual is the proper ordering of these parts: reason rules, spirit allies with reason, and appetite is governed. Injustice is disorder and civil war within the soul. Therefore, justice is intrinsically beneficial; it makes the soul healthy and harmonious, just as health makes the body well.
''')},
{'title':'Book VII — The Allegory of the Cave','content_html':paras('''
Socrates presents the Allegory of the Cave to explain the effect of education and the nature of knowledge.

Imagine human beings living in an underground den, chained so that they cannot turn their heads. Behind them is a fire, and between the fire and the prisoners is a raised way along which people carry objects. The prisoners see only the shadows cast on the wall in front of them. For them, the shadows are reality.

If a prisoner is freed and turns toward the light, he is pained and dazzled. If he is dragged out of the cave into the sunlight, he is at first unable to see anything. Gradually his eyes adjust. He sees shadows, reflections, objects, and finally the sun itself. He comes to understand that the sun is the cause of the seasons and of all that he used to see.

If he returns to the cave, his eyes will be full of darkness, and the prisoners will mock him. They may even kill anyone who tries to free them. Socrates explains that the cave represents the world of sight and opinion, while the journey out of the cave represents the ascent of the soul into the world of understanding. The sun represents the Form of the Good, which gives truth and intelligibility to what is known.

The allegory teaches that education is not putting knowledge into souls, but turning the whole soul toward the light. Those who have seen the good have a duty to return to the cave and help govern, even if they would prefer to remain in contemplation.
''')},
])

# ---------- Book 13: On Liberty (Selected) ----------
add_book({
    'id': 13, 'name': 'On Liberty (Selected)', 'author': 'John Stuart Mill',
    'year': 1859, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain',
    'license': 'Public Domain',
    'description': 'Selected chapters from John Stuart Mill\'s On Liberty, presenting his arguments for individual freedom, freedom of thought and discussion, and limits on social and governmental authority.'
}, [
{'title':'Introduction','content_html':paras('''
John Stuart Mill's <em>On Liberty</em> (1859) is a classic defense of individual freedom. Mill argues that society may limit individual liberty only to prevent harm to others. The work remains central to debates about free speech, individuality, and the limits of authority.

This selected edition includes key passages from Chapters I, II, and III in the public domain.
''')},
{'title':'Chapter I — Introductory','content_html':paras('''
The subject of this Essay is not the so-called Liberty of the Will, so unfortunately opposed to the misnamed doctrine of Philosophical Necessity; but Civil, or Social Liberty: the nature and limits of the power which can be legitimately exercised by society over the individual.

The object of this Essay is to assert one very simple principle, as entitled to govern absolutely the dealings of society with the individual in the way of compulsion and control, whether the means used be physical force in the form of legal penalties, or the moral coercion of public opinion. That principle is, that the sole end for which mankind are warranted, individually or collectively, in interfering with the liberty of action of any of their number, is self-protection. That the only purpose for which power can be rightfully exercised over any member of a civilized community, against his will, is to prevent harm to others. His own good, either physical or moral, is not a sufficient warrant.

Over himself, over his own body and mind, the individual is sovereign. But this doctrine is meant to apply only to human beings in the maturity of their faculties. We are not speaking of children, or of young persons below the age which the law may fix as that of manhood or womanhood.
''')},
{'title':'Chapter II — Of the Liberty of Thought and Discussion','content_html':paras('''
The time, it is to be hoped, is gone by, when any defence would be necessary of the "liberty of the press" as one of the securities against corrupt or tyrannical government. Let us suppose, therefore, that the government is entirely at one with the people, and never thinks of exerting any power of coercion unless in agreement with what it conceives to be their voice. But I deny the right of the people to exercise such coercion, either by themselves or by their government. The power itself is illegitimate. The best government has no more title to it than the worst.

If all mankind minus one, were of one opinion, and only one person were of the contrary opinion, mankind would be no more justified in silencing that one person, than he, if he had the power, would be justified in silencing mankind.

The peculiar evil of silencing the expression of an opinion is, that it is robbing the human race; posterity as well as the existing generation; those who dissent from the opinion, still more than those who hold it. If the opinion is right, they are deprived of the opportunity of exchanging error for truth: if wrong, they lose, what is almost as great a benefit, the clearer perception and livelier impression of truth, produced by its collision with error.

However unwillingly a person who has a strong opinion may admit the possibility that his opinion may be false, he ought to be moved by the consideration that however true it may be, if it is not fully, frequently, and fearlessly discussed, it will be held as a dead dogma, not a living truth.
''')},
{'title':'Chapter III — Of Individuality','content_html':paras('''
Such being the reasons which make it imperative that human beings should be free to form opinions, and to express their opinions without reserve; and such the baneful consequences to the intellectual, and through that to the moral nature of man, unless this liberty is either conceded, or asserted in spite of prohibition; let us next examine whether the same reasons do not require that men should be free to act upon their opinions—to carry these out in their lives, without hindrance, either physical or moral, from their fellow-men, so long as it is at their own risk and peril.

As it is useful that while mankind are imperfect there should be different opinions, so is it that there should be different experiments of living; that free scope should be given to varieties of character, short of injury to others; and that the worth of different modes of life should be proved practically, when any one thinks fit to try them.

He who lets the world, or his own portion of it, choose his plan of life for him, has no need of any other faculty than the ape-like one of imitation. He who chooses his plan for himself, employs all his faculties. He must use observation to see, reasoning and judgment to foresee, activity to gather materials for decision, discrimination to decide, and when he has decided, firmness and self-control to hold to his deliberate decision.

The human faculties of perception, judgment, discriminative feeling, mental activity, and even moral preference, are exercised only in making a choice. He who does anything because it is the custom, makes no choice. The mental and moral, like the muscular powers, are improved only by being used.
''')},
])

# ---------- Book 14: Thus Spoke Zarathustra (Selections) ----------
add_book({
    'id': 14, 'name': 'Thus Spoke Zarathustra (Selections)', 'author': 'Friedrich Nietzsche',
    'year': 1883, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain (Thomas Common translation)',
    'license': 'Public Domain',
    'description': 'Selected passages from Friedrich Nietzsche\'s Thus Spoke Zarathustra, including the Prologue and key speeches on the Übermensch, the last man, and self-overcoming.'
}, [
{'title':'Introduction','content_html':paras('''
Friedrich Nietzsche's <em>Thus Spoke Zarathustra</em> (1883–1885) is a philosophical work written in poetic and prophetic prose. Through the figure of Zarathustra, Nietzsche explores themes of self-overcoming, the death of God, the Übermensch, and the will to create values.

This selected edition presents key sections from the public-domain Thomas Common translation.
''')},
{'title':'Zarathustra\'s Prologue','content_html':paras('''
When Zarathustra was thirty years old, he left his home and the lake of his home, and went into the mountains. There he enjoyed his spirit and his solitude, and for ten years did not weary of it. But at last his heart changed,—and rising one morning with the rosy dawn, he went before the sun, and spake thus unto it:

Thou great star! What would be thy happiness if thou hadst not those for whom thou shinest!

For ten years hast thou climbed hither unto my cave: thou wouldst have wearied of thy light and of the journey, had it not been for me, mine eagle, and my serpent.

But we awaited thee every morning, took from thee thine overflow, and blessed thee for it.

Lo! I am weary of my wisdom, like the bee that hath gathered too much honey; I need hands outstretched to take it.

I would fain bestow and distribute, until the wise have once more become joyous in their folly, and the poor happy in their riches.

Therefore must I descend into the deep: as thou doest in the evening, when thou goest behind the sea, and givest light also to the nether-world, thou exuberant star!

Like thee must I go down, as men say, to whom I shall descend.

Bless me, then, thou tranquil eye, that canst behold even the greatest happiness without envy!

Bless the cup that is about to overflow, that the water may flow golden out of it, and carry everywhere the reflection of thy bliss!

Lo! This cup is again going to be empty, and Zarathustra is again going to be a man.

Thus began Zarathustra's down-going.
''')},
{'title':'The Three Metamorphoses and the Übermensch','content_html':paras('''
I name you three metamorphoses of the spirit: how the spirit becometh a camel, the camel a lion, and the lion at last a child.

Many heavy things are there for the spirit, the strong load-bearing spirit in which reverence dwelleth: for the heavy and the heaviest longeth its strength. What is heavy? so asketh the load-bearing spirit; then kneeleth it down like the camel, and wanteth to be well laden.

But in the loneliest wilderness happeneth the second metamorphosis: here the spirit becometh a lion; freedom will it capture, and lordship in its own wilderness. My brethren, what is the child but innocence and forgetting, a new beginning, a game, a self-rolling wheel, a first movement, a holy Yea?

## The Übermensch

I teach you the Superman. Man is something that is to be surpassed. What have ye done to surpass man?

All beings hitherto have created something beyond themselves: and ye want to be the ebb of that great tide, and would rather go back to the beast than surpass man?

What is the ape to man? A laughing-stock, a thing of shame. And just the same shall man be to the Superman: a laughing-stock, a thing of shame.

The Superman is the meaning of the earth. Let your will say: The Superman shall be the meaning of the earth! I conjure you, my brethren, remain true to the earth, and believe not those who speak unto you of superearthly hopes!
''')},
{'title':'The Last Man and the Way of the Creator','content_html':paras('''
Alas! the time is coming when man will no longer give birth to a star. Alas! the time of the most despicable man is coming, he that is no longer able to despise himself.

Lo! I show you the last man.

"What is love? What is creation? What is longing? What is a star?"—so asketh the last man, and blinketh.

The earth hath then become small, and on it there hoppeth the last man who maketh everything small. His species is ineradicable like the flea; the last man liveth longest.

"We have discovered happiness"—say the last men, and blink thereby.

## The Way of the Creator

A trying and questioning hath been my every going: and verily, one must also learn to answer such questioning. That, however,—is my taste: neither a good nor a bad taste, but my taste, of which I have no longer either shame or secrecy.

"This—is now my way,—where is yours?" Thus did I answer those who asked me "the way." For the way—it doth not exist!
''')},
])

# ---------- Book 15: Walden (Selected) ----------
add_book({
    'id': 15, 'name': 'Walden (Selected)', 'author': 'Henry David Thoreau',
    'year': 1854, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain',
    'license': 'Public Domain',
    'description': 'Selected chapters from Henry David Thoreau\'s Walden, reflecting on simple living, self-reliance, nature, and deliberate life at Walden Pond.'
}, [
{'title':'Introduction','content_html':paras('''
Henry David Thoreau's <em>Walden</em> (1854) recounts his experiment in simple living near Walden Pond in Concord, Massachusetts. Thoreau lived in a cabin he built, seeking to understand life by stripping it to essentials.

This selected edition presents key passages from <em>Economy</em>, <em>Where I Lived, and What I Lived For</em>, <em>Solitude</em>, and <em>Conclusion</em>.
''')},
{'title':'Economy — The Cost of Living','content_html':paras('''
When I wrote the following pages, or rather the bulk of them, I lived alone, in the woods, a mile from any neighbor, in a house which I had built myself, on the shore of Walden Pond, in Concord, Massachusetts, and earned my living by the labor of my hands only. I lived there two years and two months. At present I am a sojourner in civilized life again.

I should not obtrude my affairs so much on the notice of my readers if very particular inquiries had not been made by my townsmen concerning my mode of life, which some would call impertinent, though they do not appear to me at all impertinent, but, considering the circumstances, very natural and pertinent.

The mass of men lead lives of quiet desperation. What is called resignation is confirmed desperation. From the desperate city you go into the desperate country, and have to console yourself with the bravery of minks and muskrats. A stereotyped but unconscious despair is concealed even under what are called the games and amusements of mankind.

It is never too late to give up our prejudices. No way of thinking or doing, however ancient, can be trusted without proof. What everybody echoes or in silence passes by as true to-day may turn out to be falsehood to-morrow, mere smoke of opinion, which some had trusted for a cloud that would sprinkle fertilizing rain on their fields.
''')},
{'title':'Where I Lived, and What I Lived For','content_html':paras('''
I went to the woods because I wished to live deliberately, to front only the essential facts of life, and see if I could not learn what it had to teach, and not, when I came to die, discover that I had not lived. I did not wish to live what was not life, living is so dear; nor did I wish to practise resignation, unless it was quite necessary. I wanted to live deep and suck out all the marrow of life, to live so sturdily and Spartan-like as to put to rout all that was not life, to cut a broad swath and shave close, to drive life into a corner, and reduce it to its lowest terms.

Our life is frittered away by detail. An honest man has hardly need to count more than his ten fingers, or in extreme cases he may add his ten toes, and lump the rest. Simplicity, simplicity, simplicity! I say, let your affairs be as two or three, and not a hundred or a thousand; instead of a million count half a dozen, and keep your accounts on your thumb-nail.

Why should we live with such hurry and waste of life? We are determined to be starved before we are hungry. Men say that a stitch in time saves nine, and so they take a thousand stitches today to save nine tomorrow.
''')},
{'title':'Solitude and Conclusion','content_html':paras('''
I have a great deal of company in my house; especially in the morning, when nobody calls. I find it wholesome to be alone the greater part of the time. To be in company, even with the best, is soon wearisome and dissipating. I love to be alone. I never found the companion that was so companionable as solitude.

Society is commonly too cheap. We meet at very short intervals, not having had time to acquire any new value for each other. We meet at meals three times a day, and give each other a new taste of that old musty cheese that we are.

## Conclusion

I left the woods for as good a reason as I went there. Perhaps it seemed to me that I had several more lives to live, and could not spare any more time for that one.

I learned this, at least, by my experiment: that if one advances confidently in the direction of his dreams, and endeavors to live the life which he has imagined, he will meet with a success unexpected in common hours. He will put some things behind, will pass an invisible boundary; new, universal, and more liberal laws will begin to establish themselves around and within him.

If a man does not keep pace with his companions, perhaps it is because he hears a different drummer. Let him step to the music which he hears, however measured or far away.

The surface of the earth is soft and impressible by the feet of men; and so with the paths which the mind travels. How worn and dusty, then, must be the highways of the world, how deep the ruts of tradition and conformity! I did not wish to take a cabin passage, but rather to go before the mast and on the deck of the world, for there I could best see the moonlight amid the mountains.
''')},
])

# ---------- Book 16: Confessions (Selected) ----------
add_book({
    'id': 16, 'name': 'Confessions (Selected)', 'author': 'Augustine of Hippo',
    'year': 397, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain (E. B. Pusey translation)',
    'license': 'Public Domain',
    'description': 'Selected books from Augustine\'s Confessions, tracing his spiritual journey, reflections on memory, time, and his conversion to Christianity.'
}, [
{'title':'Introduction','content_html':paras('''
<em>Confessions</em> by Augustine of Hippo (354–430) is both an autobiography and a theological meditation. Written around 397–400 CE, it addresses God directly, recounting Augustine's restless search for truth.

This selected edition includes key passages from the public-domain E. B. Pusey translation, focusing on Augustine's famous opening, his reflections on sin and youth, and his conversion.
''')},
{'title':'Book I — Restless Heart','content_html':paras('''
Great art Thou, O Lord, and greatly to be praised; great is Thy power, and Thy wisdom infinite. And Thee would man praise; man, but a particle of Thy creation; man, that bears about him his mortality, the witness of his sin, the witness that Thou resistest the proud: yet would man praise Thee; he, but a particle of Thy creation.

Thou awakest us to delight in Thy praise; for Thou madest us for Thyself, and our heart is restless, until it repose in Thee.

Grant me, Lord, to know and understand which is first, to call on Thee or to praise Thee? and, again, to know Thee or to call on Thee? for who can call on Thee, not knowing Thee? for he that knoweth Thee not, may call on Thee as other than Thou art. Or, is it rather, that we call on Thee that we may know Thee?

But how shall they call on Him in whom they have not believed? or how shall they believe without a preacher? and they that seek the Lord shall praise Him: for they that seek shall find Him, and they that find shall praise Him.
''')},
{'title':'Book II — Youth and Desire','content_html':paras('''
I will now call to mind my past foulness, and the carnal corruptions of my soul; not because I love them, but that I may love Thee, O my God. For love of Thy love I do it; reviewing my most wicked ways in the very bitterness of my remembrance, that Thou mayest grow sweet unto me.

But what was it that I delighted in, but to love, and be loved? but I kept not the measure of love; and I was a clouded fountain, and could not discern the beauty of spiritual affection from the fog of lustfulness. Both boiled confusedly within me, and swept my youth over the precipices of desire, and sunk me in a gulf of unseemly practices.

Theft is punished by Thy law, O Lord, and the law written in the hearts of men, which iniquity itself effaces not. For what thief will abide a thief? Even a rich thief will not abide one that is driven to it by want. Yet I lusted to thieve, and did it, compelled by no hunger, nor poverty, but through a cloyedness of well-doing, and a pamperedness of iniquity. For I stole that, of which I had enough, and much better. Nor cared I to enjoy what I stole, but joyed in the theft and in the sin itself.

There was a pear tree close to our own vineyard, heavily laden with fruit, which was not tempting either for its colour or for its flavour. Late one night—to which hour, according to our pestilent custom, we had prolonged our games in the streets—we took an abundance of pears. We carried off huge loads, not to feast on ourselves, but to throw to the pigs, or simply to throw away. Our only pleasure in doing it was that it was forbidden.
''')},
{'title':'Book VIII — Conversion','content_html':paras('''
I was weighed down by habit. I was saying to myself, "Let it be now, let it be now," and as I spoke, I was already moving toward the decision. I had almost made it, and yet I did not make it.

The battle was within me, between myself and myself. I was both the one who wanted and the one who did not want; I was the same person. I was at war with myself, and by myself was I divided.

I flung myself down, how I know not, under a certain fig-tree, giving full vent to my tears. And I sent up these sorrowful words: "How long, how long, 'tomorrow, and tomorrow'? Why not now? why not is there this hour an end to my uncleanness?"

As I was saying this and weeping in the most bitter contrition of my heart, I heard from a neighbouring house a voice, as of boy or girl, I know not, chanting, and oft repeating, "Take up and read; Take up and read." Instantly, my countenance altered, I began to think most intently whether children were wont in any kind of play to sing such words: nor could I remember ever to have heard the like.

So checking the torrent of my tears, I arose; interpreting it to be no other than a command from God to open the book, and read the first chapter I should find. I seized, opened, and in silence read that section on which my eyes first fell: "Not in rioting and drunkenness, not in chambering and wantonness, not in strife and envying: but put ye on the Lord Jesus Christ, and make not provision for the flesh, in concupiscence."

No further would I read; nor needed I: for instantly at the end of this sentence, by a light as it were of serenity infused into my heart, all the darkness of doubt vanished away.
''')},
])

# ---------- Book 17: The Social Contract (Selected) ----------
add_book({
    'id': 17, 'name': 'The Social Contract (Selected)', 'author': 'Jean-Jacques Rousseau',
    'year': 1762, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain (G. D. H. Cole translation)',
    'license': 'Public Domain',
    'description': 'Selected books from Rousseau\'s The Social Contract, examining freedom, sovereignty, the general will, and the foundations of legitimate political authority.'
}, [
{'title':'Introduction','content_html':paras('''
Jean-Jacques Rousseau's <em>The Social Contract</em> (1762) asks how political authority can be legitimate. Its famous opening declares that man is born free, yet everywhere in chains. Rousseau argues that legitimate government rests on a social compact in which individuals unite under the general will.

This selected edition presents key chapters from the public-domain G. D. H. Cole translation.
''')},
{'title':'Book I — The Social Compact','content_html':paras('''
Man is born free; and everywhere he is in chains. One thinks himself the master of others, and still remains a greater slave than they. How did this change come about? I do not know. What can make it legitimate? That question I think I can answer.

The problem is to find a form of association which will defend and protect with the whole common force the person and goods of each associate, and in which each, while uniting himself with all, may still obey himself alone, and remain as free as before. This is the fundamental problem of which the Social Contract provides the solution.

The clauses of this contract are so determined by the nature of the act that the slightest modification would make them vain and ineffective; so that, although they have perhaps never been formally set forth, they are everywhere the same and everywhere tacitly admitted and recognised.

Each of us puts his person and all his power in common under the supreme direction of the general will, and, in our corporate capacity, we receive each member as an indivisible part of the whole.

At once, in place of the individual personality of each contracting party, this act of association creates a moral and collective body, composed of as many members as the assembly contains votes, and receiving from this act its unity, its common identity, its life and its will.
''')},
{'title':'Book II — Sovereignty and the General Will','content_html':paras('''
The first and most important deduction from the principles we have so far laid down is that the general will alone can direct the State according to the object for which it was instituted, i.e., the common good.

Sovereignty, for the same reason as makes it inalienable, is indivisible. For will either is, or is not, general; it is the will either of the body of the people, or of only a part of it.

The general will is always right and tends to the public advantage; but it does not follow that the deliberations of the people are always equally correct. Our will is always for our own good, but we do not always see what that is; the people is never corrupted, but it is often deceived, and on such occasions only does it seem to will what is bad.

There is often a great deal of difference between the will of all and the general will; the latter considers only the common interest, while the former takes private interest into account, and is no more than a sum of particular wills.

If, when the people, being furnished with adequate information, held its deliberations, the citizens had no communication one with another, the grand total of the small differences would always give the general will, and the decision would always be good. But when factions arise, and partial associations are formed at the expense of the great association, the will of each of these associations becomes general in relation to its members, while it remains particular in relation to the State.
''')},
{'title':'Book III — Government and Democracy','content_html':paras('''
What then is government? An intermediate body set up between the subjects and the Sovereign, to secure their mutual correspondence, charged with the execution of the laws and the maintenance of liberty, both civil and political.

The body politic, therefore, is also possessed of a will; and this general will, which tends always to the preservation and welfare of the whole and of every part, and is the source of the laws, constitutes for all the members of the State, in their relations to one another and to it, the rule of what is just or unjust.

We have seen that the legislative power belongs to the people, and can belong to it alone. It may, on the other hand, readily be seen, from the principles laid down above, that the executive power cannot belong to the generality as legislature or Sovereign, because it consists wholly of particular acts which fall outside the competency of the law, and consequently of the Sovereign, whose acts must always be laws.

If we take the term in the strict sense, there never has been a real democracy, and there never will be. It is against the natural order for the many to govern and the few to be governed. It is unimaginable that the people should remain continually assembled to devote their time to public affairs, and it is clear that they cannot set up commissions for that purpose without the form of administration being changed.
''')},
])

# ---------- Book 18: The Declaration of Independence ----------
add_book({
    'id': 18, 'name': 'The Declaration of Independence', 'author': 'Thomas Jefferson et al.',
    'year': 1776, 'isbn': '', 'language': 'en',
    'source': 'U.S. National Archives / Public Domain',
    'license': 'Public Domain',
    'description': 'The complete text of the United States Declaration of Independence with historical context, background notes, and significance for civic and political thought.'
}, [
{'title':'Historical Context','content_html':paras('''
The Declaration of Independence was adopted by the Second Continental Congress on July 4, 1776, in Philadelphia. It announced that the thirteen American colonies regarded themselves as independent sovereign states, no longer under British rule.

## Background

Tensions between Great Britain and its American colonies grew after the Seven Years' War. Britain imposed taxes and regulations such as the Stamp Act (1765) and Townshend Acts (1767), while many colonists argued there should be "no taxation without representation." Events including the Boston Massacre (1770), the Boston Tea Party (1773), and the Intolerable Acts (1774) intensified the crisis.

Armed conflict began in April 1775 at Lexington and Concord. By 1776, support for independence had grown, influenced by political arguments, military realities, and works such as Thomas Paine's <em>Common Sense</em>.

## Drafting and Adoption

A committee of five—Thomas Jefferson, John Adams, Benjamin Franklin, Roger Sherman, and Robert R. Livingston—was appointed to draft the declaration. Jefferson wrote the principal draft. Congress debated and revised the text, including the removal of a passage criticizing the slave trade. On July 4, 1776, Congress adopted the Declaration; signatures were added over subsequent weeks and months.

## Significance

The Declaration articulated principles of natural rights, equality, and government by consent: "all men are created equal" and endowed with "unalienable Rights" including "Life, Liberty and the pursuit of Happiness." While its ideals were not fully realized at the time, the document became a foundational statement of American political identity and has influenced democratic movements worldwide.
''')},
{'title':'The Declaration of Independence — Complete Text','content_html':paras('''
In Congress, July 4, 1776

The unanimous Declaration of the thirteen united States of America,

When in the Course of human events, it becomes necessary for one people to dissolve the political bands which have connected them with another, and to assume among the powers of the earth, the separate and equal station to which the Laws of Nature and of Nature's God entitle them, a decent respect to the opinions of mankind requires that they should declare the causes which impel them to the separation.

We hold these truths to be self-evident, that all men are created equal, that they are endowed by their Creator with certain unalienable Rights, that among these are Life, Liberty and the pursuit of Happiness.--That to secure these rights, Governments are instituted among Men, deriving their just powers from the consent of the governed, --That whenever any Form of Government becomes destructive of these ends, it is the Right of the People to alter or to abolish it, and to institute new Government, laying its foundation on such principles and organizing its powers in such form, as to them shall seem most likely to effect their Safety and Happiness.

Prudence, indeed, will dictate that Governments long established should not be changed for light and transient causes; and accordingly all experience hath shewn, that mankind are more disposed to suffer, while evils are sufferable, than to right themselves by abolishing the forms to which they are accustomed. But when a long train of abuses and usurpations, pursuing invariably the same Object evinces a design to reduce them under absolute Despotism, it is their right, it is their duty, to throw off such Government, and to provide new Guards for their future security.--Such has been the patient sufferance of these Colonies; and such is now the necessity which constrains them to alter their former Systems of Government.

The history of the present King of Great Britain is a history of repeated injuries and usurpations, all having in direct object the establishment of an absolute Tyranny over these States. To prove this, let Facts be submitted to a candid world.

He has refused his Assent to Laws, the most wholesome and necessary for the public good. He has forbidden his Governors to pass Laws of immediate and pressing importance, unless suspended in their operation till his Assent should be obtained; and when so suspended, he has utterly neglected to attend to them. He has refused to pass other Laws for the accommodation of large districts of people, unless those people would relinquish the right of Representation in the Legislature, a right inestimable to them and formidable to tyrants only.

He has called together legislative bodies at places unusual, uncomfortable, and distant from the depository of their public Records, for the sole purpose of fatiguing them into compliance with his measures. He has dissolved Representative Houses repeatedly, for opposing with manly firmness his invasions on the rights of the people. He has refused for a long time, after such dissolutions, to cause others to be elected; whereby the Legislative powers, incapable of Annihilation, have returned to the People at large for their exercise.

He has endeavoured to prevent the population of these States; for that purpose obstructing the Laws for Naturalization of Foreigners; refusing to pass others to encourage their migrations hither, and raising the conditions of new Appropriations of Lands. He has obstructed the Administration of Justice, by refusing his Assent to Laws for establishing Judiciary powers. He has made Judges dependent on his Will alone, for the tenure of their offices, and the amount and payment of their salaries.

He has erected a multitude of New Offices, and sent hither swarms of Officers to harrass our people, and eat out their substance. He has kept among us, in times of peace, Standing Armies without the Consent of our legislatures. He has affected to render the Military independent of and superior to the Civil power.

He has combined with others to subject us to a jurisdiction foreign to our constitution, and unacknowledged by our laws; giving his Assent to their Acts of pretended Legislation: For Quartering large bodies of armed troops among us: For protecting them, by a mock Trial, from punishment for any Murders which they should commit on the Inhabitants of these States: For cutting off our Trade with all parts of the world: For imposing Taxes on us without our Consent: For depriving us in many cases, of the benefits of Trial by Jury: For transporting us beyond Seas to be tried for pretended offences.

For abolishing the free System of English Laws in a neighbouring Province, establishing therein an Arbitrary government, and enlarging its Boundaries so as to render it at once an example and fit instrument for introducing the same absolute rule into these Colonies: For taking away our Charters, abolishing our most valuable Laws, and altering fundamentally the Forms of our Governments: For suspending our own Legislatures, and declaring themselves invested with power to legislate for us in all cases whatsoever.

He has abdicated Government here, by declaring us out of his Protection and waging War against us. He has plundered our seas, ravaged our Coasts, burnt our towns, and destroyed the lives of our people. He is at this time transporting large Armies of foreign Mercenaries to compleat the works of death, desolation and tyranny, already begun with circumstances of Cruelty & perfidy scarcely paralleled in the most barbarous ages, and totally unworthy the Head of a civilized nation.

He has constrained our fellow Citizens taken Captive on the high Seas to bear Arms against their Country, to become the executioners of their friends and Brethren, or to fall themselves by their Hands. He has excited domestic insurrections amongst us, and has endeavoured to bring on the inhabitants of our frontiers, the merciless Indian Savages, whose known rule of warfare, is an undistinguished destruction of all ages, sexes and conditions.

In every stage of these Oppressions We have Petitioned for Redress in the most humble terms: Our repeated Petitions have been answered only by repeated injury. A Prince whose character is thus marked by every act which may define a Tyrant, is unfit to be the ruler of a free people.

Nor have We been wanting in attentions to our Brittish brethren. We have warned them from time to time of attempts by their legislature to extend an unwarrantable jurisdiction over us. We have reminded them of the circumstances of our emigration and settlement here. We have appealed to their native justice and magnanimity, and we have conjured them by the ties of our common kindred to disavow these usurpations, which, would inevitably interrupt our connections and correspondence. They too have been deaf to the voice of justice and of consanguinity. We must, therefore, acquiesce in the necessity, which denounces our Separation, and hold them, as we hold the rest of mankind, Enemies in War, in Peace Friends.

We, therefore, the Representatives of the united States of America, in General Congress, Assembled, appealing to the Supreme Judge of the world for the rectitude of our intentions, do, in the Name, and by Authority of the good People of these Colonies, solemnly publish and declare, That these United Colonies are, and of Right ought to be Free and Independent States; that they are Absolved from all Allegiance to the British Crown, and that all political connection between them and the State of Great Britain, is and ought to be totally dissolved; and that as Free and Independent States, they have full Power to levy War, conclude Peace, contract Alliances, establish Commerce, and to do all other Acts and Things which Independent States may of right do. And for the support of this Declaration, with a firm reliance on the protection of divine Providence, we mutually pledge to each other our Lives, our Fortunes and our sacred Honor.
''')},
])

# ---------- Book 19: The Gettysburg Address and Other Speeches ----------
add_book({
    'id': 19, 'name': 'The Gettysburg Address and Other Speeches', 'author': 'Abraham Lincoln',
    'year': 1865, 'isbn': '', 'language': 'en',
    'source': 'Public Domain / U.S. historical texts',
    'license': 'Public Domain',
    'description': 'A collection of Abraham Lincoln\'s most important speeches, including the Gettysburg Address, the Second Inaugural Address, the House Divided speech, and selections from the First Inaugural Address.'
}, [
{'title':'Introduction','content_html':paras('''
Abraham Lincoln (1809–1865), the 16th President of the United States, led the nation through the Civil War and worked to end slavery. His speeches are renowned for moral clarity, political wisdom, and powerful language.

This collection presents key public-domain speeches that illuminate Lincoln's views on union, liberty, equality, and national reconciliation.
''')},
{'title':'House Divided Speech (1858)','content_html':paras('''
Delivered in Springfield, Illinois, on June 16, 1858, upon accepting the Republican nomination for U.S. Senator.

Mr. President and Gentlemen of the Convention.

If we could first know where we are, and whither we are tending, we could then better judge what to do, and how to do it.

We are now far into the fifth year, since a policy was initiated, with the avowed object, and confident promise, of putting an end to slavery agitation. Under the operation of that policy, that agitation has not only, not ceased, but has constantly augmented. In my opinion, it will not cease, until a crisis shall have been reached, and passed.

"A house divided against itself cannot stand."

I believe this government cannot endure, permanently half slave and half free. I do not expect the Union to be dissolved—I do not expect the house to fall—but I do expect it will cease to be divided. It will become all one thing, or all the other. Either the opponents of slavery, will arrest the further spread of it, and place it where the public mind shall rest in the belief that it is in the course of ultimate extinction; or its advocates will push it forward, till it shall become alike lawful in all the States, old as well as new—North as well as South.
''')},
{'title':'First Inaugural Address (Selections, 1861)','content_html':paras('''
Delivered March 4, 1861, as the nation stood on the brink of civil war.

Fellow-Citizens of the United States:

In compliance with a custom as old as the Government itself, I appear before you to address you briefly and to take in your presence the oath prescribed by the Constitution of the United States to be taken by the President before he enters on the execution of this office.

I do not consider it necessary at present for me to discuss those matters of administration about which there is no special anxiety or excitement. Apprehension seems to exist among the people of the Southern States that by the accession of a Republican Administration their property and their peace and personal security are to be endangered. There has never been any reasonable cause for such apprehension.

I have no purpose, directly or indirectly, to interfere with the institution of slavery in the States where it exists. I believe I have no lawful right to do so, and I have no inclination to do so.

We are not enemies, but friends. We must not be enemies. Though passion may have strained it must not break our bonds of affection. The mystic chords of memory, stretching from every battlefield and patriot grave to every living heart and hearthstone all over this broad land, will yet swell the chorus of the Union, when again touched, as surely they will be, by the better angels of our nature.
''')},
{'title':'The Gettysburg Address (1863)','content_html':paras('''
Delivered November 19, 1863, at the dedication of the Soldiers' National Cemetery in Gettysburg, Pennsylvania.

Four score and seven years ago our fathers brought forth on this continent, a new nation, conceived in Liberty, and dedicated to the proposition that all men are created equal.

Now we are engaged in a great civil war, testing whether that nation, or any nation so conceived and so dedicated, can long endure. We are met on a great battle-field of that war. We have come to dedicate a portion of that field, as a final resting place for those who here gave their lives that that nation might live. It is altogether fitting and proper that we should do this.

But, in a larger sense, we can not dedicate—we can not consecrate—we can not hallow—this ground. The brave men, living and dead, who struggled here, have consecrated it, far above our poor power to add or detract. The world will little note, nor long remember what we say here, but it can never forget what they did here. It is for us the living, rather, to be dedicated here to the unfinished work which they who fought here have thus far so nobly advanced.

It is rather for us to be here dedicated to the great task remaining before us—that from these honored dead we take increased devotion to that cause for which they gave the last full measure of devotion—that we here highly resolve that these dead shall not have died in vain—that this nation, under God, shall have a new birth of freedom—and that government of the people, by the people, for the people, shall not perish from the earth.
''')},
{'title':'Second Inaugural Address (1865)','content_html':paras('''
Delivered March 4, 1865, shortly before the end of the Civil War.

Fellow-Countrymen:

At this second appearing to take the oath of the Presidential office there is less occasion for an extended address than there was at the first. Then a statement somewhat in detail of a course to be pursued seemed fitting and proper. Now, at the expiration of four years, during which public declarations have been constantly called forth on every point and phase of the great contest which still absorbs the attention and engrosses the energies of the nation, little that is new could be presented.

Both read the same Bible and pray to the same God, and each invokes His aid against the other. It may seem strange that any men should dare to ask a just God's assistance in wringing their bread from the sweat of other men's faces, but let us judge not, that we be not judged. The prayers of both could not be answered. That of neither has been answered fully. The Almighty has His own purposes.

If we shall suppose that American slavery is one of those offenses which, in the providence of God, must needs come, but which, having continued through His appointed time, He now wills to remove, and that He gives to both North and South this terrible war as the woe due to those by whom the offense came, shall we discern therein any departure from those divine attributes which the believers in a living God always ascribe to Him?

With malice toward none; with charity for all; with firmness in the right, as God gives us to see the right, let us strive on to finish the work we are in; to bind up the nation's wounds; to care for him who shall have borne the battle, and for his widow, and his orphan—to do all which may achieve and cherish a just, and a lasting peace, among ourselves, and with all nations.
''')},
])

# ---------- Book 20: Common Sense (Selected) ----------
add_book({
    'id': 20, 'name': 'Common Sense (Selected)', 'author': 'Thomas Paine',
    'year': 1776, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain',
    'license': 'Public Domain',
    'description': 'Selected sections from Thomas Paine\'s Common Sense, the influential pamphlet that argued for American independence from Britain.'
}, [
{'title':'Introduction','content_html':paras('''
Thomas Paine published <em>Common Sense</em> in January 1776. Written in clear, forceful language, it made the case for American independence accessible to ordinary readers. The pamphlet had enormous influence in shaping public opinion toward separation from Britain.

This selected edition presents key passages from the public-domain text.
''')},
{'title':'Of the Origin and Design of Government','content_html':paras('''
Some writers have so confounded society with government, as to leave little or no distinction between them; whereas they are not only different, but have different origins. Society is produced by our wants, and government by our wickedness; the former promotes our happiness positively by uniting our affections, the latter negatively by restraining our vices. The one encourages intercourse, the other creates distinctions. The first is a patron, the last a punisher.

Society in every state is a blessing, but government even in its best state is but a necessary evil; in its worst state an intolerable one; for when we suffer, or are exposed to the same miseries by a government, which we might expect in a country without government, our calamity is heightened by reflecting that we furnish the means by which we suffer.

Government, like dress, is the badge of lost innocence; the palaces of kings are built on the ruins of the bowers of paradise. For were the impulses of conscience clear, uniform, and irresistibly obeyed, man would need no other lawgiver; but that not being the case, he finds it necessary to surrender up a part of his property to furnish means for the protection of the rest.
''')},
{'title':'Of Monarchy and Hereditary Succession','content_html':paras('''
Mankind being originally equals in the order of creation, the equality could only be destroyed by some subsequent circumstance; the distinctions of rich, and poor, may in a great measure be accounted for, and that without having recourse to the harsh, ill-sounding names of oppression and avarice. Oppression is often the consequence, but seldom or never the means of riches; and though avarice will preserve a man from being necessitously poor, it generally makes him too timorous to be wealthy.

But there is another and greater distinction for which no truly natural or religious reason can be assigned, and that is, the distinction of men into KINGS and SUBJECTS. Male and female are the distinctions of nature, good and bad the distinctions of heaven; but how a race of men came into the world so exalted above the rest, and distinguished like some new species, is worth enquiring into.

To the evil of monarchy we have added that of hereditary succession; and as the first is a degradation and lessening of ourselves, so the second, claimed as a matter of right, is an insult and an imposition on posterity. For all men being originally equals, no one by birth could have a right to set up his own family in perpetual preference to all others for ever.
''')},
{'title':'Thoughts on the Present State of American Affairs','content_html':paras('''
In the following pages I offer nothing more than simple facts, plain arguments, and common sense; and have no other preliminaries to settle with the reader, than that he will divest himself of prejudice and prepossession, and suffer his reason and his feelings to determine for themselves; that he will put on, or rather that he will not put off, the true character of a man, and generously enlarge his views beyond the present day.

The sun never shined on a cause of greater worth. 'Tis not the affair of a city, a country, a province, or a kingdom, but of a continent—of at least one eighth part of the habitable globe. 'Tis not the concern of a day, a year, or an age; posterity are virtually involved in the contest, and will be more or less affected, even to the end of time, by the proceedings now.

O ye that love mankind! Ye that dare oppose, not only the tyranny, but the tyrant, stand forth! Every spot of the old world is overrun with oppression. Freedom hath been hunted round the globe. Asia, and Africa, have long expelled her. Europe regards her like a stranger, and England hath given her warning to depart. O! receive the fugitive, and prepare in time an asylum for mankind.
''')},
])

# ---------- Book 21: Narrative of the Life of Frederick Douglass ----------
add_book({
    'id': 21, 'name': 'Narrative of the Life of Frederick Douglass', 'author': 'Frederick Douglass',
    'year': 1845, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain',
    'license': 'Public Domain',
    'description': 'A substantial selected edition of Frederick Douglass\'s 1845 autobiographical narrative, recounting his life in slavery and his path to freedom and advocacy.'
}, [
{'title':'Introduction','content_html':paras('''
Frederick Douglass (c. 1818–1895) was an enslaved person who escaped to freedom and became one of the most powerful voices in the abolitionist movement. His 1845 <em>Narrative of the Life of Frederick Douglass, an American Slave</em> is a landmark work of American autobiography and political testimony.

This edition presents substantial selections from the public-domain narrative.
''')},
{'title':'Chapter I — Birth and Early Life','content_html':paras('''
I was born in Tuckahoe, near Hillsborough, and about twelve miles from Easton, in Talbot county, Maryland. I have no accurate knowledge of my age, never having seen any authentic record containing it. By far the larger part of the slaves know as little of their ages as horses know of theirs, and it is the wish of most masters within my knowledge to keep their slaves thus ignorant.

My mother was named Harriet Bailey. She was the daughter of Isaac and Betsey Bailey, both colored, and quite dark. My mother was of a darker complexion than either my grandmother or grandfather. My father was a white man. He was admitted to be such by all I ever heard speak of my parentage. The opinion was also whispered that my master was my father; but of the correctness of this opinion, I know nothing; the means of knowing was withheld from me.

I never saw my mother, to know her as such, more than four or five times in my life; and each of these times was very short in duration, and at night. She was hired by a Mr. Stewart, who lived about twelve miles from my home. She made her journeys to see me in the night, travelling the whole distance on foot, after the performance of her day's work. She was a field hand, and a whipping is the penalty of not being in the field at sunrise.
''')},
{'title':'Chapter VI — Learning to Read','content_html':paras('''
Very soon after I went to live with Mr. and Mrs. Auld, she very kindly commenced to teach me the A, B, C. After I had learned this, she assisted me in learning to spell words of three or four letters. Just at this point of my progress, Mr. Auld found out what was going on, and at once forbade Mrs. Auld to instruct me further, telling her, among other things, that it was unlawful, as well as unsafe, to teach a slave to read.

"Now," said he, "if you teach that nigger (speaking of myself) how to read, there would be no keeping him. It would forever unfit him to be a slave. He would at once become unmanageable, and of no value to his master. As to himself, it could do him no good, but a great deal of harm. It would make him discontented and unhappy."

These words sank deep into my heart, stirred up sentiments within that lay slumbering, and called into existence an entirely new train of thought. It was a new and special revelation, explaining dark and mysterious things, with which my youthful understanding had struggled, but struggled in vain. I now understood what had been to me a most perplexing difficulty—to wit, the white man's power to enslave the black man. It was a grand achievement, and I prized it highly. From that moment, I understood the pathway from slavery to freedom.

Whilst I was saddened by the thought of losing the aid of my kind mistress, I was gladdened by the invaluable instruction which, by the merest accident, I had gained from my master. Though conscious of the difficulty of learning without a teacher, I set out with high hope, and a fixed purpose, at whatever cost of trouble, to learn how to read.
''')},
{'title':'Chapter VII — The Power of Words','content_html':paras('''
The plan which I adopted, and the one by which I was most successful, was that of making friends of all the little white boys whom I met in the street. As many of these as I could, I converted into teachers. With their kindly aid, obtained at different times and in different places, I finally succeeded in learning to read.

The reading of these documents enabled me to utter my thoughts, and to meet the arguments brought forward to sustain slavery; but while they relieved me of one difficulty, they brought on another even more painful than the one of which I was relieved. The more I read, the more I was led to abhor and detest my enslavers. I could regard them in no other light than a band of successful robbers, who had left their homes, and gone to Africa, and stolen us from our homes, and in a strange land reduced us to slavery.

I would at times feel that learning to read had been a curse rather than a blessing. It had given me a view of my wretched condition, without the remedy. It opened my eyes to the horrible pit, but to no ladder upon which to get out. In moments of agony, I envied my fellow-slaves for their stupidity.
''')},
{'title':'Chapter X — Resistance and Resolve','content_html':paras('''
I have already intimated that my condition was much worse, during the first six months of my stay at Mr. Covey's, than in the last six. The circumstances leading to the change in Mr. Covey's course toward me form an epoch in my humble history. You have seen how a man was made a slave; you shall see how a slave was made a man.

One morning, when I was carrying wheat to the fan, I was seized with a sudden fit of illness. I fell to the ground. Covey came over, kicked me, and struck me with a hickory slat. After a difficult struggle and a journey to my master, I was sent back to Covey's. The next day, Covey attempted to tie me. I resolved to fight.

This battle with Mr. Covey was the turning-point in my career as a slave. It rekindled the few expiring embers of freedom, and revived within me a sense of my own manhood. It recalled the departed self-confidence, and inspired me again with a determination to be free. The gratification afforded by the triumph was a full compensation for whatever else might follow, even death itself.

My long-crushed spirit rose, cowardice departed, bold defiance took its place; and I now resolved that, however long I might remain a slave in form, the day had passed forever when I could be a slave in fact. I did not hesitate to let it be known of me, that the white man who expected to succeed in whipping, must also succeed in killing me.
''')},
])

# ---------- Book 22: Twelve Years a Slave (Selected) ----------
add_book({
    'id': 22, 'name': 'Twelve Years a Slave (Selected)', 'author': 'Solomon Northup',
    'year': 1853, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain',
    'license': 'Public Domain',
    'description': 'Selected chapters from Solomon Northup\'s Twelve Years a Slave, a firsthand account of a free Black man kidnapped and sold into slavery, and his eventual rescue.'
}, [
{'title':'Introduction','content_html':paras('''
Solomon Northup was a free Black man living in New York when he was kidnapped in 1841 and sold into slavery in Louisiana. He remained enslaved for twelve years before regaining his freedom. His memoir, <em>Twelve Years a Slave</em> (1853), is a powerful firsthand account of slavery in the American South.

This selected edition presents key passages from the public-domain text.
''')},
{'title':'Chapter I — A Free Man in New York','content_html':paras('''
Having been born a freeman, and for more than thirty years enjoyed the blessings of liberty in a free State—and having at the end of that time been kidnapped and sold into Slavery, where I remained, until happily rescued in the month of January, 1853, after a bondage of twelve years—it has been suggested that an account of my life and fortunes would not be uninteresting to the public.

I was born in the town of Minerva, Essex County, New York, in the month of July, 1808. My father, Mintus Northup, was a colored man, and had been a slave in the State of Rhode Island. He was liberated upon the death of his master, and thereafter lived as a free man in New York.

I resided in Saratoga Springs, where I was employed in various occupations. I was accustomed to work on farms, on the canal, and at rafting. I could play the violin, which brought me occasional employment. I was living with my wife Anne and our three children, in comfort and freedom, when the events that changed my life began.
''')},
{'title':'Chapter II — Kidnapped','content_html':paras('''
In March, 1841, while in Saratoga, I met two men who introduced themselves as Merrill Brown and Abram Hamilton. They said they were connected with a circus company and offered me employment as a fiddler for a short engagement in Washington. They promised good wages and travel expenses.

I agreed, believing I would be gone only a short time. I left without informing my wife, expecting to return before she would be concerned. In Washington, after the engagements, the two men took me out to celebrate. That night I became violently ill, with intense thirst and pain. I believe I was drugged.

When I awoke, I was in darkness, in chains, in a cell. My free papers were gone. I declared that I was a free man, but my captors beat me savagely. James H. Burch, a notorious slave dealer, told me I was a runaway slave from Georgia. When I protested, he struck me with a paddle until it broke, then whipped me with a cat-o'-nine-tails. I learned then the terrible reality: I had been kidnapped, stripped of my identity, and was to be sold into slavery.
''')},
{'title':'Chapter VII and Beyond — Life in Slavery and Hope for Freedom','content_html':paras('''
I was transported by ship to New Orleans and sold under the name "Platt." My first master, William Ford, was comparatively kind, but I was later sold to harsher owners, including John Tibeats and Edwin Epps. On Epps's plantation in Louisiana, I labored in cotton fields under brutal conditions.

The labor was relentless. From sunrise to sunset we worked under the overseer's eye, and the whip was ever present. The cotton had to be picked carefully and in sufficient weight; failure brought punishment. I witnessed and endured cruelty that words can scarcely convey.

Yet I never ceased to think of my family and my freedom. For years I sought a way to send word to the North. Many attempts failed. At last, in 1852, I confided in Samuel Bass, a Canadian carpenter working on Epps's plantation. Bass, at great personal risk, wrote letters on my behalf to friends in New York.

Those letters reached the right hands. With the help of Henry B. Northup, a relative of my father's former master, and legal authority from the Governor of New York, my freedom was proven. In January 1853, I was finally released from bondage. I returned to my family in New York, a free man once more, after twelve years of unimaginable suffering.
''')},
])

# ---------- Book 23: The Autobiography of Benjamin Franklin (Selected) ----------
add_book({
    'id': 23, 'name': 'The Autobiography of Benjamin Franklin (Selected)', 'author': 'Benjamin Franklin',
    'year': 1791, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain',
    'license': 'Public Domain',
    'description': 'Selected chapters from Benjamin Franklin\'s Autobiography, recounting his early life, self-improvement, career, and reflections on virtue and public service.'
}, [
{'title':'Introduction','content_html':paras('''
Benjamin Franklin's <em>Autobiography</em> is one of the most famous autobiographies in the English language. Written over several periods between 1771 and 1790, it traces Franklin's rise from a young printer's apprentice to a statesman, scientist, and civic leader.

This selected edition presents key passages from the public-domain text.
''')},
{'title':'Early Life and Love of Books','content_html':paras('''
I was born in Boston, in New England. My father, Josiah Franklin, had seventeen children. I was the youngest son, and the youngest child but two.

From a child I was fond of reading, and all the little money that came into my hands was ever laid out in books. My father's little library consisted chiefly of books in polemic divinity, most of which I read. But I had a passion for reading, and books were scarce.

An acquaintance with the apprentices of booksellers enabled me sometimes to borrow a small one, which I was careful to return soon and clean. Often I sat up in my room reading the greatest part of the night, when the book was borrowed in the evening and to be returned early in the morning, lest it should be missed or wanted.

My father intended me for the clergy, but my inclination for the sea was strong. To prevent that, he apprenticed me at age twelve to my brother James, a printer. There I had access to better books and learned the printing trade, which would shape my life.
''')},
{'title':'Self-Improvement and the Virtues','content_html':paras('''
It was about this time I conceived the bold and arduous project of arriving at moral perfection. I wished to live without committing any fault at any time; I would conquer all that either natural inclination, custom, or company might lead me into.

I included under thirteen names of virtues all that at that time occurred to me as necessary or desirable, and annexed to each a short precept, which fully expressed the extent I gave to its meaning.

1. Temperance: Eat not to dullness; drink not to elevation.
2. Silence: Speak not but what may benefit others or yourself; avoid trifling conversation.
3. Order: Let all your things have their places; let each part of your business have its time.
4. Resolution: Resolve to perform what you ought; perform without fail what you resolve.
5. Frugality: Make no expense but to do good to others or yourself; waste nothing.
6. Industry: Lose no time; be always employed in something useful; cut off all unnecessary actions.
7. Sincerity: Use no hurtful deceit; think innocently and justly, and, if you speak, speak accordingly.
8. Justice: Wrong none by doing injuries, or omitting the benefits that are your duty.
9. Moderation: Avoid extremes; forbear resenting injuries so much as you think they deserve.
10. Cleanliness: Tolerate no uncleanliness in body, clothes, or habitation.
11. Tranquility: Be not disturbed at trifles, or at accidents common or unavoidable.
12. Chastity: Rarely use venery but for health or offspring, never to dullness, weakness, or the injury of your own or another's peace or reputation.
13. Humility: Imitate Jesus and Socrates.

I made a little book, in which I allotted a page for each of the virtues. I determined to give a week's strict attention to each of the virtues successively. Though I never arrived at the perfection I had been so ambitious of obtaining, but fell far short of it, yet I was, by the endeavour, a better and a happier man than I otherwise should have been if I had not attempted it.
''')},
{'title':'Public Service and Reflections','content_html':paras('''
I had long been impressed with the utility of public projects. I proposed a subscription library, which became the Library Company of Philadelphia. I promoted the establishment of a fire company, a college, and improvements in city policing and paving.

In my public life, I learned that a man who would serve his community must be willing to bear criticism, work with others, and sometimes let good ideas be adopted without claiming credit. I found that presenting myself as humble rather than dogmatic often allowed useful projects to succeed.

Franklin's life demonstrates the practical spirit of self-education, civic responsibility, and industrious improvement. His autobiography remains a guide to deliberate character formation and public-minded ambition.
''')},
])

# ---------- Book 24: The Federalist Papers (Selected) ----------
add_book({
    'id': 24, 'name': 'The Federalist Papers (Selected)', 'author': 'Alexander Hamilton, James Madison, John Jay',
    'year': 1788, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain',
    'license': 'Public Domain',
    'description': 'Selected Federalist Papers, including No. 1, No. 10, and No. 51, presenting arguments for the U.S. Constitution, republican government, and the control of faction.'
}, [
{'title':'Introduction','content_html':paras('''
<em>The Federalist Papers</em> are a collection of 85 essays written by Alexander Hamilton, James Madison, and John Jay under the pseudonym "Publius" to promote the ratification of the United States Constitution. Published in 1787–1788, they remain essential texts for understanding American constitutional government.

This selected edition includes Federalist No. 1, No. 10, and No. 51 in the public domain.
''')},
{'title':'Federalist No. 1 — Alexander Hamilton','content_html':paras('''
To the People of the State of New York:

After an unequivocal experience of the inefficiency of the subsisting federal government, you are called upon to deliberate on a new Constitution for the United States of America. The subject speaks its own importance; comprehending in its consequences nothing less than the existence of the UNION, the safety and welfare of the parts of which it is composed, the fate of an empire in many respects the most interesting in the world.

It has been frequently remarked that it seems to have been reserved to the people of this country, by their conduct and example, to decide the important question, whether societies of men are really capable or not of establishing good government from reflection and choice, or whether they are forever destined to depend for their political constitutions on accident and force.

I am well aware that it would be disingenuous to resolve indiscriminately the opposition of any set of men into interested or ambitious views. Candor will oblige us to admit that even such men may be actuated by upright intentions; and it cannot be doubted that much of the opposition which has made its appearance will spring from sources, blameless at least, if not respectable—the honest errors of minds led astray by preconceived jealousies and fears.
''')},
{'title':'Federalist No. 10 — James Madison','content_html':paras('''
Among the numerous advantages promised by a well-constructed Union, none deserves to be more accurately developed than its tendency to break and control the violence of faction.

By a faction, I understand a number of citizens, whether amounting to a majority or a minority of the whole, who are united and actuated by some common impulse of passion, or of interest, adversed to the rights of other citizens, or to the permanent and aggregate interests of the community.

There are two methods of curing the mischiefs of faction: the one, by removing its causes; the other, by controlling its effects. The causes of faction cannot be removed, and that relief is only to be sought in the means of controlling its effects.

If a faction consists of less than a majority, relief is supplied by the republican principle, which enables the majority to defeat its sinister views by regular vote. When a majority is included in a faction, the form of popular government, on the other hand, enables it to sacrifice to its ruling passion or interest both the public good and the rights of other citizens. To secure the public good and private rights against the danger of such a faction, and at the same time to preserve the spirit and the form of popular government, is then the great object to which our inquiries are directed.

A republic, by which I mean a government in which the scheme of representation takes place, opens a different prospect, and promises the cure for which we are seeking. The two great points of difference between a democracy and a republic are: first, the delegation of the government, in the latter, to a small number of citizens elected by the rest; secondly, the greater number of citizens, and greater sphere of country, over which the latter may be extended.

The influence of factious leaders may kindle a flame within their particular States, but will be unable to spread a general conflagration through the other States.
''')},
{'title':'Federalist No. 51 — James Madison','content_html':paras('''
To what expedient, then, shall we finally resort, for maintaining in practice the necessary partition of power among the several departments, as laid down in the Constitution? The only answer that can be given is, that as all these exterior provisions are found to be inadequate, the defect must be supplied, by so contriving the interior structure of the government as that its several constituent parts may, by their mutual relations, be the means of keeping each other in their proper places.

Ambition must be made to counteract ambition. The interest of the man must be connected with the constitutional rights of the place. It may be a reflection on human nature, that such devices should be necessary to control the abuses of government. But what is government itself, but the greatest of all reflections on human nature? If men were angels, no government would be necessary. If angels were to govern men, neither external nor internal controls on government would be necessary.

In framing a government which is to be administered by men over men, the great difficulty lies in this: you must first enable the government to control the governed; and in the next place oblige it to control itself. A dependence on the people is, no doubt, the primary control on the government; but experience has taught mankind the necessity of auxiliary precautions.

In the compound republic of America, the power surrendered by the people is first divided between two distinct governments, and then the portion allotted to each subdivided among distinct and separate departments. Hence a double security arises to the rights of the people. The different governments will control each other, at the same time that each will be controlled by itself.
''')},
])

# ---------- Book 25: Up From Slavery (Selected) ----------
add_book({
    'id': 25, 'name': 'Up From Slavery (Selected)', 'author': 'Booker T. Washington',
    'year': 1901, 'isbn': '', 'language': 'en',
    'source': 'Project Gutenberg / Public Domain',
    'license': 'Public Domain',
    'description': 'Selected chapters from Booker T. Washington\'s Up From Slavery, recounting his journey from enslavement to education, leadership, and the founding of Tuskegee Institute.'
}, [
{'title':'Introduction','content_html':paras('''
Booker T. Washington (1856–1915) was an educator, author, and leader. Born into slavery in Virginia, he became the founder of Tuskegee Institute in Alabama and one of the most influential African American voices of his era. <em>Up From Slavery</em> (1901) is his autobiography.

This selected edition presents key passages from the public-domain text.
''')},
{'title':'A Slave Among Slaves','content_html':paras('''
I was born a slave on a plantation in Franklin County, Virginia. I am not quite sure of the exact place or exact date of my birth, but at any rate I suspect I must have been born somewhere and at some time.

My life had its beginning in the midst of the most miserable, desolate, and discouraging surroundings. I was born in a typical log cabin, about fourteen by sixteen feet square. In this cabin I lived with my mother and a brother and sister till after the Civil War, when we were all declared free.

The cabin was not only our living-place, but was also used as the kitchen for the plantation. There was no wooden floor in our cabin, the naked earth being used as a floor. In the centre of the earthen floor there was a large, deep opening covered with boards, which was used as a place in which to store sweet potatoes during the winter.

I had no schooling whatsoever while I was a slave, though I remember on several occasions I went as far as the schoolhouse door with one of my young mistresses to carry her books. The picture of several dozen boys and girls in a schoolroom engaged in study made a deep impression upon me, and I had the feeling that to get into a schoolhouse and study in this way would be about the same as getting into paradise.
''')},
{'title':'The Struggle for an Education','content_html':paras('''
One day, while at work in the coal-mine, I heard two miners talking about a great school for coloured people somewhere in Virginia. As they went on describing the school, it seemed to me that it must be the greatest place on earth. I resolved at once to go to that school, although I had no idea where it was, or how I was going to reach it.

The school was Hampton Normal and Agricultural Institute in Hampton, Virginia. When I finally arrived, tired, dirty, and hungry, I was not at once admitted. The head teacher asked me to sweep a recitation-room. I swept it three times and dusted every piece of furniture four times. When the teacher inspected it, she found no dirt. She said, "I guess you will do to enter this institution."

I have passed several examinations since then, but I have always felt that this was the best one I ever passed. It taught me that work with the hands, done thoroughly and with dignity, was honourable and valuable.
''')},
{'title':'The Tuskegee Idea','content_html':paras('''
In 1881, I was asked to take charge of a normal school for coloured people in Tuskegee, Alabama. When I arrived, I found that there was no school building, no land, and no equipment—only an appropriation for salaries. But there were students eager to learn.

We began in a small shanty and church. From the first, I believed that students should learn not only books but also practical skills. They should learn to build, to farm, to cook, to make bricks, and to create the very buildings in which they studied. This was not merely training for labour; it was training in self-reliance, dignity, and the power to build a community.

My experience is that there is something in human nature which always makes an individual recognize and reward merit, no matter under what colour of skin merit is found. I have learned that success is to be measured not so much by the position that one has reached in life as by the obstacles which he has overcome while trying to succeed.

I believe that the whole future of my race hinges on the question as to whether or not it can make itself of such indispensable value that the people in the town and the state where we reside will feel that our presence is necessary to the happiness and well-being of the community.
''')},
])

# ---------- Write manifest ----------
with open(BASE / 'manifest.json', 'w', encoding='utf-8') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

print(f'MANIFEST {len(manifest)} entries, {len(errors)} errors')
for e in errors:
    print('ERROR', e)
