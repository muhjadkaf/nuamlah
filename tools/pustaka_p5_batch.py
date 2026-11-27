#!/usr/bin/env python3
"""Pustaka P5 batch - 50 new educational/public-domain ebooks for Namlah Pustaka.

Run via Odoo shell:
  cd /home/mintbag/odoo-dev/odoo-20.0.post20261114
  PYTHONPATH=. /home/mintbag/odoo-dev/venv/bin/python -m odoo shell \
    -c /home/mintbag/odoo-dev/odoo-nml.conf -d nml --no-http <<'PY'
from tools.pustaka_p5_batch import BOOKS
from tools.pustaka_import import import_books
import_books(env, BOOKS)
PY

Or inside shell:
  from tools.pustaka_p5_batch import BOOKS
  from tools.pustaka_import import import_books
  import_books(env, BOOKS)

Content policy:
- Public-domain sources are attributed; original summaries/study guides/educational compilations are marked CC BY 4.0.
- No long copyrighted text copied.
"""

BOOKS = [
  {
    "title": "Frankenstein: Panduan Belajar dan Ringkasan",
    "author": "Mary Shelley (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1818,
    "lang": "id",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "Panduan belajar dan ringkasan edukatif atas novel domain publik Frankenstein karya Mary Shelley (1818). Disusun sebagai materi pembelajaran bahasa dan sastra. Atribusi: Mary Shelley, Frankenstein; or, The Modern Prometheus (1818), Public Domain.",
    "source": "Project Gutenberg - Frankenstein",
    "source_url": "https://www.gutenberg.org/ebooks/84",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Latar Belakang Karya",
        "<p>Frankenstein; or, The Modern Prometheus adalah novel karya Mary Shelley yang pertama kali diterbitkan pada 1818. Karya ini lahir dari percakapan tentang sains, kehidupan, dan imajinasi pada musim panas 1816 di Jenewa. Sebagai karya domain publik, novel ini menjadi fondasi penting bagi genre fiksi ilmiah dan sastra gotik.</p><p>Novel ini menggunakan struktur cerita berbingkai: surat-surat Kapten Robert Walton membingkai kisah Victor Frankenstein, yang di dalamnya juga memuat suara sang Makhluk. Struktur ini membantu pembaca melihat peristiwa dari beberapa sudut pandang dan menilai tanggung jawab moral para tokoh.</p><p>Panduan ini merangkum alur, tokoh, dan tema utama untuk tujuan pembelajaran. Pembaca dianjurkan membaca teks asli domain publik untuk pengalaman sastra yang utuh.</p>"
      ],
      [
        "Tokoh dan Konflik",
        "<p>Victor Frankenstein adalah ilmuwan muda yang terobsesi menciptakan kehidupan. Ambisinya membawanya pada penemuan, tetapi ia gagal bertanggung jawab atas ciptaannya. Konflik utama bukan hanya antara pencipta dan makhluk, melainkan antara ambisi, etika, dan akibat.</p><p>Sang Makhluk digambarkan sebagai sosok yang cerdas dan peka, namun ditolak karena penampilannya. Penolakan berulang membuatnya berubah dari makhluk yang ingin diterima menjadi sosok yang diliputi kemarahan. Shelley mengajak pembaca bertanya: siapa yang sebenarnya menciptakan monster?</p><p>Tokoh pendukung seperti Elizabeth Lavenza, Henry Clerval, dan Robert Walton memperjelas nilai persahabatan, kasih sayang, dan batas ambisi. Setiap tokoh menjadi cermin pilihan moral yang berbeda.</p>"
      ],
      [
        "Tema Utama",
        "<p>Tema tanggung jawab ilmiah sangat menonjol. Shelley menunjukkan bahwa kemampuan menciptakan sesuatu tidak otomatis memberi kebijaksanaan untuk mengelolanya. Pertanyaan ini tetap relevan dalam diskusi teknologi modern, termasuk kecerdasan buatan dan bioteknologi.</p><p>Tema keterasingan dan kebutuhan akan penerimaan juga kuat. Makhluk tidak lahir jahat; ia belajar dari perlakuan manusia. Novel ini mengkritik penilaian berdasarkan rupa dan menekankan pentingnya empati.</p><p>Tema ambisi dan batas pengetahuan muncul melalui perjalanan Victor dan Walton. Keduanya mengejar pencapaian besar, tetapi Walton akhirnya belajar menahan diri demi keselamatan awaknya, menunjukkan kemungkinan pilihan yang lebih bijak.</p>"
      ],
      [
        "Pertanyaan Diskusi",
        "<p>Apa tanggung jawab pencipta terhadap ciptaannya? Bagaimana pertanyaan ini dapat diterapkan pada teknologi masa kini? Siswa dapat membandingkan keputusan Victor dengan standar etika penelitian modern.</p><p>Bagaimana masyarakat berkontribusi pada perilaku sang Makhluk? Diskusi ini dapat dikaitkan dengan tema inklusi, prasangka, dan tanggung jawab sosial.</p><p>Mengapa Shelley menggunakan banyak narator? Pertimbangkan bagaimana sudut pandang memengaruhi simpati pembaca dan pemahaman tentang kebenaran.</p>"
      ]
    ]
  },
  {
    "title": "The Strange Case of Dr Jekyll and Mr Hyde: Study Guide",
    "author": "Robert Louis Stevenson (educational adaptation by Pustaka Namlah Team)",
    "year": 1886,
    "lang": "en",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Robert Louis Stevenson's public-domain novella The Strange Case of Dr Jekyll and Mr Hyde (1886). Includes summary, themes, and discussion prompts. Attribution: Robert Louis Stevenson, Public Domain.",
    "source": "Project Gutenberg - Strange Case of Dr Jekyll and Mr Hyde",
    "source_url": "https://www.gutenberg.org/ebooks/43",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Background and Context",
        "<p>Published in 1886, The Strange Case of Dr Jekyll and Mr Hyde is a novella by Robert Louis Stevenson. Set in Victorian London, it reflects anxieties about respectability, science, and the hidden sides of human nature. The work is in the public domain and remains widely read in literature and ethics courses.</p><p>Stevenson tells the story through Mr. Utterson, a lawyer whose careful investigation gradually reveals the connection between the respectable Dr. Jekyll and the violent Mr. Hyde. This mystery structure keeps readers engaged while raising moral questions.</p><p>This guide is an original educational compilation designed to support classroom discussion and independent study.</p>"
      ],
      [
        "Plot Summary",
        "<p>Mr. Utterson becomes concerned after learning that his friend Dr. Jekyll has made a strange will leaving his possessions to Edward Hyde. Hyde is soon linked to disturbing acts, including the assault of a young girl and the murder of Sir Danvers Carew.</p><p>As Utterson investigates, he discovers that Jekyll and Hyde are connected in a way no one suspects. Jekyll, a respected doctor, has created a potion that transforms him into Hyde, allowing him to act on impulses without social consequences.</p><p>Over time, Jekyll loses control over the transformations. Hyde becomes stronger, and Jekyll's attempts to return to his former life fail. The truth is revealed through letters and testimonies after Jekyll's final disappearance.</p>"
      ],
      [
        "Themes and Interpretation",
        "<p>The novella explores the duality of human nature. Jekyll believes he can separate good and evil, but the experiment shows that dividing the self can be destructive. Stevenson suggests that moral responsibility cannot be escaped through secrecy.</p><p>Victorian respectability is another key theme. Characters care deeply about reputation, yet the story exposes what may be hidden behind a respectable appearance. The foggy London setting reinforces the mood of concealment and uncertainty.</p><p>The story also raises questions about scientific ethics. Jekyll's pursuit of knowledge lacks humility and foresight. His tragedy warns against experimentation without regard for moral limits.</p>"
      ],
      [
        "Discussion Questions",
        "<p>Is Jekyll responsible for Hyde's actions? Why or why not? Students can debate personal accountability, intention, and consequence.</p><p>How does Stevenson use setting and narrative structure to create suspense? Consider the role of Utterson as a detective-like observer.</p><p>What does the novella suggest about the relationship between public identity and private desire? Compare Victorian concerns with modern discussions of identity.</p>"
      ]
    ]
  },
  {
    "title": "The Adventures of Tom Sawyer: Panduan Edukasi",
    "author": "Mark Twain (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1876,
    "lang": "id",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif untuk novel domain publik The Adventures of Tom Sawyer karya Mark Twain (1876). Berisi ringkasan, analisis tokoh, dan nilai pembelajaran untuk pembaca muda dan pendidik. Atribusi: Mark Twain, Public Domain.",
    "source": "Project Gutenberg - The Adventures of Tom Sawyer",
    "source_url": "https://www.gutenberg.org/ebooks/74",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Tentang Novel",
        "<p>The Adventures of Tom Sawyer adalah novel karya Mark Twain yang terbit pada 1876. Berlatar di kota fiksi St. Petersburg, Missouri, di tepi Sungai Mississippi, novel ini menggambarkan masa kanak-kanak dengan humor, petualangan, dan pengamatan sosial. Karya ini berstatus domain publik.</p><p>Mark Twain, nama pena Samuel Langhorne Clemens, dikenal karena gaya bahasanya yang hidup dan kritik sosialnya yang halus. Melalui tokoh Tom, Twain menangkap rasa ingin tahu, kenakalan, dan keberanian anak-anak.</p><p>Panduan ini disusun untuk membantu siswa memahami alur cerita, tokoh, dan nilai moral tanpa menggantikan pengalaman membaca karya asli.</p>"
      ],
      [
        "Ringkasan Alur",
        "<p>Tom Sawyer adalah anak yang cerdas, imajinatif, dan sering membuat ulah. Ia tinggal bersama Bibi Polly dan sering berusaha menghindari hukuman dengan akalnya. Salah satu adegan terkenal adalah ketika Tom membuat teman-temannya menganggap mengecat pagar sebagai pekerjaan yang menyenangkan.</p><p>Petualangan Tom berubah serius ketika ia dan Huckleberry Finn menyaksikan kejadian di pemakaman yang melibatkan Injun Joe. Rasa takut dan kebingungan moral membuat Tom bergulat dengan keputusan untuk berbicara atau diam.</p><p>Cerita berkembang melalui petualangan di pulau, pencarian harta, dan keberanian Tom saat menghadapi bahaya. Pada akhirnya, Tom menunjukkan pertumbuhan karakter dengan mengambil sikap yang benar dan bertanggung jawab.</p>"
      ],
      [
        "Tokoh dan Nilai",
        "<p>Tom Sawyer mewakili energi masa kecil: ingin bebas, suka berimajinasi, tetapi juga mampu belajar dari kesalahan. Perkembangannya menunjukkan bahwa kedewasaan dapat tumbuh dari pengalaman nyata.</p><p>Huckleberry Finn adalah sahabat Tom yang hidup di pinggir masyarakat. Persahabatan mereka menunjukkan loyalitas, tetapi juga memperlihatkan perbedaan latar sosial. Bibi Polly mewakili kasih sayang orang dewasa yang tegas namun peduli.</p><p>Novel ini mengajarkan nilai kejujuran, keberanian, dan tanggung jawab. Twain juga mengajak pembaca melihat bagaimana komunitas membentuk perilaku anak-anak.</p>"
      ],
      [
        "Kegiatan Belajar",
        "<p>Siswa dapat menulis ulang satu adegan dari sudut pandang tokoh lain, misalnya Huck atau Bibi Polly. Latihan ini membantu memahami perspektif naratif.</p><p>Diskusikan mengapa adegan pagar menjadi simbol kreativitas dan psikologi sosial. Apa yang Tom pahami tentang motivasi manusia?</p><p>Buat peta petualangan Tom dan tandai momen ketika ia membuat keputusan penting. Identifikasi perubahan karakter dari awal hingga akhir cerita.</p>"
      ]
    ]
  },
  {
    "title": "Little Women: Study Guide and Learning Companion",
    "author": "Louisa May Alcott (educational adaptation by Pustaka Namlah Team)",
    "year": 1868,
    "lang": "en",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "An educational companion to Louisa May Alcott's public-domain novel Little Women (1868). Focuses on family, character growth, and social context. Attribution: Louisa May Alcott, Public Domain.",
    "source": "Project Gutenberg - Little Women",
    "source_url": "https://www.gutenberg.org/ebooks/514",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Introduction",
        "<p>Little Women, published in 1868 by Louisa May Alcott, follows the four March sisters—Meg, Jo, Beth, and Amy—as they grow up during and after the American Civil War. The novel is in the public domain and is valued for its warm portrayal of family life and personal development.</p><p>Alcott drew inspiration from her own family experiences. The story balances domestic scenes with questions about ambition, duty, poverty, and identity. Its enduring appeal comes from the distinct personalities of the sisters and their realistic struggles.</p><p>This study guide provides an original educational overview for readers, students, and teachers.</p>"
      ],
      [
        "The March Sisters",
        "<p>Meg represents responsibility and the desire for comfort, but she also learns the value of love and humility. Jo is independent, creative, and passionate about writing; her journey explores ambition and self-expression in a society with limited roles for women.</p><p>Beth is gentle, musical, and compassionate. Her quiet strength influences everyone around her. Amy is artistic and socially aware, learning to balance personal desire with maturity and empathy.</p><p>Together, the sisters show different paths to growth. Alcott does not present one perfect model; instead, she suggests that character is formed through choices, relationships, and perseverance.</p>"
      ],
      [
        "Themes",
        "<p>Family and solidarity are central themes. The March family faces financial hardship, but their mutual support gives them resilience. The novel emphasizes that wealth is not the only measure of a good life.</p><p>Gender and ambition appear through Jo's writing and the sisters' different aspirations. Alcott portrays women as complex individuals with talents, flaws, and dreams.</p><p>Moral growth is another theme. Influenced by moral literature and their parents' guidance, the sisters learn from mistakes. The book presents growth as gradual and human rather than perfect.</p>"
      ],
      [
        "Classroom Activities",
        "<p>Compare two sisters and analyze how each responds to a similar challenge. What values guide their decisions?</p><p>Write a short letter from one character to another during a key moment in the story. Focus on voice, emotion, and historical context.</p><p>Discuss how the novel's ideas about work, family, and women's roles relate to contemporary life. Which lessons still feel relevant?</p>"
      ]
    ]
  },
  {
    "title": "The Count of Monte Cristo: Ringkasan dan Kajian",
    "author": "Alexandre Dumas (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1844,
    "lang": "id",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "Ringkasan dan kajian edukatif atas novel petualangan domain publik The Count of Monte Cristo karya Alexandre Dumas (1844). Membahas keadilan, balas dendam, dan pengampunan. Atribusi: Alexandre Dumas, Public Domain.",
    "source": "Project Gutenberg - The Count of Monte Cristo",
    "source_url": "https://www.gutenberg.org/ebooks/1184",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Latar dan Premis",
        "<p>The Count of Monte Cristo adalah novel karya Alexandre Dumas yang diterbitkan pada 1844. Cerita ini mengikuti Edmond Dantès, seorang pelaut muda yang dijebak pada hari kebahagiaannya dan dipenjara secara tidak adil. Karya ini termasuk domain publik dan dikenal karena alur balas dendam yang kompleks.</p><p>Latar sejarah novel berada pada masa setelah kejatuhan Napoleon dan pemulihan kekuasaan Bourbon di Prancis. Ketegangan politik ini menjadi bagian penting dari konflik awal yang menimpa Dantès.</p><p>Kajian ini disusun sebagai bahan belajar sastra, etika, dan sejarah.</p>"
      ],
      [
        "Perjalanan Edmond Dantès",
        "<p>Di penjara Château d'If, Dantès mengalami keputusasaan tetapi juga memperoleh pengetahuan dari Abbé Faria. Pertemuan ini mengubah hidupnya: ia belajar, memahami konspirasi yang menjatuhkannya, dan mengetahui keberadaan harta tersembunyi.</p><p>Setelah melarikan diri, Dantès menemukan harta dan mengubah dirinya menjadi Count of Monte Cristo. Dengan kekayaan, kecerdasan, dan identitas baru, ia merancang rencana untuk menghadapi orang-orang yang mengkhianatinya.</p><p>Transformasi Dantès menimbulkan pertanyaan: apakah ia mencari keadilan atau sekadar balas dendam? Novel ini mengeksplorasi batas antara keduanya.</p>"
      ],
      [
        "Keadilan, Balas Dendam, dan Batas Moral",
        "<p>Balas dendam memberi Dantès kekuatan, tetapi juga membahayakan kemanusiaannya. Dumas menunjukkan bahwa membalas luka dapat menciptakan luka baru, termasuk bagi orang yang tidak bersalah.</p><p>Tema keadilan dalam novel tidak sederhana. Sistem hukum gagal melindungi Dantès, tetapi tindakan pribadi Dantès juga tidak selalu adil. Pembaca diajak menilai apakah tujuan mulia dapat membenarkan cara yang merusak.</p><p>Pada bagian akhir, novel bergerak ke arah refleksi dan kemungkinan pengampunan. Pesan ini memberi kedalaman moral pada cerita petualangan.</p>"
      ],
      [
        "Pertanyaan Kajian",
        "<p>Bagaimana pengalaman penjara mengubah identitas Dantès? Bandingkan Dantès muda dengan Count of Monte Cristo.</p><p>Siapa tokoh yang paling bertanggung jawab atas ketidakadilan dalam cerita? Apakah sistem atau individu?</p><p>Apakah akhir cerita memberikan penyelesaian moral yang memuaskan? Jelaskan pandangan Anda dengan contoh dari alur.</p>"
      ]
    ]
  },
  {
    "title": "Leviathan: Selected Chapters Study Guide",
    "author": "Thomas Hobbes (educational adaptation by Pustaka Namlah Team)",
    "year": 1651,
    "lang": "en",
    "cat": "Filsafat",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to selected ideas from Thomas Hobbes's Leviathan (1651), public domain. Covers social contract, sovereignty, and political order. Attribution: Thomas Hobbes, Leviathan, Public Domain.",
    "source": "Project Gutenberg - Leviathan",
    "source_url": "https://www.gutenberg.org/ebooks/3207",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Hobbes and His Time",
        "<p>Thomas Hobbes wrote Leviathan during a period of political upheaval in England. The English Civil War shaped his concern with order, conflict, and the foundations of political authority. His work remains a cornerstone of political philosophy.</p><p>Hobbes aimed to explain why people form states and what makes political authority legitimate. He used a rational, almost scientific style of argument, starting from assumptions about human nature and social conditions.</p><p>This guide summarizes key ideas for educational use and encourages readers to consult the public-domain source text.</p>"
      ],
      [
        "State of Nature and Social Contract",
        "<p>Hobbes famously described the state of nature as a condition where there is no common power to keep order. In such a condition, people face insecurity, and life can become, in his words, \"solitary, poor, nasty, brutish, and short.\"</p><p>To escape this insecurity, individuals agree to form a social contract. They give up certain freedoms to a common authority in exchange for peace and protection. The contract is not merely historical; it is a way of explaining the rational basis of political obedience.</p><p>This argument raises enduring questions: How much liberty should people trade for security? What happens when authority fails to protect?</p>"
      ],
      [
        "Sovereignty and Law",
        "<p>For Hobbes, sovereignty must be strong enough to prevent a return to conflict. The sovereign—whether an individual or assembly—holds authority to make and enforce laws. Law provides a common standard that replaces private judgment in matters of public order.</p><p>Hobbes's view is often debated. Critics worry that strong sovereignty can threaten liberty. Supporters argue that without effective authority, rights and cooperation become fragile. The tension between order and freedom remains central to political thought.</p><p>Studying Hobbes helps readers understand why modern states claim authority and why citizens continue to debate the limits of that authority.</p>"
      ],
      [
        "Modern Relevance",
        "<p>Hobbes's ideas appear in debates about emergency powers, public safety, and social trust. During crises, societies often reconsider the balance between individual rights and collective security.</p><p>His work also informs discussions about international relations, where the absence of a global sovereign can resemble a state of nature among states.</p><p>Discussion prompt: Do you agree with Hobbes that security is the primary purpose of government? What other purposes should a state serve?</p>"
      ]
    ]
  },
  {
    "title": "Utilitarianism: Panduan Memahami Etika Kebahagiaan",
    "author": "John Stuart Mill (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1863,
    "lang": "id",
    "cat": "Filsafat",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif untuk memahami Utilitarianism karya John Stuart Mill (1863), domain publik. Membahas prinsip kebahagiaan terbesar, kualitas kesenangan, dan keadilan. Atribusi: John Stuart Mill, Public Domain.",
    "source": "Project Gutenberg - Utilitarianism",
    "source_url": "https://www.gutenberg.org/ebooks/11224",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Apa Itu Utilitarianisme?",
        "<p>Utilitarianism adalah esai filosofis karya John Stuart Mill yang diterbitkan pada 1863. Dalam karya ini, Mill menjelaskan dan membela prinsip utilitas: tindakan dinilai benar sejauh cenderung meningkatkan kebahagiaan, dan salah sejauh menghasilkan ketidakbahagiaan.</p><p>Mill menulis untuk menjawab kesalahpahaman terhadap utilitarianisme. Banyak kritik menganggap teori ini merendahkan manusia menjadi makhluk yang hanya mengejar kesenangan rendah. Mill menanggapi dengan membedakan kualitas kesenangan.</p><p>Panduan ini menyajikan gagasan utama dalam bahasa yang mudah dipahami untuk pelajar dan pembaca umum.</p>"
      ],
      [
        "Kebahagiaan dan Kualitas Kesenangan",
        "<p>Mill berpendapat bahwa tidak semua kesenangan sama. Kesenangan intelektual, moral, dan estetika memiliki nilai lebih tinggi daripada kesenangan yang hanya bersifat fisik. Ia menegaskan bahwa manusia, karena memiliki kapasitas yang lebih tinggi, tidak akan puas hanya dengan kesenangan rendah.</p><p>Gagasan ini penting karena mengubah citra utilitarianisme. Kebahagiaan bukan sekadar jumlah kesenangan sesaat, melainkan kesejahteraan yang lebih luas dan bermartabat.</p><p>Dalam praktik, pertanyaan yang muncul adalah: siapa yang menentukan kualitas kesenangan? Mill menjawab bahwa orang yang pernah mengalami kedua jenis kesenangan dapat memberikan penilaian yang lebih baik.</p>"
      ],
      [
        "Keadilan dan Tanggung Jawab Moral",
        "<p>Salah satu tantangan utilitarianisme adalah hubungannya dengan keadilan. Apakah tindakan yang menghasilkan kebahagiaan terbesar dapat membenarkan ketidakadilan? Mill berusaha menunjukkan bahwa keadilan memiliki dasar yang kuat dalam utilitas karena aturan keadilan melindungi kepentingan manusia yang sangat penting.</p><p>Mill juga menekankan bahwa kita tidak selalu harus menghitung konsekuensi dari nol. Pengalaman manusia telah menghasilkan aturan moral yang berguna. Namun, aturan tersebut tetap dapat ditinjau ketika terjadi konflik.</p><p>Pendekatan ini membuat utilitarianisme lebih fleksibel, tetapi juga menuntut pertimbangan yang matang.</p>"
      ],
      [
        "Penerapan dalam Kehidupan",
        "<p>Utilitarianisme sering digunakan dalam kebijakan publik, kesehatan, dan etika bisnis. Misalnya, saat sumber daya terbatas, pembuat keputusan harus mempertimbangkan dampak kebijakan terhadap banyak orang.</p><p>Namun, penerapan harus hati-hati. Menghitung manfaat tidak boleh mengabaikan martabat individu. Diskusi etika modern sering menggabungkan utilitarianisme dengan prinsip hak dan keadilan.</p><p>Pertanyaan diskusi: Kapan kepentingan banyak orang boleh didahulukan? Kapan hak individu harus tetap dijaga meskipun tidak memaksimalkan kebahagiaan total?</p>"
      ]
    ]
  },
  {
    "title": "The Problems of Philosophy: A Beginner's Guide",
    "author": "Bertrand Russell (educational adaptation by Pustaka Namlah Team)",
    "year": 1912,
    "lang": "en",
    "cat": "Filsafat",
    "access": "public",
    "published": True,
    "desc": "A beginner-friendly educational guide to Bertrand Russell's The Problems of Philosophy (1912), public domain. Introduces appearance and reality, knowledge, and the value of philosophy. Attribution: Bertrand Russell, Public Domain.",
    "source": "Project Gutenberg - The Problems of Philosophy",
    "source_url": "https://www.gutenberg.org/ebooks/5827",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Why Philosophy Matters",
        "<p>Bertrand Russell published The Problems of Philosophy in 1912 as an accessible introduction to philosophical thinking. The book is in the public domain and remains valuable for beginners because it shows how ordinary questions lead to deep inquiry.</p><p>Russell does not treat philosophy as a collection of fixed answers. Instead, he presents it as a discipline that clarifies questions, examines assumptions, and expands our sense of possibility.</p><p>This guide summarizes key themes and offers prompts for reflection.</p>"
      ],
      [
        "Appearance and Reality",
        "<p>Russell begins by asking what we can truly know about the world. A table may look smooth, brown, and rectangular, but its appearance changes with light, angle, and distance. This raises the question: what is the real table behind appearances?</p><p>He distinguishes sense-data—the things immediately known in sensation—from physical objects, which we infer. This distinction challenges naive realism, the assumption that the world is exactly as we perceive it.</p><p>The discussion encourages intellectual humility. We may know less directly than we think, but philosophical reasoning can still guide us toward justified beliefs.</p>"
      ],
      [
        "Knowledge and Certainty",
        "<p>Russell explores how knowledge is possible. Some knowledge comes from direct experience, while other knowledge depends on inference and principles. He examines induction, the idea that past patterns support expectations about the future, and notes its philosophical difficulties.</p><p>The problem of induction shows that everyday reasoning relies on assumptions that are hard to prove absolutely. Yet these assumptions remain practically necessary. Russell invites readers to live with careful uncertainty rather than False certainty.</p><p>This balance between doubt and reason is one of philosophy's most important lessons.</p>"
      ],
      [
        "The Value of Philosophy",
        "<p>Russell argues that philosophy's value lies not mainly in definite answers but in its effects on the mind. It enlarges our thoughts, reduces dogmatism, and helps us see ourselves as part of a larger world.</p><p>For students, philosophy builds critical thinking skills: asking clear questions, evaluating arguments, and recognizing hidden assumptions. These skills apply beyond philosophy classes.</p><p>Discussion question: Can uncertainty be valuable? How might philosophical doubt improve decision-making in daily life?</p>"
      ]
    ]
  },
  {
    "title": "Beyond Good and Evil: Panduan Bacaan Kritis",
    "author": "Friedrich Nietzsche (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1886,
    "lang": "id",
    "cat": "Filsafat",
    "access": "public",
    "published": True,
    "desc": "Panduan bacaan kritis untuk Beyond Good and Evil karya Friedrich Nietzsche (1886), domain publik. Menyajikan konteks, tema utama, dan pertanyaan refleksi secara edukatif. Atribusi: Friedrich Nietzsche, Public Domain.",
    "source": "Project Gutenberg - Beyond Good and Evil",
    "source_url": "https://www.gutenberg.org/ebooks/4363",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Konteks Nietzsche",
        "<p>Beyond Good and Evil diterbitkan pada 1886 oleh Friedrich Nietzsche. Buku ini menantang banyak asumsi moral dan filosofis Eropa pada zamannya. Sebagai karya domain publik, teks ini sering dipelajari dalam filsafat, sastra, dan teori budaya.</p><p>Nietzsche menulis dengan gaya aforistik: singkat, tajam, dan kadang provokatif. Gaya ini memaksa pembaca aktif menafsirkan, bukan sekadar menerima kesimpulan.</p><p>Panduan ini bertujuan membantu pembaca memahami gagasan utama secara kritis dan bertanggung jawab.</p>"
      ],
      [
        "Kritik Moral Tradisional",
        "<p>Nietzsche mempertanyakan ide bahwa moralitas bersifat universal dan netral. Ia mengajak pembaca melihat bagaimana nilai-nilai moral terbentuk dari sejarah, psikologi, dan hubungan kekuasaan.</p><p>Istilah \"beyond good and evil\" tidak berarti mengajak kekacauan. Nietzsche lebih menantang pembaca untuk memeriksa asal-usul nilai dan tidak menerima oposisi sederhana antara baik dan buruk tanpa refleksi.</p><p>Pendekatan ini dapat membuat pembaca tidak nyaman, tetapi juga membuka ruang untuk berpikir lebih jujur tentang motif dan nilai.</p>"
      ],
      [
        "Perspektivisme dan Pengetahuan",
        "<p>Salah satu gagasan penting Nietzsche adalah perspektivisme: pandangan bahwa pengetahuan manusia selalu terkait dengan sudut pandang. Ini tidak berarti semua pendapat sama benar, tetapi mengingatkan bahwa klaim objektivitas sering memiliki latar tertentu.</p><p>Bagi pelajar, perspektivisme berguna sebagai alat kritis. Saat membaca teks atau berita, kita dapat bertanya: dari perspektif mana ini ditulis? Nilai apa yang diasumsikan?</p><p>Namun, penting juga untuk tidak jatuh ke relativisme total. Tantangannya adalah menjaga keterbukaan sekaligus tetap menilai argumen secara cermat.</p>"
      ],
      [
        "Membaca Secara Kritis",
        "<p>Saat membaca Nietzsche, bedakan antara kutipan terkenal dan argumen lengkap. Aforisme dapat mudah disalahpahami jika dipisahkan dari konteks.</p><p>Ajukan pertanyaan: Apa yang dikritik Nietzsche? Alternatif apa yang ia tawarkan? Di mana argumennya kuat, dan di mana perlu dipertanyakan?</p><p>Diskusi kelas dapat menghubungkan gagasan Nietzsche dengan etika modern, psikologi, dan budaya populer, sambil tetap menjaga ketelitian membaca.</p>"
      ]
    ]
  },
  {
    "title": "The Nicomachean Ethics: A Practical Study Guide",
    "author": "Aristotle (educational adaptation by Pustaka Namlah Team)",
    "year": -340,
    "lang": "en",
    "cat": "Filsafat",
    "access": "public",
    "published": True,
    "desc": "A practical study guide to Aristotle's Nicomachean Ethics, public domain. Explores virtue, happiness, character, and practical wisdom. Attribution: Aristotle, Nicomachean Ethics, Public Domain.",
    "source": "Project Gutenberg - The Ethics of Aristotle",
    "source_url": "https://www.gutenberg.org/ebooks/8438",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Aristotle's Ethical Project",
        "<p>The Nicomachean Ethics is one of Aristotle's most influential works. Written in the 4th century BCE, it asks a practical question: how should a human being live well? The work is in the public domain and remains foundational in ethics education.</p><p>Aristotle approaches ethics not as abstract rule-following alone, but as the development of character. He is interested in what kind of person we become through our habits and choices.</p><p>This guide offers an accessible educational summary of major ideas.</p>"
      ],
      [
        "Eudaimonia and Virtue",
        "<p>Aristotle argues that the highest human good is eudaimonia, often translated as flourishing or living well. Eudaimonia is not a momentary feeling of pleasure; it is a lasting condition of living in accordance with virtue and reason.</p><p>Virtues are character traits developed through practice. Courage, generosity, honesty, and justice are not simply inherited; they are cultivated by acting well repeatedly. Ethics, for Aristotle, is learned by doing.</p><p>This view connects moral education to daily habits. Small choices shape character over time.</p>"
      ],
      [
        "The Golden Mean and Practical Wisdom",
        "<p>Aristotle describes many virtues as a mean between extremes. Courage, for example, lies between cowardice and recklessness. The mean is not a mechanical midpoint; it depends on context, person, and situation.</p><p>Practical wisdom, or phronesis, is the ability to judge what is appropriate in particular circumstances. It combines moral understanding with experience. Without practical wisdom, rules can be applied rigidly or poorly.</p><p>This idea makes Aristotle's ethics useful in real life, where situations are often complex and require judgment.</p>"
      ],
      [
        "Applying Aristotle Today",
        "<p>Aristotle's ethics can inform leadership, education, and personal development. Instead of asking only \"What should I do?\" we can also ask \"What kind of person am I becoming?\"</p><p>In classrooms, students can reflect on habits that support learning: patience, curiosity, fairness, and perseverance. In communities, virtues support trust and cooperation.</p><p>Discussion prompt: Choose one virtue and describe how it can be practiced in a modern setting such as school, work, or online life.</p>"
      ]
    ]
  },
  {
    "title": "The History of the Peloponnesian War: Study Guide",
    "author": "Thucydides (educational adaptation by Pustaka Namlah Team)",
    "year": -431,
    "lang": "en",
    "cat": "Sejarah",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Thucydides' History of the Peloponnesian War, public domain. Covers conflict, power, leadership, and historical method. Attribution: Thucydides, Public Domain.",
    "source": "Project Gutenberg - The History of the Peloponnesian War",
    "source_url": "https://www.gutenberg.org/ebooks/7142",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Thucydides and Historical Inquiry",
        "<p>Thucydides wrote about the war between Athens and Sparta in the fifth century BCE. His work is valued not only as history but also as an early example of critical historical method. He sought to examine causes and human behavior rather than merely repeat myths.</p><p>The text is in the public domain and has influenced political theory, military studies, and international relations. Thucydides focused on evidence, speeches, and the motivations of states and leaders.</p><p>This guide introduces key themes for students approaching the work for the first time.</p>"
      ],
      [
        "Causes and Power",
        "<p>A central theme is the role of power in relations between states. Thucydides examines how fear, honor, and interest shape political decisions. The growth of Athenian power and Spartan fear is often discussed as a structural cause of conflict.</p><p>The work shows that wars are rarely caused by a single event. Long-term rivalries, alliances, and miscalculations can combine to produce large-scale conflict.</p><p>Students can use this lens to analyze how historical causes are layered and complex.</p>"
      ],
      [
        "Leadership and Civic Judgment",
        "<p>Thucydides presents speeches and debates that reveal the values and reasoning of leaders. The funeral oration attributed to Pericles highlights Athenian ideals, while later episodes show the dangers of anger, haste, and demagoguery.</p><p>The plague in Athens and the Sicilian Expedition illustrate how internal crisis and poor judgment can weaken a powerful city. Thucydides invites readers to evaluate leadership by consequences, not just rhetoric.</p><p>This makes the work relevant for civic education: democratic societies need informed and reflective judgment.</p>"
      ],
      [
        "Lessons for Today",
        "<p>Modern readers often turn to Thucydides when thinking about conflict, diplomacy, and power transitions. While historical contexts differ, the human patterns of fear, ambition, and misjudgment remain recognizable.</p><p>Discussion question: What can leaders learn from Thucydides about decision-making during crisis? How should citizens evaluate claims made in moments of fear?</p>"
      ]
    ]
  },
  {
    "title": "The Communist Manifesto: Historical Study Guide",
    "author": "Karl Marx and Friedrich Engels (educational adaptation by Pustaka Namlah Team)",
    "year": 1848,
    "lang": "en",
    "cat": "Sejarah",
    "access": "public",
    "published": True,
    "desc": "An educational historical study guide to The Communist Manifesto (1848) by Karl Marx and Friedrich Engels, public domain. Presents context, arguments, and critical discussion questions. Attribution: Marx and Engels, Public Domain.",
    "source": "Project Gutenberg - The Communist Manifesto",
    "source_url": "https://www.gutenberg.org/ebooks/61",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Historical Context",
        "<p>The Communist Manifesto was published in 1848 by Karl Marx and Friedrich Engels during a period of industrial change and political revolution in Europe. It is a public-domain historical document that has had major influence on political thought and world history.</p><p>The manifesto responded to social conditions created by industrial capitalism, including urban poverty, labor conflicts, and changing class relations. Understanding its context helps readers interpret its claims.</p><p>This guide is designed for historical and civic education, not political advocacy.</p>"
      ],
      [
        "Main Arguments",
        "<p>Marx and Engels argue that history is shaped by class struggles. They describe the conflict between the bourgeoisie, who owned means of production, and the proletariat, who sold labor. The manifesto criticizes inequalities and instability they saw in capitalist society.</p><p>The authors also call for political organization and social change. Their proposals reflected 19th-century conditions and debates. Readers should distinguish between the historical text and the many later movements that interpreted it differently.</p><p>Studying the arguments requires careful reading: what claims are descriptive, what claims are predictive, and what claims are normative?</p>"
      ],
      [
        "Impact and Criticism",
        "<p>The manifesto influenced labor movements, political parties, revolutions, and academic debates. Its historical impact is undeniable, but interpretations and outcomes varied widely across countries and periods.</p><p>Critics have challenged its economic assumptions, predictions, and political implications. Supporters have emphasized its analysis of inequality and worker conditions. A balanced study considers both influence and criticism.</p><p>For students, the key skill is evaluating a historical text within its context while understanding its later effects.</p>"
      ],
      [
        "Discussion Questions",
        "<p>What social conditions in 1848 made the manifesto persuasive to some readers? How did industrialization shape its arguments?</p><p>How should historians evaluate a text that had diverse and contested real-world consequences?</p><p>Compare the manifesto's concerns about labor and inequality with contemporary debates. Which issues remain relevant, and which have changed?</p>"
      ]
    ]
  },
  {
    "title": "Hak-Hak Manusia: Panduan Sejarah The Rights of Man",
    "author": "Thomas Paine (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1791,
    "lang": "id",
    "cat": "Sejarah",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif sejarah atas karya domain publik The Rights of Man karya Thomas Paine (1791). Membahas hak alamiah, kewarganegaraan, dan debat politik era revolusi. Atribusi: Thomas Paine, Public Domain.",
    "source": "Project Gutenberg - Rights of Man",
    "source_url": "https://www.gutenberg.org/ebooks/3742",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Latar Revolusi",
        "<p>The Rights of Man ditulis oleh Thomas Paine pada 1791-1792 sebagai pembelaan terhadap Revolusi Prancis dan tanggapan terhadap kritik Edmund Burke. Karya ini berada dalam domain publik dan penting dalam sejarah pemikiran hak asasi dan demokrasi.</p><p>Paine menulis dalam konteks pergolakan politik besar. Ia percaya bahwa hak manusia tidak diberikan oleh pemerintah, tetapi melekat pada manusia sebagai manusia.</p><p>Panduan ini membantu pembaca memahami argumen Paine secara historis.</p>"
      ],
      [
        "Hak Alamiah dan Pemerintahan",
        "<p>Paine membedakan hak alamiah dan hak sipil. Hak alamiah melekat pada individu, sedangkan hak sipil berkaitan dengan perlindungan dan kerja sama dalam masyarakat. Pemerintah, menurut Paine, ada untuk melindungi hak-hak tersebut.</p><p>Ia mengkritik sistem monarki herediter dan hak istimewa aristokrasi. Bagi Paine, legitimasi politik harus berasal dari rakyat, bukan keturunan atau tradisi kekuasaan yang tertutup.</p><p>Argumen ini memengaruhi perkembangan gagasan konstitusi, kewarganegaraan, dan hak politik modern.</p>"
      ],
      [
        "Kesejahteraan dan Tanggung Jawab Sosial",
        "<p>Bagian yang sering kurang dikenal dari Rights of Man adalah usulan Paine tentang dukungan sosial, termasuk pendidikan, bantuan bagi orang miskin, dan pensiun usia tua. Ia melihat bahwa kebebasan politik perlu didukung oleh kondisi sosial yang layak.</p><p>Gagasan ini menunjukkan bahwa debat tentang hak tidak hanya soal kebebasan berbicara atau memilih, tetapi juga soal kemampuan hidup bermartabat.</p><p>Pembaca dapat membandingkan usulan Paine dengan sistem kesejahteraan modern dan perdebatan kebijakan publik saat ini.</p>"
      ],
      [
        "Refleksi Kritis",
        "<p>Paine menulis dengan gaya yang kuat dan persuasif. Siswa perlu membedakan retorika dari argumen dan menilai keduanya secara terpisah.</p><p>Pertanyaan diskusi: Apa yang dimaksud Paine dengan hak? Apakah semua hak bersifat universal? Bagaimana masyarakat menyeimbangkan hak individu dan kepentingan bersama?</p><p>Kajian sejarah atas Rights of Man membantu memahami akar wacana hak asasi manusia yang terus berkembang.</p>"
      ]
    ]
  },
  {
    "title": "Democracy in America: Selected Themes Study Guide",
    "author": "Alexis de Tocqueville (educational adaptation by Pustaka Namlah Team)",
    "year": 1835,
    "lang": "en",
    "cat": "Sejarah",
    "access": "public",
    "published": True,
    "desc": "A study guide to selected themes from Alexis de Tocqueville's Democracy in America (1835), public domain. Explores democracy, civic life, equality, and liberty. Attribution: Alexis de Tocqueville, Public Domain.",
    "source": "Project Gutenberg - Democracy in America, Vol. I",
    "source_url": "https://www.gutenberg.org/ebooks/815",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Tocqueville's Journey",
        "<p>Alexis de Tocqueville traveled to the United States in the early 1830s and published Democracy in America in 1835 and 1840. His work is in the public domain and remains a classic study of democratic society.</p><p>Tocqueville was both admirer and critic of democracy. He sought to understand its strengths, dangers, and cultural conditions. His perspective as an outside observer makes the work especially insightful.</p><p>This guide highlights selected themes for educational use.</p>"
      ],
      [
        "Equality and Liberty",
        "<p>Tocqueville saw the growth of equality as a defining feature of modern society. Equality can strengthen dignity and participation, but he warned that it may also create pressure for conformity or excessive dependence on centralized power.</p><p>He argued that liberty requires active civic habits. Democratic institutions work best when citizens participate in local affairs, associations, and public discussion.</p><p>The tension between equality and liberty remains relevant in modern democracies.</p>"
      ],
      [
        "Civil Society and Associations",
        "<p>One of Tocqueville's most influential observations concerns civil associations. He noticed that Americans formed groups to address common problems, from civic causes to social initiatives. These associations helped people practice cooperation and self-government.</p><p>Civil society can act as a bridge between individuals and the state. It creates spaces where citizens learn responsibility, negotiation, and public spirit.</p><p>Students can reflect on modern equivalents: community organizations, volunteer groups, student councils, and digital civic networks.</p>"
      ],
      [
        "Relevance Today",
        "<p>Tocqueville's warnings about majority tyranny, individualism, and soft despotism invite ongoing reflection. Democracies need not only elections but also culture, institutions, and habits that sustain freedom.</p><p>Discussion question: What civic habits are necessary for democracy to thrive today? How can schools help develop those habits?</p>"
      ]
    ]
  },
  {
    "title": "The Souls of Black Folk: Panduan Kajian Sejarah",
    "author": "W. E. B. Du Bois (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1903,
    "lang": "id",
    "cat": "Sejarah",
    "access": "public",
    "published": True,
    "desc": "Panduan kajian sejarah dan sosial atas The Souls of Black Folk karya W. E. B. Du Bois (1903), domain publik. Membahas warna garis, double consciousness, dan pendidikan. Atribusi: W. E. B. Du Bois, Public Domain.",
    "source": "Project Gutenberg - The Souls of Black Folk",
    "source_url": "https://www.gutenberg.org/ebooks/408",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Konteks dan Pentingnya Karya",
        "<p>The Souls of Black Folk diterbitkan pada 1903 oleh W. E. B. Du Bois. Buku ini merupakan karya domain publik yang menggabungkan sejarah, sosiologi, esai pribadi, dan kritik sosial. Du Bois menulis tentang pengalaman orang Afrika-Amerika setelah emansipasi.</p><p>Karya ini penting karena memberi suara intelektual dan moral terhadap ketidakadilan rasial di Amerika Serikat. Du Bois menantang pembaca untuk melihat dampak sejarah perbudakan dan diskriminasi terhadap kehidupan sosial.</p><p>Panduan ini disusun untuk pembelajaran sejarah, etika, dan studi sosial.</p>"
      ],
      [
        "The Veil dan Double Consciousness",
        "<p>Du Bois memperkenalkan gagasan \"the veil\" untuk menggambarkan pemisahan sosial dan rasial. Ia juga menjelaskan \"double consciousness\", yaitu perasaan melihat diri sendiri melalui mata masyarakat yang merendahkan.</p><p>Konsep ini membantu menjelaskan pengalaman identitas yang terpecah oleh prasangka struktural. Bagi pembaca, gagasan ini membuka pemahaman tentang bagaimana identitas dipengaruhi oleh sejarah dan kekuasaan sosial.</p><p>Meskipun lahir dalam konteks Amerika, konsep-konsep ini sering digunakan dalam studi identitas, kolonialitas, dan keadilan sosial di berbagai tempat.</p>"
      ],
      [
        "Pendidikan dan Kepemimpinan",
        "<p>Du Bois menekankan pentingnya pendidikan, kepemimpinan, dan hak sipil. Ia berdebat dengan pendekatan yang terlalu menekankan penyesuaian tanpa menuntut kesetaraan penuh. Baginya, pendidikan harus mengembangkan kemampuan intelektual, moral, dan kepemimpinan.</p><p>Diskusi ini relevan bagi pendidikan modern: apakah pendidikan hanya untuk pekerjaan, atau juga untuk kebebasan, kewarganegaraan, dan martabat?</p><p>Karya Du Bois mengingatkan bahwa pendidikan memiliki dimensi politik dan etis.</p>"
      ],
      [
        "Pertanyaan Refleksi",
        "<p>Bagaimana sejarah membentuk pengalaman identitas suatu kelompok? Apa yang dimaksud Du Bois dengan \"the problem of the color line\"?</p><p>Mengapa suara pribadi dan data sosial sama-sama penting dalam karya ini? Bagaimana Du Bois menggabungkan keduanya?</p><p>Pelajaran apa yang dapat diambil dari The Souls of Black Folk untuk memperkuat keadilan dan empati dalam masyarakat masa kini?</p>"
      ]
    ]
  },
  {
    "title": "The Chemical History of a Candle: Panduan Sains Klasik",
    "author": "Michael Faraday (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1861,
    "lang": "id",
    "cat": "Sains & Teknologi",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif berdasarkan kuliah domain publik The Chemical History of a Candle karya Michael Faraday (1861). Menjelaskan pembakaran, udara, air, dan metode ilmiah secara sederhana. Atribusi: Michael Faraday, Public Domain.",
    "source": "Project Gutenberg - The Chemical History of a Candle",
    "source_url": "https://www.gutenberg.org/ebooks/14474",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Faraday dan Lilin",
        "<p>Michael Faraday menyampaikan kuliah The Chemical History of a Candle pada 1861. Melalui benda sederhana seperti lilin, ia menjelaskan prinsip kimia dan fisika dengan cara yang mudah diamati. Karya ini berstatus domain publik dan menjadi contoh klasik komunikasi sains.</p><p>Faraday menunjukkan bahwa sains tidak selalu dimulai dari laboratorium rumit. Pengamatan yang cermat terhadap fenomena sehari-hari dapat membuka pemahaman besar tentang alam.</p><p>Panduan ini merangkum ide-ide utama untuk pembelajaran sains dasar.</p>"
      ],
      [
        "Pembakaran dan Udara",
        "<p>Saat lilin menyala, lilin padat meleleh, naik melalui sumbu, dan menjadi uap yang terbakar. Proses ini menunjukkan perubahan wujud dan reaksi kimia. Nyala lilin bergantung pada pasokan bahan bakar, panas, dan udara.</p><p>Faraday menjelaskan peran oksigen dalam pembakaran. Udara bukan zat tunggal, tetapi campuran gas. Oksigen mendukung pembakaran, sedangkan gas lain memiliki sifat berbeda.</p><p>Pelajaran ini membantu siswa memahami bahwa fenomena sederhana menyimpan konsep ilmiah penting: materi, energi, dan reaksi.</p>"
      ],
      [
        "Air, Karbon, dan Produk Pembakaran",
        "<p>Pembakaran lilin menghasilkan karbon dioksida dan uap air. Faraday mendemonstrasikan bahwa zat yang tampak \"hilang\" sebenarnya berubah menjadi zat lain. Ini adalah pelajaran awal tentang kekekalan massa dalam proses kimia.</p><p>Eksperimen sederhana dapat menunjukkan adanya air dari pembakaran dan perubahan pada kapur barus atau larutan kapur ketika terkena karbon dioksida. Dalam pembelajaran modern, eksperimen harus dilakukan dengan pengawasan dan keselamatan.</p><p>Topik ini menghubungkan kimia dasar dengan isu lingkungan, seperti emisi dan kualitas udara.</p>"
      ],
      [
        "Metode Ilmiah",
        "<p>Faraday mengajarkan cara bertanya, mengamati, menguji, dan menjelaskan. Ia tidak hanya memberi jawaban, tetapi menunjukkan proses menemukan jawaban.</p><p>Siswa dapat meniru pendekatan ini: amati objek sederhana, catat pertanyaan, buat prediksi, dan uji dengan aman. Metode ilmiah adalah keterampilan berpikir, bukan hanya prosedur laboratorium.</p><p>Diskusi: Mengapa benda sehari-hari efektif untuk belajar sains? Contoh apa lagi yang bisa digunakan selain lilin?</p>"
      ]
    ]
  },
  {
    "title": "The Fairy-Land of Science: An Educational Guide",
    "author": "Arabella B. Buckley (educational adaptation by Pustaka Namlah Team)",
    "year": 1879,
    "lang": "en",
    "cat": "Sains & Teknologi",
    "access": "public",
    "published": True,
    "desc": "An educational guide inspired by Arabella Buckley's public-domain book The Fairy-Land of Science (1879). Introduces science through wonder, nature, and observation. Attribution: Arabella B. Buckley, Public Domain.",
    "source": "Project Gutenberg - The Fairy-Land of Science",
    "source_url": "https://www.gutenberg.org/ebooks/24409",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Science as Wonder",
        "<p>Arabella Buckley's The Fairy-Land of Science, published in 1879, invites readers to see science not as dry facts but as a way of discovering wonder in the everyday world. The original work is in the public domain.</p><p>Buckley wrote for young readers, using vivid language to explain natural phenomena. Her approach reminds us that curiosity is the beginning of scientific learning.</p><p>This educational compilation highlights key themes and encourages observation-based learning.</p>"
      ],
      [
        "Sunbeams, Air, and Water",
        "<p>Buckley explains how sunbeams carry energy, how air moves and supports life, and how water travels through cycles of evaporation, clouds, rain, and rivers. These processes may seem ordinary, but they are part of a vast natural system.</p><p>Understanding these cycles helps learners connect physics, chemistry, biology, and geography. Science becomes a story of relationships rather than isolated facts.</p><p>Observation activities can include tracking weather, watching clouds, or noticing how heat and light affect everyday objects.</p>"
      ],
      [
        "Life and Interconnection",
        "<p>Another theme is the interconnection of living things. Plants, animals, soil, water, and atmosphere form systems where changes in one part affect others. Buckley's work encourages respect for nature through understanding.</p><p>This perspective supports environmental education. When learners see how ecosystems work, they can better understand why conservation matters.</p><p>The scientific mindset combines wonder with responsibility: to learn about the world is also to consider how we live within it.</p>"
      ],
      [
        "Learning Through Observation",
        "<p>Buckley's approach is useful for teachers and parents. Instead of presenting science as memorization, start with questions: Why is the sky blue? Where does rain come from? How do plants grow?</p><p>Students can keep a nature journal, draw observations, and compare ideas over time. The goal is to build habits of attention and reasoning.</p><p>Discussion: What everyday phenomenon makes you curious? How could you investigate it scientifically?</p>"
      ]
    ]
  },
  {
    "title": "Faraday as a Discoverer: Study Guide",
    "author": "John Tyndall (educational adaptation by Pustaka Namlah Team)",
    "year": 1868,
    "lang": "en",
    "cat": "Sains & Teknologi",
    "access": "public",
    "published": True,
    "desc": "A study guide based on John Tyndall's public-domain biography Faraday as a Discoverer (1868). Focuses on scientific character, experiments, and discovery. Attribution: John Tyndall, Public Domain.",
    "source": "Project Gutenberg - Faraday as a Discoverer",
    "source_url": "https://www.gutenberg.org/ebooks/1225",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Michael Faraday's Legacy",
        "<p>John Tyndall's Faraday as a Discoverer (1868) is a public-domain account of Michael Faraday's scientific life. Faraday made foundational contributions to electromagnetism and electrochemistry, and his work shaped modern technology.</p><p>Tyndall presents Faraday not only as a genius but as a disciplined experimenter. This makes the book valuable for learning about scientific practice and character.</p><p>This guide summarizes key lessons for students of science and history.</p>"
      ],
      [
        "Experiment and Persistence",
        "<p>Faraday's discoveries did not come from sudden inspiration alone. They emerged from repeated experiments, careful observation, and willingness to revise ideas. Tyndall emphasizes the patience required for scientific work.</p><p>Faraday often tested hypotheses against evidence, even when results were unexpected. This discipline is central to the scientific method. Failure and uncertainty were part of the path to discovery.</p><p>Students can learn that persistence and careful record-keeping are as important as creativity in science.</p>"
      ],
      [
        "Science and Communication",
        "<p>Faraday was also a remarkable communicator. His lectures made complex ideas accessible to broad audiences. He believed that science should be shared clearly and honestly.</p><p>Tyndall's biography shows that scientific impact includes both discovery and explanation. A discovery becomes more powerful when others can understand, test, and use it.</p><p>This lesson is relevant today in science education, journalism, and public policy.</p>"
      ],
      [
        "Lessons for Learners",
        "<p>Faraday's story encourages curiosity, humility, and hard work. He came from modest beginnings and built his scientific career through learning and dedication.</p><p>Discussion questions: What habits made Faraday effective? How can students practice those habits in school projects or experiments?</p><p>The biography reminds us that science is a human endeavor shaped by character, community, and careful thinking.</p>"
      ]
    ]
  },
  {
    "title": "Side-Lights on Astronomy: Panduan Memahami Langit",
    "author": "Simon Newcomb (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1906,
    "lang": "id",
    "cat": "Sains & Teknologi",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif berdasarkan karya domain publik Side-Lights on Astronomy karya Simon Newcomb (1906). Membahas astronomi, metode ilmiah, dan tempat manusia di alam semesta. Atribusi: Simon Newcomb, Public Domain.",
    "source": "Project Gutenberg - Side-Lights on Astronomy",
    "source_url": "https://www.gutenberg.org/ebooks/4065",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Astronomi untuk Publik",
        "<p>Side-Lights on Astronomy adalah kumpulan tulisan Simon Newcomb yang diterbitkan pada 1906. Karya ini berstatus domain publik dan ditulis untuk menjelaskan topik astronomi kepada pembaca umum.</p><p>Newcomb membahas bukan hanya fakta astronomi, tetapi juga cara berpikir ilmiah. Ia menunjukkan bagaimana pengetahuan tentang alam semesta dibangun melalui observasi, perhitungan, dan keraguan yang sehat.</p><p>Panduan ini menyederhanakan gagasan utama untuk pelajar.</p>"
      ],
      [
        "Skala Alam Semesta",
        "<p>Astronomi mengajak manusia memahami skala yang jauh melampaui pengalaman sehari-hari. Jarak antarbintang, ukuran galaksi, dan waktu kosmik membuat kita menyadari betapa luasnya alam semesta.</p><p>Newcomb membantu pembaca membayangkan skala ini dengan penjelasan yang bertahap. Memahami skala adalah keterampilan penting dalam sains: angka besar harus diberi makna.</p><p>Topik ini dapat memotivasi siswa untuk belajar matematika, fisika, dan observasi langit.</p>"
      ],
      [
        "Ilmu, Ketidakpastian, dan Kemajuan",
        "<p>Newcomb menekankan bahwa sains berkembang. Apa yang diketahui pada satu masa dapat diperbaiki oleh pengamatan dan teori baru. Sikap ilmiah bukan kepastian mutlak, tetapi keterbukaan terhadap bukti.</p><p>Dalam astronomi, kemajuan alat observasi sering mengubah pemahaman. Dari teleskop optik hingga teknologi modern, setiap lompatan membuka pertanyaan baru.</p><p>Pelajaran ini penting bagi literasi sains: memahami bahwa perubahan teori adalah tanda kemajuan, bukan kelemahan.</p>"
      ],
      [
        "Mengamati Langit",
        "<p>Siswa dapat memulai dengan pengamatan sederhana: fase Bulan, posisi bintang, atau perubahan waktu terbit Matahari. Catatan pengamatan membantu membangun kebiasaan ilmiah.</p><p>Diskusi: Apa yang membuat astronomi menarik bagi manusia sejak zaman kuno? Bagaimana teknologi mengubah cara kita melihat langit?</p><p>Astronomi menggabungkan rasa kagum dan ketelitian, dua sikap yang penting dalam belajar sains.</p>"
      ]
    ]
  },
  {
    "title": "The Fairyland of Geometry: Educational Essays in Mathematics",
    "author": "Pustaka Namlah Team (original educational compilation)",
    "year": 2026,
    "lang": "en",
    "cat": "Sains & Teknologi",
    "access": "public",
    "published": True,
    "desc": "An original educational open-content book introducing geometry through history, patterns, and problem-solving. Designed for general readers and students. Not a substitute for formal coursework.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Why Geometry Matters",
        "<p>Geometry is the study of shapes, space, and relationships. It appears in architecture, art, navigation, engineering, and nature. Learning geometry helps students develop spatial reasoning and logical thinking.</p><p>From ancient land measurement to modern computer graphics, geometry has evolved with human needs. Its ideas are both practical and beautiful.</p><p>This book introduces geometry as a way of seeing patterns and solving problems.</p>"
      ],
      [
        "Shapes and Properties",
        "<p>Basic shapes such as triangles, circles, and polygons have properties that can be described and tested. For example, the angles of a triangle add up to 180 degrees in Euclidean geometry. Understanding properties allows us to reason beyond appearances.</p><p>Geometry teaches precision in language. Terms like parallel, perpendicular, congruent, and similar help describe relationships clearly. Clear definitions are the foundation of mathematical reasoning.</p><p>Students can practice by identifying shapes in buildings, maps, and natural objects.</p>"
      ],
      [
        "Geometry in the Real World",
        "<p>Architects use geometry to design stable structures. Artists use proportion and perspective to create depth. Engineers use geometric models to plan machines and systems. Even smartphone screens rely on geometric algorithms.</p><p>In nature, geometry appears in honeycombs, crystals, leaves, and planetary orbits. These patterns show that mathematical ideas can describe real phenomena.</p><p>Seeing geometry in daily life makes learning more meaningful and less abstract.</p>"
      ],
      [
        "Problem Solving with Geometry",
        "<p>Geometric problem solving involves drawing, testing, and reasoning. A good diagram can reveal relationships that are hard to see in text alone. Students should learn to check assumptions and justify steps.</p><p>Mistakes are part of learning. When a solution fails, it can reveal a hidden assumption or a misread diagram. Reflection strengthens understanding.</p><p>Activity: measure a room, sketch its layout, and calculate area. Then consider how changing dimensions affects the space.</p>"
      ]
    ]
  },
  {
    "title": "The Interior Castle: A Spiritual Study Guide",
    "author": "Teresa of Ávila (educational adaptation by Pustaka Namlah Team)",
    "year": 1577,
    "lang": "en",
    "cat": "Agama & Spiritualitas",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Teresa of Ávila's public-domain spiritual classic The Interior Castle (1577). Presents themes of prayer, self-knowledge, and spiritual growth. Attribution: Teresa of Ávila, Public Domain.",
    "source": "Project Gutenberg - The Interior Castle",
    "source_url": "https://www.gutenberg.org/ebooks/17269",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Background",
        "<p>The Interior Castle was written by Teresa of Ávila in 1577. It is a Christian mystical work in the public domain, describing the soul's journey toward deeper prayer and closeness to God. Teresa uses the image of a castle with many mansions to explain spiritual growth.</p><p>The work reflects Teresa's experience as a Carmelite reformer, teacher, and spiritual writer. Her language is practical despite its mystical subject, often combining humility, humor, and insight.</p><p>This guide is an educational introduction for readers interested in spiritual literature and history.</p>"
      ],
      [
        "The Castle and the Soul",
        "<p>Teresa imagines the soul as a crystal castle with seven mansions. The journey inward represents movement toward deeper self-knowledge and awareness of God. The outer mansions involve distraction and struggle, while the inner mansions involve greater clarity and love.</p><p>The metaphor helps readers understand spiritual life as a process rather than a single event. Growth requires patience, honesty, and practice.</p><p>Even readers outside the Christian tradition can appreciate the psychological depth of Teresa's reflection on attention, humility, and inner life.</p>"
      ],
      [
        "Prayer and Self-Knowledge",
        "<p>For Teresa, prayer and self-knowledge are connected. To pray honestly is to become more aware of one's limitations, desires, and motives. She emphasizes humility, not as self-hatred, but as truthful understanding of oneself.</p><p>She also warns against spiritual pride. Progress is not measured by extraordinary experiences but by love, virtue, and service. This practical emphasis keeps the mystical path grounded.</p><p>The work invites readers to examine their inner lives with sincerity and compassion.</p>"
      ],
      [
        "Lessons for Modern Readers",
        "<p>Modern readers may find in Teresa a voice for reflection amid distraction. Her emphasis on inner attention resonates with contemporary conversations about mindfulness, though her framework is explicitly theological.</p><p>Discussion questions: What does self-knowledge mean in your tradition or experience? How can spiritual practices support ethical living?</p><p>The Interior Castle remains a significant work in the history of spirituality, literature, and psychology of religion.</p>"
      ]
    ]
  },
  {
    "title": "The Practice of the Presence of God: Panduan Refleksi",
    "author": "Brother Lawrence (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1692,
    "lang": "id",
    "cat": "Agama & Spiritualitas",
    "access": "public",
    "published": True,
    "desc": "Panduan refleksi edukatif atas karya domain publik The Practice of the Presence of God karya Brother Lawrence (1692). Membahas kesadaran spiritual dalam pekerjaan sehari-hari. Atribusi: Brother Lawrence, Public Domain.",
    "source": "Project Gutenberg - The Practice of the Presence of God",
    "source_url": "https://www.gutenberg.org/ebooks/13871",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Siapa Brother Lawrence?",
        "<p>The Practice of the Presence of God adalah kumpulan percakapan dan surat dari Brother Lawrence, seorang biarawan Karmelit pada abad ke-17. Karya ini berstatus domain publik dan dikenal karena kesederhanaannya.</p><p>Brother Lawrence bekerja di dapur biara, tetapi ia memandang pekerjaan biasa sebagai tempat spiritualitas. Pesannya menekankan bahwa kesadaran akan Tuhan tidak terbatas pada ritual formal.</p><p>Panduan ini menyajikan nilai-nilai reflektif dari karya tersebut untuk pembaca modern.</p>"
      ],
      [
        "Kesadaran dalam Keseharian",
        "<p>Inti ajaran Brother Lawrence adalah menghadirkan kesadaran spiritual dalam setiap tindakan, sekecil apa pun. Memasak, membersihkan, atau bekerja dapat menjadi praktik kehadiran dan syukur.</p><p>Pendekatan ini mengubah cara memandang rutinitas. Tugas yang tampak biasa tidak lagi dianggap rendah, melainkan kesempatan untuk melatih perhatian dan ketulusan.</p><p>Bagi pembaca masa kini, gagasan ini relevan dalam dunia yang penuh gangguan dan multitasking.</p>"
      ],
      [
        "Kesederhanaan dan Ketekunan",
        "<p>Brother Lawrence tidak menggambarkan kehidupan spiritual sebagai jalan mudah. Ia mengakui adanya gangguan, kegagalan, dan kelupaan. Namun, ia menganjurkan kembali dengan tenang setiap kali pikiran menyimpang.</p><p>Kesederhanaan adalah kunci. Alih-alih mencari pengalaman luar biasa, ia menekankan ketekunan dalam hal kecil. Sikap ini dapat diterapkan dalam pembentukan kebiasaan apa pun.</p><p>Nilai ketekunan ini juga relevan dalam belajar, bekerja, dan membangun hubungan.</p>"
      ],
      [
        "Refleksi untuk Pembaca",
        "<p>Apa makna \"hadir sepenuhnya\" dalam aktivitas harian Anda? Bagaimana Anda dapat mengubah rutinitas menjadi praktik kesadaran?</p><p>Karya ini mengajak pembaca menghargai momen sekarang. Dalam tradisi spiritual mana pun, perhatian yang tulus sering dianggap sebagai dasar kebijaksanaan.</p><p>Panduan ini bersifat edukatif dan menghormati konteks Kristen dari karya asli, sambil membuka ruang refleksi lintas pembaca.</p>"
      ]
    ]
  },
  {
    "title": "The Prophet: A Study Guide to Gibran's Wisdom",
    "author": "Kahlil Gibran (educational adaptation by Pustaka Namlah Team)",
    "year": 1923,
    "lang": "en",
    "cat": "Agama & Spiritualitas",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Kahlil Gibran's The Prophet (1923), a public-domain work in the United States. Explores themes of love, work, freedom, and community. Attribution: Kahlil Gibran, Public Domain.",
    "source": "Project Gutenberg - The Prophet",
    "source_url": "https://www.gutenberg.org/ebooks/58585",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Gibran and The Prophet",
        "<p>Kahlil Gibran published The Prophet in 1923. The book consists of poetic essays spoken by Almustafa, a prophet preparing to leave the city of Orphalese. In the United States, the work is in the public domain.</p><p>Gibran's writing blends spiritual reflection, poetry, and philosophical insight. Its accessible language and universal themes have made it widely read across cultures.</p><p>This guide offers an educational framework for reading and discussing the text.</p>"
      ],
      [
        "Love, Work, and Giving",
        "<p>In chapters on love, work, and giving, Gibran presents everyday life as spiritually meaningful. Love involves both joy and vulnerability. Work is described as love made visible, suggesting dignity in labor.</p><p>Giving, in Gibran's view, is most meaningful when it flows from abundance of spirit rather than obligation or pride. These themes invite readers to reflect on intention behind actions.</p><p>The poetic style allows multiple interpretations, making the text suitable for discussion-based learning.</p>"
      ],
      [
        "Freedom, Sorrow, and Joy",
        "<p>Gibran treats freedom not merely as external condition but as inner clarity. He also connects sorrow and joy, suggesting that deeper joy often creates space for deeper sorrow, and vice versa.</p><p>This perspective encourages emotional maturity. Instead of avoiding difficult feelings, readers are invited to understand them as part of human experience.</p><p>Such themes make The Prophet useful in literature, ethics, and personal development classes.</p>"
      ],
      [
        "Reading Poetically and Critically",
        "<p>Because Gibran writes poetically, readers should pay attention to metaphor, rhythm, and imagery. At the same time, critical reading asks how the text's ideas apply in real contexts.</p><p>Discussion questions: Which chapter speaks most to your current life? Do you agree with Gibran's view of work or freedom? Why?</p><p>The guide encourages appreciation while respecting the text's literary and cultural richness.</p>"
      ]
    ]
  },
  {
    "title": "Dark Night of the Soul: Panduan Studi Spiritual",
    "author": "St. John of the Cross (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1578,
    "lang": "id",
    "cat": "Agama & Spiritualitas",
    "access": "public",
    "published": True,
    "desc": "Panduan studi edukatif atas karya domain publik Dark Night of the Soul karya St. John of the Cross. Membahas perjalanan spiritual, kesabaran, dan transformasi batin. Atribusi: St. John of the Cross, Public Domain.",
    "source": "Project Gutenberg - Dark Night of the Soul",
    "source_url": "https://www.gutenberg.org/ebooks/21001",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Latar Karya",
        "<p>Dark Night of the Soul adalah karya spiritual klasik oleh St. John of the Cross, seorang mistikus Spanyol abad ke-16. Karya ini berstatus domain publik dan sering dibaca dalam studi spiritualitas Kristen dan sastra religius.</p><p>Judulnya sering dipahami secara keliru sebagai depresi biasa. Dalam konteks asli, \"malam gelap\" merujuk pada proses spiritual yang sulit tetapi transformatif, di mana jiwa dilepaskan dari keterikatan tertentu.</p><p>Panduan ini bertujuan menjelaskan gagasan utama secara hati-hati dan edukatif.</p>"
      ],
      [
        "Malam Indra dan Malam Jiwa",
        "<p>St. John of the Cross membedakan tahap-tahap pemurnian batin. Malam indra berkaitan dengan pelepasan keterikatan pada kenyamanan dan dorongan lahiriah. Malam jiwa lebih dalam, menyentuh cara seseorang memahami diri dan Tuhan.</p><p>Proses ini digambarkan bukan sebagai hukuman, melainkan sebagai perjalanan menuju kebebasan batin. Kesabaran dan kerendahan hati menjadi penting.</p><p>Pembaca perlu memahami konteks teologis karya ini agar tidak menyederhanakan maknanya.</p>"
      ],
      [
        "Kesabaran dan Harapan",
        "<p>Salah satu pesan penting adalah bahwa masa sulit tidak selalu berarti kegagalan spiritual. Dalam tradisi yang digambarkan St. John, masa kering dan bingung dapat menjadi bagian dari pertumbuhan.</p><p>Namun, penting untuk membedakan refleksi spiritual dari masalah kesehatan mental. Panduan ini bersifat edukatif dan tidak menggantikan dukungan profesional ketika seseorang mengalami penderitaan psikologis.</p><p>Karya ini mengundang pembaca untuk melihat kesulitan dengan kedalaman, tanpa mengabaikan kebutuhan perawatan dan dukungan.</p>"
      ],
      [
        "Nilai untuk Pembaca Masa Kini",
        "<p>Pembaca modern dapat mengambil nilai tentang ketekunan, kerendahan hati, dan transformasi. Banyak tradisi mengakui bahwa pertumbuhan sering melewati ketidaknyamanan.</p><p>Diskusi: Bagaimana kita membedakan tantangan yang membangun dan penderitaan yang perlu ditangani secara profesional? Bagaimana komunitas dapat mendukung seseorang dalam masa sulit?</p><p>Karya ini tetap penting sebagai warisan sastra spiritual dan sumber refleksi lintas zaman.</p>"
      ]
    ]
  },
  {
    "title": "الأخلاق في الحياة اليومية: دليل تربوي مفتوح",
    "author": "فريق مكتبة ناملة التربوي",
    "year": 2026,
    "lang": "ar",
    "cat": "Agama & Spiritualitas",
    "access": "public",
    "published": True,
    "desc": "دليل تربوي مفتوح باللغة العربية حول الأخلاق والقيم في الحياة اليومية، مع تركيز على الصدق والأمانة والرحمة والمسؤولية. هذا العمل تجميع تعليمي أصلي. Attribution: Original educational compilation by Pustaka Namlah Team.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "مقدمة في الأخلاق",
        "<p>الأخلاق هي المبادئ التي توجه سلوك الإنسان في علاقته بنفسه وبالآخرين. وهي ليست مجرد قواعد نظرية، بل ممارسة يومية تظهر في القول والعمل والنية.</p><p>يهدف هذا الدليل إلى تقديم مادة تربوية مبسطة تساعد القارئ على التفكير في القيم الأساسية التي تبني الفرد والمجتمع. المحتوى تعليمي عام ويحترم تنوع القراء وخلفياتهم.</p><p>التركيز هنا على قيم مشتركة مثل الصدق، الأمانة، الرحمة، العدل، والمسؤولية.</p>"
      ],
      [
        "الصدق والأمانة",
        "<p>الصدق أساس الثقة بين الناس. عندما يصدق الإنسان في كلامه، تبنى العلاقات على وضوح واحترام. أما الكذب فيؤدي إلى الشك وانهيار الثقة، حتى في الأمور الصغيرة.</p><p>الأمانة تتجاوز حفظ المال أو الممتلكات، فهي تشمل أداء العمل بإتقان، وحفظ الأسرار، والوفاء بالوعود. الإنسان الأمين يترك أثراً طيباً في بيته ومدرسته وعمله.</p><p>يمكن تدريب النفس على الصدق والأمانة بالمحاسبة الذاتية، والاعتراف بالخطأ، والحرص على ألا يضر القول أو الفعل بالآخرين.</p>"
      ],
      [
        "الرحمة والمسؤولية",
        "<p>الرحمة تعني فهم مشاعر الآخرين والسعي إلى التخفيف من معاناتهم. وهي قيمة تجعل المجتمع أكثر تماسكاً وإنسانية. الرحمة لا تعني الضعف، بل قوة في ضبط النفس وحسن التعامل.</p><p>المسؤولية هي أن يدرك الإنسان نتائج أفعاله. فالطالب مسؤول عن تعلمه، والعامل عن إتقانه، والقائد عن عدله، وكل فرد مسؤول عن كلمته وسلوكه.</p><p>عندما تجتمع الرحمة مع المسؤولية، يصبح الإنسان قادراً على العطاء دون إهمال الواجب، وعلى الحزم دون قسوة.</p>"
      ],
      [
        "تطبيق عملي",
        "<p>يمكن تطبيق الأخلاق في الحياة اليومية من خلال خطوات بسيطة: التفكير قبل الكلام، احترام حقوق الآخرين، مساعدة المحتاج، والالتزام بالوقت والعمل.</p><p>في الأسرة والمدرسة والمجتمع، يكون القدوة العملية أهم من النصائح. يرى الأطفال والشباب القيم في السلوك اليومي أكثر مما يرونها في الشعارات.</p><p>سؤال للتأمل: ما القيمة الأخلاقية التي تحتاج إلى تقوية في حياتك هذا الأسبوع؟ وكيف يمكن تحويلها إلى عمل concreto يومي؟</p>"
      ]
    ]
  },
  {
    "title": "Some Thoughts Concerning Education: Panduan Pendidikan Klasik",
    "author": "John Locke (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1693,
    "lang": "id",
    "cat": "Pendidikan",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif atas karya domain publik Some Thoughts Concerning Education karya John Locke (1693). Membahas kebiasaan, karakter, dan pembelajaran anak. Atribusi: John Locke, Public Domain.",
    "source": "Project Gutenberg - Some Thoughts Concerning Education",
    "source_url": "https://www.gutenberg.org/ebooks/4240",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Locke dan Pendidikan",
        "<p>John Locke menerbitkan Some Thoughts Concerning Education pada 1693. Karya domain publik ini memengaruhi pemikiran pendidikan Barat, terutama tentang pembentukan karakter dan kebiasaan.</p><p>Locke menekankan bahwa pendidikan bukan hanya soal pengetahuan akademik, tetapi juga pembentukan akhlak, kebiasaan sehat, dan kemampuan berpikir. Ia melihat anak sebagai individu yang berkembang melalui pengalaman.</p><p>Panduan ini merangkum gagasan utama dengan bahasa yang relevan untuk pendidik dan orang tua.</p>"
      ],
      [
        "Kebiasaan dan Karakter",
        "<p>Locke percaya bahwa kebiasaan yang dibentuk sejak dini sangat memengaruhi karakter. Anak belajar melalui pengulangan, contoh, dan lingkungan. Oleh karena itu, pendidikan harus memperhatikan praktik sehari-hari, bukan hanya nasihat.</p><p>Disiplin, bagi Locke, bukan sekadar hukuman. Ia menekankan pembinaan kebiasaan baik, penghargaan yang tepat, dan pemahaman alasan di balik aturan. Tujuannya adalah membentuk pengendalian diri.</p><p>Gagasan ini relevan dalam pendidikan modern: kebiasaan belajar, kejujuran, dan tanggung jawab dibangun melalui proses konsisten.</p>"
      ],
      [
        "Belajar dengan Minat",
        "<p>Locke mengingatkan agar pembelajaran tidak dibuat membosankan atau menakutkan. Anak belajar lebih baik ketika materi sesuai tahap perkembangan dan disampaikan dengan cara yang menarik.</p><p>Ia juga menekankan pentingnya bermain, aktivitas fisik, dan pengalaman langsung. Pendidikan yang baik memperhatikan tubuh, pikiran, dan karakter.</p><p>Pendidik dapat mengambil pelajaran ini dengan merancang pembelajaran yang bermakna, bukan hanya menuntut hafalan.</p>"
      ],
      [
        "Relevansi Masa Kini",
        "<p>Meskipun ditulis pada abad ke-17, banyak gagasan Locke masih relevan: pentingnya contoh, kebiasaan, dan perhatian terhadap perkembangan anak.</p><p>Namun, pembaca juga perlu membaca secara kritis karena konteks sosial Locke berbeda dari masa kini. Nilai yang dapat diambil adalah semangat mendidik secara manusiawi dan rasional.</p><p>Diskusi: Kebiasaan apa yang paling penting dibentuk pada anak? Bagaimana sekolah dan keluarga dapat bekerja sama?</p>"
      ]
    ]
  },
  {
    "title": "Emile, or On Education: Study Guide",
    "author": "Jean-Jacques Rousseau (educational adaptation by Pustaka Namlah Team)",
    "year": 1762,
    "lang": "en",
    "cat": "Pendidikan",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Rousseau's Emile, or On Education (1762), public domain. Discusses child development, natural learning, and civic education. Attribution: Jean-Jacques Rousseau, Public Domain.",
    "source": "Project Gutenberg - Emile",
    "source_url": "https://www.gutenberg.org/ebooks/5427",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Rousseau's Educational Vision",
        "<p>Emile, or On Education was published by Jean-Jacques Rousseau in 1762. The public-domain work influenced modern educational thought by emphasizing child development and learning through experience.</p><p>Rousseau argued that education should respect the natural stages of childhood. Rather than forcing adult ideas too early, educators should guide children through experiences suited to their growth.</p><p>This guide presents key ideas for historical and educational discussion.</p>"
      ],
      [
        "Learning from Experience",
        "<p>Rousseau valued learning through direct experience over rote instruction. He believed children learn best when they encounter real problems and discover consequences. This approach anticipates later ideas in experiential and child-centered education.</p><p>The role of the tutor in Emile is to guide the environment, not to dominate the child with constant lectures. Learning becomes a process of discovery.</p><p>Modern educators can relate this to project-based learning, inquiry, and active classroom methods.</p>"
      ],
      [
        "Development and Society",
        "<p>Rousseau distinguishes stages of development, suggesting that different ages require different kinds of learning. He also explores the tension between individual freedom and social life.</p><p>His work raises questions about how education prepares citizens. Should education protect childhood, or prepare children early for social demands? Rousseau invites a careful balance.</p><p>Readers should also approach Emile critically, recognizing historical limitations and debates around its assumptions.</p>"
      ],
      [
        "Critical Reflection",
        "<p>What can modern education learn from Rousseau? Possibilities include respect for developmental stages, active learning, and attention to the learner's experience.</p><p>At the same time, educators must consider equity, social context, and diverse needs. No single historical model fits every classroom.</p><p>Discussion: How can schools balance child-centered learning with shared curriculum goals?</p>"
      ]
    ]
  },
  {
    "title": "The School and Society: Panduan Pemikiran John Dewey",
    "author": "John Dewey (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1899,
    "lang": "id",
    "cat": "Pendidikan",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif atas karya domain publik The School and Society karya John Dewey (1899). Membahas sekolah sebagai lembaga sosial dan pembelajaran berbasis pengalaman. Atribusi: John Dewey, Public Domain.",
    "source": "Project Gutenberg - The School and Society",
    "source_url": "https://www.gutenberg.org/ebooks/53910",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Sekolah dan Masyarakat",
        "<p>The School and Society adalah karya John Dewey yang diterbitkan pada 1899. Buku domain publik ini membahas hubungan antara sekolah dan perubahan sosial pada era industrialisasi.</p><p>Dewey berpendapat bahwa sekolah tidak boleh terpisah dari kehidupan nyata. Sekolah adalah lembaga sosial yang membantu anak memahami dunia, bekerja sama, dan berkembang sebagai warga.</p><p>Panduan ini menyoroti gagasan utama Dewey untuk konteks pendidikan masa kini.</p>"
      ],
      [
        "Belajar melalui Pengalaman",
        "<p>Dewey menekankan pembelajaran aktif. Anak belajar lebih efektif ketika terlibat dalam kegiatan yang bermakna, bukan hanya mendengarkan secara pasif. Pengalaman, refleksi, dan tindakan saling berkaitan.</p><p>Pendekatan ini memengaruhi pendidikan progresif, pembelajaran proyek, dan metode belajar berbasis masalah. Tujuannya adalah menghubungkan pengetahuan dengan kehidupan.</p><p>Bagi guru, tantangannya adalah merancang pengalaman belajar yang terstruktur tetapi tetap membuka ruang eksplorasi.</p>"
      ],
      [
        "Sekolah sebagai Komunitas",
        "<p>Dewey melihat ruang kelas sebagai komunitas kecil. Di dalamnya, siswa belajar kerja sama, komunikasi, dan tanggung jawab. Keterampilan sosial ini penting bagi kehidupan demokratis.</p><p>Sekolah juga mencerminkan nilai masyarakat. Jika masyarakat menginginkan warga yang kritis dan partisipatif, maka praktik sekolah harus mendukung dialog, eksperimen, dan pemecahan masalah.</p><p>Gagasan ini memperluas peran sekolah dari tempat transmisi informasi menjadi ruang pembentukan warga.</p>"
      ],
      [
        "Implikasi Praktis",
        "<p>Guru dapat menerapkan gagasan Dewey dengan mengaitkan pelajaran dengan masalah nyata, mendorong kerja kelompok, dan memberi ruang refleksi. Siswa tidak hanya belajar \"apa\", tetapi juga \"mengapa\" dan \"bagaimana\".</p><p>Diskusi: Bagaimana sekolah dapat tetap relevan dengan perubahan sosial? Apa contoh pembelajaran berbasis pengalaman di lingkungan Anda?</p><p>Pemikiran Dewey mengingatkan bahwa pendidikan adalah proses sosial yang terus berkembang.</p>"
      ]
    ]
  },
  {
    "title": "Levana: Panduan Filsafat Pendidikan",
    "author": "Jean Paul (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1807,
    "lang": "id",
    "cat": "Pendidikan",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif atas karya domain publik Levana, or the Doctrine of Education karya Jean Paul (1807). Membahas perkembangan anak, imajinasi, dan pendidikan karakter. Atribusi: Jean Paul, Public Domain.",
    "source": "Project Gutenberg - Levana",
    "source_url": "https://www.gutenberg.org/ebooks/39979",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Jean Paul dan Levana",
        "<p>Levana, or the Doctrine of Education ditulis oleh Jean Paul dan diterbitkan pada 1807. Karya domain publik ini memadukan refleksi filosofis, psikologis, dan sastra tentang pendidikan anak.</p><p>Jean Paul menekankan pentingnya menghormati dunia batin anak. Pendidikan bukan sekadar mencetak anak sesuai kehendak orang dewasa, tetapi menumbuhkan potensi unik setiap individu.</p><p>Panduan ini menyajikan ide-ide utama Levana dalam bentuk yang mudah dipelajari.</p>"
      ],
      [
        "Imajinasi dan Masa Kanak-Kanak",
        "<p>Jean Paul memandang imajinasi sebagai kekuatan penting dalam perkembangan anak. Bermain, bercerita, dan bermimpi bukan hamburan waktu, melainkan bagian dari pertumbuhan mental dan emosional.</p><p>Pendidikan yang terlalu kaku dapat mematikan rasa ingin tahu. Sebaliknya, pendidikan yang baik memberi ruang bagi eksplorasi sambil tetap memberikan bimbingan.</p><p>Guru dan orang tua dapat mendukung imajinasi dengan menyediakan buku, percakapan, dan kesempatan bermain kreatif.</p>"
      ],
      [
        "Pendidikan Karakter",
        "<p>Levana juga menekankan pembentukan karakter. Nilai seperti ketulusan, keberanian, dan kasih sayang tidak diajarkan hanya melalui ceramah, tetapi melalui hubungan dan teladan.</p><p>Jean Paul mengingatkan bahwa orang dewasa harus memperhatikan cara mereka memperlakukan anak. Sikap hormat menumbuhkan rasa hormat; kekerasan menumbuhkan ketakutan.</p><p>Pendidikan karakter efektif ketika ada konsistensi antara nilai yang diajarkan dan perilaku yang ditunjukkan.</p>"
      ],
      [
        "Pelajaran untuk Hari Ini",
        "<p>Pemikiran Jean Paul relevan dalam diskusi tentang keseimbangan antara prestasi akademik dan perkembangan emosional. Anak membutuhkan ruang untuk menjadi manusia, bukan hanya pelajar.</p><p>Diskusi: Bagaimana sekolah dapat menjaga imajinasi sambil mengajarkan disiplin? Apa peran orang dewasa dalam melindungi masa kanak-kanak?</p><p>Levana mengajak kita melihat pendidikan sebagai seni mendampingi pertumbuhan.</p>"
      ]
    ]
  },
  {
    "title": "Letters on Learning: A Seneca Study Guide",
    "author": "Seneca (educational adaptation by Pustaka Namlah Team)",
    "year": 65,
    "lang": "en",
    "cat": "Pendidikan",
    "access": "public",
    "published": True,
    "desc": "An educational study guide drawing on public-domain ideas from Seneca's Moral Letters, focusing on learning, time, reading, and self-improvement. Attribution: Seneca, Public Domain.",
    "source": "Project Gutenberg - Moral Letters to Lucilius",
    "source_url": "https://www.gutenberg.org/ebooks/2680",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Seneca as Teacher",
        "<p>Seneca's Moral Letters to Lucilius are public-domain writings from the first century CE. Although philosophical, many letters offer practical advice about learning, reading, and using time wisely.</p><p>Seneca writes as a mentor, not merely a lecturer. His tone is direct, reflective, and focused on practice. This makes his letters useful for educational reflection.</p><p>This guide selects learning-related themes and presents them for modern students.</p>"
      ],
      [
        "Reading Well",
        "<p>Seneca advises readers to focus on quality rather than quantity. Reading too many books in a scattered way can weaken understanding. He recommends spending time with worthy ideas and making them part of one's life.</p><p>This advice is relevant in an age of information overload. Deep reading, note-taking, and reflection often produce more learning than rapid consumption.</p><p>Students can practice by choosing one text, summarizing it, questioning it, and applying one idea.</p>"
      ],
      [
        "Time and Self-Discipline",
        "<p>Seneca frequently reminds readers that time is valuable. Wasted time cannot be recovered. For learners, this means building habits of attention and avoiding constant distraction.</p><p>Self-discipline is not about harshness; it is about aligning daily actions with goals. A short, focused study session can be more effective than long hours without concentration.</p><p>Seneca's advice encourages intentional living: choose what deserves your attention.</p>"
      ],
      [
        "Learning for Life",
        "<p>For Seneca, learning is not only for exams or status. It is for shaping character and judgment. Knowledge should lead to better choices and calmer responses to difficulty.</p><p>Discussion: What does it mean to \"own\" an idea rather than just remember it? How can students turn reading into action?</p><p>Seneca's letters remind us that education is lifelong and deeply personal.</p>"
      ]
    ]
  },
  {
    "title": "Dream Psychology: Panduan Studi Psikoanalisis Klasik",
    "author": "Sigmund Freud (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1920,
    "lang": "id",
    "cat": "Psikologi",
    "access": "public",
    "published": True,
    "desc": "Panduan studi edukatif atas karya domain publik Dream Psychology karya Sigmund Freud. Membahas mimpi, simbol, dan batas penafsiran secara kritis. Atribusi: Sigmund Freud, Public Domain.",
    "source": "Project Gutenberg - Dream Psychology",
    "source_url": "https://www.gutenberg.org/ebooks/15489",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Latar Karya",
        "<p>Dream Psychology adalah karya Sigmund Freud yang memperkenalkan gagasan psikoanalisis tentang mimpi kepada pembaca umum. Versi yang tersedia di Project Gutenberg berstatus domain publik. Karya ini penting dalam sejarah psikologi, meskipun banyak gagasannya telah diperdebatkan atau direvisi.</p><p>Freud memandang mimpi sebagai jalan untuk memahami proses pikiran. Ia membedakan isi mimpi yang tampak dan makna laten yang ia yakini tersembunyi di baliknya.</p><p>Panduan ini membantu pembaca memahami karya ini secara historis dan kritis.</p>"
      ],
      [
        "Gagasan Utama",
        "<p>Freud mengusulkan bahwa mimpi berkaitan dengan keinginan, konflik, dan pengalaman psikis. Ia mengembangkan metode penafsiran mimpi melalui asosiasi dan analisis simbol.</p><p>Konsep-konsep seperti represi, isi manifes, dan isi laten menjadi bagian penting dari teori Freud. Dalam sejarah psikologi, gagasan ini membuka diskusi baru tentang pikiran bawah sadar.</p><p>Namun, pembaca perlu mengetahui bahwa psikologi modern tidak menerima semua klaim Freud sebagai bukti ilmiah yang kuat. Banyak ide diuji ulang, dikritik, atau diganti.</p>"
      ],
      [
        "Membaca Secara Kritis",
        "<p>Mempelajari Freud berguna untuk memahami perkembangan sejarah psikologi. Ia memengaruhi terapi, sastra, budaya, dan cara orang berbicara tentang pikiran.</p><p>Sikap kritis berarti mengakui pengaruh sejarah sekaligus menilai keterbatasan metodologis. Tidak semua simbol mimpi memiliki makna universal, dan penafsiran perlu hati-hati.</p><p>Siswa dapat membandingkan pendekatan Freud dengan psikologi kognitif dan neurosains tidur modern.</p>"
      ],
      [
        "Pertanyaan Diskusi",
        "<p>Mengapa teori mimpi Freud begitu berpengaruh dalam budaya? Bagian mana yang masih berguna sebagai metafora, dan bagian mana yang perlu bukti ilmiah lebih kuat?</p><p>Bagaimana cara membedakan teori sejarah dari praktik berbasis bukti dalam psikologi?</p><p>Diskusi ini melatih literasi ilmiah dan pemikiran kritis.</p>"
      ]
    ]
  },
  {
    "title": "The Psychology of Suggestion: Study Guide",
    "author": "Boris Sidis (educational adaptation by Pustaka Namlah Team)",
    "year": 1898,
    "lang": "en",
    "cat": "Psikologi",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Boris Sidis's public-domain work The Psychology of Suggestion (1898). Explores suggestion, attention, and social influence from a historical perspective. Attribution: Boris Sidis, Public Domain.",
    "source": "Project Gutenberg - The Psychology of Suggestion",
    "source_url": "https://www.gutenberg.org/ebooks/58907",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Historical Background",
        "<p>Boris Sidis published The Psychology of Suggestion in 1898. The book is in the public domain and reflects early psychological interest in suggestion, hypnosis, and social influence.</p><p>The work belongs to a period when psychology was forming its methods and theories. Some ideas have been revised by modern research, but the historical questions remain interesting: how do ideas influence behavior?</p><p>This guide presents the topic for educational and historical understanding.</p>"
      ],
      [
        "Suggestion and Attention",
        "<p>Suggestion involves accepting an idea or influence in ways that can shape perception, judgment, or behavior. Sidis examined how attention, expectation, and context affect suggestibility.</p><p>Modern psychology studies related phenomena through research on conformity, persuasion, placebo effects, and cognitive bias. While methods have changed, the core question of influence remains relevant.</p><p>Understanding suggestion helps people become more aware of how messages, environments, and social pressure can affect decisions.</p>"
      ],
      [
        "Social Influence",
        "<p>Suggestion is not only individual; it also operates in groups. Crowds, advertising, rumors, and social norms can shape behavior. Recognizing these influences supports critical thinking.</p><p>Education can help learners evaluate claims, check sources, and pause before reacting. Awareness does not eliminate influence, but it can improve judgment.</p><p>This topic connects psychology with media literacy and civic life.</p>"
      ],
      [
        "Critical Perspective",
        "<p>When reading early psychology texts, distinguish historical value from current scientific consensus. Sidis's work is useful as history of ideas, but modern claims should be checked against contemporary evidence.</p><p>Discussion: Where do you see suggestion at work in daily life? How can individuals maintain autonomy while living in social groups?</p><p>The study of suggestion encourages both curiosity and caution.</p>"
      ]
    ]
  },
  {
    "title": "The Varieties of Religious Experience: Study Guide",
    "author": "William James (educational adaptation by Pustaka Namlah Team)",
    "year": 1902,
    "lang": "en",
    "cat": "Psikologi",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to William James's public-domain work The Varieties of Religious Experience (1902). Examines religious experience from a psychological and philosophical perspective. Attribution: William James, Public Domain.",
    "source": "Project Gutenberg - The Varieties of Religious Experience",
    "source_url": "https://www.gutenberg.org/ebooks/621",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "William James and Experience",
        "<p>The Varieties of Religious Experience, published in 1902, is a public-domain classic by William James. Based on lectures, it explores religious experience through psychology, philosophy, and personal accounts.</p><p>James was interested in how religious experiences affect individuals' lives. Rather than judging doctrines alone, he examined lived experience: conversion, mysticism, prayer, and transformation.</p><p>This guide provides an educational overview for readers studying psychology, religion, or philosophy.</p>"
      ],
      [
        "Personal Religion",
        "<p>James focused on personal religious experience rather than institutional religion. He argued that individual experiences can be psychologically real and meaningful, regardless of how one explains them metaphysically.</p><p>This approach opened space for studying religion with empathy and analytical care. It also raised questions about interpretation: how do we distinguish between healthy transformation, cultural influence, and psychological distress?</p><p>The work remains influential in psychology of religion.</p>"
      ],
      [
        "Transformation and Meaning",
        "<p>James examined conversion, saintliness, and mysticism as forms of transformation. He was interested in practical effects: did the experience make a person more compassionate, stable, or purposeful?</p><p>This pragmatic lens is characteristic of James. He evaluated beliefs partly by their lived consequences. Readers can appreciate this method while also noting its limits.</p><p>The study of experience invites humility when encountering traditions different from one's own.</p>"
      ],
      [
        "Discussion",
        "<p>How can psychology study religious experience respectfully without reducing it to only one explanation?</p><p>What is the difference between evaluating a belief's truth and evaluating its psychological impact?</p><p>James's work encourages interdisciplinary thinking across psychology, philosophy, and religious studies.</p>"
      ]
    ]
  },
  {
    "title": "Psikologi Kebiasaan: Panduan Edukasi",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Psikologi",
    "access": "public",
    "published": True,
    "desc": "Buku edukatif terbuka tentang psikologi kebiasaan: bagaimana kebiasaan terbentuk, bertahan, dan berubah. Disusun untuk pembaca umum dan pelajar. Atribusi: Pustaka Namlah, kompilasi asli.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Apa Itu Kebiasaan?",
        "<p>Kebiasaan adalah pola perilaku yang dilakukan berulang hingga menjadi otomatis. Kebiasaan membantu otak menghemat energi karena tidak semua tindakan perlu diputuskan dari awal.</p><p>Namun, otomatisasi bisa menjadi pedang bermata dua. Kebiasaan baik mendukung tujuan, sedangkan kebiasaan buruk dapat menghambat pertumbuhan. Memahami cara kerja kebiasaan memberi kita peluang untuk berubah.</p><p>Buku ini menyajikan dasar-dasar psikologi kebiasaan secara praktis dan edukatif.</p>"
      ],
      [
        "Pemicu, Rutinitas, dan Hasil",
        "<p>Banyak kebiasaan dapat dipahami melalui pola sederhana: pemicu, rutinitas, dan hasil. Pemicu memulai perilaku, rutinitas adalah tindakan yang dilakukan, dan hasil adalah manfaat yang diperoleh otak.</p><p>Misalnya, rasa bosan dapat menjadi pemicu membuka media sosial, dan hiburan sesaat menjadi hasilnya. Dengan mengenali pola ini, seseorang dapat merancang perubahan yang lebih realistis.</p><p>Mengubah kebiasaan sering lebih efektif ketika rutinitas diganti, bukan hanya niat dihapus.</p>"
      ],
      [
        "Membangun Kebiasaan Baik",
        "<p>Kebiasaan baik lebih mudah dibangun ketika dimulai kecil. Langkah kecil mengurangi hambatan dan membangun rasa percaya diri. Konsistensi lebih penting daripada intensitas sesaat.</p><p>Lingkungan juga penting. Meletakkan buku di meja, menyiapkan air minum, atau mengatur jadwal belajar dapat membuat kebiasaan baik lebih mudah dilakukan.</p><p>Dukungan sosial membantu. Teman, keluarga, atau komunitas dapat memberi dorongan dan akuntabilitas.</p>"
      ],
      [
        "Mengubah Kebiasaan Sulit",
        "<p>Mengubah kebiasaan sulit membutuhkan kesabaran. Kegagalan sesekali bukan akhir proses. Yang penting adalah kembali ke jalur tanpa menyalahkan diri secara berlebihan.</p><p>Strategi yang berguna termasuk mengidentifikasi pemicu, mengubah lingkungan, dan mencari pengganti yang lebih sehat. Jika kebiasaan berkaitan dengan masalah kesehatan mental atau kecanduan, bantuan profesional dapat diperlukan.</p><p>Refleksi: Kebiasaan apa yang ingin Anda bangun dalam 30 hari ke depan? Langkah terkecil apa yang bisa dimulai hari ini?</p>"
      ]
    ]
  },
  {
    "title": "Emotions and Character: An Educational Psychology Guide",
    "author": "Pustaka Namlah Team (original educational compilation)",
    "year": 2026,
    "lang": "en",
    "cat": "Psikologi",
    "access": "public",
    "published": True,
    "desc": "An original educational open-content guide to understanding emotions, self-regulation, empathy, and character development. For students and general readers.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Understanding Emotions",
        "<p>Emotions are signals that help us respond to situations. They can inform us about needs, values, and relationships. Fear can alert us to danger, anger can signal boundary violations, and joy can reinforce meaningful experiences.</p><p>Emotional literacy means recognizing, naming, and understanding emotions. When people can name what they feel, they are better able to choose how to respond.</p><p>This guide offers practical educational insights, not clinical advice.</p>"
      ],
      [
        "Self-Regulation",
        "<p>Self-regulation is the ability to manage impulses, thoughts, and emotions in pursuit of long-term goals. It does not mean suppressing all feelings; it means responding with awareness and care.</p><p>Simple strategies include pausing before reacting, breathing slowly, naming the emotion, and considering consequences. These skills improve with practice, especially in supportive environments.</p><p>Schools and families can model self-regulation by handling conflict calmly and respectfully.</p>"
      ],
      [
        "Empathy and Relationships",
        "<p>Empathy is the ability to understand another person's perspective and feelings. It supports cooperation, reduces conflict, and strengthens communities. Empathy does not require agreement, but it requires attention.</p><p>Active listening is a practical tool: listen without interrupting, reflect what you heard, and ask clarifying questions. These habits build trust.</p><p>Character grows in relationships. How we treat others when stressed or disagreed with reveals our values.</p>"
      ],
      [
        "Building Character",
        "<p>Character involves consistent habits of honesty, responsibility, courage, and compassion. It develops through choices, reflection, and community expectations.</p><p>Mistakes are opportunities for growth when followed by accountability and repair. A healthy culture does not demand perfection but encourages learning.</p><p>Reflection: Which character strength do you want to practice this week? What situation will test it?</p>"
      ]
    ]
  },
  {
    "title": "Lombard Street: Panduan Pasar Uang dan Perbankan",
    "author": "Walter Bagehot (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1873,
    "lang": "id",
    "cat": "Bisnis & Ekonomi",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif atas karya domain publik Lombard Street karya Walter Bagehot (1873). Membahas perbankan, likuiditas, dan kepercayaan dalam sistem keuangan. Atribusi: Walter Bagehot, Public Domain.",
    "source": "Project Gutenberg - Lombard Street",
    "source_url": "https://www.gutenberg.org/ebooks/4359",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Latar Belakang",
        "<p>Lombard Street: A Description of the Money Market ditulis oleh Walter Bagehot pada 1873. Karya domain publik ini membahas cara kerja pasar uang dan perbankan Inggris pada abad ke-19.</p><p>Meskipun konteksnya historis, banyak prinsip yang dibahas masih relevan: kepercayaan, likuiditas, cadangan, dan peran bank sentral saat krisis. Bagehot menulis dengan gaya yang jelas dan sering menggabungkan teori dengan praktik.</p><p>Panduan ini menyederhanakan gagasan utama untuk pembelajaran ekonomi dan keuangan.</p>"
      ],
      [
        "Kepercayaan dan Likuiditas",
        "<p>Sistem perbankan bergantung pada kepercayaan. Nasabah menyimpan uang dengan keyakinan bahwa mereka dapat mengambilnya saat dibutuhkan. Bank, di sisi lain, menyalurkan dana ke pinjaman dan investasi.</p><p>Ketika banyak orang menarik dana sekaligus, masalah likuiditas dapat muncul. Bagehot menekankan pentingnya cadangan yang cukup dan pengelolaan yang hati-hati.</p><p>Pelajaran ini relevan untuk memahami krisis keuangan: kepercayaan dapat hilang cepat, dan dampaknya meluas.</p>"
      ],
      [
        "Peran Bank Sentral",
        "<p>Bagehot terkenal dengan prinsip bahwa dalam krisis likuiditas, bank sentral harus siap meminjamkan dana secara bebas kepada lembaga yang solvent, dengan bunga tinggi dan jaminan yang baik.</p><p>Prinsip ini bertujuan menghentikan kepanikan sambil mencegah perilaku sembrono. Ini menjadi referensi penting dalam sejarah kebijakan moneter.</p><p>Siswa dapat membandingkan prinsip Bagehot dengan respons krisis keuangan modern.</p>"
      ],
      [
        "Pelajaran untuk Pembaca",
        "<p>Memahami sistem keuangan membantu masyarakat menilai berita ekonomi dengan lebih kritis. Istilah seperti likuiditas, solvabilitas, dan cadangan memiliki dampak nyata.</p><p>Diskusi: Mengapa kepercayaan penting dalam ekonomi? Apa perbedaan antara masalah likuiditas dan kebangkrutan?</p><p>Karya Bagehot menunjukkan bahwa literasi keuangan juga mencakup pemahaman institusi.</p>"
      ]
    ]
  },
  {
    "title": "Thrift: A Study Guide to Saving and Character",
    "author": "Samuel Smiles (educational adaptation by Pustaka Namlah Team)",
    "year": 1875,
    "lang": "en",
    "cat": "Bisnis & Ekonomi",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Samuel Smiles's public-domain work Thrift (1875). Covers saving, responsibility, and economic character in historical context. Attribution: Samuel Smiles, Public Domain.",
    "source": "Project Gutenberg - Thrift",
    "source_url": "https://www.gutenberg.org/ebooks/14418",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Context",
        "<p>Samuel Smiles published Thrift in 1875 as part of his writings on self-improvement and social ethics. The work is in the public domain and reflects Victorian ideas about work, saving, and responsibility.</p><p>Smiles argued that thrift is not mere stinginess but wise management of resources. He connected personal habits with family stability and social wellbeing.</p><p>This guide presents the ideas for historical and practical reflection.</p>"
      ],
      [
        "Thrift and Responsibility",
        "<p>For Smiles, thrift means planning, avoiding waste, and living within one's means. It involves foresight: preparing for hard times, emergencies, and future needs.</p><p>He also emphasized that economic habits are connected to character. Patience, discipline, and honesty support financial stability. However, readers should balance this view with awareness of structural economic conditions.</p><p>The value of thrift is most useful when combined with fairness and realistic opportunity.</p>"
      ],
      [
        "Saving and Social Conditions",
        "<p>Smiles wrote in a period of industrial change, when many families faced uncertainty. His emphasis on saving was partly a response to that insecurity. Today, discussions of thrift also include wages, access to banking, and social safety nets.</p><p>A balanced reading recognizes both personal responsibility and systemic factors. Financial education is helpful, but it does not replace fair economic structures.</p><p>This makes Thrift a useful historical text for discussing personal finance and social policy together.</p>"
      ],
      [
        "Modern Application",
        "<p>Modern readers can apply thrift through budgeting, emergency funds, careful borrowing, and mindful consumption. Small habits can build resilience over time.</p><p>Discussion: What is the difference between thrift and deprivation? How can individuals practice saving without ignoring wellbeing?</p><p>Smiles's work reminds us that financial habits shape long-term possibilities.</p>"
      ]
    ]
  },
  {
    "title": "Political Economy for Beginners: Study Guide",
    "author": "Millicent Garrett Fawcett (educational adaptation by Pustaka Namlah Team)",
    "year": 1870,
    "lang": "en",
    "cat": "Bisnis & Ekonomi",
    "access": "public",
    "published": True,
    "desc": "An educational study guide based on Millicent Garrett Fawcett's public-domain Political Economy for Beginners (1870). Introduces basic economic concepts clearly. Attribution: Millicent Garrett Fawcett, Public Domain.",
    "source": "Project Gutenberg - Political Economy for Beginners",
    "source_url": "https://www.gutenberg.org/ebooks/36218",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Introduction",
        "<p>Millicent Garrett Fawcett published Political Economy for Beginners in 1870. The public-domain book aimed to make economic ideas accessible, especially to new learners. Fawcett was also known for her work in education and women's rights.</p><p>Her clear style makes the text a useful historical introduction to economics. This guide summarizes core concepts for modern readers.</p><p>The goal is not to endorse every historical view, but to understand foundational economic reasoning.</p>"
      ],
      [
        "Value, Price, and Exchange",
        "<p>Fawcett explains how value and price relate to supply, demand, and usefulness. Prices help coordinate decisions between buyers and sellers. When conditions change, prices can signal scarcity or abundance.</p><p>These basic ideas remain central in introductory economics. Understanding them helps learners interpret everyday market phenomena, from food prices to wages.</p><p>Examples and simple thought experiments can make these concepts concrete for students.</p>"
      ],
      [
        "Labor, Capital, and Production",
        "<p>Economic production involves labor, capital, land, and organization. Fawcett discusses how these factors contribute to creating goods and services. She also considers wages, profits, and cooperation.</p><p>For beginners, the key lesson is that economies are systems of interdependence. Workers, businesses, consumers, and institutions all interact.</p><p>Modern readers can extend the discussion to technology, digital labor, and global supply chains.</p>"
      ],
      [
        "Why Economic Literacy Matters",
        "<p>Economic literacy helps people make informed decisions about budgeting, policy, and work. It also helps citizens evaluate claims about taxes, trade, inflation, and inequality.</p><p>Fawcett's beginner-friendly approach reminds educators to teach economics clearly and inclusively.</p><p>Discussion: Which economic concept affects your daily life most directly? How would you explain it to a friend?</p>"
      ]
    ]
  },
  {
    "title": "Ekonomi Koperasi dan Usaha Bersama",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Bisnis & Ekonomi",
    "access": "public",
    "published": True,
    "desc": "Buku edukatif terbuka tentang prinsip koperasi, usaha bersama, dan ekonomi gotong royong. Disusun untuk pelajar, komunitas, dan pelaku usaha kecil. Atribusi: Pustaka Namlah, kompilasi asli.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Apa Itu Koperasi?",
        "<p>Koperasi adalah badan usaha yang dimiliki dan dikelola bersama oleh anggotanya untuk memenuhi kebutuhan ekonomi, sosial, dan budaya. Prinsip utamanya adalah keanggotaan sukarela, pengelolaan demokratis, dan pembagian manfaat secara adil.</p><p>Dalam banyak komunitas, koperasi menjadi sarana untuk memperkuat ekonomi lokal. Anggota tidak hanya menjadi pelanggan, tetapi juga pemilik dan pengambil keputusan.</p><p>Buku ini memperkenalkan konsep koperasi secara edukatif dan praktis.</p>"
      ],
      [
        "Prinsip Usaha Bersama",
        "<p>Usaha bersama mengandalkan kepercayaan, transparansi, dan tujuan yang jelas. Anggota perlu menyepakati aturan, peran, dan cara pembagian hasil. Tanpa tata kelola yang baik, kerja sama dapat menimbulkan konflik.</p><p>Transparansi keuangan sangat penting. Catatan pemasukan, pengeluaran, dan keputusan harus dapat dipertanggungjawabkan. Ini melindungi anggota dan menjaga keberlanjutan usaha.</p><p>Koperasi yang sehat menyeimbangkan efisiensi bisnis dengan nilai kebersamaan.</p>"
      ],
      [
        "Manfaat dan Tantangan",
        "<p>Manfaat koperasi meliputi akses modal bersama, kekuatan tawar, pembelajaran organisasi, dan solidaritas ekonomi. Koperasi juga dapat membantu usaha kecil bertahan dalam persaingan.</p><p>Tantangannya meliputi keterbatasan modal, manajemen yang lemah, konflik internal, dan kurangnya partisipasi anggota. Pendidikan anggota menjadi kunci untuk mengatasi tantangan ini.</p><p>Keberhasilan koperasi tidak hanya ditentukan oleh niat baik, tetapi juga oleh kompetensi dan disiplin.</p>"
      ],
      [
        "Langkah Memulai",
        "<p>Langkah awal memulai usaha bersama adalah mengidentifikasi kebutuhan bersama, membentuk kelompok inti, dan menyusun rencana sederhana. Mulailah dari skala kecil yang dapat dikelola.</p><p>Penting untuk membuat aturan dasar: tujuan, kontribusi anggota, mekanisme keputusan, dan pembagian hasil. Pelatihan dasar keuangan dan kepemimpinan akan sangat membantu.</p><p>Diskusi: Kebutuhan apa di komunitas Anda yang bisa dipenuhi melalui usaha bersama? Siapa saja yang perlu dilibatkan?</p>"
      ]
    ]
  },
  {
    "title": "The ABC of Free Trade: An Educational Primer",
    "author": "Edward North Buxton (educational adaptation by Pustaka Namlah Team)",
    "year": 1882,
    "lang": "en",
    "cat": "Bisnis & Ekonomi",
    "access": "public",
    "published": True,
    "desc": "An educational primer based on public-domain discussions of free trade and tariffs, inspired by 19th-century economic debates. Presents concepts clearly for learners. Attribution: historical public-domain economic discourse; original compilation by Pustaka Namlah.",
    "source": "Project Gutenberg - Free Trade texts collection context",
    "source_url": "https://www.gutenberg.org/ebooks/subject/1037",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Trade Basics",
        "<p>Trade allows people and regions to exchange goods and services. When communities specialize in what they do relatively well, trade can increase overall availability and efficiency. This idea has been discussed by economists for centuries.</p><p>Free trade generally refers to reducing barriers such as tariffs and quotas. However, trade policy involves trade-offs, including impacts on workers, industries, and national goals.</p><p>This primer introduces key concepts in a balanced educational way.</p>"
      ],
      [
        "Tariffs and Protection",
        "<p>A tariff is a tax on imported goods. Governments may use tariffs to raise revenue or protect domestic industries. Protection can help certain sectors, but it may also raise prices for consumers and invite retaliation.</p><p>The effects of trade policy depend on context. A policy that benefits one group may create costs for another. Economic analysis tries to identify these trade-offs clearly.</p><p>Students should learn to ask: who benefits, who pays, and over what time horizon?</p>"
      ],
      [
        "Comparative Advantage",
        "<p>Comparative advantage explains why trade can be beneficial even when one party is more efficient in producing everything. The key is opportunity cost: what is given up to produce one good instead of another.</p><p>This concept is often counterintuitive but foundational. It shows that cooperation through trade can create mutual gains under certain conditions.</p><p>Simple examples, such as two people allocating time between tasks, can make the idea easier to understand.</p>"
      ],
      [
        "Modern Trade Questions",
        "<p>Modern trade debates include supply chains, labor standards, environmental impact, and strategic industries. Economic literacy requires looking beyond slogans to evidence and trade-offs.</p><p>Discussion: When might a country restrict trade? What values besides efficiency matter in trade policy?</p><p>A good primer does not give one slogan; it gives tools for thinking.</p>"
      ]
    ]
  },
  {
    "title": "Black Beauty: Panduan Bacaan Anak",
    "author": "Anna Sewell (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1877,
    "lang": "id",
    "cat": "Anak & Remaja",
    "access": "public",
    "published": True,
    "desc": "Panduan bacaan anak berdasarkan novel domain publik Black Beauty karya Anna Sewell (1877). Mengajarkan empati terhadap hewan, tanggung jawab, dan kebaikan. Atribusi: Anna Sewell, Public Domain.",
    "source": "Project Gutenberg - Black Beauty",
    "source_url": "https://www.gutenberg.org/ebooks/271",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Tentang Black Beauty",
        "<p>Black Beauty adalah novel klasik karya Anna Sewell yang diterbitkan pada 1877. Cerita ini unik karena disampaikan dari sudut pandang seekor kuda. Karya ini berstatus domain publik dan dikenal sebagai cerita yang mengajarkan kasih sayang terhadap hewan.</p><p>Anna Sewell menulis buku ini untuk meningkatkan kesadaran tentang perlakuan terhadap kuda di Inggris abad ke-19. Namun, pesannya tetap relevan: makhluk hidup layak diperlakukan dengan lembut dan hormat.</p><p>Panduan ini membantu pembaca muda memahami pesan moral cerita.</p>"
      ],
      [
        "Perjalanan Hidup Beauty",
        "<p>Black Beauty memulai hidupnya dengan perawatan yang baik. Ia belajar bahwa perilaku manusia sangat menentukan pengalaman seekor kuda. Beberapa pemiliknya baik dan sabar, sementara yang lain kasar atau lalai.</p><p>Melalui berbagai pemilik, Beauty mengalami kenyamanan, kerja keras, dan penderitaan. Cerita ini menunjukkan bahwa hewan memiliki perasaan, ketakutan, dan kebutuhan.</p><p>Perjalanan Beauty mengajarkan pembaca untuk melihat dunia dari sudut pandang makhluk lain.</p>"
      ],
      [
        "Pelajaran Empati",
        "<p>Pesan utama buku ini adalah empati. Memperlakukan hewan dengan baik bukan hanya soal aturan, tetapi soal hati nurani. Kebaikan kecil, seperti memeriksa pelana atau memberi air, memiliki dampak besar.</p><p>Cerita ini juga mengajarkan tanggung jawab. Memelihara hewan berarti memahami kebutuhan mereka, bukan hanya memanfaatkan tenaga mereka.</p><p>Anak-anak dapat belajar bahwa kekuatan sejati terlihat dari cara kita memperlakukan yang lebih lemah.</p>"
      ],
      [
        "Kegiatan untuk Pembaca Muda",
        "<p>Diskusikan: Bagaimana perasaan Beauty saat diperlakukan dengan baik atau buruk? Apa yang bisa dilakukan manusia untuk menjadi pemilik yang bertanggung jawab?</p><p>Buat gambar atau cerita pendek tentang merawat hewan dengan kasih sayang. Kegiatan ini membantu anak mengekspresikan empati.</p><p>Nilai utama: kebaikan, tanggung jawab, dan kepedulian terhadap makhluk hidup.</p>"
      ]
    ]
  },
  {
    "title": "The Wind in the Willows: Study Guide for Young Readers",
    "author": "Kenneth Grahame (educational adaptation by Pustaka Namlah Team)",
    "year": 1908,
    "lang": "en",
    "cat": "Anak & Remaja",
    "access": "public",
    "published": True,
    "desc": "A study guide for young readers based on Kenneth Grahame's public-domain classic The Wind in the Willows (1908). Explores friendship, adventure, and responsibility. Attribution: Kenneth Grahame, Public Domain.",
    "source": "Project Gutenberg - The Wind in the Willows",
    "source_url": "https://www.gutenberg.org/ebooks/289",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Welcome to the Riverbank",
        "<p>The Wind in the Willows, published in 1908 by Kenneth Grahame, is a beloved public-domain children's classic. It follows the adventures of Mole, Rat, Badger, and the unforgettable Toad.</p><p>The story combines cozy riverbank life with wild adventures. Its charm comes from friendship, humor, and the contrast between home and adventure.</p><p>This guide helps young readers explore the story's characters and lessons.</p>"
      ],
      [
        "Characters and Friendship",
        "<p>Mole is curious and kind, learning to explore beyond his old home. Rat loves the river and shows loyalty to his friends. Badger is wise and steady, offering guidance when trouble arises.</p><p>Toad is energetic, proud, and often reckless. His obsession with new fads causes problems, but his friends do not abandon him. Their friendship shows patience, honesty, and care.</p><p>The characters teach that good friends can be different from one another and still support each other.</p>"
      ],
      [
        "Adventure and Responsibility",
        "<p>Toad's adventures are funny, but they also show the consequences of impulsive behavior. He gets into trouble because he ignores advice and chases excitement without thinking.</p><p>The story balances fun with responsibility. Adventure is exciting, but home, community, and self-control also matter. Badger and Rat help Toad learn, even when it is difficult.</p><p>Young readers can discuss the difference between healthy curiosity and reckless choices.</p>"
      ],
      [
        "Activities",
        "<p>Draw a map of the riverbank and mark where important events happen. Which place feels safest? Which feels most exciting?</p><p>Write a short conversation between two characters giving advice to Toad. Practice using kind but honest words.</p><p>Discussion: What makes a good friend? How can friends help each other make better choices?</p>"
      ]
    ]
  },
  {
    "title": "Just So Stories: Panduan Cerita dan Imajinasi",
    "author": "Rudyard Kipling (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1902,
    "lang": "id",
    "cat": "Anak & Remaja",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif berdasarkan Just So Stories karya Rudyard Kipling (1902), domain publik. Mengajak anak belajar imajinasi, bahasa, dan nilai cerita. Atribusi: Rudyard Kipling, Public Domain.",
    "source": "Project Gutenberg - Just So Stories",
    "source_url": "https://www.gutenberg.org/ebooks/2781",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Dunia Just So Stories",
        "<p>Just So Stories adalah kumpulan cerita anak karya Rudyard Kipling yang diterbitkan pada 1902. Karya ini berstatus domain publik dan terkenal karena gaya bercerita yang jenaka, ritmis, dan penuh imajinasi.</p><p>Cerita-cerita ini menjelaskan asal-usul hal-hal secara fantasi, seperti bagaimana hewan mendapatkan ciri khasnya. Tujuannya bukan penjelasan ilmiah, melainkan hiburan dan imajinasi.</p><p>Panduan ini membantu anak menikmati cerita sambil belajar membedakan fantasi dan fakta.</p>"
      ],
      [
        "Imajinasi dan Bahasa",
        "<p>Kipling menggunakan pengulangan, kata-kata lucu, dan ritme yang membuat cerita mudah diingat. Ini menjadikan Just So Stories cocok untuk dibacakan keras-keras.</p><p>Anak dapat belajar bahwa bahasa bisa bermain. Kata-kata bukan hanya alat informasi, tetapi juga alat kreativitas. Cerita yang imajinatif membantu anak mengembangkan kosakata dan rasa bahasa.</p><p>Guru atau orang tua dapat mengajak anak meniru gaya cerita untuk membuat versi mereka sendiri.</p>"
      ],
      [
        "Fantasi dan Fakta",
        "<p>Cerita \"asal-usul\" dalam buku ini bersifat fantasi. Ini kesempatan baik untuk mengajarkan literasi: kapan cerita dimaksudkan sebagai hiburan, dan kapan kita mencari penjelasan ilmiah.</p><p>Misalnya, anak dapat menikmati cerita lucu tentang hewan, lalu belajar fakta sebenarnya tentang adaptasi hewan dari buku sains. Kedua jenis bacaan sama-sama berharga.</p><p>Keterampilan membedakan genre membantu anak menjadi pembaca yang cermat.</p>"
      ],
      [
        "Kegiatan Kreatif",
        "<p>Ajak anak membuat cerita \"Just So\" versi sendiri: bagaimana kura-kura mendapat tempurung, atau bagaimana bintang belajar berkedip. Dorong mereka menggunakan imajinasi.</p><p>Setelah menulis cerita fantasi, anak dapat mencari fakta ilmiah sederhana tentang topik yang sama. Ini melatih kreativitas dan rasa ingin tahu.</p><p>Nilai utama: imajinasi, kegembiraan membaca, dan keingintahuan belajar.</p>"
      ]
    ]
  },
  {
    "title": "The Velveteen Rabbit: A Guide to Growing with Love",
    "author": "Margery Williams (educational adaptation by Pustaka Namlah Team)",
    "year": 1922,
    "lang": "en",
    "cat": "Anak & Remaja",
    "access": "public",
    "published": True,
    "desc": "An educational guide based on Margery Williams's The Velveteen Rabbit (1922), public domain in the United States. Explores love, belonging, and emotional growth. Attribution: Margery Williams, Public Domain.",
    "source": "Project Gutenberg - The Velveteen Rabbit",
    "source_url": "https://www.gutenberg.org/ebooks/11757",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "A Toy's Wish",
        "<p>The Velveteen Rabbit, published in 1922 by Margery Williams, is a tender children's story in the U.S. public domain. It tells of a stuffed rabbit who wants to become Real through a child's love.</p><p>The story speaks to children and adults alike. It uses simple language to explore deep feelings: belonging, change, and the value of being loved.</p><p>This guide helps young readers and families discuss the story's meaning.</p>"
      ],
      [
        "What Makes Something Real?",
        "<p>In the story, becoming Real is not about appearance or mechanics. It is about being loved and loving in return. The Skin Horse explains that becoming Real can take time and may involve wear and tear.</p><p>This idea can help children understand that value is not only in things that are new or perfect. Relationships, memories, and care give meaning to objects and experiences.</p><p>The story encourages empathy and appreciation.</p>"
      ],
      [
        "Change and Feelings",
        "<p>The rabbit experiences joy, loneliness, hope, and sadness. These emotions are part of growing. The story gently shows that change can be difficult but also meaningful.</p><p>Children can learn that it is normal to feel attached to familiar things. Talking about feelings helps them process change in healthy ways.</p><p>Parents and teachers can use the story to open conversations about love, loss, and resilience.</p>"
      ],
      [
        "Discussion and Activities",
        "<p>Ask: What does \"Real\" mean in the story? Can something become special because of love and memories?</p><p>Invite children to draw a favorite toy and write or tell a story about an adventure they shared.</p><p>The story reminds readers that kindness and love leave lasting marks.</p>"
      ]
    ]
  },
  {
    "title": "Peter and Wendy: Panduan Petualangan Neverland",
    "author": "J. M. Barrie (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1911,
    "lang": "id",
    "cat": "Anak & Remaja",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif berdasarkan Peter and Wendy karya J. M. Barrie (1911), domain publik. Membahas imajinasi, keberanian, dan arti tumbuh dewasa. Atribusi: J. M. Barrie, Public Domain.",
    "source": "Project Gutenberg - Peter and Wendy",
    "source_url": "https://www.gutenberg.org/ebooks/16",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Memasuki Neverland",
        "<p>Peter and Wendy adalah novel karya J. M. Barrie yang diterbitkan pada 1911. Karya domain publik ini menceritakan petualangan Wendy, John, dan Michael di Neverland bersama Peter Pan.</p><p>Neverland adalah dunia imajinasi tempat anak-anak bisa terbang, bertemu peri, dan menghadapi bajak laut. Cerita ini memadukan kegembiraan petualangan dengan pertanyaan tentang tumbuh dewasa.</p><p>Panduan ini membantu pembaca muda memahami tema-tema penting dalam cerita.</p>"
      ],
      [
        "Imajinasi dan Keberanian",
        "<p>Peter Pan mewakili semangat masa kanak-kanak yang bebas dan penuh imajinasi. Wendy membawa kasih sayang, cerita, dan rasa tanggung jawab. Bersama-sama, mereka menunjukkan sisi berbeda dari pengalaman anak-anak.</p><p>Petualangan di Neverland menuntut keberanian. Karakter-karakter menghadapi ketakutan, membuat keputusan, dan belajar bekerja sama. Imajinasi menjadi sumber kekuatan, bukan sekadar pelarian.</p><p>Anak-anak dapat diajak membahas apa arti berani dalam kehidupan sehari-hari.</p>"
      ],
      [
        "Tumbuh Dewasa",
        "<p>Salah satu tema penting adalah pilihan untuk tumbuh dewasa. Peter ingin tetap menjadi anak selamanya, sedangkan Wendy akhirnya memahami bahwa pulang dan tumbuh adalah bagian dari kehidupan.</p><p>Cerita ini tidak mengatakan bahwa masa kanak-kanak harus ditinggalkan sepenuhnya. Sebaliknya, ia mengingatkan bahwa kenangan, imajinasi, dan kasih sayang dapat dibawa saat kita dewasa.</p><p>Tema ini dapat memicu diskusi hangat antara anak, orang tua, dan guru.</p>"
      ],
      [
        "Aktivitas Membaca",
        "<p>Minta anak menggambar peta Neverland versi mereka sendiri. Tempat apa saja yang ada? Siapa yang tinggal di sana?</p><p>Diskusikan: Mengapa Wendy memilih pulang? Apakah Peter membuat pilihan yang tepat untuk dirinya?</p><p>Kegiatan ini melatih pemahaman cerita, kreativitas, dan kemampuan menyampaikan pendapat.</p>"
      ]
    ]
  },
  {
    "title": "Kesehatan Remaja: Panduan Tubuh dan Emosi",
    "author": "Tim Edukasi Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Kesehatan",
    "access": "public",
    "published": True,
    "desc": "Buku edukatif terbuka tentang kesehatan remaja, mencakup perubahan tubuh, emosi, kebiasaan sehat, dan dukungan sosial. Bukan nasihat medis. Atribusi: Pustaka Namlah, kompilasi asli.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Masa Remaja dan Perubahan",
        "<p>Masa remaja adalah periode perubahan fisik, emosional, dan sosial. Perubahan ini normal, tetapi kadang membingungkan. Memahami apa yang terjadi membantu remaja merasa lebih tenang dan percaya diri.</p><p>Kesehatan remaja tidak hanya soal tubuh, tetapi juga pikiran, pertemanan, dan lingkungan. Dukungan dari keluarga, sekolah, dan komunitas sangat penting.</p><p>Buku ini bersifat edukatif umum dan bukan pengganti nasihat tenaga kesehatan profesional.</p>"
      ],
      [
        "Kebiasaan Sehat",
        "<p>Kebiasaan sehat remaja meliputi makan bergizi, aktivitas fisik, tidur cukup, dan menjaga kebersihan. Rutinitas sederhana dapat memberi dampak besar pada energi dan konsentrasi.</p><p>Penting juga mengelola waktu layar dan media sosial. Teknologi bermanfaat, tetapi keseimbangan diperlukan agar tidak mengganggu tidur, belajar, atau hubungan sosial.</p><p>Remaja dapat mulai dengan langkah kecil: minum air cukup, bergerak setiap hari, dan menjaga jadwal tidur.</p>"
      ],
      [
        "Emosi dan Dukungan Sosial",
        "<p>Emosi remaja bisa terasa kuat dan berubah cepat. Belajar mengenali emosi, berbicara dengan orang tepercaya, dan mencari cara sehat untuk melepas stres adalah keterampilan penting.</p><p>Pertemanan yang sehat ditandai dengan saling menghormati, bukan tekanan atau ejekan. Remaja perlu tahu bahwa meminta bantuan adalah tanda kekuatan, bukan kelemahan.</p><p>Jika perasaan sedih, cemas, atau tertekan berlangsung lama dan mengganggu aktivitas, penting untuk mencari dukungan orang dewasa tepercaya atau profesional.</p>"
      ],
      [
        "Membuat Lingkungan Aman",
        "<p>Sekolah dan keluarga dapat menciptakan lingkungan aman dengan komunikasi terbuka, aturan yang jelas, dan sikap tidak menghakimi. Remaja lebih mudah berbagi ketika merasa didengar.</p><p>Edukasi kesehatan remaja harus mencakup rasa hormat, batas pribadi, dan keamanan digital. Informasi yang benar membantu remaja membuat keputusan yang lebih baik.</p><p>Diskusi: Siapa orang tepercaya yang bisa kamu ajak bicara saat menghadapi masalah? Kebiasaan sehat apa yang ingin kamu perbaiki minggu ini?</p>"
      ]
    ]
  },
  {
    "title": "Pencegahan Penyakit Menular di Rumah Tangga",
    "author": "Tim Edukasi Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Kesehatan",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif terbuka tentang pencegahan penyakit menular di rumah: kebersihan, ventilasi, vaksinasi, dan tindakan bijak saat sakit. Bukan nasihat medis. Atribusi: Pustaka Namlah, kompilasi asli.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Memahami Penularan",
        "<p>Penyakit menular dapat menyebar melalui udara, sentuhan, makanan, air, atau vektor tertentu. Memahami cara penularan membantu keluarga mengambil langkah pencegahan yang tepat.</p><p>Tidak semua penyakit menular dengan cara yang sama. Oleh karena itu, kebiasaan dasar seperti cuci tangan, etika batuk, dan kebersihan lingkungan tetap penting dalam banyak situasi.</p><p>Materi ini bersifat edukatif umum dan tidak menggantikan saran tenaga kesehatan.</p>"
      ],
      [
        "Kebersihan dan Ventilasi",
        "<p>Mencuci tangan dengan sabun, membersihkan permukaan yang sering disentuh, dan menjaga ventilasi rumah dapat mengurangi risiko penularan. Udara segar membantu menurunkan konsentrasi partikel di ruang tertutup.</p><p>Saat ada anggota keluarga yang sakit, pisahkan barang pribadi seperti handuk atau alat makan bila memungkinkan. Etika batuk dan bersin juga melindungi orang lain.</p><p>Langkah sederhana yang konsisten sering lebih efektif daripada tindakan besar yang jarang dilakukan.</p>"
      ],
      [
        "Vaksinasi dan Informasi Tepat",
        "<p>Vaksinasi adalah salah satu cara pencegahan penyakit menular yang penting. Jadwal dan jenis vaksin berbeda menurut usia, kondisi, dan kebijakan kesehatan setempat. Ikuti informasi dari sumber resmi dan tenaga kesehatan.</p><p>Hindari menyebarkan informasi kesehatan yang belum terverifikasi. Literasi kesehatan membantu keluarga membedakan fakta, mitos, dan informasi yang menyesatkan.</p><p>Keputusan medis sebaiknya didasarkan pada sumber tepercaya dan konsultasi profesional.</p>"
      ],
      [
        "Tindakan Saat Ada Gejala",
        "<p>Jika ada gejala penyakit menular, istirahat, perhatikan hidrasi, dan batasi kontak bila perlu untuk melindungi orang lain. Cari bantuan medis sesuai tingkat keparahan gejala dan panduan lokal.</p><p>Kenali tanda bahaya yang memerlukan pertolongan segera, seperti kesulitan bernapas, nyeri dada berat, atau penurunan kesadaran. Dalam kondisi darurat, hubungi layanan kesehatan setempat.</p><p>Pencegahan terbaik adalah kombinasi kebiasaan sehat, informasi yang benar, dan akses ke layanan kesehatan.</p>"
      ]
    ]
  },
  {
    "title": "Keamanan Pangan dan Kebiasaan Dapur Sehat",
    "author": "Tim Edukasi Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Kesehatan",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif terbuka tentang keamanan pangan, penyimpanan makanan, kebersihan dapur, dan pencegahan keracunan makanan. Bukan nasihat medis. Atribusi: Pustaka Namlah, kompilasi asli.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Mengapa Keamanan Pangan Penting",
        "<p>Makanan yang tidak aman dapat menyebabkan penyakit bawaan pangan. Risiko ini dapat dikurangi dengan kebiasaan sederhana dalam memilih, menyimpan, memasak, dan menyajikan makanan.</p><p>Keamanan pangan penting di rumah, sekolah, dan tempat usaha makanan. Semua orang yang menangani makanan memiliki peran dalam menjaga kebersihan.</p><p>Buku ini memberikan panduan umum yang edukatif untuk keluarga.</p>"
      ],
      [
        "Bersih, Pisah, Masak, Simpan",
        "<p>Prinsip dasar keamanan pangan meliputi kebersihan, pemisahan bahan mentah dan matang, pemasakan yang cukup, serta penyimpanan pada suhu aman. Tangan, alat masak, dan permukaan dapur harus dijaga bersih.</p><p>Pisahkan bahan mentah seperti daging atau ikan dari makanan siap saji untuk mencegah kontaminasi silang. Gunakan talenan atau wadah berbeda bila memungkinkan.</p><p>Simpan makanan sisa dengan benar dan perhatikan waktu penyimpanan. Jika ragu terhadap kondisi makanan, lebih aman tidak mengonsumsinya.</p>"
      ],
      [
        "Belanja dan Penyimpanan",
        "<p>Saat berbelanja, periksa kemasan, tanggal kedaluwarsa, dan kondisi bahan segar. Hindari produk dengan kemasan rusak atau bau tidak wajar.</p><p>Simpan bahan makanan sesuai jenisnya. Bahan kering dijaga dari kelembapan, sedangkan bahan mudah rusak perlu suhu yang sesuai. Susun kulkas agar udara dapat bersirkulasi.</p><p>Kebiasaan dapur yang rapi membantu mencegah pemborosan sekaligus menjaga kesehatan.</p>"
      ],
      [
        "Kebiasaan Keluarga",
        "<p>Ajak semua anggota keluarga terlibat dalam menjaga dapur sehat. Anak-anak dapat belajar mencuci tangan, membersihkan meja, dan memahami pentingnya makanan aman.</p><p>Buat daftar periksa sederhana untuk kebersihan dapur harian. Konsistensi lebih penting daripada kesempurnaan.</p><p>Diskusi: Bagian mana dari dapur rumah Anda yang paling perlu diperbaiki untuk keamanan pangan?</p>"
      ]
    ]
  },
  {
    "title": "Manajemen Stres untuk Pelajar dan Pekerja",
    "author": "Tim Edukasi Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Kesehatan",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif terbuka tentang mengenali stres, strategi koping sehat, manajemen waktu, dan kapan mencari bantuan. Bukan nasihat medis atau psikologis klinis. Atribusi: Pustaka Namlah, kompilasi asli.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Mengenali Stres",
        "<p>Stres adalah respons alami terhadap tuntutan atau tekanan. Dalam kadar tertentu, stres dapat memotivasi. Namun, stres berkepanjangan dapat memengaruhi kesehatan fisik, emosi, dan kinerja.</p><p>Tanda stres dapat berupa sulit tidur, mudah marah, sulit fokus, tegang otot, atau merasa kewalahan. Mengenali tanda ini adalah langkah awal untuk mengelola stres.</p><p>Panduan ini bersifat edukatif dan tidak menggantikan bantuan profesional.</p>"
      ],
      [
        "Strategi Koping Sehat",
        "<p>Strategi koping sehat meliputi istirahat cukup, aktivitas fisik, berbicara dengan orang tepercaya, dan memecah tugas besar menjadi langkah kecil. Teknik pernapasan dan relaksasi juga dapat membantu menenangkan tubuh.</p><p>Hindari mengandalkan cara koping yang merugikan, seperti mengabaikan kebutuhan dasar atau melampiaskan stres pada orang lain. Pilih strategi yang dapat dipertahankan dalam jangka panjang.</p><p>Setiap orang berbeda; penting menemukan kombinasi strategi yang cocok.</p>"
      ],
      [
        "Waktu, Batas, dan Prioritas",
        "<p>Manajemen waktu membantu mengurangi stres. Buat daftar prioritas, tetapkan batas realistis, dan beri jeda di antara tugas. Belajar mengatakan \"tidak\" secara sopan juga penting untuk menjaga beban tetap wajar.</p><p>Lingkungan belajar atau kerja yang mendukung komunikasi terbuka dapat mengurangi tekanan yang tidak perlu. Dukungan sosial adalah faktor pelindung yang kuat.</p><p>Istirahat bukan kemalasan; ia adalah bagian dari produktivitas yang sehat.</p>"
      ],
      [
        "Kapan Mencari Bantuan",
        "<p>Jika stres terasa sangat berat, berlangsung lama, atau mengganggu fungsi sehari-hari, carilah dukungan dari konselor, tenaga kesehatan, atau profesional lain. Meminta bantuan adalah langkah yang bertanggung jawab.</p><p>Komunitas dapat membantu dengan menciptakan budaya yang menghargai keseimbangan dan empati. Tidak ada orang yang harus menghadapi tekanan sendirian.</p><p>Refleksi: Apa sumber stres utama Anda saat ini? Satu langkah kecil apa yang bisa menguranginya minggu ini?</p>"
      ]
    ]
  },
  {
    "title": "Healthy Aging: Daily Habits for Lifelong Wellness",
    "author": "Pustaka Namlah Educational Team (original educational compilation)",
    "year": 2026,
    "lang": "en",
    "cat": "Kesehatan",
    "access": "public",
    "published": True,
    "desc": "An original open educational guide on healthy aging: movement, nutrition, social connection, sleep, and preventive habits. Not medical advice. Attribution: Pustaka Namlah, original compilation.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Aging Well",
        "<p>Healthy aging is about maintaining physical, mental, and social wellbeing over time. Aging is a natural process, but daily habits can influence quality of life.</p><p>This guide focuses on general educational principles: staying active, eating well, sleeping enough, maintaining relationships, and seeking preventive care when appropriate.</p><p>It is not medical advice. Individuals should consult qualified health professionals for personal medical decisions.</p>"
      ],
      [
        "Movement and Strength",
        "<p>Regular movement supports mobility, balance, mood, and independence. Activities can include walking, stretching, light strength exercises, or hobbies that involve movement.</p><p>The best activity is often one that is safe, enjoyable, and sustainable. Small, consistent efforts matter more than occasional intense exertion.</p><p>People with health conditions should seek professional guidance before starting new exercise routines.</p>"
      ],
      [
        "Mind and Connection",
        "<p>Mental wellbeing is supported by learning, social connection, purpose, and stress management. Staying curious—reading, learning skills, or engaging in community—can keep the mind active.</p><p>Social isolation can affect health. Maintaining friendships, family ties, or community involvement helps create emotional resilience.</p><p>Asking for help and offering help are both signs of strong communities.</p>"
      ],
      [
        "Prevention and Daily Routines",
        "<p>Preventive habits include good sleep, balanced meals, hydration, medication management as prescribed, and regular health checkups according to local guidance.</p><p>A simple daily routine can make healthy choices easier. Keeping track of habits can also build motivation and awareness.</p><p>Discussion: Which daily habit would most improve your wellbeing over the next year? What support would make it easier?</p>"
      ]
    ]
  }
]

if __name__ == "__main__":
    pass
