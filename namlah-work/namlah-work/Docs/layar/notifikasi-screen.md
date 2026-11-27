# `NotifikasiScreen` — Doc Layar

> Menu induk: [`../menus/akun-saya.md`](../menus/akun-saya.md)
> File UI: `apps/namlah_app/lib/screens/notifikasi_screen.dart`
> Status: teruji sebagian
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `NotifikasiScreen` |
| File | `apps/namlah_app/lib/screens/notifikasi_screen.dart` |
| Menu induk | `Akun Saya` (submenu Notifikasi; juga dipakai lonceng Beranda/customer shell) |
| Dipanggil dari | `akun_screen.dart:219`; `home_shell.dart:53` (`_openNotifikasi`); `customer/customer_shell.dart:57`; `customer/customer_account_screen.dart:97` |
| Argumen routed | `onOpenKomunitas` (`VoidCallback`), `onOpenAktivitas` (`VoidCallback`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** `AppHeroBanner` berjudul `Notifikasi` atau `Notifikasi · <total> baru`, tombol kembali, dan ikon Akun yang memanggil `HomeShellScope.onOpenAkun()` (`notifikasi_screen.dart:83-97`); `RefreshIndicator` berisi enam kartu ringkasan: DM tidak dibaca, Ratu · Validasi produk, Komentar di Artikel, Jejaring Koloni, Kabar Forum, dan tombol `Buka Komunitas` (`:105-186`). Titik merah muncul bila hitungan kanal > 0.
- **Aksi pengguna:** tarik ke bawah untuk muat ulang; ketuk kartu untuk memanggil callback pemanggil; `Tandai semua dibaca` (`_markAll`, `:64-71`) lalu SnackBar "Semua ditandai dibaca."; tombol refresh pada banner error; tombol Akun di hero.
- **Empty/error state:** bila `total == 0` tanpa error → "Semua kabar sudah terbaca." (`:134-138`). Gagal memuat → banner merah "Gagal memuat notifikasi — tarik ke bawah untuk coba lagi." disertai tombol `Coba lagi` (`:108-121`). Loading awal memakai `CircularProgressIndicator` (`:100-101`).

## 3. Alur data

```text
_NotifikasiScreenState._load
  → ApiClient.lastReadTimes
  → TANPA ROUTE /api/... (SharedPreferences lastRead_chat, lastRead_forum, lastRead_article, lastRead_beranda)
  → tanpa controller Odoo
  → tanpa model Odoo; dipakai sebagai query since

_NotifikasiScreenState._load
  → ApiClient.fetchUnread(chatSince, forumSince, articleSince)
  → GET /api/social/unread
  → NamlahSocialApi.unread (social.py:296)
  → x_namlah.chat.message, forum.post, x_namlah.article.comment, x_namlah.koloni.link
  → UnreadCounts → _counts (state lokal)

_NotifikasiScreenState._markAll
  → ApiClient.markAllRead
  → TANPA ROUTE /api/... (SharedPreferences; fase1_parity.dart:80-87)
  → tanpa controller Odoo
  → state lokal penanda dibaca, lalu _load()
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/notifikasi_screen.dart:40-71,100-193` | `_load`, `_markAll`, daftar kartu |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:48-87` | `fetchUnread`, `lastReadTimes`, `markAllRead` |
| Route | `GET /api/social/unread` | `lastReadTimes`/`markAllRead` bukan route; localStorage |
| Controller | `namlah-odoo-addons/namlah_api/controllers/social.py:296-330` | `get_actor()`; `403` bila sesi tidak terhubung |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `onOpenKomunitas` | pemanggil (`home_shell.dart:53`, `akun_screen.dart:219`) | ya | Dipanggil kartu DM, artikel, jejaring, forum, dan tombol Buka Komunitas |
| `onOpenAktivitas` | pemanggil yang sama | ya | Dipanggil kartu "Ratu · Validasi produk" |
| `chatSince`, `forumSince`, `articleSince` | `ApiClient.lastReadTimes()` (`fase1_parity.dart:69-77`) | tidak | Dikirim sebagai query `chat`, `forum`, `article` bila tidak kosong |
| `_counts` | respons `GET /api/social/unread` | ya | `dm`, `forum`, `articleComments`, `pendingLinks`, `total` |
| `_error`, `_loading`, `_marking` | state lokal `notifikasi_screen.dart:22-25` | ya | Mengatur banner error, spinner, dan tombol tandai dibaca |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/notifikasi_screen.dart:11-71,100-193` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/social.py:296` |
| Smoke test | `2026-11-27 (read-only, teruji sebagian)` — `GET /api/social/unread` OK; penandaan dibaca lokal tidak diuji |

## 6. Gap & referensi

- Gap/risiko: penanda "sudah dibaca" hanya disimpan di `SharedPreferences`, tidak tersinkron ke server. Kartu "Ratu · Validasi produk" memakai teks statis, bukan hitungan dari API (`notifikasi_screen.dart:147-154`). Pemanggil customer shell mengganti kedua callback dengan `_notNamlah()`, sehingga kartu tidak membuka komunitas/aktivitas Namlah asli (`customer/customer_shell.dart:57-66`). `pendingLinks` dihitung untuk koloni aktif dengan status `proposed` (`social.py:323-328`).
- Referensi: [`../menus/akun-saya.md`](../menus/akun-saya.md), [`../menus/beranda.md`](../menus/beranda.md), [`../menus/komunitas.md`](../menus/komunitas.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
