#!/usr/bin/env python3
"""Pustaka P5 batch 2 - 50 new educational/public-domain ebooks for Namlah Pustaka.

Run via Odoo shell:
  cd /home/mintbag/odoo-dev/odoo-20.0.post20261114
  PYTHONPATH=. /home/mintbag/odoo-dev/venv/bin/python -m odoo shell \
    -c /home/mintbag/odoo-dev/odoo-nml.conf -d nml --no-http <<'PY'
from tools.pustaka_p5_batch2 import BOOKS
from tools.pustaka_import import import_books
import_books(env, BOOKS)
PY

Or inside shell:
  from tools.pustaka_p5_batch2 import BOOKS
  from tools.pustaka_import import import_books
  import_books(env, BOOKS)

Content policy:
- Public-domain sources are attributed; original summaries/study guides/educational compilations are marked CC BY 4.0.
- No long copyrighted text copied.
"""

BOOKS = [
  {
    "title": "Uncle Tom's Cabin: Panduan Studi Sejarah dan Sastra",
    "author": "Harriet Beecher Stowe (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1852,
    "lang": "id",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif atas novel domain publik Uncle Tom's Cabin karya Harriet Beecher Stowe (1852). Membahas perbudakan, empati, dan dampak sosial sastra. Atribusi: Harriet Beecher Stowe, Public Domain.",
    "source": "Project Gutenberg - Uncle Tom's Cabin",
    "source_url": "https://www.gutenberg.org/ebooks/203",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Latar Belakang dan Dampak",
        "<p>Uncle Tom's Cabin terbit pada 1852 dan menjadi salah satu novel paling berpengaruh dalam sejarah Amerika Serikat. Harriet Beecher Stowe menulis karya ini untuk menggambarkan penderitaan manusia di bawah sistem perbudakan. Sebagai karya domain publik, novel ini sering dipelajari dalam konteks sastra, sejarah, dan etika.</p><p>Buku ini memicu perdebatan luas pada masanya dan membantu membentuk opini publik terhadap perbudakan. Dampaknya menunjukkan bahwa sastra dapat menjadi kekuatan sosial, bukan hanya hiburan.</p><p>Panduan ini menyajikan ringkasan edukatif dan pertanyaan refleksi, bukan pengganti teks asli.</p>"
      ],
      [
        "Tokoh dan Konflik Moral",
        "<p>Tokoh Uncle Tom digambarkan sebagai pribadi yang teguh dalam keyakinan dan martabatnya meski menghadapi ketidakadilan. Karakter lain seperti Eliza, George Harris, dan Eva memperlihatkan berbagai respons terhadap sistem yang kejam.</p><p>Konflik dalam novel bukan hanya fisik, tetapi moral. Pembaca diajak menilai pilihan individu dalam struktur sosial yang tidak adil: kepatuhan, perlawanan, kepedulian, atau sikap acuh.</p><p>Melalui tokoh-tokohnya, Stowe menekankan kemanusiaan orang-orang yang diperbudak dan menantang pembaca untuk melihat penderitaan sebagai persoalan moral nyata.</p>"
      ],
      [
        "Tema Utama",
        "<p>Tema sentral adalah martabat manusia dan ketidakadilan perbudakan. Novel ini menggunakan emosi, narasi keluarga, dan tragedi untuk membangkitkan empati pembaca.</p><p>Tema iman dan harapan juga muncul, terutama dalam cara tokoh menghadapi penderitaan. Namun, karya ini juga dapat dibaca secara kritis dalam konteks sejarahnya, termasuk cara representasi ras pada abad ke-19.</p><p>Membaca karya ini hari ini menuntut keseimbangan: menghargai peran historisnya sekaligus memahami keterbatasan dan konteks zamannya.</p>"
      ],
      [
        "Pertanyaan Diskusi",
        "<p>Bagaimana sastra dapat memengaruhi perubahan sosial? Bandingkan dampak Uncle Tom's Cabin dengan contoh lain dari media atau buku di era modern.</p><p>Tokoh mana yang menurut Anda paling menunjukkan keberanian moral? Jelaskan alasan Anda dengan merujuk pada tindakan, bukan hanya kata-kata.</p><p>Apa tantangan membaca karya abad ke-19 dengan perspektif masa kini? Diskusikan pentingnya konteks sejarah dalam studi sastra.</p>"
      ]
    ]
  },
  {
    "title": "The Odyssey: A Study Guide for Modern Readers",
    "author": "Homer (educational adaptation by Pustaka Namlah Team)",
    "year": -700,
    "lang": "en",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Homer's Odyssey, public domain. Explores journey, identity, hospitality, and resilience through a modern learning lens. Attribution: Homer, Public Domain.",
    "source": "Project Gutenberg - The Odyssey",
    "source_url": "https://www.gutenberg.org/ebooks/1727",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Epic Background",
        "<p>The Odyssey is an ancient Greek epic attributed to Homer. It follows Odysseus's long journey home after the Trojan War. As a public-domain classic, it has shaped storytelling traditions for centuries, influencing literature, film, and discussions of heroism.</p><p>The epic combines adventure, myth, family drama, and moral testing. Its structure moves between Odysseus's travels, Telemachus's search for his father, and the challenges facing Penelope in Ithaca.</p><p>This guide offers an original educational summary for learners approaching the epic for the first time.</p>"
      ],
      [
        "Journey and Character",
        "<p>Odysseus is known for cunning intelligence as much as strength. His encounters with the Cyclops, Circe, Sirens, and other figures test judgment, patience, and leadership. Not every decision he makes is admirable, which makes him a complex hero.</p><p>Telemachus grows from uncertainty to confidence as he searches for news of his father. Penelope demonstrates resilience and strategic wisdom while resisting pressure from the suitors.</p><p>The epic presents heroism as more than battle. It includes endurance, loyalty, self-control, and the desire to return home.</p>"
      ],
      [
        "Major Themes",
        "<p>Hospitality, or xenia, is a recurring theme. Characters are judged by how they treat guests and strangers. The suitors' violation of hospitality contrasts with communities that welcome Odysseus properly.</p><p>Identity and disguise appear throughout the story. Odysseus often hides who he is, and the final homecoming depends on revealing identity at the right moment.</p><p>The tension between fate and human choice also shapes the narrative. Gods influence events, but characters still make decisions with real consequences.</p>"
      ],
      [
        "Learning Activities",
        "<p>Map Odysseus's journey and identify what each episode teaches about leadership or temptation.</p><p>Compare Odysseus, Telemachus, and Penelope as different models of strength. Which qualities feel most relevant today?</p><p>Write a short reflection: What does 'home' mean in The Odyssey? Consider family, belonging, and responsibility.</p>"
      ]
    ]
  },
  {
    "title": "Don Quixote: Panduan Petualangan dan Realitas",
    "author": "Miguel de Cervantes (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1605,
    "lang": "id",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif atas karya domain publik Don Quixote karya Miguel de Cervantes (1605). Membahas imajinasi, idealisme, dan hubungan antara mimpi dan kenyataan. Atribusi: Miguel de Cervantes, Public Domain.",
    "source": "Project Gutenberg - Don Quixote",
    "source_url": "https://www.gutenberg.org/ebooks/996",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Tentang Don Quixote",
        "<p>Don Quixote karya Miguel de Cervantes terbit pada awal abad ke-17 dan sering dianggap sebagai salah satu novel penting dalam sejarah sastra dunia. Karya domain publik ini mengikuti Alonso Quixano, seorang pria yang membaca terlalu banyak kisah ksatria lalu memutuskan menjadi ksatria pengembara.</p><p>Dengan baju zirah tua dan kuda bernama Rocinante, ia menjelajah ditemani Sancho Panza. Petualangan mereka sering lucu, tetapi juga menyentuh pertanyaan serius tentang cita-cita dan kenyataan.</p><p>Panduan ini membantu pembaca memahami lapisan humor dan makna filosofis dalam cerita.</p>"
      ],
      [
        "Tokoh Utama",
        "<p>Don Quixote adalah tokoh yang tampak konyol sekaligus mengagumkan. Ia salah melihat dunia, tetapi keyakinannya pada kehormatan dan kebaikan membuatnya menarik. Pembaca sering tertawa padanya, namun juga bersimpati.</p><p>Sancho Panza, sebagai pendamping, lebih membumi. Ia membawa akal sehat, humor, dan loyalitas. Hubungan keduanya menciptakan keseimbangan antara idealisme dan realisme.</p><p>Tokoh-tokoh yang mereka temui memperlihatkan bagaimana masyarakat merespons orang yang berbeda. Sebagian mengejek, sebagian terhibur, dan sebagian tersentuh.</p>"
      ],
      [
        "Tema dan Makna",
        "<p>Tema utama adalah ketegangan antara imajinasi dan kenyataan. Don Quixote melihat kincir angin sebagai raksasa, tetapi tindakannya memunculkan pertanyaan: apakah hidup tanpa cita-cita lebih baik daripada hidup dengan mimpi yang tampak mustahil?</p><p>Novel ini juga mengkritik kepalsuan, menghargai persahabatan, dan mengeksplorasi identitas. Don Quixote memilih menjadi tokoh yang ia bayangkan, menunjukkan bahwa cerita dapat membentuk cara seseorang hidup.</p><p>Cervantes menulis dengan humor, tetapi humor itu tidak menghapus kedalaman kemanusiaan para tokohnya.</p>"
      ],
      [
        "Pertanyaan Belajar",
        "<p>Apakah Don Quixote hanya lucu, atau juga bijak? Berikan contoh dari sikap atau tindakannya.</p><p>Bagaimana Sancho Panza membantu menjaga keseimbangan dalam cerita?</p><p>Apakah memiliki cita-cita besar itu berbahaya, bermanfaat, atau keduanya? Diskusikan dengan contoh dari kehidupan sehari-hari.</p>"
      ]
    ]
  },
  {
    "title": "Persuasion: A Study Guide to Growth and Second Chances",
    "author": "Jane Austen (educational adaptation by Pustaka Namlah Team)",
    "year": 1817,
    "lang": "en",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Jane Austen's public-domain novel Persuasion (1817). Focuses on maturity, social class, and second chances. Attribution: Jane Austen, Public Domain.",
    "source": "Project Gutenberg - Persuasion",
    "source_url": "https://www.gutenberg.org/ebooks/105",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Context",
        "<p>Persuasion, published posthumously in 1817, is Jane Austen's final completed novel. It tells the story of Anne Elliot, a thoughtful woman who once broke off an engagement under persuasion and later encounters Captain Wentworth again. The novel is in the public domain.</p><p>Compared with Austen's earlier works, Persuasion has a quieter, more reflective tone. It explores regret, constancy, and the possibility of renewal.</p><p>This guide is an original educational companion for readers and classrooms.</p>"
      ],
      [
        "Characters and Choices",
        "<p>Anne Elliot is often overlooked by her family, yet she possesses emotional intelligence and moral steadiness. Her growth lies not in becoming someone else, but in trusting her own judgment.</p><p>Captain Wentworth represents merit and self-made achievement, contrasting with the vanity of Anne's father, Sir Walter Elliot. Their reunion forces both characters to confront pride, memory, and change.</p><p>The supporting characters reveal Austen's social critique: status without character is empty, while integrity may go unnoticed but remains valuable.</p>"
      ],
      [
        "Themes",
        "<p>The theme of persuasion itself asks when advice is wise and when it becomes harmful. Anne's earlier decision was shaped by duty and social pressure; her later choices show mature self-knowledge.</p><p>Social class and mobility are also central. The novel reflects a changing society where naval officers gain respect through service, not inheritance.</p><p>Second chances give the story emotional depth. Austen suggests that people can grow, but growth requires honesty and courage.</p>"
      ],
      [
        "Discussion Prompts",
        "<p>Was Anne right to accept persuasion when she was younger? What factors made her decision understandable?</p><p>How does Austen critique vanity and social rank through Sir Walter and Elizabeth Elliot?</p><p>What makes Persuasion different from other Austen novels you may know? Consider tone, age, and emotional maturity.</p>"
      ]
    ]
  },
  {
    "title": "Siddhartha: Panduan Pencarian Makna",
    "author": "Hermann Hesse (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1922,
    "lang": "id",
    "cat": "Agama & Spiritualitas",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif atas novel domain publik Siddhartha karya Hermann Hesse (1922, PD di AS). Membahas pencarian makna, kebijaksanaan, dan pengalaman hidup. Atribusi: Hermann Hesse, Public Domain (US).",
    "source": "Project Gutenberg - Siddhartha",
    "source_url": "https://www.gutenberg.org/ebooks/2500",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Latar Karya",
        "<p>Siddhartha adalah novel karya Hermann Hesse yang terbit pada 1922. Di Amerika Serikat, karya ini berstatus domain publik. Cerita mengikuti perjalanan spiritual seorang pemuda bernama Siddhartha pada masa India kuno, dalam pencariannya memahami diri dan kehidupan.</p><p>Novel ini bukan kitab agama, melainkan karya sastra yang terinspirasi oleh tradisi spiritual Asia. Ia mengajak pembaca merenungkan pengalaman langsung, bukan sekadar menerima ajaran secara pasif.</p><p>Panduan ini disusun untuk pembelajaran sastra dan refleksi nilai.</p>"
      ],
      [
        "Perjalanan Siddhartha",
        "<p>Siddhartha meninggalkan kehidupan nyaman untuk mencari pencerahan. Ia belajar bersama para pertapa, bertemu Gotama Buddha, lalu memilih menjalani kehidupan duniawi bersama Kamala dan Kamaswami. Setiap tahap memberi pelajaran berbeda.</p><p>Dalam kemewahan, Siddhartha menemukan kekosongan. Dalam kesederhanaan sebagai tukang perahu, ia belajar mendengarkan sungai dan kehidupan. Perjalanannya menunjukkan bahwa kebijaksanaan tidak selalu datang dari satu jalan.</p><p>Hubungannya dengan anaknya juga menjadi ujian penting: ia belajar bahwa cinta dapat membawa keterikatan dan penderitaan.</p>"
      ],
      [
        "Tema Spiritual",
        "<p>Tema utama adalah pencarian makna dan batas pengajaran. Siddhartha menghargai guru, tetapi ia menyadari bahwa pengalaman hidup tidak dapat sepenuhnya ditransfer melalui kata-kata.</p><p>Sungai dalam novel menjadi simbol waktu, kesatuan, dan perubahan. Dengan mendengarkan sungai, Siddhartha belajar menerima bahwa hidup mengalir dan saling terhubung.</p><p>Novel ini mengajak pembaca merenungkan keseimbangan antara pencarian, kesalahan, dan penerimaan diri.</p>"
      ],
      [
        "Refleksi",
        "<p>Apa perbedaan antara mengetahui sesuatu secara intelektual dan memahaminya melalui pengalaman?</p><p>Mengapa Siddhartha harus mengalami kesalahan sebelum menemukan kedamaian?</p><p>Nilai apa dari novel ini yang relevan bagi pelajar atau pembaca modern dalam menghadapi tekanan hidup?</p>"
      ]
    ]
  },
  {
    "title": "A Tale of Two Cities: Study Guide on Sacrifice and Revolution",
    "author": "Charles Dickens (educational adaptation by Pustaka Namlah Team)",
    "year": 1859,
    "lang": "en",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Charles Dickens's public-domain novel A Tale of Two Cities (1859). Covers revolution, sacrifice, and redemption. Attribution: Charles Dickens, Public Domain.",
    "source": "Project Gutenberg - A Tale of Two Cities",
    "source_url": "https://www.gutenberg.org/ebooks/98",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Historical Setting",
        "<p>A Tale of Two Cities is set in London and Paris before and during the French Revolution. Dickens portrays a society strained by inequality, anger, and violence. The novel is in the public domain and remains a powerful study of political upheaval and personal morality.</p><p>The famous opening contrasts extremes, signaling a world where hope and despair coexist. Dickens uses historical events to explore how private lives are shaped by public turmoil.</p>"
      ],
      [
        "Characters",
        "<p>Charles Darnay and Sydney Carton form a central contrast. Darnay seeks a moral life away from his family's cruel legacy, while Carton initially appears wasted and cynical. Lucie Manette represents compassion and emotional steadiness.</p><p>Doctor Manette's trauma shows the lasting wounds of injustice. Madame Defarge embodies revolutionary anger hardened into vengeance, raising questions about when justice becomes destruction.</p>"
      ],
      [
        "Themes",
        "<p>Resurrection and transformation run throughout the novel. Characters are recalled to life emotionally, morally, or socially. Carton's final act reframes sacrifice as a path to meaning.</p><p>The novel also examines revenge versus justice. Dickens acknowledges the cruelty of the old regime while warning against the dehumanizing force of mass vengeance.</p>"
      ],
      [
        "Discussion Questions",
        "<p>How does Dickens create sympathy for victims of injustice without endorsing violence? What is the difference between justice and revenge in the novel? How does Carton's character change our understanding of heroism?</p>"
      ]
    ]
  },
  {
    "title": "Wuthering Heights: Panduan Kajian Emosi dan Alam",
    "author": "Emily Brontë (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1847,
    "lang": "id",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif atas novel domain publik Wuthering Heights karya Emily Brontë (1847). Membahas cinta, amarah, kelas sosial, dan alam. Atribusi: Emily Brontë, Public Domain.",
    "source": "Project Gutenberg - Wuthering Heights",
    "source_url": "https://www.gutenberg.org/ebooks/768",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Latar Novel",
        "<p>Wuthering Heights terbit pada 1847 dan merupakan satu-satunya novel Emily Brontë. Berlatar di dataran Yorkshire, novel ini menggunakan alam liar sebagai cermin emosi para tokoh. Karya ini domain publik dan terkenal karena intensitas psikologisnya.</p><p>Struktur naratifnya berlapis, diceritakan melalui Nelly Dean dan Mr. Lockwood. Cara bercerita ini membuat pembaca menilai sendiri kebenaran dan bias narator.</p>"
      ],
      [
        "Tokoh dan Relasi",
        "<p>Hubungan Heathcliff dan Catherine Earnshaw berada di pusat cerita. Ikatan mereka kuat, tetapi juga destruktif. Cinta dalam novel ini tidak digambarkan sebagai romantisme sederhana, melainkan kekuatan yang dapat menyembuhkan atau merusak.</p><p>Generasi kedua—Hareton, Cathy Linton, dan Linton Heathcliff—menunjukkan kemungkinan perubahan. Melalui mereka, Brontë memberi ruang bagi pemulihan setelah siklus dendam.</p>"
      ],
      [
        "Tema",
        "<p>Alam dan emosi saling terkait. Moor, badai, dan rumah Wuthering Heights menciptakan suasana yang mencerminkan gejolak batin tokoh. Tema kelas sosial juga penting: status dan kepemilikan memengaruhi pilihan Catherine dan nasib Heathcliff.</p><p>Balas dendam menjadi kekuatan yang menghancurkan, tetapi novel juga menyisakan pertanyaan tentang pengampunan dan batas siklus kekerasan.</p>"
      ],
      [
        "Pertanyaan Kajian",
        "<p>Apakah Heathcliff adalah korban, penjahat, atau keduanya? Bagaimana latar alam memperkuat suasana cerita? Apa perbedaan antara generasi pertama dan kedua dalam novel ini?</p>"
      ]
    ]
  },
  {
    "title": "The Picture of Dorian Gray: Study Guide on Beauty and Morality",
    "author": "Oscar Wilde (educational adaptation by Pustaka Namlah Team)",
    "year": 1890,
    "lang": "en",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Oscar Wilde's public-domain novel The Picture of Dorian Gray (1890). Examines beauty, influence, and moral responsibility. Attribution: Oscar Wilde, Public Domain.",
    "source": "Project Gutenberg - The Picture of Dorian Gray",
    "source_url": "https://www.gutenberg.org/ebooks/174",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Overview",
        "<p>The Picture of Dorian Gray is Oscar Wilde's only novel, published in 1890. It tells the story of a young man whose portrait ages while he remains outwardly youthful. The novel is public domain and blends Gothic elements with philosophical dialogue.</p><p>Wilde explores aestheticism, influence, and the cost of separating appearance from conscience. The book remains relevant in discussions of image, accountability, and identity.</p>"
      ],
      [
        "Characters and Influence",
        "<p>Dorian Gray begins as impressionable and charming. Under Lord Henry's cynical influence, he becomes fascinated with youth and pleasure. Basil Hallward, the artist, represents moral concern and the human cost of Dorian's transformation.</p><p>The portrait functions as a moral mirror. It records what Dorian tries to hide, making visible the consequences of his choices.</p>"
      ],
      [
        "Themes",
        "<p>The novel questions the relationship between beauty and goodness. Wilde shows that outward charm can conceal corruption. It also examines influence: words and ideas can shape lives, for better or worse.</p><p>Responsibility is central. Dorian attempts to live without consequences, but the story insists that moral reality cannot be permanently escaped.</p>"
      ],
      [
        "Discussion",
        "<p>Is Lord Henry responsible for Dorian's actions, or is Dorian accountable for his choices? What does the portrait symbolize in a modern world of curated images? How does Wilde use wit to deliver serious moral criticism?</p>"
      ]
    ]
  },
  {
    "title": "Crime and Punishment: Panduan Studi Nurani dan Keadilan",
    "author": "Fyodor Dostoevsky (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1866,
    "lang": "id",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif atas novel domain publik Crime and Punishment karya Fyodor Dostoevsky (1866). Membahas nurani, kesalahan, dan pemulihan. Atribusi: Fyodor Dostoevsky, Public Domain.",
    "source": "Project Gutenberg - Crime and Punishment",
    "source_url": "https://www.gutenberg.org/ebooks/2554",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Latar dan Premis",
        "<p>Crime and Punishment terbit pada 1866 dan merupakan salah satu karya besar Fyodor Dostoevsky. Novel domain publik ini mengikuti Rodion Raskolnikov, seorang mahasiswa miskin di St. Petersburg yang melakukan kejahatan dan kemudian bergulat dengan nuraninya.</p><p>Karya ini bukan sekadar cerita kriminal. Fokus utamanya adalah psikologi, moralitas, dan kemungkinan penebusan.</p>"
      ],
      [
        "Konflik Batin",
        "<p>Raskolnikov mencoba membenarkan tindakannya dengan teori bahwa sebagian orang luar biasa boleh melanggar aturan. Namun setelah kejahatan, ia mengalami kecemasan, keterasingan, dan penderitaan batin.</p><p>Dostoevsky menunjukkan bahwa hukuman tidak hanya datang dari pengadilan. Nurani dapat menjadi ruang penghakiman yang paling berat.</p>"
      ],
      [
        "Tokoh dan Harapan",
        "<p>Sonia Marmeladova mewakili belas kasih dan harapan. Ia tidak menghapus kesalahan Raskolnikov, tetapi membuka kemungkinan pertobatan. Porfiry Petrovich, penyelidik, menekan Raskolnikov melalui dialog psikologis, bukan sekadar bukti fisik.</p><p>Novel ini menempatkan penderitaan dan tanggung jawab sebagai bagian dari proses menjadi manusia kembali.</p>"
      ],
      [
        "Pertanyaan Diskusi",
        "<p>Apakah teori Raskolnikov memiliki kelemahan moral sejak awal? Bagaimana Dostoevsky menggambarkan hubungan antara kejahatan dan keterasingan? Apa arti penebusan dalam novel ini?</p>"
      ]
    ]
  },
  {
    "title": "Heart of Darkness: A Critical Study Guide",
    "author": "Joseph Conrad (educational adaptation by Pustaka Namlah Team)",
    "year": 1899,
    "lang": "en",
    "cat": "Sastra Klasik",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Joseph Conrad's public-domain novella Heart of Darkness (1899). Addresses imperialism, ambiguity, and ethical reading. Attribution: Joseph Conrad, Public Domain.",
    "source": "Project Gutenberg - Heart of Darkness",
    "source_url": "https://www.gutenberg.org/ebooks/219",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Context",
        "<p>Heart of Darkness was published in 1899 and is in the public domain. Joseph Conrad draws on his experiences in the Congo Free State to depict a journey into colonial exploitation. The novella is complex and has generated significant critical debate.</p><p>This guide encourages careful, ethical reading: recognizing the novella's critique of imperialism while also examining its limitations and historical perspective.</p>"
      ],
      [
        "Narrative Journey",
        "<p>Marlow travels up the Congo River to find Kurtz, an ivory trader whose reputation has become mythic. The physical journey mirrors a moral investigation into greed, power, and dehumanization.</p><p>Kurtz's decline reveals how unchecked authority and ideology can corrupt. His final words remain haunting because they suggest judgment without simple resolution.</p>"
      ],
      [
        "Themes and Critique",
        "<p>Imperialism is exposed as violent extraction dressed in noble language. Conrad criticizes hypocrisy, but readers should also consider how the novella represents African people and voices.</p><p>Ambiguity is a key feature. The darkness in the title can refer to colonial brutality, human corruption, or the limits of understanding. Good classroom reading holds these tensions together.</p>"
      ],
      [
        "Discussion",
        "<p>What does the novella criticize about colonialism? Where might its perspective be limited? How does Conrad use framing narration to shape meaning? Why does the story remain debated today?</p>"
      ]
    ]
  },
  {
    "title": "The Analogy of the Cave: A Plato Study Guide",
    "author": "Plato (educational adaptation by Pustaka Namlah Team)",
    "year": -375,
    "lang": "en",
    "cat": "Filsafat",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Plato's Allegory of the Cave from the Republic, public domain. Introduces perception, education, and truth. Attribution: Plato, Public Domain.",
    "source": "Project Gutenberg - The Republic",
    "source_url": "https://www.gutenberg.org/ebooks/1497",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "The Allegory",
        "<p>Plato's Allegory of the Cave appears in Book VII of the Republic. Prisoners chained in a cave see only shadows on a wall and mistake them for reality. When one prisoner is freed, the journey into light is painful but transformative. The text is public domain and foundational in philosophy.</p><p>This guide presents the allegory as an educational tool for discussing knowledge, education, and intellectual courage.</p>"
      ],
      [
        "From Shadows to Light",
        "<p>The ascent from the cave symbolizes education. Learning is not merely adding information; it involves turning the soul toward what is real. The freed prisoner first struggles with brightness, showing that growth can be uncomfortable.</p><p>Returning to the cave is also difficult. Others may resist new perspectives, especially when familiar illusions feel safe. Plato uses this tension to explore the social cost of truth-telling.</p>"
      ],
      [
        "Philosophical Themes",
        "<p>The allegory raises questions about appearance and reality. What we perceive may be incomplete or distorted. It also highlights the responsibility of the educated: knowledge should serve the community, not only the individual.</p><p>In modern terms, the cave can prompt reflection on media, bias, and critical thinking. The guide invites analogy, while reminding readers to respect Plato's original context.</p>"
      ],
      [
        "Discussion",
        "<p>What are modern 'shadows' that people may mistake for reality? Why does Plato describe education as difficult? Should the freed prisoner return to the cave? What does this suggest about civic responsibility?</p>"
      ]
    ]
  },
  {
    "title": "Zhuangzi: Panduan Kebijaksanaan dan Kealamian",
    "author": "Zhuangzi (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": -300,
    "lang": "id",
    "cat": "Filsafat",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif atas gagasan-gagasan domain publik dari Zhuangzi. Membahas kealamian, perspektif, dan kebebasan batin. Atribusi: Zhuangzi, Public Domain.",
    "source": "Project Gutenberg - Chuang Tzu: Mystic, Moralist, and Social Reformer",
    "source_url": "https://www.gutenberg.org/ebooks/59709",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Latar Zhuangzi",
        "<p>Zhuangzi adalah filsuf Tiongkok kuno yang dikaitkan dengan tradisi Taoisme. Teks-teks yang memuat pemikirannya berada dalam domain publik dan dikenal melalui kisah-kisah paradoks, humor, dan perumpamaan. Karyanya mengajak pembaca melihat dunia dari sudut yang tidak biasa.</p><p>Panduan ini merangkum tema-tema utama secara edukatif, tanpa mengklaim menggantikan terjemahan atau kajian akademik lengkap.</p>"
      ],
      [
        "Perspektif dan Relativitas",
        "<p>Salah satu gagasan terkenal dari Zhuangzi adalah bahwa perspektif manusia terbatas. Kisah mimpi kupu-kupu menanyakan: apakah saya manusia yang bermimpi menjadi kupu-kupu, atau kupu-kupu yang bermimpi menjadi manusia?</p><p>Pertanyaan ini bukan sekadar teka-teki. Ia mengingatkan bahwa kepastian sering lebih rapuh daripada yang kita kira, dan kerendahan hati intelektual adalah bagian dari kebijaksanaan.</p>"
      ],
      [
        "Kealamian dan Wu Wei",
        "<p>Zhuangzi menekankan keselarasan dengan alam dan spontanitas yang bijak. Konsep wu wei sering dipahami sebagai tindakan tanpa paksaan berlebihan—bukan pasif, tetapi selaras dengan situasi.</p><p>Kisah tukang daging Ding yang memotong dengan mengikuti celah alami menjadi perumpamaan keahlian yang matang: tindakan efektif lahir dari pemahaman, bukan kekerasan.</p>"
      ],
      [
        "Refleksi",
        "<p>Bagaimana gagasan perspektif Zhuangzi dapat membantu kita menghadapi perbedaan pendapat? Apa arti bertindak selaras dengan keadaan dalam kehidupan modern? Kapan keteguhan prinsip perlu dipadukan dengan keluwesan?</p>"
      ]
    ]
  },
  {
    "title": "Stoic Lessons from Epictetus: An Educational Guide",
    "author": "Epictetus (educational adaptation by Pustaka Namlah Team)",
    "year": 125,
    "lang": "en",
    "cat": "Filsafat",
    "access": "public",
    "published": True,
    "desc": "An educational guide to public-domain Stoic teachings attributed to Epictetus. Covers control, character, and practical resilience. Attribution: Epictetus, Public Domain.",
    "source": "Project Gutenberg - The Enchiridion",
    "source_url": "https://www.gutenberg.org/ebooks/45109",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Epictetus and Stoicism",
        "<p>Epictetus was a Stoic philosopher whose teachings were recorded by his student Arrian. Works such as the Enchiridion are in the public domain and offer practical guidance on living with clarity and character.</p><p>Stoicism is often misunderstood as emotional suppression. In practice, it teaches discernment: understanding what depends on us and responding wisely to what does not.</p>"
      ],
      [
        "What Is in Our Control",
        "<p>A central Stoic lesson is the distinction between what we control and what we do not. We control our judgments, intentions, and actions; we do not fully control reputation, events, or other people's choices.</p><p>This distinction does not encourage passivity. Instead, it directs energy toward responsible action while reducing needless frustration over externals.</p>"
      ],
      [
        "Practice and Character",
        "<p>Epictetus emphasizes practice. Philosophy is not only theory but training in daily life: how we respond to insult, delay, loss, or temptation. Character is formed through repeated choices.</p><p>Stoic resilience includes compassion and duty. Acting well in one's role—as student, worker, family member, or citizen—is part of philosophical life.</p>"
      ],
      [
        "Reflection Questions",
        "<p>Identify a recent frustration. Which parts were within your control? How can Stoic practice help with stress without ignoring real problems? What daily habit could strengthen your character?</p>"
      ]
    ]
  },
  {
    "title": "Etika Nikomakea untuk Pemula: Panduan Aristoteles",
    "author": "Aristoteles (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": -340,
    "lang": "id",
    "cat": "Filsafat",
    "access": "public",
    "published": True,
    "desc": "Panduan pemula untuk memahami etika Aristoteles dari karya domain publik Nicomachean Ethics. Membahas kebajikan, kebahagiaan, dan kebiasaan baik. Atribusi: Aristoteles, Public Domain.",
    "source": "Project Gutenberg - The Ethics of Aristotle",
    "source_url": "https://www.gutenberg.org/ebooks/8438",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Mengapa Etika Aristoteles",
        "<p>Nicomachean Ethics adalah karya Aristoteles yang membahas bagaimana manusia dapat hidup baik. Karya ini domain publik dan menjadi dasar penting dalam etika kebajikan. Aristoteles tidak hanya bertanya apa yang benar, tetapi bagaimana menjadi orang yang baik.</p><p>Bagi pemula, etika Aristoteles menarik karena dekat dengan kehidupan sehari-hari: kebiasaan, pilihan, dan karakter.</p>"
      ],
      [
        "Kebahagiaan dan Tujuan Hidup",
        "<p>Aristoteles menggunakan istilah eudaimonia, sering diterjemahkan sebagai kebahagiaan atau hidup yang berkembang. Ini bukan sekadar kesenangan sesaat, melainkan kehidupan yang bermakna dan dijalani dengan baik.</p><p>Tujuan hidup manusia, menurut Aristoteles, terkait dengan penggunaan akal dan kebajikan. Kebahagiaan adalah hasil dari hidup yang selaras dengan nilai dan kebijaksanaan.</p>"
      ],
      [
        "Kebajikan sebagai Kebiasaan",
        "<p>Kebajikan tidak datang secara instan. Ia dibentuk melalui kebiasaan, seperti keberanian, keadilan, dan pengendalian diri. Aristoteles juga mengajukan gagasan jalan tengah: keberanian berada di antara pengecut dan nekat.</p><p>Jalan tengah bukan rumus mekanis. Ia membutuhkan phronesis, atau kebijaksanaan praktis, untuk menilai situasi dengan tepat.</p>"
      ],
      [
        "Latihan Refleksi",
        "<p>Pilih satu kebajikan yang ingin Anda kembangkan. Apa kebiasaan kecil yang dapat melatihnya? Dalam situasi apa Anda sulit menemukan jalan tengah? Bagaimana kebijaksanaan praktis berbeda dari sekadar mengikuti aturan?</p>"
      ]
    ]
  },
  {
    "title": "An Enquiry Concerning Human Understanding: Study Guide",
    "author": "David Hume (educational adaptation by Pustaka Namlah Team)",
    "year": 1748,
    "lang": "en",
    "cat": "Filsafat",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to David Hume's public-domain An Enquiry Concerning Human Understanding (1748). Covers empiricism, causation, and skepticism. Attribution: David Hume, Public Domain.",
    "source": "Project Gutenberg - An Enquiry Concerning Human Understanding",
    "source_url": "https://www.gutenberg.org/ebooks/9662",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Hume's Project",
        "<p>David Hume's An Enquiry Concerning Human Understanding (1748) is a classic of empiricist philosophy. Hume asks how human knowledge works and what its limits are. The work is in the public domain and remains central to epistemology.</p><p>Hume writes with clarity and wit, but his arguments challenge common assumptions about certainty, causality, and belief.</p>"
      ],
      [
        "Ideas and Experience",
        "<p>Hume distinguishes impressions from ideas: vivid experiences versus the fainter copies we think about. He argues that meaningful ideas trace back to experience. This principle encourages careful scrutiny of abstract claims.</p><p>His approach invites humility. If a concept cannot be connected to experience, we should ask what it really means.</p>"
      ],
      [
        "Causation and Habit",
        "<p>Hume's discussion of causation is especially influential. We observe events occurring together, but we do not directly observe a necessary connection. Expectation of cause and effect arises from habit or custom.</p><p>This does not mean science is useless. Instead, Hume reframes certainty: our knowledge of the world is powerful but not absolutely guaranteed in the way rationalists hoped.</p>"
      ],
      [
        "Study Questions",
        "<p>What is the difference between impression and idea? Why does Hume question necessary causation? How can Hume's skepticism support better critical thinking without leading to cynicism?</p>"
      ]
    ]
  },
  {
    "title": "The Autobiography of Nelson Mandela: A Public History Study Guide",
    "author": "Nelson Mandela (educational adaptation by Pustaka Namlah Team)",
    "year": 1994,
    "lang": "en",
    "cat": "Sejarah",
    "access": "public",
    "published": True,
    "desc": "An educational study guide built around public historical themes from Nelson Mandela's life and struggle against apartheid. Uses public-domain historical context and original commentary. Attribution: historical public record; original compilation by Pustaka Namlah.",
    "source": "Wikimedia Commons / Public historical records",
    "source_url": "https://en.wikipedia.org/wiki/Nelson_Mandela",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Historical Context",
        "<p>Apartheid was a system of institutionalized racial segregation in South Africa. Nelson Mandela became one of the most significant figures in the struggle against it. This educational guide uses public historical facts and original commentary to help learners understand the period.</p><p>Studying Mandela's life offers lessons about justice, patience, leadership, and reconciliation. It also requires attention to the many communities and activists who contributed to change.</p>"
      ],
      [
        "Resistance and Imprisonment",
        "<p>Mandela's activism evolved in response to state repression. His imprisonment for 27 years made him a global symbol, but it also represented personal sacrifice and lost time with family.</p><p>The anti-apartheid movement included protests, international pressure, legal struggles, and everyday courage. Mandela's story should be read within this broader collective history.</p>"
      ],
      [
        "Reconciliation and Leadership",
        "<p>After his release, Mandela helped guide South Africa through a difficult transition. His emphasis on reconciliation was not forgetting injustice; it was an attempt to build a shared future without denying the past.</p><p>Leadership here is shown as moral discipline: choosing long-term peace over short-term revenge, while still affirming dignity and rights.</p>"
      ],
      [
        "Learning Questions",
        "<p>What conditions made apartheid possible? Why is reconciliation difficult after systemic injustice? How can Mandela's leadership be studied critically, not just heroically?</p>"
      ]
    ]
  },
  {
    "title": "Sejarah Perjalanan Samudra: Panduan Era Penjelajahan",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Sejarah",
    "access": "public",
    "published": True,
    "desc": "Buku edukatif terbuka tentang era penjelajahan samudra, pertukaran budaya, dan dampak globalnya. Disusun secara orisinal untuk pembelajaran sejarah. Atribusi: Pustaka Namlah, kompilasi asli.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Mengapa Penjelajahan Terjadi",
        "<p>Era penjelajahan samudra didorong oleh kombinasi teknologi, perdagangan, ambisi politik, dan rasa ingin tahu. Kapal, navigasi, dan peta berkembang, memungkinkan perjalanan jarak jauh yang sebelumnya sulit dilakukan.</p><p>Namun penjelajahan tidak pernah netral. Di balik penemuan rute baru, ada persaingan kekuasaan, perebutan sumber daya, dan dampak besar bagi masyarakat lokal.</p>"
      ],
      [
        "Pertemuan Budaya",
        "<p>Ketika pelaut tiba di wilayah baru, terjadi pertukaran barang, pengetahuan, bahasa, dan teknologi. Makanan, tanaman, dan gagasan menyebar melintasi benua, mengubah kehidupan sehari-hari di banyak tempat.</p><p>Pertemuan ini juga membawa konflik, penyakit, dan ketidaksetaraan. Memahami sejarah berarti melihat pertukaran dan kerusakan secara bersamaan.</p>"
      ],
      [
        "Dampak Jangka Panjang",
        "<p>Rute laut membentuk jaringan perdagangan global awal. Kota pelabuhan tumbuh, kekaisaran meluas, dan peta dunia berubah. Dampaknya terasa hingga kini dalam bahasa, ekonomi, dan hubungan antarbangsa.</p><p>Pelajaran penting dari era ini adalah bahwa kemajuan teknologi selalu membawa pertanyaan etis: siapa yang diuntungkan, siapa yang dirugikan, dan bagaimana sejarah dicatat.</p>"
      ],
      [
        "Pertanyaan Belajar",
        "<p>Apa perbedaan antara penjelajahan, perdagangan, dan kolonisasi? Bagaimana teknologi navigasi mengubah sejarah? Mengapa penting membaca sejarah dari berbagai sudut pandang?</p>"
      ]
    ]
  },
  {
    "title": "The Diary of Samuel Pepys: A Historical Reading Guide",
    "author": "Samuel Pepys (educational adaptation by Pustaka Namlah Team)",
    "year": 1660,
    "lang": "en",
    "cat": "Sejarah",
    "access": "public",
    "published": True,
    "desc": "An educational guide to Samuel Pepys's public-domain diary excerpts and historical context. Explores daily life, the Great Fire, and Restoration England. Attribution: Samuel Pepys, Public Domain.",
    "source": "Project Gutenberg - Diary of Samuel Pepys",
    "source_url": "https://www.gutenberg.org/ebooks/4200",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Why Diaries Matter",
        "<p>Samuel Pepys's diary is one of the most famous personal records in English history. Written in the 1660s, it captures daily life during Restoration England. The diary is in the public domain and valuable for understanding history from an ordinary, personal viewpoint.</p><p>Unlike official histories, diaries reveal habits, fears, gossip, and small details that make the past feel human.</p>"
      ],
      [
        "Life in Restoration England",
        "<p>Pepys wrote about work, family, politics, theater, and social change. His observations help readers see how people experienced major events while still managing everyday routines.</p><p>The diary also reflects the values and biases of its time. Reading it critically means appreciating its detail while recognizing its perspective is not universal.</p>"
      ],
      [
        "Crisis and Observation",
        "<p>Pepys recorded major events such as the Great Plague and the Great Fire of London. His accounts show how uncertainty spreads during crisis and how individuals respond with fear, duty, and adaptation.</p><p>These records help students connect large historical events to lived experience.</p>"
      ],
      [
        "Study Questions",
        "<p>What can a diary tell us that official records cannot? How should historians handle bias in personal sources? Which details from Pepys's era feel surprisingly familiar today?</p>"
      ]
    ]
  },
  {
    "title": "Sejarah Jalur Rempah Nusantara: Panduan Edukasi",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Sejarah",
    "access": "public",
    "published": True,
    "desc": "Buku edukatif terbuka tentang Jalur Rempah Nusantara, perdagangan, budaya, dan dampak globalnya. Kompilasi asli untuk pembelajaran. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Rempah dan Dunia",
        "<p>Rempah-rempah seperti pala, cengkih, dan lada pernah menjadi komoditas bernilai tinggi di pasar dunia. Kepulauan Nusantara berada di pusat jaringan perdagangan yang menghubungkan Asia, Timur Tengah, dan Eropa.</p><p>Jalur Rempah bukan hanya jalur barang. Ia juga jalur pengetahuan, agama, bahasa, dan teknologi.</p>"
      ],
      [
        "Pelabuhan dan Pertukaran",
        "<p>Pelabuhan-pelabuhan Nusantara menjadi tempat bertemu pedagang dari berbagai budaya. Pertukaran ini membentuk kota pesisir, tradisi kuliner, dan praktik ekonomi lokal.</p><p>Namun, nilai ekonomi rempah juga memicu persaingan, monopoli, dan kolonialisme. Sejarah Jalur Rempah mengandung kisah kemakmuran sekaligus ketidakadilan.</p>"
      ],
      [
        "Warisan Masa Kini",
        "<p>Warisan Jalur Rempah dapat dilihat dalam masakan, bahasa, arsitektur, dan identitas budaya. Mempelajarinya membantu memahami bahwa Nusantara telah lama terhubung dengan dunia.</p><p>Pendidikan sejarah ini penting agar generasi muda melihat masa lalu secara kritis dan bangga secara proporsional.</p>"
      ],
      [
        "Pertanyaan Diskusi",
        "<p>Mengapa rempah begitu berharga pada masa lalu? Bagaimana perdagangan membentuk budaya lokal? Apa pelajaran dari sejarah monopoli rempah bagi ekonomi masa kini?</p>"
      ]
    ]
  },
  {
    "title": "The Twelve Caesars: A Study Guide to Roman Leadership",
    "author": "Suetonius (educational adaptation by Pustaka Namlah Team)",
    "year": 121,
    "lang": "en",
    "cat": "Sejarah",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Suetonius's public-domain Lives of the Twelve Caesars. Examines leadership, power, and historical biography. Attribution: Suetonius, Public Domain.",
    "source": "Project Gutenberg - The Lives of the Twelve Caesars",
    "source_url": "https://www.gutenberg.org/ebooks/6400",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Suetonius and Biography",
        "<p>Suetonius wrote The Lives of the Twelve Caesars in the early second century CE. The work is in the public domain and offers vivid portraits of Roman rulers from Julius Caesar to Domitian. It mixes political history with personal anecdotes.</p><p>As a historical source, it is valuable but should be read critically. Biography can reveal character and culture, but it can also reflect rumor and bias.</p>"
      ],
      [
        "Power and Personality",
        "<p>Suetonius shows how personal habits, temper, and relationships shaped public rule. Roman leadership appears not only as law and military command, but as personality under immense pressure.</p><p>The lives illustrate the dangers of absolute power: some rulers pursued reform or stability, while others fell into cruelty, paranoia, or excess.</p>"
      ],
      [
        "Reading Historically",
        "<p>Students should ask what Suetonius considered important and why. His interest in private life tells us about Roman values and expectations of rulers.</p><p>Comparing rulers across the twelve lives helps identify patterns: succession, legitimacy, public image, and the fragile boundary between authority and tyranny.</p>"
      ],
      [
        "Discussion",
        "<p>What are the strengths and limits of biography as history? How did Roman ideas of leadership differ from modern democratic ideals? Which patterns of power in Suetonius still appear in politics today?</p>"
      ]
    ]
  },
  {
    "title": "The Story of My Life by Helen Keller: Science of Learning Guide",
    "author": "Helen Keller (educational adaptation by Pustaka Namlah Team)",
    "year": 1903,
    "lang": "en",
    "cat": "Sains & Teknologi",
    "access": "public",
    "published": True,
    "desc": "An educational guide inspired by Helen Keller's public-domain The Story of My Life (1903), focusing on communication, perception, and learning. Attribution: Helen Keller, Public Domain.",
    "source": "Project Gutenberg - The Story of My Life",
    "source_url": "https://www.gutenberg.org/ebooks/2397",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Learning Against Barriers",
        "<p>Helen Keller's The Story of My Life (1903) is a public-domain account of learning, communication, and perseverance. While often read as biography, it also offers insight into perception, language, and education.</p><p>This guide frames Keller's story through a science-of-learning lens: how humans acquire language, adapt to constraints, and build understanding through interaction.</p>"
      ],
      [
        "Language and the Brain",
        "<p>Keller's breakthrough with language illustrates that communication is more than memorizing words. It involves connecting symbols to meaning, experience, and social exchange.</p><p>The role of Anne Sullivan shows the importance of guided instruction, patience, and feedback. Learning is relational as well as cognitive.</p>"
      ],
      [
        "Adaptation and Assistive Thinking",
        "<p>Keller's education demonstrates human adaptability. When one sensory channel is limited, other pathways and methods can support learning. This insight connects to modern assistive technology and inclusive design.</p><p>The story encourages a broad view of intelligence: not as a single fixed trait, but as capacity developed through support, tools, and persistence.</p>"
      ],
      [
        "Discussion",
        "<p>What does Keller's story teach about language acquisition? How can educators design learning for different needs? What modern technologies continue the work of accessible communication?</p>"
      ]
    ]
  },
  {
    "title": "Pengantar Kecerdasan Buatan untuk Pemula",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Sains & Teknologi",
    "access": "public",
    "published": True,
    "desc": "Buku edukatif terbuka tentang konsep dasar kecerdasan buatan, cara kerjanya, manfaat, dan batasnya. Kompilasi asli. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Apa Itu AI?",
        "<p>Kecerdasan buatan (AI) adalah bidang ilmu komputer yang membuat sistem dapat melakukan tugas yang biasanya membutuhkan kecerdasan manusia, seperti mengenali pola, memahami bahasa, atau membuat rekomendasi. AI tidak 'berpikir' seperti manusia; ia memproses data dengan model matematika.</p><p>Memahami dasar AI membantu kita menggunakannya secara bijak, bukan hanya kagum atau takut.</p>"
      ],
      [
        "Bagaimana AI Belajar",
        "<p>Banyak sistem AI modern belajar dari data. Dalam pembelajaran mesin, model mencari pola dari contoh. Kualitas data sangat penting: data yang bias atau buruk dapat menghasilkan keluaran yang keliru.</p><p>AI juga memiliki batas. Ia dapat membuat kesalahan, tidak selalu memahami konteks, dan tidak memiliki nilai atau tanggung jawab moral seperti manusia.</p>"
      ],
      [
        "Manfaat dan Risiko",
        "<p>AI dapat membantu di bidang kesehatan, pendidikan, pertanian, dan akses informasi. Namun ada risiko seperti privasi data, bias algoritma, disinformasi, dan ketergantungan berlebihan.</p><p>Penggunaan AI yang baik memerlukan transparansi, pengawasan manusia, dan literasi digital. Teknologi harus melayani manusia, bukan sebaliknya.</p>"
      ],
      [
        "Pertanyaan Refleksi",
        "<p>Di mana Anda melihat AI dalam kehidupan sehari-hari? Kapan keputusan manusia tidak boleh diserahkan sepenuhnya ke AI? Bagaimana cara memeriksa keluaran AI secara kritis?</p>"
      ]
    ]
  },
  {
    "title": "The Age of Invention: A Study Guide to Innovation",
    "author": "Holland Thompson (educational adaptation by Pustaka Namlah Team)",
    "year": 1921,
    "lang": "en",
    "cat": "Sains & Teknologi",
    "access": "public",
    "published": True,
    "desc": "An educational study guide based on Holland Thompson's public-domain The Age of Invention (1921). Explores innovation, patents, and technological change. Attribution: Holland Thompson, Public Domain.",
    "source": "Project Gutenberg - The Age of Invention",
    "source_url": "https://www.gutenberg.org/ebooks/12655",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Innovation in Context",
        "<p>The Age of Invention by Holland Thompson (1921) is a public-domain account of technological development, especially in the United States. It highlights inventors, industries, and the systems that support innovation.</p><p>This guide helps readers see invention not as isolated genius, but as a social process shaped by institutions, materials, and needs.</p>"
      ],
      [
        "Inventions and Impact",
        "<p>Technological changes in communication, transport, and manufacturing transformed daily life. Inventions created new possibilities but also disrupted old ways of working.</p><p>Understanding impact means asking who benefits, who adapts, and what new problems emerge. Every major technology brings trade-offs.</p>"
      ],
      [
        "Systems of Innovation",
        "<p>Patents, workshops, capital, and collaboration all influence innovation. An idea becomes useful when it can be built, tested, shared, and maintained.</p><p>This perspective is useful for modern learners: creativity matters, but so do process, teamwork, and ethical responsibility.</p>"
      ],
      [
        "Study Questions",
        "<p>Why is invention a social process rather than only individual brilliance? How can a new technology create both opportunity and disruption? What lessons from early invention history apply to digital innovation today?</p>"
      ]
    ]
  },
  {
    "title": "Dasar Keamanan Digital untuk Semua",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Sains & Teknologi",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif terbuka tentang keamanan digital: kata sandi, privasi, penipuan daring, dan kebiasaan aman. Kompilasi asli. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Mengapa Keamanan Digital Penting",
        "<p>Kehidupan modern banyak bergantung pada akun daring, pesan, dan data pribadi. Keamanan digital bukan hanya urusan ahli teknologi; ini keterampilan dasar untuk semua orang.</p><p>Risiko umum meliputi kata sandi lemah, penipuan phishing, malware, dan berbagi data berlebihan. Kesadaran adalah langkah pertama perlindungan.</p>"
      ],
      [
        "Kebiasaan Aman",
        "<p>Gunakan kata sandi kuat dan berbeda untuk akun penting. Aktifkan autentikasi dua faktor bila tersedia. Waspadai tautan atau pesan yang mendesak Anda bertindak cepat.</p><p>Perbarui perangkat secara berkala karena pembaruan sering menutup celah keamanan. Cadangkan data penting agar tidak hilang saat terjadi masalah.</p>"
      ],
      [
        "Privasi dan Jejak Digital",
        "<p>Setiap aktivitas daring meninggalkan jejak. Pikirkan sebelum membagikan informasi pribadi seperti alamat, nomor identitas, atau lokasi real-time.</p><p>Privasi bukan berarti menyembunyikan sesuatu yang salah. Ini tentang mengendalikan informasi Anda dan mengurangi risiko penyalahgunaan.</p>"
      ],
      [
        "Checklist Praktis",
        "<p>Periksa kekuatan kata sandi utama Anda. Tinjau izin aplikasi di ponsel. Kenali tanda pesan penipuan. Bicarakan keamanan digital dengan keluarga atau teman agar perlindungan menjadi kebiasaan bersama.</p>"
      ]
    ]
  },
  {
    "title": "Nature Study: A Beginner's Guide to Scientific Observation",
    "author": "Anna Botsford Comstock (educational adaptation by Pustaka Namlah Team)",
    "year": 1911,
    "lang": "en",
    "cat": "Sains & Teknologi",
    "access": "public",
    "published": True,
    "desc": "An educational beginner's guide inspired by Anna Botsford Comstock's public-domain Handbook of Nature Study (1911). Focuses on observation, curiosity, and environmental learning. Attribution: Anna Botsford Comstock, Public Domain.",
    "source": "Project Gutenberg - Handbook of Nature Study context / Internet Archive PD",
    "source_url": "https://archive.org/details/handbookofnature002506mbp",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Observing Nature",
        "<p>Anna Botsford Comstock's Handbook of Nature Study (1911) is a public-domain classic in nature education. It encourages learners to observe plants, animals, weather, and landscapes carefully. This guide adapts its spirit for modern beginners.</p><p>Scientific observation begins with attention. Before explaining, we learn to notice patterns, changes, and details.</p>"
      ],
      [
        "Questions and Records",
        "<p>A nature journal is a simple but powerful tool. Sketching, noting dates, weather, and behavior helps transform curiosity into evidence. Good questions often matter more than quick answers.</p><p>Observation also teaches patience. Natural processes unfold over time, and repeated attention reveals what a single glance cannot.</p>"
      ],
      [
        "Care for the Environment",
        "<p>Studying nature can build respect for living systems. Understanding habitats, seasons, and interdependence supports responsible environmental choices.</p><p>Nature study is accessible: a backyard, park, schoolyard, or roadside tree can become a classroom. The key is curiosity and consistency.</p>"
      ],
      [
        "Activities",
        "<p>Choose one tree or plant to observe for a week. Record changes. Compare insects found in two nearby spots. Write three questions you cannot yet answer, then research them using reliable sources.</p>"
      ]
    ]
  },
  {
    "title": "The Imitation of Christ: A Practical Reflection Guide",
    "author": "Thomas à Kempis (educational adaptation by Pustaka Namlah Team)",
    "year": 1418,
    "lang": "en",
    "cat": "Agama & Spiritualitas",
    "access": "public",
    "published": True,
    "desc": "An educational reflection guide to Thomas à Kempis's public-domain devotional classic The Imitation of Christ. Focuses on humility, inner life, and practice. Attribution: Thomas à Kempis, Public Domain.",
    "source": "Project Gutenberg - The Imitation of Christ",
    "source_url": "https://www.gutenberg.org/ebooks/1653",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Background",
        "<p>The Imitation of Christ, traditionally attributed to Thomas à Kempis, is a late medieval devotional work in the public domain. It has been read across centuries for its focus on humility, simplicity, and inner spiritual discipline.</p><p>This guide presents the work as a historical spiritual text for educational reflection, respecting its Christian context while making its themes accessible to learners.</p>"
      ],
      [
        "Inner Life",
        "<p>A central message is the value of inward transformation over outward appearance. The text challenges readers to examine motives, pride, and distractions.</p><p>Its emphasis on quiet reflection invites a slower pace in a noisy world. Readers can engage with it as spiritual literature, even when approaching from different traditions.</p>"
      ],
      [
        "Practice and Humility",
        "<p>The work values practice: patience in difficulty, honesty in self-examination, and compassion in daily relations. Humility is presented not as self-hatred, but as truthful understanding of oneself.</p><p>For modern readers, the text raises questions about ambition, comparison, and the meaning of a good life.</p>"
      ],
      [
        "Reflection Questions",
        "<p>What practices help you cultivate inner calm? How does humility differ from low self-esteem? Which teachings from this text remain challenging in modern culture?</p>"
      ]
    ]
  },
  {
    "title": "Tao Te Ching: Panduan Kebijaksanaan Sederhana",
    "author": "Laozi (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": -400,
    "lang": "id",
    "cat": "Agama & Spiritualitas",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif atas Tao Te Ching karya Laozi, domain publik. Membahas kesederhanaan, keseimbangan, dan kepemimpinan bijak. Atribusi: Laozi, Public Domain.",
    "source": "Project Gutenberg - Tao Te Ching",
    "source_url": "https://www.gutenberg.org/ebooks/216",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Mengenal Tao Te Ching",
        "<p>Tao Te Ching adalah teks klasik Tiongkok yang dikaitkan dengan Laozi. Karya domain publik ini berisi puisi-puisi pendek yang padat makna tentang Tao (Jalan), kebajikan, dan cara hidup selaras.</p><p>Teks ini sering terbuka untuk banyak tafsir. Panduan ini menyajikan tema-tema utama secara sederhana untuk pembelajaran dan refleksi.</p>"
      ],
      [
        "Kesederhanaan dan Keseimbangan",
        "<p>Tao Te Ching menghargai kesederhanaan, kelembutan, dan keseimbangan. Air sering menjadi metafora: lembut tetapi mampu membentuk batu. Kekuatan tidak selalu tampil keras.</p><p>Gagasan ini mengajak pembaca meninjau ulang ambisi, ego, dan keinginan mengendalikan segalanya.</p>"
      ],
      [
        "Kepemimpinan dan Tindakan",
        "<p>Teks ini juga berbicara tentang kepemimpinan. Pemimpin yang bijak tidak selalu menonjolkan diri; ia menciptakan kondisi agar orang lain dapat tumbuh.</p><p>Konsep wu wei, atau tindakan tanpa paksaan berlebihan, mengingatkan bahwa waktu dan cara bertindak sangat penting.</p>"
      ],
      [
        "Refleksi",
        "<p>Apa arti sederhana dalam hidup yang kompleks? Kapan kelembutan bisa lebih efektif daripada kekerasan? Bagaimana prinsip Tao dapat diterapkan dalam belajar atau bekerja?</p>"
      ]
    ]
  },
  {
    "title": "The Bhagavad Gita: An Educational Study Guide",
    "author": "Vyasa (traditional attribution; educational adaptation by Pustaka Namlah Team)",
    "year": -200,
    "lang": "en",
    "cat": "Agama & Spiritualitas",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to the public-domain Bhagavad Gita, focusing on duty, ethics, and inner conflict. Attribution: traditional text, Public Domain.",
    "source": "Project Gutenberg - The Bhagavad-Gita",
    "source_url": "https://www.gutenberg.org/ebooks/2388",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Context",
        "<p>The Bhagavad Gita is part of the Indian epic Mahabharata and is in the public domain. It presents a dialogue between Arjuna and Krishna on the battlefield of Kurukshetra. The text addresses duty, doubt, action, and spiritual understanding.</p><p>This guide offers an educational overview for readers from diverse backgrounds, focusing on universal ethical questions.</p>"
      ],
      [
        "Duty and Dilemma",
        "<p>Arjuna faces a moral crisis: fighting in battle means confronting people he knows. His hesitation opens a deep conversation about responsibility, consequence, and inner conflict.</p><p>The Gita frames duty not as blind obedience, but as thoughtful engagement with one's role and values.</p>"
      ],
      [
        "Paths of Practice",
        "<p>The text discusses different paths, including disciplined action, knowledge, and devotion. These paths can be read as complementary ways of integrating ethics, understanding, and commitment.</p><p>A key theme is acting with care while not being consumed by attachment to outcomes. This idea can be applied to study, work, and service.</p>"
      ],
      [
        "Reflection",
        "<p>What does the Gita teach about making difficult decisions? How can one act responsibly without being paralyzed by fear of results? Which ideas feel universal, and which require cultural context?</p>"
      ]
    ]
  },
  {
    "title": "Hikmah dan Etika dalam Tradisi Kebijaksanaan Dunia",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Agama & Spiritualitas",
    "access": "public",
    "published": True,
    "desc": "Kompilasi edukatif terbuka tentang nilai-nilai etika lintas tradisi kebijaksanaan: kejujuran, kasih sayang, keadilan, dan kerendahan hati. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Nilai Bersama",
        "<p>Banyak tradisi kebijaksanaan di dunia menekankan nilai-nilai serupa: kejujuran, kasih sayang, keadilan, dan tanggung jawab. Perbedaan praktik dan konteks tetap ada, tetapi titik temu etis dapat menjadi dasar hidup bersama.</p><p>Buku ini bukan pengganti teks suci atau ajaran resmi agama mana pun. Ia adalah kompilasi edukatif untuk memperkenalkan nilai-nilai universal.</p>"
      ],
      [
        "Kejujuran dan Amanah",
        "<p>Kejujuran membangun kepercayaan dalam keluarga, sekolah, dan masyarakat. Amanah berarti memegang tanggung jawab dengan sungguh-sungguh, bahkan ketika tidak diawasi.</p><p>Nilai-nilai ini sederhana tetapi menantang. Praktiknya terlihat dalam hal kecil: menepati janji, mengakui kesalahan, dan tidak merugikan orang lain.</p>"
      ],
      [
        "Kasih Sayang dan Keadilan",
        "<p>Kasih sayang mendorong kita peduli pada penderitaan orang lain. Keadilan memastikan kepedulian itu tidak bias dan tidak mengabaikan hak. Keduanya perlu berjalan bersama.</p><p>Masyarakat yang sehat membutuhkan empati sekaligus prinsip. Tanpa keadilan, kasih sayang bisa tidak merata; tanpa kasih sayang, keadilan bisa terasa dingin.</p>"
      ],
      [
        "Refleksi Praktis",
        "<p>Nilai mana yang paling mudah Anda praktikkan? Nilai mana yang paling menantang? Bagaimana nilai etis dapat diterapkan dalam percakapan daring, sekolah, atau lingkungan kerja?</p>"
      ]
    ]
  },
  {
    "title": "The Seven Laws of Teaching: A Practical Education Guide",
    "author": "John Milton Gregory (educational adaptation by Pustaka Namlah Team)",
    "year": 1886,
    "lang": "en",
    "cat": "Pendidikan",
    "access": "public",
    "published": True,
    "desc": "An educational guide based on John Milton Gregory's public-domain The Seven Laws of Teaching (1886). Focuses on clear, practical teaching principles. Attribution: John Milton Gregory, Public Domain.",
    "source": "Project Gutenberg - The Seven Laws of Teaching",
    "source_url": "https://www.gutenberg.org/ebooks/58467",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Why Teaching Principles Matter",
        "<p>John Milton Gregory's The Seven Laws of Teaching (1886) is a public-domain classic on instruction. Despite its age, many of its principles remain useful: know the subject, engage the learner, and connect new ideas to prior knowledge.</p><p>This guide translates the core ideas into practical language for modern educators and learners.</p>"
      ],
      [
        "Teacher and Learner",
        "<p>Effective teaching begins with the teacher's understanding. A teacher cannot clarify what they do not understand. But knowledge alone is not enough; the teacher must also understand the learner's starting point.</p><p>Learning is active. Students learn best when they attend, think, and connect ideas, not when they passively receive information.</p>"
      ],
      [
        "Language and Review",
        "<p>Clear language matters. Teaching should bridge the known and the unknown using examples, analogies, and questions. Review strengthens memory and reveals gaps.</p><p>Good teaching is not performance; it is communication that leads to understanding and application.</p>"
      ],
      [
        "Classroom Application",
        "<p>Before teaching, ask: What do students already know? During teaching, ask: Can they explain it in their own words? After teaching, ask: Can they apply it? These simple checks reflect enduring principles.</p>"
      ]
    ]
  },
  {
    "title": "Mindstorms in Learning: A Guide to Active Education",
    "author": "Maria Montessori (educational adaptation by Pustaka Namlah Team)",
    "year": 1912,
    "lang": "en",
    "cat": "Pendidikan",
    "access": "public",
    "published": True,
    "desc": "An educational guide inspired by Maria Montessori's public-domain The Montessori Method (1912). Focuses on active learning, environment, and independence. Attribution: Maria Montessori, Public Domain.",
    "source": "Project Gutenberg - The Montessori Method",
    "source_url": "https://www.gutenberg.org/ebooks/39863",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Montessori's Vision",
        "<p>Maria Montessori's The Montessori Method (1912) is a public-domain work that changed how many educators think about children and learning. Montessori emphasized observation, prepared environments, and respect for the child's natural development.</p><p>This guide highlights key ideas for modern educators and parents, using original educational commentary.</p>"
      ],
      [
        "Prepared Environment",
        "<p>A prepared environment supports independence. Materials should be accessible, purposeful, and suited to the learner's stage. The teacher's role shifts from constant lecturer to careful guide.</p><p>This approach encourages concentration and self-direction. When learners can choose meaningful work, motivation often grows.</p>"
      ],
      [
        "Independence and Discipline",
        "<p>Montessori saw discipline not as imposed control but as something that develops through meaningful activity. Independence is built step by step: caring for materials, making choices, and completing tasks.</p><p>The lesson for modern education is clear: autonomy and structure can work together.</p>"
      ],
      [
        "Reflection",
        "<p>How can a classroom or home learning space be made more learner-centered? What balance between freedom and guidance works best? Which Montessori idea is most applicable outside early childhood education?</p>"
      ]
    ]
  },
  {
    "title": "Belajar Sepanjang Hayat: Panduan Praktis",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Pendidikan",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif terbuka tentang belajar sepanjang hayat: kebiasaan belajar, rasa ingin tahu, dan adaptasi keterampilan. Kompilasi asli. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Mengapa Belajar Terus",
        "<p>Dunia berubah cepat. Keterampilan yang relevan hari ini bisa berkembang atau tergantikan besok. Belajar sepanjang hayat membantu seseorang tetap adaptif, percaya diri, dan terbuka pada peluang baru.</p><p>Belajar tidak hanya terjadi di sekolah. Ia terjadi di tempat kerja, komunitas, keluarga, dan pengalaman sehari-hari.</p>"
      ],
      [
        "Kebiasaan Belajar",
        "<p>Kebiasaan kecil lebih kuat daripada niat besar yang jarang dilakukan. Membaca 20 menit sehari, mencatat hal baru, atau mempraktikkan keterampilan secara rutin dapat menghasilkan kemajuan nyata.</p><p>Refleksi juga penting: apa yang sudah dipahami, apa yang masih membingungkan, dan langkah apa yang perlu diambil berikutnya.</p>"
      ],
      [
        "Mengatasi Hambatan",
        "<p>Hambatan umum termasuk waktu, rasa takut gagal, dan perfeksionisme. Strategi yang membantu adalah memecah tujuan menjadi langkah kecil, mencari teman belajar, dan menerima kesalahan sebagai bagian dari proses.</p><p>Belajar sepanjang hayat bukan perlombaan. Ia adalah sikap untuk terus bertumbuh.</p>"
      ],
      [
        "Rencana Aksi",
        "<p>Pilih satu keterampilan yang ingin dipelajari selama 30 hari. Tentukan sumber belajar, jadwal sederhana, dan cara mengukur kemajuan. Rayakan proses, bukan hanya hasil akhir.</p>"
      ]
    ]
  },
  {
    "title": "How We Think: A Guide to Reflective Learning",
    "author": "John Dewey (educational adaptation by Pustaka Namlah Team)",
    "year": 1910,
    "lang": "en",
    "cat": "Pendidikan",
    "access": "public",
    "published": True,
    "desc": "An educational guide based on John Dewey's public-domain How We Think (1910). Covers reflective thinking, inquiry, and problem solving. Attribution: John Dewey, Public Domain.",
    "source": "Project Gutenberg - How We Think",
    "source_url": "https://www.gutenberg.org/ebooks/37423",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Reflective Thought",
        "<p>John Dewey's How We Think (1910) is a public-domain exploration of reflective thinking. Dewey argues that thinking is not just a stream of ideas, but an active process of dealing with uncertainty and solving problems.</p><p>This guide presents Dewey's ideas for students, teachers, and anyone interested in better reasoning.</p>"
      ],
      [
        "From Doubt to Inquiry",
        "<p>Reflective thinking begins with a felt difficulty: something does not fit, make sense, or work. Instead of jumping to conclusions, the thinker defines the problem and considers possible explanations.</p><p>This habit is valuable in science, civic life, and everyday decisions. It turns confusion into inquiry.</p>"
      ],
      [
        "Testing Ideas",
        "<p>Dewey emphasizes testing hypotheses. Ideas should be examined through evidence, reasoning, and consequences. Education should cultivate this habit, not only memorization.</p><p>A classroom that encourages questions, experiments, and discussion helps students become active thinkers.</p>"
      ],
      [
        "Practical Application",
        "<p>When facing a problem, try Dewey's sequence: identify the difficulty, define it clearly, propose solutions, reason through consequences, and test. Reflect afterward on what worked and why.</p>"
      ]
    ]
  },
  {
    "title": "Pendidikan Karakter di Rumah dan Sekolah",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Pendidikan",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif terbuka tentang pendidikan karakter: teladan, kebiasaan, dan kerja sama antara rumah dan sekolah. Kompilasi asli. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Karakter Itu Dipelajari",
        "<p>Karakter tidak terbentuk secara instan. Ia tumbuh melalui teladan, kebiasaan, percakapan, dan pengalaman. Rumah dan sekolah memiliki peran yang saling melengkapi dalam membentuk karakter anak.</p><p>Pendidikan karakter bukan sekadar nasihat. Ia harus terlihat dalam praktik sehari-hari.</p>"
      ],
      [
        "Teladan dan Kebiasaan",
        "<p>Anak belajar banyak dari apa yang mereka lihat. Orang dewasa yang jujur, menghargai waktu, dan memperlakukan orang lain dengan hormat memberi pelajaran kuat tanpa banyak kata.</p><p>Kebiasaan kecil seperti merapikan barang, meminta maaf, dan membantu orang lain membangun fondasi karakter.</p>"
      ],
      [
        "Kerja Sama Rumah-Sekolah",
        "<p>Ketika rumah dan sekolah memiliki nilai yang selaras, anak mendapat pesan yang konsisten. Komunikasi yang baik antara guru dan orang tua membantu menangani tantangan dengan lebih adil dan efektif.</p><p>Pendidikan karakter juga perlu ruang dialog, bukan hanya aturan satu arah.</p>"
      ],
      [
        "Refleksi",
        "<p>Nilai karakter apa yang paling penting dalam keluarga Anda? Bagaimana sekolah dapat mendukungnya? Apa kebiasaan kecil yang bisa dimulai minggu ini?</p>"
      ]
    ]
  },
  {
    "title": "The Expression of the Emotions: A Psychology Study Guide",
    "author": "Charles Darwin (educational adaptation by Pustaka Namlah Team)",
    "year": 1872,
    "lang": "en",
    "cat": "Psikologi",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Charles Darwin's public-domain The Expression of the Emotions in Man and Animals (1872). Explores emotion, behavior, and observation. Attribution: Charles Darwin, Public Domain.",
    "source": "Project Gutenberg - The Expression of the Emotions in Man and Animals",
    "source_url": "https://www.gutenberg.org/ebooks/1227",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Darwin on Emotion",
        "<p>Charles Darwin's The Expression of the Emotions in Man and Animals (1872) is a public-domain work that examines how emotions are expressed through facial movement, posture, and behavior. Darwin approached emotion as part of natural history.</p><p>This guide introduces the work's ideas while noting that modern psychology has developed more nuanced methods and theories.</p>"
      ],
      [
        "Observation and Expression",
        "<p>Darwin collected observations across cultures, ages, and even species. He was interested in whether some expressions have shared roots. His work helped open scientific discussion of emotional expression.</p><p>For learners, the key lesson is methodological: careful observation can reveal patterns, but interpretation requires caution.</p>"
      ],
      [
        "Modern Perspective",
        "<p>Today, psychologists study emotion through neuroscience, culture, cognition, and social context. Darwin's work is historically important, but not the final word.</p><p>Reading it critically teaches a valuable skill: appreciating foundational science while recognizing how knowledge evolves.</p>"
      ],
      [
        "Discussion",
        "<p>How do emotions appear in body language? What are limits of interpreting facial expressions? How has science changed since Darwin's time, and why is that change healthy?</p>"
      ]
    ]
  },
  {
    "title": "Psikologi Motivasi: Panduan Belajar dan Bertindak",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Psikologi",
    "access": "public",
    "published": True,
    "desc": "Buku edukatif terbuka tentang motivasi intrinsik, tujuan, dan kebiasaan tindakan. Kompilasi asli. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Apa Itu Motivasi",
        "<p>Motivasi adalah dorongan yang membantu seseorang memulai, mempertahankan, dan menyelesaikan tindakan. Motivasi bisa datang dari dalam (intrinsik), seperti rasa ingin tahu, atau dari luar (ekstrinsik), seperti hadiah dan pengakuan.</p><p>Keduanya bisa berguna, tetapi motivasi intrinsik sering lebih bertahan lama karena terhubung dengan makna pribadi.</p>"
      ],
      [
        "Tujuan dan Harapan",
        "<p>Tujuan yang jelas membantu arah, tetapi tujuan yang terlalu besar bisa membuat lumpuh. Memecah tujuan menjadi langkah kecil membuat kemajuan terasa mungkin.</p><p>Harapan juga penting: seseorang perlu merasa bahwa usaha akan membawa hasil. Dukungan, umpan balik, dan pengalaman berhasil kecil dapat meningkatkan harapan.</p>"
      ],
      [
        "Kebiasaan dan Lingkungan",
        "<p>Motivasi naik turun. Karena itu, sistem dan kebiasaan penting. Lingkungan yang mendukung—meja belajar rapi, waktu khusus, pengingat—mengurangi hambatan untuk bertindak.</p><p>Ketika motivasi rendah, fokus pada langkah terkecil yang bisa dilakukan sekarang. Tindakan kecil sering memicu kembali momentum.</p>"
      ],
      [
        "Refleksi",
        "<p>Apa yang membuat Anda paling termotivasi belajar? Apakah motivasi itu datang dari dalam atau luar? Rancang satu kebiasaan kecil yang mendukung tujuan Anda minggu ini.</p>"
      ]
    ]
  },
  {
    "title": "Psychology of Habit and Will: A Classic Study Guide",
    "author": "William James (educational adaptation by Pustaka Namlah Team)",
    "year": 1890,
    "lang": "en",
    "cat": "Psikologi",
    "access": "public",
    "published": True,
    "desc": "An educational guide to habit and will themes from William James's public-domain Principles of Psychology (1890). Attribution: William James, Public Domain.",
    "source": "Project Gutenberg - The Principles of Psychology, Vol. 1",
    "source_url": "https://www.gutenberg.org/ebooks/57628",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "James on Habit",
        "<p>William James, in The Principles of Psychology (1890), wrote influentially about habit. For James, habit simplifies life by making actions more automatic, freeing attention for new challenges. The work is in the public domain.</p><p>This guide summarizes key ideas in an educational format for modern readers.</p>"
      ],
      [
        "Habit Formation",
        "<p>Habits form through repetition in stable contexts. What we repeatedly do shapes how easily we do it again. This can be empowering when habits are constructive, but costly when habits are harmful.</p><p>James emphasized starting strong and maintaining consistency. Early repetitions matter because they set the path of behavior.</p>"
      ],
      [
        "Will and Attention",
        "<p>Will is not magical force; it involves directing attention and choosing action, especially when competing impulses exist. Building good habits reduces the burden on willpower.</p><p>This insight connects psychology to daily life: design routines that make good choices easier.</p>"
      ],
      [
        "Reflection",
        "<p>Which habit saves your energy each day? Which habit costs you energy? How can you redesign your environment to support a better routine?</p>"
      ]
    ]
  },
  {
    "title": "Kecerdasan Sosial: Memahami Orang Lain",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Psikologi",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif terbuka tentang kecerdasan sosial: empati, komunikasi, dan membaca situasi sosial. Kompilasi asli. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Apa Itu Kecerdasan Sosial",
        "<p>Kecerdasan sosial adalah kemampuan memahami orang lain, membaca situasi, dan merespons dengan tepat. Ini bukan manipulasi, melainkan keterampilan untuk berhubungan secara sehat dan efektif.</p><p>Keterampilan ini penting di sekolah, keluarga, dan tempat kerja. Ia membantu mengurangi konflik dan membangun kerja sama.</p>"
      ],
      [
        "Empati dan Mendengar",
        "<p>Empati dimulai dengan mendengar sungguh-sungguh. Sering kali kita mendengar untuk membalas, bukan untuk memahami. Mendengar aktif berarti memperhatikan kata, emosi, dan konteks.</p><p>Empati tidak selalu berarti setuju. Kita bisa memahami perasaan orang lain sambil tetap memiliki pandangan berbeda.</p>"
      ],
      [
        "Batas dan Komunikasi",
        "<p>Kecerdasan sosial juga mencakup menetapkan batas. Bersikap baik tidak berarti selalu berkata ya. Komunikasi yang jelas dan hormat melindungi diri sendiri dan orang lain.</p><p>Membaca situasi sosial membutuhkan latihan: memperhatikan waktu, tempat, hubungan, dan budaya.</p>"
      ],
      [
        "Latihan",
        "<p>Dalam percakapan berikutnya, coba ringkas apa yang lawan bicara katakan sebelum merespons. Perhatikan apakah respons Anda menjadi lebih tepat. Refleksikan situasi sosial yang sulit dan apa yang bisa dipelajari.</p>"
      ]
    ]
  },
  {
    "title": "The Crowd and Public Opinion: A Study Guide",
    "author": "Gustave Le Bon (educational adaptation by Pustaka Namlah Team)",
    "year": 1895,
    "lang": "en",
    "cat": "Psikologi",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Gustave Le Bon's public-domain The Crowd (1895). Examines group behavior with critical historical perspective. Attribution: Gustave Le Bon, Public Domain.",
    "source": "Project Gutenberg - The Crowd",
    "source_url": "https://www.gutenberg.org/ebooks/445",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Historical Context",
        "<p>Gustave Le Bon's The Crowd (1895) is a public-domain work that influenced early discussions of crowd psychology. It attempted to describe how individuals behave differently in groups. The text is historically important but also controversial.</p><p>This guide treats it as a historical document to be read critically, not as a definitive modern scientific authority.</p>"
      ],
      [
        "Group Behavior",
        "<p>Le Bon observed that crowds can amplify emotion, simplify ideas, and create strong group identity. These observations remain relevant for understanding rallies, online mobs, and viral movements.</p><p>However, modern psychology recognizes more complexity: crowds can also be cooperative, prosocial, and rational in certain contexts.</p>"
      ],
      [
        "Critical Reading",
        "<p>Readers should note the limitations of Le Bon's era, including overgeneralization and bias. Critical reading means separating useful observations from unsupported claims.</p><p>The value of this text today lies partly in learning how social theories evolve and why evidence matters.</p>"
      ],
      [
        "Discussion",
        "<p>What behaviors change when people are in groups? How do social media platforms create crowd-like dynamics? Why is critical reading important when studying older psychological texts?</p>"
      ]
    ]
  },
  {
    "title": "The Wealth of Nations: A Beginner's Study Guide",
    "author": "Adam Smith (educational adaptation by Pustaka Namlah Team)",
    "year": 1776,
    "lang": "en",
    "cat": "Bisnis & Ekonomi",
    "access": "public",
    "published": True,
    "desc": "An educational beginner's guide to Adam Smith's public-domain The Wealth of Nations (1776). Covers division of labor, markets, and productivity. Attribution: Adam Smith, Public Domain.",
    "source": "Project Gutenberg - An Inquiry into the Nature and Causes of the Wealth of Nations",
    "source_url": "https://www.gutenberg.org/ebooks/3300",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Adam Smith's Context",
        "<p>Adam Smith published The Wealth of Nations in 1776, a foundational public-domain work in economics. Smith examined how nations create prosperity, focusing on labor, markets, and institutions.</p><p>This beginner's guide summarizes selected ideas for educational use, encouraging readers to explore the original text for depth.</p>"
      ],
      [
        "Division of Labor",
        "<p>Smith famously described the division of labor through pin-making. When tasks are specialized, productivity can increase. Specialization supports skill, speed, and innovation.</p><p>However, specialization also raises questions about worker well-being and education, reminding us that economic efficiency is not the only value.</p>"
      ],
      [
        "Markets and Exchange",
        "<p>Smith explored how individuals pursuing their interests can, under certain conditions, contribute to broader economic outcomes. But he also recognized the need for institutions, justice, and public goods.</p><p>Reading Smith carefully avoids caricature: he was not simply 'pro-market' in a simplistic sense, but attentive to moral and social foundations.</p>"
      ],
      [
        "Study Questions",
        "<p>How does division of labor increase productivity? What institutions are needed for markets to function fairly? Which Smith ideas are still visible in today's economy?</p>"
      ]
    ]
  },
  {
    "title": "Pengantar Literasi Keuangan Keluarga",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Bisnis & Ekonomi",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif terbuka tentang literasi keuangan keluarga: anggaran, tabungan, utang, dan tujuan keuangan. Kompilasi asli. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Mengapa Literasi Keuangan",
        "<p>Literasi keuangan membantu keluarga membuat keputusan yang lebih tenang dan terencana. Ini bukan tentang menjadi kaya cepat, tetapi tentang mengelola sumber daya dengan bijak.</p><p>Memahami pemasukan, pengeluaran, dan prioritas dapat mengurangi stres dan meningkatkan ketahanan menghadapi keadaan darurat.</p>"
      ],
      [
        "Anggaran dan Tabungan",
        "<p>Anggaran sederhana dimulai dari mencatat pemasukan dan pengeluaran. Bedakan kebutuhan, keinginan, dan kewajiban. Tabungan sebaiknya diperlakukan sebagai pos penting, bukan sisa.</p><p>Dana darurat membantu keluarga menghadapi kejadian tak terduga tanpa langsung berutang.</p>"
      ],
      [
        "Utang dan Risiko",
        "<p>Utang bisa berguna, tetapi juga berbahaya jika tidak dikelola. Pahami bunga, jangka waktu, dan kemampuan bayar sebelum mengambil utang. Hindari keputusan finansial karena tekanan atau janji hasil instan.</p><p>Komunikasi terbuka dalam keluarga penting agar keputusan keuangan tidak menjadi sumber konflik tersembunyi.</p>"
      ],
      [
        "Rencana Keluarga",
        "<p>Buat tujuan keuangan bersama: pendidikan, kesehatan, atau usaha kecil. Tinjau anggaran secara berkala. Langkah kecil yang konsisten lebih kuat daripada rencana besar yang tidak dijalankan.</p>"
      ]
    ]
  },
  {
    "title": "Poor Richard's Almanack: Practical Wisdom for Work and Money",
    "author": "Benjamin Franklin (educational adaptation by Pustaka Namlah Team)",
    "year": 1732,
    "lang": "en",
    "cat": "Bisnis & Ekonomi",
    "access": "public",
    "published": True,
    "desc": "An educational guide based on Benjamin Franklin's public-domain Poor Richard's Almanack. Focuses on thrift, diligence, and practical judgment. Attribution: Benjamin Franklin, Public Domain.",
    "source": "Project Gutenberg - The Way to Wealth",
    "source_url": "https://www.gutenberg.org/ebooks/43855",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Franklin's Practical Wisdom",
        "<p>Benjamin Franklin's Poor Richard sayings, many collected in The Way to Wealth, are in the public domain. They offer practical maxims about work, time, and money. While brief, they reflect a culture of diligence and frugality.</p><p>This guide explores their lessons while encouraging modern readers to balance thrift with well-being and social responsibility.</p>"
      ],
      [
        "Time and Diligence",
        "<p>Franklin treated time as a valuable resource. His advice emphasizes planning, effort, and avoiding waste. For students and workers, the message is about consistency rather than hustle at all costs.</p><p>Productivity becomes meaningful when connected to purpose, not just busyness.</p>"
      ],
      [
        "Money and Moderation",
        "<p>Franklin's maxims warn against unnecessary debt and careless spending. Saving and prudence create options. Yet modern readers should also consider structural factors: not all financial outcomes come from individual habits alone.</p><p>A balanced reading values personal responsibility while recognizing social context.</p>"
      ],
      [
        "Reflection",
        "<p>Which Franklin maxim still feels useful? Which needs updating for modern life? How can thrift coexist with generosity and fairness?</p>"
      ]
    ]
  },
  {
    "title": "Etika Bisnis dan Kepercayaan Pelanggan",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Bisnis & Ekonomi",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif terbuka tentang etika bisnis, transparansi, dan kepercayaan pelanggan. Kompilasi asli. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Etika dalam Bisnis",
        "<p>Etika bisnis adalah penerapan nilai kejujuran, keadilan, dan tanggung jawab dalam kegiatan usaha. Keuntungan penting, tetapi cara memperolehnya menentukan keberlanjutan bisnis.</p><p>Kepercayaan pelanggan dibangun perlahan dan bisa hilang cepat. Etika bukan hiasan, melainkan fondasi.</p>"
      ],
      [
        "Transparansi dan Keadilan",
        "<p>Transparansi berarti memberi informasi yang jujur tentang produk, harga, dan risiko. Keadilan mencakup perlakuan yang layak bagi pelanggan, karyawan, dan mitra.</p><p>Praktik yang menyesatkan mungkin memberi untung jangka pendek, tetapi merusak reputasi jangka panjang.</p>"
      ],
      [
        "Tanggung Jawab Sosial",
        "<p>Bisnis beroperasi dalam masyarakat. Keputusan usaha memengaruhi lingkungan, tenaga kerja, dan komunitas. Tanggung jawab sosial bukan sekadar donasi, tetapi cara kerja yang menghormati dampak.</p><p>Usaha kecil pun dapat menerapkan etika: membayar tepat waktu, menjaga kualitas, dan berkomunikasi jujur.</p>"
      ],
      [
        "Studi Kasus Refleksi",
        "<p>Bayangkan sebuah usaha menemukan cacat pada produknya. Apa pilihan etisnya? Apa risiko jangka pendek dan manfaat jangka panjang dari bersikap transparan?</p>"
      ]
    ]
  },
  {
    "title": "Principles of Economics: An Introductory Study Guide",
    "author": "Alfred Marshall (educational adaptation by Pustaka Namlah Team)",
    "year": 1890,
    "lang": "en",
    "cat": "Bisnis & Ekonomi",
    "access": "public",
    "published": True,
    "desc": "An introductory educational guide based on Alfred Marshall's public-domain Principles of Economics (1890). Covers supply, demand, and marginal thinking. Attribution: Alfred Marshall, Public Domain.",
    "source": "Internet Archive - Principles of Economics",
    "source_url": "https://archive.org/details/principlesofecon00marsrich",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Marshall's Contribution",
        "<p>Alfred Marshall's Principles of Economics (1890) is a public-domain classic that helped shape modern economic thinking. Marshall introduced concepts and diagrams that made economics more accessible to students.</p><p>This guide focuses on foundational ideas for beginners.</p>"
      ],
      [
        "Supply and Demand",
        "<p>Supply and demand describe how prices and quantities interact in markets. Demand reflects willingness to buy; supply reflects willingness to produce and sell. Prices can signal scarcity and preferences.</p><p>Real markets are messier than simple diagrams, but the model provides a useful starting point.</p>"
      ],
      [
        "Marginal Thinking",
        "<p>Marginal thinking asks: what is the benefit or cost of one more unit? This helps explain decisions by consumers and firms. It also teaches a general decision skill: evaluate trade-offs at the margin.</p><p>Economics is not only about money; it is about choices under constraints.</p>"
      ],
      [
        "Study Questions",
        "<p>How does a price change affect buyers and sellers? What does marginal cost mean in everyday decisions? Where do simple economic models fail to capture reality?</p>"
      ]
    ]
  },
  {
    "title": "The Jungle Book: Panduan Petualangan dan Kebijaksanaan",
    "author": "Rudyard Kipling (adaptasi edukatif oleh Tim Pustaka Namlah)",
    "year": 1894,
    "lang": "id",
    "cat": "Anak & Remaja",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif berdasarkan The Jungle Book karya Rudyard Kipling (1894), domain publik. Membahas keberanian, persahabatan, dan belajar dari alam. Atribusi: Rudyard Kipling, Public Domain.",
    "source": "Project Gutenberg - The Jungle Book",
    "source_url": "https://www.gutenberg.org/ebooks/236",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Dunia Hutan",
        "<p>The Jungle Book karya Rudyard Kipling terbit pada 1894 dan berada dalam domain publik. Cerita-ceritanya mengikuti Mowgli, anak manusia yang dibesarkan di hutan, serta berbagai tokoh hewan dengan kepribadian khas.</p><p>Panduan ini membantu pembaca muda memahami nilai-nilai cerita, sambil mengingat bahwa karya ini lahir dari konteks zaman yang berbeda.</p>"
      ],
      [
        "Tokoh dan Pelajaran",
        "<p>Baloo mengajarkan pengetahuan dan keceriaan, Bagheera mengajarkan kewaspadaan, dan Akela menunjukkan kepemimpinan kawanan. Setiap tokoh memberi pelajaran berbeda tentang hidup bersama.</p><p>Mowgli belajar bahwa menjadi kuat bukan hanya soal fisik, tetapi juga soal belajar, mendengar, dan membuat keputusan yang bertanggung jawab.</p>"
      ],
      [
        "Persahabatan dan Tanggung Jawab",
        "<p>Cerita-cerita ini menekankan pentingnya komunitas. Hukum hutan dalam kisah bukan sekadar aturan keras, tetapi cara menjaga keseimbangan dan keselamatan bersama.</p><p>Bagi pembaca muda, kisah ini dapat memicu diskusi tentang persahabatan, keberanian, dan rasa hormat pada alam.</p>"
      ],
      [
        "Aktivitas",
        "<p>Tokoh hewan mana yang paling kamu suka? Apa pelajaran yang dia berikan? Coba tulis cerita pendek tentang kerja sama antara manusia dan alam di lingkunganmu.</p>"
      ]
    ]
  },
  {
    "title": "Heidi: A Study Guide to Friendship and Nature",
    "author": "Johanna Spyri (educational adaptation by Pustaka Namlah Team)",
    "year": 1881,
    "lang": "en",
    "cat": "Anak & Remaja",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Johanna Spyri's public-domain novel Heidi (1881). Explores friendship, nature, and kindness. Attribution: Johanna Spyri, Public Domain.",
    "source": "Project Gutenberg - Heidi",
    "source_url": "https://www.gutenberg.org/ebooks/1448",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Heidi's World",
        "<p>Heidi, written by Johanna Spyri and published in 1881, is a beloved public-domain children's novel. It tells the story of a young girl who goes to live with her grandfather in the Swiss Alps.</p><p>The mountain setting is more than scenery. It shapes Heidi's joy, health, and sense of belonging. This guide highlights lessons for young readers.</p>"
      ],
      [
        "Friendship and Care",
        "<p>Heidi's friendship with Clara shows how kindness and patience can support others through difficulty. The story values empathy without making characters one-dimensional.</p><p>Heidi also learns to navigate different environments—from the free mountains to the structured city household—while keeping her warmth and honesty.</p>"
      ],
      [
        "Nature and Well-Being",
        "<p>The novel connects nature with emotional and physical well-being. Fresh air, movement, and simple routines contribute to healing and happiness.</p><p>For modern readers, Heidi offers a gentle reminder to balance screens and schedules with time outdoors and meaningful relationships.</p>"
      ],
      [
        "Activities",
        "<p>Describe a place in nature that makes you feel calm. How does Heidi help Clara? Write a short paragraph about a friend who changed your day for the better.</p>"
      ]
    ]
  },
  {
    "title": "Petualangan Sains Si Kecil: Eksperimen Aman di Rumah",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Anak & Remaja",
    "access": "public",
    "published": True,
    "desc": "Buku edukatif terbuka untuk anak dan remaja tentang eksperimen sains sederhana dan aman di rumah. Kompilasi asli. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Sains Itu Seru",
        "<p>Sains bukan hanya di laboratorium. Banyak hal di rumah bisa menjadi tempat belajar: air, es, bayangan, tanaman, dan benda sederhana. Yang penting adalah rasa ingin tahu dan keamanan.</p><p>Buku ini mengajak anak dan remaja mencoba pengamatan sederhana dengan bantuan orang dewasa bila diperlukan.</p>"
      ],
      [
        "Mengamati seperti Ilmuwan",
        "<p>Ilmuwan mulai dengan pertanyaan. Apa yang terjadi jika es diletakkan di tempat hangat? Mengapa bayangan berubah panjang? Catat dugaan, amati hasil, dan bandingkan.</p><p>Tidak masalah jika dugaan salah. Kesalahan adalah bagian dari belajar.</p>"
      ],
      [
        "Eksperimen Aman",
        "<p>Gunakan bahan aman seperti air, kertas, daun, dan senter. Jangan mencampur bahan kimia rumah tangga. Mintalah bantuan orang dewasa saat menggunakan alat panas atau tajam.</p><p>Keamanan adalah bagian dari sains yang baik. Ilmuwan hebat juga bekerja dengan hati-hati.</p>"
      ],
      [
        "Jurnal Sains",
        "<p>Buat jurnal sains kecil. Tulis tanggal, pertanyaan, bahan, langkah, hasil, dan apa yang kamu pelajari. Setelah beberapa minggu, lihat kembali: pertanyaan apa yang paling menarik?</p>"
      ]
    ]
  },
  {
    "title": "A Little Princess: A Guide to Kindness and Courage",
    "author": "Frances Hodgson Burnett (educational adaptation by Pustaka Namlah Team)",
    "year": 1905,
    "lang": "en",
    "cat": "Anak & Remaja",
    "access": "public",
    "published": True,
    "desc": "An educational study guide to Frances Hodgson Burnett's public-domain A Little Princess (1905). Focuses on kindness, resilience, and imagination. Attribution: Frances Hodgson Burnett, Public Domain.",
    "source": "Project Gutenberg - A Little Princess",
    "source_url": "https://www.gutenberg.org/ebooks/146",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Story Overview",
        "<p>A Little Princess by Frances Hodgson Burnett (1905) is a public-domain children's novel about Sara Crewe, a girl whose life changes dramatically when she loses her wealth and status. Despite hardship, Sara tries to hold on to kindness and imagination.</p><p>This guide helps young readers explore the story's values and challenges.</p>"
      ],
      [
        "Character and Resilience",
        "<p>Sara's resilience does not mean she never suffers. She feels hunger, loneliness, and injustice. Her strength comes from dignity, empathy, and the stories she uses to make sense of hardship.</p><p>The novel also shows how power can be misused, especially through Miss Minchin's treatment of vulnerable children.</p>"
      ],
      [
        "Kindness as Strength",
        "<p>Sara treats others with respect even when her circumstances change. The story suggests that character is not defined by wealth or status.</p><p>For young readers, this can spark discussion about bullying, fairness, and how to remain kind in difficult situations.</p>"
      ],
      [
        "Discussion",
        "<p>What makes Sara strong? How does imagination help her? If you were Sara's friend, how would you support her? What does the story teach about true worth?</p>"
      ]
    ]
  },
  {
    "title": "Cerita Kepahlawanan Ramah Anak dari Nusantara",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Anak & Remaja",
    "access": "public",
    "published": True,
    "desc": "Kompilasi edukatif asli cerita kepahlawanan ramah anak yang terinspirasi nilai-nilai Nusantara: keberanian, kejujuran, dan gotong royong. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Pahlawan Sehari-hari",
        "<p>Pahlawan tidak selalu memakai jubah atau memegang senjata. Dalam kehidupan sehari-hari, pahlawan bisa berarti anak yang berani berkata jujur, membantu teman, atau menjaga lingkungan.</p><p>Buku ini berisi cerita-cerita edukatif asli yang terinspirasi nilai-nilai Nusantara seperti gotong royong, hormat, dan keberanian.</p>"
      ],
      [
        "Keberanian dan Kejujuran",
        "<p>Keberanian bukan berarti tidak takut. Keberanian berarti melakukan hal yang benar meski merasa takut. Kejujuran sering membutuhkan keberanian seperti itu.</p><p>Dalam cerita, tokoh-tokoh muda belajar bahwa mengakui kesalahan dapat membuka jalan perbaikan dan kepercayaan.</p>"
      ],
      [
        "Gotong Royong",
        "<p>Gotong royong mengajarkan bahwa masalah besar bisa dihadapi bersama. Ketika setiap orang memberi kontribusi kecil, hasilnya bisa besar.</p><p>Cerita-cerita ini mengajak pembaca melihat kekuatan kerja sama, bukan hanya kehebatan individu.</p>"
      ],
      [
        "Ayo Berdiskusi",
        "<p>Siapa pahlawan dalam kehidupanmu? Apa tindakan kecil yang bisa kamu lakukan untuk membantu orang lain hari ini? Nilai apa yang paling kamu sukai dari cerita-cerita ini?</p>"
      ]
    ]
  },
  {
    "title": "Panduan Tidur Sehat untuk Pelajar",
    "author": "Tim Pustaka Namlah (kompilasi edukatif asli)",
    "year": 2026,
    "lang": "id",
    "cat": "Kesehatan",
    "access": "public",
    "published": True,
    "desc": "Panduan edukatif terbuka tentang tidur sehat untuk pelajar: rutinitas, kebiasaan, dan lingkungan tidur. Bukan nasihat medis. Atribusi: Pustaka Namlah, CC BY 4.0.",
    "source": "Original educational compilation by Pustaka Namlah",
    "source_url": "https://namlah.org/",
    "license": "Educational Open Content / CC BY 4.0 (original compilation)",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "chapters": [
      [
        "Mengapa Tidur Penting",
        "<p>Tidur membantu tubuh dan otak memulihkan energi. Bagi pelajar, tidur yang cukup mendukung konsentrasi, memori, suasana hati, dan kesehatan umum. Kurang tidur dapat membuat belajar terasa lebih berat.</p><p>Panduan ini bersifat edukatif umum, bukan nasihat medis. Masalah tidur yang berat atau berkepanjangan sebaiknya dikonsultasikan dengan tenaga kesehatan.</p>"
      ],
      [
        "Rutinitas Tidur",
        "<p>Rutinitas yang konsisten membantu jam biologis tubuh. Cobalah tidur dan bangun pada waktu yang relatif sama, termasuk akhir pekan. Kurangi layar terang sebelum tidur jika memungkinkan.</p><p>Kegiatan menenangkan seperti membaca buku fisik, merapikan tas, atau napas pelan dapat memberi sinyal bahwa waktu istirahat tiba.</p>"
      ],
      [
        "Lingkungan dan Kebiasaan",
        "<p>Kamar yang tenang, gelap, dan nyaman mendukung kualitas tidur. Hindari kafein berlebihan menjelang malam. Olahraga teratur membantu, tetapi aktivitas berat terlalu dekat dengan waktu tidur dapat mengganggu sebagian orang.</p><p>Tidur sehat bukan tentang sempurna setiap malam, melainkan membangun kebiasaan yang mendukung dalam jangka panjang.</p>"
      ],
      [
        "Rencana Sederhana",
        "<p>Pilih satu kebiasaan tidur yang ingin diperbaiki minggu ini. Catat jam tidur selama tiga hari. Evaluasi apa yang membantu dan apa yang mengganggu. Perubahan kecil yang konsisten lebih efektif daripada target besar yang sulit dijaga.</p>"
      ]
    ]
  }
]
