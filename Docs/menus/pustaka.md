# `Pustaka` — Arsitektur & Review

> Status: Bergantung data/role
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Pustaka` |
| Kategori | `Komunitas` |
| Role yang melihat | semua (`member`); alat kelola kategori/buku hanya `admin`/`ratu` (`pustaka_screen.dart:95-96`) |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/pustaka_screen.dart` |
| Layar turunan | `PustakaBookScreen` (detail + pembaca), panel kelola kategori/buku di file yang sama (`pustaka_screen.dart:614+`) |

## 2. Perilaku semestinya

- **Happy path:** Pengguna membuka `Pustaka` → daftar kategori & buku terbit dimuat → mencari/filter → membuka detail buku → membuka berkas PDF/EPUB lewat URL same-origin → progres baca tersimpan. Role `admin`/`ratu` melihat tab kelola untuk membuat/mengubah/menghapus buku & kategori serta publish/unpublish.
- **Empty state:** Katalog kosong menampilkan daftar kosong; kegagalan memuat kategori ditelan agar filter tetap opsional (`pustaka_screen.dart:119-121`).
- **Error state:** `fetchPustakaCategories`/`fetchPustakaBooks` melempar `error` dari server bila `ok != true`; `fetchPustakaBook` mengembalikan `null` bila gagal; `savePustakaProgress` mengembalikan string pesan error. Berkas ditolak `403` bila tidak ada hak baca / entitlement unduh.
- **Batas kewenangan:** `member` tidak boleh melihat buku unpublished, mengunduh tanpa entitlement, atau memanggil endpoint kelola. Internal (`admin`/`ratu`) lolos `_can_read` dan entitlement (`api_ebook.py:556-562`).

## 3. Arsitektur (alur data)

```text
UI widget (PustakaScreen / PustakaBookScreen)
  → ApiClient.fetchPustakaCategories / fetchPustakaBooks / fetchPustakaBook
  → GET /api/pustaka/categories
  → GET /api/pustaka/books[?q=&categoryId=&limit=&offset=]
  → GET /api/pustaka/books/<id>
  → namlah_ebook/controllers/api_ebook.py
  → model buku/kategori + aturan hak baca (pustaka_can_download)
  → (berkas) GET /api/pustaka/books/<id>/file?format=pdf|epub → penyimpanan berkas Odoo
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/pustaka_screen.dart:95-96,114-165,399,424,437,614+` | katalog, cover, pembaca, panel kelola |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/pustaka_iot.dart:263-339,341+` | method katalog/progres/kelola + builder URL berkas |
| Route | `GET /api/pustaka/categories` | `peran=['member'], scope=['koloni']`, `api_ebook.py:440` |
| Route | `GET /api/pustaka/books` | `peran=['member'], scope=['koloni']`, `api_ebook.py:461` |
| Route | `GET /api/pustaka/books/<int:book_id>` | `peran=['member'], scope=['koloni']`, `api_ebook.py:493` |
| Route | `GET /api/pustaka/books/<int:book_id>/cover` | `api_ebook.py:513` |
| Route | `GET /api/pustaka/books/<int:book_id>/file` | entitlement gate `api_ebook.py:547-563` |
| Route | `GET /api/pustaka/books/<int:book_id>/file` | Satu-satunya route berkas; memakai `format=pdf|epub`, tanpa endpoint `download` terpisah |
| Route | `POST /api/pustaka/books/<int:book_id>/progress` | `api_ebook.py:585` |
| Route | `POST/PATCH/DELETE /api/pustaka/categories/...`, `POST/PATCH/DELETE /api/pustaka/books/...`, `POST .../publish|unpublish` | `api_ebook.py:749,768,793,806,834,871,882,895` |
| Controller | `namlah-odoo-addons/namlah_ebook/controllers/api_ebook.py:440-895` | guard `_can_read`, `pustaka_can_download` |
| Model | buku/kategori Pustaka + entitlement/progres (`namlah_ebook/models/`) | ACL/company scope |
| Eksternal | tidak ada (berkas dilayani Odoo, same-origin) | cookie sesi mengikuti URL |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/pustaka/categories` | `includeInactive` | `ok`, `categories[]` | `401/403` + `error` |
| `GET /api/pustaka/books` | `q`, `categoryId`, `limit`, `offset`, `includeUnpublished` | `ok`, `books[]`, `total` | `401/403` |
| `GET /api/pustaka/books/<id>` | `book_id` di path | `ok`, `book` (termasuk `fileUrl` bila boleh baca) | `404`, `403` |
| `GET /api/pustaka/books/<id>/file` | `format=pdf|epub` | biner PDF/EPUB inline + header `no-store` | `403` bila tanpa hak/enitlement |
| `GET /api/pustaka/books/<id>/file` | unduh berkas: pakai route yang sama dengan `format` sesuai berkas | biner PDF/EPUB + `Content-Disposition` | `403` bila tanpa entitlement |
| `POST /api/pustaka/books/<id>/progress` | `percent`, `page` | `ok` | `401`, validasi |
| `POST /api/pustaka/categories` | `name`, `sequence`, `active` | `ok`, `id` | `403` bukan internal |
| `PATCH/DELETE /api/pustaka/categories/<id>` | field kategori / id | `ok` | `403`, `404` |
| `POST/PATCH/DELETE /api/pustaka/books/...` | metadata buku | `ok`, `id` | `403` bukan internal |
| `POST /api/pustaka/books/<id>/publish|unpublish` | `book_id` | `ok` | `403` bukan internal |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: kategori aktif, minimal satu buku terbit dengan berkas & sampul; untuk menguji unduh perlu entitlement/struk atau akun internal.
- Parameter `ir.config_parameter`: pengaturan penyimpanan berkas Pustaka (nama saja; nilai tidak dicantumkan di sini).
- Layanan eksternal: tidak ada; berkas disajikan dari Odoo melalui URL same-origin agar cookie sesi ikut.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/pustaka_screen.dart:95-96,114-165,399,424,437,614+` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/pustaka_iot.dart:263-339` |
| Route backend | `namlah-odoo-addons/namlah_ebook/controllers/api_ebook.py:440,461,493,513,547,565,585,749,806,882` |
| Commit terakhir terkait | tidak tersedia (workspace bukan git repo) |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: Controller memiliki route `/api/pustaka/books/<id>/download`, `GET` dan `POST /api/pustaka/books/<id>/reviews`, `/api/pustaka/books/<id>/entitlement`, `/api/pustaka/books/<id>/checkout`, dan `/api/pustaka/my` (`api_ebook.py:565,611,629,656,679,710`) yang **tidak ada** di `scripts/api_route_inventory.json`. Inventaris perlu diperbarui.
- Gap: Klien Flutter belum membungkus method untuk `reviews`, `entitlement`, `checkout`, `/my`, dan `download`; baru builder URL `pustakaFileUrl`/`pustakaCoverUrl` (`pustaka_iot.dart:334-339`). UI belum memanggilnya (`pustaka_screen.dart` hanya memakai katalog, detail, file, progres, kelola).
- Risiko: Tanpa tombol checkout/entitlement di UI, pengguna `member` hanya bisa membaca inline dan akan menerima `403` bila mencoba unduh. Status bergantung seed buku & entitlement.
- Risiko: `includeUnpublished=1` dan endpoint kelola hanya aman bila guard internal konsisten di server; jangan mengandalkan penyembunyian tombol UI saja.
- Perlu keputusan owner: Apakah Pustaka perlu alur checkout/ulasan di aplikasi atau cukup pembaca inline? Perbarui inventaris route setelah keputusan.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `member` → katalog terbit tampil tanpa error.
- [ ] Empty state tampil bila belum ada buku/kategori.
- [ ] Aksi utama berhasil: buka buku → pembaca PDF/EPUB tampil → progres tersimpan.
- [ ] Sebagai `admin`/`ratu` → tab kelola tampil; buat kategori & buku, lalu publish/unpublish.
- [ ] `member` mencoba unduh tanpa entitlement → ditolak (`403`) dengan pesan jelas.
- [ ] Origin/role jahat ditolak (`403`) saat memanggil endpoint kelola.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md) — status Pustaka & catatan entitlement.
- [`../VERSIONS.md`](../VERSIONS.md) — versi modul/compile-time (jangan disalin angkanya ke doc ini).
- `namlah-odoo-addons/namlah_ebook/README.md` — kontrak modul Pustaka.
- `scripts/api_route_inventory.json` — inventaris route yang perlu diselaraskan.
