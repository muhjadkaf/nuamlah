# `Beranda` — Arsitektur & Review

> Status: Bergantung data/role
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## Label status (pakai persis)

| Label | Arti |
| --- | --- |
| `API lengkap, belum diuji live` | UI + method klien + route backend ditemukan oleh audit statis; smoke test per role belum tercatat. |
| `API lengkap, teruji live` | Ada bukti smoke test tanggal tertentu di `../MENU-SMOKE-YYYY-MM-DD.md`. |
| `Bergantung data/role` | Kode ada; perilaku bergantung seed, koloni, atau role tertentu. |
| `Alias menu lain` | Tidak punya layar sendiri; membuka menu lain. |
| `Statis/simulasi` | Tidak memakai Odoo; data lokal atau iframe simulasi. |
| `Gap teridentifikasi` | Ada ketidaksesuaian kode/kontrak yang belum diperbaiki. |

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | Beranda (bukan entri `_allActions()`; merupakan home shell) |
| Kategori | `(home)` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/beranda_screen.dart` |
| Layar turunan | `beranda_notifications_dialog.dart` (pop-up lonceng), `_KpiDetailDialog` di file yang sama (pop-up detail kartu KPI), `notifikasi_screen.dart` (halaman notifikasi terkait dari Akun Saya) |

## 2. Perilaku semestinya

- **Happy path:** Pengguna login → beranda memuat lima kartu KPI (Koloni Terdaftar, Semut Terdaftar, Menunggu Validasi, Order Hari Ini, Tugas Saya) → kartu dapat diketuk untuk membuka pop-up detail → detail diambil dari `/api/kpi/detail`, dengan fallback ke endpoint lama → lonceng di banner menampilkan badge total notifikasi dari `/api/beranda/notifications` → item notifikasi mengarah ke menu tujuan (`aktivitas`, `validasi`, `komunitas`, `kasir`, `ojek`, `peta_trip`, `transportasi`, `ewallet`, `akun`, `checkout`) atau ke rute trip bila `taskId` ada → tombol tandai dibaca memperbarui penanda lokal lalu memuat ulang dialog.
- **Empty state:** Belum ada submission/task/order → angka KPI `0`; tidak ada notifikasi → badge lonceng tidak tampil dan dialog menampilkan daftar kosong; detail KPI dengan `rows` kosong jatuh ke jalur fallback dan ditandai `live: false`.
- **Error state:** `fetchAdminStats()` gagal → fallback menghitung `validasi` dari `fetchSubmissionQueue(status:'pending')` dan `tugas` dari `fetchKanban(koloni)`; keduanya gagal → `0`. `/api/kpi/detail` gagal atau `rows` kosong → `_loadLegacyDetail()` memakai `/api/colonies`, `/api/koloni/members`, antrean submission, `/api/cashier/...`/`fetchStore`, dan Kanban. `/api/beranda/notifications` gagal → fallback `fetchUnread()` ke `/api/social/unread`; badge menjadi `0` bila pembacaan gagal. Semua kegagalan ditelan dengan aman, bukan halaman error.
- **Batas kewenangan:** `/api/admin/stats` hanya untuk Ratu/admin (`peran=['admin','ratu'], scope=['global']`, guard `is_ratu_or_admin`); untuk peran lain klien tidak boleh mengandalkan angka admin dan memakai jalur fallback. Detail KPI bersifat role-aware: Ratu/admin melihat agregat global, anggota biasa melihat agregat koloni/data miliknya (`kpi.py:58-81`). `/api/beranda/pnl` hanya Ratu/Admin/PIC dan Ratu terkunci ke koloninya (`beranda_notifications.py:335-344`).

## 3. Arsitektur (alur data)

```text
UI widget (_KpiRow / BerandaScreen._fetchKpis)
  → ApiClient.fetchAdminStats()
  → GET /api/admin/stats
  → NamlahAdminApi.admin_stats (admin.py:131)
  → res.partner, x_namlah.product.submission, sale.order, project.task
  → tidak ada layanan eksternal

UI widget (ketuk kartu KPI → _KpiDetailDialog._loadDetail)
  → ApiClient.fetchKpiDetail(kind)
  → GET /api/kpi/detail?kind=koloni|semut|validasi|order|tugas
  → NamlahKpi.detail (kpi.py:48)
  → res.partner / x_namlah.product.submission / sale.order / project.task
  → fallback: /api/colonies, /api/koloni/members, /api/cashier/*, /api/koloni/kanban

UI widget (_NotifBell → _refreshNotifCount / showBerandaNotifications)
  → ApiClient.fetchBerandaNotifications(since, chat, forum, article)
  → GET /api/beranda/notifications
  → NamlahBerandaNotifications.notifications (beranda_notifications.py:283)
  → x_namlah.chat.message, discuss.channel/article, project.task, cart lokal, account.move.line
  → fallback: ApiClient.fetchUnread() → GET /api/social/unread (social.py:296)

UI widget (item notifikasi → _openNotifTarget)
  → _open(label menu) / resolveTripShare(taskId)
  → tidak ada route baru; navigasi ke menu existing
  → _allActions() / TripRouteScreen
  → model menu tujuan
  → tidak ada
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `beranda_screen.dart:83-146,171-211,717,936-1154,1701-1742`; `beranda_notifications_dialog.dart:11-125` | KPI, lonceng, target notifikasi, pop-up detail; `lastReadTimes()`/`markAllRead()` adalah state lokal klien, bukan route |
| Klien | `fase1_parity.dart:48,90,226,247,264,370,391,516,533`; `fase2_validasi_kurasi.dart:326`; `katalog_lanjutan_komunitas.dart:293` | `fetchUnread`, `fetchBerandaNotifications`, `fetchAdminStats`, `fetchKpiDetail`, fallback antrean/Kanban |
| Route | `GET /api/admin/stats`, `GET /api/kpi/detail`, `GET /api/beranda/notifications`, `GET /api/social/unread`, `GET /api/products/submissions?scope=queue`, `GET /api/koloni/kanban` | `peran/scope` deklaratif: admin/ratu+global untuk stats; member+koloni untuk sisanya; guard aktif di handler |
| Controller | `admin.py:131-162`; `kpi.py:48-81`; `beranda_notifications.py:283-322`; `social.py:296-304`; `products.py:125-146`; `koloni.py:10` | `namlah_route` menolak route tanpa peran/scope dan memeriksa origin untuk mutasi (`_decorators.py:102-156`) |
| Model | `res.partner`, `x_namlah.product.submission`, `sale.order`, `project.task`, `x_namlah.chat.message`, `discuss.channel`, `x_namlah.article`, `account.move.line` | ACL/company scope per model: `perlu verifikasi` pada `ir.model.access`/`ir.rule` |
| Eksternal | tidak ada | Tidak ada panggilan LiveKit/iframe dari modul Beranda |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/admin/stats` | sesi aktif; tanpa query | `semutTerdaftar`, `menungguValidasi`, `orderHariIni`, `orderNilaiHariIni`, `tugasSaya`, `koloniTerdaftar` | `401/403` sesi/role; klien fallback |
| `GET /api/kpi/detail` | `kind` = `koloni`, `semut`, `validasi`, `order`, `tugas` | `kind`, `value`, `valueSub`, `rows[]` | `400` kind invalid; `401` sesi; `rows` kosong → fallback |
| `GET /api/beranda/notifications` | `since`, `chat`, `forum`, `article` opsional | `sections[]`, `total`, `generatedAt` | `401` sesi; fallback `/api/social/unread` |
| `GET /api/social/unread` | `chat`, `forum`, `article` opsional | `dm`, `forum`, `articleComments`, `pendingLinks`, `total` | `403` sesi tidak terhubung |
| `GET /api/products/submissions` | `scope=queue`, `status=pending` (fallback KPI) | `submissions[]` | `403` bukan ratu/admin; fallback `0` |
| `GET /api/koloni/kanban` | `koloniCode` (fallback KPI/detail) | `phases[]` berisi `tasks[]` | `401/403`; fallback `0`/detail kosong |
| `GET /api/beranda/pnl` | `koloni`, `date_from`, `date_to` opsional | `pnl` | `403` bukan ratu/admin/PIC atau lintas koloni |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: actor dengan sesi Odoo terverifikasi; partner/koloni aktif; submission produk, task, dan order untuk angka tidak nol; notifikasi memerlukan pesan/forum/artikel/faktur sesuai role.
- Parameter `ir.config_parameter`: `namlah.bills.role_accounts` dipakai `_bills()` untuk memetakan role ke akun (`beranda_notifications.py:34-37`); flag `namlah.security.origin_check_enabled` dan `namlah.security.require_client_header` memengaruhi mutasi API (`_decorators.py:91-95`). Nilai tidak dicatat di sini.
- Layanan eksternal: tidak ada. Penanda "sudah dibaca" disimpan lokal di klien (`lastReadTimes()`/`markAllRead()`), bukan endpoint Odoo.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `beranda_screen.dart:83-146,171-211,717-931,936-1154,1701-1742`; `beranda_notifications_dialog.dart:11-125` |
| Klien | `fase1_parity.dart:48,90,370,391`; `fase2_validasi_kurasi.dart:326`; `katalog_lanjutan_komunitas.dart:293` |
| Route backend | `admin.py:131`; `kpi.py:48`; `beranda_notifications.py:283,324`; `social.py:296`; `products.py:125`; `koloni.py:10` |
| Commit terakhir terkait | `4a5dc62` (commit terakhir yang menyentuh grup berkas Beranda) |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: angka KPI belum tentu identik antar role karena jalur utama `/api/admin/stats` hanya untuk Ratu/admin; anggota memakai fallback yang cakupannya lebih sempit. Penanda dibaca tidak tersinkron ke server.
- Risiko: fallback menyembunyikan kegagalan server menjadi angka `0`; `/api/beranda/pnl` sensitif terhadap filter koloni dan tanggal; perubahan config akun dapat mengubah isi seksi `bills` tanpa perubahan UI.
- Perlu keputusan owner: tentukan source-of-truth angka Beranda untuk member (agregat koloni penuh vs data milik sendiri) dan apakah penanda "sudah dibaca" perlu menjadi endpoint server.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `semua role` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (ketuk kartu KPI → detail; ketuk lonceng → dialog; pilih item → menu tujuan; tandai dibaca).
- [ ] Origin/role jahat ditolak (`403`), termasuk `/api/admin/stats` dan `/api/beranda/pnl`.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../BERANDA-KPI-NOTIFIKASI-2026-11-20.md`](../BERANDA-KPI-NOTIFIKASI-2026-11-20.md)
- [`../AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md`](../AKUNTANSI-KEUANGAN-NAMLAH-RANCANGAN-2026-11-20.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/README.md`
