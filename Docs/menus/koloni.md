# `Koloni` — Arsitektur & Review

> Status: teruji sebagian
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## Label status (pakai persis)

| Label | Arti |
| --- | --- |
| `API lengkap, belum diuji live` | UI + method klien + route backend ditemukan oleh audit statis; smoke test per role belum tercatat. |
| `API lengkap, teruji live` | Ada bukti smoke test tanggal tertentu di `../MENU-SMOKE-YYYY-MM-DD.md`. |
| `Bergantung data/role` | Kode ada; perilaku bergantung seed, koloni, atau role tertentu. |
| `Alias menu lain` | Tidak punya layar sendiri; membuka menu lain. |
| `Statis/simulasi` | Tidak memakai Odoo; data lokal atau iframe simulasi. |
| `Gap teridentifikasi` | Ada ketidaksesuaian kode/kontrak yang belum diperbaiki. |

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Koloni` |
| Kategori | `Koloni` |
| Role yang melihat | `admin` (`beranda_screen.dart:388-394`) |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/koloni_admin_screen.dart` |
| Layar turunan | `create_koloni_screen.dart` (tab Buat Koloni), `screens/koloni_switcher_sheet.dart` (paginasi/cari koloni), `_ColonyDetailSheet` di file yang sama (anggota + undang/ubah/hapus) |

## 2. Perilaku semestinya

- **Happy path:** Admin membuka menu → tiga tab tampil: Daftar Koloni, Permintaan, Buat Koloni → daftar koloni dimuat dengan pencarian dan batas 200 (`koloni_admin_screen.dart:94-116`) → antrean role dan join request dimuat (`koloni_admin_screen.dart:120-144`) → admin membuka detail koloni, mengundang anggota via email, mengubah role, atau mengeluarkan anggota → detail dimuat ulang setelah aksi.
- **Jalur template/SOP:** Selain tombol di detail koloni, Ratu/admin bisa menjalankan
  undangan Semut ID baru serta pemberian/pemblokiran peran `kasir`/`agen` lewat
  tombol aksi di `Aktivitas` dan `Misi`. Endpoint
  `POST /api/activity/templates/<id>/membership` memakai helper yang sama dengan
  endpoint koloni, menautkan misi, dan menulis `x_namlah.event` (`membership.*`).
- **Empty state:** Tidak ada koloni → daftar kosong dan total `0`; tidak ada task role/join → panel Permintaan kosong; detail koloni tanpa anggota → daftar anggota kosong.
- **Error state:** Kegagalan fetch ditampilkan sebagai pesan generik "Gagal memuat. Periksa koneksi/peran Anda." (`koloni_admin_screen.dart:118`); kegagalan aksi → SnackBar dari `result.error`. Backend menolak `403` bila bukan Ratu/admin, `404` bila koloni/membership tidak ada, `400` bila email/role tidak valid, dan `429` bila pembuatan koloni terlalu sering (`semut.py:373-394`).
- **Batas kewenangan:** Launcher hanya untuk `admin`, tetapi aksi anggota di detail koloni juga diuji `_isManager` untuk `admin`/`ratu` (`koloni_admin_screen.dart:532-535,596,667,708`). Backend memberi `canOverride` hanya untuk admin — yakni membership aktif ber-role `admin` atau superuser `base.group_system`; role dari mirror partner tidak diakui (`helpers.py`). Ratu tidak boleh langsung menetapkan role Ratu/Admin tanpa task approval (`colonies.py:518-534`). Endpoint create menerima `peran=['ratu','admin']` (`semut.py:370-371`).

## 3. Arsitektur (alur data)

```text
UI widget (KoloniScreen._loadList / KoloniSwitcherSheet._load)
  → ApiClient.fetchColonies(query, offset, limit)
  → GET /api/colonies?limit=200&offset=0&q=...
  → colonies.colonies (colonies.py:747)
  → res.partner dengan x_namlah_is_koloni
  → tidak ada layanan eksternal

UI widget (_ColonyDetailSheet._load)
  → ApiClient.fetchKoloniMembers(koloniCode)
  → GET /api/koloni/members?koloni=<code>
  → colonies.koloni_members (colonies.py:439)
  → res.partner + x_namlah.membership (x_status='active' DAN x_active=True)
  → role anggota HANYA dari membership aktif; mirror `res.partner.x_namlah_role_code`
    bukan sumber role. Partner tanpa membership aktif tidak masuk daftar anggota.
  → tidak ada

UI widget (Undang / Ubah role / Keluarkan anggota)
  → ApiClient.inviteKoloniMember / setKoloniMemberRole / removeKoloniMember
  → POST /api/koloni/invite-member
    POST /api/koloni/members/<id>/role
    POST /api/koloni/members/<id>/remove
  → colonies.koloni_invite_member / koloni_member_set_role / koloni_member_remove (colonies.py:514,626,706)
  → res.users + res.partner + x_namlah.membership
  → OTP email opsional saat undang

UI widget (tab Permintaan)
  → ApiClient.fetchRoleQueue / fetchColonyJoinRequests
    → decideRoleTask / decideColonyJoinRequest
  → GET /api/roles?scope=queue · GET /api/colonies/requests?scope=queue
    POST /api/roles/task/<id>/decide · POST /api/colonies/requests/<id>/{approve,reject}
  → roles + colonies controller (fase1_parity.dart:226,264,516,533)
  → project.task + x_namlah.membership
  → DM non-fatal ke pemohon/Ratu tujuan

UI widget (tab Buat Koloni)
  → ApiClient.createKoloni(...)
  → POST /api/koloni/create
  → semut.koloni_create (semut.py:370)
  → res.partner (koloni + founder) + res.users + x_namlah.membership
  → OTP email non-fatal
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `koloni_admin_screen.dart:44-55,94-164,525-737`; `koloni_switcher_sheet.dart:55-93`; `create_koloni_screen.dart:52` | Tiga tab, detail sheet, paginasi sheet |
| Klien | `fase1_parity.dart:226-279,298-331,516-553`; `fase2_validasi_kurasi.dart:41-159,454-489`; `fase2_validasi_kurasi.dart:43` | 8 method utama matriks + method keputusan + `fetchKoloniRoles` |
| Route | `GET /api/colonies`; `GET /api/koloni/members`; `POST /api/koloni/invite-member`; `POST /api/koloni/members/<id>/role`; `POST /api/koloni/members/<id>/remove`; `GET /api/roles?scope=queue`; `GET /api/colonies/requests?scope=queue`; `POST /api/koloni/create` | `peran=['member'], scope=['koloni']` umum; handler membatasi Ratu/admin; create `peran=['ratu','admin']` |
| Controller | `colonies.py:417,439,514,626,706,747,850`; `roles.py:158,345`; `semut.py:370` | `namlah_route` deny-by-default + `is_ratu_or_admin` / `canOverride` |
| Model | `res.partner`, `res.users`, `hr.employee`, `x_namlah.membership`, `project.task`, `x_namlah.chat.message` | Daftar anggota hanya memakai `x_status='active' DAN x_active=True`; `hr.employee` kanonik, `res.partner` hanya mirror; ACL rinci: `perlu verifikasi` |
| Eksternal | tidak ada | Pengiriman OTP email bersifat opsional dan non-fatal |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/colonies` | `q`, `limit`, `offset` | `colonies[]`, `total`, `offset`, `hasMore` | `401` sesi; `ok: false` |
| `GET /api/koloni/members` | `koloni=<code>` (admin tanpa koloni boleh kosong → lintas koloni) | `koloni`, `ratu`, `members[]`, `byKind`, `canOverride` | `400` koloni wajib; `403` bukan ratu/admin; `404` koloni tidak ada |
| `GET /api/koloni/roles` | tanpa query | `roles[]` berisi `code`, `label`, `privileged`, `canOverride` | `403` bukan ratu/admin |
| `POST /api/koloni/invite-member` | `koloniCode`, `email`, `name`, `roleCode` | `ok: true`, `member.partnerId` | `400` email/role; `403` scope/role; `429` pembatasan terkait |
| `POST /api/koloni/members/<id>/role` | `membershipId`, `roleCode`, `koloniCode` opsional | `ok: true` | `400` role invalid; `403` bukan admin untuk role istimewa; `404` membership tidak ada |
| `POST /api/koloni/members/<id>/remove` | `membershipId`, `koloniCode` opsional | `ok: true` | `403` role/scope; `404` membership tidak ada |
| `GET /api/roles` · `GET /api/colonies/requests` | `scope=queue` | `tasks[]`, `memory[]` | `403` bukan ratu/admin |
| `POST /api/koloni/create` | `founderName`, `founderPhone`, `koloniName`, `kecamatan`, `password`, `founderEmail` opsional | `semutId`, `koloniCode`, `portalLogin`, `membershipId` | `400` validasi; `403` role; `429` rate limit |

Ketentuan aktif (ADR-002 D2/D3/D5): `membershipId` pada request/respons harus
merujuk membership dengan `x_status='active'` **dan** `x_active` bukan `False`.
Sebelum keputusan `action_approve`/`action_reject`/`action_block`, mirror
`hr.employee` dan `res.partner` hanya memakai `member` (atau nilai lama) serta
user hanya memegang `base.group_user`; role yang diminta hanya tersimpan di
`x_namlah.membership.x_role_code`. Semut-ID/role-ID actor dibaca dari
membership aktif, bukan dari mirror `res.partner`/`hr.employee`; pengguna login
tanpa membership aktif mendapat `semutId=''` dan `roleCode='pending'`.
Pengecualian eksplisit hanya `base.group_system` (`roleCode='admin'`,
`systemAdmin=true`, Semut-ID tetap kosong tanpa membership aktif).

## 5. Prasyarat & konfigurasi

- Seed/data minimum: partner koloni aktif, actor admin dengan sesi terverifikasi, project/stage untuk task role dan join, serta email unik untuk undangan/pendirian koloni.
- Parameter `ir.config_parameter`: tidak ada yang disetel khusus untuk menu ini; flag keamanan mutasi umum tetap berlaku (`_decorators.py:91-95`). Pembuatan koloni memakai pembatas laju internal `_registration_allowed('koloni_create', 2, 3600)` (`semut.py:373-375`), bukan parameter.
- Layanan eksternal: OTP email via `namlah.email.otp` hanya bila email founder/anggota diisi; kegagalannya tidak membatalkan transaksi.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `koloni_admin_screen.dart:44-55,94-164,525-737`; `koloni_switcher_sheet.dart:55-93`; `create_koloni_screen.dart:52`; `beranda_screen.dart:388-394,629-630` |
| Klien | `fase1_parity.dart:226-331,516-553`; `fase2_validasi_kurasi.dart:41-159,454-489` |
| Route backend | `colonies.py:417,439,514,626,706,747,850`; `roles.py:158,345`; `semut.py:370` |
| Commit terakhir terkait | `4b7a144` (commit terakhir yang menyentuh grup berkas Koloni) |
| Gate membership aktif | `scripts/run_adr_static_tests.py`; `test_api_membership_gate_static.py`, `test_role_revoke_gate_static.py`, `test_tenant_helper_static.py`, `test_hr_schema.py` — role/group hanya setelah `decide_membership` + status aktif, tanpa fallback mirror partner. |
| Status | teruji sebagian |
| Smoke test | 2026-11-27 (read-only, akun admin; lihat [MENU-SMOKE](../MENU-SMOKE-2026-11-27.md)) — lima route `colonies`, `koloni/kanban`, `koloni/members`, `koloni/network`, `koloni/roles` OK; aksi undang/ubah/hapus anggota belum diuji. |

## 7. Gap, risiko & keputusan owner

- Gap: matriks merangkum "8 API kelola koloni & anggota"; implementasi juga memanggil method keputusan antrean (`decideRoleTask`, `decideColonyJoinRequest`) dan `fetchKoloniRoles` dari layar yang sama. Semua route tercatat di inventaris, tanpa route hilang.
- Risiko: aksi anggota bersifat destruktif (hapus anggota) dan tidak bisa dibatalkan dari UI; `_membershipIdOf` memakai akses dinamis dengan fallback `0` bila model lama belum membawa `membershipId`, sehingga aksi bisa gagal dengan pesan "ID keanggotaan tidak tersedia" (`koloni_admin_screen.dart:537-545,669-672`).
- Risiko yang sudah ditutup: mirror `res.partner`/`hr.employee` dahulu bisa mengangkat role sebelum persetujuan. Sekarang mirror hanya turunan dari membership aktif; role istimewa memakai `action_approve`/`action_reject`/`action_block` dan grup hanya dipromosikan setelah status aktif. Partner tanpa membership aktif tidak lagi tampil sebagai anggota.
- Perlu keputusan owner: apakah Ratu boleh tetap mengakses layar ini langsung (saat ini launcher hanya `admin`, walaupun backend mengizinkan Ratu), dan apakah antrean role/join sebaiknya dipisah dari menu Koloni.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `admin` → tiga tab tampil tanpa error.
- [ ] Empty state tampil bila daftar koloni/antrean/detail anggota kosong.
- [ ] Aksi utama berhasil (undang anggota, ubah role, keluarkan anggota, setujui/tolak antrean, buat koloni).
- [ ] Origin/role jahat ditolak (`403`), termasuk Ratu yang mencoba menetapkan role Admin secara langsung dan non-admin yang memanggil endpoint kelola.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../DASHBOARD-RATU.md`](../DASHBOARD-RATU.md)
- [`../Perencanaan-Namlah.md`](../Perencanaan-Namlah.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/README.md`
