# `ArticleScreen` — Doc Layar

> Menu induk: [`../menus/komunitas.md`](../menus/komunitas.md)
> File UI: `apps/namlah_app/lib/screens/article_screen.dart`
> Status: `teruji sebagian`
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `ArticleScreen` |
| File | `apps/namlah_app/lib/screens/article_screen.dart` |
| Menu induk | Komunitas (tab Artikel; bukan Pustaka) |
| Dipanggil dari | `komunitas_native_screen.dart:257-258` (`_openArticle`); `komunitas_legacy_screen.dart:223` |
| Argumen routed | `article: BlogPostSummary` (`article_screen.dart:12-16`), dikirim lewat `Navigator.push` |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppHeroBanner` bertajuk “Artikel” dengan tombol kembali (`article_screen.dart:67-71`), lalu `ListView` berisi nama blog huruf besar, judul, subjudul, baris `author · postDate · visits kunjungan`, pembatas, dan isi artikel sebagai teks polos (`article_screen.dart:93-124`).
- **Aksi pengguna:** tombol kembali di banner; tombol “Muat ulang” pada state gagal (`article_screen.dart:88`).
- **Empty/error state:** `CircularProgressIndicator` saat `_loading`; bila `fetchArticle` mengembalikan `null`, tampil ikon `article_outlined`, pesan “Artikel belum bisa dibuka. Periksa koneksi.”, dan tombol muat ulang (`article_screen.dart:75-92`). Bila detail tersedia tetapi `contentText` kosong, UI jatuh ke `summary.excerpt` (`article_screen.dart:119-122`).

## 3. Alur data

```text
ArticleScreen._load (article_screen.dart:39-51)
  → ApiClient.fetchArticle(widget.article.id)
  → GET /api/blog/posts?id=N
  → NamlahMisc.blog_posts (misc.py:583-605)
  → blog.post
  → BlogPostDetail.fromJson (community.dart:123-133) → _detail → UI
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/article_screen.dart:39-51,67-124` | `initState` memuat detail; fallback ke `BlogPostSummary` untuk judul/meta |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/katalog_lanjutan_komunitas.dart:220-234` | `fetchArticle` mengembalikan `null` bila `ok != true`/`post` bukan map atau exception |
| Route | `GET /api/blog/posts?id=N` | daftar tanpa `id` dipakai tab Artikel; `peran=['member'], scope=['koloni']` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/misc.py:583-605` | `get_actor()` wajib; `404` bila post tidak ada |
| Model | `blog.post` (`misc.py:591,606`); `BlogPostDetail`/`BlogPostSummary` (`community.dart:63-133`) | HTML dibersihkan menjadi teks di `community.dart:135-149` |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `article` | argumen konstruktor | ya | `BlogPostSummary` berisi `id` untuk permintaan detail |
| `article.id` | `widget.article.id` | ya | dikirim sebagai query `?id=` |
| `_detail` | `BlogPostDetail?` | tidak | hasil `fetchArticle`; `null` memicu error state |
| `_loading`, `_error` | state lokal | ya | mengontrol spinner/error UI |
| `_banner` | `BannerCollapseController` | ya | collapse hero banner |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/article_screen.dart:12-16,39-51,67-124` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/katalog_lanjutan_komunitas.dart:220-234` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/misc.py:583`; `scripts/api_route_inventory.json` → `GET /api/blog/posts` |
| Smoke test | `2026-11-27 (read-only)` — `GET /api/blog/posts` OK, `posts=0` (`Docs/MENU-SMOKE-2026-11-27.md:59`) |

## 6. Gap & referensi

- Gap/risiko: controller mengembalikan `title`, `body`, `author`, `createdAt` (`misc.py:596-605`), tetapi `BlogPostDetail.fromJson` membaca `name`, `contentHtml`, `authorName`, `postDate` (`community.dart:123-132`). Tanpa mapping, judul/meta memakai nilai dari `BlogPostSummary` dan isi memakai `excerpt`, bukan `body`. `perlu verifikasi` apakah ada layer konversi lain; smoke hanya menguji daftar kosong, bukan detail artikel. Pustaka memakai model buku/EPUB yang berbeda, jangan disamakan dengan artikel blog ini.
- Referensi: [`../menus/komunitas.md`](../menus/komunitas.md), [`../menus/pustaka.md`](../menus/pustaka.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md), `packages/namlah_shared/lib/src/namlah_api_parts/api_contract.dart:231-232`.
