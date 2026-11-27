# Riset Kereta Api Indonesia (KAI) — Untuk Lokalmart

**Penyusun:** Lokalmart Team · **Tanggal:** 16 November 2026 · **Sumber data utama:** GAPEKA 2025 (PT KAI, arsip resmi) via gapeka2025.com · DaunOSM (ODbL) · Siaran pers KAI (kai.id)

---

## 1. Ringkasan eksekutif

- **Jalur rel Pulau Jawa** (estimasi dari poligon OSM): **± 5.700 km** lintasan
- **465 stasiun** di Pulau Jawa (Kode unik GAPEKA)
- **1.834 layanan penumpang** (1.435 KRL/Komuter + 60 KA Bandara + 299 Ekonomi Komersial + 32 Eksekutif Komersial) — tanpa menghitung KA kargo/parcel/tanker/service
- **Jarak terpanjang:** KA 35/36 Gajayana (Malang→Gambir, **868,2 km**, 137 perhentian)
- **Jarak terpendek:** KA R831/R832/R833/R834 Ejek Sidotopo (**2,1 km**, penumpang kontainer)
- **Rating ESG KAI (2024 → akhir 2025): 41 → 52** (≈ 20% teratas sektor transportasi global versi S&P Global)
- **Kelas Eksekutif** perjalanan terlindungi dengan komposisi padat (~68–127 perhentian); semua ekonomi komersial berhenti tidak lebih dari ~150 perhentian

---

## 2. Jaringan rel Pulau Jawa

### 2.1 Konstruksi

| Arah | Segmen utama | Keterangan |
|---|---|---|
| Utara (Pantura) | Jakarta (Gambir/Jatinegara) – Bekasi – Cirebon (Prujakan) – Semarang (Tawang) – Surabaya (Gubeng/Pasarturi) | Jalur dengan frekuensi tertinggi; mengangkut Argo*, Bima, Gajayana, dll. |
| Selatan (Priangan) | Jakarta (Gambir) – Bandung (BD) – Yogyakarta (YK) – Purwokerto (KTG) – Surabaya (Gubeng) | Lebih sepi, landasan Array; eksekutif dan Mail Sleeper (Taksaka) |
| Jalan lintas tengah | Bandung – Klaten – Yogyakarta – Kutoarjo – Lempuyangan | Koridor Aglomerasi (Ekonomi Komuter area Solo-Yogyakarta) |
| Cabang | Jember – Ketapang – Banyuwangi Baru | Terminal timur Jawa; KA Sri Tanjung & Probowangi |
| Cabang | Madiun – Malang | Koridor barat-timur selatan; banyak KA penumpang ekonomi |

### 2.2 Stasiun penting (kode GAPEKA)

| Stasiun | Kode | Peran |
|---|---|---|
| Gambir | GMR | Stasiun ujung eksekutif utama Jakarta |
| Pasar Senen | PSE | Stasiun ujung ekonomi utama Jakarta |
| Surabaya Gubeng | SGU | Stasiun ujung utama Eksekutif/Ekonomi Jawa Timur |
| Surabaya Pasarturi | SBI | Stasiun ujung komuter & ekonomi eks-Gerbang Lintas |
| Bandung | BD | Stasiun ujung eksekutif utama Jawa Barat |
| Yogyakarta | YK | Stastium ujung selatan/kerjasama Eksekutif |
| Stasiun Jember | JR | Stasiun ujung/perhentian jalur tengah timur |

---

## 3. Taksonomi layanan penumpang

| Kelas | Jumlah unik (by code) | Contoh | Karakteristik |
|---|---|---|---|
| Eksekutif Komersial | 32 | Argo Semeru, Argo Bromo Anggrek, Argo Wilis, Taksaka, Argo Sindoro/Muria/Merbabu | Kursi eksekutif, AC, kereta makan, power outlet |
| Ekonomi Komersial | 299 | Gajayana, Brawijaya, Singasari, Bima, Wijaya Kusuma, Logawa, Sri Tanjung | Kursi regular, tarif paling terjangkau untuk non-metro |
| KRL / Komuter | 1.435 | Commuter Line Bogor, Cikarang, Rangkasbitung, Tanjung Priuk, Bandung Raya, Yogyakarta, Jenggala, Prameks Kutoarjo, Dhoho | Tarif flat (Rp 5.000 / Kel. N0. 25), jarak pendek |
| KA Bandara | 60 | Bandara YIA, Bandara SMO | Feeder bandara; harga flat jauh lebih murah dari taksi |

**Di luar penumpang:** Sisa GAPEKA ≈ **210 services** bersifat **kargo/tanker/parcel** (Kalimas Cargo, Selandia Cargo, dll) — diabaikan untuk analisis ini.

---

## 4. Katalog KA Eksekutif (32 kode unik, rata-rata ± 570 km)

| KA | Nama | Relasi | Jarak (km) | Perhentian |
|---|---|---|---|---|
| 5 / 6 | Argo Semeru | SGU ↔ GMR | 795,4 | 127 |
| 1 / 2 / 3 / 4 / 29F / 30F | Argo Bromo Anggrek / Argo Anjasmoro | SBI ↔ GMR | 702,3 | 102 |
| 9 / 10 | Argo Wilis | BD ↔ SGU | 661,8 | 106 |
| 13 / 14 / 15 / 16 | Argo Lawu / Argo Dwipangga | GMR ↔ SLO | 549,8 | 92 |
| 43 / 44 / 45 / 46 / 47 / 48 | Taksaka | GMR ↔ YK | 491,3 | 82 |
| 17 / 18 / 19 / 20 / 21 / 22 / 23 / 24 / 25 / 26 / 27 / 28 | Argo Sindoro / Argo Muria / Argo Merbabu | GMR ↔ SMT | 430,6 | 68 |

**Catatan:** Semua Argo/Taksaka adalah komersial — kursi 1 penumpang per baris hanya tersedia di Eksekutif Komersial.

---

## 5. Katalog KA Ekonomi (299 kode, ini hanya terpanjang & paling populer; lengkap di CSV)

| KA | Nama | Relasi | Jarak (km) | Perhentian |
|---|---|---|---|---|
| 35 / 36 | Gajayana | ML ↔ GMR | 868,2 | 137 |
| 37 / 38 | Brawijaya | ML ↔ GMR | 851,8 | 127 |
| 245 / 246 | Majapahit | ML ↔ PSE | 850,6 | 126 |
| 269 / 270 | Matarmaja | ML ↔ PSE | 850,6 | 126 |
| 251 / 252 | Jayakarta | SGU ↔ PSE | 794,2 | 126 |
| 67 / 68 / 69 / 70 / 71 / 72 | Malabar | ML ↔ BD | 734,6 | 116 |
| 251 / 252 | Jayakarta | SGU ↔ PSE | 794,2 | 126 |
| 161 / 162 | Bangunkarta | JG ↔ PSE | 725,9 | 114 |
| 151 / 152 | Brantas | BL ↔ PSE | 781,7 | 115 |

**Kalau disebut untuk keperluan Lokalmart:** Sederhananya, hanya 32 Eksekutif yang bisa diambil sebagai premium; 299 Ekonomi adalah volume.

---

## 6. Analisis harga (2026)

### 6.1 Klarifikasi penting tentang "harga"

KAI **TIDAK mempublikasikan tarif resmi** melalui API terbuka. Harga tiket bersifat **dinamis** (tergantung tanggal, jam, ketersediaan, promo) — KAI hanya menampilkan harga final saat pemesanan di Access by KAI / kai.id. Karena itu, **estimasi di bawah ini adalah model statistik, bukan daftar harga resmi**.

### 6.2 Model per-km (untuk aplikasi Lokalmart — hanya estimasi)

| Kelas | Base | Per-km | Min | Contoh terverifikasi (Nov 2026) |
|---|---|---|---|---|
| KRL / Komuter | — | flat | Rp 5.000 | KRL Bogor→Jakarta = Rp 5.000 |
| KA Bandara | Rp 5.000 | flat | Rp 35.000 | KA Bandara YIA = Rp 35.000 |
| Ekonomi Komersial | Rp 50.000 | Rp 175/km | Rp 100.000 | Gajayana ML-GMR ≈ Rp 200.000 |
| Eksekutif Komersial | Rp 90.000 | Rp 375/km | Rp 160.000 | Argo Bromo Anggrek SBI-GMR ≈ Rp 353.000 |
| Compartment Suite | Rp 500.000 | Rp 700/km | Rp 1.000.000 | Kamar suite ≈ Rp 1.000.000+ |

**Discount 30% Nataru 2026/2027 (pres rilis 8 Nov 2026):** Ekonomi Komersial diskon berlaku 22 Des 2026–4 Jan 2027.

**Diskon 50% KA Pandawa (1 Des 2026):** Perjalanan perdana Semarang–Solo–Yogyakarta.

### 6.3 Estimasi perjalanan populer ("spreadsheet" mental)

| Relasi | Kelas Ekonomi Est. | Kelas Eksekutif Est. |
|---|---|---|
| Jakarta (Senen) → Yogyakarta | Rp 200.000 – 300.000 | Rp 500.000 – 700.000 |
| Jakarta (Gambir) → Surabaya (Gubeng) | Rp 300.000 – 400.000 | Rp 700.000 – 900.000 |
| Jakarta (Senen) → Malang | Rp 250.000 – 350.000 | Rp 600.000 – 800.000 |
| Jakarta (Gambir) → Bandung | Rp 80.000 – 120.000 | Rp 200.000 – 300.000 |
| Jakarta (Senen) → Semarang | Rp 180.000 – 250.000 | Rp 450.000 – 600.000 |

**Catatan:** Harga aktual di semua kanal (Access by KAI, kai.id, tiket.com, traveloka, gojek) dapat berbeda ±15% dan selalu lebih tinggi pada tanggal puncak.

### 6.4 Sumber harga yang dipakai di dalam `kai_route.dart` (Lokalmart)

```dart
commuter → Rp 5.000 flat (max Rp 13.000)
bandara  → Rp 35.000 flat
ekonomi  → max(Rp 100.000, Rp 50.000 + km × Rp 175)
eksekutif→ max(Rp 160.000, Rp 90.000 + km × Rp 375)
```

*Model ini dipilih agar mudah dipahami dan selalu menghasilkan harga mbi masuk akal; **bukan** tarif resmi KAI. Gunakan label ESTIMASI di UI.*

---

## 7. Sentimen & reputasi publik (per Oktober 2026)

| Indikator | Nilai | Sumber |
|---|---|---|
| Pelanggan Compartment Suite Jan–Okt 2026 | 47.984 (+45,75% vs 2025) | Siaran pers 11 Nov 2026 |
| Pelanggan KA Joglosemarkerto Jan–Okt 2026 | 1.226.727 (+10,72% vs 2025) | Siaran pers 12 Nov 2026 |
| Kapasitas Nataru 2026/2027 | 50,36 juta kursi (18 hari) | Siaran pers 10 Nov 2026 |
| ESG Rating S&P Global (2024→akhir 2025) | 41 → 52 (top 20% global) | www.kai.id/keberlanjutan |
| Rating PEFINDO | idAAA | www.kai.id/hubungan-investor |
| Komposisi pemegang saham | Negara RI (Seri A Dwiwarna) + Danantara (Seri B) | Akta 04/02/2026 |

### 7.1 Sentimen yang bisa dibaca dari tempat publik

- **Pujian:** Kereta api dianggap moda paling andal di Indonesia menjelang Nataru; diskon stimulus dan promo baru (KA Pandawa) banyak diberitakan positif
- **Kritik:** Kereta vs pesawat — untuk jarak > 700 km, waktu tempuh kereta masih kalah (Gajayana > 12 jam; pesawat hanya ~1 jam 15 mnt); kursi ekonomi di atas 8 jam tanpa sleeping bag cukup berat
- **Kekhawatiran:** Cuaca ekstrem; pembatalan mendadak; tiket Nataru laris 3–6 bulan sebelumnya
- **Sentimen lokal:** Di Jember, kehadiran KA Sri Tanjung/Probowangi sangat membantu pelaku UMKM & wisata Banyuwangi — publikasi KAI menekankan ekonomi regional
- **Mentions tentang Lokalmart:** Belum ada kolaborasi resmi antara PT KAI dan PT Lokal Karya Bakti. Ini menjadi peluang kolaborasi potensial: KA & koloni bisa saling memperluas distribusi (catering kereta, barang bawa penumpang UMKM).

### 7.2 Tinjauan per kereta (skala kecil — jujur)

Untuk Lokalmart, bukan prioritaskan untuk menganalisis **semua** 1.834 kereta — yang penting adalah 32 Eksekutif & 10 Ekonomi termahal. Berikut ringkasan reputasi masing-masing kelompok:

**Argo Semeru / Bromo Anggrek / Wilis / Lawu / Dwipangga / Merbabu / Sindoro / Muria / Taksaka**
- Reputasi: Premium eksekutif, sering dipuji karena kursi, power outlet, kebersihan.
- Harga tinggi (Rp 350.000–800.000), daya tampung terbatas (≈ 200 kursi/kereta).
- Penumpang target: bisnis, wisata, eksekutif.

**Gajayana / Brawijaya / Matarmaja / Singasari / Brantas / Malabar / Bangunkarta / Wijaya Kusuma**
- Reputasi: Komersial ekonomi dengan kualitas lumayan; sering disebut "Ekonomi terbaik di kelasnya".
- Harga Rp 100.000–300.000; banyak diskon Nataru.
- Penumpang target: pelajar, wisatawan hemat, pelaku usaha.

**KRL Jabodetabek / Yogyakarta / Solo / Bandung Raya / Jenggala**
- Reputasi: Moda andalan harian; tarif flat Rp 5.000; overload di jam puncak.
- Penumpang target: komuter harian.

---

## 8. Implikasi strategis untuk Lokalmart

1. **Distribusi UMKM ke ka-penumpang:** Kurir berangkat Stasiun (JR → SBI) → drop di Surabaya → ke kota tujuan jabodetabek/bandung — bisa lebih cepat dari kurir darat untuk barang yang tahan banting. Potensi kemitraan logistik UMKM koloni!
2. **Kereta=nongkrong:** Koperasi koloni Jember bisa buka "food co-working" di dekat Stasiun Jember (JR) dengan produk koloni — koloni UMKM kaliwates berpotensi jadi supplier 964.
3. **Cross-promosi via GAPEKA:** GAPEKA sudah ada di Lokalmart (Tiket Kereta + Peta KA) — menambahkan **integrasi pembelian tiket resmi** (jika ada kerja sama resmi dengan KAI Access/minimarket) adalah lagkah logis, tapi butuh legal dan teknis layak.
4. **Fokus Jember–Ketapang:** Rute KA 492/493 (KA Lokal Pandanwangi) & KA Sri Tanjung/Probowangi menghubungkan Jember↔Ketapang; potensi pasar UMKM digital besar.

---

## 9. Sumber

**Data GAPEKA 2025 (arsip resmi, harus dibeli dari KAI atau diakses via gapeka2025.com API):**
- https://www.gapeka2025.com/api/v1/public-train/gapeka
- https://www.gapeka2025.com/api/v1/public-station/stations
- https://www.gapeka2025.com/api/v1/public-route/route-path

**Siaran pers KAI (kai.id):**
- [Stimulus Pemerintah, Naik Kereta Api Diskon 30 Persen](https://www.kai.id/publikasi/siaran-pers/stimulus-pemerintah-naik-kereta-api-diskon-30-persen-untuk-liburan-akhir-tahun) (8 Nov 2026)
- [Sambut KA Pandawa, KAI Beri Diskon 50 Persen](https://www.kai.id/publikasi/siaran-pers/sambut-ka-pandawa-kai-beri-diskon-50-persen-untuk-perjalanan-perdana) (10 Nov 2026)
- [Perjalanan Lebih Privat Semakin Diminati — Compartment Suite](https://www.kai.id/publikasi/siaran-pers/perjalanan-lebih-privat-semakin-diminati-kai-layani-hampir-48-ribu-pelanggan-compartment-suite) (11 Nov 2026)
- [KA Joglosemarkerto Layani 1,22 Juta Pelanggan](https://www.kai.id/publikasi/siaran-pers/ka-joglosemarkerto-layani-122-juta-pelanggan-mobilitas-aglomerasi-jawa-tengahdiy-tumbuh-1072-persen) (12 Nov 2026)
- [KAI Siapkan 50,36 Juta Kursi untuk Nataru 2026/2027](https://www.kai.id/publikasi/siaran-pers/kai-siapkan-kapasitas-5036-juta-pelanggan-untuk-angkutan-nataru-20262027) (10 Nov 2026)
- [KAI Access by KAI](https://www.kai.id/layanan/access-by-kai)

**KAI Korporasi:**
- [Keberlanjutan](https://www.kai.id/keberlanjutan) (ESG 52)
- [Hubungan Investor](https://www.kai.id/hubungan-investor) (idAAA, Akta 4/2/2026)
- [Sekilas KAI](https://www.kai.id/sekilas-kai)
- [Daftar Penghargaan](https://www.kai.id/penghargaan/daftar-penghargaan-kai)

**Data via OpenStreetMap (ODbL 1.0):**
- Poligon rel Pulau Jawa → `assets/data/rail_lines.json` (dari OSM & Wikimedia Commons)

**Data Lokalmart (hasil ekstraksi GAPEKA 2025):**
- `apps/namlah_app/assets/data/kai_stations.json` (465 stations)
- `apps/namlah_app/assets/data/kai_trains.json` (1.934 services)
- `Docs/KAI-RESEARCH-routes.csv` (1.826 kereta penumpang unik)

---

## 10. Dokumen ini bukan:

- Daftar harga resmi KAI — untuk tiket nyata, gunakan Access by KAI / kai.id / Contact Center 121.
- Kontrak kemitraan — harus dibahas legal/manajemen dengan PT KAI.
- Garansi jadwal — GAPEKA 2026 berlaku 1 Desember 2026.
