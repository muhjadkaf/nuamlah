# Rencana: QR Namlah sebagai Database Identitas + Tool Manajemen Terpadu

> Status: **Terpasang di produksi `namlah` (modul 20.0.1.3.0) — smoke anonim/landing lolos,
> smoke peran dengan sesi login masih menyusul** (28 Nov 2026)
> Keputusan owner 28 Nov 2026 sudah dimasukkan di §11. Catatan implementasi: Odoo 20 fork
> tidak memiliki model `ir.rule`; pembatasan akses record memakai domain langsung di
> `security/ir.access.csv` (`namlah_access_qr*`).
> Sudah dijalankan: `py_compile` semua file Python yang berubah, deny-by-default guard
> (281 route, 0 violation), validasi JSON route inventory, `flutter analyze` (app + shared:
> bersih), `flutter test` **14/14 lolos**, dan
> `flutter build web --target lib/main.dart --base-href /app/` → sukses (artefak juga
> disalin ke `apps/namlah_app/build/namlah_web`).
> Deploy: `odoo.conf` memuat addon dari `C:\Users\semua\Desktop\Lokalmart\namlah-odoo-addons`,
> jadi isi `namlah_qr` root disalin ke path itu (backup:
> `%TEMP%\opencode\namlah_qr_backup_20261128`) sebelum `-u namlah_qr`. Modul ini memakai
> `controllers/route_compat.py` agar deklarasi `scope` tetap berjalan dengan `namlah_api`
> versi lama di server. `ir.config_parameter.get_param` juga diganti `get_str` (Odoo 20 fork).
> Istilah "Viar" dalam permintaan owner = **semua QR yang ada** (seluruh QR terdaftar: identitas, produk, aktivitas, kustom).
> Dokumen induk: [`QR-NAMLAH.md`](QR-NAMLAH.md), [`menus/qr-namlah.md`](menus/qr-namlah.md), [`QR-TRACE.md`](QR-TRACE.md).

---

## 1. Ringkasan eksekutif

Jadikan `x_namlah.qr` **satu registry/pointer identitas** untuk seluruh ekosistem: Semut-ID, produk, serial produk, aktivitas, dan QR kustom. Isi QR tetap berupa **kode opak/URL** (`/q/<kode>`), bukan data pribadi — database Odoo yang menjadi sumber kebenaran.

Di atas registry itu tambahkan:

1. **Tool manajemen semua QR** di menu `QR Namlah` (admin Institute): daftar lengkap termasuk `identity`/`revoked`, edit konten landing, kelola foto, lihat transaksi pemilik, **cabut permanen**, ekspor.
2. **Mode scan untuk semua peran** (termasuk surveyor): pemindai di beranda/tool QR → resolver terpadu → sheet hasil scan dengan aksi sesuai peran. Admin mendapat aksi kelola penuh.
3. **Resolver scan terpadu**: satu layanan yang menerima hasil scan (URL `/q/...`, URL `/trace/...`, kode `SMT-...`, barcode produk) dan mengembalikan satu QR kanonik + entitas terkait + tier akses pemindai.
4. **Konten landing yang bisa diisi admin**: deskripsi, galeri foto, blok konten, CTA, dan (khusus tier berhak) **semua transaksi pemilik** terakhir dengan nominal.
5. **Relasi identitas yang jelas**: `Semut-ID ↔ partner`, `product ID ↔ product`, `serial ↔ unit trace`, `aktivitas ↔ task`, dengan kunci unik dan audit.

Prinsip yang **tidak berubah**: mutasi (buat/edit/hapus/cabut) tetap `is_admin()` di backend; halaman `/q/*` tetap `noindex/no-store`; data sensitif (saldo, WA, email, transaksi) hanya dikirim backend untuk tier `ops|owner|admin` — **kecuali admin, tidak ada peran lain yang melihat transaksi** (lihat asumsi §11).

---

## 2. Kondisi sekarang (audit 28 Nov 2026)

### Sudah ada — pakai, jangan dibuat ulang

| Kemampuan | Bukti |
|---|---|
| Model `x_namlah.qr` + kategori, kode unik 10 char, `x_kind = product\|activity\|custom\|identity`, `x_status = draft\|active\|revoked` | `namlah-odoo-addons/namlah_qr/models/x_namlah_qr.py:27–139`, `x_namlah_qr_category.py` |
| Satu QR identity per partner + Semut-ID (`_ensure_identity_qr`) | `x_namlah_qr.py:111–131`; dipakai `identity_shared.py:74–81` |
| CRUD admin `GET/POST/PATCH/DELETE /api/qr` + kategori (8 route) | `namlah_qr/controllers/qr_admin.py:163–436` |
| Landing publik `/q/<kode>` + gambar `/q/<kode>/image`, scan counter, kartu diri pen-scan | `namlah_qr/controllers/q_landing.py:200–401` |
| Tier akses identitas + payload (tanpa transaksi) | `namlah_qr/controllers/identity_shared.py:84–211`, `identity_api.py:28–67` |
| Form QR: nama, jenis, kategori, produk, judul, deskripsi, CTA, 1 gambar, pratinjau | `apps/namlah_app/lib/screens/qr_form_screen.dart:55–537` |
| Export kartu PNG/PDF 12 stiker per halaman | `apps/namlah_app/lib/screens/qr_exporter.dart:173–260` |
| Scan kamera sudah tersedia (`mobile_scanner ^7.5.0`) di dua tempat | `apps/namlah_app/lib/screens/trace_screen.dart:755–805`, `barcode_scan_screen.dart:21–158`; `pubspec.yaml:30` |
| Web view sudah tersedia (`webview_flutter ^4.11.0`) | `apps/namlah_app/pubspec.yaml:32` |
| Serial trace `NAM-<FAB>-<YYMM>-<seq>` + `/trace/<serial>` | `namlah-odoo-addons/namlah_qr_trace/`, [`QR-TRACE.md`](QR-TRACE.md) |

### Gap yang diselesaikan rencana ini

| Gap | Dampak |
|---|---|
| Tidak ada tombol scan di `qr_manager_screen.dart` (import `mobile_scanner` pun belum ada); tile QR hanya untuk admin (`beranda_screen.dart:396–403`) | QR yang sudah dicetak tidak bisa dicari dengan scan; role lain tidak punya pintu scan |
| Filter/status tidak mengenal `identity` & `revoked`; `_kindLabel` memetakan identity jadi "Kustom", `_statusDot` revoked jadi "DRAFT" | QR kartu anggota dan kartu dicabut tidak terkelola dari menu |
| Form hanya 3 kind; tidak bisa buat/edit QR identity, tidak mengirim `partnerId`/`semutId`/`taskId` | QR identity hanya muncul otomatis dari menu Akun, tidak bisa dicari/admin-kelola |
| Konten landing hanya 1 gambar + teks polos; tidak ada preview landing di app; API hanya mengirim `hasImage` | Admin butuh beberapa foto dan pratinjau sebelum simpan |
| `identity_payload()` tidak memuat transaksi; `/api/orders/mine` hanya untuk partner sesi sendiri | "Transaksi pemilik" tidak tampil di QR/landing |
| Tidak ada relasi `x_namlah.qr ↔ x_namlah.qr.unit` / `product.product` (baru `product.template`) | Satu scan belum menjawab "siapa pemilik + produk/serial apa + transaksinya apa" |
| `x_semut_id` hanya `index=True` (tidak unik); ACL `crud` untuk `base.group_user`, tanpa `ir.rule` | Risiko duplikat identity & pertahanan akses hanya di controller |
| `trace_screen.dart:771–781` meng-uppercase semua hasil scan → kode identity lowercase rusak | QR identity tidak bisa dipindai lewat layar Tracing |
| `scanIdentityCard()` sudah ada di klien tapi tidak dipanggil UI | Scan kartu anggota belum bisa dipakai kasir/agen |

---

## 3. Prinsip desain

1. **QR = pointer, database = identitas.** QR hanya berisi `x_code` opak. Semua data (Semut-ID, produk, serial, transaksi) dibaca dari Odoo saat scan, sehingga perubahan data tidak perlu cetak ulang stiker.
2. **Satu entitas = satu QR kanonik.** Kunci unik `(x_identity_type, x_identity_key)`; `x_code` adalah kode publik yang melekat pada kartu cetak.
3. **Satu resolver untuk semua scan.** Frontend tidak boleh menebak format; backend yang menormalkan dan mengembalikan `kind`, `record`, `url`, `tier`, dan daftar aksi.
4. **Scan untuk semua, mutasi untuk admin.** Setiap peran login boleh memindai; tombol edit/cabut/hapus/ekspor hanya untuk Admin Institute. Aksi yang dikirim backend sudah disesuaikan peran.
5. **Revoke permanen.** Status `revoked` final: tidak ada reaktivasi, kode lama selamanya 410, dan kunci identitas lama tidak boleh dipakai ulang (lihat §11).
6. **Privasi ditentukan backend.** Frontend hanya merender apa yang dikirim. Transaksi tidak pernah dikirim ke `public`/`other_colony`/`same_colony`.
7. **Audit append-only.** Setiap scan (publik maupun aplikasi) dicatat; `x_scan_count` tetap metrik publik, log terpisah dipakai analitik.
8. **Kompatibel mundur.** Field lama dipertahankan; `product`/`activity`/`custom` tetap jalan seperti sekarang.

---

## 4. Model data (perubahan di `namlah-odoo-addons/namlah_qr`)

### 4.1 Field baru di `x_namlah.qr` (`models/x_namlah_qr.py`)

| Field | Tipe | Fungsi |
|---|---|---|
| `x_identity_type` | selection `semut\|product\|serial\|activity\|custom` | Jenis entitas yang dipetakan. `x_kind` tetap dipakai untuk tampilan/landing; keduanya dijaga sinkron oleh helper. |
| `x_identity_key` | char, index | Kunci kanonik uppercase: `SMT-XXXXX`, `default_code`/barcode produk, `NAM-...`, `task:<id>`, atau `custom:<x_code>`. |
| `x_ref` | reference (`res.partner,product.product,x_namlah.qr.unit,project.task`) | Pointer langsung ke record sumber kebenaran. |
| `x_owner_partner_id` | many2one `res.partner` | **Pemilik QR/entitas** (bisa berbeda dari pemindai). Sumber untuk "transaksi pemilik". |
| `x_owner_semut_id` | char, index | Denormalisasi Semut-ID pemilik untuk query cepat. |
| `x_image_ids` | one2many `x_namlah.qr.image` | Galeri foto landing (ganti peran `x_image` sebagai cover; `x_image` tetap didukung). |
| `x_landing_blocks` | json/Text | Blok konten terurut: `{type: text\|image\|spec\|transaction, ...}`; opsional, fallback ke `x_title`/`x_body`. |
| `x_show_transactions` | boolean, default `False` | Mengaktifkan ringkasan transaksi pemilik di landing. Backend tetap memotong sesuai tier. |
| `x_transaction_limit` | integer, default `5` (maks 20) | Jumlah transaksi terakhir yang ditampilkan. |
| `x_revoked_at`, `x_revoked_by_id` | datetime, many2one | Audit pencabutan permanen. |

**Constraint / method baru**

```python
_sql_constraints = [
    ('qr_code_unique', 'unique(x_code)', 'Kode QR harus unik'),                        # sudah ada
    ('identity_key_unique', 'unique(x_identity_type, x_identity_key)',                 # baru (partial di SQL)
     'Satu entitas hanya boleh punya satu QR'),
]
```

- `action_revoke()` — **final**, set `x_status='revoked'` + `x_revoked_at/by`, dan menolak pemanggilan ulang/perubahan status setelahnya (400/409). `action_reactivate()` **tidak dibuat**.
- `resolve_identity(identity_type, key)` — lookup kanonik; **melewati record `revoked`**, dipakai resolver & `_ensure_identity_qr`.
- `_sync_identity_ref()` — isi `x_identity_key`, `x_ref`, `x_owner_*` dari `x_partner_id` / `x_semut_id` / `x_product_id` / `x_task_id`, di `create()`/`write()`.
- `qr_snapshot()` — satu payload ringkas untuk API & frontend (menggantikan duplikasi logika `_landing_title` di controller).

### 4.2 Model baru

| Model | Field | Fungsi |
|---|---|---|
| `x_namlah.qr.image` | `x_qr_id`, `x_image`, `x_caption`, `x_sequence`, `x_is_cover` | Galeri foto landing + urutan. |
| `x_namlah.qr.scan` | `x_qr_id`, `x_at`, `x_actor_partner_id`, `x_actor_semut_id`, `x_scanner_role`, `x_tier`, `x_source` (`landing\|app_scan\|identity_api`), `x_ip_hash` | Audit scan append-only; IP di-hash, retensi 90 hari. `x_scan_count` tidak dihitung dari log ini. |

### 4.3 Penguatan keamanan data

- Di Odoo 20 fork ini, ACL & aturan record disatukan di `ir.access`. `security/ir.access.csv` kini punya baris `base.group_system crud` tanpa domain (Admin melihat semua) dan baris `base.group_user r` berdomain `x_owner_partner_id = user.partner_id.id` (turunan: `x_qr_id.x_owner_partner_id`). ACL `crud` lama untuk semua internal user sudah dicabut.
- Karena scan dibuka untuk semua peran, **endpoint resolver memakai `sudo()` lalu memfilter payload menurut tier**, bukan mengandalkan domain ORM; domain `ir.access` tetap melindungi akses ORM/laporan langsung.
- Pembatasan ini menjadi pertahanan kedua setelah `is_admin()` di controller.
- `Docs/QR-NAMLAH.md:176` menyebut "tidak ada backend view" — tetap dipertahankan; kelola dari web app.

---

## 5. Resolver scan terpadu

Buat `namlah_qr/controllers/qr_resolve.py` + helper `services/qr_resolver.dart` di Flutter.

**Input:** teks hasil scan (bisa URL, kode polos, barcode).

| Input contoh | Normalisasi | Hasil |
|---|---|---|
| `https://namlah.lokal.or.id/q/abcd1234ef` | ambil segmen `/q/` → `x_code` | QR + entitas terkait |
| `/q/abcd1234ef`, `abcd1234ef` | Regex `^[a-z0-9]{6,32}$` | sama |
| `https://.../trace/NAM-IDX-2611-0001` | ambil serial → `identity_key` | QR serial/unit + produk + pemilik |
| `SMT-BUDI-1234` | uppercase → `identity_key` | QR identity partner |
| `8998866201234` (EAN/barcode) | lookup `product.product.barcode`/`default_code` | QR produk (atau usulan buat QR baru) |

**Output kontrak (dipakai UI & landing):**

```json
{
  "ok": true,
  "code": "abcd1234ef",
  "identityType": "semut",
  "identityKey": "SMT-BUDI-1234",
  "url": "https://namlah.lokal.or.id/q/abcd1234ef",
  "status": "active",
  "kind": "identity",
  "tier": "ops",
  "title": "Kartu Anggota Namlah",
  "entity": { "semutId": "...", "productId": 0, "serial": "" },
  "actions": ["open_landing", "transactions"]
}
```

`actions` dihitung backend berdasarkan peran pemindai:

| Pemindai | Aksi yang dikirim |
|---|---|
| Admin Institute | `edit`, `open_landing`, `transactions`, `revoke`, `export` |
| Ratu / Agen / Kasir (tier `ops`) | `open_landing`, `transactions`, `scan_identity` |
| Surveyor | `open_landing`, `survey_prefill` (info produk/serial untuk survey) |
| Member / Kurir / peran lain | `open_landing` |
| Tanpa sesi | resolver 403; tetap bisa membuka URL `/q/<kode>` publik |

**Alur scan (berlaku semua peran):**

```text
Beranda/menu QR → tombol "Pindai QR" (mobile_scanner)
  → hasil kasar → qr_resolver Dart → GET /api/qr/resolve?code=...   (butuh sesi)
  → ketemu  → bottom sheet: kartu QR + identitas + aksi sesuai peran:
              admin   [Edit] [Buka landing] [Transaksi] [Cabut permanen] [Export]
              ops     [Buka landing] [Transaksi] [Pindai kartu anggota]
              surveyor[Buka landing] [Isi survey]
              other   [Buka landing]
  → tidak ada → "QR belum terdaftar"; admin mendapat [Daftarkan QR] (prefill),
                peran lain hanya [Buka link]/[Lapor]
  → selesai → log x_namlah.qr.scan source=app_scan + x_scanner_role
              (tidak menaikkan x_scan_count)
```

Scanner yang sudah ada dipakai ulang: ekstrak widget `MobileScanner` dari `trace_screen.dart:794–805` / `barcode_scan_screen.dart:158` ke `widgets/qr_scanner_sheet.dart` agar satu implementasi (flash, izin kamera, error, debounce).

**Perbaikan trace:** `trace_screen.dart:771–781` jangan uppercase sebelum resolver. Jika hasil `/q/<code>` dan bukan unit/carton → buka sheet QR (semua peran) atau landing; admin diarahkan ke tool QR untuk edit. Ini memperbaiki QR identity lowercase yang sekarang rusak.

---

## 6. API — route baru / perubahan

Route mutasi admin tetap `@namlah_route(peran=['member'], scope=['koloni'])` + `is_admin(actor)` → 403. Route `resolve` hanya butuh sesi (semua peran).

| Method & path | Perubahan | Catatan |
|---|---|---|
| `GET /api/qr` | filter tambahan `identityType`, `identityKey`, `ownerSemutId`, `includeRevoked` | khusus admin; `kind`/`status` lama tetap |
| `POST /api/qr` | terima `identityType`, `identityKey`, `taskId`, `partnerId`, `semutId`, `ownerSemutId`, `images[]`, `landingBlocks`, `showTransactions`, `transactionLimit` | validasi kunci unik; identity wajib partner+Semut-ID |
| `PATCH /api/qr/<id>` | field baru sama; `images[]` mendukung replace/urutan; `coverImageId` | `image:''` lama tetap bisa hapus cover; status `revoked` **tidak bisa diubah lagi** |
| `GET /api/qr/resolve?code=` | **baru** | resolver §5; semua peran login; field & `actions` dipotong peran; anonim 403 |
| `GET /api/qr/<id>/transactions?limit=` | **baru** | transaksi **pemilik QR**, tier `ops\|owner\|admin`; `same_colony`/surveyor/anonim → 403; sumber `sale.order` berbasis `x_namlah_semut_id` / `partner_id` |
| `POST /api/qr/<id>/revoke` | **baru** | permanen; tulis `x_revoked_*`; 409 bila sudah revoked; **tidak ada `/activate`** |
| `GET /api/qr/identity/lookup?semutId=` | **baru** | cari QR identity via `_ensure_identity_qr` (tidak auto-buat QR pengganti untuk kode revoked) |
| `GET /api/qr/export?format=csv\|json` | **baru** | dump registry (kode, jenis, kunci, pemilik, status, scan count) untuk backup/database audit; khusus admin |
| `GET /api/qr/categories` | tidak berubah | `qrCount` perbaiki `@api.depends` (`x_namlah_qr_category.py:20–23`) |
| `GET /api/identity/scan/<code>` | payload tambah `transactions` hanya untuk tier `ops\|owner\|admin`; samakan pencatatan scan | klien `scanIdentityCard()` (`checkout_wallet.dart:33–56`) dipakai UI |
| `GET /q/<code>` | tambah seksi transaksi bila `x_show_transactions` & tier berhak; tambah info produk/serial tertaut | tetap noindex/no-store; tamu tidak melihat transaksi |
| `GET /q/<code>/image` | dukung `?imageId=` untuk galeri | `no-store` untuk identity |

**Dart client** (`packages/namlah_shared/lib/src/namlah_api_parts/chatter_auth_qr_trace.dart:149–229`) tambah 5 method: `resolveQrCode`, `fetchQrTransactions`, `revokeQrCode`, `lookupIdentityQr`, `exportQrRegistry`; update `api_contract.dart:849–859`.

### Privasi transaksi (wajib)

- Sumber: **semua** `sale.order` milik pemilik QR (`x_namlah_semut_id = x_owner_semut_id`, fallback `partner_id`), bukan hanya order yang menyertakan produk/serial QR itu.
- Field minimal per baris: `name`, `date_order`, `amount_total` (**nominal penuh**), `state`, dan ringkasan `order_line`.
- Diurutkan terbaru, dibatasi `x_transaction_limit` (maks 20).
- Tier `ops` (kasir/agen/ratu), `owner`, dan `admin` boleh melihat. `public`, `other_colony`, `same_colony`, dan surveyor: **tidak ada** field `transactions` sama sekali (benar-benar tidak dikirim, bukan disamarkan).
- Semua respons melalui `identity_shared.identity_payload()`/`access_tier()` — satu sumber aturan.

---

## 7. Konten landing & transaksi pemilik

Landing `/q/<kode>` dirender bertahap (prioritas konten admin):

1. **Cover + galeri** — `x_image`/`x_image_ids`; fallback `product.product.image_1920` seperti sekarang (`q_landing.py:379–390`).
2. **Judul + deskripsi** — `x_title` + `x_body` (bisa multi-paragraf; tetap plain text aman, tidak HTML mentah). Fallback `description_sale` produk.
3. **Blok opsional** (`x_landing_blocks`): `spec` (tabel nama-nilai), `image` (foto tambahan + caption), `transaction` (ringkasan, hanya jika diizinkan tier).
4. **Harga & CTA** — harga live dari produk; CTA http/https seperti sekarang.
5. **Kartu identitas** — untuk `identity`: kartu ID-1 bertier seperti sekarang; untuk QR lain: kartu diri pen-scan (`q_landing.py:320–336`) tetap ada.
6. **Transaksi pemilik** — judul "Transaksi Terakhir", N baris dengan nominal penuh, tier badge; hanya untuk `ops|owner|admin`.
7. **Footer** wordmark + kode QR + `noindex`.

Batasan baru: galeri maks 8 foto, caption ≤120 char, `x_body` ≤4000 char (tetap), blok maks 20, ukuran upload ≤4,5 MB/foto (validasi `_parse_image` diperluas dari `_IMAGE_RE` di `qr_admin.py:26–27`).

Form `qr_form_screen.dart` perlu: widget galeri upload dengan reorder, toggle "Tampilkan transaksi pemilik", preview landing memakai `webview_flutter` ke URL lokal/preview (atau widget mirror bila backend belum punya route preview).

---

## 8. UI Flutter — perubahan per file

> **Sumber kebenaran: root `apps/`** sesuai keputusan owner. Folder `namlah-work/` tidak disentuh (dibiarkan sebagai arsip).

| File | Perubahan |
|---|---|
| `apps/namlah_app/lib/screens/qr_manager_screen.dart` | (admin) filter `identityType`/`includeRevoked`; label `identity` & status `revoked` yang benar; detail sheet tambah [Buka landing] [Transaksi] [Cabut permanen] [Export CSV]; bulk revoke; tombol scan |
| `apps/namlah_app/lib/screens/beranda_screen.dart` | tile "Pindai QR" untuk **semua peran login** (termasuk surveyor); tile "QR Namlah" tetap `instituteOnly` untuk admin |
| `apps/namlah_app/lib/screens/qr_form_screen.dart` | kind `identity` + pemilih Semut-ID/partner; mode edit QR identity; `ownerSemutId`; product variant/serial picker; galeri foto; blok konten; toggle transaksi; pratinjau landing |
| `apps/namlah_app/lib/widgets/qr_scanner_sheet.dart` | **baru** — scanner bersama (dari `trace_screen.dart`/`barcode_scan_screen.dart`) + debounce + izin kamera |
| `apps/namlah_app/lib/widgets/qr_resolve_sheet.dart` | **baru** — hasil resolver + aksi sesuai peran (admin/ops/surveyor/lainnya) |
| `apps/namlah_app/lib/widgets/qr_landing_preview.dart` | **baru** — pratinjau landing (webview/mirror) |
| `apps/namlah_app/lib/screens/survey_screen.dart` | (surveyor) terima hasil scan QR → prefill barcode/produk/serial lewat aksi `survey_prefill` |
| `apps/namlah_app/lib/screens/trace_screen.dart` | pakai resolver sebelum uppercase; redirect QR non-serial |
| `apps/namlah_app/lib/screens/akun_screen.dart` | tombol "Pindai kartu anggota" untuk role kasir/agen/ratu memakai `scanIdentityCard()` |
| `namlah-odoo-addons/namlah_qr/controllers/qr_admin.py` | route §6 + validasi galeri/blok + revoke permanen |
| `namlah-odoo-addons/namlah_qr/controllers/qr_resolve.py` | **baru** — resolver & pembatas aksi per peran |
| `namlah-odoo-addons/namlah_qr/controllers/q_landing.py` | seksi transaksi & galeri |
| `namlah-odoo-addons/namlah_qr/controllers/identity_shared.py` | `identity_payload()` + transaksi bertier |
| `namlah-odoo-addons/namlah_qr/models/x_namlah_qr.py` | field/konstraint/method §4 |
| `namlah-odoo-addons/namlah_qr/security/ir.access.csv` | aturan record + rapikan ACL (Odoo 20 fork: tanpa `ir.rule`) |
| `namlah-odoo-addons/namlah_qr/migrations/20.0.1.3.0/post-migration.py` | **baru** — backfill identitas & owner, lewati duplikat |

---

## 9. Migrasi & deploy

1. Bump versi `namlah_qr` `20.0.1.2.0` → `20.0.1.3.0` di `__manifest__.py:3` + `Docs/VERSIONS.md:54`.
2. Migration script sudah disediakan di `namlah-odoo-addons/namlah_qr/migrations/20.0.1.3.0/post-migration.py` (dijalankan otomatis oleh Odoo saat update modul ke `20.0.1.3.0`):
   - backfill `x_identity_type`/`x_identity_key`/`x_ref` dari field lama (`semut` ← `x_semut_id`/`x_partner_id`; `product` ← `x_product_id`; `activity` ← `x_task_id`) lewat `_sync_identity_ref()`;
   - backfill `x_owner_partner_id`/`x_owner_semut_id` = partner identity, atau `null` untuk QR produk tanpa pemilik jelas;
   - cek duplikat `(x_identity_type, x_identity_key)` sebelum menulis kunci; kunci duplikat **dilewati** (tetap kosong) — tidak ada auto-merge, admin memilih manual;
   - idempoten: tidak menimpa kunci/jenis/`x_ref` yang sudah terisi; QR `revoked` tidak dihidupkan;
   - `x_image_ids` tidak perlu backfill (cover lama tetap di `x_image`).
   - Catatan Odoo 20 fork: model `ir.rule` tidak tersedia; pembatasan record memakai domain langsung di `security/ir.access.csv`, sehingga file `security/ir.rule.xml` tidak dipakai dan tidak didaftarkan di manifest.
3. Install/update: `-u namlah_qr` (addon baru tidak ada, cukup update), restart service `NamlahOdoo`.
4. Build web dari root: `cd apps/namlah_app && flutter build web --target lib/main.dart --base-href /app/` → salin ke `build/namlah_web`, restart Odoo.
5. Smoke test §10 sebelum release ke produksi; uji dulu di DB uji `namlah_qr_check`.

---

## 10. Rencana tahapan & uji

### Tahapan

| Fase | Isi | Exit criteria |
|---|---|---|
| **P0 — Fondasi** | Field identity key + ref + owner, constraint, domain `ir.access`, `action_revoke` permanen, resolver backend | Unique key jalan; QR identity lama terbaca; non-admin tidak bisa tulis via ORM; status revoked tidak bisa diubah |
| **P1 — Scan semua peran** | Tile "Pindai QR" untuk semua role, resolver Dart, sheet aksi per peran, filter identity/revoked, perbaikan `trace_screen` | Scan `/q/`, `/trace/`, `SMT-`, barcode → sheet benar untuk admin, ops, surveyor, member |
| **P2 — Konten & transaksi** | Galeri, blok, preview, endpoint transaksi semua order, seksi landing | Admin isi foto+deskripsi; transaksi lengkap + nominal hanya di `ops\|owner\|admin` |
| **P3 — ekspor & operasional** | CSV/JSON, bulk revoke, scan kartu anggota kasir, prefill survey, retensi log | Export & audit scan siap dipakai |

### Smoke checklist

- [ ] Admin: daftar menampilkan QR `product`, `activity`, `custom`, `identity`, `revoked` dengan label/status benar.
- [ ] **Semua peran login** (admin, ratu, agen/kasir, kurir, surveyor, member) bisa membuka "Pindai QR"; anonim tidak.
- [ ] Scan stiker `/q/<code>` → sheet menampilkan QR yang sama; aksi sesuai peran (admin/edit+cabut, ops/transaksi, surveyor/isi survey).
- [ ] Scan `/trace/<serial>` → unit/produk; scan `SMT-...` lowercase → identity ketemu (tidak di-uppercase).
- [ ] Scan QR belum terdaftar → admin mendapat form "Daftarkan QR" dengan prefill; peran lain tidak bisa mendaftarkan.
- [x] `GET /api/qr/resolve` dengan anonim → 403; dengan surveyor → 200 tanpa field transaksi (bagian surveyor menyusul).
- [ ] `GET /api/qr/<id>/transactions` → 403 untuk same_colony/surveyor/anonim; `ops|owner|admin` melihat **semua** order pemilik dengan `amount_total`.
- [x] Landing tamu: tidak ada Semut-ID penuh, WA/email/saldo, atau transaksi di HTML (dicek di `/q/e9bzj6pm69`).
- [ ] Tier `same_colony`: lihat nama/koloni/langganan, **tanpa** transaksi.
- [ ] `POST /api/qr` dengan `identityKey` duplikat → 400, bukan dua QR.
- [ ] Revoke → `/q/<code>` 410 **permanen**; tidak ada tombol aktifkan; `PATCH` status dari revoked ditolak; `x_revoked_at` terisi.
- [ ] Galeri 8 foto, caption, urutan, dan cover tampil di landing & export PNG/PDF.
- [x] `flutter analyze` bersih (app + shared); `flutter test` 14/14; `flutter build web --target lib/main.dart --base-href /app/` sukses.
- [x] Deploy produksi: modul `20.0.1.3.0` installed; migration backfill jalan (1 kunci, 1 owner); service `NamlahOdoo` Running.
- [x] Gate anonim: `/api/qr/resolve?code=SMT-TEST` → 403 (bukan 404); `/api/qr`, `/api/qr/<id>/transactions`, `/api/qr/identity/lookup`, `/api/qr/export`, `/api/qr/categories` → 403; `/api/qr/<id>/revoke` GET → 405.
- [x] Landing tamu `/q/e9bzj6pm69` → 200 + `X-Robots-Tag: noindex, nofollow, noarchive, nosnippet`; tanpa Semut-ID/WA/email/saldo/transaksi (cocokan "transaksi" hanya komentar CSS).
- [x] Snapshot DB produksi: `transactionLimit` default 5, `landingBlocks` hadir, `web.base.url` terbaca via `get_str`, URL landing benar.
- [ ] Smoke dengan sesi login per peran (admin/ops/surveyor/member) — butuh kredensial uji dari owner.
- [ ] Regresi endpoint lama `/api/qr*` & `/q/*` dengan sesi login.

---

## 11. Keputusan owner (28 Nov 2026)

| # | Keputusan | Implementasi dalam rencana |
|---|---|---|
| 1 | Sumber kebenaran kode = **root `apps/`** | Semua perubahan Flutter hanya di `apps/`; `namlah-work/` tidak disentuh (§8) |
| 2 | Scan tool untuk **semua peran, termasuk surveyor** | Tile "Pindai QR" untuk semua peran login; aksi dibedakan: admin kelola penuh, ops transaksi, surveyor prefill survey (§5, §8) |
| 3 | Transaksi = **semua** `sale.order` pemilik | Endpoint mengambil semua order, diurutkan + dibatasi N terakhir, bukan filter per produk (§6) |
| 4 | Nominal transaksi **boleh penuh** | `amount_total` dikirim apa adanya untuk tier `ops\|owner\|admin` (§6) |
| 5 | **Revoke permanen** | `action_revoke()` final, tanpa `action_reactivate()` / tanpa route `/activate`; kode lama 410 selamanya (§3, §4, §6) |

**Asumsi yang dipakai (koreksi bila perlu):**

- Surveyor boleh melihat info produk/serial dan mengisi survey dari hasil scan, tetapi **tidak menerima transaksi pemilik** (transaksi tetap hanya `ops|owner|admin`).
- Kartu pengganti bila kartu hilang dibuat sebagai **QR baru dengan `identityKey` baru** (mis. `SMT-XXXX-R2`) dan kode baru; kode lama tidak dihidupkan dan kunci lama tidak dipakai ulang.

---

## 12. Referensi

- [`QR-NAMLAH.md`](QR-NAMLAH.md) — desain QR, tier akses, kartu identitas, batas v1.
- [`menus/qr-namlah.md`](menus/qr-namlah.md) — kontrak 8 route & status pengujian.
- [`layar/qr-form-screen.md`](layar/qr-form-screen.md) — parameter form saat ini.
- [`QR-TRACE.md`](QR-TRACE.md) — serial per unit & ledger.
- [`ARSITEKTUR-NAMLAH-PROJECT.md`](ARSITEKTUR-NAMLAH-PROJECT.md), [`NAMLAH-FIELDS-AUDIT-2026-11-17.md`](NAMLAH-FIELDS-AUDIT-2026-11-17.md) — Semut-ID sebagai identitas aktor.
- `namlah-odoo-addons/namlah_qr/`, `apps/namlah_app/lib/screens/qr_manager_screen.dart`, `qr_form_screen.dart`, `trace_screen.dart`.

---

## 13. Addendum — QR Role ID (ADR-002, 30 Nov 2026)

Menindaklanjuti ADR-002 §4 D7, §5 (`x_namlah.qr`) dan §11.3. Modul `namlah_qr`
naik ke **`20.0.1.4.0`**. Isi §1–§12 di atas tetap berlaku untuk QR Semut-ID,
produk, serial, aktivitas, dan kustom.

**Kontrak model**

- `x_identity_type` bertambah `('role', 'Role ID')`; `x_kind` bertambah varian
  tampilan `identity_role`; field baru `x_role_code` (Char) dan `x_membership_id`
  (Many2one `x_namlah.membership`); `x_ref` bertambah
  `('x_namlah.membership', 'Membership')`. Constraint unik
  `(x_identity_type, x_identity_key)` yang sudah ada **tidak diganti**.
- Kunci kanonik role = `<ROLECODE>@<KOLONICODE>` uppercase, divalidasi regex
  `[A-Z0-9][A-Z0-9_-]*@[A-Z0-9][A-Z0-9_-]*`. `normalize_identity_key()` menerima
  spasi di sekitar `@`; `_sync_identity_ref()` mengisi kunci dari membership
  hanya bila kunci eksplisit kosong (kunci eksplisit tidak ditimpa).
- `@api.model _ensure_role_qr(membership)` → recordset QR role (bisa kosong):
  1. Return kosong bila membership kosong, tidak aktif, kedaluwarsa, atau
     role/koloni tidak lengkap.
  2. Kunci dihitung dari `membership.x_role_code` + `membership.x_koloni_code`.
  3. Idempoten — QR non-`revoked` yang sudah terikat `x_membership_id` dipakai
     ulang; bila kunci sudah dipakai QR aktif lain, QR itu dipakai (tidak ada
     duplikat kunci).
  4. QR `revoked` **tidak pernah** dipakai ulang → return kosong (revoke permanen).
  5. QR baru dibuat dengan `x_kind='identity_role'`, `x_status='active'`,
     `x_ref='x_namlah.membership,<id>'`, **tanpa** `x_semut_id` / `x_partner_id`
     / `x_owner_*` (privacy by design). Pemanggil kanonik adalah
     `action_activate()` setelah approval dan gate fee/course terpenuhi; QR
     role tidak diterbitkan otomatis saat pendaftaran koloni/anggota.

**Scan & privasi**

- `qr_resolve.py`, `identity_shared.py`, `q_landing.py` memeriksa
  `membership.x_status == 'active'`, `x_renewal_state != 'expired'`, dan
  `x_valid_until` masih berlaku. Bila tidak, tier diturunkan ke `public`, aksi
  dibatasi `open_landing` (juga untuk Semut-ID yang discan actor admin), dan
  landing menampilkan "AKSES TIDAK AKTIF".
- Payload role hanya: role, koloni, status/berlaku, dan (untuk
  `owner|ops|admin` dengan membership aktif) `membershipId`/`detailAccess`.
  `semutId`, `ownerSemutId`, nama, kontak, saldo, dan transaksi **tidak pernah**
  dikirim — juga tidak lewat `qr_snapshot()` / fallback snapshot.
- `qr_admin.py` tetap admin-only: `GET/POST/PATCH /api/qr` menerima
  `identityType='role'`; POST/PATCH mewajibkan `membershipId` yang ada dan
  `identityKey` harus sama dengan `<role>@<koloni>` dari membership (atau
  diisi otomatis bila kosong). `GET /api/qr/<id>/transactions` menolak QR role.
  **D7 ditutup di modul `namlah_qr`:** `qr_admin._role_identity_vals()` kini
  memakai `membership_role_access()` dan menolak membership yang tidak
  `active` (`pending`/`rejected`/`blocked`/expired), jadi QR role buatan manual
  tidak bisa diterbitkan sebelum aktivasi. Scan tetap menurunkan tier menjadi
  `public` bila status berubah setelah QR terbit.
- **Semut-ID tunduk pada gate yang sama (audit final ADR-002):** D3 menetapkan
  status aktif membership sebagai syarat Semut-ID **dan** role-ID diakui,
  bukan hanya QR role. `qr_admin._identity_vals()` memanggil
  `_active_semut_membership()` untuk setiap `identityType='semut'` (termasuk
  `kind='identity'` default) pada POST/PATCH: `membershipId` bila dikirim,
  kalau tidak resolusi dari `partnerId`/`semutId` ke membership aktif; keduanya
  divalidasi `membership_role_access()` (status `active`, `x_active`, renewal,
  `x_valid_until`) dan ditolak bila tidak ada/tidak aktif. Field
  `x_membership_id` diisi agar kartu terikat ke membership.
  `_ensure_identity_qr()` (hook `action_activate()`) juga mengembalikan empty
  recordset tanpa membership aktif, tetap idempoten, dan tidak memakai QR
  `revoked`. `identity_shared.ensure_identity()` tidak mengaktifkan kartu tanpa
  membership aktif; `access_tier()`/`semut_access()` menurunkan tier ke `public`
  saat status berubah (scan tidak pernah menaikkan akses). QR
  produk/serial/activity/custom tidak terkena gate ini.

**Uji tanpa DB live**: `python -m py_compile` semua file yang berubah dan
`python -m unittest discover -s namlah-odoo-addons/namlah_qr/tests -p 'test_*.py'`
(normalisasi kunci, tabel keputusan idempotensi, privacy payload, dan pemeriksaan
statis controller). Belum ada perubahan live Odoo/DB dalam addendum ini.
