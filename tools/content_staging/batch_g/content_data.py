# -*- coding: utf-8 -*-
from html import escape as esc

def p(t): return f"<p>{t}</p>"
def h2(t): return f"<h2>{esc(t)}</h2>"
def h3(t): return f"<h3>{esc(t)}</h3>"
def ul(items): return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"
def ol(items): return "<ol>" + "".join(f"<li>{i}</li>" for i in items) + "</ol>"
def bq(t): return f"<blockquote>{t}</blockquote>"
def note(t): return f'<div class="note">{t}</div>'
def chap(title, *parts): return {"title": title, "body_html": f"<h1>{esc(title)}</h1>" + "\n".join(parts)}

BOOKS = {}

BOOKS[128] = {
"description": "Panduan studi lengkap untuk Emile, atau Tentang Pendidikan karya Jean-Jacques Rousseau. Buku ini merangkum gagasan utama, konteks sejarah, dan relevansi pendidikan modern.",
"chapters": [
  chap("Pendahuluan: Rousseau dan Emile",
    p("Jean-Jacques Rousseau (1712–1778) adalah filsuf Jenewa yang gagasannya mengubah cara Eropa memikirkan pendidikan, politik, dan hakikat manusia. Karyanya <em>Émile, ou De l'éducation</em> (1762) adalah risalah pendidikan yang ditulis dalam bentuk narasi fiksi tentang seorang anak bernama Émile dan tutornya. Buku ini bukan sekadar manual mengajar; ia adalah pernyataan filosofis tentang kebebasan, perkembangan alami, dan tujuan pendidikan."),
    p("Rousseau menulis Emile pada masa ketika pendidikan formal sering menekankan hafalan, disiplin kaku, dan penyesuaian sosial dini. Ia menantang asumsi itu dengan argumen radikal: anak bukan orang dewasa kecil. Anak memiliki cara memahami dunia yang khas pada setiap tahap perkembangan. Pendidikan yang baik bekerja <em>bersama</em> alam, bukan melawannya."),
    note("<strong>Catatan studi:</strong> Panduan ini adalah adaptasi edukatif. Kutipan singkat dari teks domain publik Rousseau digunakan untuk tujuan pembelajaran dan analisis."),
    h3("Tujuan Belajar"),
    ul([
      "Memahami struktur dan gagasan utama Emile.",
      "Mengenali tahap-tahap perkembangan pendidikan menurut Rousseau.",
      "Mengevaluasi relevansi dan keterbatasan gagasan Rousseau bagi pendidikan masa kini."
    ])
  ),
  chap("Konteks Sejarah dan Kehidupan Rousseau",
    p("Emile diterbitkan pada 1762, tahun yang sama dengan <em>The Social Contract</em>. Kedua karya itu memicu kontroversi. Otoritas Paris dan Jenewa mengecam buku ini, dan Rousseau terpaksa melarikan diri. Namun pengaruh intelektualnya bertahan lama, menginspirasi pemikir pendidikan dari Pestalozzi hingga Dewey."),
    p("Rousseau tumbuh dalam lingkungan yang kompleks: ibunya meninggal saat melahirkan, hubungannya dengan ayah tidak stabil, dan ia mengalami berbagai pekerjaan sebelum menjadi penulis. Pengalaman hidup ini membentuk kepekaannya terhadap ketergantungan, kebebasan, dan pembentukan karakter."),
    h3("Latar Abad Pencerahan"),
    p("Abad ke-18 Eropa dipenuhi perdebatan tentang akal, sains, agama, dan hak individu. Rousseau ikut dalam percakapan itu tetapi juga mengkritiknya. Ia percaya kemajuan peradaban dapat merusak kebaikan alami manusia jika tidak diimbangi oleh pendidikan moral yang tepat."),
    bq("“Everything is good as it leaves the hands of the Author of things; everything degenerates in the hands of man.” — Rousseau, <em>Emile</em>, Book I (public domain)")
  ),
  chap("Buku I: Masa Bayi dan Pendidikan Awal",
    p("Buku I berfokus pada tahun-tahun pertama kehidupan. Rousseau menekankan bahwa pendidikan dimulai sejak lahir, bahkan sejak sebelum lahir melalui kesehatan dan keadaan ibu. Ia mengkritik praktik membedong bayi terlalu ketat, menyerahkan pengasuhan sepenuhnya kepada pengasuh, dan memperlakukan bayi sebagai objek kenyamanan orang dewasa."),
    h3("Prinsip-Prinsip Utama"),
    ul([
      "<strong>Kebebasan bergerak:</strong> Bayi perlu ruang untuk menggerakkan tubuhnya agar berkembang secara alami.",
      "<strong>Pengalaman langsung:</strong> Anak belajar melalui sensasi dan interaksi dengan lingkungan.",
      "<strong>Kesabaran orang dewasa:</strong> Jangan memaksa bayi memahami logika dewasa.",
      "<strong>Kesehatan fisik:</strong> Tubuh yang kuat mendukung perkembangan mental dan moral."
    ]),
    p("Rousseau juga menekankan peran ibu dan ayah. Ia mengkritik orang tua yang menyerahkan pendidikan moral anak kepada orang lain demi kenyamanan sosial. Bagi Rousseau, pengasuhan adalah tanggung jawab etis, bukan sekadar tugas domestik."),
    h3("Refleksi"),
    p("Banyak gagasan Rousseau tentang kebebasan bergerak dan perhatian terhadap kebutuhan anak kini didukung oleh penelitian perkembangan anak. Namun pembaca modern juga perlu membaca secara kritis pandangannya tentang peran gender, yang mencerminkan batas zamannya.")
  ),
  chap("Buku II: Masa Kanak-Kanak (Usia 2–12)",
    p("Pada tahap ini, Rousseau menyebut masa kanak-kanak sebagai 'tidur akal'. Ia tidak bermaksud anak tidak berpikir, tetapi bahwa penalaran abstrak belum matang. Pendidikan seharusnya tidak memaksakan pelajaran moral atau intelektual yang belum bisa dipahami anak secara bermakna."),
    h3("Pendidikan Negatif"),
    p("Konsep terkenal Rousseau adalah <em>pendidikan negatif</em>: bukan berarti tidak mendidik, tetapi menahan diri dari mengisi anak dengan pelajaran yang prematur. Guru melindungi anak dari kebiasaan buruk, bahaya, dan prasangka, sambil memberi ruang bagi pengalaman belajar alami."),
    ul([
      "Belajar dari konsekuensi alami, bukan hukuman arbitrer.",
      "Mengutamakan pengalaman indrawi dan aktivitas fisik.",
      "Menghindari pengajaran verbal yang kosong bagi anak.",
      "Membiarkan rasa ingin tahu tumbuh dari kebutuhan nyata."
    ]),
    bq("“The first education ought to be purely negative.” — Rousseau, <em>Emile</em>, Book II (public domain)")
    ,
    p("Contoh klasik dalam Emile adalah pelajaran tentang properti melalui kebun. Alih-alih menghafal aturan, anak memahami arti memiliki dan merawat melalui pengalaman menanam dan kehilangan hasilnya. Rousseau ingin pelajaran moral tumbuh dari situasi nyata.")
  ),
  chap("Buku III: Usia 12–15 dan Belajar dari Kegunaan",
    p("Buku III menggambarkan tahap ketika anak mulai mampu belajar keterampilan dan pengetahuan yang lebih terstruktur. Rousseau menyebut usia ini sebagai masa kekuatan dan kegunaan. Emile belajar bukan untuk pamer kecerdasan, tetapi karena pengetahuan membantu ia menghadapi dunia."),
    h3("Kurikulum Berbasis Kegunaan"),
    p("Rousseau menekankan belajar melalui masalah nyata. Misalnya, alih-alih langsung diajari astronomi dari buku, Emile mungkin belajar orientasi arah karena tersesat. Dari kebutuhan itu, ia menemukan nilai peta, bintang, dan pengamatan."),
    ul([
      "Ilmu dipelajari karena relevan dengan kehidupan.",
      "Keterampilan tangan, seperti pertukangan, memiliki nilai pendidikan.",
      "Buku dibatasi; pengalaman dan penyelidikan lebih diutamakan.",
      "Anak belajar menilai manfaat pengetahuan, bukan sekadar mengumpulkannya."
    ]),
    h3("Robinson Crusoe sebagai Model"),
    p("Rousseau memuji <em>Robinson Crusoe</em> sebagai buku yang cocok untuk Emile karena menggambarkan manusia yang belajar bertahan, membuat alat, dan memecahkan masalah secara mandiri. Pilihan ini menunjukkan selera Rousseau terhadap pendidikan praktis dan kemandirian.")
  ),
  chap("Buku IV: Remaja, Akal Budi, dan Pendidikan Moral",
    p("Buku IV memasuki masa remaja, ketika emosi, kesadaran sosial, dan penalaran moral berkembang. Rousseau percaya pendidikan moral harus diperkenalkan dengan hati-hati pada tahap ini. Remaja mulai memahami hubungan dengan orang lain, penderitaan, dan gagasan tentang keadilan."),
    h3("Pendidikan Agama dan Moral"),
    p("Bagian terkenal dari Buku IV adalah 'Pengakuan Iman seorang Pendeta Savoyard'. Melalui tokoh ini, Rousseau menyampaikan pandangan spiritual yang menekankan hati nurani, kekaguman pada tatanan alam, dan moralitas. Bagian ini juga yang memicu kecaman agama terhadap buku tersebut."),
    p("Terlepas dari kontroversi teologisnya, inti pedagogisnya adalah bahwa keyakinan moral tidak boleh dipaksakan sebagai hafalan dogma. Remaja perlu mengembangkan kapasitas menilai, merasakan empati, dan memahami alasan di balik nilai."),
    h3("Empati dan Kehidupan Sosial"),
    ul([
      "Mengembangkan kepekaan terhadap penderitaan orang lain.",
      "Belajar membandingkan diri secara sehat, bukan sombong.",
      "Memahami bahwa kebebasan pribadi berkaitan dengan tanggung jawab sosial.",
      "Membentuk hati nurani melalui pengalaman dan refleksi."
    ])
  ),
  chap("Buku V: Sophie, Keluarga, dan Kritik Modern",
    p("Buku V memperkenalkan Sophie, pasangan ideal bagi Emile. Bagian ini paling banyak dikritik oleh pembaca modern karena Rousseau menggambarkan pendidikan perempuan terutama untuk peran domestik dan pelengkap bagi laki-laki. Kritik ini penting: kita dapat belajar dari wawasan Rousseau tentang perkembangan anak tanpa menerima semua asumsi gendernya."),
    h3("Membaca Secara Kritis"),
    p("Studi yang baik tidak hanya memuji teks klasik. Ia juga bertanya: siapa yang diuntungkan, siapa yang tidak terlihat, dan asumsi apa yang dibawa oleh zaman? Dalam hal ini, Emile menawarkan pelajaran ganda: keberanian memikirkan ulang pendidikan, dan keterbatasan perspektif sejarah penulisnya."),
    note("<strong>Diskusi kelas:</strong> Bagian mana dari Emile yang masih relevan? Bagian mana yang perlu ditolak atau diperbarui?"),
    h3("Relevansi untuk Pendidikan Kini"),
    ul([
      "Pembelajaran berbasis pengalaman dan proyek.",
      "Penghargaan terhadap tahap perkembangan anak.",
      "Pentingnya motivasi intrinsik.",
      "Keseimbangan antara kebebasan belajar dan bimbingan."
    ]),
    p("Rousseau mengingatkan pendidik bahwa anak bukan wadah kosong untuk diisi informasi. Pendidikan adalah proses menumbuhkan manusia yang mampu berpikir, merasakan, dan hidup bersama orang lain.")
  ),
  chap("Rangkuman, Istilah Kunci, dan Pertanyaan Refleksi",
    h3("Istilah Kunci"),
    ul([
      "<strong>Pendidikan negatif:</strong> Menunda pengajaran prematur dan melindungi anak dari pengaruh buruk.",
      "<strong>Perkembangan alami:</strong> Gagasan bahwa anak berkembang melalui tahap-tahap yang perlu dihormati.",
      "<strong>Belajar dari pengalaman:</strong> Pengetahuan diperoleh melalui situasi nyata dan konsekuensi.",
      "<strong>Hati nurani:</strong> Kemampuan moral batin untuk menilai benar dan salah."
    ]),
    h3("Pertanyaan Refleksi"),
    ol([
      "Apakah pembatasan 'pendidikan negatif' masih cocok dalam dunia informasi digital?",
      "Bagaimana guru dapat menyeimbangkan kebebasan anak dengan kurikulum yang terstruktur?",
      "Apa kritik terbesar Anda terhadap Emile?",
      "Bagaimana gagasan Rousseau dapat diterapkan di kelas tanpa mengabaikan kesetaraan gender?"
    ]),
    p("Emile tetap penting karena memaksa kita memeriksa ulang tujuan pendidikan. Apakah sekolah hanya menghasilkan kepatuhan, atau membantu manusia bertumbuh menjadi pribadi yang bebas, bertanggung jawab, dan berbelas kasih? Pertanyaan Rousseau ini masih hidup hingga sekarang."),
    p('<div class="footer">Panduan studi edukatif ini disusun oleh Pustaka Namlah. Teks Rousseau yang dikutip berada dalam domain publik.</div>')
  ),
]
}

BOOKS[129] = {
"description": "Panduan pemikiran John Dewey tentang sekolah, masyarakat, dan pendidikan progresif. Disusun dalam bahasa Indonesia untuk pelajar, guru, dan pembaca umum.",
"chapters": [
  chap("Pendahuluan: John Dewey dan Pendidikan Progresif",
    p("John Dewey (1859–1952) adalah filsuf, psikolog, dan reformis pendidikan Amerika Serikat. Ia dikenal sebagai salah satu tokoh utama pendidikan progresif. Dalam <em>The School and Society</em> (1899), Dewey membahas hubungan antara sekolah dan perubahan sosial besar yang dibawa oleh industrialisasi."),
    p("Dewey melihat bahwa sekolah tradisional sering terpisah dari kehidupan nyata anak. Ruang kelas bisa menjadi tempat pasif, di mana murid duduk, mendengar, dan menghafal. Dewey mengusulkan arah berbeda: sekolah harus menjadi komunitas kecil yang hidup, tempat anak belajar melalui pengalaman, kerja sama, dan pemecahan masalah."),
    note("<strong>Catatan:</strong> Ini adalah panduan edukatif berbahasa Indonesia berdasarkan gagasan domain publik Dewey. Kutipan singkat diterjemahkan untuk tujuan belajar.")
  ),
  chap("Sekolah sebagai Lembaga Sosial",
    p("Dewey berargumen bahwa sekolah bukan hanya tempat menyiapkan anak untuk masa depan. Sekolah adalah bagian dari kehidupan sosial sekarang. Anak membawa pengalaman, pertanyaan, dan hubungan sosial ke kelas. Pendidikan yang baik mengakui kenyataan ini."),
    h3("Gagasan Utama"),
    ul([
      "Sekolah harus mencerminkan kehidupan masyarakat, bukan terisolasi darinya.",
      "Belajar terjadi paling baik ketika anak aktif, bukan pasif.",
      "Komunitas kelas membantu anak belajar tanggung jawab sosial.",
      "Kurikulum perlu terhubung dengan pengalaman nyata."
    ]),
    bq("“School is primarily a social institution.” — gagasan sentral Dewey dalam <em>The School and Society</em> (domain publik)")
  ),
  chap("Belajar melalui Pengalaman",
    p("Dewey terkenal dengan gagasan 'learning by doing'. Namun ini sering disalahpahami sebagai sekadar aktivitas tanpa refleksi. Bagi Dewey, pengalaman yang mendidik adalah pengalaman yang terstruktur, bermakna, dan mendorong pemikiran. Anak tidak hanya melakukan; ia juga mengamati, bertanya, mencoba, dan menarik kesimpulan."),
    h3("Ciri Pengalaman Edukatif"),
    ul([
      "Memiliki tujuan yang dapat dipahami peserta didik.",
      "Melibatkan tindakan nyata dan pengambilan keputusan.",
      "Mendorong refleksi setelah kegiatan.",
      "Menghubungkan pelajaran dengan kehidupan sehari-hari.",
      "Membangun kapasitas untuk pengalaman belajar berikutnya."
    ]),
    p("Misalnya, proyek memasak di sekolah bukan hanya kegiatan praktis. Anak dapat belajar matematika melalui takaran, sains melalui perubahan bahan, bahasa melalui instruksi, dan kerja sama melalui pembagian tugas.")
  ),
  chap("Sekolah, Pekerjaan, dan Demokrasi",
    p("Dalam masyarakat industri, Dewey melihat adanya pemisahan antara pekerjaan, rumah, dan sekolah. Ia khawatir anak kehilangan pemahaman tentang bagaimana masyarakat bekerja. Sekolah dapat menjembatani ini dengan menghadirkan aktivitas bermakna yang menunjukkan proses produksi, kerja sama, dan tanggung jawab."),
    p("Dewey juga mengaitkan pendidikan dengan demokrasi. Demokrasi bukan hanya sistem pemerintahan, tetapi cara hidup bersama. Sekolah demokratis memberi ruang bagi partisipasi, komunikasi, dan penghormatan terhadap pengalaman setiap orang."),
    h3("Implikasi Praktis"),
    ul([
      "Ruang kelas mendorong diskusi, bukan hanya ceramah.",
      "Murid belajar mengambil peran dalam kelompok.",
      "Guru menjadi fasilitator dan perancang pengalaman belajar.",
      "Penilaian tidak hanya mengukur hafalan, tetapi pemahaman dan proses."
    ])
  ),
  chap("Peran Guru dalam Pandangan Dewey",
    p("Dewey tidak menurunkan peran guru. Sebaliknya, guru memiliki tugas yang lebih kompleks. Guru harus memahami materi, memahami anak, dan merancang lingkungan belajar yang produktif. Guru bukan pusat tunggal informasi, tetapi pemandu yang cerdas."),
    h3("Kompetensi Guru Progresif"),
    ol([
      "Mengamati minat dan kebutuhan murid.",
      "Menghubungkan kurikulum dengan situasi nyata.",
      "Menciptakan kegiatan yang menantang tetapi dapat dicapai.",
      "Mendorong refleksi dan dialog.",
      "Menilai perkembangan murid secara menyeluruh."
    ]),
    p("Pendekatan ini menuntut profesionalisme tinggi. Guru perlu waktu, sumber daya, dan kebebasan pedagogis. Tanpa dukungan sistem, gagasan Dewey bisa disederhanakan secara keliru menjadi aktivitas ramai tanpa arah belajar.")
  ),
  chap("Kritik, Batas, dan Relevansi di Indonesia",
    p("Beberapa kritik terhadap pendidikan progresif menyebut bahwa pendekatan ini bisa kurang terstruktur, sulit dinilai, atau bergantung pada guru yang sangat terampil. Kritik ini berguna sebagai pengingat bahwa pengalaman belajar tetap perlu tujuan, kurikulum, dan evaluasi yang jelas."),
    p("Di Indonesia, gagasan Dewey relevan untuk pembelajaran berbasis proyek, penguatan karakter, literasi, numerasi, dan pendidikan kewarganegaraan. Sekolah dapat menjadi ruang di mana anak belajar memecahkan masalah lokal, bekerja sama, dan memahami peran mereka dalam masyarakat."),
    note("<strong>Refleksi:</strong> Bagaimana sekolah Anda dapat menjadi 'komunitas kecil' yang mempersiapkan murid hidup dalam masyarakat demokratis?")
  ),
  chap("Rangkuman dan Pertanyaan Diskusi",
    h3("Ringkasan"),
    ul([
      "Sekolah adalah institusi sosial, bukan ruang terpisah dari masyarakat.",
      "Belajar efektif melibatkan pengalaman, tindakan, dan refleksi.",
      "Pendidikan mendukung kehidupan demokratis melalui partisipasi.",
      "Guru berperan sebagai perancang lingkungan belajar."
    ]),
    h3("Pertanyaan Diskusi"),
    ol([
      "Apa contoh 'learning by doing' yang bermakna di mata pelajaran Anda?",
      "Bagaimana menyeimbangkan kebebasan murid dengan target kurikulum?",
      "Apa tantangan menerapkan gagasan Dewey di kelas besar?",
      "Bagaimana sekolah dapat lebih terhubung dengan komunitas sekitar?"
    ]),
    p('<div class="footer">Panduan edukatif ini disusun oleh Pustaka Namlah berdasarkan gagasan John Dewey yang berada dalam domain publik.</div>')
  ),
]
}

BOOKS[130] = {
"description": "Panduan filsafat pendidikan Jean Paul (Johann Paul Friedrich Richter) dari karya Levana, disajikan dalam bahasa Indonesia untuk pembaca modern.",
"chapters": [
  chap("Pendahuluan: Jean Paul dan Levana",
    p("Jean Paul, nama pena Johann Paul Friedrich Richter (1763–1825), adalah penulis dan pemikir Jerman. Karyanya <em>Levana, or the Doctrine of Education</em> (1807) adalah risalah pendidikan yang memadukan observasi psikologis, filsafat moral, dan kepekaan sastra."),
    p("Berbeda dari manual pendidikan yang kaku, Levana ditulis dengan gaya reflektif dan sering puitis. Jean Paul melihat pendidikan sebagai seni yang berkaitan dengan pembentukan jiwa manusia. Ia menekankan martabat anak, pentingnya kegembiraan, dan perkembangan individual."),
    note("<strong>Catatan:</strong> Panduan ini adalah adaptasi edukatif berbahasa Indonesia. Gagasan utama Levana berada dalam domain publik.")
  ),
  chap("Martabat Anak dan Tujuan Pendidikan",
    p("Jean Paul memandang anak bukan sebagai bahan mentah yang harus dibentuk sesuka orang dewasa. Anak adalah pribadi yang sedang bertumbuh dengan dunia batin sendiri. Pendidikan harus menghormati martabat ini."),
    h3("Tujuan Pendidikan"),
    ul([
      "Membentuk manusia yang kuat secara moral dan batin.",
      "Mengembangkan individualitas, bukan menyeragamkan.",
      "Menumbuhkan kegembiraan, rasa ingin tahu, dan cinta belajar.",
      "Menyeimbangkan kebebasan dengan bimbingan."
    ]),
    p("Bagi Jean Paul, tujuan akhir pendidikan bukan sekadar keberhasilan sosial, tetapi kematangan manusia. Anak perlu belajar menjadi dirinya sendiri dalam arti yang paling baik dan bertanggung jawab.")
  ),
  chap("Kegembiraan dalam Belajar",
    p("Salah satu gagasan yang menonjol dari Jean Paul adalah pentingnya suasana batin yang sehat dalam pendidikan. Ketakutan, penghinaan, dan tekanan berlebihan dapat merusak semangat belajar. Sebaliknya, kegembiraan bukan kemewahan; ia adalah kondisi yang membantu jiwa tumbuh."),
    h3("Praktik yang Mendukung"),
    ul([
      "Menghargai upaya anak, bukan hanya hasil akhir.",
      "Menggunakan humor dan kehangatan secukupnya.",
      "Memberi waktu bermain dan imajinasi.",
      "Menghindari perbandingan yang merendahkan."
    ]),
    p("Kegembiraan di sini bukan berarti tanpa disiplin. Jean Paul tetap menghargai ketekunan dan pembentukan karakter. Namun disiplin yang baik tidak mematahkan semangat; ia memberi arah.")
  ),
  chap("Perkembangan Individu dan Perbedaan Anak",
    p("Jean Paul menekankan bahwa setiap anak memiliki kecenderungan, tempo, dan kekuatan yang berbeda. Pendidikan yang baik tidak memaksakan satu cetakan. Guru dan orang tua perlu mengamati, memahami, dan merespons keunikan anak."),
    h3("Prinsip Menghargai Individualitas"),
    ol([
      "Amati minat dan bakat anak sebelum menilai.",
      "Berikan tantangan yang sesuai dengan tahap perkembangan.",
      "Jangan mengukur semua anak dengan standar tunggal yang sempit.",
      "Dorong anak mengenal kekuatan dan keterbatasannya."
    ]),
    p("Pandangan ini terasa modern karena selaras dengan pendekatan pendidikan diferensiasi. Namun Jean Paul menyampaikannya dalam bahasa moral dan humanistik: pendidikan adalah perjumpaan antara jiwa-jiwa.")
  ),
  chap("Permainan, Imajinasi, dan Bahasa",
    p("Levana memberi perhatian besar pada permainan dan imajinasi. Bagi Jean Paul, bermain bukan kebalikan dari belajar. Bermain adalah cara anak menjelajahi dunia, mencoba peran, dan mengembangkan kemampuan batin."),
    p("Ia juga menekankan bahasa dan cerita. Kata-kata membentuk cara anak memahami dunia. Orang dewasa perlu berbicara dengan jujur, hangat, dan tidak meremehkan kecerdasan anak."),
    ul([
      "Permainan melatih kreativitas dan keberanian mencoba.",
      "Cerita membantu anak memahami emosi dan nilai.",
      "Percakapan yang baik membangun hubungan dan pemikiran.",
      "Imajinasi bukan pelarian, tetapi kekuatan mental."
    ])
  ),
  chap("Disiplin, Contoh, dan Otoritas Orang Dewasa",
    p("Jean Paul tidak menolak otoritas orang dewasa, tetapi ia mengingatkan bahwa otoritas harus bermoral. Anak belajar bukan hanya dari perintah, tetapi dari contoh. Orang dewasa yang marah, tidak konsisten, atau tidak adil akan mengajarkan pelajaran yang bertentangan dengan kata-katanya."),
    h3("Panduan Disiplin"),
    ul([
      "Konsisten tetapi tidak keras secara sewenang-wenang.",
      "Jelaskan alasan bila anak sudah mampu memahami.",
      "Hukum harus mendidik, bukan melampiaskan emosi orang dewasa.",
      "Keteladanan lebih kuat daripada ceramah."
    ]),
    note("<strong>Pertanyaan refleksi:</strong> Nilai apa yang paling sering anak pelajari dari perilaku kita, bukan dari nasihat kita?")
  ),
  chap("Rangkuman dan Relevansi",
    p("Levana mengajak kita melihat pendidikan sebagai kerja manusiawi yang sabar. Jean Paul mengingatkan bahwa anak membutuhkan kegembiraan, penghormatan, dan bimbingan moral. Ia tidak menawarkan sistem teknis yang kaku, tetapi visi tentang bagaimana orang dewasa mendampingi pertumbuhan jiwa."),
    h3("Poin Penting"),
    ul([
      "Hormati martabat dan individualitas anak.",
      "Ciptakan suasana belajar yang penuh kehidupan.",
      "Gunakan permainan dan imajinasi sebagai bagian pendidikan.",
      "Jadikan keteladanan sebagai dasar otoritas."
    ]),
    h3("Pertanyaan Diskusi"),
    ol([
      "Bagaimana keseimbangan antara kebebasan anak dan disiplin?",
      "Apa arti 'kegembiraan belajar' dalam konteks sekolah modern?",
      "Bagaimana orang tua dapat mendidik tanpa memaksakan cetakan tunggal?"
    ]),
    p('<div class="footer">Panduan edukatif ini disusun oleh Pustaka Namlah berdasarkan karya domain publik Jean Paul.</div>')
  ),
]
}

BOOKS[131] = {
"description": "A study guide to Seneca's moral letters, focusing on learning, time, character, and practical Stoic wisdom for modern readers.",
"chapters": [
  chap("Introduction: Seneca as Teacher",
    p("Lucius Annaeus Seneca (c. 4 BCE–65 CE) was a Roman Stoic philosopher, statesman, and writer. His <em>Moral Letters to Lucilius</em>—often called <em>Epistulae Morales ad Lucilium</em>—are among the most accessible works of ancient philosophy. Written as letters to a friend, they blend practical advice, ethical reflection, and literary elegance."),
    p("Although not a single book titled 'Letters on Learning' in antiquity, Seneca's letters repeatedly return to learning: how to read, how to use time, how to choose teachers, and how to turn knowledge into character. This study guide gathers those themes into a coherent learning path."),
    note("<strong>Note:</strong> This educational guide includes brief public-domain quotations from Seneca's letters in translation.")
  ),
  chap("Learning as a Way of Life",
    p("For Seneca, learning is not limited to youth or formal schooling. It is a lifelong practice. The Stoic student studies not to display cleverness, but to become calmer, wiser, and more just."),
    bq("“As long as you live, keep learning how to live.” — Seneca, <em>Moral Letters</em> (public domain translation)"),
    h3("Key Ideas"),
    ul([
      "Education continues throughout life.",
      "Philosophy is training for character, not mere information.",
      "A good learner applies ideas to daily conduct.",
      "Progress matters more than appearance."
    ]),
    p("Seneca challenges the reader to examine motives. Are we reading to seem learned, or to become better? This question remains sharp in an age of endless content and quick credentials.")
  ),
  chap("Time, Attention, and Study",
    p("Seneca's famous letter 'On Saving Time' treats time as life's most precious possession. People guard property carefully, yet give away hours carelessly. For learners, this insight is practical: attention is the real currency of education."),
    h3("Practices for Focused Learning"),
    ol([
      "Protect regular time for reading and reflection.",
      "Avoid scattering attention across too many books at once.",
      "Choose depth over accumulation.",
      "Review what you learn by applying it."
    ]),
    p("Seneca warns against restless reading—jumping from book to book without digestion. The goal is not to consume many authors, but to absorb ideas that shape the mind."),
    bq("“To be everywhere is to be nowhere.” — Seneca, <em>Moral Letters</em>, Letter 2 (public domain translation)")
  ),
  chap("Reading, Teachers, and Intellectual Friendship",
    p("Seneca values both books and people. Books give access to great minds across time; teachers and friends challenge us in conversation. He advises Lucilius to read trusted authors deeply, but also to remain independent in judgment."),
    h3("How to Read Well"),
    ul([
      "Read with a pen in mind: extract what you can use.",
      "Do not treat authors as masters to obey blindly.",
      "Seek ideas that can be turned into action.",
      "Discuss learning with others to test understanding."
    ]),
    p("The letters themselves model intellectual friendship. Seneca writes as a guide, but also as a fellow traveler. He admits difficulty, aging, and imperfection. This makes his teaching humane rather than distant.")
  ),
  chap("Adversity, Emotion, and Resilience",
    p("Stoic learning is tested in difficulty. Seneca writes about grief, anger, fear, illness, and political danger. Learning, in this view, includes emotional training: noticing reactions, examining judgments, and choosing a wiser response."),
    h3("Stoic Learning in Hard Times"),
    ul([
      "<strong>Pause before reaction:</strong> anger and fear often distort judgment.",
      "<strong>Distinguish control:</strong> focus on what you can influence.",
      "<strong>Use hardship as practice:</strong> difficulty reveals character.",
      "<strong>Seek inner freedom:</strong> external conditions do not fully define the self."
    ]),
    p("Seneca does not promise a life without pain. He offers a discipline of mind: we can learn to meet events with greater steadiness and dignity.")
  ),
  chap("Wealth, Simplicity, and the Purpose of Knowledge",
    p("Seneca was wealthy and politically prominent, yet he repeatedly warned against being owned by possessions. He recommended occasional simplicity—plain food, modest clothing, simple living—to remind oneself that happiness does not depend on luxury."),
    p("This connects to learning. If knowledge becomes a status symbol, it loses its ethical purpose. True learning makes us less dependent on vanity and more capable of living well."),
    note("<strong>Reflection:</strong> Do your learning goals serve wisdom, or only reputation?")
  ),
  chap("Summary and Study Questions",
    h3("Summary"),
    ul([
      "Learning is lifelong moral practice.",
      "Time and attention are central to education.",
      "Read deeply, think independently, and apply ideas.",
      "Adversity is a classroom for character.",
      "Knowledge should serve wisdom, not display."
    ]),
    h3("Study Questions"),
    ol([
      "What does Seneca mean by learning how to live?",
      "How can you reduce 'restless reading' in your own study habits?",
      "Which Stoic practice is most useful for modern students?",
      "How does Seneca's view challenge common ideas about success?"
    ]),
    p('<div class="footer">Educational study guide by Pustaka Namlah. Seneca quotations are from public-domain translations.</div>')
  ),
]
}

BOOKS[132] = {
"description": "Panduan studi psikoanalisis klasik berdasarkan Dream Psychology karya Sigmund Freud, disajikan secara edukatif dan kontekstual.",
"chapters": [
  chap("Pendahuluan: Freud dan Psikologi Mimpi",
    p("Sigmund Freud (1856–1939) adalah neurolog Austria dan pendiri psikoanalisis. Karyanya tentang mimpi mengubah cara banyak orang memahami pikiran bawah sadar. <em>Dream Psychology: Psychoanalysis for Beginners</em> (1920) adalah pengantar yang lebih ringkas terhadap gagasan Freud tentang mimpi, ditulis untuk pembaca umum."),
    p("Panduan ini bertujuan membantu pembaca memahami konsep utama Freud secara historis dan kritis. Psikoanalisis adalah bagian penting dari sejarah psikologi, tetapi banyak klaimnya juga telah diperdebatkan, direvisi, atau ditolak oleh penelitian modern."),
    note("<strong>Catatan penting:</strong> Buku ini adalah materi edukasi sejarah/psikologi, bukan alat diagnosis atau terapi. Untuk masalah kesehatan mental, cari bantuan profesional.")
  ),
  chap("Konteks Sejarah Psikoanalisis",
    p("Pada akhir abad ke-19 dan awal abad ke-20, psikologi berkembang sebagai disiplin ilmiah. Freud bekerja di Wina dan tertarik pada gejala yang tidak sepenuhnya dapat dijelaskan oleh neurologi saat itu. Ia mengembangkan teori tentang pikiran bawah sadar, represi, dan makna simbolik mimpi."),
    h3("Mengapa Mimpi Penting bagi Freud"),
    ul([
      "Mimpi dianggap sebagai 'jalan kerajaan' menuju pikiran bawah sadar.",
      "Mimpi memperlihatkan keinginan, konflik, dan kecemasan.",
      "Isi mimpi sering tampak aneh, tetapi Freud percaya ada struktur makna.",
      "Analisis mimpi menjadi metode klinis dalam psikoanalisis."
    ])
  ),
  chap("Isi Manifes dan Isi Laten",
    p("Salah satu konsep paling dikenal dari Freud adalah perbedaan antara isi manifes dan isi laten. Isi manifes adalah cerita mimpi yang kita ingat saat bangun. Isi laten adalah makna tersembunyi, keinginan, atau konflik yang menurut Freud direpresentasikan oleh mimpi."),
    h3("Contoh Sederhana"),
    p("Seseorang bermimpi terlambat ujian. Isi manifesnya adalah keterlambatan dan ujian. Dalam kerangka Freud, isi laten bisa berkaitan dengan kecemasan performa, rasa tidak siap, atau konflik lain. Namun tafsir semacam ini tidak boleh dibuat secara mekanis; konteks pribadi sangat penting dalam teori Freud."),
    ul([
      "<strong>Isi manifes:</strong> Apa yang tampak dalam mimpi.",
      "<strong>Isi laten:</strong> Makna psikologis yang diduga tersembunyi.",
      "<strong>Kerja mimpi:</strong> Proses yang mengubah isi laten menjadi manifes."
    ])
  ),
  chap("Mekanisme Kerja Mimpi",
    p("Freud mengusulkan beberapa mekanisme yang disebut 'dream-work'. Mekanisme ini menjelaskan mengapa mimpi tampak aneh atau terdistorsi."),
    h3("Mekanisme Utama"),
    ul([
      "<strong>Kondensasi:</strong> Beberapa gagasan atau citra digabung menjadi satu simbol.",
      "<strong>Pemindahan:</strong> Emosi penting dipindahkan ke detail yang tampak sepele.",
      "<strong>Representasi:</strong> Pikiran abstrak muncul sebagai gambaran visual.",
      "<strong>Elaborasi sekunder:</strong> Pikiran sadar mencoba membuat cerita mimpi tampak masuk akal saat diingat."
    ]),
    p("Konsep-konsep ini berpengaruh besar dalam budaya, sastra, dan kritik seni. Namun dalam psikologi ilmiah modern, banyak bagian teori ini dianggap sulit diuji secara empiris.")
  ),
  chap("Mimpi, Keinginan, dan Konflik",
    p("Freud awalnya menekankan pemenuhan keinginan dalam mimpi. Ia kemudian mengakui bahwa mimpi buruk dan mimpi trauma menantang penjelasan sederhana. Ini menunjukkan perkembangan dalam pemikirannya sendiri."),
    p("Bagi pelajar, poin pentingnya bukan menerima semua klaim Freud, tetapi memahami bagaimana ia mencoba membangun model pikiran. Freud melihat manusia sebagai makhluk dengan konflik internal, bukan hanya makhluk rasional yang transparan bagi dirinya sendiri."),
    bq("Freud memandang mimpi sebagai fenomena psikologis yang bermakna, bukan sekadar gangguan tidur acak. (Ringkasan edukatif dari gagasan domain publik Freud)")
  ),
  chap("Kritik dan Pandangan Modern",
    p("Psikologi modern mempelajari mimpi melalui ilmu saraf, tidur REM, memori, emosi, dan kesehatan mental. Banyak peneliti tidak menerima simbolisme universal Freud. Namun beberapa gagasan—seperti bahwa mimpi dapat berkaitan dengan emosi dan pengalaman—tetap menjadi area penelitian."),
    h3("Cara Membaca Freud Secara Kritis"),
    ul([
      "Bedakan sejarah gagasan dari bukti ilmiah terkini.",
      "Hindari menafsirkan mimpi orang lain secara pasti.",
      "Perhatikan konteks budaya dan pribadi.",
      "Gunakan karya Freud sebagai sumber primer sejarah psikologi."
    ])
  ),
  chap("Rangkuman dan Pertanyaan",
    h3("Ringkasan"),
    ul([
      "Freud melihat mimpi sebagai pintu ke proses psikologis tersembunyi.",
      "Isi manifes berbeda dari isi laten dalam teori Freud.",
      "Mekanisme kerja mimpi menjelaskan distorsi mimpi.",
      "Teori Freud penting secara historis, tetapi perlu dibaca kritis."
    ]),
    h3("Pertanyaan Diskusi"),
    ol([
      "Mengapa teori mimpi Freud begitu berpengaruh dalam budaya populer?",
      "Apa perbedaan antara makna simbolik pribadi dan klaim ilmiah umum?",
      "Bagaimana pendekatan ilmu saraf modern melengkapi atau menantang Freud?"
    ]),
    p('<div class="footer">Panduan edukatif Pustaka Namlah. Berdasarkan karya domain publik Sigmund Freud; bukan nasihat klinis.</div>')
  ),
]
}

BOOKS[133] = {
"description": "A study guide to Boris Sidis's The Psychology of Suggestion, exploring attention, suggestibility, hypnosis, and critical thinking.",
"chapters": [
  chap("Introduction: Boris Sidis and Suggestion",
    p("Boris Sidis (1867–1923) was a psychologist, physician, and educator known for his work on suggestion, hypnosis, and the subconscious. His book <em>The Psychology of Suggestion</em> (1898) examined how ideas can influence perception, belief, and behavior, especially under certain psychological conditions."),
    p("This guide presents Sidis's ideas in historical context. Many early psychological theories were exploratory and used terms differently from modern psychology. Reading Sidis today is valuable for understanding the history of psychology and for thinking critically about influence, persuasion, and attention."),
    note("<strong>Educational note:</strong> This is a study guide, not medical or therapeutic advice.")
  ),
  chap("What Is Suggestion?",
    p("In Sidis's usage, suggestion refers to the process by which an idea enters the mind and tends to produce an effect—belief, feeling, or action—sometimes with reduced critical resistance. Suggestion can occur in ordinary life, not only in hypnosis."),
    h3("Everyday Examples"),
    ul([
      "Advertising that associates a product with happiness or status.",
      "Crowd behavior where emotions spread quickly.",
      "Expectations that shape how we interpret ambiguous events.",
      "Repeated messages that become familiar and feel true."
    ]),
    p("Modern psychology discusses related ideas through social influence, priming, conformity, and cognitive bias. Sidis's work is an early attempt to map this territory.")
  ),
  chap("Attention and the Subconscious",
    p("Sidis was interested in how attention narrows or shifts. When attention is highly focused, distracted, fatigued, or emotionally charged, people may become more receptive to certain ideas. He connected this to subconscious processes, though his model predates modern cognitive neuroscience."),
    h3("Factors That Can Increase Suggestibility"),
    ul([
      "Fatigue or reduced alertness.",
      "Strong emotion or fear.",
      "High trust in an authority figure.",
      "Ambiguous situations with little information.",
      "Group pressure and social conformity."
    ]),
    p("Understanding these factors is not about manipulating others; it is about protecting clarity of thought and recognizing when judgment may be vulnerable.")
  ),
  chap("Hypnosis and Experimental Context",
    p("Late 19th-century psychology was deeply interested in hypnosis. Sidis explored hypnosis as a state where suggestibility could be studied. Historical discussions of hypnosis often mixed careful observation with speculation."),
    p("Modern views of hypnosis are more cautious and evidence-based, emphasizing individual differences, expectation, and context. The key lesson from Sidis is not to accept dramatic claims uncritically, but to study how expectation and attention shape experience."),
    note("<strong>Critical reading:</strong> Distinguish historical observation from conclusions that need modern evidence.")
  ),
  chap("Suggestion in Society",
    p("Sidis extended his analysis to crowds, social movements, and public opinion. He worried that individuals in crowds might surrender critical judgment. This theme connects to later work on mass psychology and propaganda."),
    h3("Social Implications"),
    ul([
      "Media literacy helps resist manipulative messaging.",
      "Democratic societies benefit from citizens who can evaluate claims.",
      "Education should teach critical thinking, not only information recall.",
      "Emotional appeals should be examined, especially in urgent situations."
    ]),
    p("These insights remain relevant in the digital age, where information spreads rapidly and attention is constantly contested.")
  ),
  chap("Critical Thinking and Self-Defense of the Mind",
    p("A practical way to read Sidis is as a prompt for mental self-defense. Suggestion is not always harmful; teachers, coaches, and therapists may use positive expectations ethically. The problem arises when influence bypasses informed consent or critical judgment."),
    h3("Healthy Habits"),
    ol([
      "Pause before accepting emotionally charged claims.",
      "Ask for evidence and consider alternative explanations.",
      "Notice when fatigue, fear, or group pressure affects you.",
      "Separate a message's emotional tone from its factual content.",
      "Cultivate trusted sources and reflective conversation."
    ])
  ),
  chap("Summary and Reflection",
    h3("Summary"),
    ul([
      "Suggestion is a historical and psychological concept about influence on mind and behavior.",
      "Attention, emotion, and social context affect suggestibility.",
      "Sidis's work is valuable as early psychology and social critique.",
      "Modern readers should combine historical insight with critical evaluation."
    ]),
    h3("Reflection Questions"),
    ol([
      "Where do you see suggestion operating in everyday life?",
      "How can education strengthen resistance to manipulation?",
      "What is the ethical difference between persuasion and manipulation?"
    ]),
    p('<div class="footer">Educational study guide by Pustaka Namlah. Based on Boris Sidis\'s public-domain work.</div>')
  ),
]
}

BOOKS[134] = {
"description": "A study guide to William James's The Varieties of Religious Experience, focusing on personal religious experience, psychology, and philosophical reflection.",
"chapters": [
  chap("Introduction: William James and Religious Experience",
    p("William James (1842–1910) was an American philosopher and psychologist, a leading figure in pragmatism and early psychology. His Gifford Lectures, published as <em>The Varieties of Religious Experience</em> (1902), examine religion not primarily through institutions or theology, but through individual experience."),
    p("James was interested in what religious experiences feel like, how they transform lives, and what they might mean. He approached the subject with psychological curiosity and philosophical openness. This guide helps readers navigate the book's major themes."),
    note("<strong>Note:</strong> This is an educational study guide. It respects the diversity of religious traditions and presents James's ideas in historical context.")
  ),
  chap("James's Method: Experience First",
    p("James chose to study 'personal religion'—the feelings, acts, and experiences of individuals in relation to what they consider divine. He did not ignore institutions, but he believed the roots of religion are often found in lived experience."),
    h3("Features of James's Approach"),
    ul([
      "Descriptive rather than dogmatic.",
      "Interested in unusual and intense experiences, not only ordinary ones.",
      "Uses first-person accounts as evidence of experience.",
      "Evaluates religious ideas partly by their practical effects."
    ]),
    p("This method reflects James's pragmatism: ideas matter in relation to the lives they shape. A belief's meaning can be examined through its consequences for character, action, and well-being.")
  ),
  chap("The Healthy-Minded and the Sick Soul",
    p("One of James's famous contrasts is between the 'healthy-minded' and the 'sick soul'. Healthy-minded individuals tend to see goodness as fundamental and evil as accidental or remediable. Sick souls feel the weight of suffering, evil, and fragility more intensely."),
    h3("Why This Contrast Matters"),
    ul([
      "It shows that religious temperament varies widely.",
      "It prevents reducing religion to one emotional type.",
      "It acknowledges suffering as a real source of religious questioning.",
      "It helps explain why different spiritual paths appeal to different people."
    ]),
    p("James does not simply rank one type above the other. He observes that sick souls may achieve a profound depth through struggle and transformation.")
  ),
  chap("Conversion and Transformation",
    p("James devoted significant attention to conversion—the process by which a person’s sense of self, meaning, and values changes. He distinguished gradual and sudden conversions, but emphasized that the psychological result can be similar: a divided self becomes more unified."),
    h3("Common Features in Conversion Accounts"),
    ul([
      "A sense of inner conflict or incompleteness.",
      "A moment or process of surrender, insight, or breakthrough.",
      "New emotional stability or purpose.",
      "Changed behavior and relationships."
    ]),
    p("James treats these accounts seriously without claiming they prove a specific theology. He asks what they reveal about human consciousness and the possibilities of personal change.")
  ),
  chap("Mysticism and Prayer",
    p("James identifies characteristics often associated with mystical experience: ineffability, noetic quality, transiency, and passivity. Mystical experiences are hard to express in words, feel meaningful, pass quickly, and often seem to happen to the person rather than being produced by will."),
    p("He also discusses prayer as a personal relation through which individuals seek comfort, guidance, or connection. Whether interpreted theologically or psychologically, prayer can have real effects on attention, emotion, and moral resolve."),
    note("<strong>Study tip:</strong> When reading James, separate three questions: what happened, how the person interpreted it, and what James concludes.")
  ),
  chap("Philosophical Conclusions and Critiques",
    p("James concludes cautiously. He suggests that religious experiences point to the possibility of a wider spiritual reality, but he avoids dogmatic certainty. He also acknowledges that experiences can be pathological, culturally shaped, or interpreted in conflicting ways."),
    h3("Strengths and Limits"),
    ul([
      "<strong>Strength:</strong> respects lived experience and psychological complexity.",
      "<strong>Strength:</strong> avoids reducing religion to mere doctrine or mere illusion.",
      "<strong>Limit:</strong> focuses heavily on extraordinary individual experiences.",
      "<strong>Limit:</strong> less attention to social, institutional, and political dimensions of religion."
    ])
  ),
  chap("Summary and Discussion Questions",
    h3("Summary"),
    ul([
      "James studies religion through individual experience.",
      "Religious temperaments vary, from healthy-minded optimism to the sick soul.",
      "Conversion, mysticism, and prayer reveal transformative possibilities.",
      "James offers an open but critical philosophical interpretation."
    ]),
    h3("Discussion Questions"),
    ol([
      "Why does James focus on personal experience rather than institutions?",
      "How can we respect religious experience while thinking critically about it?",
      "What does James's approach contribute to dialogue across beliefs?"
    ]),
    p('<div class="footer">Educational study guide by Pustaka Namlah. Based on William James\'s public-domain work.</div>')
  ),
]
}

BOOKS[135] = {
"description": "Panduan edukatif asli tentang psikologi kebiasaan: bagaimana kebiasaan terbentuk, bertahan, dan dapat diubah secara sehat dan realistis.",
"chapters": [
  chap("Pendahuluan: Mengapa Kebiasaan Penting",
    p("Kebiasaan adalah pola perilaku yang berulang dan sering berjalan otomatis. Dari cara kita bangun pagi, memeriksa ponsel, belajar, makan, hingga merespons stres, banyak bagian hidup dipengaruhi oleh kebiasaan. Memahami kebiasaan bukan berarti menyederhanakan manusia menjadi mesin, tetapi memberi alat praktis untuk merancang hidup dengan lebih sadar."),
    p("Buku ini disusun sebagai kompilasi edukatif asli oleh Tim Pustaka Namlah. Tujuannya adalah memberikan pemahaman yang jernih, ramah, dan dapat diterapkan tentang pembentukan kebiasaan."),
    note("<strong>Catatan:</strong> Materi ini bersifat edukatif umum, bukan pengganti nasihat medis, psikologis, atau klinis.")
  ),
  chap("Anatomi Kebiasaan",
    p("Banyak model kebiasaan menggambarkan siklus sederhana: pemicu, perilaku, dan hasil. Pemicu memberi sinyal; perilaku adalah tindakan; hasil adalah konsekuensi yang membuat otak belajar mengulang atau menghindari tindakan itu."),
    h3("Tiga Bagian Utama"),
    ul([
      "<strong>Pemicu:</strong> Waktu, tempat, emosi, orang, atau peristiwa yang memulai perilaku.",
      "<strong>Perilaku:</strong> Tindakan yang dilakukan, besar atau kecil.",
      "<strong>Hasil:</strong> Imbalan, kelegaan, kenyamanan, atau dampak yang mengikuti."
    ]),
    p("Misalnya, merasa cemas (pemicu) dapat mendorong seseorang membuka media sosial (perilaku) dan mendapat pengalihan sementara (hasil). Jika pola ini berulang, otak mengaitkan kecemasan dengan kebiasaan tersebut.")
  ),
  chap("Mengapa Kebiasaan Sulit Diubah",
    p("Kebiasaan sulit diubah bukan karena seseorang lemah. Otak menghemat energi dengan mengotomatiskan perilaku yang sering diulang. Selain itu, lingkungan, emosi, dan identitas turut memperkuat kebiasaan."),
    h3("Hambatan Umum"),
    ul([
      "Tujuan terlalu besar dan tidak spesifik.",
      "Lingkungan memicu perilaku lama.",
      "Mengandalkan motivasi sesaat saja.",
      "Tidak ada sistem pemantauan atau dukungan.",
      "Merasa gagal total setelah satu kali tergelincir."
    ]),
    p("Perubahan kebiasaan lebih mirip merawat kebun daripada menekan sakelar. Ia membutuhkan desain lingkungan, pengulangan, dan kesabaran.")
  ),
  chap("Strategi Membangun Kebiasaan Baik",
    h3("Mulai Kecil"),
    p("Kebiasaan kecil lebih mudah dilakukan saat motivasi rendah. Membaca satu halaman, berjalan lima menit, atau menyiapkan gelas air di pagi hari dapat menjadi pintu masuk. Yang penting adalah konsistensi awal."),
    h3("Buat Jelas dan Spesifik"),
    ul([
      "Tentukan kapan dan di mana kebiasaan dilakukan.",
      "Gunakan rumus: 'Saat [pemicu], saya akan [perilaku]'.",
      "Siapkan alat atau lingkungan sebelumnya.",
      "Hubungkan kebiasaan baru dengan rutinitas lama."
    ]),
    h3("Rancang Lingkungan"),
    p("Lingkungan sering lebih kuat daripada niat. Jika ingin membaca, letakkan buku di tempat terlihat. Jika ingin mengurangi camilan tertentu, jangan menyimpannya di tempat mudah dijangkau. Desain lingkungan mengurangi beban kehendak.")
  ),
  chap("Mengubah Kebiasaan yang Tidak Membantu",
    p("Menghilangkan kebiasaan lama sering lebih sulit daripada menggantinya. Otak masih mengenali pemicu dan mencari hasil yang sama. Strategi yang efektif adalah menemukan perilaku alternatif yang memberi manfaat serupa dengan cara lebih sehat."),
    h3("Langkah Praktis"),
    ol([
      "Identifikasi pemicu: kapan kebiasaan muncul?",
      "Kenali hasil yang dicari: kenyamanan, hiburan, istirahat, pengakuan?",
      "Pilih pengganti yang lebih sehat.",
      "Kurangi gesekan untuk perilaku baru.",
      "Tambah gesekan untuk perilaku lama."
    ]),
    p("Contoh: jika stres memicu scroll tanpa batas, pengganti bisa berupa napas lambat tiga menit, berjalan sebentar, atau menulis satu kalimat tentang perasaan.")
  ),
  chap("Identitas, Dukungan, dan Ketahanan",
    p("Kebiasaan bukan hanya soal tindakan, tetapi juga soal identitas. Kalimat 'saya sedang mencoba' berbeda dengan 'saya adalah orang yang merawat kesehatan'. Identitas yang realistis membantu perilaku bertahan."),
    p("Dukungan sosial juga penting. Teman belajar, keluarga, atau komunitas dapat memberi dorongan dan akuntabilitas. Namun dukungan terbaik bukan yang menuntut sempurna, melainkan yang membantu bangkit setelah tergelincir."),
    note("<strong>Prinsip ketahanan:</strong> Satu kegagalan bukan akhir proses. Kembali cepat lebih penting daripada tidak pernah salah.")
  ),
  chap("Rencana Aksi Pribadi",
    h3("Template Sederhana"),
    ul([
      "Kebiasaan yang ingin saya bangun: ...",
      "Pemicu: ...",
      "Perilaku kecil pertama: ...",
      "Lingkungan yang saya ubah: ...",
      "Cara saya memantau: ...",
      "Dukungan yang saya butuhkan: ..."
    ]),
    h3("Pertanyaan Refleksi"),
    ol([
      "Kebiasaan apa yang paling mendukung tujuan hidup saya?",
      "Pemicu apa yang paling sering mengaktifkan kebiasaan lama?",
      "Perubahan kecil apa yang bisa saya lakukan hari ini?"
    ]),
    p('<div class="footer">Kompilasi edukatif asli oleh Tim Pustaka Namlah.</div>')
  ),
]
}

BOOKS[136] = {
"description": "An original educational guide to emotions and character, helping readers understand feelings, values, and everyday moral growth.",
"chapters": [
  chap("Introduction: Emotions and Character",
    p("Emotions and character are often treated as separate topics. Emotions seem immediate and personal; character seems stable and moral. In reality, they shape each other. How we understand anger, fear, joy, shame, or compassion influences the kind of person we become. Likewise, our values shape how we interpret and respond to emotions."),
    p("This book is an original educational compilation by the Pustaka Namlah Team. It offers practical language for understanding emotional life and building character with honesty and care."),
    note("<strong>Educational note:</strong> This guide supports reflection and learning. It is not a substitute for mental health treatment.")
  ),
  chap("Understanding Emotions",
    p("Emotions are signals. They provide information about needs, threats, values, and relationships. Fear may signal danger; anger may signal boundary violation; sadness may signal loss; joy may signal connection or meaning."),
    h3("Healthy Emotional Awareness"),
    ul([
      "Name the emotion without harsh judgment.",
      "Notice body sensations and thoughts.",
      "Ask what the emotion might be communicating.",
      "Choose a response rather than acting automatically."
    ]),
    p("Emotional awareness does not mean being controlled by feelings. It means listening to feelings while still using judgment.")
  ),
  chap("Character as Practiced Values",
    p("Character is not a slogan; it is a pattern of choices over time. Values such as honesty, courage, kindness, responsibility, and fairness become character when practiced in ordinary situations."),
    h3("Examples in Daily Life"),
    ul([
      "Honesty when admitting a mistake.",
      "Courage when speaking respectfully in a difficult moment.",
      "Responsibility when finishing a commitment.",
      "Kindness when someone is struggling.",
      "Fairness when making decisions that affect others."
    ]),
    p("Character grows through repetition. Small choices matter because they train our responses.")
  ),
  chap("Emotions That Challenge Us",
    p("Difficult emotions are not signs of bad character. Everyone experiences anger, envy, fear, or shame. The question is how we respond."),
    h3("Working with Difficult Emotions"),
    ol([
      "Pause before reacting.",
      "Identify the underlying need or value.",
      "Express the feeling clearly and respectfully.",
      "Repair harm if your reaction hurt someone.",
      "Learn from the pattern."
    ]),
    p("For example, anger can point to an important boundary. But anger expressed through aggression may violate another person's dignity. Character involves holding both truths: the feeling matters, and the response matters.")
  ),
  chap("Empathy, Boundaries, and Relationships",
    p("Good character is not people-pleasing. Empathy means understanding others' feelings, but boundaries protect well-being and fairness. A mature person can be compassionate without accepting harm or dishonesty."),
    h3("Balanced Relational Skills"),
    ul([
      "Listen to understand, not only to reply.",
      "Say no clearly when needed.",
      "Apologize sincerely when wrong.",
      "Forgive when appropriate, without denying reality.",
      "Respect differences in background and perspective."
    ])
  ),
  chap("Building Character in Practice",
    p("Character development works best with reflection and practice. Journaling, mentoring, community service, and honest feedback can all help. The goal is not perfection, but steady growth."),
    h3("A Weekly Reflection"),
    ul([
      "What emotion challenged me this week?",
      "How did I respond?",
      "Which value did I act on well?",
      "Where do I want to grow?",
      "What support or habit would help?"
    ])
  ),
  chap("Summary",
    p("Emotions give information; character gives direction. Together, they shape a meaningful life. By learning to name feelings, act on values, repair mistakes, and care for others, we build character that is both strong and humane."),
    h3("Discussion Questions"),
    ol([
      "Which emotion do you find hardest to handle well?",
      "What value do you want to practice more consistently?",
      "How can communities encourage emotional honesty and good character?"
    ]),
    p('<div class="footer">Original educational compilation by Pustaka Namlah Team.</div>')
  ),
]
}

BOOKS[137] = {
"description": "Panduan studi Lombard Street karya Walter Bagehot tentang pasar uang, bank sentral, dan manajemen krisis keuangan.",
"chapters": [
  chap("Pendahuluan: Walter Bagehot dan Lombard Street",
    p("Walter Bagehot (1826–1877) adalah jurnalis, ekonom, dan editor <em>The Economist</em>. Karyanya <em>Lombard Street: A Description of the Money Market</em> (1873) adalah salah satu teks klasik tentang perbankan dan bank sentral. Buku ini lahir dari pengalaman Inggris menghadapi kepanikan keuangan abad ke-19."),
    p("Panduan ini menyajikan gagasan utama Lombard Street dalam bahasa Indonesia yang mudah dipahami. Tujuannya bukan menggantikan teks asli, tetapi membantu pembaca modern memahami konsep pasar uang, likuiditas, dan peran lender of last resort."),
    note("<strong>Catatan:</strong> Ini panduan edukatif. Bukan nasihat investasi atau kebijakan keuangan profesional.")
  ),
  chap("Pasar Uang dan Lombard Street",
    p("Lombard Street adalah nama jalan di London yang menjadi simbol pasar uang Inggris. Bagehot menjelaskan bahwa sistem keuangan Inggris mengumpulkan simpanan dari banyak pihak dan menyalurkannya melalui pasar uang. Struktur ini efisien, tetapi juga menciptakan kerentanan saat kepercayaan runtuh."),
    h3("Istilah Penting"),
    ul([
      "<strong>Likuiditas:</strong> Kemudahan mengubah aset menjadi uang tunai.",
      "<strong>Cadangan:</strong> Dana yang disimpan untuk memenuhi kewajiban mendadak.",
      "<strong>Kepanikan:</strong> Situasi ketika banyak pihak menarik dana karena takut rugi.",
      "<strong>Bank sentral:</strong> Lembaga yang mengelola kebijakan moneter dan stabilitas sistem."
    ])
  ),
  chap("Mengapa Kepanikan Terjadi",
    p("Bagehot mengamati bahwa sistem perbankan bergantung pada kepercayaan. Bank meminjamkan sebagian dana simpanan, sehingga tidak semua simpanan tersedia sekaligus dalam bentuk tunai. Dalam kondisi normal, ini bekerja. Dalam kepanikan, banyak nasabah atau kreditur ingin uang tunai pada waktu yang sama."),
    h3("Dinamika Kepanikan"),
    ol([
      "Muncul kekhawatiran terhadap bank atau aset tertentu.",
      "Kreditur menarik dana untuk melindungi diri.",
      "Bank menjual aset atau mencari likuiditas.",
      "Ketakutan menyebar ke institusi lain.",
      "Tanpa intervensi, krisis dapat meluas."
    ])
  ),
  chap("Prinsip Bagehot",
    p("Kontribusi paling terkenal Bagehot adalah prinsip bagi lender of last resort. Saat panik likuiditas, bank sentral harus meminjamkan secara bebas kepada institusi yang solvent, dengan bunga tinggi, dan terhadap jaminan yang baik."),
    h3("Tiga Bagian Prinsip"),
    ul([
      "<strong>Pinjamkan secara bebas:</strong> Hentikan kepanikan dengan menunjukkan likuiditas tersedia.",
      "<strong>Bunga tinggi:</strong> Dorong peminjam kembali ke pasar normal setelah panik mereda.",
      "<strong>Jaminan baik:</strong> Lindungi bank sentral dari mendukung institusi yang benar-benar bangkrut."
    ]),
    p("Prinsip ini sering diringkas sebagai 'lend freely, at a high rate, on good collateral'.")
  ),
  chap("Bank Sentral dan Tanggung Jawab Publik",
    p("Bagehot mengkritik ambiguitas peran Bank of England pada masanya. Ia berpendapat bahwa institusi yang memegang cadangan utama memiliki tanggung jawab publik, bahkan jika tidak sepenuhnya dirancang sebagai bank sentral modern."),
    p("Pelajaran ini relevan hingga kini: stabilitas keuangan memerlukan aturan jelas, transparansi, dan kesiapan bertindak saat krisis. Namun tindakan penyelamatan juga harus hati-hati agar tidak menciptakan insentif buruk.")
  ),
  chap("Relevansi Modern",
    p("Krisis keuangan modern berbeda dalam skala dan instrumen, tetapi banyak pertanyaan Bagehot tetap hidup: kapan harus memberikan likuiditas, bagaimana membedakan masalah likuiditas dan insolvabilitas, dan bagaimana menjaga kepercayaan tanpa mensubsidi perilaku berisiko."),
    h3("Pertanyaan untuk Pembaca"),
    ul([
      "Apa perbedaan institusi yang kekurangan likuiditas dan yang bangkrut?",
      "Mengapa kepercayaan sangat penting dalam sistem keuangan?",
      "Bagaimana prinsip Bagehot diterapkan dalam krisis modern?"
    ])
  ),
  chap("Rangkuman",
    ul([
      "Lombard Street menjelaskan pasar uang dan kepanikan perbankan.",
      "Kepercayaan adalah fondasi sistem keuangan.",
      "Bank sentral dapat bertindak sebagai lender of last resort.",
      "Prinsip Bagehot: pinjamkan bebas, bunga tinggi, jaminan baik."
    ]),
    p('<div class="footer">Panduan edukatif Pustaka Namlah berdasarkan karya domain publik Walter Bagehot.</div>')
  ),
]
}

BOOKS[138] = {
"description": "A study guide to Samuel Smiles's Thrift, exploring saving, prudence, character, and responsible financial habits.",
"chapters": [
  chap("Introduction: Samuel Smiles and Thrift",
    p("Samuel Smiles (1812–1904) was a Scottish author and reformer known for books on character, self-help, and social improvement. <em>Thrift</em> (1875) argues that careful use of money is connected to personal responsibility, family stability, and social well-being."),
    p("This study guide presents Smiles's ideas in a modern educational frame. Some Victorian attitudes may feel dated, but the core themes—planning, avoiding waste, and living within means—remain relevant."),
    note("<strong>Note:</strong> This is an educational guide based on a public-domain work, not financial advice.")
  ),
  chap("The Meaning of Thrift",
    p("For Smiles, thrift is not mere stinginess. It is wise management of resources: earning, spending, saving, and giving with foresight. Thrift involves self-control and respect for future needs."),
    h3("Thrift vs. Misery"),
    ul([
      "<strong>Thrift:</strong> intentional, balanced, purposeful.",
      "<strong>Stinginess:</strong> fearful, ungenerous, obsessive.",
      "<strong>Waste:</strong> careless use of resources without regard for consequences."
    ]),
    p("A thrifty person can be generous. In fact, planning and saving may make generosity more sustainable.")
  ),
  chap("Work, Income, and Habit",
    p("Smiles links thrift to habits of work and discipline. He believed that small regular savings matter more than occasional grand intentions. The habit of setting aside even a modest amount builds security over time."),
    h3("Practical Lessons"),
    ol([
      "Track income and expenses honestly.",
      "Save regularly, even in small amounts.",
      "Avoid debt for unnecessary consumption.",
      "Plan for emergencies and future needs.",
      "Value skills and work that create independence."
    ])
  ),
  chap("Home, Family, and Social Responsibility",
    p("Smiles wrote in a time when family economic security was fragile. He saw thrift as a way households could reduce vulnerability. He also connected personal habits to social outcomes: widespread imprudence could create hardship, while responsible habits could strengthen communities."),
    p("Modern readers should balance this with an understanding of structural factors—wages, health, inequality, and access to education also shape financial outcomes. Thrift is valuable, but it is not the only factor in economic well-being.")
  ),
  chap("Character and Self-Control",
    p("A central Smiles theme is character. Thrift requires delaying gratification, resisting social pressure, and making decisions aligned with long-term values. This makes thrift not only an economic habit but a moral practice."),
    bq("“Every man is bound to do what he can to elevate his social state.” — Samuel Smiles, <em>Thrift</em> (public domain)")
  ),
  chap("Applying Thrift Today",
    h3("Modern Applications"),
    ul([
      "Create a simple emergency fund.",
      "Distinguish needs, wants, and status spending.",
      "Use budgets as planning tools, not punishment.",
      "Learn basic financial literacy early.",
      "Combine saving with responsible generosity."
    ]),
    h3("Reflection Questions"),
    ol([
      "What does thrift mean in your life today?",
      "How can families teach financial habits without shame?",
      "Where is the line between thrift and deprivation?"
    ]),
    p('<div class="footer">Educational study guide by Pustaka Namlah. Based on Samuel Smiles\'s public-domain work.</div>')
  ),
]
}

BOOKS[139] = {
"description": "A study guide to Millicent Garrett Fawcett's Political Economy for Beginners, introducing basic economic concepts in clear language.",
"chapters": [
  chap("Introduction: Fawcett and Economic Education",
    p("Millicent Garrett Fawcett (1847–1929) was a British writer, economist, and leader in the women's suffrage movement. Her <em>Political Economy for Beginners</em> (1870) aimed to make economic ideas accessible to new learners. At a time when economics was often treated as a specialist subject, Fawcett emphasized clarity and public education."),
    p("This guide summarizes key ideas from the book and places them in historical context. Some examples reflect nineteenth-century conditions, but the basic questions—how goods are produced, exchanged, and distributed—remain central."),
    note("<strong>Note:</strong> This is an educational study guide based on a public-domain text.")
  ),
  chap("What Is Political Economy?",
    p("Political economy, in Fawcett's era, referred to the study of wealth: how it is produced, distributed, and consumed. Modern economics uses broader tools and data, but Fawcett's beginner approach remains useful for building foundational vocabulary."),
    h3("Core Questions"),
    ul([
      "How are goods and services produced?",
      "Why do prices change?",
      "How are wages, profits, and rent determined?",
      "What role do trade and markets play?"
    ])
  ),
  chap("Production, Labor, and Capital",
    p("Fawcett explains production as the result of combining factors such as labor, land, and capital. Labor includes human effort and skill; capital includes tools, machines, and resources used to produce more goods."),
    h3("Key Lessons"),
    ul([
      "Productivity can increase through tools, skills, and organization.",
      "Saving and investment can support future production.",
      "Cooperation and division of labor can improve efficiency.",
      "Economic conditions affect workers differently."
    ])
  ),
  chap("Value, Price, and Exchange",
    p("A beginner's question in economics is why things have value. Fawcett discusses supply, demand, and the conditions that influence prices. Prices communicate information in markets, but they also reflect institutions, scarcity, and power relations."),
    p("For modern readers, it is useful to read Fawcett alongside later developments in economics. Her work provides a clear historical starting point for understanding markets.")
  ),
  chap("Wages, Poverty, and Social Questions",
    p("Fawcett addressed wages and living conditions with concern for ordinary people. She argued for education and informed policy. Her work also sits within debates of her time about poverty, labor, and reform."),
    h3("Reading Critically"),
    ul([
      "Recognize the historical context of Victorian Britain.",
      "Compare Fawcett's assumptions with modern economic evidence.",
      "Ask how economic policies affect different social groups.",
      "Value Fawcett's commitment to public understanding."
    ])
  ),
  chap("Why This Book Still Matters",
    p("Fawcett's book matters not only for economics but for intellectual history. A woman writing clearly about political economy in 1870 challenged expectations about who could participate in public knowledge."),
    h3("Study Questions"),
    ol([
      "What basic economic concept from Fawcett is most useful today?",
      "How does economic literacy support democratic participation?",
      "What has changed in economics since Fawcett's time?"
    ]),
    p('<div class="footer">Educational study guide by Pustaka Namlah. Based on Millicent Garrett Fawcett\'s public-domain work.</div>')
  ),
]
}

BOOKS[140] = {
"description": "Kompilasi edukatif asli tentang ekonomi koperasi, usaha bersama, dan prinsip gotong royong dalam kegiatan ekonomi.",
"chapters": [
  chap("Pendahuluan: Ekonomi yang Dikerjakan Bersama",
    p("Ekonomi koperasi adalah pendekatan ekonomi yang menempatkan manusia, kebutuhan bersama, dan partisipasi anggota di pusat kegiatan usaha. Dalam koperasi, anggota bukan hanya pelanggan atau pekerja, tetapi juga pemilik dan pengambil keputusan."),
    p("Buku ini adalah kompilasi edukatif asli oleh Tim Pustaka Namlah. Materi disusun untuk pelajar, pengurus pemula, dan masyarakat yang ingin memahami dasar koperasi dan usaha bersama."),
    note("<strong>Catatan:</strong> Materi ini edukatif umum dan bukan nasihat hukum, pajak, atau investasi.")
  ),
  chap("Apa Itu Koperasi?",
    p("Koperasi adalah badan usaha yang dimiliki dan dikendalikan oleh anggotanya untuk memenuhi kebutuhan ekonomi, sosial, dan budaya bersama. Keuntungan bukan satu-satunya tujuan; pelayanan anggota dan keberlanjutan bersama juga penting."),
    h3("Ciri-Ciri Koperasi"),
    ul([
      "Keanggotaan bersifat sukarela dan terbuka.",
      "Pengendalian dilakukan secara demokratis oleh anggota.",
      "Anggota berpartisipasi dalam modal dan usaha.",
      "Sisa hasil usaha dibagikan secara adil sesuai partisipasi.",
      "Koperasi memperhatikan pendidikan, komunitas, dan kerja sama."
    ])
  ),
  chap("Nilai dan Prinsip Usaha Bersama",
    p("Usaha bersama bertumpu pada nilai kepercayaan, tanggung jawab, solidaritas, dan keadilan. Dalam konteks Indonesia, nilai ini sering berkaitan dengan semangat gotong royong: bekerja bersama untuk tujuan yang tidak bisa dicapai sendirian secara efektif."),
    h3("Prinsip Praktis"),
    ol([
      "Transparansi dalam keputusan dan keuangan.",
      "Partisipasi aktif anggota.",
      "Pembagian manfaat yang adil.",
      "Kepedulian terhadap keberlanjutan usaha.",
      "Pendidikan anggota agar koperasi tidak bergantung pada segelintir orang."
    ])
  ),
  chap("Jenis-Jenis Koperasi",
    h3("Bentuk Umum"),
    ul([
      "<strong>Koperasi simpan pinjam:</strong> membantu anggota mengelola simpanan dan pinjaman.",
      "<strong>Koperasi konsumen:</strong> menyediakan barang/jasa bagi anggota.",
      "<strong>Koperasi produsen:</strong> membantu anggota memproduksi atau memasarkan produk.",
      "<strong>Koperasi jasa:</strong> menyediakan layanan tertentu seperti transportasi atau pendidikan.",
      "<strong>Koperasi serba usaha:</strong> menggabungkan beberapa jenis layanan."
    ]),
    p("Pilihan bentuk koperasi harus sesuai dengan kebutuhan nyata anggota, kemampuan pengelolaan, dan konteks hukum setempat.")
  ),
  chap("Tata Kelola dan Tantangan",
    p("Koperasi dapat gagal jika tata kelola lemah. Tantangan umum meliputi kurangnya partisipasi anggota, pencatatan keuangan yang buruk, konflik kepentingan, atau ketergantungan pada satu tokoh."),
    h3("Cara Mengurangi Risiko"),
    ul([
      "Membuat aturan dasar dan mekanisme rapat yang jelas.",
      "Memisahkan keuangan koperasi dan pribadi.",
      "Melakukan pencatatan dan audit sederhana secara berkala.",
      "Meningkatkan literasi keuangan anggota.",
      "Membangun budaya komunikasi dan akuntabilitas."
    ])
  ),
  chap("Koperasi di Era Digital",
    p("Teknologi dapat membantu koperasi dalam pencatatan, komunikasi, pemasaran, dan akses pasar. Namun digitalisasi juga membutuhkan kehati-hatian terhadap keamanan data, biaya, dan kesenjangan keterampilan digital."),
    p("Koperasi yang kuat memadukan nilai kebersamaan dengan manajemen modern. Tradisi gotong royong tidak bertentangan dengan profesionalisme; justru keduanya saling menguatkan.")
  ),
  chap("Rangkuman dan Langkah Awal",
    h3("Langkah Memulai Usaha Bersama"),
    ol([
      "Identifikasi kebutuhan bersama yang nyata.",
      "Kumpulkan anggota yang berkomitmen.",
      "Tentukan tujuan, aturan, dan kontribusi awal.",
      "Pilih pengurus yang dipercaya dan transparan.",
      "Mulai dari skala kecil, belajar, lalu berkembang."
    ]),
    h3("Pertanyaan Diskusi"),
    ul([
      "Masalah apa di komunitas Anda yang bisa diatasi dengan usaha bersama?",
      "Bagaimana menjaga kepercayaan dalam pengelolaan dana bersama?",
      "Apa peran pendidikan anggota dalam keberhasilan koperasi?"
    ]),
    p('<div class="footer">Kompilasi edukatif asli oleh Tim Pustaka Namlah.</div>')
  ),
]
}

BOOKS[141] = {
"description": "An educational primer on Edward North Buxton's ABC of Free Trade, explaining trade, tariffs, and economic arguments in accessible language.",
"chapters": [
  chap("Introduction: Free Trade in Plain Language",
    p("Edward North Buxton (1840–1924) was a British politician and author. His <em>The ABC of Free Trade</em> (1882) was written as a simple introduction to the arguments for free trade. It aimed to explain economic ideas to ordinary citizens during debates over tariffs and protectionism."),
    p("This study guide presents Buxton's main arguments in historical context. It is not a political endorsement, but an educational resource for understanding a classic public-domain text."),
    note("<strong>Note:</strong> Economic policy debates are complex. Readers should compare historical arguments with modern evidence.")
  ),
  chap("What Free Trade Means",
    p("Free trade generally refers to the exchange of goods and services across borders with minimal tariffs, quotas, or restrictive barriers. Buxton argued that trade allows countries to obtain goods more efficiently and benefit from specialization."),
    h3("Basic Ideas"),
    ul([
      "Countries have different resources, skills, and costs.",
      "Trade allows people to buy goods where they are produced efficiently.",
      "Barriers can raise prices and limit choice.",
      "Economic exchange can benefit both sides when voluntary."
    ])
  ),
  chap("Tariffs and Protection",
    p("A tariff is a tax on imported goods. Protectionist policies aim to shield domestic industries from foreign competition. Buxton criticized protection for making goods more expensive and favoring particular interests."),
    h3("Questions to Ask"),
    ul([
      "Who pays the cost of a tariff?",
      "Which industries benefit, and which consumers or businesses lose?",
      "Are there strategic or social reasons for temporary protection?",
      "What are the long-term effects on efficiency and innovation?"
    ])
  ),
  chap("Consumers, Workers, and Prices",
    p("Buxton emphasized the consumer perspective: when prices rise due to tariffs, households may have less purchasing power. He also argued that open trade can support employment by expanding markets and lowering input costs."),
    p("Modern economic analysis is more nuanced. Trade can create overall gains but also local disruptions. A responsible reading of Buxton includes both his insights and the limits of a simple model.")
  ),
  chap("Historical Context and Critique",
    p("Buxton wrote in the context of British industrial strength and imperial trade networks. Today's global economy involves supply chains, labor standards, environmental concerns, and geopolitical risks. These factors complicate free-trade arguments."),
    h3("Balanced Reading"),
    ul([
      "Understand Buxton's historical case for open markets.",
      "Consider distributional impacts: who gains and who loses?",
      "Examine modern issues like fair labor and environmental costs.",
      "Distinguish ideology from evidence."
    ])
  ),
  chap("Summary and Discussion",
    h3("Summary"),
    ul([
      "Free trade promotes exchange across borders with fewer barriers.",
      "Buxton argued tariffs raise costs and distort markets.",
      "Modern readers should weigh efficiency, fairness, and resilience.",
      "Historical texts help us understand ongoing policy debates."
    ]),
    h3("Discussion Questions"),
    ol([
      "What are the strongest arguments for and against tariffs?",
      "How can trade policy address both efficiency and fairness?",
      "Why is economic literacy important in public debate?"
    ]),
    p('<div class="footer">Educational study guide by Pustaka Namlah. Based on Edward North Buxton\'s public-domain work.</div>')
  ),
]
}

BOOKS[142] = {
"description": "Panduan bacaan anak untuk Black Beauty karya Anna Sewell, membahas empati, kesejahteraan hewan, dan nilai-nilai kebaikan.",
"chapters": [
  chap("Pendahuluan: Black Beauty dan Anna Sewell",
    p("Anna Sewell (1820–1878) menulis <em>Black Beauty</em> pada 1877. Novel ini unik karena sebagian besar diceritakan dari sudut pandang seekor kuda. Melalui pengalaman Beauty, pembaca diajak melihat bagaimana perlakuan manusia memengaruhi kehidupan hewan."),
    p("Panduan ini ditujukan untuk pembaca muda, orang tua, dan guru. Buku asli adalah karya domain publik. Panduan ini merangkum cerita, tokoh, tema, dan kegiatan belajar."),
    note("<strong>Catatan:</strong> Panduan ini mendukung pembelajaran sastra dan empati. Cerita aslinya memuat beberapa adegan kekerasan terhadap hewan yang dapat terasa sedih bagi pembaca muda.")
  ),
  chap("Ringkasan Cerita",
    p("Black Beauty lahir di peternakan yang baik dan belajar dari ibunya untuk bersikap lembut serta patuh. Sepanjang hidupnya, Beauty berpindah dari satu pemilik ke pemilik lain. Ia mengalami perawatan yang penuh kasih, tetapi juga kelalaian, kekejaman, dan kerja berlebihan."),
    h3("Tahap-Tahap Penting"),
    ul([
      "<strong>Masa kecil:</strong> Beauty belajar tata krama kuda dan nilai kebaikan.",
      "<strong>Rumah Birtwick:</strong> Beauty bertemu pemilik baik dan kuda lain seperti Ginger dan Merrylegs.",
      "<strong>Masa sulit:</strong> Beauty mengalami kendali keras, pekerjaan berat, dan pemilik yang tidak peduli.",
      "<strong>Harapan:</strong> Akhir cerita menunjukkan kemungkinan pemulihan dan perawatan yang lebih baik."
    ])
  ),
  chap("Tokoh-Tokoh Utama",
    ul([
      "<strong>Black Beauty:</strong> Narator kuda yang sabar, peka, dan kuat.",
      "<strong>Ginger:</strong> Kuda betina yang pernah diperlakukan buruk sehingga menjadi takut dan defensif.",
      "<strong>Merrylegs:</strong> Kuda kecil yang ramah dan bijak.",
      "<strong>John Manly:</strong> Pengasuh kuda yang baik dan terampil.",
      "<strong>Jerry Barker:</strong> Sopir kereta yang memperlakukan kuda dengan hormat."
    ]),
    p("Tokoh-tokoh ini membantu pembaca melihat bahwa perilaku hewan sering berkaitan dengan cara mereka diperlakukan.")
  ),
  chap("Tema: Empati dan Kesejahteraan Hewan",
    p("Pesan utama Black Beauty adalah pentingnya memperlakukan hewan dengan kasih sayang dan tanggung jawab. Sewell menunjukkan bahwa kuda memiliki rasa sakit, takut, dan kenyamanan. Hewan bukan mesin."),
    h3("Nilai yang Bisa Dipelajari"),
    ul([
      "Empati terhadap makhluk hidup.",
      "Tanggung jawab dalam merawat hewan.",
      "Keberanian menolak kekejaman.",
      "Kebaikan dalam tindakan sehari-hari."
    ]),
    bq("“If we see cruelty or wrong that we have the power to stop, and do nothing, we make ourselves sharers in the guilt.” — Anna Sewell, <em>Black Beauty</em> (public domain)")
  ),
  chap("Kegiatan Belajar untuk Anak",
    ol([
      "Buat daftar cara merawat hewan peliharaan dengan baik.",
      "Diskusikan: bagaimana Ginger berubah karena pengalaman buruk?",
      "Tulis surat dari sudut pandang hewan kepada manusia.",
      "Bandingkan pemilik baik dan pemilik buruk dalam cerita."
    ]),
    p("Kegiatan ini membantu anak menghubungkan cerita dengan nilai nyata: kepedulian, tanggung jawab, dan keberanian bersikap baik.")
  ),
  chap("Pertanyaan Diskusi",
    ol([
      "Apa yang membuat Black Beauty tetap kuat dalam masa sulit?",
      "Mengapa sudut pandang kuda membuat cerita ini kuat?",
      "Bagaimana kita bisa menunjukkan empati kepada hewan di sekitar kita?"
    ]),
    p('<div class="footer">Panduan edukatif Pustaka Namlah berdasarkan karya domain publik Anna Sewell.</div>')
  ),
]
}

BOOKS[143] = {
"description": "A study guide for young readers exploring Kenneth Grahame's The Wind in the Willows, its characters, themes, and imagination.",
"chapters": [
  chap("Introduction: A Riverbank Classic",
    p("Kenneth Grahame's <em>The Wind in the Willows</em> (1908) is a beloved children's classic set along a riverbank and in the Wild Wood. Its animal characters—Mole, Rat, Badger, and Toad—feel both whimsical and deeply human."),
    p("This guide helps young readers, families, and teachers explore the story's adventures and gentle lessons. The original book is in the public domain."),
    note("<strong>Note:</strong> This is an educational study guide with summaries and discussion activities.")
  ),
  chap("Story Overview",
    p("Mole leaves his spring cleaning and discovers the river, where he befriends Ratty. Together they enjoy boats, picnics, and friendship. They also encounter the wealthy, impulsive Toad, whose obsession with motorcars leads to trouble. Meanwhile, wise Badger offers stability and courage, especially in the dark Wild Wood."),
    h3("Main Episodes"),
    ul([
      "Mole discovers the river and friendship.",
      "Toad's mania for vehicles causes chaos.",
      "The Wild Wood tests courage and loyalty.",
      "Toad escapes prison and learns hard lessons.",
      "Friends reclaim Toad Hall together."
    ])
  ),
  chap("Characters",
    ul([
      "<strong>Mole:</strong> curious, kind, and brave when needed.",
      "<strong>Ratty:</strong> loyal friend who loves the river and simple joys.",
      "<strong>Badger:</strong> wise, firm, and protective.",
      "<strong>Toad:</strong> funny, proud, reckless, but capable of change."
    ]),
    p("The characters represent different temperaments. Their friendship works because they balance each other.")
  ),
  chap("Themes for Young Readers",
    h3("Friendship and Loyalty"),
    p("The friends disagree, make mistakes, and still care for one another. Ratty and Mole show patience; Badger shows tough love; Toad learns, slowly, that friendship matters."),
    h3("Home and Adventure"),
    p("The story balances the comfort of home with the excitement of exploration. Mole loves adventure but also feels the pull of his old home. Both feelings are valid."),
    h3("Self-Control"),
    p("Toad's wild impulses create humor, but also consequences. His story invites children to laugh while thinking about responsibility.")
  ),
  chap("Activities and Discussion",
    ol([
      "Draw a map of the riverbank, Toad Hall, and the Wild Wood.",
      "Which character are you most like today? Why?",
      "Write a short adventure where Toad learns a new hobby responsibly.",
      "Discuss: What makes Badger a good friend even when he is strict?"
    ]),
    bq("“Believe me, my young friend, there is nothing—absolutely nothing—half so much worth doing as simply messing about in boats.” — Kenneth Grahame, <em>The Wind in the Willows</em> (public domain)")
  ),
  chap("Summary",
    p("The Wind in the Willows endures because it combines adventure, humor, and warmth. It reminds readers that friendship can be playful and serious at once, and that growing up includes learning to care for others."),
    p('<div class="footer">Educational study guide by Pustaka Namlah. Based on Kenneth Grahame\'s public-domain work.</div>')
  ),
]
}

BOOKS[144] = {
"description": "Panduan cerita dan imajinasi untuk Just So Stories karya Rudyard Kipling, ditujukan bagi pembaca muda dan pendamping belajar.",
"chapters": [
  chap("Pendahuluan: Dunia Just So Stories",
    p("Rudyard Kipling (1865–1936) menerbitkan <em>Just So Stories</em> pada 1902. Buku ini berisi cerita-cerita fantastis yang menjelaskan asal-usul hewan dan fenomena dengan cara imajinatif, lucu, dan musikal. Judulnya berasal dari kebiasaan Kipling menceritakan dongeng kepada anaknya 'tepat seperti itu'—tidak boleh diubah."),
    p("Panduan ini membantu anak, orang tua, dan guru menikmati cerita sambil belajar bahasa, imajinasi, dan nilai. Teks asli berada dalam domain publik."),
    note("<strong>Catatan:</strong> Beberapa karya Kipling mencerminkan pandangan zaman kolonial. Panduan ini fokus pada penggunaan edukatif cerita sebagai bahan imajinasi dan literasi, dengan ajakan membaca secara kritis dan penuh rasa hormat.")
  ),
  chap("Ciri Khas Cerita",
    p("Just So Stories dikenal karena gaya bahasanya yang berirama, pengulangan kata, dan humor. Cerita-cerita ini bukan penjelasan ilmiah, melainkan dongeng yang merayakan rasa ingin tahu."),
    h3("Ciri-Ciri Utama"),
    ul([
      "Penjelasan asal-usul yang fantastis dan jenaka.",
      "Pengulangan frasa yang enak dibaca keras-keras.",
      "Tokoh hewan dengan kepribadian kuat.",
      "Nada bercerita yang akrab, seolah pendongeng hadir di depan pembaca."
    ])
  ),
  chap("Contoh Cerita dan Pesan",
    h3("How the Camel Got His Hump"),
    p("Unta malas berkata 'Humph!' dan tidak mau bekerja. Cerita ini secara jenaka mengaitkan 'hump' dengan sikapnya. Pesan yang bisa didiskusikan: kerja sama dan kontribusi dalam kelompok."),
    h3("How the Leopard Got His Spots"),
    p("Cerita ini penuh imajinasi tentang perubahan dan adaptasi. Meski bukan penjelasan ilmiah, anak dapat diajak membedakan dongeng dan fakta biologi."),
    h3("The Elephant's Child"),
    p("Anak gajah yang penuh rasa ingin tahu mendapat hidung panjang. Cerita ini merayakan pertanyaan, meski juga mengingatkan pentingnya bertanya dengan sopan dan aman.")
  ),
  chap("Belajar Lewat Imajinasi",
    p("Dongeng seperti Just So Stories membantu anak mengembangkan kosakata, ritme bahasa, dan kreativitas. Anak belajar bahwa cerita bisa bermain-main dengan kemungkinan."),
    h3("Kegiatan Kelas atau Rumah"),
    ol([
      "Pilih satu hewan dan buat cerita 'asal-usul' versi sendiri.",
      "Baca satu paragraf dengan suara ekspresif dan ritme.",
      "Bedakan mana bagian dongeng dan mana fakta ilmiah.",
      "Gambar tokoh favorit dan beri tiga sifat kepribadian."
    ])
  ),
  chap("Membaca Secara Kritis dan Hangat",
    p("Membaca karya klasik berarti menikmati keindahannya sekaligus sadar konteks sejarahnya. Orang dewasa dapat mendampingi anak dengan pertanyaan sederhana: apa yang lucu, apa yang bisa dipelajari, dan apa yang perlu dipahami sebagai bagian dari zaman penulis."),
    h3("Pertanyaan Diskusi"),
    ul([
      "Cerita mana yang paling kamu suka? Mengapa?",
      "Bagaimana dongeng berbeda dari penjelasan sains?",
      "Jika kamu membuat cerita Just So, hewan apa yang kamu pilih?"
    ]),
    p('<div class="footer">Panduan edukatif Pustaka Namlah berdasarkan karya domain publik Rudyard Kipling.</div>')
  ),
]
}

BOOKS[145] = {
"description": "A gentle study guide to Margery Williams's The Velveteen Rabbit, exploring love, authenticity, and growing up.",
"chapters": [
  chap("Introduction: The Velveteen Rabbit",
    p("Margery Williams's <em>The Velveteen Rabbit</em> (1922) is a tender children's story about a toy rabbit who longs to become Real through love. The book speaks to children and adults alike, touching on belonging, change, and the meaning of being loved."),
    p("This study guide is designed for families, classrooms, and young readers. The original story is in the public domain."),
    note("<strong>Note:</strong> The story includes illness and loss; sensitive readers may benefit from adult guidance.")
  ),
  chap("Story Summary",
    p("The Velveteen Rabbit is given to a Boy as a Christmas present. At first he is overlooked among fancier toys. The Skin Horse, wise and old, tells him that toys become Real when they are truly loved. Over time, the Boy loves the Rabbit deeply, and the Rabbit becomes worn but cherished."),
    p("When the Boy becomes ill with scarlet fever, the Rabbit must be discarded. In his sadness, the Rabbit experiences a magical transformation through the Nursery Magic Fairy, becoming a real rabbit. The story ends with a quiet sense of continuity and hope.")
  ),
  chap("Characters and Symbols",
    ul([
      "<strong>The Velveteen Rabbit:</strong> desires love and authenticity.",
      "<strong>The Boy:</strong> represents sincere, childlike love.",
      "<strong>The Skin Horse:</strong> offers wisdom about becoming Real.",
      "<strong>The Nursery Magic Fairy:</strong> symbolizes transformation and hope."
    ]),
    bq("“Real isn't how you are made... It's a thing that happens to you.” — Margery Williams, <em>The Velveteen Rabbit</em> (public domain)")
  ),
  chap("Themes",
    h3("Love and Authenticity"),
    p("The story suggests that being loved can make us feel real. It values sincerity over appearance. The Rabbit becomes shabby, but his worn condition is evidence of love."),
    h3("Change and Loss"),
    p("The Rabbit's journey includes painful change. The story treats loss gently, showing that endings can also lead to new forms of life."),
    h3("Growing Up"),
    p("Children grow, and relationships change. The book invites readers to honor what was meaningful even when it cannot stay the same.")
  ),
  chap("Activities for Young Readers",
    ol([
      "Draw the Rabbit before and after becoming loved.",
      "Ask: What makes someone feel 'real' or valued?",
      "Write about a toy or object that is special to you.",
      "Discuss how the Skin Horse's wisdom helps the Rabbit."
    ])
  ),
  chap("Reflection",
    p("The Velveteen Rabbit remains powerful because it speaks with emotional honesty. It teaches that love can leave marks, and those marks are not flaws—they are signs of having mattered."),
    p('<div class="footer">Educational study guide by Pustaka Namlah. Based on Margery Williams\'s public-domain work.</div>')
  ),
]
}

BOOKS[146] = {
"description": "Panduan petualangan Neverland untuk Peter and Wendy karya J. M. Barrie, dengan ringkasan, tokoh, tema, dan aktivitas belajar.",
"chapters": [
  chap("Pendahuluan: Peter and Wendy",
    p("J. M. Barrie menerbitkan <em>Peter and Wendy</em> pada 1911, mengembangkan kisah Peter Pan yang sebelumnya dikenal melalui drama. Cerita ini membawa pembaca ke Neverland, dunia petualangan, peri, bajak laut, dan masa kanak-kanak yang tidak ingin berakhir."),
    p("Panduan ini disusun untuk pembaca muda, keluarga, dan guru. Karya asli berada dalam domain publik. Panduan ini menyajikan ringkasan dan bahan diskusi edukatif."),
    note("<strong>Catatan:</strong> Cerita klasik ini memuat beberapa stereotip zaman lama. Pendamping dewasa dianjurkan untuk membantu anak membaca secara kritis dan menghargai keberagaman.")
  ),
  chap("Ringkasan Cerita",
    p("Wendy, John, dan Michael Darling bertemu Peter Pan, anak laki-laki yang bisa terbang dan tidak ingin tumbuh dewasa. Bersama Tinker Bell, mereka terbang ke Neverland. Di sana mereka bertemu Lost Boys, mermaid, dan bajak laut yang dipimpin Kapten Hook."),
    p("Petualangan di Neverland penuh kegembiraan dan bahaya. Akhirnya anak-anak Darling menyadari pentingnya pulang dan tumbuh, sementara Peter tetap menjadi simbol masa kanak-kanak yang abadi.")
  ),
  chap("Tokoh Utama",
    ul([
      "<strong>Peter Pan:</strong> berani, ceria, impulsif, dan menolak tumbuh dewasa.",
      "<strong>Wendy Darling:</strong> imajinatif, peduli, dan belajar tentang tanggung jawab.",
      "<strong>Tinker Bell:</strong> peri kecil yang setia tetapi mudah cemburu.",
      "<strong>Kapten Hook:</strong> antagonis yang takut pada buaya.",
      "<strong>Lost Boys:</strong> anak-anak yang merindukan keluarga dan arah."
    ])
  ),
  chap("Tema: Imajinasi, Keluarga, dan Tumbuh Dewasa",
    h3("Imajinasi"),
    p("Neverland adalah ruang imajinasi tanpa batas. Cerita ini merayakan permainan, keberanian, dan fantasi."),
    h3("Keluarga"),
    p("Meskipun Neverland menarik, anak-anak Darling merindukan rumah. Cerita ini menunjukkan bahwa petualangan dan rasa aman bisa sama-sama penting."),
    h3("Tumbuh Dewasa"),
    p("Peter ingin tetap anak-anak selamanya, tetapi Wendy melihat bahwa tumbuh dewasa juga membawa makna. Cerita ini tidak menghukum imajinasi; ia mengajak pembaca memahami perubahan.")
  ),
  chap("Aktivitas Belajar",
    ol([
      "Gambar peta Neverland versi kamu sendiri.",
      "Tulis akhir alternatif: apa yang terjadi jika Peter memilih pulang?",
      "Diskusikan: apa hal menyenangkan dan sulit tentang tumbuh dewasa?",
      "Buat daftar aturan keselamatan untuk petualangan imajiner."
    ])
  ),
  chap("Diskusi dan Refleksi",
    ul([
      "Mengapa Peter Pan takut tumbuh dewasa?",
      "Apa yang Wendy pelajari selama di Neverland?",
      "Bagaimana kita menjaga imajinasi saat bertambah usia?"
    ]),
    p('<div class="footer">Panduan edukatif Pustaka Namlah berdasarkan karya domain publik J. M. Barrie.</div>')
  ),
]
}

BOOKS[147] = {
"description": "Panduan edukatif asli tentang kesehatan remaja, mencakup tubuh, emosi, kebiasaan sehat, dan dukungan sosial.",
"chapters": [
  chap("Pendahuluan: Memahami Masa Remaja",
    p("Masa remaja adalah periode perubahan besar—fisik, emosional, sosial, dan kognitif. Perubahan ini normal, tetapi bisa terasa membingungkan. Panduan ini disusun oleh Tim Edukasi Pustaka Namlah untuk membantu remaja, orang tua, dan pendidik memahami dasar kesehatan remaja secara ramah dan bertanggung jawab."),
    note("<strong>Catatan penting:</strong> Buku ini adalah materi edukasi umum. Ini bukan pengganti nasihat dokter, psikolog, atau tenaga kesehatan profesional. Jika ada keluhan kesehatan, cari bantuan profesional terpercaya.")
  ),
  chap("Kesehatan Fisik dan Perubahan Tubuh",
    p("Pubertas membawa perubahan hormon yang memengaruhi tinggi badan, suara, kulit, rambut, dan organ reproduksi. Setiap remaja berkembang dengan tempo berbeda. Membandingkan diri secara berlebihan dapat menimbulkan kecemasan yang tidak perlu."),
    h3("Kebiasaan Dasar"),
    ul([
      "Tidur cukup sesuai kebutuhan usia remaja.",
      "Makan makanan bergizi seimbang.",
      "Aktif bergerak secara teratur.",
      "Menjaga kebersihan tubuh.",
      "Melakukan pemeriksaan kesehatan bila diperlukan."
    ])
  ),
  chap("Kesehatan Emosi",
    p("Emosi remaja bisa terasa kuat dan berubah cepat. Ini terkait perkembangan otak, hormon, dan tekanan sosial. Belajar mengenali emosi adalah keterampilan penting."),
    h3("Keterampilan Emosional"),
    ul([
      "Memberi nama pada perasaan: marah, sedih, cemas, malu, senang.",
      "Mencari cara aman mengekspresikan emosi.",
      "Berbicara dengan orang dewasa terpercaya.",
      "Mengambil jeda sebelum bereaksi impulsif.",
      "Menyadari bahwa meminta bantuan adalah tanda kekuatan."
    ])
  ),
  chap("Pergaulan, Batas, dan Keamanan",
    p("Remaja belajar membangun hubungan dengan teman, keluarga, dan komunitas. Hubungan sehat ditandai oleh rasa hormat, kejujuran, dan batas yang jelas. Tekanan teman sebaya bisa positif atau negatif."),
    h3("Tanda Hubungan Sehat"),
    ul([
      "Merasa aman dan dihargai.",
      "Bisa mengatakan 'tidak' tanpa dipaksa.",
      "Tidak dipermalukan atau dikendalikan.",
      "Ada komunikasi yang jujur.",
      "Batas pribadi dihormati."
    ]),
    p("Jika seseorang merasa tidak aman, tertekan, atau dilecehkan, penting untuk mencari bantuan dari orang dewasa terpercaya atau layanan bantuan yang sesuai.")
  ),
  chap("Kebiasaan Digital dan Keseimbangan",
    p("Dunia digital memberi peluang belajar dan koneksi, tetapi juga risiko seperti perbandingan sosial, gangguan tidur, dan paparan konten tidak sehat. Keseimbangan digital penting untuk kesehatan mental dan fisik."),
    h3("Tips Sehat Digital"),
    ol([
      "Batasi waktu layar sebelum tidur.",
      "Kurasi akun yang membuat merasa buruk tentang diri sendiri.",
      "Jaga privasi data pribadi.",
      "Berhenti membagikan konten saat emosi memuncak.",
      "Seimbangkan aktivitas daring dengan kegiatan luring."
    ])
  ),
  chap("Mencari Dukungan",
    p("Remaja tidak harus menghadapi semuanya sendiri. Orang tua, guru, konselor sekolah, tenaga kesehatan, dan komunitas dapat menjadi sumber dukungan. Lingkungan yang aman memungkinkan remaja bertanya tanpa takut dihakimi."),
    h3("Pertanyaan Refleksi"),
    ul([
      "Siapa orang dewasa terpercaya yang bisa saya ajak bicara?",
      "Kebiasaan sehat apa yang ingin saya perbaiki minggu ini?",
      "Bagaimana saya menjaga batas pribadi saya?"
    ]),
    p('<div class="footer">Kompilasi edukatif asli oleh Tim Edukasi Pustaka Namlah. Bukan nasihat medis.</div>')
  ),
]
}

BOOKS[148] = {
"description": "Panduan edukatif asli tentang pencegahan penyakit menular di rumah tangga melalui kebersihan, ventilasi, dan kebiasaan sehat.",
"chapters": [
  chap("Pendahuluan: Rumah Tangga yang Sehat",
    p("Penyakit menular dapat menyebar melalui udara, sentuhan, makanan, air, atau vektor tertentu. Banyak langkah pencegahan sederhana dapat dilakukan di rumah untuk mengurangi risiko penularan. Buku ini disusun oleh Tim Edukasi Pustaka Namlah sebagai panduan praktis dan mudah dipahami."),
    note("<strong>Catatan penting:</strong> Informasi ini bersifat edukasi umum. Ikuti panduan resmi otoritas kesehatan setempat dan konsultasikan tenaga kesehatan untuk diagnosis atau penanganan medis.")
  ),
  chap("Cara Penyakit Menular Menyebar",
    h3("Jalur Penularan Umum"),
    ul([
      "<strong>Droplet/udara:</strong> batuk, bersin, atau ruang tertutup dengan ventilasi buruk.",
      "<strong>Kontak langsung:</strong> berjabat tangan, sentuhan, atau luka terbuka.",
      "<strong>Permukaan terkontaminasi:</strong> menyentuh benda lalu menyentuh wajah.",
      "<strong>Makanan dan air:</strong> bahan terkontaminasi atau penanganan tidak higienis.",
      "<strong>Vektor:</strong> nyamuk atau hewan pembawa penyakit tertentu."
    ]),
    p("Memahami jalur penularan membantu keluarga memilih langkah pencegahan yang tepat.")
  ),
  chap("Kebersihan Tangan dan Etika Batuk",
    p("Cuci tangan adalah salah satu langkah pencegahan paling efektif. Cuci tangan dengan sabun dan air mengalir saat tangan tampak kotor, sebelum makan, setelah dari toilet, setelah batuk/bersin, dan setelah menyentuh sampah."),
    h3("Etika Batuk/Bersin"),
    ul([
      "Tutup mulut dan hidung dengan tisu atau siku bagian dalam.",
      "Buang tisu segera ke tempat sampah.",
      "Cuci tangan setelahnya.",
      "Gunakan masker bila sedang sakit sesuai kebutuhan dan panduan lokal."
    ])
  ),
  chap("Kebersihan Rumah dan Ventilasi",
    p("Rumah yang bersih dan berventilasi baik membantu menurunkan risiko penularan. Fokus pada area yang sering disentuh seperti gagang pintu, sakelar lampu, keran, dan permukaan meja."),
    h3("Langkah Praktis"),
    ul([
      "Buka jendela untuk sirkulasi udara bila memungkinkan.",
      "Bersihkan permukaan sering disentuh secara rutin.",
      "Pisahkan peralatan makan orang sakit bila dianjurkan.",
      "Cuci sprei, handuk, dan pakaian secara higienis.",
      "Kelola sampah dengan tertutup dan teratur."
    ])
  ),
  chap("Makanan, Air, dan Keamanan Harian",
    p("Keamanan pangan dan air bersih adalah bagian penting pencegahan penyakit. Masak makanan hingga matang, simpan dengan benar, dan hindari kontaminasi silang."),
    ul([
      "Gunakan air bersih untuk memasak dan minum.",
      "Cuci buah dan sayur dengan air bersih.",
      "Simpan makanan matang terpisah dari bahan mentah.",
      "Jaga kebersihan alat masak dan talenan."
    ])
  ),
  chap("Saat Ada Anggota Keluarga Sakit",
    p("Jika ada anggota keluarga sakit, langkah sederhana dapat membantu melindungi yang lain, terutama lansia, bayi, atau orang dengan kondisi rentan."),
    ol([
      "Sediakan ruang istirahat yang nyaman dan cukup ventilasi.",
      "Dorong minum cairan dan istirahat sesuai kebutuhan.",
      "Gunakan peralatan terpisah bila perlu.",
      "Pantau gejala dan cari layanan kesehatan jika memburuk.",
      "Ikuti pedoman isolasi atau masker dari otoritas kesehatan."
    ])
  ),
  chap("Rangkuman",
    ul([
      "Cuci tangan dan etika batuk sangat penting.",
      "Ventilasi dan kebersihan permukaan mengurangi risiko.",
      "Keamanan pangan dan air mencegah penularan tertentu.",
      "Kenali kapan harus mencari bantuan kesehatan."
    ]),
    p('<div class="footer">Kompilasi edukatif asli oleh Tim Edukasi Pustaka Namlah. Bukan nasihat medis.</div>')
  ),
]
}

BOOKS[149] = {
"description": "Panduan edukatif asli tentang keamanan pangan dan kebiasaan dapur sehat untuk mencegah keracunan makanan dan menjaga kesehatan keluarga.",
"chapters": [
  chap("Pendahuluan: Dapur Sehat, Keluarga Sehat",
    p("Makanan yang sehat bukan hanya bergantung pada bahan, tetapi juga cara menyimpan, mengolah, dan menyajikannya. Keamanan pangan membantu mencegah penyakit bawaan makanan. Panduan ini disusun oleh Tim Edukasi Pustaka Namlah untuk penggunaan sehari-hari di rumah."),
    note("<strong>Catatan penting:</strong> Panduan ini bersifat edukatif umum. Untuk kondisi kesehatan khusus atau keracunan makanan berat, segera hubungi tenaga kesehatan.")
  ),
  chap("Prinsip Dasar Keamanan Pangan",
    h3("Lima Kebiasaan Penting"),
    ul([
      "<strong>Jaga kebersihan:</strong> cuci tangan, alat, dan permukaan.",
      "<strong>Pisahkan bahan:</strong> hindari kontaminasi silang mentah dan matang.",
      "<strong>Masak hingga matang:</strong> panas membantu membunuh banyak patogen.",
      "<strong>Simpan pada suhu aman:</strong> dinginkan atau panaskan sesuai kebutuhan.",
      "<strong>Gunakan bahan aman:</strong> pilih air, bahan, dan sumber yang terpercaya."
    ])
  ),
  chap("Belanja dan Penyimpanan",
    p("Keamanan pangan dimulai sebelum memasak. Saat belanja, periksa kemasan, tanggal kedaluwarsa, dan kondisi bahan segar. Pisahkan daging mentah dari bahan siap makan."),
    h3("Tips Penyimpanan"),
    ul([
      "Simpan makanan mentah di wadah tertutup di bagian bawah kulkas.",
      "Dinginkan makanan sisa dalam waktu wajar.",
      "Jangan biarkan makanan mudah rusak terlalu lama di suhu ruang.",
      "Terapkan prinsip 'yang lebih dulu masuk, lebih dulu digunakan'.",
      "Bersihkan kulkas secara berkala."
    ])
  ),
  chap("Mencegah Kontaminasi Silang",
    p("Kontaminasi silang terjadi ketika mikroorganisme berpindah dari bahan mentah ke makanan siap santap. Ini sering terjadi melalui talenan, pisau, tangan, atau permukaan dapur."),
    h3("Langkah Pencegahan"),
    ol([
      "Gunakan talenan berbeda untuk mentah dan matang bila memungkinkan.",
      "Cuci alat setelah kontak dengan daging/ikan/telur mentah.",
      "Jangan menaruh makanan matang di piring bekas bahan mentah.",
      "Cuci tangan sebelum menyentuh makanan siap santap."
    ])
  ),
  chap("Memasak dan Menyajikan",
    p("Memasak hingga matang mengurangi risiko patogen. Pastikan bagian dalam makanan panas merata. Saat menyajikan, gunakan peralatan bersih dan hindari menyentuh makanan siap makan dengan tangan kotor."),
    h3("Sisa Makanan"),
    ul([
      "Simpan sisa makanan dalam wadah bersih dan tertutup.",
      "Panaskan kembali hingga benar-benar panas bila diperlukan.",
      "Buang makanan yang berbau, berubah warna, atau diragukan keamanannya.",
      "Saat ragu, lebih aman tidak dikonsumsi."
    ])
  ),
  chap("Kebiasaan Dapur Sehat",
    p("Dapur sehat juga mencakup kebiasaan harian: menjaga sampah tertutup, mengelola serangga, mencuci lap secara rutin, dan memastikan air bersih. Anak dapat dilibatkan dengan tugas sederhana sesuai usia untuk belajar kebersihan."),
    h3("Checklist Dapur"),
    ul([
      "Sabun cuci tangan tersedia.",
      "Talenan dan pisau bersih.",
      "Sampah tertutup dan dibuang rutin.",
      "Makanan disimpan tertutup.",
      "Permukaan dapur dibersihkan setelah memasak."
    ]),
    p('<div class="footer">Kompilasi edukatif asli oleh Tim Edukasi Pustaka Namlah. Bukan nasihat medis.</div>')
  ),
]
}

BOOKS[150] = {
"description": "Panduan edukatif asli tentang manajemen stres untuk pelajar dan pekerja, dengan strategi praktis yang sehat dan realistis.",
"chapters": [
  chap("Pendahuluan: Stres adalah Bagian Hidup",
    p("Stres adalah respons alami tubuh terhadap tuntutan atau tekanan. Dalam kadar tertentu, stres dapat membantu kita fokus dan bertindak. Namun stres berkepanjangan dapat memengaruhi kesehatan fisik, emosi, dan kinerja. Panduan ini ditulis oleh Tim Edukasi Pustaka Namlah untuk pelajar dan pekerja."),
    note("<strong>Catatan penting:</strong> Buku ini adalah edukasi umum, bukan pengganti bantuan profesional. Jika stres terasa berat, berkepanjangan, atau mengganggu fungsi sehari-hari, carilah dukungan tenaga kesehatan atau konselor.")
  ),
  chap("Mengenali Sumber dan Tanda Stres",
    h3("Sumber Umum"),
    ul([
      "Tugas belajar atau tenggat pekerjaan.",
      "Masalah keuangan atau keluarga.",
      "Kurang tidur dan beban digital.",
      "Perubahan hidup atau ketidakpastian.",
      "Konflik sosial."
    ]),
    h3("Tanda-Tanda Stres"),
    ul([
      "Sulit tidur atau mudah lelah.",
      "Mudah marah, cemas, atau kewalahan.",
      "Sulit fokus.",
      "Nyeri otot atau sakit kepala tertentu.",
      "Menarik diri dari aktivitas."
    ])
  ),
  chap("Strategi Praktis Mengelola Stres",
    h3("Atur yang Bisa Dikendalikan"),
    ol([
      "Pecah tugas besar menjadi langkah kecil.",
      "Gunakan prioritas: penting, mendesak, bisa ditunda.",
      "Buat jadwal realistis dan sisakan waktu istirahat.",
      "Batasi multitasking berlebihan.",
      "Belajar mengatakan 'tidak' pada beban tambahan."
    ]),
    h3("Regulasi Tubuh"),
    ul([
      "Napas lambat dan dalam selama beberapa menit.",
      "Bergerak ringan: jalan, peregangan, atau olahraga sesuai kemampuan.",
      "Tidur cukup dan teratur.",
      "Makan teratur dan cukup cairan."
    ])
  ),
  chap("Stres di Sekolah dan Tempat Kerja",
    p("Pelajar dapat mengalami stres akibat ujian, ekspektasi, atau pergaulan. Pekerja dapat menghadapi beban kerja, konflik, atau ketidakpastian peran. Dalam kedua konteks, komunikasi dan batas yang sehat sangat penting."),
    h3("Langkah yang Membantu"),
    ul([
      "Bicarakan beban dengan guru, dosen, atau atasan secara jelas.",
      "Minta klarifikasi prioritas.",
      "Gunakan waktu istirahat sungguhan, bukan hanya pindah layar.",
      "Cari dukungan teman atau rekan yang suportif.",
      "Catat kemajuan kecil untuk mengurangi rasa kewalahan."
    ])
  ),
  chap("Kebiasaan Mental yang Sehat",
    p("Cara kita menafsirkan situasi memengaruhi stres. Ini bukan berarti semua stres hanya 'ada di pikiran', tetapi pola pikir dapat membantu atau memperberat beban."),
    h3("Latihan Sederhana"),
    ul([
      "Bedakan fakta dan asumsi.",
      "Ganti perfeksionisme dengan standar yang cukup baik dan realistis.",
      "Fokus pada langkah berikutnya, bukan seluruh masalah sekaligus.",
      "Rayakan progres, bukan hanya hasil akhir.",
      "Beri diri sendiri bahasa yang lebih ramah."
    ])
  ),
  chap("Rencana Dukungan Pribadi",
    h3("Buat Peta Dukungan"),
    ul([
      "Tanda stres saya: ...",
      "Pemicu utama: ...",
      "Strategi cepat yang membantu: ...",
      "Orang yang bisa saya hubungi: ...",
      "Kapan saya perlu bantuan profesional: ..."
    ]),
    p("Mengelola stres bukan tentang menghilangkan semua tekanan. Ini tentang membangun kapasitas, dukungan, dan kebiasaan agar tekanan tidak menguasai hidup."),
    p('<div class="footer">Kompilasi edukatif asli oleh Tim Edukasi Pustaka Namlah. Bukan nasihat medis.</div>')
  ),
]
}

BOOKS[151] = {
"description": "An original educational guide to healthy aging, focusing on daily habits, physical health, social connection, and lifelong learning.",
"chapters": [
  chap("Introduction: Aging Well",
    p("Healthy aging is not about stopping time. It is about maintaining quality of life, independence, purpose, and connection as we grow older. People age differently, influenced by genetics, environment, health care, and daily habits. This original guide by Pustaka Namlah Educational Team offers practical, respectful, and realistic principles."),
    note("<strong>Important note:</strong> This is general educational material, not medical advice. Individuals should consult qualified health professionals for personal care.")
  ),
  chap("Movement and Physical Strength",
    p("Regular movement supports balance, strength, mobility, heart health, and mood. The right activity depends on ability and health condition. Even gentle movement can be valuable when done consistently."),
    h3("Helpful Habits"),
    ul([
      "Include light aerobic movement when possible, such as walking.",
      "Maintain strength through safe resistance activities.",
      "Practice balance and flexibility to reduce fall risk.",
      "Adjust activity to pain, medical conditions, and energy levels.",
      "Rest and recovery are part of healthy movement."
    ])
  ),
  chap("Nutrition, Sleep, and Preventive Care",
    p("Healthy aging includes everyday foundations: balanced meals, adequate hydration, sufficient sleep, and preventive care. Needs may change with age, medications, or health conditions."),
    h3("Practical Principles"),
    ul([
      "Eat a variety of nutrient-rich foods.",
      "Stay hydrated through the day.",
      "Keep a regular sleep routine when possible.",
      "Attend routine checkups and screenings as recommended.",
      "Manage medications carefully with professional guidance."
    ])
  ),
  chap("Mind, Purpose, and Lifelong Learning",
    p("Cognitive health is supported by engagement. Learning new skills, reading, solving puzzles, creating art, or participating in community activities can keep the mind active. Purpose also matters: feeling useful and connected supports well-being."),
    h3("Ways to Stay Engaged"),
    ul([
      "Learn a new skill or hobby.",
      "Volunteer or mentor others.",
      "Maintain routines that give structure.",
      "Set small meaningful goals.",
      "Stay curious and socially involved."
    ])
  ),
  chap("Social Connection and Emotional Well-Being",
    p("Loneliness can affect both mental and physical health. Relationships with family, friends, neighbors, and communities provide support and joy. Emotional well-being includes acknowledging grief, change, and uncertainty that may come with aging."),
    h3("Building Connection"),
    ul([
      "Schedule regular contact with people you trust.",
      "Join community groups, classes, or faith/community activities.",
      "Ask for help when needed and offer help when possible.",
      "Talk openly about feelings with trusted people.",
      "Seek professional support for persistent sadness or anxiety."
    ])
  ),
  chap("Safety, Independence, and Planning",
    p("Healthy aging also involves practical planning. A safe home environment, clear health information, and supportive routines can preserve independence."),
    h3("Simple Planning Areas"),
    ol([
      "Reduce fall hazards at home.",
      "Keep important health information accessible.",
      "Plan transportation and social activities.",
      "Discuss support needs early with trusted people.",
      "Make decisions that respect dignity and autonomy."
    ]),
    p('<div class="footer">Original educational compilation by Pustaka Namlah Educational Team. Not medical advice.</div>')
  ),
]
}

BOOKS[152] = {
"description": "Panduan studi sejarah dan sastra untuk Uncle Tom's Cabin karya Harriet Beecher Stowe, dengan konteks abolisionisme dan pembacaan kritis.",
"chapters": [
  chap("Pendahuluan: Uncle Tom's Cabin dalam Sejarah",
    p("Harriet Beecher Stowe menerbitkan <em>Uncle Tom's Cabin</em> pada 1852. Novel ini menjadi salah satu karya paling berpengaruh dalam sejarah sastra Amerika, terutama dalam memperkuat sentimen abolisionis terhadap perbudakan. Karya ini berada dalam domain publik."),
    p("Panduan ini disusun untuk membantu pembaca memahami nilai sejarah, kekuatan moral, dan juga keterbatasan representasi dalam novel. Penting membaca karya ini dengan konteks sejarah dan kepekaan terhadap dampak rasisme."),
    note("<strong>Catatan penting:</strong> Novel asli memuat gambaran perbudakan, kekerasan, dan bahasa/stereotip rasial yang ofensif menurut standar masa kini. Panduan ini membahasnya secara kritis dan edukatif.")
  ),
  chap("Konteks Perbudakan dan Abolisionisme",
    p("Pada pertengahan abad ke-19, perbudakan di Amerika Serikat adalah sistem kekerasan yang merampas kebebasan, keluarga, dan martabat manusia Afrika-Amerika yang diperbudak. Gerakan abolisionis berjuang mengakhiri sistem ini melalui aktivisme, tulisan, jaringan pelarian, dan tekanan politik."),
    p("Stowe menulis novel ini sebagai respons moral dan politik. Ia ingin pembaca kulit putih merasakan ketidakadilan perbudakan melalui cerita emosional dan tokoh-tokoh yang mudah dikenali.")
  ),
  chap("Ringkasan Alur Utama",
    p("Novel ini mengikuti beberapa alur yang saling terkait. Paman Tom, seorang pria Kristen yang diperbudak, dijual dan dipisahkan dari keluarganya. Ia mengalami berbagai pemilik, dari yang relatif baik hingga Simon Legree yang kejam. Alur lain mengikuti Eliza, yang melarikan diri untuk melindungi anaknya dari penjualan."),
    h3("Tokoh-Tokoh Penting"),
    ul([
      "<strong>Paman Tom:</strong> tokoh yang digambarkan saleh, sabar, dan berprinsip.",
      "<strong>Eliza:</strong> ibu yang berani melarikan diri demi anaknya.",
      "<strong>George Harris:</strong> suami Eliza yang memperjuangkan kebebasan.",
      "<strong>Eva St. Clare:</strong> anak yang digambarkan penuh kasih.",
      "<strong>Simon Legree:</strong> pemilik kejam yang melambangkan brutalitas perbudakan."
    ])
  ),
  chap("Kekuatan Sastra dan Dampak Politik",
    p("Kekuatan novel ini terletak pada kemampuannya membangkitkan empati pembaca terhadap penderitaan akibat perbudakan. Stowe menggunakan narasi domestik, emosi keluarga, dan argumen moral Kristen untuk menantang pembenaran perbudakan."),
    p("Novel ini dibaca luas dan memicu perdebatan publik. Dampaknya menunjukkan bahwa sastra dapat memengaruhi kesadaran sosial, meskipun perubahan politik nyata membutuhkan perjuangan panjang banyak pihak.")
  ),
  chap("Membaca Secara Kritis",
    p("Pembaca modern perlu membaca Uncle Tom's Cabin secara kritis. Novel ini menentang perbudakan, tetapi juga menggunakan beberapa stereotip rasial yang problematis. Representasi Stowe dibentuk oleh posisinya sebagai penulis kulit putih abad ke-19."),
    h3("Pertanyaan Kritis"),
    ul([
      "Bagaimana novel ini menentang perbudakan?",
      "Di mana novel ini masih terjebak dalam stereotip zamannya?",
      "Bagaimana suara orang Afrika-Amerika sendiri memperkaya pemahaman tentang perbudakan?",
      "Apa perbedaan antara niat abolisionis dan dampak representasi?"
    ])
  ),
  chap("Warisan dan Pembelajaran",
    p("Uncle Tom's Cabin penting dipelajari sebagai dokumen sejarah sastra dan politik. Ia membantu kita memahami bagaimana cerita membentuk opini publik. Pada saat yang sama, ia mengingatkan bahwa karya yang bermaksud membela keadilan pun perlu dibaca dengan kritik etis."),
    h3("Pertanyaan Diskusi"),
    ol([
      "Mengapa novel ini begitu berpengaruh pada masanya?",
      "Bagaimana kita menghormati korban perbudakan saat membaca teks sejarah yang sulit?",
      "Apa pelajaran dari novel ini tentang hubungan sastra dan keadilan sosial?"
    ]),
    p('<div class="footer">Panduan edukatif Pustaka Namlah berdasarkan karya domain publik Harriet Beecher Stowe. Disajikan dengan konteks historis dan pembacaan kritis.</div>')
  ),
]
}

BOOKS[153] = {
"description": "A study guide to Homer's Odyssey, helping modern readers explore its epic journey, characters, themes, and historical context.",
"chapters": [
  chap("Introduction: The Odyssey",
    p("The <em>Odyssey</em>, attributed to Homer, is one of the foundational epics of ancient Greek literature. Composed in the early centuries BCE through oral tradition and later written down, it tells the story of Odysseus's long journey home after the Trojan War."),
    p("This study guide offers a clear, modern entry point for readers. The original epic is in the public domain. Quotations, when used, are brief and from public-domain translations."),
    note("<strong>Note:</strong> The Odyssey contains violence, deception, and ancient cultural values that may require critical reading.")
  ),
  chap("Epic Structure and Story Overview",
    p("The Odyssey is organized into 24 books. It begins in medias res, with Odysseus trapped on Calypso's island, while his son Telemachus searches for news of him in Ithaca. The narrative weaves together adventure, homecoming, identity, and divine intervention."),
    h3("Major Journey Episodes"),
    ul([
      "The Lotus-Eaters and the temptation to forget home.",
      "Polyphemus the Cyclops and Odysseus's cunning.",
      "Circe and the transformation of men.",
      "The Underworld and encounters with the dead.",
      "The Sirens, Scylla, and Charybdis.",
      "Calypso's island and the final voyage home."
    ])
  ),
  chap("Main Characters",
    ul([
      "<strong>Odysseus:</strong> clever, resilient, flawed hero of many turns.",
      "<strong>Penelope:</strong> intelligent and faithful, resisting the suitors.",
      "<strong>Telemachus:</strong> grows from uncertain youth to active son.",
      "<strong>Athena:</strong> goddess of wisdom who aids Odysseus.",
      "<strong>Poseidon:</strong> god whose anger delays Odysseus's return.",
      "<strong>The Suitors:</strong> represent disorder and disrespect in Ithaca."
    ])
  ),
  chap("Themes: Homecoming, Identity, and Hospitality",
    h3("Nostos (Homecoming)"),
    p("The heart of the Odyssey is nostos—the desire to return home. For Odysseus, home is not only a place but a relationship with family, community, and identity."),
    h3("Xenia (Hospitality)"),
    p("Ancient Greek culture valued hospitality to strangers. The epic repeatedly tests characters by how they treat guests. Good hosts honor xenia; bad hosts invite ruin."),
    h3("Cunning and Wisdom"),
    p("Odysseus is famous for metis, or cunning intelligence. His success often comes from wit, storytelling, and patience, not only strength.")
  ),
  chap("Reading the Odyssey Critically",
    p("Modern readers can admire the epic's artistry while questioning its values. The poem reflects ancient gender roles, violence, slavery, and divine politics. A critical reading asks how these elements shaped the story and how we interpret them today."),
    h3("Discussion Points"),
    ul([
      "How does the epic portray heroism?",
      "What roles do women play, and where are their limits?",
      "Is Odysseus admirable, troubling, or both?",
      "How does hospitality function as a moral test?"
    ])
  ),
  chap("Why the Odyssey Still Matters",
    p("The Odyssey endures because it speaks to universal experiences: longing for home, facing trials, changing through hardship, and trying to reclaim one's place in the world. Its monsters and gods are memorable, but its human questions are what keep readers returning."),
    h3("Study Questions"),
    ol([
      "What does 'home' mean in the Odyssey?",
      "How does Telemachus's journey mirror Odysseus's?",
      "Which episode best reveals Odysseus's character?",
      "What can modern readers learn from ancient epics?"
    ]),
    p('<div class="footer">Educational study guide by Pustaka Namlah. Based on Homer\'s public-domain epic.</div>')
  ),
]
}
