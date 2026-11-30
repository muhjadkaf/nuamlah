# SOP Gerak Data Namlah — Aktivitas, Misi, Template, Proof & Akses Record

> Status: ringkasan operasional, diselaraskan 2026-11-28 dengan checkout utama
> (root). Sumber kebenaran deploy adalah root (`namlah-odoo-addons/`, `apps/`,
> `packages/`). **Riwayat:** dulu ada mirror/artefak porting `namlah-work/`,
> sudah **dihapus 28 Nov 2026** (commit `24f3c7a`); bukan path aktif.
> Matriks menu: [`MENU-MATRIX.md`](MENU-MATRIX.md). Ringkasan gate:
> [`GATE-MATRIX.md`](GATE-MATRIX.md). Kepemilikan modul:
> [`ADR-001-pemilik-modul-project.md`](ADR-001-pemilik-modul-project.md).

## Prinsip

1. **Satu alur, dua wajah.** `Aktivitas` = penugasan dan pelaporan oleh
   Ratu/admin (tanpa filter `roleCode`). `Misi Namlah` = penugasan per
   `x_namlah_role_code` untuk kurir, surveyor, driver, kasir, dan peran lain.
   Alias lama `Misi Namlah → AktivitasScreen` sudah dihapus; `MisiScreen`
   aktif di root.
2. **Pemilik tunggal domain inti misi.** `project.task`, field `x_namlah_*`,
   guard fold, proof, dan event dikelola `namlah_project`. Semua **mutasi inti
   misi** (create/stage/proof/assign/archive) wajib lewat Service API
   `namlah_project` (`namlah_create_mission`, `namlah_assign`,
   `namlah_set_stage`, `namlah_submit_proof`, `namlah_decide_proof`, plus method
   struktural pada amandemen ADR-001); **baca** lintas modul diizinkan.
   Penulisan **field domain konsumen** (sale order, invoice, rating, akuntansi)
   dicatat sebagai pengecualian di allowlist checker per field + alasan.
   Lihat [`GATE-MATRIX.md`](GATE-MATRIX.md).
3. **Template pusat, koperasi memilih.** Katalog `x_namlah.work.template` adalah
   39 template aktif milik platform/Sarang Semut. Koperasi read-only; Ratu/admin
   hanya memilih dan menjalankan. Setiap menu punya satu template
   `MENU-<SLUG>-01`.
4. **Dua level guard template.** Level 1: setiap mutasi `POST/PUT/PATCH/DELETE`
   wajib punya template aktif untuk menu pengirim route. Level 2: pelaksanaan
   lapangan wajib punya tugas aktif bila `x_require_active_task=true`. Detail di
   [`GATE-MATRIX.md`](GATE-MATRIX.md).
5. **Proof sebelum selesai.** Stage dengan `fold=true` ditolak selama
   `x_namlah_proof_status` bernilai `required`/`pending`. Satu-satunya jalan
   resmi adalah `namlah_set_stage(force=True, reason=...)`; `namlah_force_fold`
   dilarang di luar owner dan dijaga checker. `force=True` hanya aksi istimewa
   Ratu/admin dan alasan wajib dicatat.
6. **Akses mengikuti tugas atau grant.** Di luar scope koloni, actor wajib
   memiliki tugas aktif atau grant `x_namlah.data_access` yang masih berlaku.
   Ratu/admin tercatat otomatis sebagai grant; member dapat menutup pengajuan
   sendiri yang belum diputus.
7. **Jejak audit wajib.** Event ditulis ke `x_namlah.event` lewat helper
   `namlah_project` (fail-silent agar aksi bisnis tidak dibatalkan). Bisa dibaca
   lewat `GET /api/activity/templates/<id>/audit` untuk `membership.*`.
8. **Respons konsisten.** Sukses `{ok:true, ...}`; gagal `{ok:false, error:"..."}`
   dengan HTTP status. Kode seperti `TEMPLATE_MISSING` atau `PROOF_REQUIRED`
   dalam dokumen ini adalah **label dokumentasi**, bukan field `error.code`
   aktual.
9. **Yang belum dibuktikan tetap terbuka.** Angka inventory root final
   pasca-port dan smoke write per role belum diverifikasi; jangan mengganti
   angka 263 (root) / 282–275 (mirror) dengan angka baru tanpa bukti.

## Tabel SOP 31 menu

`Proof` = nilai `x_required_proof` pada template menu. `Tugas aktif` = nilai
`x_require_active_task` (level 2 hanya berlaku untuk prefix pelaksanaan
lapangan). SOP inti ringkas dari `x_sop` di katalog pusat.

| # | Menu / slug | Template | SOP inti | Proof | Tugas aktif | Gate khas |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Beranda / `beranda` | `MENU-BERANDA-01` | Tinjau KPI dan notifikasi koloni sebelum mengambil keputusan. | `none` | tidak | eLearning Ratu untuk statistik tertentu |
| 2 | Katalog Koloni / `katalog-koloni` | `MENU-KATALOG-KOLONI-01` | Periksa kelengkapan data produk sebelum menerbitkan ke katalog. | `required` | tidak | Ratu/admin; publish submission |
| 3 | Katalog Jastip / `katalog-jastip` | `MENU-KATALOG-JASTIP-01` | Verifikasi supplier dan harga sebelum menerbitkan Jastip. | `required` | tidak | Jastip prepaid harus lunas sebelum selesai |
| 4 | Komunitas / `komunitas` | `MENU-KOMUNITAS-01` | Pantau kanal diskusi dan tindak laporan sesuai SOP komunitas. | `none` | tidak | Native Discuss kanonik |
| 5 | Aktivitas / `aktivitas` | `MENU-AKTIVITAS-01` | Ratu/admin menyusun rencana, melaksanakan, lalu melaporkan aktivitas. | `required` | tidak | Tab **Template program kerja**; Kanban 3 status |
| 6 | Peta Koloni / `peta-koloni` | `MENU-PETA-KOLONI-01` | Validasi titik lokasi sebelum memperbarui peta koloni. | `required` | tidak | `fetchPins` bergantung data pin |
| 7 | Validasi Produk / `validasi-produk` | `MENU-VALIDASI-PRODUK-01` | Periksa foto, deskripsi, dan harga sebelum memutuskan validasi. | `required` | tidak | Ratu/admin; antrean submission |
| 8 | Misi Namlah / `misi-namlah` | `MENU-MISI-NAMLAH-01` | Ambil misi sesuai `roleCode`, kerjakan, unggah bukti, lalu minta validasi. | `required` | ya | `/api/missions*`, dialog **Akses Data** |
| 9 | Kurasi Katalog / `kurasi-katalog` | `MENU-KURASI-KATALOG-01` | Pilih kandidat dan pindahkan katalog hanya setelah review Ratu. | `required` | tidak | Ratu/admin; `moveProducts` |
| 10 | Kasir / `kasir` | `MENU-KASIR-01` | Buka shift, catat transaksi, rekonsiliasi kas, lalu tutup shift. | `required` | ya | eLearning Kasir; prefix `/api/cashier/` |
| 11 | Paket / `paket` | `MENU-PAKET-01` | Ambil paket, kirim ke penerima, unggah bukti serah terima. | `required` | ya | eLearning Kurir; Jastip prepaid lunas |
| 12 | Survey / `survey` | `MENU-SURVEY-01` | Kunjungi lokasi, isi form survey, unggah foto, minta validasi. | `required` | ya | Prefix `/api/survey/`; kirim bukti |
| 13 | Toko / `toko` | `MENU-TOKO-01` | Periksa data toko dan lokasi sebelum menyimpan perubahan. | `required` | tidak | Ratu/admin; `updateStoreLocation` |
| 14 | Transportasi / `transportasi` | `MENU-TRANSPORTASI-01` | Jalankan jadwal angkutan dan laporkan kendala di lapangan. | `required` | ya | eLearning Angkutan; prefix `/api/transport/` |
| 15 | Ojek / `ojek` | `MENU-OJEK-01` | Terima order, jalankan trip, konfirmasi selesai dengan bukti. | `required` | ya | eLearning Kurir; trip/driver |
| 16 | Peta Trip / `peta-trip` | `MENU-PETA-TRIP-01` | Pantau posisi trip dan laporkan deviasi rute. | `none` | tidak | `TaskMapScreen`; aksi trip belum diuji |
| 17 | E-Wallet / `e-wallet` | `MENU-E-WALLET-01` | Tinjau saldo dan permintaan top-up sebelum memproses. | `required` | tidak | Ratu/admin approve/reject |
| 18 | Barang Bekas / `barang-bekas` | `MENU-BARANG-BEKAS-01` | Periksa kondisi barang sebelum menerbitkan ke katalog. | `required` | tidak | Ratu/admin review |
| 19 | Tiket Kereta / `tiket-kereta` | `MENU-TIKET-KERETA-01` | Gunakan estimasi GAPEKA untuk informasi, bukan pemesanan. | `none` | tidak | Statis/simulasi, bukan booking |
| 20 | Log WhatsApp / `log-whatsapp` | `MENU-LOG-WHATSAPP-01` | Pantau log dan retry pengiriman yang gagal. | `none` | tidak | 5 API aktif; Ratu/admin |
| 21 | Authenticator / `authenticator` | `MENU-AUTHENTICATOR-01` | Verifikasi identitas sebelum mengaktifkan TOTP. | `required` | tidak | TOTP tersedia; login belum 2FA (terbuka) |
| 22 | Jejaring Koloni / `jejaring-koloni` | `MENU-JEJARING-KOLONI-01` | Ajukan dan review tautan koloni sebelum disetujui. | `required` | tidak | Ratu/admin; `proposeLink`/`reviewKoloniLink` |
| 23 | Koloni / `koloni` | `MENU-KOLONI-01` | Setiap perubahan data koloni wajib memiliki rencana dan audit. | `required` | tidak | Admin; 8 API kelola koloni/anggota |
| 24 | QR Namlah / `qr-namlah` | `MENU-QR-NAMLAH-01` | Cetak QR setelah data identitas terverifikasi. | `required` | tidak | Admin institute; scan identity publik |
| 25 | Tracing Namlah / `tracing-namlah` | `MENU-TRACING-NAMLAH-01` | Catat batch dan unit sebelum status tracing diubah. | `required` | tidak | Admin institute; ledger permanen |
| 26 | Membership / `membership` | `MENU-MEMBERSHIP-01` | Lihat status keanggotaan sebelum memperbarui profil. | `none` | tidak | Alias → `Akun Saya` |
| 27 | Pustaka / `pustaka` | `MENU-PUSTAKA-01` | Pinjam dan kembalikan buku sesuai entitlement. | `none` | tidak | `/api/pustaka/books/<id>/file?format=pdf\|epub` |
| 28 | CCTV Kios / `cctv-kios` | `MENU-CCTV-KIOS-01` | Pantau snapshot CCTV dan tindak lanjuti temuan. | `none` | tidak | Prefix `/api/iot/` |
| 29 | Scent Live Console / `alkaff-live-console` | `MENU-ALKAFF-LIVE-CONSOLE-01` | Pilih target LOKAL atau ALKAFF, lalu jalankan simulasi live: keyword → `1/2/3` → mixing → quotation → DM oleh viewer. | `none` | tidak | Satu UI lewat gateway `/scent/console/v1/`; `x_menu_code` lama dipertahankan; fitur LOKAL-only tampil `supported:false` di ALKAFF; tanpa API TikTok/auto-DM |
| 30 | Akun Saya / `akun-saya` | `MENU-AKUN-SAYA-01` | Perbarui profil dan keamanan akun sesuai SOP. | `none` | tidak | Submenu termasuk **Kurasi Mega** bersyarat |
| 31 | Kurasi Mega / `kurasi-mega` | `MENU-KURASI-MEGA-01` | Review kandidat koloni MEGA sebelum memilih. | `required` | tidak | Koloni `mega_lokalkaryabakti` + Ratu/admin |

> **Label vs kode (2026-11-30).** Menu nomor 29 kini bernama **Scent Live Console**,
> memilih target **LOKAL** (`scent.lokal.or.id`) atau **ALKAFF** (`alkaff.lokal.or.id`).
> Template, `x_code`, dan `x_menu_code` sengaja tidak diganti (`alkaff-live-console`,
> `MENU-ALKAFF-LIVE-CONSOLE-01`) agar level 1 guard dan metadata klien lama tetap cocok.
> Semua perintah Flutter melewati gateway same-origin `/scent/console/v1/` pada host
> `namlah.lokal.or.id`, bukan memanggil dua host theater secara langsung. Kontrak lengkap:
> [`menus/scent-live-console-api.md`](menus/scent-live-console-api.md). Langkah verifikasi
> untuk capabilities/batch/preset kedua target **akan dijalankan**; angka uji lama tidak
> diubah dan tidak dianggap mencakup gateway baru.

Template alur tambahan di luar 31 menu (total 39): `AKT-PENDATAAN-01`,
`AKT-GOTONG-ROYONG-01`, `MIS-KURIR-01`, `MIS-SURVEY-01`, `AKT-SEMUT-BARU-01`,
`MIS-SEMUT-BARU-01`, `MIS-KASIR-ID-01`, dan `MIS-AGEN-ID-01`. Empat terakhir
menjalankan undangan Semut ID serta pemberian/blokir peran kasir/agen lewat
`POST /api/activity/templates/<id>/membership`.

## Alur end-to-end

1. **Rencana.** Ratu/admin membuka tab **Template program kerja** di
   `Aktivitas`, memilih template aktif, lalu menentukan penerima. `kind=aktivitas`
   mencetak satu `Aktivitas`; `kind=misi` mencetak satu misi per `roleCode`.
   Penugasan manual juga boleh, langsung di `Aktivitas`.
2. **Penulisan.** Klien memanggil Service API `namlah_project`. Field
   `x_namlah_template_code`, `x_namlah_role_code`, `x_namlah_koloni_code`,
   `step_code`, dan `x_namlah_required_proof` ikut tersimpan. Event `misi.*`
   diterbitkan untuk task dengan `roleCode` terisi.
3. **Pembukaan menu.** Actor membuka `Aktivitas` atau `Misi Namlah`. Server
   memfilter koloni dan role; `planCode` hanya metadata, bukan penentu menu.
4. **Gate masuk mutasi.** `namlah_route` menjalankan CSRF/origin check, lalu
   `menu_template_guard`: level 1 (template aktif) dan, untuk prefix lapangan,
   level 2 (tugas aktif yang belum `fold` dan proof bukan `required`/`pending`).
   e-learning diverifikasi per handler bila peran memerlukannya.
5. **Pelaksanaan.** Actor menjalankan tugas, mengirim bukti lewat
   `namlah_submit_proof`, dan memindahkan stage lewat `namlah_set_stage`.
   Jika butuh record di koloni/scope lain, cek dulu lewat
   `GET /api/activity/access/check`.
6. **Akses record.** Bila `allowed=false`, ajukan lewat
   `POST /api/activity/access/request`. Ratu/admin memutus dengan `/grant`
   atau `/reject`; member dapat menutup pengajuan `requested`-nya lewat
   **Batalkan**; Ratu/admin mencabut `granted` lewat **Cabut**. Lihat
   [Kontrak `/api/activity/access*`](#kontrak-apiactivityaccess).
7. **Penutupan.** Ratu/admin memanggil `namlah_decide_proof`; proof menjadi
   `approved`/`rejected` sebelum stage `fold`. `misi.selesai` terbit saat stage
   terminal tercapai. `force=True` memerlukan alasan tertulis.
8. **Audit.** Jejak dibaca lewat `GET /api/activity/templates/<id>/audit`
   (`membership.*`) dan `x_namlah.event` untuk `data_access.*`/`access.denied`.
   Event gagal tulis bersifat fail-silent, jadi audit wajib dicek saat rapor.

## Tata cara tombol di UI

Tombol berada di `Aktivitas`/`Misi Namlah` dan dialog **Akses Data & Record**.
Widget utama: `apps/namlah_app/lib/widgets/activity_access_dialog.dart`;
klien: `packages/namlah_shared/lib/src/namlah_api_parts/misi.dart`.

| Tombol | Siapa | Endpoint / aksi | Syarat & hasil |
| --- | --- | --- | --- |
| **Jalankan SOP** | Ratu/admin | `POST /api/activity/templates/<id>/membership` | Template aktif; membuat/menautkan misi lalu menutupnya lewat Service API `namlah_project`. |
| **Akses Data → Minta** | Member/Ratu | `POST /api/activity/access/request` | `templateCode`, `model`, `resId`, `operation`, `reason` wajib; `taskId` opsional dan harus cocok dengan template. State awal `requested`. |
| **Akses Data → Cek** | Semua | `GET /api/activity/access/check` | Menampilkan `allowed`, sumber `task`/`grant`/`ratu`/`none`, dan alasan. |
| **Setujui** | Ratu/admin | `POST /api/activity/access/<id>/grant` | Hanya `requested`; `note` opsional; `expiresAt` opsional; event `data_access.granted`. |
| **Tolak** | Ratu/admin | `POST /api/activity/access/<id>/reject` | Hanya `requested`; alasan wajib; event `data_access.rejected`. |
| **Batalkan** | Member | `POST /api/activity/access/<id>/revoke` | Hanya `requested` milik sendiri (`partnerId` cocok); alasan wajib; state akhir `revoked`; event `data_access.cancelled`. |
| **Cabut** | Ratu/admin | `POST /api/activity/access/<id>/revoke` | Hanya `granted`; alasan wajib; state akhir `revoked`; event `data_access.revoked`. |
| **Audit** | Semua | dialog detail + `/audit` | Menampilkan `requestedBy`, `grantedBy`, `partnerId`, `roleCode`, alasan, dan waktu. |
| **Kirim Bukti** | Pelaksana | `namlah_submit_proof` via Service API | `required`/`pending` mengunci stage `fold` sampai Ratu memutus. |

> **Batalkan dan Cabut memakai endpoint yang sama.** Bedanya hanya actor dan
> state awal: member membatalkan `requested` miliknya, Ratu/admin mencabut
> `granted`. Pengajuan `requested` milik member diputus Ratu/admin lewat
> **Setujui** atau **Tolak**, bukan lewat **Cabut**. Kedua aksi `revoke`
> mewajibkan alasan.

## Kontrak `/api/activity/access*`

Semua route memakai `namlah_route(..., auth='none', csrf=False,
peran=['member'], scope=['koloni'])`. Otorisasi sesi, peran, dan scope tetap
dievaluasi di handler. Endpoint ini dikecualikan dari guard level-record
karena body-nya memang sedang mengajukan akses, tetapi **guard template level 1
tetap berlaku**.

| Route | Method | Permintaan | Sukses | Gagal umum |
| --- | --- | --- | --- | --- |
| `/api/activity/access` | GET | Query opsional `templateCode`, `taskId`, `state`, `limit` (1–200, default 100). | `{ok:true, accesses:[...], total}` | `400` `limit` bukan angka; `401` sesi invalid. |
| `/api/activity/access/request` | POST | `templateCode`, `model`, `resId>0`, `operation`, `reason` wajib; `taskId`, `koloniCode` opsional. | `{ok:true, access:{...}}` state `requested` | `400` field wajib/operasi salah; `401` sesi; `403` scope koloni; `404` template/tugas tidak ada. |
| `/api/activity/access/<id>/grant` | POST | `note` opsional; `expiresAt` opsional (kosong = tidak ada batas). | `{ok:true, access:{...}}` state `granted` | `403` bukan Ratu/admin; `400` state bukan `requested` / `expiresAt` salah; `404` tidak ditemukan. |
| `/api/activity/access/<id>/reject` | POST | `reason` wajib. | `{ok:true, access:{...}}` state `rejected` | `403` bukan Ratu/admin; `400` alasan kosong / state bukan `requested`. |
| `/api/activity/access/<id>/revoke` | POST | `reason` wajib. | `{ok:true, access:{...}}` state `revoked` | `401` sesi; `403` bukan Ratu/admin dan bukan pemohon `requested`; `400` alasan kosong / state tidak memenuhi; `404` tidak ditemukan. |
| `/api/activity/access/check` | GET | Query `model`, `resId`, `operation`, `templateCode`. | `{ok:true, allowed, source, reason}` | `allowed=false` + `source='none'`; event `access.denied` ditulis bila konteks lengkap. |

### Isi `access` (payload list dan aksi)

`id`, `accessId`, `code`, `templateCode`, `templateId`, `taskId`, `partnerId`,
`requestedBy`, `roleCode`, `model`, `resId`, `operation`, `state`, `reason`,
`koloniCode`, `grantedById`, `grantedBy`, `grantedAt`, `expiresAt`, `note`.

### Aturan kewenangan `revoke`

```text
actor = pemohon (partnerId cocok) DAN state = requested  → action_cancel()
    → x_state = revoked, event data_access.cancelled     [tombol "Batalkan"]

actor = Ratu/admin DAN state = granted                   → action_revoke()
    → x_state = revoked, event data_access.revoked       [tombol "Cabut"]

selain itu                                               → 403
```

Ratu/admin juga tunduk scope koloni untuk aksi `grant`/`reject`/`revoke`
(kecuali `roleCode='admin'`, yang lintas koloni). Pembatalan oleh pemohon sudah
diikat ke `partnerId`-nya sendiri.

### State dan event

`x_state`: `requested|granted|rejected|revoked|expired`.
`x_operation`: `read|write|create|unlink|export`.

| Transisi | Event |
| --- | --- |
| Pengajuan dibuat (idempoten untuk pasangan yang sama) | `data_access.requested` |
| Ratu/admin menyetujui | `data_access.granted` |
| Ratu/admin menolak `requested` | `data_access.rejected` |
| Ratu/admin mencabut `granted` | `data_access.revoked` |
| Member membatalkan `requested` miliknya | `data_access.cancelled` |
| Cek/guard menolak akses | `access.denied` |

`x_expires_at` dipakai guard sebagai batas berlaku grant. **Catatan terbuka:**
belum ada cron yang mengubah otomatis status menjadi `expired`; pengecekan
berlaku memakai perbandingan `x_expires_at > now()`.

## Rujukan

- [`GATE-MATRIX.md`](GATE-MATRIX.md) — matriks auth, role/scope/CSRF, eLearning,
  template, proof, akses record, dan gate khusus.
- [`MENU-MATRIX.md`](MENU-MATRIX.md) — daftar 31 menu dan status docs.
- [`menus/scent-live-console-api.md`](menus/scent-live-console-api.md) — kontrak konsol
  universal: target, gateway, capabilities, bus, state, dan fitur LOKAL-only.
- [`menus/aktivitas.md`](menus/aktivitas.md),
  [`menus/misi-namlah.md`](menus/misi-namlah.md).
- [`ARSITEKTUR-NAMLAH-PROJECT.md`](ARSITEKTUR-NAMLAH-PROJECT.md),
  [`ADR-001-pemilik-modul-project.md`](ADR-001-pemilik-modul-project.md),
  [`RENCANA-PEMISAHAN-AKTIVITAS-MISI.md`](RENCANA-PEMISAHAN-AKTIVITAS-MISI.md).
- [`NAMLAH-FIELDS-AUDIT-2026-11-17.md`](NAMLAH-FIELDS-AUDIT-2026-11-17.md) §0.2
  untuk field `x_namlah.data_access`.
