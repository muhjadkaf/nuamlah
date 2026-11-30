# Arsitektur Discuss Sarang Semut

> Status: **DRAFT usulan** (30 Nov 2026)  
> Dasar: wawancara Bagian 5, modul `namlah_discuss`, `website_slides`, LiveKit.

## 1. Tujuan

Discuss menjadi permukaan sosial-komunitas Sarang Semut: **chat internal, media sosial komunitas, forum, dan akses e-learning mobile-friendly/gamified**.

## 2. Information Architecture

| Area | Fungsi | Akses awal | Moderasi |
|---|---|---|---|
| Beranda | Kabar, pengumuman, aktivitas, postingan prioritas Ratu | sesuai scope unit/aliansi | Ratu/Admin |
| Artikel | Tulisan resmi/pengetahuan; ditulis & dipublish Ratu | lintas aliansi sesuai kebijakan | Ratu/Admin |
| Pesan/DM | Chat 1:1/grup kecil | Ratu↔Ratu tanpa aliansi; Semut↔Semut jika aliansi | Ratu/Admin + report |
| Forum | Diskusi terbuka/topik | semua anggota sesuai scope | Ratu/Admin + report |
| Kelas/E-learning Forum | Diskusi per kelas, review/bintang | peserta kelas/anggota sesuai aturan | Ratu/Admin/pengajar |
| Live room | Telepon/video call LiveKit | anggota + tamu eksternal berundangan | host/Admin/Ratu |

## 3. Aturan akses

- **Ratu**: bisa DM antar Ratu tanpa aliansi; postingannya diprioritaskan di Beranda.
- **Aliansi**: Semut-ID antar koloni beraliansi bisa berkomunikasi dan melihat konten sesuai scope aliansi.
- **Peran-ID**: Semut dengan peran aktif memiliki badge/logo peran.
- **Tamu eksternal**: hanya lewat undangan LiveKit/tautan terkontrol; tidak otomatis jadi Semut-ID.

## 4. Moderasi dan audit

Tindakan minimum: hide, unhide, delete soft, warn, mute/suspend sementara, escalate ke task template, audit log.

Setiap tindakan moderasi menyimpan: aktor, target, alasan, waktu, scope, template/task terkait.

## 5. Keterkaitan dengan Project Template

| Event Discuss | Template/task |
|---|---|
| Laporan konten | task moderasi |
| Publikasi artikel penting | task publikasi/review opsional |
| Permintaan buka forum resmi/unit | task approval opsional |
| Insiden LiveKit/tamu eksternal | task security review |

## 6. E-learning & gamification

- Setiap kelas memiliki ruang diskusi.
- Anggota dapat memberi review/bintang (usulan: hanya yang enrolled/completed).
- Gamification: badge penyelesaian, streak, poin partisipasi, leaderboard opt-in.
- E-learning completion dapat memicu gate membership/peran.

## 7. Kebutuhan teknis

- LiveKit service + token server-side + audit undangan eksternal.
- Notifikasi in-app/push/WA/Telegram/email sesuai preferensi.
- Anti-spam: rate limit, report, moderation queue, trust level.
- Mobile-first UI untuk feed, forum, kelas, dan live room.