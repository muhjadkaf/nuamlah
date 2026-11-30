# Roadmap Eksekusi Sarang Semut

> Status: **DRAFT eksekusi** (30 Nov 2026)  
> Dasar: wawancara fondasi, arsitektur platform, matriks modul, katalog template, taksonomi produk, discuss, dashboard.

## 1. Definisi selesai fondasi

Fondasi dianggap siap ketika:
- Batas inti/vertikal jelas dan modul inti tidak bergantung vertikal.
- Template gate menjadi jalur standar untuk pekerjaan penting.
- Discuss, katalog, membership, dan dashboard memiliki kontrak data/UI yang konsisten.
- Organisasi baru bisa diterapkan lewat konfigurasi/template/rebranding, bukan fork logika inti.

## 2. Backlog prioritas

### P0 — Fondasi & batas modul
- [ ] Audit dan hapus ketergantungan inti ke `lokalmart_*`.
- [ ] Pecah `namlah_accounting -> namlah_jastip` menjadi dependensi domain/netral.
- [ ] Ubah hard-depend notifikasi/tema di modul bisnis menjadi hook/event.
- [ ] Tetapkan istilah resmi: Administrator/Raja Koloni, Ratu, Semut-ID, Peran-ID, Aktivitas, Template.

### P1 — Template gate
- [ ] Tambah skema template: domain, proof_schema, version, validity, creates_record, target_model.
- [ ] Buat model penerapan template per koloni (Aktivitas Ratu).
- [ ] Buat proof engine generik (QR/GPS/foto/file/checklist/buyer_confirm/course_complete).
- [ ] Wajibkan event/audit untuk record langsung tanpa assignee.
- [ ] Tambah SLA/reminder/escalation engine.

### P1 — Identitas, membership, aliansi
- [ ] Finalkan model aliansi: data terbuka vs privat (selain keuangan).
- [ ] Pastikan Semut-ID unik dan multi-peran lintas koloni beraliansi.
- [ ] Audit semua bypass backend Administrator.
- [ ] Definisikan tamu QR/nomor telepon sebagai identitas ringan dengan batasan.

### P2 — Discuss & e-learning
- [ ] Normalisasi IA: Beranda, Artikel, Pesan, Forum, Kelas/E-learning.
- [ ] Implementasi badge Ratu/peran-ID dan prioritas posting Ratu.
- [ ] Implementasi DM rule: Ratu↔Ratu global, Semut↔Semut saat aliansi.
- [ ] Integrasi LiveKit: call/video, invite eksternal, audit.
- [ ] Forum kelas otomatis + review/bintang + gamification.

### P2 — Katalog produk/jasa
- [ ] Seed kategori global 16 grup + subkategori awal.
- [ ] Seed 11 template produk standar.
- [ ] Tambah atribut multi-org/aliansi/visibility/fulfillment pada product.
- [ ] Wajibkan publikasi produk lewat task kurasi.

### P2 — Dashboard admin
- [ ] Bangun dashboard Gate Health, Task/Record Flow, Event Stream.
- [ ] Tambah aksi audit-first: approve/reject/reassign/force/grant/hide.
- [ ] Sediakan tampilan backend Odoo + ringkasan web/mobile.

### P3 — Profil penerapan vertikal
- [ ] Buat profil konfigurasi LokalMart sebagai adaptor/rebranding, bukan fork inti.
- [ ] Buat playbook onboarding organisasi baru.
- [ ] Siapkan paket seed template/kategori/role per jenis organisasi.

## 3. Bukti verifikasi yang dibutuhkan

- Tes unit/integration untuk gate template, proof, ACL aliansi, membership, kurasi.
- Audit log query menunjukkan before/after untuk aksi sensitif.
- Dashboard menampilkan event real-time dari perubahan record.
- Modul inti lulus dependency audit tanpa referensi vertikal.

## 4. Risiko utama

| Risiko | Dampak | Mitigasi |
|---|---|---|
| "Semua inti" membuat core terlalu besar | Sulit maintain | Modul domain generik tetap terpisah, kontrak ketat, event/hook |
| Aliansi membuka terlalu banyak data | Risiko privasi | Matriks data aliansi eksplisit, default deny untuk sensitif |
| Ratu buat koloni tanpa kontrol | Spam/governance | Approval Admin opsional/policy, rate limit, audit |
| Record langsung tanpa task | Jejak hilang | Wajib template_id + event + audit |
| LiveKit tamu eksternal | Kebocoran data | Undangan scoped, expiry, audit, no default recording |