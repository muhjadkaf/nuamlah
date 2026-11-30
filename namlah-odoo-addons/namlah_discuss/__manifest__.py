{
    'name': 'Namlah Discuss',
    'version': '20.0.5.6.0',
    'category': 'Discuss',
    'summary': 'Komunitas Namlah di atas Odoo Discuss (channel koloni, Kabar, Forum Q&A, CS Namlah (AI)) + Komunitas tabbed: Kabar | Artikel | Channel | Pesan',
    'description': """
Namlah Discuss — forum & obrolan komunitas Namlah di atas Odoo Discuss (mail).

* Kategori "Komunitas Namlah" berisi channel: Semua Koloni (publik), Kabar Koloni
  (announcement, read-only — hanya admin/owner yang bisa posting), Forum Q&A,
  dan channel per koloni (Kaliwates, LocalPilot).
* Menu **Discuss → Komunitas** (`/web#action=namlah_discuss.action_namlah_komunitas`):
  layout tabbed penuh berisi — **Kabar** (feed pengumuman dari channel read-only +
  like & reply), **Artikel** (artikel internal x_namlah.article; artikel yang
  di-post ke channel otomatis dibuat post di channel itu), **Channel** (daftar
  + chat channel Discuss: like 👍, thread balasan, buat channel komunitas baru,
  gabung/keluar channel), dan **Pesan** (DM internal). Semuanya internal user.
* Like pesan memakai mail.message.reaction (👍) — route /mail/message/reaction;
  komentar/reply memakai mail.message (thread) — konsisten dengan Discuss.
* Semua member adalah internal user; Discuss memang dirancang untuk internal user
  (bukan portal user), dengan voice/video call, thread, reaksi, mention, dan moderasi
  (owner/admin + is_readonly) — semua bawaan mail module.
* Koloni scope di API app/webapp (sejak 20.0.5.0.0): setiap channel komunitas punya
  `x_namlah_koloni_code` — kosong = lintas koloni (Semua Koloni, CS Namlah (AI));
  terisi = hanya semut koloni itu + koloni beraliansi berstatus approved (dua arah)
  & admin sistem. Channel Kabar/Forum/Koloni dipisah per koloni
  (Koloni Kaliwates / Koloni LocalPilot). Uji di API: daftar, baca, kirim, seen
  semuanya ditolak 403 di luar scope.
* Fitur live di app & webapp lewat embed /discuss (WebView/iframe).
* Channel **CS Namlah (AI)**: setiap pesan internal dijawab otomatis oleh CS Namlah (otak Ollama, model cs-lokalmart; teks saja, tanpa akses tulis).
* Modul ini TIDAK mengubah core mail/discuss — hanya menambah data, model baru
  (x_namlah.article, x_namlah.article.like), 1 controller kecil (seen), dan 1
  client action OWL (Komunitas). Voice/video call & fitur Discuss penuh tetap
  diakses lewat menu Discuss bawaan.
""",
    'author': 'PT LokalKaryaBakti',
    'website': 'https://namlah.lokal.or.id',
    'license': 'LGPL-3',
    # `website_slides` diperlukan karena ACL & tab Kelas memakai model
    # `slide.channel` / `slide.channel.partner`. Tanpa dependensi ini, CSV ACL
    # gagal diproses (model_id NULL) dan modul tidak bisa di-install.
    'depends': ['mail', 'namlah_api', 'namlah_telegram', 'namlah_core', 'website_slides'],
    'data': [
        'data/channels.xml',
        'security/ir.access.csv',
        'views/assets.xml',
        'views/komunitas_action.xml',
        'views/livekit_invite_views.xml',
    ],
    'installable': True,
    'application': False,
}
