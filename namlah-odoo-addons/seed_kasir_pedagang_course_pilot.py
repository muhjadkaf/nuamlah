# Seed course "Onboarding Wajib Kasir" + "Onboarding Wajib Pedagang" (12 Nov 2026)
# Idempoten — aman di-run ulang.
# Jalankan: python seed_kasir_pedagang_course_pilot.py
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
TAG_ONBOARDING = ensure_tag('Onboarding', TAG_GROUP)
TAG_KOLONI = ensure_tag('Koloni', TAG_GROUP)
print('Tags OK')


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



def ensure_course(name, short_html, html, tag_ids, build_lessons):
    cid = find_one('slide.channel', [('name', '=', name)])
    if cid:
        print(f'Kursus sudah ada ({cid}) — melanjutkan ke kelengkapan materi')
    else:
        cid = exec_kw('slide.channel', 'create', [{
            'name': name,
            'channel_type': 'training',
            'enroll': 'public',
            'visibility': 'connected',
            'tag_ids': [(6, 0, tag_ids)],
            'description_short': short_html,
            'description': short_html,
            'description_html': html,
            'website_published': True,
            'is_published': True,
        }])
        print(f'+ kursus {cid}')
    try:
        build_lessons(cid)
    except Exception:
        print('  ! kelengkapan materi gagal — cek error sebelumnya')
        raise
    return cid


def build_kasir_lessons(cid):
    s1 = ensure_section(cid, 'Dasar Kasir', 10)
    s2 = ensure_section(cid, 'Transaksi & Pembayaran', 20)
    s3 = ensure_section(cid, 'Operasional & Laporan', 30)
    ensure_article(cid, s1, 'Peran Kasir di Koloni', 11, '''
<h4>Apa tugas kasir?</h4>
<p>Kasir adalah ujung tombak perdagangan koloni: menerima pembayaran, mencetak struk,
dan mencatat setiap transaksi dengan jujur dan rapi.</p>
<h4>Yang harus Anda jaga</h4>
<ul>
<li><strong>Akurasi</strong> — jangan jual barang tidak layak terbit, harga sesuai katalog.</li>
<li><strong>Kejujuran</strong> — uang fisik dan catatan transaksi harus selaras.</li>
<li><strong>Keramahan</strong> — layani dengan sopan; koloni adalah keluarga.</li>
<li><strong>Kesederhanaan</strong> — gunakan perangkat yang sudah ada, ikuti SOP koloni.</li>
</ul>''')
    ensure_article(cid, s1, 'Alur POS Kasir', 12, '''
<h4>Langkah transaksi</h4>
<ol>
<li>Buka <code>/namlah/kasir</code> atau gunakan aplikasi kasir.</li>
<li>Pilih produk, masukkan jumlah, pastikan harga sesuai katalog.</li>
<li>Pilih metode bayar: Tunai, QRIS, Transfer, Kartu.</li>
<li>Selesaikan transaksi — sistem otomatis menyiapkan struk dan WhatsApp ke pelanggan.</li>
</ol>
<h4>Idempotensi</h4>
<p>Jika transaksi gagal, sistem mendukung pengiriman ulang dengan ref yang sama sehingga tidak dobel.</p>''')
    ensure_article(cid, s2, 'Struk, QRIS & Riwayat', 21, '''
<h4>Struk</h4>
<p>Struk berisi toko, tanggal, item, metode bayar, dan total. Simpan/lihat riwayat di aplikasi atau portal.</p>
<h4>QRIS</h4>
<p>QRIS adalah standar pembayaran Indonesia: satu QR yang bisa ditransfer oleh berbagai bank/e-wallet.
Sistem koloni menerima QRIS otomatis.</p>
<h4>Riwayat</h4>
<p>Riwayat 30 transaksi terakhir ditampilkan di beranda kasir — cek total harian dan selisih kas.</p>''')
    ensure_article(cid, s3, 'Laporan Harian & Keamanan', 31, '''
<h4>Tutup kas</h4>
<p>Sebelum tutup, cocokkan uang fisik + nilai QRIS/Transfer dengan total transaksi.
Laporkan selisih ke Ratu Koloni.</p>
<h4>Risiko yang harus diawasi</h4>
<ul>
<li>Kesalahan hitung kembalian.</li>
<li>Produk yang belum terbit masuk katalog.</li>
<li>Pembayaran gagal tapi uang masuk (atau sebaliknya).</li>
</ul>''')
    ensure_quiz(cid, s3, 'Kuis: Pemahaman Kasir', 32, [
        ('Apa yang dimaksud SKU / produk terbit di koloni?', [
            'Produk yang disetujui Ratu dan terbit di katalog',
            'Semua barang yang dijual pedagang',
            'Produk yang baru dibawa dari supplier',
            'Barang sisa stok gudang',
        ], 1),
        ('Kasir yang belum lulus onboarding tidak boleh...', [
            'Mengakses halaman POS kasir',
            'Menolak customer',
            'Memilih metode bayar',
            'Membaca struk',
        ], 1),
        ('Tutup kas dilakukan dengan cara...', [
            'Mencocokkan catatan dengan uang fisik dan QRIS',
            'Menyimpan uang di laci kasir',
            'Menghapus transaksi yang salah',
            'Memberikan diskon ke pelanggan',
        ], 1),
    ])


def build_pedagang_lessons(cid):
    s1 = ensure_section(cid, 'Dasar Pedagang', 10)
    s2 = ensure_section(cid, 'Katalog & Produk', 20)
    s3 = ensure_section(cid, 'Operasional & Layanan', 30)
    ensure_article(cid, s1, 'Peran Pedagang di Koloni', 11, '''
<h4>Apa itu Lokalmart?</h4>
<p>Lokalmart adalah marketplace komunitas berbasis koloni. Pedagang adalah UMKM yang menjual
produk melalui koloni: produk diterbitkan, pelanggan tertarik, transaksi ditangani kasir / koloni,
dan produk diantar via kurir / ojek.</p>
<h4>Apa yang harus Anda jaga?</h4>
<ul>
<li><strong>Produk asli</strong> — hanya jual produk Anda sendiri atau yang Anda kuasai.</li>
<li><strong>Informasi jujur</strong> — nama, harga, deskripsi, stok.</li>
<li><strong>Kualitas</strong> — foto dan informasi yang bisa dipercaya pembeli.</li>
</ul>''')
    ensure_article(cid, s1, 'Produk yang Boleh Dijual & Standar Katalog', 12, '''
<h4>Produk diperbolehkan</h4>
<ul>
<li>Produk umum: makanan, minuman, kebutuhan sehari-hari, homeware, fashion lokal.</li>
<li>Produk UMKM khas daerah yang ingin dipromosikan.</li>
</ul>
<h4>Produk ditolak</h4>
<ul>
<li>Produk ilegal / tidak jelas asalnya.</li>
<li>Produk dengan foto atau klaim palsu.</li>
<li>Produk yang tidak sesuai dengan standar keselamatan.</li>
</ul>
<h4>Standar katalog</h4>
<p>Nama jelas, deskripsi singkat, harga masuk akal, kategori tepat, foto tajam.</p>''')
    ensure_article(cid, s2, 'Foto Produk yang Layak Terbit', 21, '''
<h4>Syarat foto</h4>
<ul>
<li>Objek utama adalah produk, bukan sekumpulan barang lain.</li>
<li>Cahaya cukup, tidak blur, tidak ada watermark toko/jasa promosi.</li>
<li>Minimal 1 foto tampak utama; maksimal sesuai kebutuhan.</li>
</ul>
<h4>Proses</h4>
<p>Setelah submit foto, Ratu akan memverifikasi (Approve/Reject). Setelah disetujui, produk bisa terbit di katalog.</p>''')
    ensure_article(cid, s2, 'Harga, Stok & Ketersediaan', 22, '''
<h4>Harga</h4>
<p>Gunakan harga wajar di daerah Anda. Kalau ragu, tanyakan Ratu Koloni.</p>
<h4>Stok</h4>
<p>Catat stok di aplikasi UMKM atau melalui Ratu. Jangan jual barang yang tidak tersedia.</p>
<h4>Ketersediaan</h4>
<p>Produk yang habis ditandai tidak tersedia sementara. Jadi tidak mengecewakan pembeli.</p>''')
    ensure_article(cid, s3, 'Pengiriman & Layanan Pelanggan', 31, '''
<h4>Pengiriman</h4>
<p>Koloni mengelola pengiriman via kurir / ojek. Anda sebagai pedagang hanya perlu menyiapkan produk
dan informasi alamat.</p>
<h4>Layanan</h4>
<ul>
<li>Balas pertanyaan pelanggan dengan cepat.</li>
<li>Jika ada masalah pengiriman, laporkan ke Ratu.</li>
<li>Jangan menerima uang sebelum produk dikonfirmasi terkirim.</li>
</ul>''')
    ensure_quiz(cid, s3, 'Kuis: Pemahaman Pedagang', 32, [
        ('Produk yang boleh dijual di Lokalmart adalah...', [
            'Produk umum & UMKM khas daerah yang legal',
            'Semua produk yang bisa dibeli',
            'Produk impor tanpa merek',
            'Produk dengan harga tertinggi',
        ], 1),
        ('Foto produk yang layak terbit harus...', [
            'Menampilkan produk utama, tajam, tanpa watermark',
            'Menampilkan toko dari luar',
            'Diambil dalam gelap',
            'Menampilkan banyak barang sekaligus',
        ], 1),
        ('Setelah mengajukan produk, sebelum terbit harus...', [
            'Disetujui Ratu Koloni',
            'Melewati 30 hari',
            'Mengantarkan sendiri ke rumah pelanggan',
            'Membayar biaya keanggotaan',
        ], 1),
    ])


# ---------------------------------------------------------------- Kasir
KASIR_COURSE = 'Onboarding Wajib Kasir'
KASIR_COURSE_ID = ensure_course(
    KASIR_COURSE,
    'Kursus wajib sebelum mengelola kasir / POS koloni: scan produk, transaksi, riwayat, pembayaran, dan laporan.',
    '<p>Kursus wajib bagi calon <strong>Kasir</strong> Koloni. Materi mencakup:</p><ol><li>Peran kasir &amp; ekosistem koloni</li><li>Produk yang boleh dijual &amp; foto yang layak terbit</li><li>Alur transaksi cepat di portal kasir</li><li>Pembayaran &amp; struk</li><li>Laporan harian &amp; keamanan kas</li><li>Kuis pemahaman (wajib lulus)</li></ol><p>Akses untuk anggota portal yang sudah login. Kasir yang belum lulus tidak bisa mengakses POS kasir.</p>',
    [TAG_ONBOARDING, TAG_KOLONI],
    build_kasir_lessons,
)

# ---------------------------------------------------------------- Pedagang
PEDAGANG_COURSE = 'Onboarding Wajib Pedagang'
PEDAGANG_COURSE_ID = ensure_course(
    PEDAGANG_COURSE,
    'Kursus wajib sebelum menerbitkan produk dan menjual di Lokalmart: katalog, foto, harga, pembayaran, dan layanan.',
    '<p>Kursus wajib bagi calon <strong>Pedagang</strong> (UMKM) Koloni. Materi mencakup:</p><ol><li>Peran pedagang &amp; Lokalmart</li><li>Produk yang boleh dijual &amp; standar katalog</li><li>Foto produk yang layak terbit</li><li>Harga, stok, dan ketersediaan</li><li>Pengiriman &amp; layanan pelanggan</li><li>Kuis pemahaman (wajib lulus)</li></ol><p>Akses untuk anggota portal yang sudah login. Pedagang yang belum lulus tidak boleh menerbitkan produk.</p>',
    [TAG_ONBOARDING, TAG_KOLONI],
    build_pedagang_lessons,
)

print('\nSeed Kasir + Pedagang selesai.')
print('KASIR_COURSE_ID =', KASIR_COURSE_ID)
print('PEDAGANG_COURSE_ID =', PEDAGANG_COURSE_ID)
