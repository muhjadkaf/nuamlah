# `KomunitasLegacyScreen` — Doc Layar

> Menu induk: [`../menus/komunitas.md`](../menus/komunitas.md)
> File UI: `apps/namlah_app/lib/screens/komunitas_legacy_screen.dart`
> Status: Gap teridentifikasi
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `KomunitasLegacyScreen` |
| File | `apps/namlah_app/lib/screens/komunitas_legacy_screen.dart` |
| Menu induk | `Komunitas` |
| Dipanggil dari | tidak ada pemanggil aktif ditemukan di `apps/namlah_app/lib` (perlu verifikasi); hanya tercatat sebagai fallback lama di `../menus/komunitas.md:18,91` dan `../MENU-MATRIX.md:85` |
| Argumen routed | tidak ada |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppHeroBanner` "Komunitas" dengan empat tab: Beranda, Artikel, Diskusi, Pesan; kolom pencarian dan sheet filter (forum/blog/anggota) (`komunitas_legacy_screen.dart:247-327`). Beranda memuat komposer kabar + daftar post; Artikel memuat daftar artikel; Diskusi menampilkan `ChoiceChip` ruang forum; Pesan menampilkan daftar anggota koloni dan `ChatPage` (`komunitas_legacy_screen.dart:329-489,619-859`).
- **Aksi pengguna:** menulis kabar/topik lalu "Kirim"; membuka thread (`PostThreadScreen`) atau artikel (`ArticleScreen`); memilih ruang forum; mencari/filter; memilih anggota untuk membuka percakapan DM dan mengirim pesan.
- **Empty/error state:** "Belum ada kabar"/"Belum ada topik"/"Belum ada anggota koloni lain"/"Belum ada pesan. Sapa lebih dulu 👋"; kegagalan muat memakai pesan generik + "Muat ulang"; pesan DM gagal muncul sebagai SnackBar; polling DM tiap 12 detik bersifat silent bila gagal (`komunitas_legacy_screen.dart:748-763`).

## 3. Alur data

```text
KomunitasLegacyScreen._load (Future.wait)
  → ApiClient.fetchPosts(koloniCode) → GET /api/forum/posts?koloniCode=<code>
    → NamlahMisc.forum_posts_list (misc.py:208) → forum.post
  → ApiClient.fetchArticles() → GET /api/blog/posts
    → NamlahMisc.blog_posts (misc.py:583) → blog.post
  → ApiClient.fetchForumSpaces() → GET /api/forum/spaces
    → NamlahMisc.forum_spaces (misc.py:294) → forum.forum

KomunitasLegacyScreen._loadSpacePosts
  → ApiClient.fetchPosts(forumId) → GET /api/forum/posts?forumId=<id>
  → NamlahMisc.forum_posts_list (misc.py:208) → forum.post

KomunitasLegacyScreen._post
  → ApiClient.createPost(body, koloniCode, semutId, forumId?)
  → POST /api/forum/posts → NamlahMisc.forum_posts_create (misc.py:245) → forum.post

MessagesTab._load
  → ApiClient.fetchContacts(koloniCode) → GET /api/social/contacts?koloniCode=<code>
  → NamlahSocial.contacts (social.py:104) → res.partner

ChatPage._load (polling 12 detik) / _send
  → ApiClient.fetchMessages(koloniCode, partnerId) → GET /api/social/messages?with=<partnerId>&koloniCode=<code>
  → NamlahSocial.messages (social.py:127) → x_namlah.chat.message
  → ApiClient.sendMessage(koloniCode, partnerId, body) → POST /api/social/messages
  → NamlahSocial.messages_post (social.py:161) → x_namlah.chat.message
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/komunitas_legacy_screen.dart:152-245,247-327,329-489,619-859` | empat tab, forum lama, DM lama |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/katalog_lanjutan_komunitas.dart:142-162,164-181,183-208,210-218,236-266,268-290`; `packages/namlah_shared/lib/src/api_contract.dart:217-237` | method forum/blog/social |
| Route | `GET/POST /api/forum/posts` · `GET /api/forum/spaces` · `GET /api/blog/posts` · `GET /api/social/contacts` · `GET/POST /api/social/messages` | `peran=['member'], scope=['koloni']` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/misc.py:208,245,294,583`; `social.py:104,127,161` | forum/blog native website + DM model lama |
| Model | `forum.post`, `forum.forum`, `blog.post`, `res.partner`, `x_namlah.chat.message` | DM lama, bukan `discuss.channel` |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `koloniCode` | `api.identity?.koloniCode` | tidak | dipakai `fetchPosts`, `createPost`, `fetchContacts`, `fetchMessages`, `sendMessage` |
| `forumId` | `_selectedSpaceId` dari `ChoiceChip` | tidak | bila kosong, `fetchPosts` memakai forum default server |
| `body` | `_composer.text.trim()` / `_input.text.trim()` | ya | kabar/topik/DM kosong tidak dikirim |
| `semutId` | `api.identity?.semutId` | ya (create post) | dikirim pada `POST /api/forum/posts` |
| `partnerId` | `SocialContact.partnerId` | ya (DM) | dipakai sebagai parameter `with` |
| `_posts`, `_articles`, `_spaces`, `_spacePosts`, `_contacts`, `_messages` | state lokal | — | `_spacePosts == null` berarti ruang belum dipilih |
| `_tabs`, `_forumFilter`, `_blogFilter`, `_contactFilter`, `_query` | state lokal/pencarian | — | filter dilakukan di klien terhadap hasil fetch |
| timer DM | `Timer.periodic` 12 detik | — | dibatalkan di `dispose()` (`komunitas_legacy_screen.dart:736-746`) |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/komunitas_legacy_screen.dart:15-23,152-245,247-327,619-859` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/katalog_lanjutan_komunitas.dart:142-290` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/misc.py:208,245,294,583`; `social.py:104,127,161` (cross-check `scripts/api_route_inventory.json`) |
| Smoke test | `2026-11-27 (read-only, teruji sebagian)` — `GET /api/forum/posts`, `GET /api/forum/spaces`, `GET /api/blog/posts`, `GET /api/social/contacts` OK; `GET /api/social/messages`, `POST /api/forum/posts`, dan `POST /api/social/messages` belum masuk smoke/ belum diuji write. |

## 6. Gap & referensi

- Gap/risiko: layar ini adalah jalur Komunitas lama (forum + DM `x_namlah.chat.message`) dan tidak ditemukan pemanggil aktif. **Keputusan 2026-11-27: native Discuss kanonik; legacy tidak dipakai.** Jalur embed dan flag `KOMUNITAS_EMBED` juga sudah dihapus dari shell Komunitas (`../menus/komunitas.md`, `../MENU-MATRIX.md`). Jangan menjalankan layar ini bersamaan dengan `komunitas_native_screen.dart`/jalur Discuss. `fetchPosts` dan `fetchArticles` tidak memeriksa `ok`/melempar error, sehingga kegagalan bisa tampil sebagai daftar kosong.
- Referensi: [`../menus/komunitas.md`](../menus/komunitas.md), [`../RTC-DISCUSS-PROPOSAL.md`](../RTC-DISCUSS-PROPOSAL.md), [`../MENU-MATRIX.md`](../MENU-MATRIX.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md), [`discuss-channel-screen.md`](discuss-channel-screen.md).
