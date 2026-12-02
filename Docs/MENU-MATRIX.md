# Matriks Menu Sarang Semut — Arsitektur & Review

> Review awal: 2026-11-27. Sumber daftar menu: `apps/namlah_app/lib/screens/beranda_screen.dart`
> → `_allActions()`, ditambah `Beranda`, `Kurasi Mega`, dan submenu `Akun Saya`.
> Template per menu: [`menus/_TEMPLATE.md`](menus/_TEMPLATE.md).
> **Penyesuaian 2026-11-30:** label menu nomor 29 berubah menjadi **Scent Live Console**
> (konsol satu UI untuk target LOKAL dan ALKAFF). `x_menu_code` tetap
> `alkaff-live-console` agar guard template/metadata klien lama tidak putus. Kontrak
> sumber kebenaran: [`menus/scent-live-console-api.md`](menus/scent-live-console-api.md).
> Hasil smoke test: [`MENU-SMOKE-2026-11-27.md`](MENU-SMOKE-2026-11-27.md) (read-only) dan
> [`MENU-WRITE-2026-11-27.md`](MENU-WRITE-2026-11-27.md) (alur write per role).

## Cara baca status

Label memakai definisi persis di [`menus/_TEMPLATE.md`](menus/_TEMPLATE.md). Ringkasnya:
**API lengkap, belum diuji live** = audit statis menemukan UI + method klien + route backend;
**Bergantung data/role** = kode ada tetapi hasilnya ditentukan seed/koloni/role;
**Alias menu lain**, **Statis/simulasi**, dan **Gap teridentifikasi** bersifat self-explanatory.
**teruji sebagian** = ada bukti smoke test read-only pada 2026-11-27; sebagian alur write per akun uji juga lolos, tetapi tidak seluruh endpoint/role produksi diuji. Bukan klaim alur lengkap lolos.

Audit statis 2026-11-27: 53 file di `lib/screens`, 51 di antaranya memanggil `ApiClient`;
187 method klien memiliki route. Dua layar tanpa panggilan API adalah
`komunitas_screen.dart` (shell native Discuss) dan `trip_route_screen.dart` (render dari argumen).

> **Angka route — baca ini sebelum memakai angka lama.** Sumber kebenaran deploy adalah
> checkout utama (root) di branch `manggar`. Inventory root aktual (30 Nov 2026)
> mencatat **281 route `/api/...` dari 102 file** dengan
> `python3 scripts/check_deny_by_default.py --enforce --check-inventory --enforce-adr002`
> → **0 violation**. Angka **282/275 route** berasal dari salinan mirror lama
> `namlah-work/` (**riwayat; sudah dihapus 28 Nov 2026**, commit `24f3c7a`;
> sumber sekarang root `namlah-odoo-addons/`, `apps/`, `packages/`, `Docs/`,
> `scripts/`, `deploy/`) — bukan angka root, tidak boleh dipakai sebagai angka deploy.
> Angka **263 route/98 file** (bukti `akademi/IMPLEMENTASI.md` §4) dan
> **252 route/95 file** adalah baseline historis sebelum port Aktivitas/Template,
> endpoint akses, dan perubahan gate ADR-002 selesai di root.
>
> Pemeriksaan konsistensi doc: `python3 scripts/check_menu_docs.py --enforce` →
> hasil terakhir: 32 doc, 47 masalah, semuanya di luar doc `menus/membership.md`
> (terkonsentrasi pada doc Scent/ALKaff yang masih ditangani owner lain).
> Jalankan ulang setelah doc tersebut diperbaiki.

> Hasil smoke ulang 2026-11-27: **46 endpoint read-only → 46 OK, 0 AKSES, 0 DATA, 0 GAGAL**.
> Cakupan hanya akun `admin (role administrator)`; endpoint write/mutasi dan role selain admin belum diuji.
> Label `teruji sebagian` dipakai karena bukti yang ada hanya read-only (46/46 OK, admin saja); bukan klaim alur lengkap lolos.
> Permintaan login dari origin jahat `https://jahat.example` ditolak `403`.
> Rincian: [`MENU-SMOKE-2026-11-27.md`](MENU-SMOKE-2026-11-27.md).
>
> Uji lanjutan 2026-11-27: **16/16 langkah write OK** dengan 4 akun uji di DB `nml`
> (`uji_ratu`, `uji_kasir`, `uji_surveyor`, `uji_driver`): submit produk, buat/ubah kontak
> pembeli, profil & GPS driver, dan gate negatif Kurasi Mega (Ratu non-MEGA → 403).
> Cakupan masih terbatas pada akun uji; role/endpoint lain belum diuji.
> Rincian: [`MENU-WRITE-2026-11-27.md`](MENU-WRITE-2026-11-27.md).

## Matriks menu

| # | Menu | Kategori | Role | Dokumen | Status | Catatan singkat |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Beranda | (home) | semua | [`beranda.md`](menus/beranda.md) | Bergantung data/role | KPI, lonceng notifikasi, KPI detail; angka perlu diverifikasi live |
| 2 | Katalog Koloni | Niaga | semua | [`katalog-koloni.md`](menus/katalog-koloni.md) | Bergantung data/role | `fetchCatalogPage`, `fetchCategoryTree`; butuh seed produk |
| 3 | Katalog Jastip | Niaga | semua | [`katalog-jastip.md`](menus/katalog-jastip.md) | Bergantung data/role | Config toko eksternal + `jastip_compare_screen.dart` |
| 4 | Komunitas | Komunitas | membership aktif; pusat `namlah_institute` lintas koloni | [`komunitas.md`](menus/komunitas.md) | teruji sebagian | Gate membership aktif + scope koloni/aliansi; akses pusat lintas koloni (ADR-005, 2026-12-02). Smoke runtime belum. |
| 5 | Aktivitas | Koloni | semua (buat/ubah: `ratu`, `admin`) | [`aktivitas.md`](menus/aktivitas.md) | teruji sebagian | Penugasan Ratu/admin tanpa filter `roleCode`/`plan_code`; tab katalog template pusat; review real-time (Kanban 3 status/KPI/audit/notifikasi); 8 API task/kanban/e-learning; smoke 2026-11-27 read-only pada `activity/koloni` & `tasks/stages` |
| 6 | Peta Koloni | Koloni | semua | [`peta-koloni.md`](menus/peta-koloni.md) | Bergantung data/role | `fetchPins`; bergantung data pin |
| 7 | Validasi Produk | Kurasi | ratu, admin | [`validasi-produk.md`](menus/validasi-produk.md) | Bergantung data/role | Antrean submission via `RatuScreen` |
| 8 | Misi Namlah | Koloni | sesuai `x_namlah_role_code` | [`misi-namlah.md`](menus/misi-namlah.md) | teruji sebagian | `MisiScreen` terpisah & aktif di root (alias dihapus); `/api/missions*`, katalog `/api/activity/templates*`, dan audit `membership.*` aktif; `planCode` hanya metadata |
| 9 | Kurasi Katalog | Kurasi | ratu, admin | [`kurasi-katalog.md`](menus/kurasi-katalog.md) | Bergantung data/role | `moveProducts` lintas katalog |
| 10 | Kasir | Niaga | kasir, agen | [`kasir.md`](menus/kasir.md) | teruji sebagian | Route kontak & detail order ditambahkan 2026-11-27; smoke parsial 2026-11-27 (read-only `cashier/orders`, `cashier/contacts` OK), write kontak belum diuji |
| 11 | Paket | Niaga | kurir & driver | [`paket.md`](menus/paket.md) | Bergantung data/role | `acceptJob`, `completeJob` |
| 12 | Survey | Komunitas | surveyor | [`survey.md`](menus/survey.md) | teruji sebagian | `submitProductSurvey`, `submitJastip`, scan barcode; smoke parsial 2026-11-27 (read-only terkait OK, `POST products/submissions` belum diuji) |
| 13 | Toko | Niaga | ratu, admin | [`toko.md`](menus/toko.md) | Bergantung data/role | `fetchStore`, `updateStore`, `updateStoreLocation` |
| 14 | Transportasi | Niaga | driver angkutan | [`transportasi.md`](menus/transportasi.md) | Statis/simulasi | Rute dihitung lokal dari data Wikimedia (ODbL-1.0) |
| 15 | Ojek | Niaga | semua | [`ojek.md`](menus/ojek.md) | Bergantung data/role | GPS browser + `fetchOnlineTransport` |
| 16 | Peta Trip | Niaga | semua | [`peta-trip.md`](menus/peta-trip.md) | teruji sebagian | `TaskMapScreen`; sebelumnya tidak disebut doc mana pun; smoke parsial 2026-11-27 (read-only terkait OK, `transport/map` & aksi trip belum diuji) |
| 17 | E-Wallet | Niaga | semua | [`e-wallet.md`](menus/e-wallet.md) | Bergantung data/role | `fetchWallet`, top-up, approve/reject |
| 18 | Barang Bekas | Niaga | semua | [`barang-bekas.md`](menus/barang-bekas.md) | Bergantung data/role | `submitUsedGoods` + katalog |
| 19 | Tiket Kereta | Niaga | semua | [`tiket-kereta.md`](menus/tiket-kereta.md) | Statis/simulasi | Estimasi GAPEKA 2025; bukan pemesanan tiket |
| 20 | Log WhatsApp | Kurasi | ratu, admin | [`log-whatsapp.md`](menus/log-whatsapp.md) | teruji sebagian | 5 API aktif: `GET /api/whatsapp/logs`, `POST /api/whatsapp/logs/<id>/retry`, `PATCH /api/whatsapp/logs/<id>`, `DELETE /api/whatsapp/logs/<id>`, `POST /api/whatsapp/send`; angka 6 historis doc 16 Nov (❌ basi); smoke 2026-11-27 read-only pada `whatsapp/logs` OK |
| 21 | Authenticator | Kurasi | ratu, admin | [`authenticator.md`](menus/authenticator.md) | teruji sebagian | 6 API TOTP; smoke 2026-11-27 read-only pada endpoint status OK, alur TOTP write belum diuji; login belum memakai 2FA |
| 22 | Jejaring Koloni | Koloni | ratu, admin | [`jejaring-koloni.md`](menus/jejaring-koloni.md) | Bergantung data/role | `proposeLink`, `reviewKoloniLink` |
| 23 | Koloni | Koloni | admin | [`koloni.md`](menus/koloni.md) | teruji sebagian | 8 API kelola koloni & anggota; smoke 2026-11-27 read-only pada 5 route koloni OK |
| 24 | QR Namlah | Koloni | admin, `instituteOnly` | [`qr-namlah.md`](menus/qr-namlah.md) | teruji sebagian | `QrManagerScreen` + `qr_form_screen.dart`; smoke 2026-11-27 read-only pada `qr`, `qr/categories`, `identity/card` OK |
| 25 | Tracing Namlah | Koloni | admin, `instituteOnly` | [`tracing-namlah.md`](menus/tracing-namlah.md) | teruji sebagian | `trace_screen`, `trace_batch`, `trace_sheets`; smoke 2026-11-27 read-only pada 4 route trace OK |
| 26 | Membership | Koloni | semua | [`membership.md`](menus/membership.md) | Alias menu lain + aktivasi membership (backend ADR-002) | Membuka `AkunScreen`; aktivasi/approval anggota & koloni ada di modul `namlah_membership`, bukan di launcher |
| 27 | Pustaka | Komunitas | semua | [`pustaka.md`](menus/pustaka.md) | Bergantung data/role | 12 API; buku perlu entitlement/akses |
| 28 | CCTV Kios | Koloni | ratu, admin | [`cctv-kios.md`](menus/cctv-kios.md) | Bergantung data/role | 10 API IoT; snapshot via `/api/iot/*` |
| 29 | Scent Live Console | Kurasi | semua | [`alkaff-live-console.md`](menus/alkaff-live-console.md) | Statis/simulasi | Satu UI, pilih target **LOKAL** (`scent.lokal.or.id`) atau **ALKAFF** (`alkaff.lokal.or.id`); lewat gateway same-origin `/scent/console/v1/` di `namlah.lokal.or.id`; engine 3D bersama, `capabilities`, batch/preset, `supported:false` untuk fitur LOKAL-only; tanpa API TikTok/auto-DM |
| 30 | Akun Saya | Akun | semua | [`akun-saya.md`](menus/akun-saya.md) | teruji sebagian | ~13 submenu termasuk `Kurasi Mega` bersyarat; smoke 2026-11-27 read-only pada `auth/session`, `auth/identity`, `roles` OK |
| 31 | Kurasi Mega | (submenu Akun) | semua, koloni `mega_lokalkaryabakti` | [`kurasi-mega.md`](menus/kurasi-mega.md) | Bergantung data/role | `fetchMegaCandidates`, `toggleMegaPick` |

## Layar turunan yang tercakup

`cart_screen`, `checkout_screen`, `login_screen`, `onboarding_screen`, `complete_profile_screen`,
`auth_gate`, `home_shell`, `edit_profil_screen`, `ganti_password_screen`, `notifikasi_screen`,
`beranda_notifications_dialog`, `koloni_switcher_sheet`, `create_koloni_screen`,
`status_permintaan_screen`, `kasir_contacts_screen`, `kasir_customer_history_screen`,
`kasir_location_picker_screen`, `kasir_struk_screen`, `jastip_compare_screen`,
`discuss_channel_list_screen`, `discuss_channel_screen`, `article_screen`, `post_thread_screen`,
`komunitas_legacy_screen`, `komunitas_native_screen`, `book_trip_screen`, `call_screen`,
`trip_history_screen`, `trip_receipt_screen`, `trip_route_screen`, `qr_form_screen`,
`trace_batch.dart`, `trace_sheets.dart`, `barcode_scan_screen` — semuanya dibahas di dalam
dokumen menu induknya masing-masing.

## Gap lintas menu yang sedang ditangani

1. **`Kasir` — sudah diperbaiki 2026-11-27.** Route `GET/POST /api/cashier/contacts`,
   `PUT /api/cashier/contacts/<int:contact_id>`, dan `GET /api/cashier/orders/<int:order_id>`
   tersedia di `namlah_api/controllers/cashier.py` (`:321,363,406,450`) serta masuk inventaris
   (inventaris root saat ini: 281 route/102 file); guard deny-by-default lolos dengan 0 violation. Bukti detail ada di
   [`menus/kasir.md`](menus/kasir.md). Smoke read-only 2026-11-27 (`cashier/orders`,
   `cashier/contacts` OK) dan uji write dengan akun `uji_kasir` (POST + PUT kontak OK);
   cakupan masih terbatas sehingga status tetap `teruji sebagian`.
2. **`Komunitas` — RESOLVED 2026-11-27.** Keputusan owner: native Discuss kanonik di
   semua platform. Flag `KOMUNITAS_EMBED`, pemuat cookie, dan cabang embed dihapus dari
   `komunitas_screen.dart`; shell hanya `heroBanner()` + `KomunitasNativeScreen`.
   Lihat [`menus/komunitas.md`](menus/komunitas.md).
3. **`Kurasi Mega` — RESOLVED 2026-11-27.** Gate backend di
   `colonies.py:1123-1126,1158-1161`: `is_admin(actor)` diizinkan lintas koloni;
   selain itu wajib `actor.get('koloniCode') == MEGA_CODE` dan `is_ratu_or_admin(actor)`;
   sisanya `403`. Lihat [`menus/kurasi-mega.md`](menus/kurasi-mega.md).
4. **`QR Namlah` — RESOLVED 2026-11-27.** Enam decorator `peran=['public']` di
   `qr_admin.py:268,348,361,370,395,426` sudah diubah menjadi `peran=['member'],
   scope=['koloni']` (tanpa `justification`); handler tetap `get_actor()` + `is_admin`.
   Route `/api/identity/scan/<string:code>` tidak diubah. Lihat
   [`menus/qr-namlah.md`](menus/qr-namlah.md).
5. `Log WhatsApp`: **5 API aktif** (`fase1_parity.dart:413-513`, `admin.py:164-326`) —
   `GET /api/whatsapp/logs`, `POST /api/whatsapp/logs/<id>/retry`, `PATCH /api/whatsapp/logs/<id>`,
   `DELETE /api/whatsapp/logs/<id>`, `POST /api/whatsapp/send`. Angka 6 adalah catatan historis
   doc 16 Nov, bukan jumlah route aktif. Lihat [`menus/log-whatsapp.md`](menus/log-whatsapp.md).
6. `Authenticator`: enam API TOTP tersedia, tetapi alur login masih password/PIN dan
   **belum memakai 2FA** (`login_screen.dart:85-88`). Wajibkan TOTP atau dokumentasikan
   sebagai mode opsional. Lihat [`menus/authenticator.md`](menus/authenticator.md).
7. Dokumen `FULL-FEATURE-PLAN-2026-11-16.md` dan `WEBAPP-AUDIT-20261116.md` sudah menyatakan
   beberapa fitur ❌ padahal kode saat ini memiliki API-nya — sudah diberi addendum status
   terbaru tanpa mengubah narasi historis.
8. `Peta Trip` dan menu yang kini bernama `Scent Live Console` sebelumnya tidak memiliki
   dokumentasi sama sekali; kini keduanya punya doc per menu. Menu ini memakai engine Three.js
   yang sama dengan Lokal Scent (satu build, brand dari `?brand=alkaff`/hostname), bukan iframe.
   Sejak 2026-11-30 labelnya **Scent Live Console** dengan pemilih target LOKAL/ALKAFF;
   nama lama `Alkaff Live Console` dipertahankan sebagai alias pada doc/file dan `x_menu_code`.
   Flutter tidak memanggil kedua host publik secara langsung: semua lewat gateway
   `/scent/console/v1/` pada host `namlah.lokal.or.id`. Langkah verifikasi gateway dan
   kedua target **akan dijalankan**; belum ada angka uji baru di matriks ini.
9. **`GET /api/identity/card` — RESOLVED 2026-11-27.** `GET /api/identity/card` sempat 500
   karena field `mobile` tidak ada di Odoo 20 — sudah diperbaiki 2026-11-27 dan diverifikasi
   smoke 200 (guard `_fields` di `identity_shared.py`, `misc.py`, `jastip_config.py`).
   Lihat [`menus/qr-namlah.md`](menus/qr-namlah.md) dan [`QR-NAMLAH.md`](QR-NAMLAH.md).

Rujuk bukti uji live di [`MENU-SMOKE-2026-11-27.md`](MENU-SMOKE-2026-11-27.md) dan
[`MENU-WRITE-2026-11-27.md`](MENU-WRITE-2026-11-27.md).

## Referensi & dokumen pendukung

- [`MENU-SMOKE-2026-11-27.md`](MENU-SMOKE-2026-11-27.md) — bukti smoke read-only 46/46 (admin saja).
- [`MENU-WRITE-2026-11-27.md`](MENU-WRITE-2026-11-27.md) — bukti smoke write 16/16 (4 akun uji per role).
- [`menus/scent-live-console-api.md`](menus/scent-live-console-api.md) — kontrak API konsol
  universal (sumber kebenaran label, target, gateway, capabilities, dan bus).
- [`TRANSPORTASI-TIKET-OODO-DESIGN.md`](TRANSPORTASI-TIKET-OODO-DESIGN.md) — desain pemindahan Transportasi & Tiket Kereta ke Odoo; Fase 1 read + seed, booking ditunda.
- [`QRIS-COST-RESEARCH-2026-11-27.md`](QRIS-COST-RESEARCH-2026-11-27.md) — riset biaya & jalur integrasi QRIS; keputusan Fase 1/Fase 2 tercatat di [`menus/kasir.md`](menus/kasir.md).
- [`ADR-006-beranda-adaptif-per-peran.md`](ADR-006-beranda-adaptif-per-peran.md) — perencanaan beranda adaptif per peran (tema/layout/menu per `roleCode` aktif; Admin/Ratu tetap baseline). **Proposed, belum diimplementasikan.**
- [`LAYAR-INDEX.md`](LAYAR-INDEX.md) — indeks layar (dibuat terpisah).

## Alur kerja template/SOP (sumber kebenaran: checkout utama)

Seluruh kontrol di bawah **aktif di root** (`namlah-odoo-addons/`, `apps/`, `packages/`),
bukan hanya di salinan mirror lama `namlah-work/` (**riwayat; sudah dihapus
28 Nov 2026**, commit `24f3c7a`). Mirror lama itu hanya artefak porting, bukan
sumber kebenaran deploy. Kontrak lengkap ada di
[`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md) dan [`GATE-MATRIX.md`](GATE-MATRIX.md).

- Katalog pusat Sarang Semut `x_namlah.work.template` berisi **39 template aktif**
  (4 template awal + 31 template menu + 4 template alur keanggotaan). Setiap doc
  di [`menus/`](menus/) punya satu template dengan `menuCode` yang sama; koperasi
  hanya membaca dan memilih.
- **Level 1 — semua mutasi API** wajib memiliki template/SOP aktif untuk menu
  pengirim route. Guard `menu_template_guard` di
  `namlah_api/controllers/_decorators.py` + `helpers.py` menolak `POST`, `PUT`,
  `PATCH`, dan `DELETE` dengan `403 TEMPLATE_MISSING` bila template belum ada.
  Route `/api/auth*` dan `/api/odoo*` dikecualikan agar login/health tetap berfungsi.
- **Level 2 — pelaksanaan lapangan** (`/api/driver*`, `/api/cashier*`,
  `/api/survey*`, `/api/transport*`, `/api/iot*`, `/api/products/submissions`)
  tambahan mewajibkan actor memiliki tugas aktif hasil template bila
  `x_require_active_task=true`; Ratu/admin dibebaskan dari pemeriksaan tugas,
  tetapi setiap bypass akses wajib mencatat alasan di event.
- **Gate proof:** stage `fold=True` ditolak dengan `409 PROOF_REQUIRED` selama
  proof `required`/`pending`; hanya Service API `namlah_project` yang boleh
  menutup stage, dengan alasan tertulis bila `force=True`.
- **Akses record:** setiap baca/tulis record di luar koloni actor wajib berasal
  dari tugas aktif atau grant `x_namlah.data_access` yang masih berlaku. Tombol
  **Batalkan** (member, hanya `requested` milik sendiri, event
  `data_access.cancelled`) dan **Cabut** (Ratu/admin, `granted`, event
  `data_access.revoked`) memakai endpoint `revoke` yang sama dengan alasan wajib;
  payload list/check mengirim `requestedBy`, `grantedBy`, `partnerId`, dan
  `roleCode`. Kontrak `/api/activity/access*` (list/request/grant/reject/revoke/
  check) ada di [`SOP-GERAK-DATA.md`](SOP-GERAK-DATA.md) dan ringkasan gatenya di
  [`GATE-MATRIX.md`](GATE-MATRIX.md).
- Template menentukan hasil: `kind=aktivitas` mencetak satu `Aktivitas`;
  `kind=misi` mencetak satu misi per `roleCode`. Ratu/admin memilih template dan
  penerima (kurir/kasir/anggota) dari tab **Template program kerja** di menu
  `Aktivitas`; penulisan `project.task` tetap lewat Service API
  `namlah_project.namlah_create_mission` (ADR-001).
- Metadata template (`sopVersion`, `menuCode`, `kind`, `roleCodes`, `actionCode`,
  `targetRoleCode`, `dataFlow`) dikirim lewat `GET /api/activity/templates` dan
  ditampilkan di klien bersama SOP, `requireActiveTask`, dan status bukti.
- **Alur keanggotaan lewat template:** `AKT-SEMUT-BARU-01` dan
  `AKT-KOLONI-BARU-01` menentukan gate membership (fee/course/approval) untuk
  anggota dan koloni; `MIS-SEMUT-BARU-01` menjalankan undangan Semut ID,
  sedangkan `MIS-KASIR-ID-01` dan `MIS-AGEN-ID-01` memberi/memblokir peran ID
  lewat keputusan membership (bukan penulisan role langsung). Tombol
  **Jalankan SOP** di Aktivitas dan tombol **Aksi SOP misi** di Misi memanggil
  `POST /api/activity/templates/<id>/membership`; `AKT-KOLONI-BARU-01`
  dipakai `POST /api/koloni/create`. Setiap aksi membuat/menautkan misi, lalu
  menutupnya lewat Service API `namlah_project`.
- Jejak perubahan ditulis ke `x_namlah.event` dengan
  `x_type='membership.*'` untuk keanggotaan dan `x_type='data_access.*'` untuk
  grant, penolakan, pencabutan Ratu/admin, serta pembatalan member, dengan
  `x_asal='template:<kode>'` bila berasal dari SOP;
  bisa dibaca lewat `GET /api/activity/templates/<id>/audit`. Peran `agen` kini
  tersedia di selection membership, daftar peran, dan pilihan Ratu.
- Bukti yang tercatat: smoke route Aktivitas/Misi dan aksi template
  `200/ok=true` (39 template terbaca; negatif `400`/`404`), guard selftest 6/6
  (termasuk pemetaan `/api/missions` → `misi-namlah`), dan
  `check_deny_by_default.py --enforce --check-inventory --enforce-adr002` **lolos
  0 violation pada inventory root 281 route/102 file** (263/282 adalah angka
  historis).
