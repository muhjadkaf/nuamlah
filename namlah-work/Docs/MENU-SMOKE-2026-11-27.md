# Smoke Test Menu Namlah — 2026-11-27

> Tanggal: 2026-11-27 (2026-11-27 05:17 UTC)  
> Base URL: `https://app.lokal.or.id` (proxy `/api/` ke Odoo `nml` di `127.0.0.1:8071`)  
> Akun yang dipakai: `admin (role administrator)`  
> Kredensial dibaca dari environment variable dan tidak disimpan di sini.  
> Batasan: hanya akun admin yang diuji. Menu khusus ratu, kasir, surveyor, dan driver belum diuji. Endpoint yang bergantung seed/ID koloni dapat berstatus `DATA` (404). Query read-only `?kind=koloni` dan `?koloniCode=<koloni sesi>` ditambahkan sesuai kontrak endpoint.

## Ringkasan

| Status | Jumlah |
| --- | ---: |
| OK | 46 |
| AKSES | 0 |
| DATA | 0 |
| GAGAL | 0 |
| **Total endpoint** | **46** |

Arti status: `OK` = 2xx dan `ok` bukan false; `AKSES` = 401/403 (perlu role/koloni lain); `DATA` = 404 (perlu seed/ID); `GAGAL` = 5xx atau error lain.

## Hasil endpoint

| Endpoint | HTTP | ok | Ringkasan aman | Status |
| --- | ---: | --- | --- | --- |
| `GET /api/odoo/health` | 200 | true | health.version.server_version_info=6 | OK |
| `GET /api/auth/session` | 200 | true | - | OK |
| `GET /api/auth/identity` | 200 | true | memberships=1, roleCodes=1 | OK |
| `GET /api/admin/stats` | 200 | true | - | OK |
| `GET /api/beranda/notifications` | 200 | true | sections=1 | OK |
| `GET /api/kpi/detail?kind=koloni` | 200 | true | rows=5 | OK |
| `GET /api/catalog/categories` | 200 | true | tree=0 | OK |
| `GET /api/catalog/products?q=kopi` | 200 | true | products=0 | OK |
| `GET /api/colonies` | 200 | true | colonies=1 | OK |
| `GET /api/koloni/kanban?koloniCode=<koloni sesi>` | 200 | true | phases=0, projects=0, tasks=0 | OK |
| `GET /api/koloni/members` | 200 | true | members=3, privilegedRoles=2 | OK |
| `GET /api/koloni/network` | 200 | true | network=1, links=0 | OK |
| `GET /api/koloni/roles` | 200 | true | roles=17 | OK |
| `GET /api/products/submissions` | 200 | true | submissions=0 | OK |
| `GET /api/kurasi/queue` | 200 | true | items=0 | OK |
| `GET /api/activity/koloni` | 200 | true | records=1, elearning=0 | OK |
| `GET /api/tasks/stages` | 200 | true | stages=7 | OK |
| `GET /api/cashier/orders` | 200 | true | orders=0 | OK |
| `GET /api/cashier/contacts` | 200 | true | contacts=0 | OK |
| `GET /api/admin/authenticator/status` | 200 | true | - | OK |
| `GET /api/whatsapp/logs` | 200 | true | logs=0 | OK |
| `GET /api/iot/sites` | 200 | true | sites=0 | OK |
| `GET /api/pustaka/categories` | 200 | true | categories=10 | OK |
| `GET /api/pustaka/books` | 200 | true | books=24 | OK |
| `GET /api/qr/categories` | 200 | true | items=0 | OK |
| `GET /api/qr` | 200 | true | items=0 | OK |
| `GET /api/trace/summary` | 200 | true | - | OK |
| `GET /api/trace/batches` | 200 | true | items=0 | OK |
| `GET /api/trace/units` | 200 | true | items=0 | OK |
| `GET /api/trace/partners` | 200 | true | items=7 | OK |
| `GET /api/wallet` | 200 | true | - | OK |
| `GET /api/wallet/history` | 200 | true | history=0 | OK |
| `GET /api/wallet/topups` | 200 | true | items=0 | OK |
| `GET /api/discuss/channels` | 200 | true | channels=10 | OK |
| `GET /api/blog/posts` | 200 | true | posts=0 | OK |
| `GET /api/forum/spaces` | 200 | true | spaces=1 | OK |
| `GET /api/forum/posts` | 200 | true | posts=0 | OK |
| `GET /api/umkm/map-points` | 200 | true | points=0 | OK |
| `GET /api/partners/locations` | 200 | true | pins=0 | OK |
| `GET /api/transport/profile` | 200 | true | - | OK |
| `GET /api/transport/history` | 200 | true | jobs=0 | OK |
| `GET /api/jastip/public` | 200 | true | groups=0 | OK |
| `GET /api/social/unread` | 200 | true | - | OK |
| `GET /api/cs/contacts` | 200 | true | contacts=1 | OK |
| `GET /api/roles` | 200 | true | memory=0, tasks=0 | OK |
| `GET /api/identity/card` | 200 | true | - | OK |

## Uji origin jahat

`POST /api/auth/login` dengan `Origin: https://jahat.example` (opener tanpa cookie): HTTP **403**, `ok=false` → **OK** (ditolak oleh guard origin).

## Fase 1 Transportasi & Tiket Kereta (2026-11-27)

Smoke read-only setelah modul `namlah_transport` dipasang dan katalog di-seed di DB `nml`. Empat akun uji (`uji_ratu`, `uji_kasir`, `uji_surveyor`, `uji_driver`) masing-masing: login `200`, kelima endpoint `200`, total **26/26 cek OK**. Tidak ada kredensial yang dicetak atau diubah.

| Endpoint | Hasil per akun | Catatan |
| --- | --- | --- |
| `GET /api/transport/routes?mode=all` | 200, `ok=true` | 12 rute |
| `GET /api/transport/routes/<int:route_id>` | 200, `ok=true` | 291 titik polyline datar + atribusi |
| `GET /api/rail/stations?limit=500` | 200, `ok=true` | 465 stasiun GAPEKA 2025 |
| `GET /api/rail/journeys/search?from=JR&to=GMR` | 200, `ok=true` | 16 perjalanan, `disclaimer='ESTIMASI'` |
| `GET /api/transport/reference/sources` | 200, `ok=true` | 3 sumber unik |

Uji negatif: tanpa sesi → **401**; `POST /api/auth/login` dari `Origin: https://jahat.example` → **403**; actor tanpa koloni → **403**; detail rute koloni lain → **404**. Record koloni lain dibuat sementara lalu dihapus; koloni akun uji dipulihkan setelah uji.

## Kesimpulan

Dari 46 endpoint read-only: 46 OK, 0 AKSES, 0 DATA, 0 GAGAL. Tidak ada endpoint dengan status GAGAL. Guard origin menolak permintaan login dari origin jahat. Status AKSES/DATA bukan kegagalan aplikasi, melainkan batas akun dan data uji. Fase 1 Transportasi/Tiket Kereta menambah 26/26 cek OK pada lima endpoint baru.
