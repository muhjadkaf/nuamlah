# Wawancara Fondasi Platform Sarang Semut

> Status: **berjalan** (mulai 30 Nov 2026)  
> Sumber: jawaban owner pada sesi wawancara. Dokumen ini adalah catatan keputusan awal;
> poin yang masih ambigu ditandai untuk klarifikasi lanjutan.

## 1. Visi & batas platform

| # | Pertanyaan | Jawaban owner | Catatan tindak lanjut |
|---|---|---|---|
| 1 | Definisi Sarang Semut | **Semua itu** (platform komprehensif). | Perlu dirumuskan jadi kalimat visi tunggal saat finalisasi. |
| 2 | Target pengguna utama | **Campuran/generik**. | Fondasi tidak boleh mengasumsikan satu industri. |
| 3 | Batas inti vs vertikal | **Semuanya inti Sarang Semut**. Penerapan tidak menambah fitur, **hanya rebranding**. | Ini keputusan kuat; perlu diuji terhadap modul vertikal yang sudah ada (`lokalmart_*`, `namlah_jastip`, dll.) dan biaya pemeliharaan inti. |
| 4 | Branding/naming inti | Tetap memakai branding **koloni** dan **Sarang Semut**. Jika tanpa LokalMart/organisasi lain, platform tetap berjalan dengan branding **Namlah Institute**. | Perlu bedakan: branding default platform vs identitas legal/organisasi penerapan. |

## 2. Model organisasi & unit kerja

| # | Pertanyaan | Jawaban owner | Catatan tindak lanjut |
|---|---|---|---|
| 5 | Unit organisasi | Unit/organisasi yang memakai platform bisa berteman/bergabung koloni atau tidak, seperti media sosial. Keputusan ada di **Ratu tiap koloni**. | Perlu definisi "berteman", "bergabung", dan bedanya dengan aliansi. |
| 6 | Hierarki | Hierarki hanya ada satu: **Administrator** (akses semua data & semua koloni) dan **Ratu koloni** (satu atau banyak, akses data koloninya dan data aliansinya). | Perlu konfirmasi: apakah tidak ada role operasional lain di hierarki formal, atau role operasional ada tapi di bawah Ratu? |
| 7 | Relasi antar unit | Aliansi antar koloni membuat data otomatis terbuka untuk dua koloni beraliansi: anggota koloni 1 bisa membeli produk koloni lain dan berkomunikasi dalam satu Discuss/komunitas; bisa saling melihat pesan/anggota/semut. | Perlu batasan keamanan/privasi: "segala datanya" perlu dirinci; keuangan sudah dikecualikan di #9. |
| 8 | Pendirian koloni baru | Koloni baru hanya bisa dibuat oleh **Ratu koloni**. Ratu menjadi Ratu di dua koloni itu. | Perlu aturan: apakah Ratu mana pun bisa buat koloni baru tanpa validasi admin? Dampak ke spam/ governance. |
| 9 | Data terpisah | Data terpisah hanya **keuangan**, diatur oleh **analytic account**; yang mengakses hanya Ratu koloni. | Bertentangan dengan ekspektasi umum ACL (data personal, bukti, log juga sensitif). Perlu klarifikasi tegas. |

## 3. Identitas, peran, dan membership

| # | Pertanyaan | Jawaban owner | Catatan tindak lanjut |
|---|---|---|---|
| 10 | Identitas anggota | Setiap orang harus punya **satu ID** (Semut-ID), lalu bisa punya banyak peran di banyak koloni yang beraliansi. | Perlu definisi perilaku lintas koloni non-aliansi. |
| 11 | Peran inti | Peran inti: **Ratu** dan **Administrator** (mungkin diistilahkan **Raja Koloni**; superuser, akses seluruh koloni/data tanpa izin dan tanpa perlu aliansi). | Perlu konfirmasi istilah resmi: Administrator/Raja Koloni. Juga perlu memetakan role operasional (kasir, kurir, dll.) sebagai role di bawah gate, bukan hierarki inti. |
| 12 | Membership aktif | Seseorang dianggap member aktif hanya melalui **membership gate**, kecuali Administrator membuat koloni/user sendiri lewat backend dan menambahkan peran. Jalur normal wajib membership gate; setiap peran punya alur sendiri. | Pengecualian backend perlu audit log kuat. |
| 13 | Onboarding | Daftar akun → pilih koloni → menjadi Semut-ID biasa → melihat menu → jika menu butuh hak akses peran ID, mengikuti langkah yang ditentukan membership gate. | Selaras dengan model gate template/membership. |
| 14 | Akses orang luar | Portal user pakai QR code bisa akses katalog & produk, bisa beli/masukkan keranjang, cukup dengan nomor telepon. | Perlu klarifikasi: identitas tamu disimpan sebagai lead/member ringan? Batas data & checkout? |

## 4. Pintu Project Template & alur kerja

| # | Pertanyaan | Jawaban owner | Catatan tindak lanjut |
|---|---|---|---|
| 15 | Definisi "pekerjaan penting" / wajib template | Pekerjaan yang **memerlukan validasi Ratu atau Admin** dan/atau **butuh proof of work** harus dibuat dari template. Contoh: kurir, misi, daftar user/peran, dan segala hal yang membutuhkan review & pantauan Ratu/Admin. | Perlu daftar resmi kriteria "penting"; default aman: jika butuh approval/proof/audit, wajib template. |
| 16 | Template wajib sejak awal | Template dibutuhkan sejak awal. **Aktivitas bukan template**; Aktivitas adalah **menu yang digunakan Ratu untuk mengatur template apa saja yang digunakan di koloninya**. Di dalam Aktivitas ada template lain: survei produk, jastip, survei lokasi, pendaftaran semut, pengiriman, validasi produk, kurasi katalog, dll. Terutama hal yang dilakukan oleh **peran Semut/peran-ID** dan yang tidak dilakukan Ratu secara langsung, termasuk onboarding e-learning. | Perlu model data: "Aktivitas" = katalog/kontrol penerapan template per koloni; template = definisi SOP. |
| 17 | Field wajib template | Field wajib **berbeda per tipe template**. Potensi field akan dikembangkan agar masuk sebagai template standar untuk tipe-tipe tertentu. | Perlu inventaris tipe template + skema field minimum per tipe. |
| 18 | Hasil template | Template dapat melahirkan **project task** jika memang diperlukan misi/assignee, atau melahirkan **record langsung** jika tidak dibutuhkan assignee. | Semua hasil tetap harus terikat jejak template/audit; record langsung perlu referensi `template_id`/event. |
| 19 | Proof & approval | Bukti dicantumkan pada template. Contoh misi kurir: QR produk yang dikirim → GPS lokasi tujuan → QR Semut-ID penerima. Scan QR produk oleh kurir menampilkan tujuan; scan QR penerima saat sampai menyelesaikan misi dan memicu notifikasi ke Semut-ID penerima. Yang boleh approve/reject: **Ratu dan Admin**. Jika stage adalah pembelian barang, menunggu **konfirmasi Semut-ID pembeli** sebelum pengiriman. | Perlu model proof per stage, tipe proof (QR/GPS/foto/konfirmasi pihak), dan aturan notifikasi/event. |
| 20 | SLA/reminder/eskalasi | Diperlukan reminder dan mekanisme otomatis lain, tetapi tetap dapat dipantau oleh Admin dan Ratu melalui menu **Aktivitas**. | Perlu definisi overdue, eskalasi, gagal, retry, dan siapa penerima notifikasi. |
| 21 | Kelola template | Yang boleh membuat dan mengubah template: **Admin**. Ratu punya izin untuk **mengaplikasikan template ke koloninya**. Template punya **masa berlaku, versi, dan riwayat perubahan**. | Perlu bedakan "template platform global" vs "penerapan template di koloni"; Ratu tidak ubah definisi global, hanya aktifkan/konfigurasi sesuai izin. |

## 5. Discuss sebagai media sosial komunitas

| # | Pertanyaan | Jawaban owner | Catatan tindak lanjut |
|---|---|---|---|
| 22 | Bentuk Discuss | Campuran: **forum + chat internal + media sosial komunitas + akses e-learning** yang mudah, seperti **gamification e-learning** yang mobile-friendly. Discuss menggunakan **LiveKit** untuk telepon/video call dan bisa **mengundang user eksternal**. | Perlu arsitektur LiveKit, kebijakan undangan eksternal, dan batas fitur e-learning gamification di fase awal. |
| 23 | Isi Beranda | Segala macam aktivitas; yang terpenting **postingan Ratu diberi label/prioritas lebih tinggi**. | Perlu definisi algoritma/aturan prioritas feed dan badge Ratu. |
| 24 | Artikel | Artikel bisa **lintas aliansi**. Yang **menulis dan mempublikasikan adalah Ratu**. | Perlu klarifikasi: apakah Admin juga bisa? Apakah ada draft/review internal sebelum publish? |
| 25 | Pesan/DM | Jika **Ratu**, bisa DM antar Ratu **tanpa aliansi**. Jika **aliansi** terjadi, setiap **Semut-ID antar aliansi bisa komunikasi**. Setiap Semut yang telah memiliki **peran-ID** punya logo/tanda. | Perlu aturan privasi, blokir/report, retensi, dan DM eksternal via LiveKit/invite. |
| 26 | Forum | Forum seperti artikel tetapi lebih bebas: **semua orang bisa membuka forum sendiri**. Forum e-learning sama dengan **diskusi aktif untuk setiap kelas yang sudah ada** dan memberikan **review/bintang** untuk kelas e-learning. | Perlu moderasi anti-spam, kategori forum, dan kaitan forum kelas ke objek kelas `website_slides`/elearning. |
| 27 | Forum e-learning / kelas | Setiap kelas yang sudah ada memiliki diskusi aktif; kelas bisa diberi review/bintang. (Terkait poin 26) | Perlu konfirmasi apakah pembuatan forum kelas otomatis saat kelas dibuat, dan siapa boleh memberi rating. |
| 28 | Moderasi | Tanggung jawab **Ratu dan Admin**. Diberikan akses tools moderasi termasuk **menyembunyikan** dan **audit log**. | "Tanggung jawab satu..." di jawaban diasumsikan Ratu; perlu konfirmasi. Perlu daftar tindakan: hide, delete, warn, suspend, escalate task. |

## 6. Katalog produk, jasa, dan data master (Usulan)

> Bagian 6–10 di bawah ini adalah **usulan awal** yang saya susun dari wawancara Bagian 1–5. Owner dapat mengoreksi.

| # | Pertanyaan | Usulan jawaban | Dasar wawancara |
|---|---|---|---|
| 29 | Cakupan barang/jasa | **Tidak ada batas industri di inti platform**. Katalog harus siap untuk barang fisik, jasa, digital, langganan, tiket/event, sewa/aset, donasi, dan bundling. Vertikal hanya memilih/menampilkan subset. | #1 generik, #3 semua inti. |
| 30 | Kategori | **Taksonomi global dikunci Admin platform** sebagai baseline; Ratu/unit boleh **mengusulkan kategori baru** lewat template kurasi, tidak langsung publish. Kategori punya kode, parent, tipe, status, dan metadata agar tidak berantakan. | #16 kurasi katalog, #21 Admin ubah template/global. |
| 31 | Template produk | Ya: **barang stok, barang non-stok/konsumsi, jasa per jam/kunjungan/pengiriman, digital/konten, langganan, bundling, donasi, tiket/event, sewa/aset**. Semua sebagai template produk platform. | #3 inti, #17 field per tipe. |
| 32 | Atribut/klasifikasi `product.product` | Minimal: tipe (`goods/service/digital/subscription/rental/bundle`), tracking stok, bisa kirim, bisa dijadwalkan, butuh lokasi, pajak, UoM, kanal (internal/marketplace/katalog/komunitas), pemilik unit, visibilitas aliansi, tag, status kurasi, template sumber, analytic account default. | #9 keuangan terpisah, #7 aliansi berbagi. |
| 33 | Kurasi/publikasi | Semua publikasi produk/jasa penting **wajib lewat task kurasi**. Semut/peran bisa usulkan; Ratu review/approve untuk koloninya; Admin bisa override/audit. Publikasi massal tetap lewat template/import tervalidasi. | #15 wajib template jika review/proof, #19 Ratu/Admin approve. |
| 34 | Multi-organisasi | Default produk **milik unit**. Saat aliansi aktif, produk dapat **terlihat/dibeli lintas koloni aliansi** sesuai kebijakan visibilitas. Harga/stok bisa lokal per unit; fulfillment oleh unit pemilik; pembayaran/analytic mengikuti aturan aliansi-keuangan. | #7 aliansi otomatis, #9 keuangan terpisah. |

## 7. Dashboard admin & kontrol real-time (Usulan)

| # | Pertanyaan | Usulan jawaban | Dasar wawancara |
|---|---|---|---|
| 35 | Level admin | **Administrator/Raja Koloni** (superuser platform), **Ratu** (admin unit/koloni + aliansi), **Auditor/read-only** opsional untuk kepatuhan. Role operasional bukan admin, tapi punya dashboard tugas sendiri. | #6 hierarki inti, #11. |
| 36 | Metrik real-time | Antrian task, proof tertunda, approval tertunda, SLA overdue, pergerakan record, event gate ditolak, membership pending/expired, kurasi produk, moderasi, error integrasi, KPI per template/unit. | #20 reminder/pantau, #15 review/pantauan. |
| 37 | Kontrol admin | Admin/Ratu bisa approve/reject, reassign, minta proof ulang, eskalasi, paksa stage dengan alasan, cabut/grant akses, sembunyikan konten, kirim notifikasi, aktif/nonaktifkan template di koloni. Semua aksi sensitif wajib alasan. | #19, #21, #28. |
| 38 | Audit | Setiap aksi sensitif wajib alasan dan masuk audit log. Admin lihat semua; Ratu lihat koloninya+aliansi sesuai scope; auditor read-only. Retensi default 5 tahun, bisa dikonfigurasi. | #28 audit log, #12 bypass backend perlu audit. |
| 39 | Tampilan | **Backend Odoo sebagai sumber utama**, ditambah ringkasan/dashboard di web/mobile untuk Ratu dan peran operasional. Data sama, bukan dua sistem. | #13 menu/gate, mobile-friendly Discuss. |

## 8. Integrasi, notifikasi, dan kanal (Usulan)

| # | Pertanyaan | Usulan jawaban | Dasar wawancara |
|---|---|---|---|
| 40 | Kanal notifikasi | **In-app wajib**; **WhatsApp/Telegram/email** untuk event penting; **push mobile** untuk tugas/proof/DM. Pilihan kanal mengikuti template event dan preferensi user. | existing modules WA/Telegram/email; #19 notifikasi. |
| 41 | Integrasi eksternal | Inti: **payment, maps/GPS, LiveKit, accounting/analytic, e-learning, storage/file, SSO/OTP opsional**. Shipping/e-commerce/BI sebagai adapter modul. | #19 GPS/QR, #22 LiveKit. |
| 42 | Import/export | Ya, impor massal tervalidasi untuk anggota, unit, kategori, produk, template, stok awal. Format CSV/XLSX; wajib dry-run, error report, dan audit. | #3 fondasi generik, #33 publikasi massal. |
| 43 | API | API untuk Flutter app, web, admin, dan partner terotorisasi. API partner pakai token/scope; endpoint sensitif tetap lewat gate/auth. | `namlah_api` sudah ada, perlu kontrak generik. |

## 9. Keamanan, kepatuhan, dan kualitas data (Usulan)

| # | Pertanyaan | Usulan jawaban | Dasar wawancara |
|---|---|---|---|
| 44 | Data sensitif | Identitas, nomor telepon, alamat, bukti GPS/foto, dokumen, chat/DM, data pembayaran, audit log, credential. Keuangan terpisah; data sensitif lain tetap butuh ACL. | #9 keuangan terpisah, #14 tamu nomor telepon. |
| 45 | Privasi & kepatuhan | Terapkan prinsip UU PDP: tujuan jelas, minimasi data, consent/pemberitahuan, retensi, hak akses/koreksi/hapus sesuai kebijakan, DPIA untuk aliansi/LiveKit/lokasi. | #7 aliansi buka data, #22 LiveKit eksternal. |
| 46 | Kualitas data | Semut-ID unik, normalisasi nomor telepon, dedup, validasi field per template, kategori terkunci, approval kurasi, audit perubahan master data. | #10 satu ID, #30 kategori rapi. |
| 47 | Reliabilitas/offline | Operasi lapangan kritis (scan QR, proof, checklist, draft tugas) harus **offline-capable** dengan antrean sinkronisasi; konflik diselesaikan oleh aturan server/template. | #19 scan QR/GPS, mobile-friendly. |

## 10. Prioritas penerapan (Usulan)

| # | Pertanyaan | Usulan jawaban | Dasar wawancara |
|---|---|---|---|
| 48 | MVP fondasi | 1) **Identitas + membership + role gate**; 2) **Project Template/Task gate + audit**; 3) **Discuss komunitas dasar + katalog/kurasi dasar**. | #12-15, #22-28, #33. |
| 49 | Penerapan pertama | **Komunitas/organisasi generik** dengan satu koloni pilot, lalu aliansi dua koloni, lalu vertikal logistik/marketplace sebagai konfigurasi template. | #2 generik, #7 aliansi. |
| 50 | Indikator "solid & rapi" | Modul baru tidak menyalin logika inti; semua aksi penting punya template/audit; admin bisa melacak pergerakan record real-time; onboarding role jelas; tambah vertikal tanpa fork inti. | #3, #15, #20, #38. |

## Poin yang perlu diklarifikasi berikutnya

1. **"Segalanya datanya terbuka saat aliansi"**: apakah termasuk profil anggota, chat/DM, alamat, riwayat pesanan, bukti tugas, dokumen internal? Keuangan dikecualikan—apa lagi?
2. **Ratu membuat koloni baru = Ratu di dua koloni**: apakah otomatis, atau bisa menunjuk Ratu lain? Bagaimana jika Ratu keluar?
3. **Role operasional**: kasir, kurir, marketer, surveyor, pengajar, moderator—apakah ini role inti platform atau role yang dibuat lewat template/membership?
4. **Administrator backend bypass**: apakah semua bypass wajib tercatat di audit log dan terlihat di dashboard?
5. **Pembelian lintas koloni beraliansi**: siapa yang menerima pembayaran, siapa yang fulfill, bagaimana analytic account/pajak/komisi?
6. **"Penerapan hanya rebranding"**: apakah modul domain spesifik (logistik, angkot, jastip, akuntansi khusus) tetap dianggap inti, atau dikemas sebagai konfigurasi/template inti?
7. **Istilah resmi superuser**: "Administrator" atau "Raja Koloni"?
8. **Aktivitas vs Template**: "Aktivitas" = menu kontrol Ratu untuk memilih/menerapkan template di koloninya; "Template" = definisi SOP global/platform. Perlu konfirmasi istilah UI dan model datanya.
9. **Record langsung tanpa assignee**: record yang lahir dari template tapi bukan task tetap wajib punya `template_id`, versi template, event/audit, dan status yang bisa dipantau.
10. **Proof per stage**: perlu katalog tipe proof (QR produk, QR Semut-ID, GPS, foto, file, teks, konfirmasi pembeli, dll.) dan aturan validasinya.
11. **Stage konfirmasi pembeli**: saat pembelian, buyer Semut-ID jadi gate sebelum pengiriman—perlu definisi timeout, batal, dan notifikasi.
12. **Hak Ratu pada template**: Ratu bisa "mengaplikasikan template ke koloninya"—apakah boleh konfigurasi parameter terbatas (SLA, assignee default, aktif/nonaktif) tanpa mengubah definisi global?
13. **LiveKit & user eksternal**: siapa boleh mengundang eksternal, durasi/izin akses, rekaman, dan apakah tamu eksternal masuk audit log?
14. **DM Ratu lintas non-aliansi**: apakah berlaku untuk semua Ratu di platform, atau hanya Ratu yang saling terhubung/kontak?
15. **Forum bebas vs spam**: semua orang bisa buka forum—perlu aturan naming, kategori, rate limit, laporan, dan moderasi cepat.
16. **Review/bintang e-learning**: siapa boleh memberi rating (anggota yang selesai kelas?), satu kali atau bisa ubah, dan apakah mempengaruhi rekomendasi/sertifikat?

## Status wawancara

- [x] Bagian 1: Visi & batas platform (1–4)
- [x] Bagian 2: Model organisasi & unit kerja (5–9)
- [x] Bagian 3: Identitas, peran, membership (10–14)
- [x] Bagian 4: Pintu Project Template & alur kerja (15–21)
- [x] Bagian 5: Discuss sebagai media sosial komunitas (22–28)
- [x] Bagian 6: Katalog produk, jasa, data master (29–34) — *usulan*
- [x] Bagian 7: Dashboard admin & kontrol real-time (35–39) — *usulan*
- [x] Bagian 8: Integrasi, notifikasi, kanal (40–43) — *usulan*
- [x] Bagian 9: Keamanan, kepatuhan, kualitas data (44–47) — *usulan*
- [x] Bagian 10: Prioritas penerapan (48–50) — *usulan*
