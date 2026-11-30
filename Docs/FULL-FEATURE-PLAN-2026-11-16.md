# Audit Fitur `/app` & Planning Per Fase (16 Nov 2026)

> **Addendum 2026-11-27:** Basis lama pasca reset DB `namlah_v2` sudah tidak aktif; DB aktif sekarang adalah `nml` (port 8071). Dokumen ini dibiarkan apa adanya sebagai catatan historis 16 Nov 2026.
> Status terbaru: [`MENU-MATRIX.md`](MENU-MATRIX.md) + 31 doc per menu di [`menus/`](menus/) (mis. [`menus/kasir.md`](menus/kasir.md)); smoke test di [`MENU-SMOKE-2026-11-27.md`](MENU-SMOKE-2026-11-27.md).
> Beberapa tanda ❌ lama sudah tidak berlaku: log WhatsApp, Kurasi Katalog, dan KPI admin kini memiliki API di kode saat ini (`/api/whatsapp/logs`, `/api/products/move`, `/api/admin/stats`). Rincian status dan gap terkini ada di matriks serta doc per menu; tabel dan narasi di bawah ini tidak diperbarui.
> **ADR-002 §11.1 (30 Nov 2026):** rencana "koloni = `res.company`" di bawah
> superseded — satu company pembukuan; koloni = `hr.department` + kode koloni
> + membership `active`, dengan approval wajib sebelum role aktif.

Basis: kode `apps/namlah_app/lib` per 16 Nov 2026 pasca reset DB (`namlah_v2`),
auth seleksi, dan `/api/livekit/token`.

## Status ringkas

| # | Fitur / layar | Endpoint utama | Status | Catatan |
|---|---|---|---|---|
| 1 | Beranda (Home View Sarang Semut) | `/api/auth/identity`, `/api/kanban/tasks`?, `/api/products/submissions?scope=queue` | ⚠️ Layout jadi, data `0` | DB kosong → KPI tampil 0 (wajar); belum ada endpoint kontak/count admin |
| 2 | Katalog Koloni | `fetchCatalogPage` / `fetchCatalog`, `fetchCategoryTree` | ✅ UI ok, data kosong | Menunggu seed katalog baru via app |
| 3 | Komunitas (native Kabar/Artikel/Forum) | `/api/posts`, `/api/articles`, `/api/forum/spaces` | ⚠️ UI ok, konten kosong | Route `/api/forum/spaces` & `/api/articles` tetap valid |
| 4 | Komunitas → Channel (chat) | `/api/discuss/channels`, `/messages`, `/message`, `/seen` | ✅ bekerja (menunggu data) | Screenshot pengguna: 403 dari `get_actor` — untuk admin belum semut-linked |
| 5 | Komunitas → Telepon (LiveKit) | `/api/livekit/token` | ✅ infrastruktur siap | Belum diuji 2-user sesungguhnya pasca deploy |
| 6 | Peta Koloni (map_screen) | `fetchMapData`*? | ⚠️ | Belum dicek apakah map butuh data koloni — kosong → list kosong |
| 7 | Akun (profile screen) | `identity` + `updateProfile` | ✅ bekerja | Edit profil (nama/HP/foto) aktif |
| 8 | Role switcher (Ganti Role) | `/api/roles` (POST `roleCode`) | ✅ bekerja | Koloni switcher via `/api/koloni/join` (baru: approval Ratu) |
| 9 | Ganti Koloni | `/api/colonies/<code>/join` | ✅ baru (approval-ready) | Menunggu Ratu terdaftar menerima/menolak |
| 10 | Jejaring Koloni (NetworkScreen) | `/api/koloni/network` | ⚠️ UI ok, data kosong | Butuh koloni mitra dibuat dulu |
| 11 | Validasi Produk (RatuScreen) | `/api/products/submissions?scope=queue` | ⚠️ | Untuk role ratu/admin; DB kosong → Antrean 0 |
| 12 | Misi Namlah (Aktivitas) | `x_namlah.koloni.project` + `project.task` (kanban) | ❌ | Konsep & API baru butuh divalidasi (lihat pertanyaan ke owner di bawah) |
| 13 | WhatsApp log | tidak ada endpoint GET dari app | ❌ | Backend Odoo punya `namlah_whatsapp` — perlu expose |
| 14 | Partner dir (umkm screen) | tidak ada route yg teramati | ❌ | Belum ada implementasi |
| 15 | Onboarding | `/api/auth/registerSemut` | ✅ | alur pendaftaran PIC baru tinggal diuji |
| 16 | Kurasi Katalog (Kurasi) | not directly used in menus | ❌ | Halt to design |
| 17 | Call bubble (panel chat + telepon) | livekit token | ⚠️ | Test 2-device pending |
| 18 | Url rewrite untuk log in (/kolonisever) | n/a | — | N/A |
| 19 | KPI admin konten | none | ❌ | Butuh endpoint baru `/api/admin/stats` dll. |

\* detail import kredensial/server tidak diverifikasi di script; berdasarkan analisis file.

## Critical gap sebelum owner test

1. **Hak akses admin**: setelah reset, admin (`SMT-NAMLAH-INSTITUTE`) terdaftar sebagai `admin` membership di `namlah_institute`, tetapi API untuk mitra/koloni semut tetap butuh semut-ID. Untuk membuat fitur di koloni `namlah_institute`, buat akun-koloni baru (demo koloni child) via app sendiri (atau keputusan untuk membebaskan admin lintas-koloni).
2. **Kanban/Misi**: `x_namlah.koloni.project` & task model ada, tetapi UI `Aktivitas` masih menampilkan fases/tugas per project yang ditentukan manual; belum ada project "Namlah Institute" dan command untuk membuatnya.
3. **Katalog kosong**: 17.530 produk hilang setelah reset — model/tetap utuh, data = kosong. PIC Ratu harus re-seed ulang via app (atau import ulang).
4. **Tidak ada endpoint count umum untuk KPI admin**: beranda KPI tampil nol — wajar, tapi tidak informatif.

## Planning per fitur (prioritas & dependencies)

### A. Beranda (Sarang Semut Home View)
**Goal**: admin melakukan tugas harian dari satu halaman.

1. **Ambil KPI dari server** — tambah (masih di-info sebagai asal data status backend):
   - `semut terdaftar` = jumlah `res.partner.x_namlah_is_koloni=true` (koloni count) atau count membership aktif;
   - `menunggu validasi` = product_submissions pending;
   - `order hari ini` = sale.order hari-ini company-scoped;
   - `tugas saya` = project.task due | user_id me.
   Perlu endpoint baru **`/api/admin/stats`** atau gabungkan beberapa get.

2. **Hot-path quick-action**: tampilkan ikon dinamis per role (Ratu vs Admin Institute):
   - Ratu: Antrean submission → KoloniRatuShortcuts
   - Admin: KPI global, Jejaring, WhatsApp Log, Partner, Kurasi (nested pattern approval)

3. **Data widget**: tampilkan KPI asli saat ada, `0` tetap (bukan placeholder) saat kosong. Tidak pernah menampilkan teks kosong untuk koloni.

### B. Katalog Koloni (`fetchCatalog`, `fetchCategoryTree`)
**Goal**: publikasi produk koloni ke seluruh jaringannya.

1. **Re-seed katalog**: PIC Ratu memasukkan produk + gambar via RatuScreen/Kartu katalog (atau import via CSV di Odoo — cepat).
2. **Connect empty-state**: jika katalog kosong, app menampilkan empty-state dengan tombol "Tambah produk pertama" → wizard quick-setup (bisa pakai `namlah_catalog` Ratu flow).
3. **Buat kategori**: `fetchCategoryTree()` harus men-display prompt untuk membuat root kategori ("Makanan", "Jasa", "Kurir") — tidak ada; tambahkan action "New Category" di Odoo web untuk Ratu.

### C. Komunitas (Kabar/Artikel/Forum/Channel)
**Goal**: komunitas dapat hidup sebagai publik internal koloni.

1. **Endpoint `/api/articles` + `/api/forum/spaces`** sudah ada — konten masih kosong.
2. **Pesan Channel (/`:/api/discuss/`)**: masih perlu diuji 2 user login secara bersamaan setelah reset.
3. **Sub-thread / Forum Reply**: masih bisa (POST /api/forum/spaces/:id/posts/:id/reply).
4. **Belum ada "Pengumuman"** di channel level: check `namlah_discuss.is_readonly` untuk announcement baru flagged (`Kabar Koloni`).

### D. Telepon/panggilan (LiveKit)
**Goal**: user di koloni dapat bertanya via voice.

1. **Test 2-user end-to-end** dengan 2 sesi (admin + Ratu baru) — paling lambat 1 hari.
2. **Room names**: `namlah-call-<sesi>-<id>-<random>` — sudah otomatis untuk admin/komunitas, tapi memerlukan spawn session.
3. **Ringtone / undangan**: tidak ada — LiveKit butuh pemicu "call me back".
4. **Maksima channel**: untuk koloni besar perlu rencana hybrid — prototipe LiveKit SFU sudah terpasang (services `NamlahLiveKit` + `RtcService`); butuh uptime monitoring agar tak putus.

### E. Pesanan (checkout)
**Goal**: alur pesanan benar-benar berfungsi.

1. **Flow: user pilih produk → keranjang → checkout → order ter-create di Odoo**.
2. **Payments**: QRIS (VA/Virtual Account) via Xendit/Others belum ada di backend — checkout saat ini bayar di tempat/COD. Perlu Xendit config atau mockup QRIS.
3. **Notifikasi ke PIC** WhatsApp/Telegram — modul WhatsApp/Telegram belum dikonfigurasi.
4. **Stok multikoloni**: delivery antar koloni jasa/bikir belum di-usable.

### F. Ratu/Admin tools (Validasi, Kurasi, Jejaring)
**Goal**: admin Ratu/Institute/Koloni mampu memproses produk & koloni secara remote.

1. **Validasi Produk**: backend queue pending → approve/reject → gambar bisa masukkatolog.
2. **Kurasi Katalog**: ratu memilih produk penerbitan untuk koloni (menu `Kurasi Katalog` di X-Namlah Katalog Odoo).
3. **Jejaring**: proposeLink antara 2 koloni → approval budak.
4. **Kurasi Mega**: Ratu Mega butuh approval pihak PT LKB — perlu aksi khusus; belum di-appoв.

### G. Akun & switch Koloni
**Goal**: user multi-koloni dapat switching kapan saja.

1. **Endpoint `/api/colonies/<code>/join`**: approval Ratu flow — harus melalui DM → Ratu approve.
2. **Ganti role**: switcher di AkunScreen bekerja — cek lewat UI setelah prod switch ke namlah_v2.
3. **Tenant problem**: admin ter-linked `namlah_institute` dulu → `linked role/koloni` belum terjadi. Sampai admin benar-benar jadi member koloni baru, `/api/colonies/requests` 404 untuk user biasa.

### H. Onboarding PIC baru
**Goal**: PIC baru mendaftar sendiri, disetujui admin, lalu aktif.

1. **Daftar**: endpoint `/api/auth/registerSemut` — kolomnya perlu diisi lengkap.
2. **Approval Ratu**: MVP dibuat untuk respond manual lewat Aktivitas screen / RatuScreen.
3. **E-Learning onboarding**: belum ada kursus onboarding di fresh DB; perlu di-set di Odoo (`namlah_violin_elearning`).

### I. WhatsApp/Telegram log
**Goal**: notifikasi database dibaca di app.

1. **Expo**: endpoint `namlah_whatsapp` belum ada di app JSON — butuh block baru di `namlah_api`.
2. **Dummy safe-send test**: mode sandbox level untuk approval via telegram tanpa actual WA.

### J. Partner & Toko
**Goal**: katalog vendor/restoran dilihat.

1. **`hr.department` + `res.partner`** — koloni dibuat lewat membership dengan validasi admin, UMKM sebagai partner; bukan `res.company` per koloni (ADR-002 §11.1) — ada menu backend untuk itu di Odoo Web;
2. **`namlah_portal_umkm`**: portal UMKM belum ada — butuh page baru untuk pendaftaran UMKM.
3. **`namlah_portal_kasir`**: kasir cabang — endpoint & app belum tersedia.

### K. AdminInstitutes admin dashboard
**Goal**: WA/eksekutif melihat KPI bisnis.

1. **KPI**: perlu endpoint statistik (internal Tools endpoint `admin/`).
2. **Koloni member count**; **Produk published count**; **Order count per bulan**.
3. **Jejak**: belum ada reporting framework di fresh DB; perlu di-set via Odoo Web.

### L. Url khusus arsitektur
**Goal**: adminInstitute bisa kelola naming/*.

1. **`namlah_web_backend`**: restriction menurunkan `group_system` untuk menu admin global
2. **Policy akses Control`**: saat DB kosong, semua menu tidak relevan; admin login sekarang masih bisa membuka `/web` dengan opsinya.

## Decision punten (owner)

1. Reset ke `namlah_v2` atau `switch one-liner only` (`mainlocal`)? saat ini belum switch — admin masih melihat data lama.
2. Vaga: hapus katalog (semua abc) saat reset atau re-seed?
3. `admin` tetap person institute — jadi apakah admin perlu company root?
4. KPI yang pentingampilkan: semut terdaftar, order, pesanan, atau semua?
5. Kurikulum onboarding + instansi partner-oth: setupVia Odoo backend atau app terpisah?
6. Telegram/Whatsapp: sandbox atau langsung production?
7. Xendit (atau pembayaran lokal lain) untuk checkout?

## Status pasca-reset (16 Nov 2026)

- [x] Backup `backup-full-20261116-045838.dump` (13.7 MB)
- [x] Rebuild `namlah_v2` fresh (all 134 modules installed)
- [x] `hooks.py lokalmart_company` reset jadi versi clean (koloni `namlah_institute` + admin)
- [x] `namlah_institute` colony (id=15) + admin user 2 -> membership admin linked
- [x] Purge seed `namlah_v2`: 2 PIC demo users, 6 produk contoh, 2 channel koloni pilot, 4 pricelist, `internal_transit_location` null, `res_company_users_rel`, `res_config_settings`, `res_company_id` — semua dihapus + dicommit
- [x] `main.dart.js` sekarang no-store + version query param
- [x] `/app` langsung serve versi terbaru (GPU-verified sha256 match)
- [x] LiveKit server service running; `namlah.lokal.or.id` -> wss://rtc.lokal.or.id
- [x] `namlah.livekit.*` system parameters — done
- [x] Dirty: service `NamlahOdoo` di-stop/-start setelah `-u namlah_api` — yes via elevated script
- [x] `namlah_db` masih belum switch ke v2 — production sekarang; setelah cleanin `namlah_v2` siap dialihkan.
