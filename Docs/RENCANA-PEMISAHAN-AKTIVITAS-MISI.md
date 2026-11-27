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
   (`beranda_screen.dart:580-582`) wajib dihapus pada fase implementasi.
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

Dokumen ini hanya merencanakan; tidak mengubah kode Odoo maupun Flutter.

## 2. Perbedaan kedua menu

| Aspek | `Aktivitas` | `Misi Namlah` |
| --- | --- | --- |
| Fungsi utama | Ratu/admin membuat dan menetapkan task | Task ditujukan ke role tertentu dan dijalankan sesuai role itu |
| Pembuat | Ratu/admin, manual atau dari template aktivitas | Ratu/admin dari template misi; pelaksana sesuai role penerima |
| Penentu data | koloni, penerima, stage, `jobKind` | koloni + `x_namlah_role_code`; `planCode` hanya metadata |
| Domain backend | task koloni tanpa syarat role/plan | `x_namlah_role_code != False` dalam scope koloni |
| Layar klien | `AktivitasScreen` (sudah ada; ada tab template) | `MisiScreen` (rencana, belum dibuat) |
| Endpoint | route task/kanban yang sudah ada dan terdaftar | endpoint misi khusus (rencana, belum dibuat; inventaris menyusul) |
| Mutasi | lewat Service API `namlah_project` | lewat Service API `namlah_project` + event `misi.*` |
| Izin | Ratu/admin membuat-mengubah-mengarsipkan; anggota melihat dan memproses task yang diterima | actor melihat/mengubah hanya misi yang sesuai role dan koloninya |
| Bukti | smoke 2026-11-27 pada `activity/koloni` dan `tasks/stages` (teruji sebagian) | smoke misi khusus belum ada; tidak boleh diwakili bukti `Aktivitas` |

## 3. Template program kerja (katalog platform)

- **Pemilik:** Sarang Semut (pusat). Koperasi tidak membuat atau mengubah
  template; koperasi hanya memilih template untuk dipakai di koloninya.
- **Akses:** tab "Template program kerja" di dalam menu `Aktivitas`. Tidak ada
  menu tersendiri untuk template.
- **Isi template:** `templateCode`, jenis hasil (`aktivitas`/`misi`), role default,
  urutan stage/`stepCode`, aturan proof, dan rujukan SOP. Field
  `x_namlah_template_code` sudah ada di `project.project`, `project.task`, dan
  milestone; layar pengelolaan katalog pusat masih harus dibuat.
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
boleh dilewati kecuali ada alasan tertulis di payload event.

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
- Endpoint misi khusus dan endpoint katalog template (rencana, belum dibuat)
  wajib:
  - memakai `namlah_route(peran=..., scope=['koloni'])` deny-by-default;
  - memfilter `roleCode`, koloni, dan jenis template di server, bukan di klien;
  - mengembalikan `404` untuk role/record/template di luar koloni dan `403`
    untuk actor tanpa koloni;
  - menolak upaya koperasi menulis/mengubah katalog template pusat (`403`);
  - didaftarkan ke `scripts/api_route_inventory.json` sebelum diuji.
- Mutasi task dari kedua menu dan dari "pakai template" wajib melewati Service
  API `namlah_project`. Event `misi.*` diterbitkan hanya untuk task dengan
  `roleCode` terisi (hasil template jenis misi).

## 7. Rencana klien Flutter

- Hapus `case 'Misi Namlah':` dari `beranda_screen.dart:580-582`.
- Tambah launcher `Misi Namlah` → `MisiScreen()` (file baru, rencana) dengan
  daftar task sesuai role actor.
- Di `AktivitasScreen`, tambah tab "Template program kerja": daftar template
  pusat (read-only), detail `templateCode`/jenis/step/proof/SOP, dan tombol
  "Pakai template" untuk Ratu/admin. Hasil cetakan diarahkan ke `Aktivitas`
  atau ke `Misi` sesuai jenis template—bukan pilihan bebas di klien.
- Tambah/widget kanban tiga status, ringkasan KPI, riwayat audit, dan notifikasi
  pada kedua layar sesuai scope.
- Klien API misi dan cache SharedPreferences terpisah dari Aktivitas.
- Setelah implementasi: `flutter analyze --no-pub lib` tetap `0 error, 0 warning`.

## 8. Kontrak data & izin

| Kontrak | `Aktivitas` | `Misi Namlah` |
| --- | --- | --- |
| Request utama | koloni opsional untuk admin; actor terikat koloni | `roleCode` dari actor; daftar difilter server |
| Respons | `tasks[]`, `stages[]`, milestone | `missions[]` berisi `roleCode`, `assignee`, `stepCode`, `proof`, `planCode` opsional |
| Template | daftar/detail template pusat; `templateCode` + jenis hasil | hasil template jenis misi membawa `roleCode` |
| Error umum | `401` tanpa sesi, `403` beda koloni/role, `409` proof belum penuh | `401`/`403` sama, `404` misi tidak ada / di luar koloni |
| Penulisan | Service API `namlah_project` untuk penugasan Ratu/admin | Service API `namlah_project` + event `misi.*` |
| Inventaris route | sudah ada untuk task; template menyusul di D1 | akan ditambahkan di D1 |

## 9. Tahapan & kriteria penerimaan

| Fase | Isi | Selesai bila |
| --- | --- | --- |
| D0 — Dokumen | Dokumen ini + amandemen ADR + arsitektur + doc menu + matriks | Definisi penugasan Ratu/admin vs penugasan role, katalog template pusat, dan tab template tertulis; alias wajib dihapus |
| D1 — Backend | Dua action/menu Odoo, endpoint misi berbasis role, endpoint katalog+pakai template, guard/record rule | Inventory diperbarui; `check_deny_by_default.py --enforce` lolos; smoke per menu terpisah; koperasi ditolak mengubah template |
| D2 — Klien | Hapus alias, `MisiScreen`, tab template di `AktivitasScreen`, widget KPI/audit/notifikasi | Launcher membuka layar berbeda; cetakan mengikuti jenis template; `flutter analyze` 0 error/0 warning |
| D3 — Cutover | Uji terintegrasi, update status doc menu ke teruji live | Bukti Aktivitas dan Misi tercatat terpisah; tidak ada launcher alias; review real-time terverifikasi |

## 10. Migrasi data & risiko

- Task dengan `x_namlah_role_code` terisi masuk Misi; tanpa role masuk Aktivitas.
  `planCode` tetap metadata, bukan penentu menu.
- Tidak ada perubahan schema/field; action lama berbasis `plan_code` perlu direvisi
  di D1, bukan dihapus datanya.
- Risiko: klien lama memakai route Aktivitas untuk misi. Mitigasi: pertahankan
  route lama selama D1–D2, hapus alias di D3.
- Risiko: event `misi.*` dobel. Mitigasi: publish hanya lewat Service API owner
  dan hanya bila `roleCode` terisi.
- Risiko: koperasi mengubah template pusat. Mitigasi: katalog read-only untuk
  koperasi; penulisan hanya oleh platform dan ditolak dengan `403` di server.
- Risiko: jenis template tidak cocok dengan role penerima. Mitigasi: validasi
  `roleCode` saat "pakai template" di Service API, bukan di klien.

## 11. Bukti pengujian (rencana)

- Aktivitas: bukti lama tetap berlaku untuk penugasan Ratu/admin saja.
- Misi: daftar periksa baru—login per role, daftar misi sesuai `roleCode` dan
  koloni, detail task, proof/guard, event `misi.*`, `404` lintas koloni, dan
  launcher membuka `MisiScreen` bukan `AktivitasScreen`.
- Template: daftar template pusat tampil di tab Aktivitas; koperasi tidak bisa
  mengubah; cetakan aktivitas masuk Aktivitas, cetakan misi masuk Misi.
- Review: kanban tiga status, KPI, riwayat audit, dan notifikasi sesuai scope.
- Semua hasil ditulis terpisah; tidak boleh saling mewakili.

## 12. Referensi

- [`ADR-001-pemilik-modul-project.md`](ADR-001-pemilik-modul-project.md)
- [`ARSITEKTUR-NAMLAH-PROJECT.md`](ARSITEKTUR-NAMLAH-PROJECT.md)
- [`MENU-MATRIX.md`](MENU-MATRIX.md)
- [`menus/aktivitas.md`](menus/aktivitas.md)
- [`menus/misi-namlah.md`](menus/misi-namlah.md)
