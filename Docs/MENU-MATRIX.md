# Matriks Menu Sarang Semut — Arsitektur & Review

> Review awal: 2026-11-27. Sumber daftar menu: `apps/namlah_app/lib/screens/beranda_screen.dart`
> → `_allActions()`, ditambah `Beranda`, `Kurasi Mega`, dan submenu `Akun Saya`.
> Template per menu: [`menus/_TEMPLATE.md`](menus/_TEMPLATE.md).
> Hasil smoke test: [`MENU-SMOKE-2026-11-27.md`](MENU-SMOKE-2026-11-27.md).

## Cara baca status

Label memakai definisi persis di [`menus/_TEMPLATE.md`](menus/_TEMPLATE.md). Ringkasnya:
**API lengkap, belum diuji live** = audit statis menemukan UI + method klien + route backend;
**Bergantung data/role** = kode ada tetapi hasilnya ditentukan seed/koloni/role;
**Alias menu lain**, **Statis/simulasi**, dan **Gap teridentifikasi** bersifat self-explanatory.

Audit statis 2026-11-27: 53 file di `lib/screens`, 51 di antaranya memanggil `ApiClient`;
187 method klien memiliki route. Dua layar tanpa panggilan API adalah
`komunitas_screen.dart` (shell embed) dan `trip_route_screen.dart` (render dari argumen).
Inventaris terkini `scripts/api_route_inventory.json`: **252 route `/api/...` dari 95 file**;
guard `python3 scripts/check_deny_by_default.py --enforce --check-inventory` → **0 violation**.
Pemeriksaan konsistensi doc: `python3 scripts/check_menu_docs.py --enforce` → 31 doc, 0 masalah.

> Hasil smoke ulang 2026-11-27: **46 endpoint read-only → 46 OK, 0 AKSES, 0 DATA, 0 GAGAL**.
> Cakupan hanya akun `admin (role administrator)`; endpoint write/mutasi belum diuji.
> Permintaan login dari origin jahat `https://jahat.example` ditolak `403`.
> Rincian: [`MENU-SMOKE-2026-11-27.md`](MENU-SMOKE-2026-11-27.md).

## Matriks menu

| # | Menu | Kategori | Role | Dokumen | Status | Catatan singkat |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Beranda | (home) | semua | [`beranda.md`](menus/beranda.md) | Bergantung data/role | KPI, lonceng notifikasi, KPI detail; angka perlu diverifikasi live |
| 2 | Katalog Koloni | Niaga | semua | [`katalog-koloni.md`](menus/katalog-koloni.md) | Bergantung data/role | `fetchCatalogPage`, `fetchCategoryTree`; butuh seed produk |
| 3 | Katalog Jastip | Niaga | semua | [`katalog-jastip.md`](menus/katalog-jastip.md) | Bergantung data/role | Config toko eksternal + `jastip_compare_screen.dart` |
| 4 | Komunitas | Komunitas | semua | [`komunitas.md`](menus/komunitas.md) | Gap teridentifikasi | Shell embed + jalur native Discuss; perlu keputusan platform |
| 5 | Aktivitas | Koloni | semua | [`aktivitas.md`](menus/aktivitas.md) | API lengkap, teruji live | 8 API task/kanban/e-learning; smoke 2026-11-27 read-only pada `activity/koloni` & `tasks/stages` |
| 6 | Peta Koloni | Koloni | semua | [`peta-koloni.md`](menus/peta-koloni.md) | Bergantung data/role | `fetchPins`; bergantung data pin |
| 7 | Validasi Produk | Kurasi | ratu, admin | [`validasi-produk.md`](menus/validasi-produk.md) | Bergantung data/role | Antrean submission via `RatuScreen` |
| 8 | Misi Namlah | Koloni | semua | [`misi-namlah.md`](menus/misi-namlah.md) | Alias menu lain | Membuka `AktivitasScreen` |
| 9 | Kurasi Katalog | Kurasi | ratu, admin | [`kurasi-katalog.md`](menus/kurasi-katalog.md) | Bergantung data/role | `moveProducts` lintas katalog |
| 10 | Kasir | Niaga | kasir, agen | [`kasir.md`](menus/kasir.md) | API lengkap, belum diuji live | Route kontak & detail order ditambahkan 2026-11-27; smoke parsial 2026-11-27 (read-only `cashier/orders`, `cashier/contacts` OK), write kontak belum diuji |
| 11 | Paket | Niaga | kurir & driver | [`paket.md`](menus/paket.md) | Bergantung data/role | `acceptJob`, `completeJob` |
| 12 | Survey | Komunitas | surveyor | [`survey.md`](menus/survey.md) | API lengkap, belum diuji live | `submitProductSurvey`, `submitJastip`, scan barcode; smoke parsial 2026-11-27 (read-only terkait OK, `POST products/submissions` belum diuji) |
| 13 | Toko | Niaga | ratu, admin | [`toko.md`](menus/toko.md) | Bergantung data/role | `fetchStore`, `updateStore`, `updateStoreLocation` |
| 14 | Transportasi | Niaga | driver angkutan | [`transportasi.md`](menus/transportasi.md) | Statis/simulasi | Rute dihitung lokal dari data Wikimedia (ODbL-1.0) |
| 15 | Ojek | Niaga | semua | [`ojek.md`](menus/ojek.md) | Bergantung data/role | GPS browser + `fetchOnlineTransport` |
| 16 | Peta Trip | Niaga | semua | [`peta-trip.md`](menus/peta-trip.md) | API lengkap, belum diuji live | `TaskMapScreen`; sebelumnya tidak disebut doc mana pun; smoke parsial 2026-11-27 (read-only terkait OK, `transport/map` & aksi trip belum diuji) |
| 17 | E-Wallet | Niaga | semua | [`e-wallet.md`](menus/e-wallet.md) | Bergantung data/role | `fetchWallet`, top-up, approve/reject |
| 18 | Barang Bekas | Niaga | semua | [`barang-bekas.md`](menus/barang-bekas.md) | Bergantung data/role | `submitUsedGoods` + katalog |
| 19 | Tiket Kereta | Niaga | semua | [`tiket-kereta.md`](menus/tiket-kereta.md) | Statis/simulasi | Estimasi GAPEKA 2025; bukan pemesanan tiket |
| 20 | Log WhatsApp | Kurasi | ratu, admin | [`log-whatsapp.md`](menus/log-whatsapp.md) | API lengkap, teruji live | 6 API; doc 16 Nov masih bertanda ❌ (basi); smoke 2026-11-27 read-only pada `whatsapp/logs` OK |
| 21 | Authenticator | Kurasi | ratu, admin | [`authenticator.md`](menus/authenticator.md) | API lengkap, teruji live | 6 API TOTP; smoke 2026-11-27 read-only pada endpoint status OK, alur TOTP write belum diuji; login belum memakai 2FA |
| 22 | Jejaring Koloni | Koloni | ratu, admin | [`jejaring-koloni.md`](menus/jejaring-koloni.md) | Bergantung data/role | `proposeLink`, `reviewKoloniLink` |
| 23 | Koloni | Koloni | admin | [`koloni.md`](menus/koloni.md) | API lengkap, teruji live | 8 API kelola koloni & anggota; smoke 2026-11-27 read-only pada 5 route koloni OK |
| 24 | QR Namlah | Koloni | admin, `instituteOnly` | [`qr-namlah.md`](menus/qr-namlah.md) | API lengkap, teruji live | `QrManagerScreen` + `qr_form_screen.dart`; smoke 2026-11-27 read-only pada `qr`, `qr/categories`, `identity/card` OK |
| 25 | Tracing Namlah | Koloni | admin, `instituteOnly` | [`tracing-namlah.md`](menus/tracing-namlah.md) | API lengkap, teruji live | `trace_screen`, `trace_batch`, `trace_sheets`; smoke 2026-11-27 read-only pada 4 route trace OK |
| 26 | Membership | Koloni | semua | [`membership.md`](menus/membership.md) | Alias menu lain | Membuka `AkunScreen` |
| 27 | Pustaka | Komunitas | semua | [`pustaka.md`](menus/pustaka.md) | Bergantung data/role | 12 API; buku perlu entitlement/akses |
| 28 | CCTV Kios | Koloni | ratu, admin | [`cctv-kios.md`](menus/cctv-kios.md) | Bergantung data/role | 10 API IoT; snapshot via `/api/iot/*` |
| 29 | Alkaff Live Console | Kurasi | semua | [`alkaff-live-console.md`](menus/alkaff-live-console.md) | Statis/simulasi | iframe simulasi, 0 API, 0 doc sebelumnya |
| 30 | Akun Saya | Akun | semua | [`akun-saya.md`](menus/akun-saya.md) | API lengkap, teruji live | ~13 submenu termasuk `Kurasi Mega` bersyarat; smoke 2026-11-27 read-only pada `auth/session`, `auth/identity`, `roles` OK |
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
   (252 route); guard deny-by-default lolos dengan 0 violation. Bukti detail ada di
   [`menus/kasir.md`](menus/kasir.md). Smoke 2026-11-27 baru parsial read-only
   (`cashier/orders`, `cashier/contacts` OK; write belum diuji), sehingga status tetap
   `API lengkap, belum diuji live`.
2. `Komunitas`: dua jalur UI (shell embed `komunitas_legacy_screen.dart` vs native
   `komunitas_native_screen.dart`/Discuss) masih berjalan paralel — **butuh satu keputusan
   platform** sebelum salah satu dihapus. Lihat [`menus/komunitas.md`](menus/komunitas.md).
3. `Kurasi Mega`: UI mewajibkan koloni aktif `mega_lokalkaryabakti`, tetapi backend
   `colonies.py:1123-1124,1156-1157` hanya memeriksa `is_ratu_or_admin(actor)` tanpa
   membandingkan kode koloni dengan `MEGA_CODE`. Perlu keputusan: sinkronkan syarat UI
   ke backend atau sebaliknya. Lihat [`menus/kurasi-mega.md`](menus/kurasi-mega.md).
4. `QR Namlah`: enam decorator memakai `peran=['public']` (`qr_admin.py:268,348,361,370,395,426`),
   tetapi semua handler memanggil `is_admin(actor)`. Deklarasi guard perlu dirapikan agar
   tidak menyesatkan. Lihat [`menus/qr-namlah.md`](menus/qr-namlah.md).
5. `Log WhatsApp`: hitungan lama **6 API** vs **5 pasangan method klien/route aktif**
   (`fase1_parity.dart:413-513`, `admin.py:164-326`). Perlu diputuskan apakah ada API keenam
   yang belum terekspos atau catatan harus dikoreksi. Lihat [`menus/log-whatsapp.md`](menus/log-whatsapp.md).
6. `Authenticator`: enam API TOTP tersedia, tetapi alur login masih password/PIN dan
   **belum memakai 2FA** (`login_screen.dart:85-88`). Wajibkan TOTP atau dokumentasikan
   sebagai mode opsional. Lihat [`menus/authenticator.md`](menus/authenticator.md).
7. Dokumen `FULL-FEATURE-PLAN-2026-11-16.md` dan `WEBAPP-AUDIT-20261116.md` sudah menyatakan
   beberapa fitur ❌ padahal kode saat ini memiliki API-nya — sudah diberi addendum status
   terbaru tanpa mengubah narasi historis.
8. `Peta Trip` dan `Alkaff Live Console` sebelumnya tidak memiliki dokumentasi sama sekali;
   kini keduanya punya doc per menu.
9. **`GET /api/identity/card` — RESOLVED 2026-11-27.** `GET /api/identity/card` sempat 500
   karena field `mobile` tidak ada di Odoo 20 — sudah diperbaiki 2026-11-27 dan diverifikasi
   smoke 200 (guard `_fields` di `identity_shared.py`, `misc.py`, `jastip_config.py`).
   Lihat [`menus/qr-namlah.md`](menus/qr-namlah.md) dan [`QR-NAMLAH.md`](QR-NAMLAH.md).

Rujuk bukti uji live (saat tersedia) di [`MENU-SMOKE-2026-11-27.md`](MENU-SMOKE-2026-11-27.md).
