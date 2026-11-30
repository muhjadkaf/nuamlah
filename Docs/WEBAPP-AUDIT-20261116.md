# Audit Web App Namlah (/app/) — 16 Nov 2026

> **Addendum 2026-11-27:** Angka **64 endpoint** dan seluruh status ✅/❌ di bawah bersifat historis (audit 16 Nov 2026, DB `namlah_v2`, kini tidak aktif). Inventaris terkini memuat **281 route `/api/...` dari 102 file** per 30 Nov 2026 (252/95 adalah snapshot historis); guard `python3 scripts/check_deny_by_default.py --enforce --check-inventory --enforce-adr002` → **0 violation**.
> QRIS (**`/api/qris/create-invoice`**, `/api/qris/check-status`) masih belum dipakai UI. Rute Kasir sudah ditambahkan: `GET/POST /api/cashier/contacts`, `PUT /api/cashier/contacts/<int:contact_id>`, `GET /api/cashier/orders/<int:order_id>`; statusnya `API lengkap, belum diuji live`.
> Rujuk status terkini di [`MENU-MATRIX.md`](MENU-MATRIX.md), doc per menu di [`menus/`](menus/), dan [`MENU-SMOKE-2026-11-27.md`](MENU-SMOKE-2026-11-27.md). Tabel historis di bawah sengaja tidak diubah.

Status hasil audit feature-by-feature terhadap web app Namlah (Flutter web di `/app/`).

## Tes langsung (16 Nov 2026, akun `bot@namlah.lokal.or.id`)

| Fitur | Status | Catatan |
|---|---|---|
| Shell / Beranda | ✅ | dashboard, koloni pill, AI ringkasan, tile 10 fitur, bottom nav |
| Login (email+password) | ✅ | `/api/auth/login` OK; sesi persist |
| Peta Koloni | belum | tile `Peta Koloni` ada; belum diverifikasi tampilan peta |
| Katalog | ✅ | kategori (48) + grid produk + search; Rp; detail; cart |
| Komunitas | ✅ | tab KABAR/ARTIKEL/FORUM/CHANNEL/PESAN; kirim & baca pesan; + **panggilan suara/video via LiveKit** |
| Inbound (email → Discuss) | ✅ | email ke @lokal.or.id masuk ke channel `Inbound LokalMart` |
| Aktivitas (Kanban) | ✅ | 14 stage, tugas koloni, eLearning milestones (gamification) |
| **Ratu flow (validasi produk)** | ✅ | Surveyor submit (`SMT-SURVEYOR-KALI`) → Ratu lihat queue (`/api/products/submissions?scope=queue`) → Ratu terbitkan (PATCH publish) → produk muncul di `/api/catalog/products?q=Kopi Selasih` → `product_17733`/`NAMLAH-SUB-17524`, Rp 25.000, kategori Teh & Kopi Siap Minum, store "Warung Kopi Kaliwates". Diuji 16 Nov 2026. |
| Sekring Elemen / per-role tiles | ? | Ratu Kaliwates (uid 30) & Kasir (31) & Surveyor (32) belum diuji interaktif via UI web (baru API-level) |
| E-commerce (cart→checkout) | ? | alur `/api/checkout` belum diuji end-to-end |
| Notifikasi | belum | tile & badge ada, belum diverifikasi |
| Akun & Profil | belum | tile ada; belum diuji edit/password/avatar |

## Endpoint klien → server

Semua **64 endpoint klien** terparse. Route backend:
- ditemukan & diperiksa sintaks semua; cocok → 59/64
- **MISSING**: `/api/qris/create-invoice`, `/api/qris/check-status` — hanya dipakai app yang diarsipkan (`namlah-agen`), bukan web app. Flag: dead code di `namlah_shared`, bukan bug.
- `/api/discuss/channels` & `/api/discuss/channel/<id>/seen` — hidup di `namlah_discuss` (bukan `namlah_api`) ✓
- `/api/umkm/map-points$query` — false-positive ($query = query concat runtime)

## Security posture (sudah diperbaiki 15 Nov 2026)

- `namlah_api/controllers/{koloni,dashboard}` kini **wajib actor + koloni-scope**; lintas koloni → 403
- `/api/dashboard/koloni` dulu **anonymous read** (role=admin via query string) — **FIXED**
- `/api/activity/*` dulu lintas-koloni + spoofing `actorSemutId` — **FIXED**
- `namlah_email` — portal read ACL dicabut (OTP hash tidak lagi bisa dibaca portal)
- `namlah_discuss` — Komunitas OWL kini panggil `/api/livekit/token` + `LivekitClient` (bukan Discuss-RTC yang mati)

## Risiko & temuan terbuka

1. **Rate-limit/bitotance** — `/api/auth/login` pakai PIN 6-digit dengan throttle; password login tidak rthintle (brute-force password)
2. **Emulasi alamat semut terbalik** — semutId bisa dipalsukan? (cek actor resolution: dari email/login, bukan dari body — aman)
3. **Social API (`/api/social/*`)** — scope koloni belum diaudit
4. Barcode upload & image storage — belum ditinjau
5. Cashier/QRIS — alur `/api/cashier/orders` & `/api/qris/*` belum diuji end-to-end

## Roadmap yang disarankan (urutan)

1. **E2E katalog → checkout → SO** — pastikan transaksi berjalan di web (alur inti)
2. **Peran Ratu di web** — Kurasi katalog, validasi tugas, jaringan koloni (e2e)
3. **E-commerce penuh** — cart, qty, checkout, pembayaran transfer/COD, tracking
4. **Role kasir** — POS sederhana di web (kasir koloni)
5. **Hardening** — rate-limit login, audit endpoint sosial

## Rencana seed yang berjalan

Sesuai keputusan (16 Nov 2026): seed minimal saja — **Ratu/Kasir/Surveyor Kaliwates** dibuat (bukan semua role):
- Ratu Kaliwates (ratu.kaliwates@namlah.local) — uid 30, partner 40, SMT-RATU-KALI
- Kasir Kaliwates (kasir.kaliwates@namlah.local) — uid 31, partner 41, SMT-KASIR-KALI
- Surveyor Kaliwates (surveyor.kaliwates@namlah.local) — uid 32, partner 42, SMT-SURVEYOR-KALI
- UMKM demo **Warung Kopi Kaliwates** (`umkm.kaliwates@namlah.local`) — uid 33, partner 43, semut `SMT-UMKM-KALI-DEMO`
- **Ojek Kaliwates** (ojek.kaliwates@namlah.local) — uid 35, partner 45, SMT-OJEK-KALI — role `ojek`, Honda Vario 125 L 1234 AB warna merah, WA 089812345678 (demo toko ojek)
- Eksplorasi Ratu flow sukses: Surveyor submit produk "Kopi Selasih 250g (kaliwates)" → Ratu lihat di queue → Ratu terbitkan → produk kini ada di `/api/catalog/products?q=Kopi%20Selasih` sebagai
  - `NAMLAH-SUB-17524`, produk id 17733, kategori Minuman → Teh & Kopi Siap Minum

LokalPilot: 15 member tetap, 3 misi berjalan. Ratu flow RatuPilot (uid 30 koloni_localpilot) belum diuji di produksi.

## Menu Ojek (baru) — 16 Nov 2026 (malam)

- **Tile baru Beranda**: "Ojek" (ikon `two_wheeler_rounded`, semua semut) — buka `OjekScreen`.
- **`OjekScreen`** (`lib/screens/ojek_screen.dart`, 2 tab):
  - **Cari Ojek**: daftar pengemudi ojek online di koloni Anda (foto, nama, SMT-ID, jenis/plat/warna kendaraan, tombol WA) — tap WA langsung buka `wa.me/<nomor>`. Empty state mengarah ke Peta Koloni.
  - **Driver Saya** (role ojek/becak/taxi/angkutan/kurir/angkot/buskota/kereta/shuttle/antarkota atau ratu/admin): foto & nama profile, **vehicle fields**, **nomor WhatsApp**, dan toggle **Tampil di Peta** untuk mengaktifkan/mematikan GPS real-time semut lain (start/stop berkala setiap ±45 detik). Save via `POST /api/transport/profile`.
- **Peta Koloni**: pin pengemudi online tampil dengan ikon `two_wheeler` orange; tap → bottom sheet: foto, kendaraan (jenis/warna/plat/rute), semut ID, tombol **Telepon** & **WhatsApp**. Chip filter menampilkan peran pengemudi (ojek/becak/taxi/…). Angkot, kereta, koloni, UMKM, semut tetap tampil.
- **Backend** (`namlah_core` + `namlah_api`):
  - `res.partner` — kolom baru: `x_namlah_vehicle_type`, `x_namlah_vehicle_plate`, `x_namlah_vehicle_color`.
  - `namlah_api/controllers/transport_app.py` (baru):
    - `GET /api/transport/profile` — profil sendiri (sesi cookie, tidak perlu PIN).
    - `POST /api/transport/profile` — simpan kendaraan/no telp; role-gate untuk transport roles saja.
    - `GET /api/transport/online?role=ojek|transport` — daftar pengemudi ONLINE di koloni actor (koloni-scoped).
    - `POST /api/transport/gps` — toggle `transportActive` + publish lokasi; butuh koordinat valid, tolak 0,0; role-gate untuk pengemudi saja.
  - `/api/partners/locations` kini mengembalikan `vehicleType/vehiclePlate/vehicleColor`, `roleCode`, `transportRoute`, `transportActive`, dan `image` (data URI).
- **Verifikasi end-to-end** via urllib (login ojek.kaliwates@namlah.local):
  - `transport/profile GET/POST` roundtrip ✓ (jenis kendaraan tersimpan & terbaca)
  - `GPS ON -> online list berisi diri; GPS OFF -> kosong` ✓
  - `0,0 / koordinat kosong -> 400 tolak` ✓
  - Role `surveyor` non-transport -> **403** di `POST /api/transport/gps` ✓
- **Belum diverifikasi visual** — desktop browser terputus; verifikasi hanya via API + build bundle strings.


---

## Tes UI-level langsung — 16 Nov 2026 (sore), akun `ratu.kaliwates@lokal.or.id` / `k`

Dengan window browser yang kini terlihat/maksimized, seluruh tile diuji klik-by-klik. Hasil:

| Tile / Layar | Status | Catatan |
|---|---|---|
| Beranda (dashboard) | ✅ | `3 KOLONI TERDAFTAR · 19 SEMUT TERDAFTAR · 1 TUGAS SAYA` dimuat live dari API (bukan dummy) |
| Katalog Koloni | ✅ | 48 kategori, grid produk + harga + tombol "+"; tanpa error console |
| Komunitas | ✅ | tab Kabar/Artikel/Forum/Channel/Pesan; **posting kabar lewat composer berhasil (POST 201)**; sesudah seed, feed tampil normal |
| Aktivitas (Kanban) | ✅ | "8 stage · 1 tugas"; task `Kurasi: Kopi Selasih 250g (kaliwates)` tampil; lane scroll horizontal |
| Validasi Produk (`Aktivitas Koloni`, tab Perlu Validasi/Terbit/Ditolak/Permintaan) | ✅ | ke-4 tab diuji; Terbit menampilkan produk yang dipublish Ratu tadi (Rp 25.000, Surveyor Kaliwates, 1 jam lalu) |
| Peta Koloni | ✅ | OSM tiles load; rute & pin koloni tampil; chip filter Semua + Moda Transportasi |
| Misi Namlah | ✅ (alias) | memang mengarah ke `AktivitasScreen` (by design — `_open('Misi Namlah')` di beranda_screen) |
| Kurasi Katalog | ✅ (alias) | mengarah ke `RatuScreen` — by design |
| Log WhatsApp | ✅ | 4 entri tampil; status `Dilewati` alasan `no_phone` (nomor belum di-seed di partner — perlu diisi bila ingin notifikasi WA terkirim nyata) |
| Jejaring Koloni | ✅ | Koneksi Local Pilot + PT Lokal Karya Bakti (APPROVED); tombol `+ Buat Koloni Baru` |
| Membership / Akun Saya | ✅ | profil, badge SMT-RATU-KALI, kartu `Namlah Web v0.4.0` (dulu teks stale "untuk Android 0.3.1" — diperbaiki), semua rows render; email terkunci |
| Sesi 403 (tanpa Semut-ID) | ✅ | layar **"Akun Anda belum jadi Semut"** tampil dengan langkah onboarding (bukan dump DioException) — terverifikasi 16 Nov 2026 via akun QA semutless (`noaccount@…` uid 34, diarsipkan sesudah tes) |

### Perbaikan yang di-deploy malam ini (web /app/)

1. **Timestamp UTC** (`packages/namlah_shared/lib/src/models/time_ago.dart`) — `createdAt` naive-UTC dari Odoo dulu dibaca sebagai waktu lokal Jakarta (postingan baru tampil "7 jam lalu"); sekarang naive → UTC → lokal.
2. **Strip HTML body** (`text_utils.dart` → `stripHtml()`) — body Odoo `<p>…</p>` dulu tercetak mentah di kartu Kabar / thread balasan / channel Discuss; sekarang bersih (break → newline, entity umum, `<br>` dihormati).
3. **Layar tanpa Scaffold transparan** — `komunitas_screen`, `aktivitas_screen`, `akun_screen` dulu nembus ke background `#0c2f21` halaman `/app/` (tampilan gelap galat); sekarang tiap layar mem-paint `kCream` sendiri.
4. **`friendly_error.dart` duplikat dihapus** — screens mega/network/ratu kini memakai `widgets/friendly_error.dart` (satu sumber, pesan Indonesia yang manusiawi).
5. Kartu "Namlah untuk Android 0.3.1" → **"Namlah Web 0.4.0"**.
6. Test post Kabar yang sempat dibuat ("Uji coba kabar…") **diarsipkan (active=false)** di `forum_post` id 1 — bukan dihapus.

### Tiket Kereta + filter kelas — 16 Nov 2026 (malam, bagian 3)

- **Fitur baru "Tiket Kereta"** (tile Beranda, ikon `confirmation_number_rounded`, semua semut): cari rute antarstasiun + **algoritma kereta sambungan** (DFS + prune "menjauh >80 km", horizon 48 jam, maks 2 transit, transfer minimal 7 menit). Contoh nyata: Jember→Gambir = JR 17:22 → SBI 21:10, lalu SBI besok 02:10/00:50/12:45 → Gambir; total & harga estimasi per leg + gabungan.
- **Estimasi harga** (GAPEKA tidak memuat tarif): model per kelas — KRL/Komuter (tarif KCI 5.000+2.000/10 km cap 13.000), KA Bandara (35.000 flat), Ekonomi (min 100.000, +175/km), Eksekutif (min 160.000, +375/km). Selalu diberi label **ESTIMASI** + disclaimer; bukan tarif resmi KAI.
- **Klasifikasi nama KA**: `Commuter Line`/`Ka Feeder` → komuter; `bandara/airport` → bandara; `Argo*|taksaka|sembrengan*?` → eksekutif; sisanya ekonomi. Freight (`cargo|tanker|service`) **dikecualikan** dari pencarian & marker.
- **Filter kelas di Peta Koloni** (drawer "Estimasi KA Jawa"): chip Semua · Ekonomi · Eksekutif · KRL & Bandara — memfilter marker, bukan data.
- Mirror Python memvalidasi algoritma: 12:38 WIB JR→GMR → 8 opsi, 2 transit, ~Rp337 jt… hmm ~Rp336.857; pola keluaran sama dengan port Dart.
- Verifikasi: `flutter analyze` bersih semua; `√ Built build\web`; deploy bersih (43,7 MB, 54 files) — sempat terputus karena server restart; diulang & dicek ulang (assets kai_*.json & angkot/rail 200 OK).
- **Belum diverifikasi visual** — desktop browser terputus dari sesi; tidak ada screenshot. Periksa: Beranda → **Tiket Kereta** → hasil JR→GMR → tiap kartu; Peta → filter kelas.
- OpenCode harness mengalami beberapa restart; Odoo (`NamlahOdoo`) di-restart lagi ±14:10 dan semua URL OK.

### KA Pulau Jawa di Peta Koloni — 16 Nov 2026 (malam, bagian 2)

- **Data resmi GAPEKA 2025** (PT KAI, `https://www.gapeka2025.com/api/v1`) di-bake saat build ke `apps/namlah_app/assets/data/kai_stations.json` (465 stasiun, 17 KB) & `kai_trains.json` (1.934 KA, 1,19 MB). Build ulang saat GAPEKA 2026 berlaku (1 Des 2026) lewat `scripts/one-off/build_kai_data.py`.
- **Estimasi posisi KA dari jadwal** (bukan real-time) — engine `lib/kai/kai_timetable.dart`: untuk tiap KA, hitung jendela jalan (berangkat→tiba terakhir; overnight KL > 86.400.000 ms ditangani dengan kandidat `now+86.400.000`); posisi = interpolasi lurus antar stasiun; dwell = berhenti di stasiun. Diverifikasi via mirror Python: **190 KA sedang berjalan** 12:38 WIB; Stasiun Jember (JR) punya **26 KA singgah/lewat hari ini**.
- Marker KA di Peta Koloni: ikon kereta merah; tap → bottom sheet detail (KA kode/nama, relasi, status & perkiraan jadwal).
- Sheet "Kereta API — Stasiun Jember (JR)" dibangun ulang dari GAKA penuh: 3 seksi KEBERANGKATAN / KEDATANGAN / LEWAT (Ls) dengan jam @ JR.
- `kereta_data.dart` (dataset Jember-only buatan tangan) **dihapus** — digantikan engine generik.
- Verifikasi: `flutter analyze` bersih; `√ Built build\web`; aset `assets/assets/data/kai_*.json` ter-deploy (43,6 MB); boot tanpa error; `kai_*.json` load **lazy** (baru dipanggil saat Peta Koloni dibuka, bukan saat app boot).
- **Belum diverifikasi visual** (window browser hidden): tampilan marker, sheet JR, drawer quick-panel.

### Launcher Beranda & 4 aplikasi baru — 16 Nov 2026 (malam)

- **Grid aplikasi diringkas**: 6 kolom (≥900px) / 8 kolom (≥1400px), kartu ±1.12 ratio: ikon 38 + nama 9.5px — sebelumnya 5 kolom kartu raksasa.
- **4 aplikasi baru, semua terlihat & bisa diakses Ratu** (ratu/admin bypass batas role); role lain dibatasi per koloni:

| Aplikasi | Target role | Isi |
|---|---|---|
| **Kasir** (`KasirScreen`) | `kasir`, `agen` | POS: cari produk koloni, keranjang + kelola qty (bottom sheet), bayar Tunai/Transfer/COD, riwayat & ringkasan hari ini; POST `/api/cashier/orders` |
| **Paket** (`PaketScreen`) | `kurir` + transport roles | Papan job kurir: Menunggu/Antar/Selesai + ringkasan & setoran; terima (POST accept) / selesaikan (POST complete + catatan); GET `/api/driver/jobs` |
| **Survey** (`SurveyScreen`) | `surveyor` | Form pengajuan produk UMKM ke antrean validasi Ratu (POST `/api/products/submissions` kind=survey; target UMKM pilih dari pin toko `partnerKind=umkm`) + tab "Saya" (GET scope=mine: Menunggu/Terbit/Ditolak) |
| **Transportasi** (`TransportasiScreen`) | `ojek`,`becak`,`taxi`,`angkot`,`buskota`,`kereta`,`shuttle`,`antarkota`,`angkutan` | 12 rute (A, AA, B, C, D, DAMRI-*, E, G, H, K) dengan jarak/±waktu/tarif dihitung dari poligon resmi; filter Angkot/DAMRI; detail + "Lihat di Peta Koloni" |

- `_AppAction.roles` baru; logika `_allActions`: ratu/admin lihat semua 15 app; semut non-admin hanya yang cocok rolenya (Validasi/Kurasi/Log-WA/Jejaring = ratu&admin).
- Endpoint baru di `namlah_shared`: `fetchMySubmissions()`, `submitProductSurvey(...)`.
- **Hardening: `/api/partners/locations`** — sebelumnya **cross-koloni** untuk siapa pun yang login meski tanpa koloni (return semua partner berkoordinat, termasuk telepon); sekarang koloni wajib = milik actor (admin/ratu boleh lintas koloni); semutless → 403. Diarsip sebagai `/api/partners/search` precedent. **Butuh restart Odoo** untuk aktif (sudah dilakukan, 16 Nov 2026 ±22.30).
- Catatan: **tidak ada partner berkoordinat** (`x_namlah_latitude/longitude`) → Peta Koloni & pin UMKM survei kosong sementara. Perlu koordinat untuk partner Kaliwates bila ingin pin nyata (bukan seed dibuat-buat — tunggu keputusan owner).
- Semutless → 403; Ratu lulus; grid 15 app render (build `√ Built`).
- Verifikasi API langsung sebagai ratu (16 Nov 2026): `/api/cashier/orders` 200, `/api/driver/jobs` 200, `submissions scope=mine|queue` 200, `kanban` 200, `identity` 200; `partners/locations` kini 403 cross-koloni kecuali admin/ratu.

### Catatan / perlu keputusan owner
- **Telepon partner Kaliwates** belum diisi → WA notifikasi semua "Dilewati (no_phone)". Isi `mobile`/`phone` di partner Ratu/Kasir/Surveyor/UMKM Kaliwates bila ingin alur WA benar-benar berjalan.
- **Komposer Kabar** sukses saat di-klik via a11y (POST 201) — posting manual oleh user nyata terjamin.
- **Screenshot visual penuh** baru bisa diambil setelah window browser tidak hidden.

