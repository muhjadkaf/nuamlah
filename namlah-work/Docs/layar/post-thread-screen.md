# `PostThreadScreen` — Doc Layar

> Menu induk: [`../menus/komunitas.md`](../menus/komunitas.md)
> File UI: `apps/namlah_app/lib/screens/post_thread_screen.dart`
> Status: teruji sebagian
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `PostThreadScreen` |
| File | `apps/namlah_app/lib/screens/post_thread_screen.dart` |
| Menu induk | `Komunitas` (tab Forum) |
| Dipanggil dari | `komunitas_native_screen.dart:251`; `komunitas_legacy_screen.dart:216` |
| Argumen routed | `post: ForumPost` — memakai `odooId`, `forumId`, `koloniCode`, `title`, `body`, `author`, `forum`, `createdAt` |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppHeroBanner` "Diskusi"; kartu topik dengan judul tanpa prefiks `[...]`, `stripHtml(post.body)`, avatar inisial, nama penulis, forum, dan `timeAgo` (`:97-135`); hitungan `<n> balasan` (`:137-143`); daftar kartu balasan dengan avatar, penulis, waktu, dan isi (`:155-179`); kolom input "Tulis balasan…" + tombol kirim di bawah (`:183-207`).
- **Aksi pengguna:** ketuk kirim atau `TextInputAction.send` → `_send()` (`:66-88`); tombol `Muat ulang` pada banner error (`:147-151`). Judul balasan dibuat `Re: <judul atau isi>` dengan prefiks `[...]` dihapus dan dipotong 72 karakter (`:71-78`).
- **Empty/error state:** loading awal → `CircularProgressIndicator` (`:145-146`); gagal memuat → "Balasan belum bisa dimuat." + tombol muat ulang (`:147-151`); balasan kosong → "Belum ada balasan. Jadi yang pertama membalas." (`:152-153`); gagal mengirim → SnackBar dari `result.error` atau "Balasan gagal terkirim." (`:82-87`).

## 3. Alur data

```text
_PostThreadScreenState._load
  → ApiClient.fetchPosts(parentId: widget.post.odooId)
  → GET /api/forum/posts?parentId=<id>
  → NamlahApiMisc.forum_posts_list (misc.py:208)
  → forum.post (parent_id, forum_id, tag koloni, state=active)
  → List<ForumPost> → _replies

_PostThreadScreenState._send
  → ApiClient.createPost(body, title, koloniCode, semutId, forumId, parentId)
  → POST /api/forum/posts
  → NamlahApiMisc.forum_posts_create (misc.py:245)
  → forum.post dengan parent_id = post.odooId
  → _load(silent: true) (tanpa spinner)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/post_thread_screen.dart:43-88,107-207` | Topik dari argumen; balasan dari API |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/katalog_lanjutan_komunitas.dart:142-162,183-208` | `fetchPosts`, `createPost` |
| Route | `GET /api/forum/posts`, `POST /api/forum/posts` | `peran=['member'], scope=['koloni']` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/misc.py:208-243,245-292` | `get_actor()` + domain tag koloni |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `post` | argumen pemanggil (`komunitas_native_screen.dart:251`) | ya | Objek `ForumPost`; `odooId` dipakai sebagai `parentId` |
| `body` | `TextEditingController _reply` (`:24,67`) | ya | Dibuang spasi di tepi; kosong tidak mengirim |
| `title` | dibuat dari judul/isi post (`:71-78`) | ya | Maksimal 72 karakter |
| `koloniCode` | `api.identity?.koloniCode ?? widget.post.koloniCode` (`:75`) | ya | Dikirim ke server untuk filter/validasi koloni |
| `semutId` | `api.identity?.semutId ?? ''` (`:76`) | ya | Berasal dari sesi; string kosong bila belum tersedia |
| `forumId`, `parentId` | `widget.post` | ya untuk balasan | `parentId` menghubungkan balasan ke topik |
| `_loading`, `_sending`, `_error`, `_replies` | state lokal (`:25-28`) | ya | Mengatur spinner, disable tombol, dan banner error |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/post_thread_screen.dart:13-88,107-207` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/misc.py:208,245` |
| Smoke test | `2026-11-27 (read-only, teruji sebagian)` — `GET /api/forum/posts` OK; `POST /api/forum/posts` belum diuji |

## 6. Gap & referensi

- Gap/risiko: dua pemanggil masih aktif sekaligus — jalur native (`komunitas_native_screen.dart`) dan legacy (`komunitas_legacy_screen.dart`); doc induk menandai `Gap teridentifikasi` dan menunggu keputusan platform. Setelah balasan berhasil, daftar dimuat ulang senyap tanpa optimistik insert, sehingga balasan muncul setelah respons `GET` berikutnya (`post_thread_screen.dart:82-85`). Konten dibersihkan dengan `stripHtml` di UI; server tetap menyimpan HTML forum.
- Referensi: [`../menus/komunitas.md`](../menus/komunitas.md), [`../MENU-MATRIX.md`](../MENU-MATRIX.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
