# Spesifikasi Namlah — Yayasan Namlah Institute & Koperasi

> **Status: SPEC / RANCANGAN — 15 November 2026.** Menggantikan (ditandai `SUPERSEDED`):
> `Perencanaan-Namlah.md`, `Perencanaan-Lokalmart.md`, `Ide-Namlah-Pengembangan.md`.
> **Bukan nasihat hukum/pajak.** Bagian legal (§2, §15, Lampiran A) adalah rancangan
> untuk dibahas dengan notaris, konsultan koperasi, dan konsultan pajak sebelum akta
> ditandatangani. Redaksi pasal di sini ringkasan, bukan kutipan resmi.
>
> **Premis utama sesi ini (keputusan owner, 15 Nov 2026):**
> 1. Tim LokalMart berjualan dengan **nama Yayasan Namlah Institute**, bukan PT.
>    Berjualan dilakukan lewat **Koperasi milik/dibina Yayasan Namlah Institute**
>    (keputusan owner: Koperasi, bukan PT, sebagai badan usaha).
> 2. **Semua cara kerja Namlah sudah yang paling efisien dan optimal** — sehingga
>    spesifikasi & rancangan ini **hanya** mengganti entitas hukum dan terminologi.
>    Tidak ada perubahan alur kerja, arsitektur, atau keputusan teknis yang sudah
>    terkunci di dokumen lama; yang diubah hanya: entitas (PT → Yayasan + Koperasi),
>    bahasa ("company" → "koloni"), dan pohon entitas (**tidak ada company hierarchy
>    lagi — semuanya koloni**).
> 3. Agent **tidak** menyentuh live Odoo — semua perubahan Odoo dilakukan owner
>    (manual) atau lewat repo + dokumentasi (keputusan 17 lama, tetap berlaku).
>
> **Amandemen 30 Nov 2026 ([ADR-002](ADR-002-arsitektur-koloni-hr-membership.md)):**
> Y4 diubah — koloni adalah `hr.department` (bukan `res.company`); hanya ada **satu**
> `res.company` untuk pembukuan satu ledger; ACL memakai department + kode koloni,
> bukan `company_ids`. `hr.employee` + membership menjadi sumber struktur dan aktivasi
> anggota/role. Ketentuan lama yang bertentangan dengan ADR-002 dinyatakan diganti.

---

## 0. TL;DR

- **Yayasan Namlah Institute** (yayasan baru) = root administratif & identitas publik;
  **Koperasi Namlah** (nama final menyusul akta; kandidat: *Koperasi Serba Usaha
  Namlah*) = badan usaha yang menjalankan LokalMart untuk menunjang maksud & tujuan
  yayasan (Pasal 3 ayat (1) UU 16/2001 jo UU 28/2004). **Tidak ada PT.**
- **Tidak ada company hierarchy.** Tidak ada PT LKB → provinsi → kab/kota → kecamatan.
  Semua unit operasional adalah **koloni** (sibling di bawah yayasan), satu-satunya
  jenis unit selain koperasi. Kata "company" tidak dipakai di bahasa produk, UI,
  copy, invoice, atau komunikasi — selalu **"koloni"**. Sejak ADR-002 (30 Nov 2026),
  unit koloni = `hr.department`; `res.company` hanya satu untuk pembukuan, dan scope
  akses memakai department + kode koloni (bukan `company_ids`).
- **Semua cara kerja Namlah dipertahankan apa adanya** (lihat §7 untuk daftar &
  alasan kenapa dianggap paling efisien/optimal): satu app Flutter, satu Odoo 20
  DB, portal default untuk customer, internal hanya PIC, eLearning gate, offline-first,
  harga siang/malam, pricelist per koloni, DPIA target 1 Jan 2027, dst.
- **Dokumen lama ditandai `SUPERSEDED`** (banner di atas file masing-masing), tidak
  dihapus — histori git tetap ada.
- Yang **tidak** berubah sama sekali: domain **lokal.or.id**, satu DB, `x_namlah.*`,
  alur checkout → `sale.order`,
  app `namlah_app` + `packages/namlah_shared`, Odoo 20 Community di PC Windows +
  Cloudflare Tunnel, offline-first wajib, backup harian, target legal 1 Jan 2027.
  **Scoping koloni tidak termasuk daftar "tidak berubah" ini:** sejak ADR-002
  (30 Nov 2026) pembeda koloni adalah `hr.department` + `x_namlah_koloni_code`,
  bukan `company_ids` (baca juga §4.2 dan glosarium).

---

## 1. Latar & tujuan

Sesi owner–agent, **15 Nov 2026**. Owner memutuskan arah baru:

1. LokalMart tidak lagi dijual di bawah nama PT. Berjualan dilakukan di bawah
   **Yayasan Namlah Institute** (yayasan baru) melalui **Koperasi** yang didirikan
   atau dibina yayasan.
2. Cara kerja Namlah (seluruh keputusan teknis & proses di `Perencanaan-Namlah.md`
   dan bagian LokalMart) dianggap **sudah paling efisien dan optimal** — jadi spec
   ini adalah **re-anchor entitas & bahasa**, bukan re-design.
3. **Company hierarchy dihapus.** Semua koloni setara: sibling di bawah yayasan.
   Tidak ada level, tidak ada PIC wilayah, tidak ada "branch". Ekspansi geografis
   = buka koloni baru, bukan buat "cabang" di bawahnya.

Dokumen ini adalah **satu-satunya sumber kebenaran** untuk entitas hukum,
branding, struktur Odoo, akun/peran, dan rencana migrasi setelah 15 Nov 2026.

---

## 2. Entitas & struktur hukum

> ⚠️ **Peringatan keras (UU Yayasan).** Yayasan **tidak boleh** menjalankan kegiatan
> usaha langsung dengan tujuan mencari keuntungan yang dibagikan ke pendiri/pembina/
> pengawas/pengurus. Menurut UU 16/2001 jo UU 28/2004 (ringkasan — wajib dikonfirmasi
> notaris):
> - Pasal 3(1): yayasan dapat melakukan kegiatan usaha **hanya** untuk menunjang
>   pencapaian maksud dan tujuannya, **dengan cara mendirikan badan usaha dan/atau
>   ikut serta dalam suatu badan usaha**.
> - Kekayaan yayasan dipisahkan dari kekayaan pribadi pendiri/pembina/pengawas/pengurus;
>   kekayaan (dan hasil usaha badan usaha milik yayasan) **tidak boleh dialihkan**
>   ke pendiri/pembina/pengawas/pengurus.
> - Jabatan pengurus yayasan pada umumnya **tidak boleh rangkap** dengan jabatan di
>   badan usaha yang didirikan yayasan (konfirmasi redaksi & implikasinya ke notaris).
>
> Konsekuensi desain, apa pun pilihan di §2.2:
> - Legalitas badan usaha **tidak bisa di-skip**. "Berjualan atas nama yayasan
>   langsung" (tanpa koperasi/PT di belakangnya) tidak sah.
> - **Orang yang berbeda** harus memegang yayasan vs badan usaha (pemisahan orang).
> - Aliran dana ke yayasan (bila ada) harus lewat jalur sah: dividen/SHU sebagai
>   anggota (bila memungkinkan), royalti lisensi merek, sewa aset, hibah — bukan
>   pembagian keuntungan pribadi.

### 2.1 Yayasan Namlah Institute (yayasan baru)

- **Nama hukum:** Yayasan Namlah Institute (final: akta notaris).
- **Maksud & tujuan (usulan, dikonkretkan di Anggaran Dasar):** pendidikan dan
  pemberdayaan ekonomi masyarakat, khususnya UMKM & komunitas lokal — sejalan dengan
  program Namlah (eLearning gratis, kurasi UMKM, pasar lokal LokalMart sebagai
  sarana pemberdayaan, bukan sekadar toko).
- **Posisi dalam ekosistem:** root administratif. Tidak ada transaksi yang diposting
  ke yayasan. Mengelola: aset bersama (merek), program sosial, kebijakan, dan
  keanggotaan ekosistem (melalui koperasi & koloni).
- **Organ yayasan:** Pembina, Pengawas, Pengurus — orang-orang yang **berbeda** dari
  pengurus koperasi.
- **Kewajiban administratif (ringkasan — konfirmasi notaris/kemenkumham):** pengesahan
  SK Kemenkumham atas akta yayasan; NPWP; NIB; laporan tahunan yayasan ke Menteri
  (kegiatan & keuangan); pembukuan terpisah.

### 2.2 Badan usaha berjualan: Koperasi milik/dibina yayasan

Dua model yang sah secara prinsip; pilihan final = keputusan owner + notaris:

| | **Model A — "Milik" (yayasan sebagai anggota)** | **Model B — "Dibina" (direkomendasikan)** |
|---|---|---|
| Bentuk | Yayasan menjadi anggota/pendiri koperasi | Koperasi beranggotakan **orang-seorang** (komunitas/PIC/UMKM); yayasan sebagai pembina & pendana program |
| Kepastian hukum | **Bermasalah**: UU 25/1992 jo UU Cipta Kerja membatasi anggota koperasi = orang-seorang dan badan hukum *koperasi* — yayasan (bukan koperasi) kemungkinan **tidak bisa** jadi anggota langsung. Alternatifnya koperasi sekunder → jadi terlalu berat untuk tahap ini | Selaras: koperasi didirikan & dimiliki anggota perorangan; yayasan = pembina (pendiri pendukung, penyandang dana hibah, pemegang lisensi merek) |
| Aliran dana ke yayasan | SHU (bila memungkinkan) | Royalti lisensi merek "LokalMart"/"Namlah" (yayasan = pemegang HAKI), sewa aset yayasan ke koperasi, hibah/donasi untuk program sosial — semuanya via kontrak tertulis & pembukuan |
| Contoh | — | Yayasan mendirikan + mendanai awal; koperasi berjalan atas keanggotaan komunitas; yayasan terima royalti + sewa + hibah-program |

**Rekomendasi rancangan ini: Model B ("dibina")**, dengan catatan:
- Nama koperasi final menyusul akta (contoh: *Koperasi Serba Usaha Namlah* / *Koperasi
  Konsumen Namlah*; ditentukan notaris bersama owner — jenis koperasi menentukan
  dasar keanggotaan & usahanya).
- SHU koperasi dibagi ke **anggota** (orang-seorang) + alokasi wajib dana cadangan
  & kewajiban lain sesuai UU Koperasi. Yayasan **tidak** menerima SHU sebagai "milik".
- Yayasan menerima pendapatan dari koperasi **hanya** lewat hubungan kontraktual yang
  sah (lisensi merek, sewa, jasa pembinaan berbayar wajar) — dan itu dipakai yayasan
  untuk kegiatan sesuai maksud & tujuannya, **tidak** dibagikan ke pendiri/pembina/
  pengawas/pengurus manapun.
- Struktur keanggotaan koperasi juga = **mesin adopsi komunitas** (selaras roh Namlah:
  koperasi milik anggota, yayasan sebagai pembina).

**Alternatif bila owner tetap ingin "milik" sepenuhnya:** kembali ke struktur PT di
bawah yayasan (Pasal 3(1) — yayasan boleh mendirikan/menguasai PT). Ini dikesampingkan
oleh owner (tidak ingin nama PT), dicatat di sini sebagai fallback bila Model B
ditolak notaris/pajak.

### 2.3 Hubungan & aliran nilai (target)

```
        YAYASAN NAMLAH INSTITUTE          (yayasan; root; identitas publik; HAKI merek)
        maksud/tujuan: pendidikan & pemberdayaan UMKM/komunitas
                  │
                  │ pembinaan + pendanaan awal + lisensi merek (royalti)
                  ▼
        KOPERASI NAMLAH  (badan usaha; NPWP/NIB sendiri; menjalankan LokalMart)
        anggota = orang-seorang (komunitas/PIC/UMKM/customer anggota)
        SHU → anggota + dana cadangan (sesuai UU Koperasi)
                  │
                  │ menjalankan kios/pasar komunitas
                  ▼
        KOLONI * — KOLONI * — KOLONI *    (semua unit = koloni, tanpa level/wilayah)
        contoh: Koloni Kaliwates, Koloni Local Pilot, dst.
```

- Yayasan → Koperasi: pembinaan, pendanaan awal, lisensi merek (royalti), hibah program.
- Koperasi → Yayasan: royalti lisensi, sewa aset (bila ada), laporan program.
- Koperasi → Anggota (koloni/UMKM/komunitas): SHU, pembinaan, akses pasar LokalMart.
- **Tidak ada** aliran dana yayasan → perorangan (pendiri/pembina/pengawas/pengurus).

### 2.4 Tata kelola & pemisahan orang

- Pengurus/Pembina/Pengawas yayasan **tidak** merangkap pengurus koperasi
  (konfirmasi dengan notaris — UU Yayasan membatasi rangkap jabatan di badan usaha
  yang didirikan yayasan). Minimal: tidak boleh merangkap direktur/ketua koperasi.
- Notaris + akuntan koperasi menyiapkan: AD/ART yayasan, AD/ART koperasi, struktur
  organ keduanya, serta rancangan kontrak antar keduanya (lisensi merek; sewa;
  pembinaan; hibah program) — semuanya sebelum go-live penjualan.
- Laporan tahunan yayasan ke Menteri wajib (kegiatan & keuangan) — masuk
  Legal Readiness Checklist §15.

### 2.5 Pengendali data (UU PDP), DPIA & Play Console

- **Pengendali data = Koperasi Namlah** (rekomendasi; melanjutkan logika keputusan
  lama "PT LKB sebagai pengendali tunggal"): ia yang menentukan tujuan & kendali
  pemrosesan data transaksi LokalMart. DPIA/consent/ROPA disusun di bawah koperasi.
  Alternatif: yayasan sebagai pengendali — **hanya** bila notaris/konsultan menilai
  data diproses untuk tujuan program yayasan, bukan usaha koperasi. Keputusan final
  bersama penasihat hukum sebelum DPIA ditandatangani (target 1 Jan 2027).
- DPA dengan pemroses (Telegram, Meta/WhatsApp, Cloudflare, storage backup) dibuat
  atas nama **Koperasi** (atau pengendali terpilih).
- **Google Play Console & Android Developer Verification:** developer account harus
  milik **organisasi koperasi** — akun developer **tidak dapat dipindah** antar
  entitas hukum. Artinya: buat akun baru atas koperasi, registrasi Android Developer
  Verification ulang (Indonesia fase berbasis lokasi berlaku sejak 30 Sep 2026 —
  **kemungkinan sudah lewat; cek segera**), closed testing ulang (≥12 tester × 14
  hari) bila ingin listing Play. Alternatif sementara: distribusi APK langsung
  (sideload) tetap sah tapi tetap harus daftar Android Developer Console.
- Privacy policy publik (`/privasi`) menyebut pengendali baru (Koperasi), bukan PT.

### 2.6 Pajak & pembukuan (garis besar — konsultasi akuntan)

- Yayasan **bukan otomatis bebas pajak**; penghasilan usaha koperasi dikenai PPh Badan
  (rezim UMKM PP 55/2022 bila omzet sesuai; atau tarif normal) dan PPN sesuai ketentuan.
- SHU koperasi yang diterima anggota diatur UU Koperasi; dana cadangan wajib dialokasikan
  sebelum SHU dibagi.
- Royalti/sewa yang dibayar koperasi ke yayasan = penghasilan yayasan yang wajib
  dilaporkan (PPh); yayasan wajib ber-NPWP & pembukuan rapi (audit bila diwajibkan).
- Rekening bank: yayasan dan koperasi **rekening terpisah**.
- Invoice LokalMart (e-faktur/faktur pajak bila PKP; struk kios): identitas penerbit
  = **Koperasi Namlah**, bukan yayasan, bukan PT.

### 2.7 Pertanyaan wajib untuk notaris / konsultan pajak / koperasi

1. Jenis koperasi yang paling pas: Serba Usaha, Konsumen, atau lainnya? Dasar hukum
   & perizinan usahanya (NIK/Kemenkop, OSS, NIB)?
2. Apakah yayasan boleh = anggota koperasi (bila ya, Model A hidup kembali) atau tidak?
   Bila tidak: kontrak apa yang tepat antara yayasan–koperasi (lisensi merek? sewa?
   pembinaan?) agar aliran dana ke yayasan sah & efisien pajak?
3. Larangan rangkap jabatan yayasan↔koperasi: redaksi pasti pasalnya; konsekuensi
   bila dilanggar; siapa yang boleh jadi pengurus koperasi (anggota komunitas?).
4. Pengendali data UU PDP: yayasan atau koperasi? DPIA atas nama siapa?
5. Perizinan: NIB koperasi (kegiatan: perdagangan eceran, marketplace?), NPWP, e-faktur
   bila PKP, kewajiban lapor tahunan yayasan ke Menteri (jadwal & format).
6. HAKI: nama "Namlah", "LokalMart", "Sarang Semut", logo — daftar atas **yayasan**;
   lisensi eksklusif/non-eksklusif ke koperasi; kelas merek yang relevan.
7. Kepemilikan domain **lokal.or.id**: pindahkan registrant ke yayasan (registrar,
   biaya, privasi WHOIS).
8. Hibah pendiri → yayasan & yayasan → koperasi: perlakuan pajak masing-masing.

---

## 3. Naming & branding

| Aspek | Keputusan rancangan |
|---|---|
| Identitas hukum publik | **Yayasan Namlah Institute** ("Namlah Institute" = nama publiknya; kata "Yayasan" dipakai di akta, legal, privacy policy, footer invoice) |
| Badan usaha penjual | **Koperasi Namlah** (nama final akta) — tampil di invoice/faktur/struk/kontrak |
| Produk marketplace | **LokalMart** (tetap) — "LokalMart — belanja UMKM lokal, dioperasikan Koperasi milik/dibina **Yayasan Namlah Institute**" |
| Platform komunitas | **Namlah** (tetap) — superapp/website Sarang Semut |
| Domain | **lokal.or.id** (tetap); API `api.lokal.or.id`; website publik `lokal.or.id`; webapp `namlah.lokal.or.id/app/` & `mart.lokal.or.id` — registrant dialihkan ke yayasan |
| HAKI | Daftar merek atas **yayasan**; lisensi ke koperasi (lihat §2.7/6) |
| Copy wajib di app/web/invoice | Tidak ada kata "PT" di manapun. Footer invoice: "Diterbitkan oleh Koperasi Namlah …, badan usaha yang didirikan/dibina oleh Yayasan Namlah Institute." |
| Quotation/katalog PDF | `odoo-quotation-lokalmart/` — identitas penerbit diganti ke koperasi |
| Akun developer (Play) | Organisasi koperasi (akun baru; tidak transfer) |

---

## 4. Pohon entitas Odoo — TIDAK ADA company hierarchy

### 4.1 Target pohon

```
YAYASAN NAMLAH INSTITUTE        kind=yayasan  (root; tanpa transaksi; akun admin DB = pengurus yayasan yang ditunjuk)
├── KOPERASI NAMLAH             kind=koperasi (level 1 tidak ada lagi; satu-satunya badan usaha; operasi nasional: pricelist global, aliansi, mega)
├── Koloni Kaliwates            kind=koloni
├── Koloni Local Pilot          kind=koloni
└── Koloni <baru>               kind=koloni   (dibuka sewaktu-waktu; langsung sibling yayasan)
```

- **Koloni = satu-satunya jenis unit komunitas.** Tidak ada level 1–4, tidak ada
  "cabang wilayah", tidak ada `x_lokalmart_level`.
- **Koperasi** menggantikan posisi PT LKB (operator nasional) tetapi **tanpa**
  turunan wilayah. Koperasi = lipatan tunggal di bawah yayasan.
- **Wilayah/provinsi/kab/kota/kecamatan yang dulu jadi company dihapus**
  (Jawa Timur, Kabupaten Jember, Kecamatan Kaliwates versi *company*). Lokasinya
  kini **informasi alamat pada koloni** (mis. `Koloni Kaliwates` tetap ada, hanya
  namanya membawa wilayah). Ekspansi = koloni baru, bukan company baru.
- **Koloni = `hr.department`** (amandemen ADR-002, 30 Nov 2026). Sebelumnya koloni
  dipetakan ke `res.company` untuk scoping; kini **hanya ada satu `res.company`**
  (yayasan, satu ledger). Di seluruh bahasa manusia (UI, copy, invoice, komunikasi,
  Glosarium, dokumen) tetap disebut **koloni**, tidak pernah "company". Field
  `company_id` bawaan Odoo tetap ada di transaksi sebagai penanda entity legal,
  bukan pembeda koloni; pembeda koloni = `x_namlah_department_id` /
  `x_namlah_koloni_code`.
- Field metadata `res.company` (module `lokalmart_company` → diperbarui ke **v21**):

  | Field | Tipe | Isi |
  |---|---|---|
  | `x_namlah_kind` | selection | `yayasan` \| `koperasi` \| `koloni` |
  | `x_lokal_wilayah_code` | char | **dihapus dari modul** (bukan lagi kunci otorisasi; kode wilayah bila perlu = field alamat biasa) |
  | `x_lokalmart_level` | — | **dihapus** (tidak ada hierarki) |

  Catatan migrasi field lama: `x_lokalmart_kind` (institute/pt/wilayah/koloni) →
  `x_namlah_kind` (yayasan/koperasi/koloni) via migration script + dump dulu.

### 4.2 Aturan bahasa ("company" → "koloni")

1. **Dilarang** kata "company", "company branch", "cabang pt", "level 1/2/3/4" di:
   UI/app, website/Sarang Semut, template email/WA/Telegram, PDF quotation & invoice,
   privacy policy, Play Store listing, dan dokumen baru.
2. Boleh: "**koloni**", "unit koloni", "koloni Kaliwates", "seluruh koloni".
3. Di dokumen teknis, saat membahas mekanisme Odoo, tulis: "res.company (secara
   internal; dibaca: koloni)" maksimal sekali per dokumen; setelah itu cukup "koloni".
4. Istilah "PIC wilayah", "PIC Provinsi/Kab/Kota/Kecamatan", "PIC Nasional"
   **ditiadakan**; diganti **PIC Koperasi** (nasional, di badan usaha) dan
   **PIC Koloni** (per koloni). Nama tampilan mengikuti pola: "PIC Koperasi" dan
   "PIC Koloni Kaliwates", dst.
5. "Company scoping" → "**koloni scoping**"; sejak ADR-002 scoping koloni memakai
   `hr.department` + `x_namlah_koloni_code`, bukan `company_ids` (yang tetap berarti
   entity legal tunggal).

### 4.3 Modul Odoo yang terpengaruh (repo — owner yang deploy)

- `lokalmart_company` → **v21.0.0**: kinds `yayasan|koperasi|koloni`; drop
  `x_lokalmart_level`; drop `x_lokal_wilayah_code` (atau `deprecated` + tidak
  dipakai); label field jadi "Koloni kind"; data seed: yayasan + koperasi +
  2 koloni pilot (bukan PT/wilayah); mail template & server action undangan PIC
  diperbarui (nama entitas baru); pricelist global kini milik **koperasi**.
- `namlah_web_backend`: restriction lama `company_ids` tanpa `[False]` masih
  dipertahankan sementara sebagai transisi (ADR-002 §7.5), tetapi **bukan lagi**
  pembeda koloni. Scoping koloni memakai `hr.department` +
  `x_namlah_koloni_code` dan ACL Namlah (employee + role dari membership aktif).
  Tidak ada record "global" yang terlihat selain root-yayasan.
- `namlah_api`, `namlah_website`, `lokalmart_web`, `namlah_quotation*`: hanya
  copy/footer + template identitas penerbit.
- Semua kebutuhan Odoo baru tetap = **owner** (agent hanya repo/docs).

---

## 5. Akun & peran

Default tetap: **customer = portal** (self-register, HP + PIN Telegram), **semua
bukan-customer = internal** dan wajib lulus eLearning onboarding (keputusan lama,
dipertahankan). Skala: onboarding massal via undangan (email/Telegram bulk dari
backend), bukan manual satu-satu; target jumlah PIC per koloni ditetapkan owner
per koloni saat pembukaan (target lama "±3.500 akun / 500 per branch" **ditinjau
ulang** karena branch/level sudah tidak ada — lihat Keputusan terbuka §13).

| Peran | Grup teknis (nama lama → baru) | Scope (koloni yang ditugaskan) |
|---|---|---|
| Customer (role `member`) | `base.group_portal` | Portal; hanya miliknya; tidak `/web` |
| **PIC Koperasi** (nasional, di badan usaha) | `group_koperasi_pic` (CRU; eks `group_lokalmart_pic` level 1) | Koperasi + **semua koloni**; satu-satunya penulis aliansi/mega; pricelist global; onboarding massal |
| **PIC Koloni** (per koloni) | `group_lokalmart_pic` (CRU) | Koloni miliknya saja |
| PIC Kasir | `group_lokalmart_kasir` | Koloni |
| PIC Kurir | `group_lokalmart_kurir` | Koloni |
| PIC UMKM | `group_lokalmart_umkm` | Koloni |
| PIC Surveyor | `group_lokalmart_surveyor` | Koloni |
| PIC Koperasi Koloni (koperasi simpan-pinjam koloni) | `group_lokalmart_koperasi` (read-only laporan koloni) | Koloni |
| Pembina Koloni (opsional, fase berikut) | `group_lokalmart_pembina` (**read-only** lintas koloni; bukan level, tanpa turunan) | Koloni yang ditugaskan saja |
| Pengurus Yayasan (admin root) | `group_system` (`namlah@…`) | Root; satu-satunya lintas semua + akses record global |

- **`group_lokalmart_pic_wilayah` (read-only L1–L4) DIHAPUS** — tidak ada wilayah/level.
  Fungsi pengawasan lintas koloni: PIC Koperasi (CRU) atau Pembina Koloni (read-only,
  opsional, eksplisit `koloni_ids`-nya).
- eLearning gate berlaku untuk **semua internal**: tugas internal terkunci sampai
  lulus kursus onboarding (keputusan lama — tidak berubah).
- 1 akun per orang; PIC yang berbelanja memakai akun internalnya.
- Offboarding: `active=False`, bersihkan `koloni_ids`, arsipkan register.

## 6. Grup & ACL (dua sumbu — tidak berubah, hanya istilah)

- Sumbu 1 — **koloni** (`koloni_ids` / `company_id` aktif): batas baris sama seperti
  sebelumnya (restriction global ketat; tidak ada `company_id=NULL` di scope; record
  tanpa kode koloni milik **root yayasan** → hanya pengurus yayasan melihatnya).
  Master lintas-koloni eksplisit (aliansi, mega) = milik **koperasi**, ditulis hanya
  PIC Koperasi, dibaca semua internal.
- Sumbu 2 — **grup**: default deny; Settings/Apps hanya `group_system`.
- Read-only di-enforce di `ir.model.access`, bukan menu disembunyikan.
- Yang **ditiadakan**: seluruh ACL & aturan yang mereferensikan level wilayah
  (`group_lokalmart_pic_wilayah`, `x_lokalmart_level`, subtree rules wilayah).
- Suite isolasi tenant (2 koloni fixture) tetap **wajib** sebelum Fase 1 selesai.

## 7. Prinsip kerja Namlah yang DIPERTAHANKAN (premis "paling efisien & optimal")

Premis owner: cara kerja Namlah sudah optimal. Dokumen ini tidak mengubah satu pun
di antaranya; daftar ini ada agar setiap perubahan di masa depan sadar bahwa ia
**menyimpang dari premis** dan harus lewat keputusan + ADR baru.

1. **Satu DB + scoping koloni** (bukan multi-DB/schema-per-koloni) — upgrade & backup tunggal; aliansi lintas-koloni mungkin.
2. **Satu app Flutter** (`apps/namlah_app`, modul peran), nama dirilis bertahap; flavor Konsumen/Staf hanya bila listing menuntut.
3. **Portal default untuk customer; internal hanya PIC/peran operasional** — tidak pernah self-service jadi internal.
4. **Koloni = unit otonom**; yayasan/koperasi tidak ikut campur transaksi koloni; pengawasan via scoping, bukan micromanage.
5. **Odoo 20 Community self-hosted** (PC Windows + Cloudflare Tunnel); tidak ada VPS sekarang; keputusan VPS = tertulis terpisah nanti.
6. **Offline-first wajib** — server mati terjadwal malam; app wajib berfungsi penuh offline (outbox SQLite/drift, 409 + alasan, `client_id` ULID, foto multipart).
7. **Checkout = alur native Odoo** (`sale.order`, `client_order_ref` idempoten; harga server-side dari pricelist koloni; eCommerce-style confirmation).
8. **Harga siang/malam** — mekanisme pricelist per koloni + pemilihan otomatis di awal SO; formula final masih terbuka (§10) dan menunggu owner + hukum/akuntan.
9. **Pricelist per koloni, editable PIC koloninya; pricelist global = milik koperasi** (dulu PT) — PIC koloni tidak bisa menghapus/mengubah yang global.
10. **Gerbang eLearning** — internal tanpa lulus onboarding = 403 untuk fitur peran.
11. **Customer: 2FA tidak wajib; OTP/PIN hanya via Telegram**; SOP pemulihan akun via PIC wajib; ukur 20 calon user pilot sebelum mengunci (belum dikerjakan).
12. **Aliansi & Mega-catalog**: dibaca semua internal; ditulis hanya PIC Koperasi; bisa dicabut dua arah.
13. **Event = audit/feed; Odoo = sumber kebenaran** (`x_namlah.event` append-only; bukan source of truth; WA/Telegram konsumsi via outbox+cron SKIP LOCKED bila dibangun).
14. **Backup harian + restore drill < 60 menit** (dump 14 Nov 2026: DB + filestore 1,13 GB; drill ke staging OK) adalah kontrol utama DR — bukan jargon.
15. **DPIA/consent/ROPA final sebelum data member nyata masuk; target semua legal 1 Jan 2027** (lebih ketat dari PP 33/2026 yang berlaku 16 Jan 2027).
16. **Akses agent ke live Odoo ditutup** (14 Nov 2026) — agent hanya repo & dokumentasi; deploy = owner.
17. **Portal SSR `/namlah/*` di-freeze → pensiun setelah pilot stabil** (Fase 3, ±minggu 12–13); transaksi hanya via app.
18. **Satu codebase web, dua website** (`namlah_web` & `lokalmart_web`, same-origin Odoo); customer tetap portal class.
19. **`namlah-protocol` tetap eksperimental** — bukan kontrak produksi.
20. **Offline backup & isolasi tenant diuji di CI**; deny-by-default di semua route.

Bila di masa depan ada yang mau "dioptimalkan" lagi dari daftar ini, itu **keputusan
baru** (owner) + ADR, bukan edit diam-diam.

## 8. Cara kerja / arsitektur (dipertahankan)

- **Klien:** `apps/namlah_app` (`main.dart` Namlah — **jalur utama; dipakai PIC dan,
  sementara, juga customer — keputusan Y13**; `main_customer.dart`/`main_internal.dart`
  = artefak transisi menuju LokalMart app — Y14/Y15) + `packages/namlah_shared`
  (path dependency). API contract `{ok, error?}`;
  `namlah_api` ±112 route; header `min_supported_version`; mode `always_open/
  always_closed/maintenance/auto` di `/api/store/status`; jam dari klien **tidak
  dipercaya** (harga & isOpen dikunci server-side).
- **Gateway:** satu dekorator untuk semua `/api/*` (request-id → token → scope koloni
  → guard peran deklaratif → validasi → audit); CI menolak route tanpa dekorator.
- **Auth:** token opak `device_session` (±15 mnt + refresh rotate + revoke); pepper
  PIN ke env/secret; lockout akun; sesi cookie manual dihapus dari jalur API.
- **Tulis:** `with_user(user_asli)` bila ACL memungkinkan; sisanya `svc_*` sempit per
  fungsi; mixin audit `x_namlah.event` (actor, svc user, request-id) dalam transaksi
  yang sama.
- **Event/outbox:** tabel `x_namlah.outbox` + worker `FOR UPDATE SKIP LOCKED`;
  idempotensi `(consumer, event_id)`; tanpa broker.
- **Backup:** `pg_dump -Fc` malam + **filestore**; object storage (region ID
  dipertimbangkan) + enkripsi + restore drill terjadwal; RPO/RTO tertulis.
- **Legal:** DPIA/ROPA/consent/DPA/privacy policy — semua atas nama **badan usaha
  terpilih (rekomendasi: Koperasi)**, bukan PT, bukan perorangan.
- **Domain & TLS:** lokal.or.id via Cloudflare Tunnel di PC Windows; LAN pilot
  `192.168.3.6:8069`.
- **Testing:** flutter analyze/test; suite isolasi tenant; tes Odoo via docker compose
  di CI; schemathesis untuk ±25 endpoint kritis (Fase 2).

## 9. Infrastruktur & ide optimalisasi (menyerap `Ide-Namlah-Pengembangan.md`)

`Ide-Namlah-Pengembangan.md` ditandai `SUPERSEDED` — isinya dipertahankan sebagai
**opsi terbuka**, bukan keputusan:

- **Neon (free tier) sebagai PG cloud untuk 2 PC (rumah/laptop) berbagi data** —
  tetap IDE. Syarat bila dipilih: `ir_attachment.location=db`; `max_cron_threads=0`
  di PC cadangan; sticky session/LB + `proxy_mode=True`; region terdekat;
  **backup manual wajib** (free tier tidak punya backup layak); 1 GB storage &
  100 CU-hour/bln — tidak cocok always-on 24/7; monitor & upgrade ke Neon Launch
  (±$15/bln) saat outgrow.
- **Alternatif:** Oracle Cloud Always Free (self-host PG, kontrol penuh, kartu
  kredit); Supabase tidak cocok (pause 7 hari); Render free dihapus setelah 90 hari.
- **Batas keras:** GitHub = kode saja (bukan hosting); kode Enterprise Odoo **JANGAN**
  di-push; repo private; tanpa `odoo.conf` asli; UU PDP berlaku untuk data ERP.
- **Status keputusan:** belum diputuskan; tetap VPS=tidak dulu; semua di PC Windows;
  offline-first tetap wajib. Pemilihan infra = keputusan owner tertulis terpisah.

## 10. Harga siang/malam (tetap; penyesuaian entitas saja)

Mekanisme (pricelist per koloni + pemilihan otomatis di awal SO + `x_namlah_price_kind`
"siang"/"malam" di baris SO/Invoice) **dipertahankan**; perbedaannya hanya:

- Pricelist default global kini milik **Koperasi Namlah** (bukan PT LKB); per-koloni
  tetap editable oleh PIC koloninya.
- Formula final (ceil bertingkat tidak ekspresibel di pricelist native → pilih (a)
  aturan flat, atau (b) fungsi `price_for()` custom) tetap menunggu owner +
  **saran hukum (UU Perlindungan Konsumen — label harga siang) + akuntan (PPN
  siang/malam, pembukuan koperasi)**.
- Yang menerima selisih harga siang (koperasi / koloni / UMKM) — tetap terbuka;
  kini menentukan pembagian SHU & pembukuan koperasi.
- Harga di invoice: identitas penerbit = Koperasi.

## 11. Migrasi dari kondisi produksi (15 Nov 2026) → target Yayasan

> **Prasyarat mutlak:** backup penuh (dump + filestore) + restore drill sebelum
> pekerjaan apa pun; dump 14 Nov 2026 ada; buat backup **baru** sebelum migrasi ini.
> Agent tidak menyentuh live Odoo — semua langkah Odoo = owner (manual) / repo+dok.

**M0 — Legal berdiri dulu (sebelum rename apa pun):**
1. Notaris: akta **Yayasan Namlah Institute** + SK Kemenkumham; NPWP & NIB yayasan.
2. Notaris: akta **Koperasi Namlah** (jenis & nama final); NIK, NPWP, NIB, rekening.
3. Kontrak antar-entitas: lisensi merek (HAKI atas yayasan), pembinaan, (opsional) sewa.
4. DPIA/ROPA/consent disusun ulang atas nama pengendali terpilih (rekomendasi: koperasi).

**M1 — Odoo: module `lokalmart_company` v21 (repo → owner deploy):**
5. Dump + restore drill (staging).
6. `-u lokalmart_company` v21: `x_namlah_kind` (yayasan/koperasi/koloni); drop
   `x_lokalmart_level`; `x_lokal_wilayah_code` deprecated; migration script:
   - `institute` (root) → `yayasan`, nama root → **Yayasan Namlah Institute**;
   - `pt` (PT LKB → **Koperasi Namlah**) → `koperasi`;
   - `wilayah` (Jawa Timur, Kabupaten Jember, Kecamatan Kaliwates-as-company) →
     **dihapus** (tidak ada transaksi di dalamnya — `sale.order`/`account.move`
     kosong per verifikasi 14 Nov; bila ternyata ada, pindahkan ke koperasi dulu);
   - `mega_lokalkaryabakti` (17.523 submission, company=PT LKB) → remap `company_id`
     ke **koperasi**;
   - koloni (Koloni Kaliwates, Koloni Local Pilot) tidak berubah.
7. ACL: hapus `group_lokalmart_pic_wilayah`; PIC Nasional → **PIC Koperasi**
   (`group_koperasi_pic`, scope koperasi + semua koloni); `group_lokalmart_pic` tetap
   untuk PIC Koloni.
8. Pricelist: 2 global (Siang/Malam) → milik koperasi; per-koloni tetap; 21 record
   di-seed ulang sesuai nama entitas.
9. Template undangan PIC + server action: ganti identitas entitas; register PIC.

**M2 — Identitas & customer-facing:**
10. Privacy policy (`/privasi`) → pengendali baru; footer website/store/quotation →
    koperasi/yayasan; copy app (`mart.lokal.or.id`, `namlah.lokal.or.id/app/`) —
    hilangkan "PT"; Play Store listing baru (akun koperasi) bila distribusi Play
    dilanjutkan; Android Developer Verification atas organisasi koperasi.
11. Domain `lokal.or.id`: registrant → yayasan (registrar).

**M3 — Cutover & bersih-bersih:**
12. Smoke test: login PIC Koperasi/PIC Koloni, `/discuss`, `/api/odoo/health`,
    checkout (SO harga siang/malam), isolasi tenant suite hijau.
13. Akun pilot lama (nonaktif?) — sesuai keputusan lama: setelah cutover pilot stabil.
14. Odoo project `LokalMart — Rencana & Milestones` & `Namlah Institute — Rencana &
    Milestones` di-rename konteks (task tetap; nama project bebas, mis. "Yayasan
    Namlah Institute — Rencana & Milestones").

**Urutan keras:** M0 → M1 → M2 → M3. **Jangan** rename entitas di Odoo sebelum
badan hukum berdiri (invoice/NPWP/NIB harus valid pada dokumen resmi).

## 12. Keputusan terkunci (sesi 15 Nov 2026, "Yayasan")

| # | Keputusan |
|---|---|
| Y1 | Tim LokalMart berjualan dengan nama **Yayasan Namlah Institute**, bukan PT |
| Y2 | Berjualan melalui **Koperasi milik/dibina Yayasan Namlah Institute** (bukan PT) |
| Y3 | **Yayasan Namlah Institute** = yayasan baru (belum ada akta); root administratif; tanpa transaksi |
| Y4 | **Tidak ada company hierarchy — semuanya koloni**; level/wilayah dihapus; kata "company" → "koloni" di semua bahasa manusia. **Diamandemen ADR-002 (30 Nov 2026):** koloni = `hr.department`, satu `res.company`, ACL berbasis department + kode koloni |
| Y5 | Cara kerja Namlah dipertahankan apa adanya (premis "paling efisien & optimal"); perubahan alur kerja = keputusan owner baru + ADR |
| Y6 | Domain tetap **lokal.or.id**; satu DB; satu app; offline-first; portal default; PIC internal |
| Y7 | Dokumen baru ini = sumber kebenaran; dokumen lama (`Perencanaan-Namlah.md`, `Perencanaan-Lokalmart.md`, `Ide-Namlah-Pengembangan.md`) → `SUPERSEDED`, tidak dihapus |
| Y8 | HAKI merek ("Namlah", "LokalMart", "Sarang Semut") di atas **yayasan**; lisensi ke koperasi |
| Y9 | Pemisahan orang: pengurus yayasan ≠ pengurus koperasi (redaksi final: notaris) |
| Y10 | Pengendali data (rekomendasi): **Koperasi Namlah**; DPIA/DPA/consent di bawahnya; final = penasihat hukum |
| Y11 | Akun Google Play (bila dipakai) = organisasi **koperasi**; akun baru, bukan transfer |
| Y12 | Semua perubahan live Odoo = owner manual; agent hanya repo & dokumen |

**Keputusan terkunci (16 Nov 2026 — aplikasi; mengoreksi pemahaman awal "LokalMart = implementasi total app Namlah"):**

| # | Keputusan |
|---|---|
| Y13 | **Namlah app adalah app tunggal yang dipakai sekarang** (`apps/namlah_app`, `lib/main.dart`) — digunakan penuh oleh PIC (semua peran internal). **Customer sementara ikut memakai Namlah app**; jalur `main_customer`/flavor LokalMart **bukan** jalur utama sampai app khusus jadi. |
| Y14 | **LokalMart app (app Flutter khusus untuk customer/role lain) dibangun SETELAH Namlah app utuh dan membuktikan flow bisnisnya.** Kriteria "utuh & terbukti": **semua fitur termasuk komunitas berjalan lancar** (checkout, misi kurir, kurasi, Aktivitas, eLearning gate, komunitas — di pilot nyata, tanpa bypass). Tujuan app khusus ini: memudahkan customer/role lain; bukan menggantikan Namlah app. |
| Y15 | **Namlah app tetap hidup sebagai backup permanen** bagi semut bila LokalMart app bermasalah — redundansi operasional (satu codebase, satu Odoo DB, satu API `/api/*`; bukan app kedua yang independen). |
| Y16 | **Nama app di perangkat & Play Store = "Namlah".** "LokalMart" = nama marketplace/identitas koperasi, bukan nama app. |
| Y17 | **`mart.lokal.or.id` (LokalMart Web) tetap hidup** dan dikembangkan sebagai **versi webapp dari Flutter** — bukan portal terpisah; pola sama seperti sekarang (frontend statis Flutter web disajikan Odoo same-origin, `lokalmart_web`), berkembang mengikuti app. |

## 13. Keputusan terbuka

> **Catatan 16 Nov 2026:** tiga pertanyaan terbuka terkait aplikasi sudah dijawab
> dan dikunci (lihat §12, Y13–Y17): customer ikut Namlah app dulu; kriteria Namlah
> app "utuh & terbukti" = semua fitur termasuk komunitas berjalan lancar; `mart.lokal.or.id`
> tetap hidup sebagai webapp Flutter.


1. Nama & jenis final **Koperasi** (Serba Usaha? Konsumen? lainnya) + notaris mana.
2. Model **A vs B** (§2.2) — rekomendasi B; final notaris.
3. Pengendali data: koperasi vs yayasan (rekomendasi: koperasi) — penasihat hukum.
4. Aliran dana Koperasi → Yayasan: royalti merek / sewa / pembinaan / hibah — akuntan.
5. Target jumlah PIC per koloni & kapan onboarding massal dimulai (menggantikan
   "±3.500 / 500 per branch").
6. Nama brand publik badan usaha di invoice: persis pada akta (boleh singkat
   "Koperasi Namlah").
7. Apakah **Pembina Koloni** (read-only lintas koloni, tanpa level) dibutuhkan —
   fase kapan.
8. Penggabungan dokumen ini dengan `namlah-odoo-addons/NAMLAH_ODOO_ONLY_ROADMAP.md`
   (jalankan rename istilah di sana juga: file & task).
9. Formula harga siang/malam final (tetap terbuka sejak 14 Nov 2026) + PPN + label
   harga + siapa menerima selisih.
10. Nasib `x_lokal_wilayah_code`: dihapus penuh vs deprecated (rekomendasi: deprecated
    dulu, dihapus pasca-pilot stabil).
11. Android Developer Verification & Play Console koperasi — siapa yang daftar & kapan.
12. Domain `lokal.or.id` registrar transfer ke yayasan — kapan.

## 14. Risiko & mitigasi

| Risiko | Mitigasi |
|---|---|
| Yayasan "berjualan langsung" dianggap tidak sah | Berjualan hanya via Koperasi; yayasan memegang program & merek; review notaris sebelum go-live |
| Dana mengalir ke pendiri/pengurus (dilarang UU Yayasan) | Semua aliran via kontrak (lisensi/sewa/pembinaan); pembukuan terpisah; audit; larangan tertulis di AD/ART |
| Rangkap jabatan yayasan↔koperasi | Orang berbeda; daftar organ dikunci di akta/AD; cek berkala |
| Koperasi tidak sah/perizinan tersendat | Mulai proses akta sekarang; target legal semua beres 1 Jan 2027 (lebih ketat dari PP 33/2026) |
| Invoice salah entitas (masih "PT…") | Template invoice/quotation/struk diganti sebelum go-live; cek otomatis di CI (grep "PT Lokal Karya Bakti" = fail) |
| Data migrasi rusak (17.523 submission, remap ke koperasi) | Dump + restore drill 2×; script migrasi idempotent; dry-run staging dulu |
| Brand/HAKI tidak dikuasai yayasan | Daftar HAKI sebelum go-live publik; lisensi ke koperasi tertulis |
| Play Console tidak transfer antar entitas | Buat akun organisasi koperasi; closed testing ulang; atau distribusi APK (Android Developer Verification tetap wajib) |
| Domain masih atas nama pribadi/PT | Transfer registrant ke yayasan sebelum go-live |
| Pengguna bingung "siapa yang berjualan" | Satu kalimat konsisten: "LokalMart dioperasikan Koperasi milik/dibina Yayasan Namlah Institute" — dipakai di semua touchpoint |
| Dokumen drift (istilah PT muncul lagi) | Larangan kata "PT" + "company branch" di AGENTS/CODING-GUIDE; grep CI; review PR |
| Pengurus koperasi digugat atas utang usaha | Koperasi badan hukum = tanggung jawab terpisah; yayasan HANYA pembina; kontrak pembinaan jelas |
| Pajak salah (PPh/PPN/SHU) | Akuntan; e-faktur bila PKP; lapor tahunan yayasan tepat waktu |

## 15. Legal readiness checklist (target semua ✅ sebelum **1 Januari 2027**)

- [ ] Akta **Yayasan Namlah Institute** + SK Kemenkumham (pengesahan badan hukum)
- [ ] NPWP + NIB **yayasan**; pembukuan terpisah; laporan tahunan yayasan terjadwal
- [ ] Akta **Koperasi Namlah** + NIK Kemenkop + NPWP + NIB + rekening terpisah
- [ ] AD/ART yayasan & koperasi; struktur organ **tanpa rangkap**; larangan pengalihan
      kekayaan ke perorangan tertulis
- [ ] Kontrak antar-entitas: lisensi merek (royalti) + pembinaan (+ sewa aset, bila ada)
- [ ] HAKI terdaftar atas yayasan (Namlah / LokalMart / Sarang Semut) + lisensi ke koperasi
- [ ] Domain **lokal.or.id** registrant = yayasan
- [ ] DPIA final ditandatangani (pengendali: koperasi — rekomendasi) + ROPA final
- [ ] Consent + privacy policy publik (`/privasi`) — identitas pengendali baru
- [ ] DPA dengan pemroses (Telegram, WhatsApp/Meta, Cloudflare, storage backup) — atas koperasi
- [ ] SOP notifikasi pelanggaran (1 jam deteksi → 3×24 jam notifikasi)
- [ ] Retensi data + hapus data (SOP)
- [ ] SOP pemulihan akun via PIC (customer tanpa Telegram/email)
- [ ] DP Register (bila diwajibkan)
- [ ] Kontak DPO / help email yayasan+koperasi
- [ ] Nomor akun **Play Console organisasi koperasi** + Android Developer Verification
- [ ] Akuntan: skema PPh/PPN/SHU final; e-faktur bila PKP; lapor pertama
- [ ] Audit access log (`x_namlah.event`) dipakai sebelum planner penuh
- [ ] Semua dokumen internal menyebut entitas baru (grep "PT Lokal Karya Bakti" bersih)

## 16. Glosarium

| Istilah | Arti |
|---|---|
| **Yayasan Namlah Institute** | Yayasan baru (root ekosistem); root Odoo; pemegang merek; identitas publik |
| **Koperasi Namlah** | Badan usaha milik/dibina yayasan yang menjalankan LokalMart; pengendali data (rekomendasi) |
| **LokalMart** | Marketplace (produk) — dioperasikan koperasi; tidak ada PT |
| **Namlah** | Platform komunitas (superapp, eLearning, mission, komunitas) |
| **Sarang Semut** | Website publik/komunitas (lokal.or.id) |
| **Koloni** | Satu-satunya unit komunitas LokalMart/Namlah; `kind=koloni`; sibling di bawah yayasan; tanpa level/wilayah |
| **PIC Koperasi** | Pengawas nasional di koperasi; CRU; penulis aliansi/mega; onboarding massal |
| **PIC Koloni** | Pengawas sebuah koloni; CRU di koloninya |
| **PIC operasional** | Kasir/Kurir/UMKM/Surveyor/Koperasi-koloni; internal; eLearning-gated |
| **Pembina Koloni** | (Opsional) read-only lintas koloni yang ditugaskan; bukan level |
| **Pengurus Yayasan** | Organ yayasan; `group_system`; satu-satunya akses lintas semua |
| **company_ids / koloni_ids** | Penanda entity legal/transisi (ADR-002 §7.5); **bukan lagi** pembeda koloni. Scoping koloni = `hr.department` + `x_namlah_koloni_code` |
| **res.company** | Satu company pembukuan (satu ledger, ADR-002 D1); di bahasa manusia selalu "koloni"/"koperasi"/"yayasan" |
| **SHU** | Sisa hasil usaha koperasi; ke anggota + dana cadangan; bukan ke yayasan/perorangan di luar anggota |
| **Harga siang/malam** | Markup otomatis berbasis jam buka toko; identitas penerbit = Koperasi |

## 17. Referensi & peta superseded

**Dokumen yang digantikan (banner `SUPERSEDED` ditambahkan; tidak dihapus):**
- `Docs/Perencanaan-Namlah.md` → bagian "Sisi Namlah"; substansi teknis diserap §7–§10
- `Docs/Perencanaan-Lokalmart.md` → bagian "Sisi LokalMart"; substansi diserap §4–§6, §11
- `Docs/Ide-Namlah-Pengembangan.md` → diserap §9 (opsi infra, belum diputuskan)

**Masih berlaku (tidak diubah):**
- `Docs/Perencanaan-*.md` tetap terbaca untuk histori status 14–15 Nov 2026 (implementasi
  teknis: `namlah_web_backend`, `lokalmart_web`, pricelist 15 Nov, dst.) — substansi
  keputusan teknisnya dirujuk dari sini, bukan disalin ulang.
- `Docs/DPIA-ROPA-draf.md` (draf; akan ditulis ulang atas nama koperasi/yayasan)
- `namlah-odoo-addons/namlah_web_backend/README.md` (kebijakan restriksi — istilah saja)
- `namlah-odoo-addons/NAMLAH_ODOO_ONLY_ROADMAP.md`, `NAMLAH_CUTOVER_CHECKLIST.md`
- `Docs/SECURITY-AUDIT-2026-11-15.md`, `Docs/REVIEW-KONDISI-WORKSPACE.md`
- `Docs/CODING-GUIDE.md` (akan diperbarui: larangan kata "PT"/"company branch")

**Konteks & status implementasi teknis 14–15 Nov 2026** (untuk rujukan; tidak diubah):
company tree produksi saat ini berisi `Namlah Institute → PT Lokal Karya Bakti →
Jawa Timur → Kabupaten Jember → Kecamatan Kaliwates` + koloni siblings; `namlah_web_backend`
restriksi aktif; webapp Namlah/LokalMart live; backup 14 Nov 2026 tersedia. Target
spec ini menggantikan tree tersebut lewat migrasi M0–M3 (§11).

## 18. Addendum status teknis 28 Nov 2026 (bukan keputusan baru)

Bagian ini hanya menyelaraskan dokumentasi dengan implementasi yang sudah ada
di checkout utama (root); **tidak mengubah** keputusan Y1–Y17 maupun keputusan
terbuka §13. Sumber kebenaran detail ada di
[`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md) dan
[`GATE-MATRIX.md`](GATE-MATRIX.md).

- **Cara kerja (Y5) tetap satu alur**, tetapi penugasan kini dibedakan:
  `Aktivitas` = penugasan Ratu/admin tanpa filter `roleCode`; `Misi Namlah` =
  penugasan per `x_namlah_role_code`. Alias lama ke `AktivitasScreen` sudah
  dihapus; `MisiScreen`, `/api/missions*`, katalog `/api/activity/templates*`,
  audit `membership.*`, dan `/api/activity/access*` aktif di root.
- **Gerbang eLearning (keputusan 10) ditegakkan per handler**, bukan oleh satu
  guard pusat: kasir/agen (`Onboarding Wajib Kasir`), kurir/angkutan
  (`Onboarding Wajib Kurir & Angkutan`), UMKM/pedagang (`Onboarding Wajib
  Pedagang`), dan Ratu (`Onboarding Wajib Semut Ratu`). Kursus selesai =
  `member_status=completed`.
- **Template/SOP dua level:** level 1 menolak mutasi tanpa template aktif untuk
  menu pengirim route (`/api/auth*` dan `/api/odoo*` dikecualikan agar login/
  health tetap jalan); level 2 mewajibkan tugas aktif untuk pelaksanaan lapangan.
- **Proof sebelum tutup:** stage `fold` ditolak selama proof `required`/`pending`;
  `force=True` hanya untuk aksi istimewa Ratu/admin dan wajib beralasan.
- **Akses record:** selain tugas aktif dan grant, member dapat menutup pengajuan
  `requested` miliknya lewat tombol **Batalkan**; Ratu/admin mencabut `granted`
  lewat **Cabut**. Keduanya memakai `POST /api/activity/access/<id>/revoke`
  dengan alasan wajib, tetapi eventnya `data_access.cancelled` vs
  `data_access.revoked`.
- **Catatan terbuka (tidak dihapus):** angka inventaris route root final
  pasca-port dan bukti smoke write per role belum diverifikasi ulang; angka
  263 (root) serta 282/275 (mirror) tetap catatan historis, bukan angka deploy
  terbaru.

---

## Lampiran A — Ilustrasi Anggaran Dasar Yayasan (poin-poin; BUKAN teks hukum final)

1. **Nama:** Yayasan Namlah Institute. **Tempat kedudukan:** [kota]. **Jangka waktu:** tidak terbatas.
2. **Maksud & tujuan:** pendidikan dan pemberdayaan ekonomi masyarakat, khususnya
   UMKM & komunitas lokal; pelaksanaan program eLearning, kurasi produk UMKM, dan
   pasar komunitas (LokalMart) sebagai sarana pemberdayaan.
3. **Kegiatan:** menyelenggarakan program pendidikan/pelatihan; membina koperasi
   (pendanaan awal, pembinaan, lisensi merek); mengelola kekayaan & merek; menerima
   hibah/donasi untuk kegiatan; **bukan** membagikan keuntungan ke perorangan.
4. **Kekayaan:** dipisahkan dari kekayaan pribadi pendiri/pembina/pengawas/pengurus.
   Hasil usaha koperasi yang diterima yayasan (bila ada) dipakai untuk kegiatan
   sesuai maksud & tujuan; dilarang dialihkan ke perorangan.
5. **Organ:** Pembina, Pengawas, Pengurus — orang yang berbeda dari pengurus koperasi.
6. **Sisa kekayaan likuidasi:** disampaikan ke yayasan sejenis/program sosial, bukan perorangan.
7. **Laporan tahunan** ke Menteri: kegiatan + keuangan (format & jadwal Kemenkumham).
8. AD/ART dibuat notaris; pengesahan SK; NPWP; NIB; rekening; pembukuan.

## Lampiran B — Ringkasan perubahan vs dokumen lama

| Lama (14–15 Nov 2026) | Baru (spec ini) |
|---|---|
| PT Lokal Karya Bakti (operator nasional) | **Koperasi Namlah** (milik/dibina yayasan) |
| Company branches: provinsi→kab→kecamatan (L1–L4) | **DIHAPUS** — semua unit = koloni; tanpa level |
| Namlah Institute = root administratif ("institute" kind) | **Yayasan Namlah Institute** (yayasan; root; `kind=yayasan`) |
| `x_lokalmart_kind` = institute/pt/wilayah/koloni | `x_namlah_kind` = yayasan/koperasi/koloni |
| PIC Nasional PT LKB / PIC Provinsi/Kab/Kota/Kecamatan (L1–L4) | **PIC Koperasi** (nasional) + **PIC Koloni** (per koloni); PIC wilayah dihapus |
| `group_lokalmart_pic_wilayah` (read-only L1–L4) | Dihapus → (opsional) `group_lokalmart_pembina` read-only tanpa level |
| Pengendali data: PT Lokal Karya Bakti | Pengendali data: **Koperasi Namlah** (rekomendasi) |
| Pricelist global milik PT LKB | Pricelist global milik **koperasi**; per koloni tetap |
| Play Console atas nama PT/entitas lama | Organisasi **koperasi** (akun baru) |
| Invoice/quotation/struk atas nama PT | Atas nama **Koperasi Namlah**; footer yayasan |
| `x_lokal_wilayah_code` (otorisasi wilayah) | Dihapus/deprecated — bukan alat otorisasi |
| `Ide-Namlah-Pengembangan.md` (PG cloud 2 PC) | Diserap §9 — status tetap IDE, bukan keputusan |
| Dokumen pasangan `Perencanaan-Namlah.md` / `Perencanaan-Lokalmart.md` | Di-`SUPERSEDED`; spec ini sumber kebenaran |

---

*Disusun 15 Nov 2026 oleh sesi owner–agent. Premis: cara kerja Namlah sudah paling
efisien & optimal — dokumen ini hanya mengganti entitas & bahasa. Keputusan legal
final (akta, AD/ART, pengendali data, royalti, pajak) menunggu notaris, konsultan
koperasi & konsultan pajak. Agent tidak menyentuh live Odoo; perubahan teknis
dieksekusi owner lewat repo + dokumentasi.*
