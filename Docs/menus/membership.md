# `Membership` — Arsitektur & Review

> Status: Alias menu lain + aktivasi membership (backend ADR-002)
> Review terakhir: 2026-11-30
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
| Label launcher | `Membership` |
| Kategori | `Koloni` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | `Akun Saya` → `AkunScreen` |
| File UI utama | `apps/namlah_app/lib/screens/akun_screen.dart` (layar tujuan) |
| Layar turunan | `edit_profil_screen.dart`, `ganti_password_screen.dart`, `notifikasi_screen.dart`, `pilih_role_screen.dart`, `screens/koloni_switcher_sheet.dart`, `mega_screen.dart` (bersyarat koloni Mega) |

## 2. Perilaku semestinya

- **Happy path:** Pengguna mengetuk launcher `Membership` → `BerandaScreen._open()` menjatuhkan kasus ke `AkunScreen()` → layar menampilkan kartu profil, Semut-ID, kode koloni, role aktif, status verifikasi sesi, dan submenu akun. "Role aktif" di sini adalah `roleCode` dari `/api/auth/identity`, bukan bukti membership aktif: untuk anggota/koloni baru, role dan QR hanya diakui setelah gate fee/course/approval (ADR-002 D3/D7). Submenu `Kurasi Mega` hanya tampil bila `identity?.koloniCode == 'mega_lokalkaryabakti'` (`akun_screen.dart:274-283`). Tidak ada daftar anggota khusus bernama "Membership"; yang tampil adalah identitas keanggotaan akun yang sedang login.
- **Empty state:** Bila identitas belum termuat, nama jatuh ke `Semut`/`Semut Koloni`, Semut-ID jatuh ke teks "Kartu Anggota Koperasi Namlah", dan tag koloni/role tidak tampil. Bila Odoo tidak terjangkau, status verifikasi ditandai "Sesi tidak terverifikasi" dengan opsi periksa ulang.
- **Error state:** `checkSession()` mengembalikan `authenticated: false` → identitas diubah menjadi `SessionIdentity.unauthenticated()`. Kegagalan `/api/auth/identity` ditelan dengan aman: cookie tetap dianggap valid, tetapi `verified = false` dan pengguna dapat mengetuk status untuk mencoba lagi (`api_client_base.dart:125-167`).
- **Batas kewenangan:** Alias tidak menambah izin. Aksi lanjutan di dalam `AkunScreen` tetap memakai aturan masing-masing: ubah role aktif dan ajukan role, ganti koloni, validasi ratu, jejaring, buat koloni, serta Kurasi Mega (hanya Ratu/admin di backend). Submenu **Buat Koloni Baru** kini berlabel "Menunggu validasi admin; Ratu aktif setelah persetujuan" (`akun_screen.dart:511-514`); pendaftaran tidak menjadikan founder Ratu otomatis. Launcher `Membership` sendiri terlihat oleh semua role.

## 3. Arsitektur (alur data)

```text
UI launcher (BerandaScreen._open('Membership'))
  → Navigator.push(const AkunScreen())            (beranda_screen.dart:641-643)
  → ApiClient.checkSession()
  → GET /api/auth/session · GET /api/auth/identity
  → NamlahAuthApi.session_info / identity (auth.py:189,206)
  → res.users + res.partner + x_namlah.membership
  → tidak ada layanan eksternal

UI submenu "Ganti Koloni" di layar tujuan
  → ApiClient.fetchColonies(query, offset, limit)
  → GET /api/colonies?limit=50&offset=0&q=...
  → colonies.colonies (colonies.py:747)
  → res.partner dengan x_namlah_is_koloni
  → tidak ada

UI submenu "Kurasi Mega" (hanya koloni Mega) di layar tujuan
  → ApiClient.fetchMegaCandidates / ApiClient.toggleMegaPick
  → GET/POST /api/koloni/mega-picks
  → colonies.mega_picks / mega_picks_toggle (colonies.py:1118,1151)
  → x_namlah.product.submission + x_namlah.mega.catalog.pick
  → tidak ada
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `beranda_screen.dart:411-416,641-643`; `akun_screen.dart:100-283` | Launcher hanya memilih layar; kartu identitas dan submenu ada di `AkunScreen` |
| Klien | `api_client_base.dart:125-167`; `fase1_parity.dart:298-318`; `fase2_validasi_kurasi.dart:425-452` | Sesi, daftar koloni, kurasi Mega bersyarat |
| Route | `GET /api/auth/session`; `GET /api/auth/identity`; `GET /api/colonies`; `GET/POST /api/koloni/mega-picks` | `peran/scope` deklaratif bervariasi; guard aktif di handler |
| Controller | `auth.py:189,206`; `colonies.py:747,1118,1151` | `namlah_route` deny-by-default + `is_ratu_or_admin` untuk Kurasi Mega |
| Model | `res.users`, `res.partner`, `x_namlah.membership`, `x_namlah.product.submission`, `x_namlah.mega.catalog.pick` | ACL/company scope rinci: `perlu verifikasi` |
| Eksternal | tidak ada | Semua data identitas berasal dari sesi Odoo |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/auth/session` | cookie sesi | `authenticated` | selalu `200`; `false` bila sesi tidak valid |
| `GET /api/auth/identity` | cookie sesi | `semutId`, `koloniCode`, `roleCode`, `partnerId`, `uid`, `name`, `login` | `ok: false` → `verified = false` di klien |
| `GET /api/colonies` | `q`, `limit`, `offset` | `colonies[]`, `total`, `hasMore` | `401` sesi; `ok: false` ditampilkan sebagai error sheet |
| `GET /api/koloni/mega-picks` | sesi Ratu/admin | `candidates[]` | `403` bukan Ratu/admin |
| `POST /api/koloni/mega-picks` | `submissionId`, `active` | `ok: true` | `400` submission tidak valid; `403` bukan Ratu/admin |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: sesi Odoo aktif dengan partner dan membership; koloni aktif bila ingin memakai submenu Ganti Koloni; submission published non-Mega bila ingin menguji Kurasi Mega.
- Parameter `ir.config_parameter`: tidak ada yang khusus untuk alias; flag keamanan mutasi umum tetap berlaku (`_decorators.py:91-95`).
- Layanan eksternal: tidak ada. Kartu "Semut terdaftar" adalah representasi `SessionIdentity` di klien, bukan endpoint terpisah.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| Alias | `beranda_screen.dart:411-416` (launcher), `beranda_screen.dart:641-643` (case `Membership`/`Akun Saya` → `AkunScreen`) |
| UI tujuan | `akun_screen.dart:100-283` (kartu identitas, submenu, syarat Kurasi Mega `:274-283`) |
| Klien | `api_client_base.dart:125-167`; `fase1_parity.dart:298-318`; `fase2_validasi_kurasi.dart:425-452` |
| Route backend | `auth.py:189,206`; `colonies.py:747,1118,1151` |
| Commit terakhir terkait | `4b7a144` (grup berkas Akun/Koloni); `fd62b6e` (baseline ADR-002) |
| Aktivasi ADR-002 | `namlah_membership/models/x_namlah_membership.py` — `request_semut`, `request_koloni`, gate fee/course/approval, cron reminder/renewal, ACL koloni |
| Uji statis | `python3 scripts/run_adr_static_tests.py` → lulus (jalankan ulang untuk jumlah terkini; mencakup `namlah_membership/tests/test_membership_activation.py`) |
| Smoke test | belum ada (live Odoo/DB menunggu owner, ADR-002 Y12) |

## 7. Gap, risiko & keputusan owner

- Gap: label `Membership` masih menyiratkan daftar anggota, tetapi launcher membuka halaman profil akun sendiri; tidak ada endpoint `/api/membership` yang dipakai launcher. ADR-002 menambah menu backend **Aktivasi Membership**, sehingga "membership" kini bukan sekadar alias.
- Risiko: bila sesi Odoo tidak terjangkau, `verified = false` walaupun cookie masih valid; pengguna bisa salah mengira akun tidak terdaftar. Submenu Kurasi Mega juga bergantung pada `identity.koloniCode` yang berasal dari `/api/auth/identity`.
- Perlu keputusan owner: apakah launcher `Membership` perlu diarahkan ke daftar anggota koloni (`/api/koloni/members`, Ratu/admin) atau tetap menjadi alias ke `Akun Saya`. Aktivasi/approval backend sudah mengikuti ADR-002; smoke test live masih menunggu staging + kredensial.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua role` melalui launcher `Membership` → `AkunScreen` tampil tanpa error.
- [ ] Empty state identitas tampil bila field Semut-ID/koloni/role belum tersedia.
- [ ] Aksi utama berhasil (periksa ulang sesi, buka submenu Ganti Koloni).
- [ ] Origin/role jahat ditolak (`403`), khususnya submenu Kurasi Mega untuk non-Ratu/admin.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`kurasi-mega.md`](kurasi-mega.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../DASHBOARD-RATU.md`](../DASHBOARD-RATU.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/README.md`

## 10. Catatan aktivasi membership (ADR-002)

Menu backend `Aktivasi Membership` (modul `namlah_membership`) melengkapi alias
`Akun Saya`: `x_status='active'` kini hanya ditulis lewat `action_activate()`
bila gate fee (satu ledger + analytic koloni), course (`member_status='completed'`),
dan approval terpenuhi. Pendaftaran koloni baru memakai template
`AKT-KOLONI-BARU-01` (`x_membership_required=True`, `x_creates_department=True`,
`x_approval_mode=admin`) dan menunggu approval admin Namlah sebelum department,
role `ratu`, dan QR role aktif. `hr.employee.x_membership_id` ikut disinkronkan
saat approve dan diputus saat revoke/expired, sehingga ACL gudang dan QR role
mengikuti membership aktif. Status `due`/`expired` dihitung cron harian; pengingat
bulanan dikirim via WA/Telegram bila terpasang. Rincian gate:
[`../GATE-MATRIX.md#7-catatan-membership-activation-adr-002`](../GATE-MATRIX.md).
