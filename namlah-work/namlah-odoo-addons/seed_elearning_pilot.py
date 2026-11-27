# Seed eLearning pilot Namlah (Odoo Community, 12 Nov 2026)
# Idempoten: jika kursus dengan nama sama sudah ada, tidak membuat duplikat.
# Jalankan: python seed_elearning_pilot.py
import os
import xmlrpc.client

URL = 'http://127.0.0.1:8069'
DB = 'namlah'
USER = 'admin'
PASSWORD = os.environ.get('ODOO_PASSWORD')
if not PASSWORD:
    raise SystemExit('Set env ODOO_PASSWORD (password XML-RPC Odoo) sebelum menjalankan seed ini.')

common = xmlrpc.client.ServerProxy(URL + '/xmlrpc/2/common')
models = xmlrpc.client.ServerProxy(URL + '/xmlrpc/2/object')
uid = common.authenticate(DB, USER, PASSWORD, {})
assert uid, 'Autentikasi admin gagal'


def exec_kw(model, method, args=None, kw=None):
    return models.execute_kw(DB, uid, PASSWORD, model, method, args or [], kw or {})


def find_one(model, domain):
    ids = exec_kw(model, 'search', [domain], {'limit': 1})
    return ids[0] if ids else None


def ensure_tag(name, group_id):
    tid = find_one('slide.channel.tag', [('name', '=', name), ('group_id', '=', group_id)])
    if not tid:
        tid = exec_kw('slide.channel.tag', 'create', [{'name': name, 'group_id': group_id}])
        print(f'  + tag {name} ({tid})')
    return tid


TAG_GROUP = find_one('slide.channel.tag.group', [('name', '=', 'Kategori Namlah')])
if not TAG_GROUP:
    TAG_GROUP = exec_kw('slide.channel.tag.group', 'create', [{'name': 'Kategori Namlah', 'website_published': True}])
    print(f'  + tag group Kategori Namlah ({TAG_GROUP})')


def ensure_section(channel_id, name, sequence):
    tid = find_one('slide.slide', [('channel_id', '=', channel_id), ('is_category', '=', True), ('name', '=', name)])
    if tid:
        return tid
    tid = exec_kw('slide.slide', 'create', [{
        'name': name,
        'channel_id': channel_id,
        'is_category': True,
        'slide_type': 'article',
        'sequence': sequence,
        'is_published': True,
        'website_published': True,
    }])
    print(f'  + section {name} ({tid})')
    return tid


def ensure_article(channel_id, section_id, name, sequence, html):
    tid = find_one('slide.slide', [('channel_id', '=', channel_id), ('name', '=', name)])
    if tid:
        return tid
    tid = exec_kw('slide.slide', 'create', [{
        'name': name,
        'channel_id': channel_id,
        'category_id': section_id,
        'slide_type': 'article',
        'description': html,
        'sequence': sequence,
        'is_published': True,
        'website_published': True,
    }])
    print(f'  + artikel {name} ({tid})')
    return tid


def ensure_quiz(channel_id, section_id, name, sequence, questions):
    tid = find_one('slide.slide', [('channel_id', '=', channel_id), ('name', '=', name)])
    if tid:
        return tid
    tid = exec_kw('slide.slide', 'create', [{
        'name': name,
        'channel_id': channel_id,
        'category_id': section_id,
        'slide_type': 'quiz',
        'sequence': sequence,
        'is_published': True,
        'website_published': True,
    }])
    print(f'  + quiz {name} ({tid})')
    for qi, (qtext, answers, correct) in enumerate(questions, 1):
        qid = exec_kw('slide.question', 'create', [{
            'slide_id': tid,
            'question': qtext,
            'sequence': qi * 10,
        }])
        for ai, atext in enumerate(answers, 1):
            exec_kw('slide.answer', 'create', [{
                'question_id': qid,
                'text_value': atext,
                'is_correct': ai == correct,
                'sequence': ai * 10,
            }])
    return tid


def ensure_course(name, visibility, tags, short_html, html, sections_builder):
    cid = find_one('slide.channel', [('name', '=', name)])
    if cid:
        print(f'Kursus sudah ada, dilewati: {name} ({cid})')
        return cid
    cid = exec_kw('slide.channel', 'create', [{
        'name': name,
        'channel_type': 'training',
        'enroll': 'public',
        'visibility': visibility,      # 'public' | 'connected' (Signed In)
        'tag_ids': [(6, 0, tags)],
        'description_short': short_html,
        'description_html': html,
        'description': html,
        'website_published': True,
        'is_published': True,
    }])
    print(f'+ kursus {name} ({cid})')
    sections_builder(cid)
    return cid


TAG_ONBOARDING = ensure_tag('Onboarding', TAG_GROUP)
TAG_UMKM = ensure_tag('UMKM', TAG_GROUP)
TAG_IDE = ensure_tag('Ide Bisnis', TAG_GROUP)
TAG_KOLONI = ensure_tag('Koloni', TAG_GROUP)
print('Tags OK')

# --------------------------------------------------------- Course 1: Ratu onboarding
def build_ratu_onboarding(cid):
    s1 = ensure_section(cid, 'Selamat Datang di Koloni', 10)
    s2 = ensure_section(cid, 'Peran & Tanggung Jawab Ratu', 20)
    s3 = ensure_section(cid, 'Standar Operasional', 30)

    ensure_article(cid, s1, 'Mengenal Lokalmart & Koloni', 11, '''
<h4>Apa itu Lokalmart &amp; Koloni?</h4>
<p>Lokalmart adalah jaringan marketplace komunitas Indonesia: pembeli, pedagang (UMKM),
kurir, kasir, dan pengurus bertemu di satu tempat — koloni. Koloni adalah komunitas usaha
berbasis lokasi yang dikelola oleh <strong>Semut Ratu</strong>.</p>
<h4>Apa peran Ratu?</h4>
<ul>
<li>Membimbing anggota (member, UMKM, kurir, kasir) agar produktif dan jujur.</li>
<li>Memvalidasi tugas foto produk dan publikasi produk ke katalog.</li>
<li>Menjaga kualitas layanan koloni: pesanan antar, pembayaran, dan komunikasi warga.</li>
<li>Menjaga ekosistem tetap tertib — bukan sekadar menjual.</li>
</ul>
<h4>Alur singkat pendaftaran anggota</h4>
<ol>
<li>Warga mendaftar lewat portal / driver / aplikasi Namlah.</li>
<li>Sistem membuat akun portal + Semut-ID (SMT-...).</li>
<li>Ratu memverifikasi &amp; meng-approve peran (member / umkm / kurir / kasir / ratu).</li>
<li>Setelah disetujui, fitur koloni terbuka sesuai peran.</li>
</ol>''')

    ensure_article(cid, s1, 'Nilai & Etika Semut', 12, '''
<h4>Prinsip dasar</h4>
<ul>
<li><strong>Gotong royong</strong> — koloni tumbuh karena saling membantu, bukan menyaingi.</li>
<li><strong>Integritas</strong> — harga wajar, foto produk apa adanya, tidak memanipulasi transaksi.</li>
<li><strong>Disiplin tugas</strong> — tugas foto &amp; antar diselesaikan dengan tenggat yang jelas.</li>
<li><strong>Komunikasi sopan</strong> — sapaan ramah, janji ditepati, kritik disampaikan baik-baik.</li>
</ul>
<h4>Hal yang TIDAK boleh dilakukan</h4>
<ul>
<li>Menjual produk ilegal / tanpa izin edar.</li>
<li>Memakai data anggota untuk kepentingan pribadi.</li>
<li>Menunda menyelesaikan masalah anggota tanpa alasan.</li>
</ul>''')

    ensure_article(cid, s2, 'Tugas Ratu Sehari-hari', 21, '''
<h4>Kegiatan rutin Ratu</h4>
<ol>
<li><strong>Cek antrean tugas foto</strong> — setujui atau tolak foto produk yang masuk.</li>
<li><strong>Cek dashboard Ratu</strong> — penjualan, anggota aktif, produk terbit, tugas terlambat.</li>
<li><strong>Approval peran</strong> — verifikasi pendaftaran member/ratu/kurir/kasir/UMKM.</li>
<li><strong>Validasi kiriman anggota</strong> — cek detail tugas yang “submitted”.</li>
</ol>
<h4>Dashboard Ratu</h4>
<p>Buka <code>/namlah/ratu</code> untuk ringkasan: task aktif, sales order, anggota aktif,
produk terbit, koloni tasks (tahapan diantar / sampai), dan daftar “Butuh Perhatian”
(task submitted yang menunggu validasi).</p>''')

    ensure_article(cid, s2, 'Memvalidasi Foto & Produk UMKM', 22, '''
<h4>Alur validasi foto (tugas surveyor)</h4>
<ol>
<li>Surveyor mengerjakan tugas foto produk dan submit (status <em>submitted</em>).</li>
<li>Ratu membuka <code>/namlah/ratu/foto</code>, menilai kualitas/foto &amp; kesesuaian.</li>
<li>Ratu klik <strong>Setujui</strong> (approve → task done, ke publikasi) atau
<strong>Tolak</strong> (reject → surveyor wajib upload ulang).</li>
</ol>
<h4>Publikasi produk ke Lokalmart</h4>
<p>Produk yang layak terbit ditandai <em>published</em> dan otomatis muncul di katalog koloni
(<code>/namlah/katalog</code>) untuk warga.</p>''')

    ensure_article(cid, s3, 'Standar Produk & Foto yang Layak Terbit', 31, '''
<h4>Standar foto produk</h4>
<ul>
<li>Foto tajam, terang, obyek produk utama — bukan kumpulan banyak barang.</li>
<li>Minimal 1 foto tampak depan; maksimal 5; format JPG/PNG.</li>
<li>Tidak ada watermark toko/jasa promosi; tidak ada screenshot katalog.</li>
</ul>
<h4>Standar informasi produk</h4>
<ul>
<li>Nama jelas (mis. “Keripik Singkong 250g Original”), bukan “Produk 1”.</li>
<li>Harga sesuai pasar; deskripsi singkat jujur; stok realistis.</li>
<li>UMKM adalah produsen asli / pengecer resmi — bukan makelar tanpa stok.</li>
</ul>
<h4>Moderasi anggota</h4>
<p>Ratu berhak menolak/menonaktifkan listing yang melanggar + mencatat alasannya di chatter task.</p>''')

    ensure_quiz(cid, s3, 'Kuis: Pemahaman Onboarding Ratu', 32, [
        ('Apa fokus utama pelayanan Semut Ratu di koloni?', [
            'Membangun anggota & mengelola operasional koloni',
            'Mengawasi chat pribadi seluruh anggota',
            'Menjual produk pribadi sebanyak mungkin',
            'Membuat laporan saja tanpa interaksi',
        ], 1),
        ('Apa yang harus dilakukan Ratu terhadap tugas foto yang masuk antrean?', [
            'Langsung diterbitkan tanpa diperiksa',
            'Dihapus otomatis oleh sistem',
            'Dikerjakan sendiri oleh Ratu',
            'Divalidasi: disetujui atau ditolak dengan alasan jelas',
        ], 4),
        ('Kapan produk UMKM bisa tampil di katalog Lokalmart?', [
            'Begitu foto diupload, tanpa kurasi',
            'Setelah disetujui & terbit sesuai standar',
            'Setelah 30 hari otomatis',
            'Kapan pun anggota mengedit produknya',
        ], 2),
        ('Nilai utama perilaku semut di koloni adalah...', [
            'Kecepatan pribadi di atas segalanya',
            'Popularitas di media sosial',
            'Keuntungan maksimal untuk diri sendiri',
            'Gotong royong & integritas',
        ], 4),
        ('Koloni dalam Lokalmart adalah...', [
            'Komunitas usaha berbasis lokasi yang dikelola Semut Ratu',
            'Aplikasi chat anggota',
            'Gudang pusat penyimpanan',
            'Satu toko online tunggal milik admin',
        ], 1),
    ])

ensure_course(
    'Onboarding Wajib Semut Ratu',
    'connected',
    [TAG_ONBOARDING, TAG_KOLONI],
    'Kursus wajib sebelum resmi diangkat menjadi Semut Ratu: mengenal koloni, peran, etika, dan standar operasional.',
    '''<p>Kursus ini wajib diselesaikan oleh calon <strong>Semut Ratu</strong> sebelum mengambil peran
pengurus koloni. Materi mencakup:</p>
<ol><li>Mengenal Lokalmart &amp; Koloni</li><li>Nilai &amp; Etika Semut</li>
<li>Tugas Ratu sehari-hari &amp; cara memvalidasi foto produk</li>
<li>Standar produk yang layak terbit di katalog</li>
<li>Kuis pemahaman (wajib lulus)</li></ol>
<p>Akses untuk anggota portal yang sudah login. Integrasi kelulusan dengan proses
pengangkatan peran (Semut Ratu) akan menyusul pada fase berikutnya.</p>''',
    build_ratu_onboarding,
)

# --------------------------------------------------------- Course 2: UMKM Ide Bisnis
def build_umkm_ide_bisnis(cid):
    s1 = ensure_section(cid, 'Menggali Ide Bisnis', 10)
    s2 = ensure_section(cid, 'Mengenal Pelanggan & Pesaing', 20)
    s3 = ensure_section(cid, 'Uang & Margin', 30)
    s4 = ensure_section(cid, 'Memasarkan di Koloni & Lokalmart', 40)

    ensure_article(cid, s1, 'Ide Bisnis Ada di Sekitar Kita', 11, '''
<h4>Dari mana ide bisnis datang?</h4>
<ul>
<li><strong>Keluhan sekitar</strong> — antre lama di warung, harga bahan pokok berubah, sulit parkir.</li>
<li><strong>Kebutuhan rutin</strong> — gas, air, sembako, jajan sekolah, jasa jemput/antar.</li>
<li><strong>Keterampilan pribadi</strong> — masak, jahit, servis HP, les, foto, admin.</li>
<li><strong>Tren lokal</strong> — kopi keliling, refil, makanan sehat, marketplace warga.</li>
</ul>
<h4>Latihan 5 menit</h4>
<p>Tuliskan 3 masalah yang Anda lihat di kampung/RT sendiri dalam seminggu terakhir.
Pilih satu yang paling sering terjadi — di situlah ide bisnis.</p>''')

    ensure_article(cid, s1, 'Validasi Ide dengan Cepat (Bukan Teori)', 12, '''
<h4>Jangan habiskan waktu debat — uji langsung</h4>
<ol>
<li><strong>Tanya 10 calon pembeli</strong> — berapa harga yang wajar? Seberapa sering beli?</li>
<li><strong>Pre-order sederhana</strong> — tawarkan ke grup warga/keluarga; catat siapa yang mau bayar DP.</li>
<li><strong>Hitung balik modal</strong> — berapa untung per pcs × berapa pcs per hari → titik impas.</li>
<li><strong>Jangan bikin stok dulu</strong> — produksi setelah ada pesanan kecuali produk tahan simpan.</li>
</ol>
<h4>Tanda ide layak dikejar</h4>
<p>Orang rela membayar (bukan hanya “wah keren”), ada pembelian berulang, dan margin mencukupi setelah biaya bahan + tenaga.</p>''')

    ensure_article(cid, s2, 'Siapa Pelanggan Ideal Anda?', 21, '''
<h4>Kesalahan umum: “target saya semua orang”</h4>
<p><em>Semua orang</em> = tidak ada fokus, pesan jualan kabur, dan biaya promosi membengkak.</p>
<h4>Buat profil singkat pelanggan ideal</h4>
<ul>
<li><strong>Siapa</strong> — ibu rumah tangga, anak sekolah, karyawan, pedagang pasar?</li>
<li><strong>Di mana</strong> — RT/RW/kelurahan tertentu, pasar, online grup mana?</li>
<li><strong>Kenapa beli</strong> — murah, dekat, enak, sehat, praktis, atau status?</li>
<li><strong>Seberapa sering</strong> — harian, mingguan, musiman?</li>
</ul>
<h4>Latihan</h4>
<p>Tulis 3 kalimat: “Pelanggan ideal saya adalah …, yang butuh …, dan membeli karena ….”</p>''')

    ensure_article(cid, s2, 'Menganalisis Pesaing Tanpa Ribet', 22, '''
<h4>Cukup 4 langkah</h4>
<ol>
<li><strong>Cari 3 pesaing terdekat</strong> (warung, toko online, tetangga) dalam radius koloni Anda.</li>
<li><strong>Bandingkan 3 hal</strong> — harga, kualitas, dan jarak/kecepatan.</li>
<li><strong>Cari celah</strong> — jam buka lebih lama, refil ramah lingkungan, antar gratis, kurasi produk.</li>
<li><strong>Jangan tiru mentah-mentah</strong> — bedakan minimal 1 hal: rasa, kemas, atau layanan.</li>
</ol>
<h4>Catatan jujur</h4>
<p>Kalau tidak bisa menang harga atau kualitas, menangkan <strong>kedekatan &amp; kepercayaan</strong> — warga membeli dari tetangga yang mereka kenal.</p>''')

    ensure_article(cid, s3, 'Menghitung Harga Pokok & Margin', 31, '''
<h4>Harga Pokok Produksi (HPP)</h4>
<p>Contoh keripik singkong 250 g:</p>
<ul>
<li>Bahan baku (singkong, minyak, bumbu): Rp 6.000</li>
<li>Kemasan (plastik, label): Rp 1.000</li>
<li>Tenaga kerja langsung: Rp 2.000</li>
<li>Biaya lain (gas, listrik): Rp 1.000</li>
<li><strong>HPP = Rp 10.000</strong></li>
</ul>
<h4>Margin</h4>
<p>Jika dijual Rp 15.000 → margin = Rp 5.000 (±33% dari harga jual). Tanyakan ke diri sendiri:
apakah margin ini cukup untuk bayar tenaga, susut, dan sisa untung?</p>
<h4>Jangan lupa biaya tersembunyi</h4>
<p>Ongkir, komisi marketplace, promo, susut, dan bahan cadangan — semua mengurangi margin nyata.</p>''')

    ensure_article(cid, s3, 'Menentukan Harga Jual yang Wajar', 32, '''
<h4>3 aturan cepat</h4>
<ol>
<li><strong>Cek pasar sekitar</strong> — harga pesaing ±10% masih masuk akal?</li>
<li><strong>Jangan jual di bawah HPP</strong> — obral sesekali boleh, rutin berarti rugi.</li>
<li><strong>Gunakan harga psikologis</strong> — Rp 15.000 terasa lebih “pas” daripada Rp 15.500.</li>
</ol>
<h4>Latihan</h4>
<p>Hitung HPP produk Anda sendiri (minimal 3 komponen), tetapkan harga jual, dan tulis alasannya satu kalimat.</p>''')

    ensure_article(cid, s4, 'Berjualan di Koloni: Mulai dari Lingkungan Terdekat', 41, '''
<h4>Keunggulan berjualan dari koloni</h4>
<ul>
<li>Pelanggan sudah dikenal — kepercayaan lebih mudah dibangun.</li>
<li>Ongkos kirim kecil / bahkan nol — margin lebih sehat.</li>
<li>Umpan balik cepat — produk bisa diperbaiki dalam hitungan hari.</li>
</ul>
<h4>Langkah praktis</h4>
<ol>
<li>Pilih 1 produk unggulan, 1 foto terbaik, 1 deskripsi jujur.</li>
<li>Terbitkan di katalog Lokalmart (atau lewat Ratu koloni Anda).</li>
<li>Bagikan di grup warga koloni, minta 5 teman terdekat coba.</li>
<li>Catat respons: yang beli, yang komplain, yang tanya — iterasi.</li>
</ol>''')

    ensure_quiz(cid, s4, 'Kuis: Paket Ide Bisnis', 42, [
        ('Cara paling cepat memvalidasi ide bisnis adalah...', [
            'Membuat logo dan kemasan bagus dulu',
            'Bertanya langsung ke minimal 10 calon pembeli',
            'Menunggu modal cukup dulu',
            'Membeli peralatan lengkap',
        ], 2),
        ('Harga Pokok Produksi (HPP) mencakup...', [
            'Harga jual kompetitor',
            'Margin yang diinginkan saja',
            'Semua biaya bahan + tenaga + biaya langsung',
            'Ongkir dan promo saja',
        ], 3),
        ('Siapa “pelanggan ideal”?', [
            'Siapa pun yang punya uang',
            'Keluarga dan teman dekat saja',
            'Semua warga tanpa kecuali',
            'Kelompok yang paling butuh & mau membayar produk Anda',
        ], 4),
        ('Dari selisih harga jual dan HPP itulah...', [
            'Margin usaha Anda',
            'HPP Anda',
            'Harga pasar',
            'Biaya administrasi',
        ], 1),
        ('Langkah terbaik memulai pemasaran di koloni adalah...', [
            'Iklan nasional sejak hari pertama',
            'Diskon besar-besaran terus-menerus',
            'Mulai dari lingkungan terdekat & warga koloni',
            'Menunggu pembeli datang sendiri',
        ], 3),
    ])

ensure_course(
    'Paket UMKM: Dari Ide ke Bisnis',
    'public',
    [TAG_UMKM, TAG_IDE, TAG_KOLONI],
    'Paket pembelajaran untuk UMKM pemula: menggali, memvalidasi, dan memasarkan ide bisnis — dari kampung ke katalog Lokalmart.',
    '''<p>Kursus gratis untuk UMKM dan calon pengusaha yang ingin memulai usaha dari lingkungan
sendiri. Materi praktis, bukan teori panjang:</p>
<ol><li>Menggali ide bisnis dari sekitar kita</li>
<li>Validasi ide dengan 10 calon pembeli</li>
<li>Mengenal pelanggan ideal &amp; pesaing di dekat Anda</li>
<li>Menghitung HPP, margin, dan harga jual yang wajar</li>
<li>Berjualan di Koloni &amp; Lokalmart</li>
<li>Kuis pemahaman</li></ol>
<p>Terbuka untuk publik; cukup daftar akun (gratis) untuk mengikuti kuis dan melacak progres.</p>''',
    build_umkm_ide_bisnis,
)

print('\nSeed eLearning selesai.')
