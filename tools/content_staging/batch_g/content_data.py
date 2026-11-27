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
