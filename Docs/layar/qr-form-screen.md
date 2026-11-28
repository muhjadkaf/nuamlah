# `QrFormScreen` — Doc Layar

> Menu induk: [`../menus/qr-namlah.md`](../menus/qr-namlah.md)
> File UI: `apps/namlah_app/lib/screens/qr_form_screen.dart`
> Status: teruji sebagian (field lama); **implementasi baru — belum diverifikasi** (identity, galeri, blok, toggle transaksi, preview landing; 28 Nov 2026)
> Review terakhir: 2026-11-28

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `QrFormScreen` |
| File | `apps/namlah_app/lib/screens/qr_form_screen.dart` |
| Menu induk | `QR Namlah` (admin, `instituteOnly`) |
| Dipanggil dari | `qr_manager_screen.dart:144` (tambah QR), `qr_manager_screen.dart:149` (edit QR); pop-up kategori di form itself (`:381-414`) |
| Argumen routed | `existing: Map<String, dynamic>?` — `null` = mode tambah; berisi `id`, `code`, `url`, `name`, `kind` (termasuk `identity`), `status` (termasuk `revoked`, hanya dibaca), `categoryId`, `productId`, `productName`, `identityType`, `identityKey`, `ownerSemutId`/`partnerId`, `images[]`, `landingBlocks`, `showTransactions`, `transactionLimit`, `hasImage`, dll. |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppBar` "Tambah QR"/"Edit QR"; pratinjau kartu QR lokal via `renderQrCardPng` dengan `QrCardSpec` (`:110-120,243-266`); seksi `DATA QR` (nama, chip jenis `product`/`activity`/`custom`/**`identity`**, dropdown kategori + tombol tambah kategori, switch status `active`/`draft`); seksi identitas (Semut-ID/partner, kunci identitas, owner); seksi tautan produk/serial opsional; seksi `KONTEN LANDING` (judul, deskripsi, teks tombol, URL tombol); seksi `GAMBAR LANDING` dengan galeri foto (cover, caption, urutan); **blok konten** (`text`/`image`/`spec`/`transaction`); **toggle "Tampilkan transaksi pemilik"** + batas N; dan **pratinjau landing**. URL pratinjau untuk QR baru memakai placeholder `https://namlah.lokal.or.id/q/kodeunik` (`:114-117`). Fitur tebal di atas adalah **implementasi baru — belum diverifikasi**.
- **Aksi pengguna:** ketuk chip jenis, pilih/tambah kategori, cari produk (debounce 380 ms, minimal 2 karakter, `:123-141`), pilih/hapus/urutkan gambar, tambah blok, atur toggle/batas transaksi, buka pratinjau landing, `Buat QR` / `Simpan Perubahan` → `_save()` (`:164-208`); berhasil → `Navigator.pop(true)` sehingga daftar induk dimuat ulang. QR dengan status `revoked` bersifat final: form hanya menampilkan status, tanpa tombol reaktivasi.
- **Empty/error state:** nama kosong → SnackBar "Nama QR wajib diisi."; URL tombol harus diawali `http://` atau `https://` (`:165-174`). Gagal memuat kategori/produk → daftar kosong; gagal menyimpan → SnackBar teks error tanpa awalan `Exception: ` (`:203-207`). Error pembuatan kategori juga ditampilkan tanpa awalan `Exception: ` (`:397-401`).

## 3. Alur data

```text
QrFormScreen._loadCategories
  → ApiClient.fetchQrCategories
  → GET /api/qr/categories
  → NamlahQrApi.list_qr_categories (qr_admin.py:361)
  → x_namlah.qr.category
  → _categories

QrFormScreen._onProductQueryChanged
  → ApiClient.fetchCatalogPage(query: q, limit: 6)
  → GET /api/catalog/products?...
  → katalog controller (catalog.py:229)
  → product.product / submission
  → _productHits

QrFormScreen._quickAddCategory
  → ApiClient.createQrCategory({'name': ...})
  → POST /api/qr/categories
  → NamlahQrApi.create_qr_category (qr_admin.py:370)
  → x_namlah.qr.category

QrFormScreen._save (mode tambah)
  → ApiClient.createQrCode(body)
  → POST /api/qr
  → NamlahQrApi.create_qr (qr_admin.py:201)
  → x_namlah.qr (+ relasi kategori/produk)
  → navigator.pop(true)

QrFormScreen._save (mode edit)
  → ApiClient.updateQrCode(id, body)
  → PATCH /api/qr/<id>
  → NamlahQrApi.update_qr (qr_admin.py:268)
  → x_namlah.qr
  → navigator.pop(true)

Pratinjau kartu: renderQrCardPng / buildQrSheetPdf
  → TANPA ROUTE /api/... (dibuat di perangkat)
  → tanpa controller/model Odoo tambahan

Pratinjau landing (baru, belum diverifikasi)
  → widgets/qr_landing_preview.dart (webview/mirror ke /q/<kode> atau pratinjau lokal)
  → GET /q/<kode> (draft memakai placeholder pada QR baru)
```

Field baru dikirim lewat `POST /api/qr` / `PATCH /api/qr/<id>`: `identityType`,
`identityKey`, `partnerId`/`semutId`, `ownerSemutId`, `productId`/`serial`,
`images[]`, `landingBlocks`, `showTransactions`, `transactionLimit` — divalidasi
backend; kunci identitas duplikat ditolak, status `revoked` tidak bisa diubah.

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/qr_form_screen.dart:55-208,239-537`; `apps/namlah_app/lib/widgets/qr_landing_preview.dart` | Form, pratinjau kartu & landing, validasi lokal; identity/galeri/blok/toggle = implementasi baru, belum diverifikasi |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/chatter_auth_qr_trace.dart:178-215`; `katalog_lanjutan_komunitas.dart:69-126` | 4 method QR + pencarian katalog |
| Route | `GET /api/qr/categories`, `POST /api/qr/categories`, `POST /api/qr`, `PATCH /api/qr/<id>`, `GET /api/catalog/products` | Semua handler QR memanggil `is_admin(actor)` |
| Controller | `namlah-odoo-addons/namlah_qr/controllers/qr_admin.py:201,268,361,370`; `namlah_api/controllers/catalog.py:229` | `instituteOnly` juga dijaga di launcher/induk |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `existing` | argumen dari `qr_manager_screen.dart:149` | tidak | Menentukan mode edit; mengisi controller dan `_categoryId`/`_productId` (`:57-70`) |
| `name`, `kind`, `status`, `categoryId`, `title`, `body`, `ctaLabel`, `ctaUrl`, `productId` | controller/state form (`:26-43,178-188`) | `name` wajib | `categoryId`/`productId` dikirim `0` bila tidak dipilih |
| `image` | `ImagePicker` → base64 JPEG `data:image/jpeg;base64,...` (`:144-153,189-193`) | tidak | `_imageCleared = true` mengirim string kosong untuk menghapus gambar lama (kompatibel mundur) |
| `images[]`, `coverImageId` | galeri `x_namlah.qr.image` (maks 8, caption ≤120 char, ≤4,5 MB/foto) | tidak | Implementasi baru — belum diverifikasi; mendukung replace/urutan |
| `identityType`, `identityKey`, `partnerId`/`semutId`, `ownerSemutId` | pemilih identity (baru) | untuk kind `identity` | Satu entitas satu QR; kunci unik; `revoked` tidak bisa dipakai ulang |
| `landingBlocks` | editor blok `text`/`image`/`spec`/`transaction` (maks 20) | tidak | Implementasi baru — belum diverifikasi; fallback ke `title`/`body` |
| `showTransactions`, `transactionLimit` | toggle + input angka (maks 20) | tidak | Backend tetap memotong sesuai tier; surveyor/same_colony tidak menerima transaksi |
| `q` (pencarian produk) | `_productQuery` (`:123-141`) | tidak | Minimal 2 karakter; `limit: 6` |
| `_previewFuture`, `_effectiveLabel` | `_schedulePreview()` (`:101-120`) | ya | Label diambil dari judul → nama produk → nama QR → "NAMLAH" |
| `_saving`, `_loadingCategories`, `_productSearching` | state lokal (`:45-50`) | ya | Mengontrol spinner dan tombol simpan |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/qr_form_screen.dart:55-208,239-537`; `apps/namlah_app/lib/screens/qr_manager_screen.dart:144-149` |
| Route backend | `namlah-odoo-addons/namlah_qr/controllers/qr_admin.py:201,268,361,370`; `namlah_api/controllers/catalog.py:229` |
| Smoke test | `2026-11-27 (read-only, teruji sebagian)` — `qr/categories`, `qr`, `catalog/products`, dan `identity/card` OK; `POST/PATCH /api/qr*` belum diuji. **Implementasi baru (28 Nov 2026) — belum diverifikasi**: identity, galeri, blok, toggle transaksi, pratinjau landing, dan validasi kunci unik/revoke belum menjalani smoke test. |

## 6. Gap & referensi

- Gap/risiko lama: `GET /api/identity/card` sempat mengembalikan 500 karena field `mobile` tidak tersedia di Odoo 20; **sudah diperbaiki 2026-11-27** dengan guard `_fields` dan diverifikasi 200 pada smoke 2026-11-27 (lihat doc induk). Form ini tidak memanggil `identity/card` secara langsung. Decorator enam route lama di `qr_admin.py:268,348,361,370,395,426` **sudah dirapikan 2026-11-27** menjadi `peran=['member'], scope=['koloni']` (handler tetap `is_admin(actor)`).
- Gap/risiko baru: pratinjau QR baru memakai kode placeholder `kodeunik` karena kode asli dibuat server saat simpan; ukuran upload baru diverifikasi di backend (≤4,5 MB/foto). Form/endpoint identity, galeri, blok, toggle, dan preview masih **belum diverifikasi** secara live.
- Referensi: [`../menus/qr-namlah.md`](../menus/qr-namlah.md), [`../MENU-MATRIX.md`](../MENU-MATRIX.md), [`../QR-NAMLAH.md`](../QR-NAMLAH.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
