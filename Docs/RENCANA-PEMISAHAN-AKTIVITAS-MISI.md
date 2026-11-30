# Rencana pemisahan `Aktivitas` dan `Misi Namlah`

> Status: **Diterapkan 2026-11-27** (dokumen ini dipertahankan sebagai arsitektur + bukti keputusan)
> Arahan owner: 2026-11-27 (hasil wawancara + penyempurnaan model Sarang Semut)
> Pemilik domain: `namlah_project` (lihat [`ADR-001-pemilik-modul-project.md`](ADR-001-pemilik-modul-project.md))
> Dokumen induk: [`MENU-MATRIX.md`](MENU-MATRIX.md)

## 1. Model dan keputusan

1. **Sarang Semut** adalah platform; **koloni** adalah unit koperasi di dunia
   nyata. Setiap koperasi bekerja dalam scope koloninya sendiri.
2. `namlah_project` tetap menjadi **pemilik tunggal** schema, view, guard, event,
   record rule, dan menu untuk model `project.*` (ADR-001 tidak berubah).
3. `Aktivitas` = **penugasan yang dibuat dan ditetapkan oleh Ratu/admin**. Fokus
   menu ini adalah membuat task, menetapkan penerima, mengawasi, dan mengarsipkan.
4. `Misi Namlah` = **penugasan berbasis role** (`x_namlah_role_code`, misalnya
   kurir, surveyor, driver, kasir), bukan sekadar task dengan `plan_code`.
   `x_namlah_plan_code` tetap metadata opsional, bukan syarat Misi.
5. Keduanya **bukan alias**. Alias `Misi Namlah` → `AktivitasScreen`
   (`beranda_screen.dart:580-582`) sudah dihapus di root; launcher langsung
   membuka `MisiScreen()`.
6. Platform menyediakan **katalog template program kerja**. Template dikelola
   **pusat** oleh Sarang Semut; koperasi hanya memilih dan memakai, tidak
   mengubahnya.
7. Ratu mengakses template lewat **tab di menu `Aktivitas`**, bukan menu tersendiri.
   **Jenis template yang menentukan hasilnya**: template bertipe aktivitas
   mencetak `Aktivitas`, template bertipe misi mencetak `Misi` per role.
8. Kontrol dan review real-time wajib menampilkan: **Kanban tiga status**
   (akan dilakukan / sedang berjalan / selesai), **ringkasan KPI**, **riwayat &
   audit**, dan **notifikasi**.

> Catatan pembaruan keputusan: pada wawancara pertama template masih "belum
> yakin" dan hasilnya disebut "Buat Aktivitas". Setelah model Sarang Semut
> dijelaskan, owner memutuskan template diakses lewat tab `Aktivitas` dan hasil
> mengikuti jenis template. Dokumen ini memakai keputusan yang terbaru.

Dokumen ini dipertahankan sebagai arsitektur + bukti keputusan. Keadaan akhir
yang dituju sudah ada di checkout utama (root): alias dihapus, `MisiScreen`
aktif, katalog template aktif, proof gate milik `namlah_project`, dan akses
record diikat ke tugas aktif/grant `x_namlah.data_access`. Rincian operasional
ada di [`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md) dan
[`GATE-MATRIX.md`](GATE-MATRIX.md).

## 2. Perbedaan kedua menu

| Aspek | `Aktivitas` | `Misi Namlah` |
| --- | --- | --- |
| Fungsi utama | Ratu/admin membuat dan menetapkan task | Task ditujukan ke role tertentu dan dijalankan sesuai role itu |
| Pembuat | Ratu/admin, manual atau dari template aktivitas | Ratu/admin dari template misi; pelaksana sesuai role penerima |
| Penentu data | koloni, penerima, stage, `jobKind` | koloni + `x_namlah_role_code`; `planCode` hanya metadata |
| Domain backend | task koloni tanpa syarat role/plan | `x_namlah_role_code != False` dalam scope koloni |
| Layar klien | `AktivitasScreen` (tab template aktif) | `MisiScreen` aktif di root; bukan alias |
| Endpoint | route task/kanban aktif dan terdaftar | `/api/missions*` aktif di root dan terdaftar |
| Mutasi | lewat Service API `namlah_project` | lewat Service API `namlah_project` + event `misi.*` |
| Izin | Ratu/admin membuat-mengubah-mengarsipkan; anggota melihat dan memproses task yang diterima | actor melihat/mengubah hanya misi yang sesuai role dan koloninya |
| Bukti | smoke 2026-11-27 pada `activity/koloni` dan `tasks/stages` (teruji sebagian) | smoke `/api/missions*`, katalog/audit template `200/ok=true`; bukti tidak diwakili `Aktivitas` |

## 3. Template program kerja (katalog platform)

- **Pemilik:** Sarang Semut (pusat). Koperasi tidak membuat atau mengubah
  template; koperasi hanya memilih template untuk dipakai di koloninya.
- **Akses:** tab "Template program kerja" di dalam menu `Aktivitas`. Tidak ada
  menu tersendiri untuk template.
- **Isi template:** `templateCode`, jenis hasil (`aktivitas`/`misi`), role default,
  urutan stage/`stepCode`, aturan proof, dan rujukan SOP. Model katalog pusat
  `x_namlah.work.template` aktif di root (39 template); koperasi hanya membaca
  lewat tab `Aktivitas`. Field `x_namlah_template_code` tetap di
  `project.project`, `project.task`, dan milestone sebagai jejak pemakaian.
- **Cetakan:**
  - template jenis **aktivitas** → task penugasan Ratu/admin tanpa `roleCode`
    wajib, masuk ke `Aktivitas`;
  - template jenis **misi** → task dengan `x_namlah_role_code` terisi, masuk ke
    `Misi Namlah` dan memicu event `misi.*`.
- **Manfaat:** Ratu tinggal memilih program kerja yang sudah disiapkan platform,
  lalu membagikannya ke anggota/koperasi; pembagian tugas, pelaksanaan, kontrol,
  dan review memakai satu alur yang konsisten.
- **Biaya:** perlu model/view katalog, endpoint daftar+detail template, endpoint
  "pakai template", seed pusat, pengujian terpisah, dan penjagaan agar koperasi
  tidak dapat mengubah data katalog.

## 4. Kontrol dan review real-time

Empat hal wajib tersedia, baik di `Aktivitas` maupun di `Misi Namlah` sesuai
scope masing-masing:

| Komponen | Isi |
| --- | --- |
| Kanban tiga status | Akan dilakukan → Sedang berjalan → Selesai, per koperasi/anggota/role |
| Ringkasan KPI | Jumlah tugas per status, per role, dan per anggota |
| Riwayat & audit | Event `misi.*`, siapa mengubah apa, dan kapan |
| Notifikasi | Pemberitahuan langsung saat status berubah |

Status "selesai" tetap tunduk aturan proof `namlah_project`; guard fold tidak
boleh dilewati kecuali ada alasan tertulis di payload event. Proof `required`
atau `pending` menghasilkan `409` dan stage tidak boleh `fold`. Hal ini sudah
diimplementasikan, bukan lagi usulan.

Setiap mutasi juga melewati **guard template**: level 1 menolak `POST/PUT/PATCH/
DELETE` bila `menuCode` tidak punya template aktif; level 2 mewajibkan tugas
aktif untuk pelaksanaan lapangan. Akses ke record di luar tugas aktif wajib
memakai grant `x_namlah.data_access` yang disetujui Ratu/admin. Pengajuan yang
belum diputus dapat ditutup oleh pemohon sendiri lewat **Batalkan**; status
akhirnya tetap `revoked`, tetapi eventnya `data_access.cancelled`. Lihat
[`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md).

## 5. Kepemilikan artefak

| Artefak | Pemilik | Catatan |
| --- | --- | --- |
| Field `x_namlah_*` di `project.*` | `namlah_project` | Kedua menu memakai model yang sama |
| Katalog template program kerja | Platform / Sarang Semut (pusat) | Koperasi bersifat read-only; Ratu hanya memilih |
| Action/menu `Aktivitas` dan `Misi Namlah` | `namlah_project/views/menu_views.xml` | Dua XML ID dan dua domain |
| Guard fold, compute, proof | `namlah_project` | Konsumen tidak boleh menimpa |
| Event `misi.*` dan hook | `namlah_project` | Diterbitkan untuk task dengan `roleCode` terisi |
| Record rule Project | `namlah_project` | Berlaku untuk kedua menu |
| Layar dan klien | `apps/namlah_app` | `AktivitasScreen` (termasuk tab template) vs `MisiScreen`, tidak saling memanggil |

## 6. Rencana backend Odoo

- Di `namlah_project/views/menu_views.xml`:
  - tambah `action_namlah_activities` + `menu_namlah_activities` untuk task
    penugasan Ratu/admin dalam scope koloni, tanpa filter `roleCode`/`planCode`;
  - `action_namlah_missions` + `menu_namlah_missions` direvisi menjadi domain
    berbasis `[('x_namlah_role_code', '!=', False)]` + scope koloni. Domain lama
    `[('x_namlah_plan_code', '!=', False)]` tidak lagi dipakai sebagai penentu Misi.
- Endpoint misi khusus dan katalog template sudah aktif di root dan wajib:
  - memakai `namlah_route(peran=..., scope=['koloni'])` deny-by-default;
  - memfilter `roleCode`, koloni, dan jenis template di server, bukan di klien;
  - mengembalikan `404` untuk role/record/template di luar koloni dan `403`
    untuk actor tanpa koloni;
  - menolak upaya koperasi menulis/mengubah katalog template pusat (`403`);
  - didaftarkan ke `scripts/api_route_inventory.json` sebelum diuji.
- Mutasi task dari kedua menu dan dari "pakai template" wajib melewati Service
  API `namlah_project`. Event `misi.*` diterbitkan hanya untuk task dengan
  `roleCode` terisi (hasil template jenis misi). Endpoint akses
  `/api/activity/access*` menulis `data_access.requested|granted|rejected|
  revoked|cancelled` (dan `access.denied`) ke `x_namlah.event` dan menyimpan
  grant di `x_namlah.data_access`. Tombol **Batalkan** (member, `requested`
  milik sendiri) dan **Cabut** (Ratu/admin, `granted`) memakai endpoint
  `revoke` yang sama; keduanya mewajibkan alasan, tetapi eventnya berbeda.

## 7. Rencana klien Flutter

- `case 'Misi Namlah':` lama di `beranda_screen.dart:580-582` sudah dihapus.
- Launcher `Misi Namlah` → `MisiScreen()` aktif di root dengan daftar task sesuai
  role actor; klien memakai `/api/missions*`.
- Tab "Template program kerja" di `AktivitasScreen` aktif: daftar template pusat
  (read-only), detail `templateCode`/jenis/step/proof/SOP, dan tombol
  "Pakai template" untuk Ratu/admin. Hasil cetakan diarahkan ke `Aktivitas`
  atau ke `Misi` sesuai jenis template—bukan pilihan bebas di klien.
- Kanban tiga status, ringkasan KPI, riwayat audit, dan notifikasi tersedia
  pada kedua layar sesuai scope.
- Klien API misi dan cache SharedPreferences terpisah dari Aktivitas.
- Tombol UI wajib: **Jalankan SOP**, **Akses Data** (Minta/Setujui/Tolak/
  **Batalkan** untuk member / **Cabut** untuk Ratu-admin / Cek), **Audit**,
  **Kirim Bukti**. **Batalkan** dan **Cabut** sama-sama memakai
  `POST /api/activity/access/<id>/revoke`; alasan wajib pada keduanya. Tata
  caranya ada di
  [`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md#tata-cara-tombol-di-ui).
- `flutter analyze --no-pub lib` tetap menjadi gate `0 error, 0 warning`.

## 8. Kontrak data & izin

| Kontrak | `Aktivitas` | `Misi Namlah` |
| --- | --- | --- |
| Request utama | koloni opsional untuk admin; actor terikat koloni | `roleCode` dari actor; daftar difilter server |
| Respons | `tasks[]`, `stages[]`, milestone | `missions[]` berisi `roleCode`, `assignee`, `stepCode`, `proof`, `planCode` opsional |
| Template | daftar/detail template pusat; `templateCode` + jenis hasil | hasil template jenis misi membawa `roleCode` |
| Error umum | `401` tanpa sesi, `403` beda koloni/role, `409` proof belum penuh | `401`/`403` sama, `404` misi tidak ada / di luar koloni |
| Penulisan | Service API `namlah_project` untuk penugasan Ratu/admin | Service API `namlah_project` + event `misi.*` |
| Inventaris route | task, template, dan akses aktif; hitung dari source root | `/api/missions*` masuk inventory root (281 route/102 file per 30 Nov 2026; 263/282 adalah angka historis) |

## 9. Tahapan & kriteria penerimaan

| Fase | Isi | Status di root |
| --- | --- | --- |
| D0 — Dokumen | Dokumen ini + amandemen ADR + arsitektur + doc menu + matriks | Selesai: definisi penugasan Ratu/admin vs role, katalog template, tab template, aturan proof dan akses tertulis |
| D1 — Backend | Dua action/menu Odoo, endpoint misi berbasis role, katalog+pakai template, guard template, akses record | Selesai: `/api/missions*`, `/api/activity/templates*`, `/api/activity/access*` aktif; guard deny-by-default lolos pada inventory root; koperasi ditolak mengubah template |
| D2 — Klien | Alias dihapus, `MisiScreen`, tab template, widget KPI/audit/notifikasi | Selesai: launcher membuka layar berbeda; cetakan mengikuti jenis template; tombol SOP/Akses/Audit/Bukti tersedia |
| D3 — Cutover | Uji terintegrasi, update status doc menu | Selesai pada keadaan yang dituju: bukti Aktivitas dan Misi tercatat terpisah; tidak ada launcher alias. Catatan terbuka: angka inventory final pasca-port dan smoke write per role masih perlu diverifikasi ulang |

## 10. Migrasi data & risiko

- Task dengan `x_namlah_role_code` terisi masuk Misi; tanpa role masuk Aktivitas.
  `planCode` tetap metadata, bukan penentu menu.
- Tidak ada perubahan schema inti; action lama berbasis `plan_code` sudah
  direvisi ke `roleCode`, datanya tidak dihapus.
- Risiko klien lama memakai route Aktivitas untuk misi sudah ditutup: alias
  dihapus dan klien memakai `/api/missions*`. Route Kanban Aktivitas tetap ada
  untuk penugasan Ratu/admin, bukan pengganti Misi.
- Risiko: event `misi.*` dobel. Mitigasi: publish hanya lewat Service API owner
  dan hanya bila `roleCode` terisi.
- Risiko: koperasi mengubah template pusat. Mitigasi: katalog read-only untuk
  koperasi; penulisan hanya oleh platform dan ditolak dengan `403` di server.
- Risiko: jenis template tidak cocok dengan role penerima. Mitigasi: validasi
  `roleCode` saat "pakai template" di Service API, bukan di klien.

## 11. Bukti pengujian (status)

- Aktivitas: bukti lama tetap berlaku untuk penugasan Ratu/admin saja.
- Misi: login per role, daftar misi sesuai `roleCode` dan koloni, detail task,
  proof/guard, event `misi.*`, `404` lintas koloni, dan launcher membuka
  `MisiScreen` bukan `AktivitasScreen`—sudah tercatat di
  [`menus/misi-namlah.md`](menus/misi-namlah.md).
- Template: daftar template pusat tampil di tab Aktivitas; koperasi tidak bisa
  mengubah; cetakan aktivitas masuk Aktivitas, cetakan misi masuk Misi.
- Akses: `GET .../check` mengembalikan `allowed` dan sumber `task`/`grant`/`ratu`/
  `none`; permintaan tanpa alasan ditolak `400`, akses tanpa dasar ditolak `403`.
- Review: kanban tiga status, KPI, riwayat audit, dan notifikasi sesuai scope.
- Semua hasil ditulis terpisah; tidak boleh saling mewakili. **Catatan terbuka:**
  smoke write per role dan angka inventory root pasca-port perlu dijalankan ulang
  sebelum klaim "teruji penuh".

## 12. Referensi

- [`ADR-001-pemilik-modul-project.md`](ADR-001-pemilik-modul-project.md)
- [`ARSITEKTUR-NAMLAH-PROJECT.md`](ARSITEKTUR-NAMLAH-PROJECT.md)
- [`MENU-MATRIX.md`](MENU-MATRIX.md)
- [`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md)
- [`GATE-MATRIX.md`](GATE-MATRIX.md)
- [`menus/aktivitas.md`](menus/aktivitas.md)
- [`menus/misi-namlah.md`](menus/misi-namlah.md)
