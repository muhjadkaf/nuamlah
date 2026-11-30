# DPIA + ROPA — Draf (LokalMart / Namlah)

> ⚠️ **SUPERSEDED — 26 Nov 2026 (untuk pernyataan teknis PIN/penyimpanan rahasia).**
> Draf 14 Nov 2026 ini masih menyebut PIN hash+pepper di `ir.config_parameter`;
> implementasi terkini memakai scrypt + salt per user dengan fallback legacy sekali
> pakai. Pengganti teknis: `API-SESSION-TENANT.md` §2–4 dan `PRODUCTION-CUTOVER.md`.
> Status draf hukum/NDA tetap belum final dan bukan nasihat hukum.
> **ADR-002 §11.1 (30 Nov 2026):** klaim draf ini yang menyamakan koloni dengan
> `res.company`/scope `company_ids` juga superseded — satu company pembukuan;
> koloni = `hr.department` + `x_namlah_koloni_code` + membership `active`.

> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


Status: **DRAF 14 Nov 2026 — BELUM FINAL, BELUM NASIHAT HUKUM**
Pengendali data: **PT Lokal Karya Bakti (PT LKB)** (keputusan owner 14 Nov 2026)
Diperlukan peninjauan oleh penasihat hukum / DPO sebelum data pelanggan produksi nyata
masuk ke sistem (mode produksi).

Dasar hukum: UU No. 27 Tahun 2022 (UU PDP, berlaku sejak 17 Okt 2024) +
Peraturan Pemerintah No. 33 Tahun 2026 (PP 33/2026, LN 2026/88, 225 pasal,
Pasal 225 — berlaku 16 Januari 2027). Catatan: PP 33/2026 mewajibkan ROPA dan DPIA
agar kepatuhan bisa dibuktikan; persetujuan harus **unambiguous** (tak terikat dengan
penerimaan S&K umum).

> **Peringatan**: dokumen ini menyusun data yang **ditemukan di inspeksi repo & production
> LokalMart per 14 Nov 2026**. Bukan inventaris final. Isi dokumen ini harus diaudit
> baris per baris sebelum ditandatangani, dan ditegakkan setelah itu.

---

## 1. Ringkas keperluan bisnis (purposes)

| Aktivitas pemrosesan | Tujuan | Dasar hukum |
|---|---|---|
| Registrasi akun customer (HP + PIN via Telegram) | Membuat akun & identitas Semut-ID | Persetujuan terpanggil (unambiguous) + kontrak |
| Katalog & checkout LokalMart (Odoo `sale.order`) | Penjualan produk koloni | Kontrak (perjanjian jual-beli) |
| POS Kasir (`/api/cashier/orders`) | Transaksi di posko/outlet | Kontrak |
| Pengiriman misi (Kurir, proof foto) | Layanan antar | Kontrak |
| Kurasi UMKM (product submission) | Validasi produk sebelum terbit | Kontrak (operator marketplace) |
| Komunitas (feed, DM, komentar) | Interaksi komunitas koloni | Persetujuan |
| eLearning wajib (gerbang peran) | Validasi kompetensi peran | Kontrak (syarat peran) |
| Notifikasi (WA Cloud API, Telegram bot `lokalmartbot`) | Pembaruan pesanan, OTP/PIN | Kontrak / persetujuan |
| Peta & lokasi (OSM, geolokasi kasar) | Peta koloni & jarak terdekat | Persetujuan |
| Rencana: Harga siang/malam | Diferensial harga toko buka | Kontrak (transparansi) |

## 2. Data pribadi yang diproses (kategori & contoh)

| Kategori | Contoh (ditemukan) | Sensitif? |
|---|---|---|
| Identitas dasar | nama, nama sapaan, Semut-ID (`SMT-…`) | Tidak |
| Kontak | nomor HP, email, username portal, foto profil | Tidak |
| Kredensial | password portal Odoo (hash), **PIN 6 digit (hash+pepper di `ir.config_parameter` — pindah ke env/secret)** | Ya (kredensial) |
| Jaringan | alamat (koloni), lokasi kasar (peta), rute angkot | Tidak |
| Transaksi | alamat pengiriman (catatan order `note`), total, pembayaran | Tidak |
| Konten | chat, komentar, foto bukti misi, foto UMKM | Tidak (kecuali eksplisit) |
| Audit | catatan chatter, log IP/request-id (rencana Fase 1) | Tidak |

## 3. ROPA (Record of Processing Activities)

| Aktivitas | Kategori data | Subjek | Penerima | Penyimpanan | Retensi | Pengamanan |
|---|---|---|---|---|---|---|
| Registrasi & login | identitas, HP, PIN | customer/PIC | PT LKB (internal) | Odoo `res.partner`/`res.users` | aktif akun + 5 thn (evaluasi) | hash+pepper, rate-limit, device coach |
| Katalog & order | nama, alamat, order | customer | PT LKB | Odoo `sale.order`, filestore | 5 thn | kontrol akses internal, backup |
| Chat/DM | isi pesan | internal & member | PT LKB | `x_namlah.chat.message` + chatter | 1 thn (evaluasi) | kontrol akses, tidak dipakai untuk iklan |
| Foto bukti/UMKM | foto produk | merchant | PT LKB | filestore | 2 thn | kontrol akses |
| eLearning | progress kuis/sertifikat | internal | PT LKB | `website_slides` | 1 thn | kontrol akses |
| Notifikasi | isi pesan, nomor tujuan | semua | Meta/WhatsApp, Telegram | `x_namlah.whatsapp.message`, log Telegram | tidak disimpan isi PIN (redaksi) | dry-run default sampai siap |

## 4. Transfer lintas negara / pemroses

| Pemroses | Data dikirim | Lokasi | Catatan |
|---|---|---|---|
| Telegram (`lokalmartbot`) | nomor HP, isi PIN/OTP | LN (irrelevant to users in Indonesia? Telegram = UAE/UE) | Hanya untuk kirim PIN; konten tidak disimpan server |
| Meta WhatsApp Cloud API | nomor, template pesan (order update) | LN (US/IE) | Dry-run sampai WABA siap + template disetujui |
| Cloudflare (Tunnel/WAF/DNS) | traffic HTTPS, IP, string identitas | LN (US/globe) | Catat sebagai pemroses; pertimbangkan region ID |
| Object storage (rencana: R2/B2) | backup DB + filestore | LN (US) | Enkripsi sebelum upload; region ID dikaji |
| Daftar pemroses diperlakukan sebagai **prosesor** — perlu DPA kalau ada | — | — | — |

## 5. Risiko & mitigasi

| Risiko | Dampak | Mitigasi | Status |
|---|---|---|---|
| Kebocoran PIN (pepper di DB yang sama) | Akun dambil alih | pindah pepper ke env/secret file; rate limit; lockout; device coach | rencana, belum |
| Kebocoran lintas koloni | Reputasi, kepercayaan koperasi | record rules + suite isolasi tenant; stop uid 2 | parsial (dulu company_id backfill; ADR-002 §11.1 sekarang `hr.department` + kode koloni + membership `active`; tes belum) |
| Retensi terlalu lama | Pelanggaran PP 33/2026 | tulis kebijakan retensi + purge terjadwal | belum |
| Akses internal berlebihan | Insider threat | PIC grup minimum, 2FA admin/PIC (rencana), audit log | parsial |
| DPIA tidak dipasang sebelum go-live | Kegagalan regulasi | dokumen ini + review penasihat hukum + DPO + ROPA final | draf |
| Transfer tanpa basis | Sanksi | ROPA + DPA + transparansi ke subjek | belum |
| Tidak ada jalur penghapusan/portabilitas | Pelanggaran hak subjek | SOP hapus/export + kontak PIC (rencana) | belum |

## 6. Hak subjek data & SOP

- **Hak akses & koreksi**: via aplikasi (Akun → edit) atau PIC koloni (verifikasi → perbarui di Odoo admin).
- **Hak penghapusan** (right to erasure): permintaan ke PIC koloni → PIC Nasional → admin Institute → `active=False` + hapus data contoh + dokumentasikan; retensi legal bila ada sengketa.
- **Hak keberatan/otomasi**: keputusan kurasi dilakukan manusia (PIC), bukan ML — tidak ada keputusan otomatis atas orang perorangan.
- **Masa respons**: 3 × 24 jam (PP 33/2026).
- **Pemberitahuan pelanggaran**: draft notifikasi breach (internal 1 jam → PIC Nasional → telepon/WA ke pelanggan terdampak & narahubung dalam 3 × 24 jam — dalam bahasa sederhana) — dokumen terpisah.

## 7. Opt-out & consent

- Consent checkbox di registrasi: "Saya setuju data saya diproses sesuai Kebijakan Privasi" + link kebijakan (bukan bundled dengan S&K umum; terpisa dari centang lain).
- Consent checkbox terpisah untuk notifikasi WA/Telegram.
- Pengguna dapat menarik consent: kontak PIC → PIC Nasional → proses 7 hari kerja.

## 8. Siapa yang percaya & tenggat (saran)

| Dokumen/tindakan | Pemilik | Tenggat (usulan) |
|---|---|---|
| Review DPIA & ROPA final | PT LKB + penasihat hukum | **sebelum Fase 1/minggu depan** |
| privacy policy / kebijakan privasi (halaman publik `/privasi` di Sarang Semut website) | PT LKB + hukum | **sebelum pilot go-live** |
| Konsen registrasi di app | Devs | minggu ini |
| Retensi data + purge job | Devs + PT LKB | Fase 1 |
| ROPA final (ditandatangani DPO/PPDP bila ditunjuk) | PT LKB | sebelum go-live |
| DPA dengan Telegram/Meta/Cloudflare | PT LKB legal | sebelum go-live |

---

*Dokumen ini disusun dari inspeksi repo lokalmart dan production instance `<odoo_dir>` per 14 Nov 2026. Dibuat tanpa intervensi hukum; saran akhir = penasihat hukum Anda.*

---
## Addendum 14 Nov 2026 — status & keputusan owner

- **Pengendali data = PT Lokal Karya Bakti** (keputusan 14 Nov 2026). PPDP (bila diperlukan)
  ditunjuk PT LKB.
- **Domain produksi = lokal.or.id** (API: `api.lokal.or.id`).
- **Tidak ada VPS** (keputusan 14 Nov 2026) — server mati jadwal malam; aplikasi wajib
  bekerja tanpa server (offline-first wajib untuk customer/kasir/kurir/UMKM).
- **Target legal FINAL = 1 Januari 2027** (PP 33/2026 berlaku 16 Jan 2027; ketentuan
  225 pasal, Pasal 225). Semua target legal ready sebelum 2027-01-01.
- **Onboarding PIC wajib eLearning** (tasks di menu Aktivitas, tanpa keluar dari app) —
  semua peran, bukan hanya ratu/kasir/kurir/UMKM.
- **DPIA = kerangka/contoh** — final menunggu review penasihat hukum/DPO.
- **Pricelists per company branch/koloni** otomatis dibuat dengan ACL editable oleh PIC
  masing-masing cabang (PIC nasional CRU, wilayah read-only on branches lain; PT LKB
  owns global defaults Siang/Malam). **Status: historical/superseded (ADR-002 §11.1,
  30 Nov 2026)** — company bukan pembeda koloni; pricelist mengikuti entitas/analytic
  koloni pada satu ledger, `company_ids` transitional (§7.5, sunset 2026-12-31).
