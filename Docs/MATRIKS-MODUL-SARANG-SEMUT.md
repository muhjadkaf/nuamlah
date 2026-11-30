# Matriks Modul Sarang Semut

> Status: **DRAFT** (30 Nov 2026)  
> Tujuan: memetakan modul yang ada menjadi inti platform, vertikal, infra, atau
> kandidat generalisasi, berdasarkan wawancara fondasi dan dependensi saat ini.

## 1. Kriteria klasifikasi

| Kelas | Arti | Aturan |
|---|---|---|
| **Inti platform** | Fondasi generik Sarang Semut | Tidak boleh bergantung pada vertikal; naming/kontrak generik. |
| **Inti domain generik** | Domain kerja yang menurut owner termasuk inti, tapi implementasinya masih spesifik | Perlu generalisasi nama, model, dan konfigurasi; jangan fork per pelanggan. |
| **Vertikal/adaptor** | Penerapan merek/industri/instansi tertentu | Boleh bergantung pada inti; inti tidak boleh bergantung padanya. |
| **Infra/teknis** | Tema, bridge, tooling, integrasi pendukung | Dipertahankan bila mendukung inti; dievaluasi jika sempit. |
| **Legacy/kandidat lepas** | Modul sempit, historis, atau duplikatif | Audit sebelum dipertahankan di roadmap inti. |

## 2. Matriks modul

| Modul | Dependensi utama | Kelas | Catatan fondasi |
|---|---|---|---|
| `namlah_core` | project, sale, account, website_blog, mail | Inti platform | Fondasi data bersama; perlu dirapikan agar tidak jadi "tempat semua hal". |
| `namlah_project` | namlah_core, project | Inti platform | Owner `project.*` dan `x_namlah.work.template`; pintu gate utama. |
| `namlah_hr` | hr, namlah_core | Inti platform | Struktur unit/anggota kerja; selaras dengan ADR-002. |
| `namlah_membership` | namlah_core, namlah_hr, namlah_project, namlah_accounting, namlah_security | Inti platform | Gate aktivasi role/Semut-ID/membership. |
| `namlah_security` | namlah_core | Inti platform | ACL/policy/audit. Perlu diperluas untuk audit reason & scope aliansi. |
| `namlah_api` | namlah_core, namlah_project, namlah_email, namlah_wallet, project, mail, auth_totp, namlah_security | Inti platform | Kontrak API/mobile/web. Perlu dipisah domain handler tetap rapi. |
| `namlah_discuss` | mail, namlah_api, namlah_telegram, namlah_core, website_slides | Inti platform | Fondasi Discuss/komunitas/e-learning forum; perlu IA Sarang Semut. |
| `namlah_catalog` | namlah_core, namlah_security, namlah_project, namlah_whatsapp, namlah_theme, namlah_hr, sale, stock | Inti platform | Katalog/kurasi/submission; perlu taxonomy generik dan kurangi ketergantungan tema/WA. |
| `namlah_accounting` | base, account, account_usability, product, namlah_core, namlah_catalog, namlah_jastip | Inti domain generik | Akuntansi inti; ketergantungan ke `namlah_jastip` perlu dievaluasi (balik arah/domain). |
| `namlah_wallet` | loyalty, sale_loyalty, namlah_core, mail | Inti domain generik | Dompet/loyalty generik jika dipakai lintas vertikal. |
| `namlah_email` | namlah_core, mail | Inti platform | Kanal notifikasi. |
| `namlah_telegram` | base_setup, namlah_core, namlah_project, namlah_email, namlah_portal_auth, sale_management, project, mail | Inti platform | Kanal notifikasi/bot; perlu abstraksi kanal notifikasi. |
| `namlah_whatsapp` | base_setup, namlah_core, namlah_project, sale_management, project, mail | Inti platform | Kanal notifikasi; perlu abstraksi kanal notifikasi. |
| `namlah_qr` | namlah_api, website, namlah_subscription | Inti platform | QR identitas/akses; selaras dengan proof scan. |
| `namlah_qr_trace` | namlah_api, sale | Inti domain generik | Trace QR produk/pengiriman; potensial jadi proof engine. |
| `namlah_portal` | portal, website, namlah_core | Inti platform | Basis portal. |
| `namlah_portal_auth` | portal, website, namlah_core, namlah_api, namlah_email | Inti platform | Auth portal/tamu/anggota. |
| `namlah_portal_member` | namlah_portal | Inti platform | Portal anggota. |
| `namlah_portal_ratu` | namlah_portal, namlah_core, namlah_project, project | Inti platform | Dashboard/kontrol Ratu. |
| `namlah_portal_komunitas` | namlah_portal, website_blog, website_forum | Inti platform | Permukaan komunitas; perlu selaras dengan Discuss/LiveKit. |
| `namlah_portal_umkm` | namlah_portal, sale, mail | Inti domain generik | "UMKM" adalah istilah vertikal; generalisasi menjadi portal pelaku usaha/penyedia. |
| `namlah_portal_kasir` | namlah_portal, namlah_project, sale, mail | Inti domain generik | Peran operasional; aktif lewat membership gate. |
| `namlah_portal_driver` | namlah_portal, namlah_api, namlah_project, project, mail | Inti domain generik | Peran operasional/logistik; generalisasi istilah. |
| `namlah_web_backend` | namlah_core, namlah_security, namlah_views, namlah_project, namlah_catalog, namlah_telegram, project | Inti platform | Backend web/admin; perlu jadi dashboard kontrol real-time. |
| `namlah_website` | website, namlah_core | Inti platform | Permukaan web publik/komunitas. |
| `namlah_web` | website | Infra/teknis | Perlu audit overlap dengan `namlah_website`/`lokalmart_web`. |
| `namlah_views` | namlah_core, namlah_project, project, sale, account | Inti platform | View bawaan; perlu disiplin ownership (Project view sudah pindah ke namlah_project). |
| `namlah_theme` | (tidak ada) | Infra/teknis | Tema; pastikan tidak bocor ke kontrak data inti. |
| `namlah_email_theme` | mail | Infra/teknis | Tema email. |
| `namlah_subscription` | namlah_core | Inti domain generik | Langganan generik. |
| `namlah_violin_elearning` | website_slides, website | Vertikal/adaptor | Nama sangat spesifik; kandidat digeneralisasi ke `namlah_elearning`/template konten. |
| `namlah_ebook` | website, portal, namlah_core, namlah_security, namlah_portal, namlah_api | Inti domain generik | Konten digital/pustaka; generik jika tidak terikat merek. |
| `namlah_cctv` | website, portal, namlah_core, namlah_security, namlah_portal, namlah_api | Inti domain generik | Perangkat/lokasi monitoring; butuh gate keamanan kuat. |
| `namlah_jastip` | namlah_core, namlah_security, namlah_project, namlah_catalog, namlah_api, sale, website | Inti domain generik | Domain logistik/layanan; generalisasi sebagai "titip/belanja/pengiriman layanan". |
| `namlah_angkot` | website | Vertikal/adaptor | Sangat spesifik; jadikan modul contoh/vertikal transport lokal. |
| `namlah_pinjam` | namlah_core, namlah_security, namlah_project, namlah_catalog, namlah_api, namlah_whatsapp, namlah_qr_trace, stock, project, mail | Inti domain generik | Peminjaman/aset; generik bila dinamai netral. |
| `akademi_core` | website_slides, website_forum, gamification, namlah_api, namlah_security | Inti domain generik | E-learning/gamification; selaras dengan Discuss e-learning. |
| `semut_academy_bridge` | gamification, namlah_api, website_slides, website_forum | Infra/teknis | Bridge; evaluasi apakah bisa dilebur ke akademi/discuss. |
| `lokalmart_company` | namlah_core | Vertikal/adaptor | Branding/struktur perusahaan LokalMart; tidak boleh jadi dependensi inti. |
| `lokalmart_web` | website | Vertikal/adaptor | Web LokalMart; vertikal. |
| `namlah_lokalmart_accounting` | namlah_accounting, l10n_id, account_usability | Vertikal/adaptor | Paket akuntansi LokalMart/lokal Indonesia; adaptor di atas accounting inti. |
| `arabiyyun_web` | website | Vertikal/adaptor | Website vertikal spesifik. |
| `pandu_abi_prokercab` | project, hr, namlah_core, namlah_hr | Vertikal/adaptor | Sangat spesifik organisasi; contoh vertikal, bukan inti platform. |

## 3. Temuan dependensi penting

1. **Inti sudah cukup kuat di sekitar `namlah_core`, `namlah_project`, `namlah_api`, `namlah_security`, `namlah_membership`.**
2. **`namlah_accounting` bergantung ke `namlah_jastip`** — perlu dibalik/dipecah agar akuntansi inti tidak tergantung domain jastip.
3. **`namlah_catalog` bergantung ke `namlah_whatsapp` dan `namlah_theme`** — notifikasi/tema sebaiknya lewat hook/event, bukan dependensi keras.
4. **Ada modul vertikal LokalMart** (`lokalmart_company`, `lokalmart_web`, `namlah_lokalmart_accounting`) — harus tetap di luar inti.
5. **Ada modul sangat spesifik** (`namlah_violin_elearning`, `namlah_angkot`, `pandu_abi_prokercab`, `arabiyyun_web`) — kandidat adaptor/contoh, bukan fondasi generik.

## 4. Keputusan arah (sesuai wawancara)

- Owner menyatakan "semua inti, penerapan hanya rebranding". Secara praktis, ini diterjemahkan menjadi:
  - **Kapabilitas domain generik** (logistik, kasir, katalog, e-learning, pinjam, CCTV, wallet) tetap di platform sebagai modul inti domain.
  - **Nama/branding/konfigurasi spesifik vertikal** harus dihapus dari inti.
  - **Implementasi pelanggan/organisasi tertentu** menjadi profil konfigurasi, seed data, atau modul adaptor tipis.

## 5. Prioritas rapikan

| Prioritas | Aksi | Target |
|---|---|---|
| P0 | Audit import/runtime dependency ke `lokalmart_*` dari modul inti | Tidak ada inti bergantung vertikal |
| P0 | Pecah dependensi `namlah_accounting -> namlah_jastip` | Akuntansi inti netral |
| P1 | Jadikan notifikasi sebagai event/hook (`namlah_whatsapp`, `namlah_telegram`, `namlah_email`) | Modul bisnis tidak hard-depend kanal |
| P1 | Generalisasi nama modul/domain spesifik (`namlah_violin_elearning`, `namlah_angkot`, portal UMKM) | Naming generik |
| P2 | Definisikan profil penerapan (config/seed) untuk LokalMart dan vertikal lain | Rebranding tanpa fork fitur |