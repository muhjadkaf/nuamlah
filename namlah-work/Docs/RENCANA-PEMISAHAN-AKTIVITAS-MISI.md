# Rencana pemisahan `Aktivitas` dan `Misi Namlah`

> Status: **Rencana — belum diimplementasikan**
> Arahan owner: 2026-11-27 (hasil wawancara)
> Pemilik domain: `namlah_project` (lihat [`ADR-001-pemilik-modul-project.md`](ADR-001-pemilik-modul-project.md))
> Dokumen induk: [`MENU-MATRIX.md`](MENU-MATRIX.md)

## 1. Keputusan hasil wawancara

1. `namlah_project` tetap menjadi **pemilik tunggal** schema, view, guard, event,
   record rule, dan menu untuk model `project.*` (ADR-001 tidak berubah).
2. `Aktivitas` = **penugasan yang dibuat dan ditetapkan oleh Ratu/admin**. Fokus
   menu ini adalah membuat task, menetapkan penerima, mengawasi, dan mengarsipkan.
3. `Misi Namlah` = **penugasan berbasis role** (`x_namlah_role_code`, misalnya
   kurir, surveyor, driver, kasir), bukan sekadar task dengan `plan_code`.
   `x_namlah_plan_code` tetap menjadi metadata opsional, bukan syarat Misi.
4. Keduanya **bukan alias**. Alias `Misi Namlah` → `AktivitasScreen`
   (`beranda_screen.dart:580-582`) wajib dihapus pada fase implementasi.
5. **Template project/aktivitas belum diputuskan.** Bila dibuat, hasil template
   dipakai untuk membuat `Aktivitas` (lihat bagian 3).

Dokumen ini hanya merencanakan; tidak mengubah kode Odoo maupun Flutter.

## 2. Perbedaan kedua menu

| Aspek | `Aktivitas` | `Misi Namlah` |
| --- | --- | --- |
| Fungsi utama | Ratu/admin membuat dan menetapkan task | Task ditujukan ke role tertentu dan dijalankan sesuai role itu |
| Pembuat | Ratu/admin | Ratu/admin sebagai penugasan; pelaksana sesuai role penerima |
| Penentu data | koloni, penerima, stage, `jobKind` | koloni + `x_namlah_role_code`; `planCode` hanya metadata |
| Domain backend | task koloni tanpa syarat role/plan | `x_namlah_role_code != False` dalam scope koloni |
| Layar klien | `AktivitasScreen` (sudah ada, difokuskan ke penugasan) | `MisiScreen` (rencana, belum dibuat) |
| Endpoint | route task/kanban yang sudah ada dan terdaftar | endpoint misi khusus (rencana, belum dibuat; inventaris menyusul) |
| Mutasi | lewat Service API `namlah_project` | lewat Service API `namlah_project` + event `misi.*` |
| Izin | Ratu/admin membuat-mengubah-mengarsipkan; anggota melihat dan memproses task yang diterima | actor melihat/mengubah hanya misi yang sesuai role dan koloninya |
| Bukti | smoke 2026-11-27 pada `activity/koloni` dan `tasks/stages` (teruji sebagian) | smoke misi khusus belum ada; tidak boleh diwakili bukti `Aktivitas` |

## 3. Template project/aktivitas (belum diputuskan)

Owner belum yakin perlu tidaknya menu tersendiri. Penjelasan singkat sebagai bahan keputusan:

- **Apa itu:** pustaka cetakan task/project yang berisi `templateCode`, role
  default, urutan stage/`stepCode`, aturan proof, dan rujukan SOP. Field
  `x_namlah_template_code` sudah ada di `project.project`, `project.task`, dan
  milestone, tetapi belum ada layar pengelolaannya.
- **Manfaat:** penugasan Ratu/admin lebih cepat dan konsisten; jejak asal template
  jelas; mengurangi task yang dibuat manual dengan stage/proof berbeda-beda.
- **Biaya:** perlu model/view/API baru, seed dan migrasi, pengujian terpisah,
  serta kebijakan siapa yang boleh mengubah template.
- **Hasil bila dibuat:** sesuai jawaban owner, template mencetak **Aktivitas**,
  bukan otomatis menjadi Misi. Misi tetap ditentukan oleh role penerima.
- **Keputusan sementara:** tidak masuk D1–D3; dicatat sebagai calon Fase D4
  (opsional) dan baru dikerjakan bila owner memutuskan.

## 4. Kepemilikan artefak

| Artefak | Pemilik | Catatan |
| --- | --- | --- |
| Field `x_namlah_*` di `project.*` | `namlah_project` | Kedua menu memakai model yang sama |
| Action/menu `Aktivitas` dan `Misi Namlah` | `namlah_project/views/menu_views.xml` | Dua XML ID dan dua domain |
| Guard fold, compute, proof | `namlah_project` | Konsumen tidak boleh menimpa |
| Event `misi.*` dan hook | `namlah_project` | Diterbitkan untuk task dengan `roleCode` terisi |
| Record rule Project | `namlah_project` | Berlaku untuk kedua menu |
| Layar dan klien | `apps/namlah_app` | `AktivitasScreen` vs `MisiScreen`, tidak saling memanggil |

## 5. Rencana backend Odoo

- Di `namlah_project/views/menu_views.xml`:
  - tambah `action_namlah_activities` + `menu_namlah_activities` untuk task
    penugasan Ratu/admin dalam scope koloni, tanpa filter `roleCode`/`planCode`;
  - `action_namlah_missions` + `menu_namlah_missions` direvisi menjadi domain
    berbasis `[('x_namlah_role_code', '!=', False)]` + scope koloni. Domain lama
    `[('x_namlah_plan_code', '!=', False)]` tidak lagi dipakai sebagai penentu Misi.
- Kedua menu berada di bawah `project.menu_project_management` dengan group
  `project.group_project_user`; sequence dibedakan.
- Endpoint misi khusus (rencana, belum dibuat) wajib:
  - memakai `namlah_route(peran=..., scope=['koloni'])` deny-by-default;
  - memfilter `roleCode` di server, bukan di klien;
  - mengembalikan `404` untuk role/record di luar koloni dan `403` untuk actor
    tanpa koloni;
  - didaftarkan ke `scripts/api_route_inventory.json` sebelum diuji.
- Mutasi task dari kedua menu wajib melewati Service API `namlah_project`.
  Event `misi.*` diterbitkan untuk task dengan `roleCode` terisi.

## 6. Rencana klien Flutter

- Hapus `case 'Misi Namlah':` dari `beranda_screen.dart:580-582`.
- Tambah launcher `Misi Namlah` → `MisiScreen()` (file baru, rencana) dengan
  daftar task sesuai role actor.
- `AktivitasScreen` difokuskan ke penugasan Ratu/admin: buat task, tetapkan
  penerima, pantau stage, arsipkan; tidak lagi merepresentasikan Misi.
- Klien API misi dan cache SharedPreferences terpisah dari Aktivitas.
- Setelah implementasi: `flutter analyze --no-pub lib` tetap `0 error, 0 warning`.

## 7. Kontrak data & izin

| Kontrak | `Aktivitas` | `Misi Namlah` |
| --- | --- | --- |
| Request utama | koloni opsional untuk admin; actor terikat koloni | `roleCode` dari actor; daftar difilter server |
| Respons | `tasks[]`, `stages[]`, milestone | `missions[]` berisi `roleCode`, `assignee`, `stepCode`, `proof`, `planCode` opsional |
| Error umum | `401` tanpa sesi, `403` beda koloni/role, `409` proof belum penuh | `401`/`403` sama, `404` misi tidak ada / di luar koloni |
| Penulisan | Service API `namlah_project` untuk penugasan Ratu/admin | Service API `namlah_project` + event `misi.*` |
| Inventaris route | sudah ada | akan ditambahkan di D1 |

## 8. Tahapan & kriteria penerimaan

| Fase | Isi | Selesai bila |
| --- | --- | --- |
| D0 — Dokumen | Dokumen ini + amandemen ADR + arsitektur + doc menu + matriks | Definisi penugasan Ratu/admin vs penugasan role tertulis; alias wajib dihapus |
| D1 — Backend | Dua action/menu Odoo, endpoint misi berbasis role, guard/record rule | Inventory diperbarui; `check_deny_by_default.py --enforce` lolos; smoke per menu terpisah |
| D2 — Klien | Hapus alias, `MisiScreen`, method klien dan cache misi | Launcher membuka layar berbeda; `flutter analyze` 0 error/0 warning |
| D3 — Cutover | Uji terintegrasi, update status doc menu ke teruji live | Bukti Aktivitas dan Misi tercatat terpisah; tidak ada launcher alias |
| D4 — Opsional | Template project/aktivitas bila owner memutuskan | Menu template hanya mencetak Aktivitas; tidak mengubah definisi Misi |

## 9. Migrasi data & risiko

- Task dengan `x_namlah_role_code` terisi masuk Misi; tanpa role masuk Aktivitas.
  `planCode` tetap metadata, bukan penentu menu.
- Tidak ada perubahan schema/field; action lama berbasis `plan_code` perlu direvisi
  di D1, bukan dihapus datanya.
- Risiko: klien lama memakai route Aktivitas untuk misi. Mitigasi: pertahankan
  route lama selama D1–D2, hapus alias di D3.
- Risiko: event `misi.*` dobel. Mitigasi: publish hanya lewat Service API owner
  dan hanya bila `roleCode` terisi.
- Risiko: template dibuat tanpa keputusan. Mitigasi: D4 opsional, tidak masuk
  implementasi D1–D3.

## 10. Bukti pengujian (rencana)

- Aktivitas: bukti lama tetap berlaku untuk penugasan Ratu/admin saja.
- Misi: daftar periksa baru—login per role, daftar misi sesuai `roleCode` dan
  koloni, detail task, proof/guard, event `misi.*`, `404` lintas koloni, dan
  launcher membuka `MisiScreen` bukan `AktivitasScreen`.
- Kedua hasil ditulis terpisah; tidak boleh saling mewakili.

## 11. Referensi

- [`ADR-001-pemilik-modul-project.md`](ADR-001-pemilik-modul-project.md)
- [`ARSITEKTUR-NAMLAH-PROJECT.md`](ARSITEKTUR-NAMLAH-PROJECT.md)
- [`MENU-MATRIX.md`](MENU-MATRIX.md)
- [`menus/aktivitas.md`](menus/aktivitas.md)
- [`menus/misi-namlah.md`](menus/misi-namlah.md)
