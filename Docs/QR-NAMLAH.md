# Namlah QR — Manajemen & Engineering QR Code (19 Nov 2026)

> **Catatan perbaikan (27 Nov 2026):** `identity_payload` sempat mengembalikan 500 karena
> `partner.mobile` tidak tersedia di Odoo 20; akses field tersebut diganti guard `_fields`
> di `namlah_qr/controllers/identity_shared.py`, `namlah_api/controllers/misc.py`, dan
> `namlah_jastip/models/jastip_config.py`. `GET /api/identity/card` diverifikasi `200`
> pada smoke 2026-11-27 ([`MENU-SMOKE-2026-11-27.md`](MENU-SMOKE-2026-11-27.md)).

> **Catatan versi (26 Nov 2026):** angka versi modul di dokumen ini adalah catatan historis pada saat penulisan, **bukan sumber kebenaran**. Versi aktual: [`VERSIONS.md`](VERSIONS.md) (turunan `__manifest__.py`).


> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).

> **Catatan registry identitas (28 Nov 2026):** `x_namlah.qr` kini dipakai sebagai registry identitas terpadu (Semut-ID, produk, serial, aktivitas, kustom): `x_identity_type` + `x_identity_key` unik, `x_ref`, owner QR, galeri `x_namlah.qr.image`, log `x_namlah.qr.scan`, `x_landing_blocks`, toggle/limit transaksi, dan audit revoke permanen. Rencana final & keputusan owner: [`QR-IDENTITY-MANAGER-RENCANA.md`](QR-IDENTITY-MANAGER-RENCANA.md) (§11). **Status: implementasi baru — statik/build lolos, smoke test Odoo belum** (belum ada smoke test untuk endpoint/UI baru). Versi modul `20.0.1.3.0` sudah sinkron dengan manifest (lihat [`VERSIONS.md`](VERSIONS.md)); catatan verifikasi di bawah adalah arsip perilaku lama.


Fitur baru: **menu "QR Namlah"** di beranda web app (`/app/`) untuk membuat,
mengkategorikan, dan mengekspor **stiker QR unik bertema Namlah** yang ditempel
ke produk/aktivitas Namlah. Dipindahkan dari kebutuhan "baris QR code" yang
bisa langsung di-export jadi foto/PDF banyak sekaligus.

## Siapa yang akses (keputusan owner 19 Nov 2026; diperbarui 28 Nov 2026)

**Tile "QR Namlah" (kelola/mutasi): HANYA Administrator Institute** (`base.group_system`,
actor `roleCode == 'admin'`). Ratu koloni & role lain: tile tidak tampil + layar
menampilkan gate 403 (backend juga menolak dengan 403 — bukan hanya front-end).

**Tile "Pindai QR": semua peran login, termasuk surveyor.** Resolver butuh sesi
(anonim → 403; URL `/q/<kode>` publik tetap bisa dibuka). Mutasi (buat/edit/hapus/
cabut/ekspor registry) tetap Admin Institute. Aksi menurut peran: admin kelola
penuh (edit, landing, transaksi, cabut permanen, ekspor); ops (ratu/agen/kasir)
landing + transaksi + pindai kartu anggota; surveyor landing + prefill survey
(tanpa transaksi); peran lain landing.

## Konsep

- Satu QR = **satu URL unik**: `https://namlah.lokal.or.id/q/<kode>`
  (`x_code` 10 karakter lowercase-angka, unik, tanpa karakter yang mudah tertukar `0/O` `1/l`).
- Scan QR → **landing publik** (tanpa login) bertema Namlah: chip jenis (PRODUK/AKTIVITAS),
  judul, harga (jika produk tertaut), foto (gambar upload / foto produk), deskripsi,
  tombol CTA opsional (http/https saja), footer wordmark Namlah.
- Konten landing **diisi admin Institute** di web app (judul, deskripsi, kategori,
  jenis, tombol CTA, gambar). Jika QR ditautkan ke `product.template`, harga &
  foto produk tampil otomatis (live).
- Setiap kunjungan landing menambah **`x_scan_count`** (+ `x_last_scan`) — metrik sederhana per QR. Scan lewat resolver/aplikasi dicatat di `x_namlah.qr.scan` (log terpisah) dan **tidak** menaikkan `x_scan_count`.
- **Registry identitas (28 Nov 2026):** QR = pointer opak `/q/<kode>`; sumber kebenaran di Odoo. Satu entitas = satu QR kanonik dengan kunci unik `(x_identity_type, x_identity_key)`; `x_ref` menunjuk ke record sumber, `x_owner_*` menentukan pemilik QR (bisa beda dari pemindai).
- **Revoke permanen:** status `revoked` final, tanpa reaktivasi; kode lama selamanya HTTP 410. Kartu pengganti dibuat sebagai QR baru dengan `identityKey`/kode baru.
- **Batch export**: pilih banyak QR → atur teks label di bawah tiap QR
  (default = judul; bisa diketik bebas, mis. nama produk atau nama aktivitas) →
  unduh **PDF A4 siap cetak** (12 stiker/halaman, garis potong tipis) atau
  **PNG** lembar/kartu. Dipilih format file + opsional URL kecil di bawah label.

## Desain QR (terkunci, 19 Nov 2026)

- Modul **lingkaran**, mata finder **lingkaran**, warna **deep green `#0C2F21`**
  di atas putih (kontras maksimum untuk scanner), level koreksi error **H**
  (wajib karena logo di tengah).
- Logo tengah: `assets/qr/namlah_qr_logo.png` — tile deep green + garis emas
  `#F0B848` + semut Namlah krem (master 512×512, dibuat dari `assets/icon/icon_foreground.png`).
- Kartu (untuk print): latar krem `#FFFDF7`, bingkai emas, wordmark
  **NAMLAH** + garis emas, QR di kotak putih, label 2 baris maks (auto-shrink),
  URL kecil opsional di bawahnya. Rasio kartu 4:5.

## Arsitektur

| Lapisan | Lokasi | Isi |
|---|---|---|
| Odoo model+ACL | `namlah-odoo-addons/namlah_qr/models/` | `x_namlah.qr` (kode unik, kategori, jenis termasuk `identity`, identitas unik, `x_ref`, owner, konten landing, CTA, gambar, status, scan counter, audit revoke) + `x_namlah.qr.category`; galeri `x_namlah.qr.image` & log scan `x_namlah.qr.scan` |
| API QR (CRUD/kategori: admin) | `namlah-odoo-addons/namlah_qr/controllers/qr_admin.py` | `GET/POST /api/qr`, `PATCH/DELETE /api/qr/<id>`, `GET/POST /api/qr/categories`, `PATCH/DELETE /api/qr/categories/<id>` (semuanya `is_admin()`) + `GET /api/qr/<id>/transactions` (`ops\|owner\|admin`), `POST /api/qr/<id>/revoke`, `GET /api/qr/identity/lookup`, `GET /api/qr/export` (admin) |
| Resolver scan | `namlah-odoo-addons/namlah_qr/controllers/qr_resolve.py` | `GET /api/qr/resolve?code=` — semua peran login; `actions`/field dipotong menurut tier, payload transaksi hanya `ops\|owner\|admin` |
| Landing publik | `namlah-odoo-addons/namlah_qr/controllers/q_landing.py` | `GET /q/<kode>` (halaman scan) + `GET /q/<kode>/image` (gambar; galeri via `?imageId=`); galeri & blok konten, seksi transaksi sesuai tier |
| Flutter API client | `packages/namlah_shared/lib/src/namlah_api.dart`, `.../chatter_auth_qr_trace.dart` | CRUD/kategori QR + `resolveQrCode`, `fetchQrTransactions`, `revokeQrCode`, `lookupIdentityQr`, `exportQrRegistry` |
| Flutter screen | `apps/namlah_app/lib/screens/qr_manager_screen.dart`, `beranda_screen.dart`, `widgets/qr_scanner_sheet.dart`, `widgets/qr_resolve_sheet.dart` | Tab QR (filter identity/revoked, CRUD, transaksi, revoke, ekspor) + tab Kategori; tile beranda admin "QR Namlah" (`instituteOnly`) dan tile "Pindai QR" untuk semua peran login |
| Form CRUD | `apps/namlah_app/lib/screens/qr_form_screen.dart`, `widgets/qr_landing_preview.dart` | Nama, Jenis (Produk/Aktivitas/Kustom/Identity), kunci & owner identitas, Kategori, cari & tautkan produk/serial, galeri foto, blok landing, toggle/total transaksi, status Draft/Aktif, pratinjau kartu & landing |
| Export engine | `apps/namlah_app/lib/services/qr_exporter.dart` | `renderQrCardPng` (1 kartu), `renderQrSheetPng` (contact sheet), `buildQrSheetPdf` (A4 3×4, garis potong) — satu sumber painter utk preview & file |

## Dependensi baru (pubspec)

`qr_flutter ^4.1.0` (QR painter, style lingkaran, koreksi H) dan `pdf ^3.x` (PDF builder).
Asset logo: `apps/namlah_app/assets/qr/namlah_qr_logo.png`.

## Status verifikasi (19 Nov 2026, PC ini)

- ✅ `namlah_qr` ter-install & ter-update di DB dev lokal (`namlah`, via addons path Desktop + worktree).
- ✅ `/q/<kode>` merender landing bertema (diuji 200 + isi HTML; CTA & footer OK).
- ✅ Scan counter bertambah per view (SCAN_COUNT=2 setelah 2 view; lalu baris temp dihapus).
- ✅ `/q/zzzz` → 404 branded; `/api/qr` tanpa sesi → 403 `{"ok":false,"error":"Hanya Admin Institute..."}`.
- ✅ `/q/<kode>/image` → 404 saat belum ada gambar (flow fallback ke foto produk tersedia).
- ✅ `flutter analyze` bersih (app + shared), `flutter build web --debug` sukses.
- ✅ (20 Nov 2026) Smoke test 48 pemeriksaan lintas tier lolos di DB uji
  (`namlah_qr_check`): public/other minimal, same-colony tanpa saldo, ops/admin
  dengan saldo, revoked HTTP 410, header anti-index, robots.txt.
- ✅ (20 Nov 2026) Deploy produksi: `namlah_qr` `20.0.1.2.0` + `namlah_subscription`
  `20.0.1.0.0` terpasang di DB `namlah`; build web release di `/app/`; service
  `NamlahOdoo` restart; `/app/` 200 dan `Disallow: /q/` aktif.
- ✅ (20 Nov 2026) Smoke kartu diri: 17 pemeriksaan di DB uji lolos, lalu 25
  pemeriksaan produksi lolos (tamu tanpa kartu, admin & member melihat kartu
  diri + saldo masing-masing, roleCode tetap `admin`/`member`, QR identitas
  `no-store`, header noindex aktif). Password uji sementara dipulihkan.
- ⏳ Uji visual di produksi & cetak fisik kartu masih menyusul (QR identitas
  dibuat otomatis saat pemilik membuka menu Akun).

## Deploy (produksi)

1. **Git**: merge/commit worktree ini ke branch utama; `git pull` di mesin produksi (`<workspace>`).
2. **Backend**:
   ```powershell
   & "<venv_dir>/bin/python" "<venv_dir>/bin/odoo" -c "<config_path>" -d namlah -i namlah_subscription -u namlah_qr --stop-after-init
   ```
   (addon langganan baru → install 1×; perubahan kode berikutnya cukup restart server.)
3. **Web**:
   ```powershell
   cd apps/namlah_app
   flutter build web --target lib/main.dart --base-href /app/
   # salin build/web -> build/namlah_web (NAMLAH_WEB_ROOT bisa override)
   Copy-Item build\web build\namlah_web -Recurse -Force
   # restart Odoo service/instance
   ```
4. **Smoke test produksi** (akun admin Institute): beranda → tile **QR Namlah** tampil → tambah QR (jenis Produk + cari produk) → buka `/q/<kode>` di HP → scan count naik → kembali ke `/app/` → pilih 2-3 QR → Export PDF → cek garis potong & label di bawah QR.

## Kartu Identitas Digital Semut (20 Nov 2026)

Fitur lanjutan: QR statis untuk **kartu anggota** (bukan stiker produk). Satu
Semut-ID = satu QR permanen di `x_namlah.qr` dengan `x_kind='identity'`; QR
dibuat otomatis saat pemilik membuka menu Akun, dan bisa di-`revoke` bila kartu
fisik hilang.

| Lapisan | Lokasi | Isi |
|---|---|---|
| Model | `namlah_qr/models/x_namlah_qr.py` | `x_kind='identity'`, `x_partner_id`, `x_semut_id`, status `revoked`, helper `_ensure_identity_qr()` |
| Aturan akses | `namlah_qr/controllers/identity_shared.py` | `access_tier()` + `identity_payload()` — satu sumber aturan untuk landing & API |
| API | `namlah_qr/controllers/identity_api.py` | `GET /api/identity/card`, `GET /api/identity/scan/<kode>` |
| Landing | `namlah_qr/controllers/q_landing.py` | `_render_identity()` dengan data sesuai tier |
| UI | `apps/namlah_app/lib/widgets/identity_card.dart` | Representasi **kartu fisik** ID-1 landscape (85,6 × 54 mm): hijau tua + foil emas, logo, nomor Semut, nomor seri, QR permanen tercetak. Tanpa fitur digital (salin/sembunyikan saldo/muat ulang) |
| Model Dart | `packages/namlah_shared/lib/src/models/identity_card.dart` | `IdentityCardInfo` + `fetchIdentityCard()` / `scanIdentityCard()` |
| Langganan | `namlah-odoo-addons/namlah_subscription/` | Addon Odoo 20 Community (`x_namlah.subscription`) — sumber status langganan di kartu |

**Tier akses (dicek di backend, bukan CSS):**

| Tier | Data yang dikirim |
|---|---|
| `public` / `other_colony` | Semut-ID ter-mask, peran, status aktif. Tanpa biodata/WA/email/saldo. |
| `same_colony` | + nama sapaan, koloni, status langganan. Saldo tetap tersembunyi. |
| `ops` (kasir/agen/ratu koloni pemilik) | + saldo e-wallet, WA, email, alamat. |
| `owner` / `admin` | Data penuh (admin lintas koloni). |

**Anti-index:** semua `/q/*` mengirim `X-Robots-Tag: noindex, nofollow,
noarchive, nosnippet`, meta `robots`, `Referrer-Policy: no-referrer`,
`Cache-Control: private, no-store`, dan `Vary: Cookie`. Template
`website.robots` ditambahi `Disallow: /q/` via `namlah_qr/data/robots.xml`.
Meta `og:*` sengaja dihapus agar tidak muncul di preview sosial.

**Admin Institute & kartu pribadi:** `namlah@lokal.or.id` tetap ber-role `admin`
(diakses lintas koloni, **bukan** ratu di semua koloni). Agar admin punya kartu
virtual, partner admin diberi Semut-ID `SMT-ADMIN-0001` dan satu koloni rumah
`KOLONI_PUSAT` (partner koloni dibuat otomatis). Hak akses global tidak berubah
karena `is_admin()` memakai `roleCode='admin'`, bukan koloni.

**Ukuran kartu identitas (20 Nov 2026):** kartu anggota memakai **ID-1
(ISO/IEC 7810)** — 85,60 × 53,98 mm, rasio `85.6 / 53.98 ≈ 1,586` landscape,
sama seperti kartu kredit/ATM. Berlaku untuk kartu di menu Akun, landing kartu
`/q/<kode>`, dan kartu diri pen-scan. Konstanta Flutter:
`kIdentityCardAspect`; CSS: `.id-card { aspect-ratio: 85.6 / 53.98 }`.
Stiker QR untuk cetak tetap 4:5 (`kQrCardAspect`) — itu kartu QR, bukan kartu
identitas.

**Tampilan kartu di menu Akun (21 Nov 2026):** kartu ditampilkan sebagai
**pajangan kartu fisik resmi**, bukan kartu digital interaktif. Desain memakai
hijau tua + foil emas, motif guilloché, wordmark Namlah, data anggota, nomor
seri, keterbitan PT Lokal Karya Bakti, dan QR permanen yang tercetak pada kartu.
Tombol salin Semut-ID, sembunyikan saldo, dan muat ulang di dalam kartu sudah
dihapus. Landing `/q/<kode>` memakai palet dan motif yang sama.

**Kartu diri pen-scan di QR produk/aktivitas (20 Nov 2026):** halaman
`/q/<kode>` untuk QR `product`/`activity` menambahkan kartu identitas **penuh
milik pemindai** di bawah konten, bila pemindai sedang login dan partner
punya Semut-ID. Kartu memakai `ensure_identity()` + `identity_payload(...,
'owner')` — jadi saldo/biodata hanya untuk akun itu sendiri. Tamu (tanpa sesi)
**tidak melihat kartu** dan tidak ada Semut-ID bocor di HTML. QR pada kartu
dibuat server-side (`/q/<kode>/image`, `qrcode` opsional) dengan
`Cache-Control: no-store`.

**Deploy:** setelah `-u namlah_qr`, build ulang web (`flutter build web --target
lib/main.dart --base-href /app/`) agar widget kartu virtual ikut terdeploy.

## Registry identitas & manajemen terpadu (28 Nov 2026 — smoke test menyusul)

Sesuai [`QR-IDENTITY-MANAGER-RENCANA.md`](QR-IDENTITY-MANAGER-RENCANA.md) §11:
istilah "Viar" = seluruh QR terdaftar, bukan QR tertentu.

| Bagian | Perubahan |
| --- | --- |
| `x_namlah.qr` | `x_identity_type` (`semut\|product\|serial\|activity\|custom`) + `x_identity_key` unik, `x_ref` (`res.partner`, `product.product`, `x_namlah.qr.unit`, `project.task`), `x_owner_partner_id`/`x_owner_semut_id`, `x_image_ids` (cover lama `x_image` tetap didukung), `x_landing_blocks`, `x_show_transactions`, `x_transaction_limit` (maks 20), `x_revoked_at`/`x_revoked_by_id`. `x_kind` tetap dipakai untuk tampilan/landing. |
| Model baru | `x_namlah.qr.image` (foto galeri + caption/urutan/cover, maks 8 foto) dan `x_namlah.qr.scan` (audit append-only: aktor, role, tier, sumber, IP ter-hash, retensi 90 hari). |
| Resolver | `GET /api/qr/resolve?code=` menerima URL `/q/...`, `/trace/...`, kode `SMT-...`, barcode; mengembalikan satu QR kanonik + entitas + `tier` + `actions`. Semua peran login; anonim 403. **Tidak menaikkan `x_scan_count`** — scan dicatat di log terpisah. |
| Endpoint lain | `GET /api/qr/<id>/transactions?limit=`, `POST /api/qr/<id>/revoke`, `GET /api/qr/identity/lookup?semutId=`, `GET /api/qr/export?format=csv\|json` (dump registry untuk admin). |
| Transaksi | **Semua** `sale.order` pemilik QR (berdasarkan `x_namlah_semut_id`/`partner_id`), diurutkan terbaru dan dibatasi `x_transaction_limit`, dengan `amount_total` **nominal penuh**. Hanya tier `ops\|owner\|admin`; `public`/`same_colony`/surveyor/anonim tidak menerima field `transactions` sama sekali. |
| Revoke | `action_revoke()` final + audit; `PATCH` status dari `revoked` ditolak, tidak ada rute `/activate`, kode lama HTTP 410 permanen, kunci identitas lama tidak dipakai ulang. |
| UI | Form QR: kind `identity`, pemilih Semut-ID/partner, galeri, blok landing, toggle "Tampilkan transaksi pemilik", dan pratinjau landing. Manager menampilkan label `identity` dan status `revoked` dengan benar. Tile "Pindai QR" tersedia untuk semua peran login (termasuk surveyor), sedangkan tile "QR Namlah" tetap khusus admin. |

**Status: modul `20.0.1.3.0` terpasang di DB produksi `namlah` (28 Nov 2026).** Python compile, deny-by-default guard 281 route, JSON inventory, `flutter analyze` bersih (app + shared), `flutter test` 14/14, dan `flutter build web --target lib/main.dart --base-href /app/` sukses; artefak web disalin ke `apps/namlah_app/build/namlah_web` dan dilayani di `/app/`. Migrasi backfill registry berjalan. Smoke anonim (403 pada semua `/api/qr*`, 405 pada GET revoke), landing tamu 200 + `noindex`, dan snapshot DB produksi sudah lolos. **Belum** di-smoke: mutasi dengan sesi login per peran, duplikat `identityKey`, 410 permanen, galeri/blok/preview, dan alur scan per peran (butuh kredensial uji). Catatan deploy: `odoo.conf` memuat addon dari `Lokalmart\namlah-odoo-addons`, jadi folder `namlah_qr` root harus disalin ke path itu sebelum `-u namlah_qr`; `controllers/route_compat.py` menjaga kompatibilitas dengan `namlah_api` lama.

## Catatan & batas yang diketahui (sengaja belum ada di v1)

- **Modul Odoo tidak menyediakan backend view** — kelola QR sepenuhnya dari web app (keputusan UX). Bila perlu, tambah `views/` + menu Institute bayangkan nanti.
- **Tautan aktivitas (`x_task_id`)** didukung model & API, tapi belum ada picker di UI (cari via `/api/koloni/kanban` perlu keputusan scope) — sebagai gantinya isi judul/label bebas.
- **Tracking scan** bersifat hitung kasar (1 view landing = 1 `x_scan_count`); belum anti-bot. Sejak 28 Nov 2026, app scan/resolver dicatat di `x_namlah.qr.scan` tanpa menaikkan `x_scan_count` (lihat section registry di atas; belum di-smoke-test).
- **Gambar QR di tengah**: logo tile deep green — jangan diganti gambar terang/gelap tanpa tes scan ulang (error level H dipakai karena alasan ini).
- Kategori warna hanya dipakai untuk chip UI; PDF/PNG memakai desain terkunci.
- QR tanpa `status=active` menampilkan halaman "QR belum aktif" (HTTP 410) — sengaja, agar stiker draft tidak bocor konten. Untuk `revoked`, 410 bersifat permanen (tidak ada reaktivasi).
