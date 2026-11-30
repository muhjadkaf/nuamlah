# Seed course "Onboarding Wajib Kurir & Angkutan" (12 Nov 2026)
# Idempoten — aman di-run ulang.
# Jalankan: python seed_kurir_course_pilot.py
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
TAG_KURIR = ensure_tag('Kurir', TAG_GROUP)
TAG_ANGKUTAN = ensure_tag('Angkutan', TAG_GROUP)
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


COURSE_NAME = 'Onboarding Wajib Kurir & Angkutan'
course_id = find_one('slide.channel', [('name', '=', COURSE_NAME)])
if course_id:
    print(f'Kursus sudah ada ({course_id}) — melanjutkan ke kelengkapan materi')
else:
    course_id = exec_kw('slide.channel', 'create', [{
    'name': COURSE_NAME,
    'channel_type': 'training',
    'enroll': 'public',
    'visibility': 'connected',
    'tag_ids': [(6, 0, [TAG_ONBOARDING, TAG_KOLONI, TAG_KURIR, TAG_ANGKUTAN])],
    'description_short': 'Kursus wajib sebelum jadi mitra Kurir/Angkutan Koloni: aturan mitra, keselamatan, operasional aplikasi driver, dan tarif.',
    'description': '<p>Kursus wajib bagi calon <strong>Kurir &amp; Angkutan</strong> Koloni sebelum menerima job. Materi praktis:</p><ol><li>Mengenal Koloni &amp; Lokalmart dari sisi mitra</li><li>Aturan main mitra yang baik &amp; keselamatan</li><li>Alur operasional di aplikasi Namlah Driver</li><li>Layanan, tarif, dan komunikasi</li><li>Kuis pemahaman (wajib lulus)</li></ol>',
    'description_html': '<p>Kursus wajib bagi calon <strong>Kurir &amp; Angkutan</strong> Koloni. Materi mencakup:</p><ol><li>Mengenal Koloni &amp; Lokalmart dari sisi mitra angkutan</li><li>Aturan main mitra yang baik</li><li>Keselamatan &amp; ketertiban di jalan</li><li>Keamanan paket, penumpang &amp; uang</li><li>Alur job di aplikasi: menunggu -> diantar -> sampai</li><li>Ongkir, ketentuan, komplain</li><li>Kuis pemahaman (wajib lulus)</li></ol><p>Akses untuk anggota portal yang sudah login. Akses fitur driver terbuka otomatis setelah lulus kuis.</p>',
    'website_published': True,
    'is_published': True,
    }])
    print(f'+ kursus {course_id}')

cid = course_id

s1 = ensure_section(cid, 'Selamat Datang di Mitra Koloni', 10)
s2 = ensure_section(cid, 'Keselamatan & Ketertiban', 20)
s3 = ensure_section(cid, 'Operasional di Aplikasi', 30)
s4 = ensure_section(cid, 'Layanan & Tarif', 40)

ensure_article(cid, s1, 'Koloni & Lokalmart dari Sisi Mitra', 11, '''
<h4>Apa itu Koloni?</h4>
<p>Koloni adalah komunitas usaha berbasis lokasi yang dihubungkan oleh <strong>Semut Ratu</strong>.
Lokalmart adalah marketplace komunitas: warga belanja di katalog koloni, kurir/ojek/angkutan
mengantarnya. Sebagai mitra angkutan/kurir Anda adalah <strong>penggerak koloni di jalan</strong>.</p>
<h4>Kata kunci</h4>
<ul>
<li><strong>Job</strong> — tugas kirim/antar yang masuk ke aplikasi (menunggu -> diantar -> sampai).</li>
<li><strong>Semut-ID (SMT-...)</strong> — identitas anggota koloni, dipakai di setiap job.</li>
<li><strong>Foto bukti</strong> — dokumentasi serah terima yang membuat pekerjaan bisa dipertanggungjawabkan.</li>
</ul>
<h4>Peran Anda</h4>
<ul>
<li>Mengambil job, mengantar tepat waktu, dan melapor kondisi (sampai / kendala).</li>
<li>Menjaga barang, penumpang, dan diri Anda sendiri.</li>
<li>Menjaga komunikasi sopan dengan pelanggan dan Ratu.</li>
</ul>''')

ensure_article(cid, s1, 'Aturan Main Mitra yang Baik', 12, '''
<h4>Prinsip dasar</h4>
<ul>
<li><strong>Sopan &amp; ramah</strong> — sapa pelanggan, bicara baik, tidak tergesa.</li>
<li><strong>Jujur &amp; transparan</strong> — ongkir sesuai ketentuan, jangan markup sepihak.</li>
<li><strong>Tepat waktu</strong> — job diambil &amp; diselesaikan sesuai jadwal/janji.</li>
<li><strong>Amanah</strong> — paket/penumpang diperlakukan seperti milik sendiri.</li>
</ul>
<h4>Hal yang TIDAK boleh</h4>
<ul>
<li>Menolak job setelah menerima konfirmasi tanpa alasan jelas.</li>
<li>Mengambil job orang lain / tidak menyelesaikan job sendiri.</li>
<li>Memegang uang atau paket di luar job yang tercatat di aplikasi.</li>
<li>Kasar, curang, atau menyalahgunakan kendaraan untuk kepentingan pribadi saat job.</li>
</ul>''')

ensure_article(cid, s2, 'Berkendara Aman & Sopan', 21, '''
<h4>Sebelum jalan</h4>
<ul>
<li>Helm SNI terpasang (pengemudi &amp; penumpang), spion &amp; lampu berfungsi.</li>
<li>Bensin cukup; kendaraan layak jalan (ban, rem, lampu).</li>
<li>HP aktif tapi tidak digunakan saat mengemudi — berhenti dulu untuk buka aplikasi.</li>
</ul>
<h4>Saat di jalan</h4>
<ul>
<li>Kecepatan wajar; ikuti rambu; mendahului dengan aman.</li>
<li>Prioritas pejalan kaki di zebra cross &amp; pejalan kaki.</li>
<li>Tidak menerobos lampu merah; tidak berkendara saat mengantuk/mengantuk/ngantuk (cek sampai kondisi baik).</li>
</ul>
<h4>Kondisi tertentu</h4>
<p>Hujan/jalanan banjir: kurangi kecepatan, jaga jarak, utamakan keselamatan atas ketepatan waktu.</p>''')

ensure_article(cid, s2, 'Keamanan Paket, Penumpang & Uang', 22, '''
<h4>Keamanan paket</h4>
<ul>
<li>Terima paket dengan cermat — cek kondisi, catat jumlah &amp; foto saat perlu.</li>
<li>Jangan membuka isi paket; simpan sesuai instruksi (kering, tidak terseret, tidak ditambah barang).</li>
</ul>
<h4>Keamanan penumpang (ojek)</h4>
<ul>
<li>Helm diberikan ke penumpang; kecepatan menyesuaikan kenyamanan.</li>
<li>Rute dijelaskan sebelum jalan jika penumpang bertanya.</li>
</ul>
<h4>Keamanan uang</h4>
<ul>
<li>Cash job: hitung kembalian &amp; catat — setoran ke kasir/Ratu sesuai ketentuan koloni.</li>
<li>Job transfer/QRIS: jangan menagih lagi saat dikonfirmasi lunas.</li>
</ul>''')

ensure_article(cid, s3, 'Alur di Aplikasi: Menunggu -> Diantar -> Sampai', 31, '''
<h4>Siklus job</h4>
<ol>
<li><strong>Menunggu</strong> — job tersedia (dari kasir/member/Ratu). Anda bisa mengambil job yang sesuai.</li>
<li><strong>Ambil -> Diantar</strong> — konfirmasikan pengambilan; ETA dihitung; status jadi <em>Diantar</em>.</li>
<li><strong>Sampai</strong> — penumpang turun / paket diterima; konfirmasi di aplikasi (ideal dengan <strong>foto bukti</strong> jika diminta).</li>
<li><strong>Selesai</strong> — job tercatat selesai; ongkir masuk laporan &amp; komisi Anda dihitung.</li>
</ol>
<h4>Di aplikasi Namlah Driver</h4>
<p>Buka <code>/namlah/driver</code> (portal) atau aplikasi Namlah Driver: kartu job masuk, tombol
<em>Ambil Job</em> (menunggu), <em>Selesaikan / Sampai</em> (diantar), riwayat &amp; total ongkir selesai.</p>
<h4>Kalau ada masalah</h4>
<p>Paket rusak, alamat salah, penumpang tidak datang -> tandai <em>kendala</em> &amp; hubungi Ratu / kasir job.
Jangan menyelesaikan job yang tidak selesai.</p>''')

ensure_article(cid, s3, 'Foto Bukti & Konfirmasi Serah Terima', 32, '''
<h4>Kenapa foto bukti penting?</h4>
<ul>
<li>Melindungi Anda dari sengketa ("paket belum sampai" / "sudah diambil tapi belum terima").</li>
<li>Mudah bagi Ratu memverifikasi kalau terjadi komplain.</li>
</ul>
<h4>Kapan motret?</h4>
<ul>
<li>Saat penerima tidak menjawab pintu — foto paket di depan rumah dengan alamat terlihat.</li>
<li>Saat penerima bukan orang yang memesan — foto serah terima + hubungi Ratu/pengirim.</li>
<li>Saat paket rusak saat diserahkan.</li>
</ul>
<h4>Konfirmasi akhir</h4>
<p>Tekan "Sampai" di aplikasi <em>setelah</em> paket/penumpang benar-benar diterima — itulah bukti Anda;
dua kali cek sebelum konfirmasi.</p>''')

ensure_article(cid, s4, 'Ongkir, Ketentuan & Keluhan', 41, '''
<h4>Ongkir ditentukan siapa?</h4>
<p>Ongkir ditentukan oleh <strong>sistem koloni / Ratu</strong>, bukan oleh Anda secara sepihak.
Jika pelanggan menawar, arahkan ke Ratu koloni — jangan ditentukan sendiri.</p>
<h4>Komisi &amp; setoran</h4>
<ul>
<li>Setiap job selesai dihitung otomatis; lihat riwayat di aplikasi driver.</li>
<li>Cash job: setor sesuai ketentuan koloni ke kasir/Ratu; jangan ditahan untuk pribadi.</li>
</ul>
<h4>Keluhan pelanggan</h4>
<ul>
<li>Terima dengan tenang, catat identitas &amp; isi keluhan, arahkan ke Ratu.</li>
<li>Jangan berdebat — dokumentasikan dengan foto jika perlu.</li>
</ul>''')

ensure_quiz(cid, s4, 'Kuis: Pemahaman Onboarding Kurir & Angkutan', 42, [
    ('Siklus job yang benar adalah...', [
        'Menunggu -> Diantar (ambil job) -> Sampai -> Selesai',
        'Sampai -> Diantar -> Menunggu',
        'Selesai -> Diantar -> Sampai',
        'Diantar -> Sampai -> Selesai (tanpa menunggu)',
    ], 1),
    ('Jika paket terlihat rusak saat Anda terima dari pengirim, yang harus dilakukan adalah...', [
        'Tetap antar karena itu bukan urusan saya',
        'Lapor ke Ratu/aplikasi dengan foto sebelum diantar',
        'Buka paket dan cek isinya sendiri',
        'Minta pengiriman ulang tanpa laporan',
    ], 2),
    ('Kewajiban terpenting saat mengantar adalah...', [
        'Mengantarkan secepat mungkin walau melanggar rambu',
        'Keselamatan: helm, kecepatan wajar, tidak main HP saat jalan',
        'Mendahulukan pesanan yang bayar cash',
        'Bisa menolak job tanpa alasan',
    ], 2),
    ('Ongkir job ditentukan oleh...', [
        'Pengemudi saat itu juga',
        'Pelanggan yang menawar',
        'Sistem koloni / Ratu — bukan sepihak',
        'Acak berdasarkan jarak favorit',
    ], 3),
    ('Kapan Anda boleh menekan "Sampai" di aplikasi?', [
        'Saat paket berangkat dari tempat pengirim',
        'Setelah penerima benar-benar menerima paket/penumpang turun',
        'Saat masih di tengah jalan',
        'Setelah uang dikomisi diterima',
    ], 2),
])

print(f'\nKursus "{COURSE_NAME}" selesai (id {cid}).')
