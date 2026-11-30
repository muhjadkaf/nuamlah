# Arsitektur Platform Sarang Semut

> Status: **DRAFT fondasi** (30 Nov 2026). Dokumen ini menerjemahkan arahan owner
> menjadi cetak biru platform Sarang Semut yang bersih dari branding vertikal,
> modular, dan siap dipakai ulang oleh organisasi/komunitas/perusahaan lain.

## 1. Arah produk

Sarang Semut dibangun sebagai **platform inti**, bukan aplikasi khusus LokalMart.
LokalMart, koperasi, komunitas, atau perusahaan lain adalah **vertikal/penerapan**
di atas platform ini.

Prinsip non-negotiable:

1. **Platform dulu, vertikal kemudian.** Kode inti tidak membawa asumsi LokalMart.
2. **Modul solid dan rapi.** Satu domain punya owner modul yang jelas.
3. **Template dulu, eksekusi kemudian.** Sebelum penerapan operasional, template
   sudah ada di platform (aktivitas, misi, produk, kategori, SOP, role/membership).
4. **Pintu utama = Project Template / Work Template.** Setiap pergerakan record
   penting diatur lewat template dan dieksekusi lewat domain Project.
5. **Admin punya kendali real-time.** Dashboard admin dapat mengevaluasi, mereview,
   melihat, mengontrol, dan mengedit pergerakan record data.

## 2. Peta lapisan

| Lapisan | Tujuan | Modul utama saat ini | Target |
|---|---|---|---|
| Identitas & organisasi | Orang, akun, koloni/unit, role, membership, gate | `namlah_core`, `namlah_hr`, `namlah_membership`, `namlah_security`, `namlah_qr` | Unit organisasi generik (`hr.department`/entitas unit), bukan asumsi koloni dagang saja |
| Kerja & SOP | Template, aktivitas, misi, proof, approval, audit | `namlah_project` | Semua alur operasional penting masuk lewat template + Service API Project |
| Komunitas & komunikasi | Beranda, artikel, pesan, forum, e-learning forum, notifikasi | `namlah_discuss`, `namlah_violin_elearning`, `namlah_website`, `namlah_telegram`, `namlah_whatsapp`, `namlah_email` | Discuss menjadi kanal sosial internal/komunitas yang rapi dan terhubung SOP |
| Katalog & data master | Produk/jasa, kategori, submission, kurasi, stok/lokasi | `namlah_catalog`, `namlah_core` (submission), `stock` | Taksonomi produk/jasa generik, siap multi-organisasi |
| Akses aplikasi | API, portal, web, mobile | `namlah_api`, `namlah_web_backend`, `namlah_portal_*`, `apps/*`, `packages/namlah_shared` | Kontrak API stabil, UI hanya konsumen kontrak platform |
| Vertikal | Penerapan spesifik domain | `lokalmart_*`, `namlah_angkot`, `namlah_jastip`, `namlah_lokalmart_accounting`, dll. | Tetap di luar inti; bergantung pada kontrak platform, tidak sebaliknya |

## 3. Batas modul inti (target)

### 3.1 `namlah_core` — fondasi data bersama
- Model/field lintas domain yang benar-benar bersama.
- Bukan tempat logika workflow Project, bukan tempat UI vertikal.
- Menyimpan vocabulary, event log generik, dan kontrak data yang dipakai banyak modul.

### 3.2 `namlah_project` — pintu gerak kerja
- Owner tunggal domain `project.*` (ADR-001).
- Owner katalog `x_namlah.work.template`.
- Menyediakan Service API mutasi inti: create/assign/stage/proof/decide/archive,
  serta method struktural yang sudah disepakati.
- Semua pergerakan record penting harus bisa ditelusuri ke template/tugas/event.

### 3.3 `namlah_discuss` — media sosial komunitas
- Beranda/kabar, artikel, pesan/DM, forum diskusi, forum e-learning.
- Dibangun di atas Discuss/mail Odoo, tetapi dengan IA Sarang Semut yang jelas.
- Tidak menjadi pemilik workflow bisnis; aksi bisnis dari diskusi harus memanggil
  Service API/domain owner terkait.

### 3.4 `namlah_catalog` — katalog produk/jasa
- Owner submission, kurasi, publikasi, kategori, dan keterhubungan ke `product.product`.
- Menyediakan seed kategori/produk template generik lintas industri.
- Tidak menyimpan asumsi "LokalMart saja"; LokalMart adalah salah satu channel/penerapan.

### 3.5 `namlah_membership` / `namlah_hr` / `namlah_security`
- Membership = gate aktivasi role/Semut-ID/unit.
- HR = sumber struktur organisasi/unit dan keanggotaan kerja.
- Security = ACL, record rule, audit, dan policy akses.

### 3.6 Vertikal (di luar inti)
- `lokalmart_company`, `lokalmart_web`, `namlah_lokalmart_accounting`, `namlah_jastip`,
  `namlah_angkot`, dll. boleh ada, tetapi:
  - tidak boleh menjadi dependensi modul inti platform;
  - tidak boleh mendefinisikan ulang kontrak inti Project/Membership/Catalog;
  - branding vertikal tidak boleh bocor ke model/label inti platform.

## 4. Aturan "pintu Project Template"

Yang dimaksud "semua diatur melalui pintu project template" diterjemahkan sebagai:

1. **Template adalah sumber kebijakan eksekusi.** `x_namlah.work.template` mendefinisikan
   jenis hasil (`aktivitas`/`misi`), menu/konteks, role, step, proof, SOP, dan gate.
2. **Eksekusi lewat Project.** Pemakaian template menghasilkan `project.task`/record
   eksekusi lewat Service API `namlah_project`, bukan tulis langsung ad hoc.
3. **Pergerakan record penting wajib punya jejak tugas.** Contoh: publikasi produk,
   persetujuan anggota, pengiriman, kampanye marketing, audit, moderasi, kurasi.
4. **Admin mengontrol dari dashboard.** Dashboard membaca event/task/template state,
   bukan mengandalkan laporan manual terpisah.
5. **Pengecualian harus eksplisit.** Baca lintas modul boleh; tulis domain non-Project
   boleh hanya bila tercatat sebagai pengecualian dengan owner jelas.

### Target gate minimum

| Objek/peristiwa | Template wajib | Hasil eksekusi | Bukti/audit |
|---|---|---|---|
| Aktivitas organisasi | `AKT-*` | `project.task` aktivitas | stage, proof, event |
| Misi operasional | `MIS-*` | `project.task` misi per role | stage, proof, event, assignee |
| Kurasi produk/jasa | template katalog | task kurasi + submission state | review, keputusan, event |
| Pendaftaran/memberhip | template membership | membership + task/approval | fee/course/approval, audit |
| Moderasi komunitas | template moderasi | task moderasi | tindakan, alasan, event |
| Kampanye/pengiriman (vertikal) | template vertikal berbasis platform | task/misi + domain record | KPI, bukti, SLA |

## 5. Discuss sebagai media sosial Sarang Semut

Target pengalaman pengguna:

| Area | Fungsi | Sumber saat ini | Arah fondasi |
|---|---|---|---|
| Beranda | Kabar, update, sorotan komunitas | channel Kabar / feed komunitas | feed terkurasi, bisa lintas unit dengan scope |
| Artikel | Tulisan panjang, dokumentasi, pengumuman | `x_namlah.article` di `namlah_discuss` | artikel + status publikasi + tautan template/moderasi |
| Pesan | DM/chat antar anggota | Discuss/mail | DM dengan aturan scope/privasi |
| Forum | Tanya jawab/topik diskusi | channel/forum Q&A | forum topik/kanal yang rapi, moderasi lewat template |
| Forum e-learning | Diskusi kelas/materi | `website_slides`/elearning ada parsial | tautkan kelas ke ruang diskusi; diskusi tugas/bukti lewat Project bila perlu |

Prinsip Discuss platform:

- Discuss adalah **permukaan interaksi**, bukan sumber kebenaran workflow.
- Publikasi artikel penting, moderasi, dan tindakan kelas bisa memicu task template.
- E-learning forum harus terhubung ke kursus/kelas, bukan forum umum tanpa konteks.
- Branding UI "Sarang Semut" boleh, tetapi model/data inti tetap generik.

## 6. Fondasi katalog produk/jasa

Sebelum organisasi menerapkan katalognya, platform harus sudah punya master yang rapi:

### 6.1 Taksonomi kategori (seed platform)

Minimal mencakup:

- **Barang**: pangan, sembako, minuman, rumah tangga, kesehatan/kecantikan,
  pertanian/perikanan, material/bangunan, fashion, elektronik, alat kerja, lainnya.
- **Jasa**: logistik/pengiriman, transportasi, kebersihan, perbaikan, profesional,
  pendidikan/pelatihan, kesehatan, event, digital/marketing, lainnya.
- **Digital/konten**: kelas, ebook, lisensi, template digital, langganan.

Setiap kategori perlu metadata: tipe (`goods/service/digital`), dapat stok/tidak,
dapat kirim/tidak, dapat dijadwalkan/tidak, pajak/akun default opsional, dan aktif.

### 6.2 Template produk

Sediakan product template seed yang netral, misalnya:

- Barang stok umum
- Barang konsumsi cepat
- Jasa per jam
- Jasa per kunjungan
- Jasa pengiriman
- Produk digital/langganan
- Paket/bundling

Template produk bukan milik LokalMart; vertikal hanya memilih/mengaktifkan subset.

### 6.3 Multi-organisasi di `product.product`

Klasifikasi dan visibilitas harus mendukung multi unit/organisasi:

- kategori platform global + kategori turunan organisasi (jika diizinkan kebijakan);
- pemilik/penerbit unit organisasi jelas;
- channel penjualan/pemakaian eksplisit (internal, marketplace, katalog komunitas, dll.);
- perubahan status publikasi lewat task kurasi, bukan edit langsung tanpa jejak.

## 7. Dashboard admin real-time

Dashboard admin adalah pusat kendali, bukan sekadar laporan.

### Widget minimum

- **Antrian template/task**: baru, berjalan, butuh bukti, butuh approval, terlambat.
- **Pergerakan record**: event terbaru dari Project/Membership/Catalog/Discuss.
- **Kesehatan gate**: template aktif hilang, proof tertahan, approval tertunda,
  akses record ditolak, tugas overdue.
- **Audit trail**: siapa mengubah apa, kapan, dari template/tugas mana.
- **Filter**: unit/koloni, role, modul/domain, periode, status, template code.

### Sumber data

- `project.task`, `project.task.type`, `x_namlah.work.template`.
- `x_namlah.event` / audit event domain.
- `x_namlah.data_access` untuk permintaan/putusan akses.
- submission/membership/discuss moderation events.

### Aksi admin

- buka record sumber;
- setujui/tolak proof atau akses;
- reassign task;
- paksa lanjut dengan alasan tercatat (khusus case yang diizinkan ADR);
- edit konfigurasi template hanya untuk admin platform.

## 8. Peta modul saat ini vs target

| Kondisi saat ini | Temuan | Arah |
|---|---|---|
| `namlah_project` sudah owner `project.*` dan `x_namlah.work.template` | Fondasi gate sudah ada | Perkuat sebagai pintu semua workflow penting |
| `namlah_discuss` sudah punya Kabar/Artikel/Channel/Pesan | Cocok untuk pondasi sosial | Rapikan IA forum + e-learning forum + moderasi template |
| `namlah_catalog` sudah punya submission/kurasi/dashboard | Ada alur katalog | Generalkan kategori/produk template; lepas asumsi LokalMart |
| Ada modul `lokalmart_*` dan `namlah_lokalmart_accounting` | Vertikal tercampur di workspace | Pindahkan ke lapisan vertikal; inti platform tidak bergantung padanya |
| Template ada di `work_templates.xml` | Seed sudah mulai | Lengkapi katalog template platform sebelum rollout vertikal |
| Banyak dokumen menyebut LokalMart/Namlah spesifik | Konteks historis produk | Tambah dokumen platform generik dan bedakan dokumen vertikal |

## 9. Rencana eksekusi bertahap

### Fase A — Fondasi platform (dokumen + batas modul)
- Ratifikasi dokumen ini sebagai arah platform.
- Inventaris modul inti vs vertikal.
- Tetapkan aturan penamaan: inti Sarang Semut generik, vertikal punya prefix sendiri.

### Fase B — Template gate
- Lengkapi katalog `x_namlah.work.template` untuk semua menu/proses inti.
- Standarkan metadata template: domain, owner module, proof, SLA, role, KPI.
- Pastikan mutasi penting menghasilkan task/event yang bisa diaudit.

### Fase C — Discuss & komunitas
- Normalisasi IA: Beranda, Artikel, Pesan, Forum, Kelas/E-learning Forum.
- Hubungkan moderasi/publikasi dengan template.
- Definisikan batas antara obrolan bebas dan aksi operasional.

### Fase D — Catalog master
- Seed kategori barang/jasa/digital generik.
- Seed product template generik.
- Rapikan alur submission → kurasi → publish → audit.

### Fase E — Dashboard kontrol admin
- Satu dashboard real-time lintas template/task/event/akses.
- Filter per unit, domain, template, status, SLA.
- Tindakan admin dengan audit reason.

### Fase F — Ekstraksi vertikal LokalMart
- Pastikan LokalMart hanya memakai kontrak platform.
- Pindahkan branding/istilah LokalMart dari modul inti ke modul vertikal.
- Siapkan playbook penerapan untuk organisasi lain.

## 10. Keputusan yang perlu dikunci berikutnya

1. **Nama model gate utama**: tetap `x_namlah.work.template` sebagai katalog platform,
   atau dipetakan eksplisit ke `project.project` template Odoo? (perlu satu istilah resmi).
2. **Unit organisasi generik**: pakai istilah "koloni" di platform inti atau ganti
   ke "unit/organisasi" dengan alias vertikal?
3. **Batas data master global vs lokal unit**: kategori/produk template mana yang
   global terkunci, mana yang boleh ditambah unit.
4. **Dashboard admin**: berada di Odoo backend, web app, atau keduanya dengan sumber sama.
5. **Strategi branding repo**: modul inti tetap prefix `namlah_*` atau bertahap ke
   prefix platform yang lebih netral.

## 11. Artefak fondasi yang sudah dibuat

1. `Docs/WAWANCARA-FONDASI-SARANG-SEMUT.md` — wawancara Bagian 1–5 terjawab owner, Bagian 6–10 usulan awal.
2. `Docs/MATRIKS-MODUL-SARANG-SEMUT.md` — klasifikasi modul inti/vertikal/infra dan temuan dependensi.
3. `Docs/KATALOG-TEMPLATE-SARANG-SEMUT.md` — model template, proof, lifecycle, gate.
4. `Docs/TAKSONOMI-PRODUK-SARANG-SEMUT.md` — kategori global, template produk, atribut multi-org/aliansi.
5. `Docs/ARSITEKTUR-DISCUSS-SARANG-SEMUT.md` — IA Discuss, LiveKit, moderasi, e-learning forum.
6. `Docs/DASHBOARD-ADMIN-SARANG-SEMUT.md` — kontrol real-time, audit-first actions.
7. `Docs/ROADMAP-EKSEKUSI-SARANG-SEMUT.md` — backlog P0–P3 dan bukti verifikasi.

Dokumen terkait:
- `Docs/ADR-001-pemilik-modul-project.md`
- `Docs/ADR-002-arsitektur-koloni-hr-membership.md`
- `Docs/ARSITEKTUR-NAMLAH-PROJECT.md`
- `Docs/SOP-GERAK-DATA.md`
- `Docs/GATE-MATRIX.md`
