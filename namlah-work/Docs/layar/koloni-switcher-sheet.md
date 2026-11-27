# `KoloniSwitcherSheet` — Doc Layar

> Menu induk: [`../menus/koloni.md`](../menus/koloni.md)
> File UI: `apps/namlah_app/lib/screens/koloni_switcher_sheet.dart`
> Status: Bergantung data/role
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `KoloniSwitcherSheet` |
| File | `apps/namlah_app/lib/screens/koloni_switcher_sheet.dart` |
| Menu induk | `Koloni` (komponen navigasi; juga dipakai submenu "Ganti Koloni" Akun Saya) |
| Dipanggil dari | `apps/namlah_app/lib/screens/akun_screen.dart:483-494` lewat `showModalBottomSheet<ColonyOption>` |
| Argumen routed | `activeKoloniCode` (`String`, kode koloni aktif untuk penanda "AKTIF") |

## 2. Tampilan & interaksi

- **Tampilan utama:** bottom sheet "Ganti Koloni" setinggi 78% layar dengan kolom pencarian "Cari koloni…", jumlah total koloni, dan daftar `ListTile` nama/kode koloni; koloni aktif memakai ikon centang dan chip "AKTIF" (`koloni_switcher_sheet.dart:95-178`).
- **Aksi pengguna:** mengetik query (debounce 350 ms) memuat ulang dari offset 0; scroll mendekati 240 px dari bawah memuat halaman berikutnya; mengetuk koloni mengembalikan `ColonyOption` lewat `Navigator.pop(c)`; tombol "Coba lagi" tersedia saat error.
- **Empty/error state:** spinner saat memuat awal/lanjut; "Tidak ada koloni yang cocok." bila hasil kosong; ikon `cloud_off` + pesan error dari `Exception` (prefix `Exception:` dibuang) bila fetch gagal.

## 3. Alur data

```text
KoloniSwitcherSheet._load / _onQueryChanged / _onScroll
  → ApiClient.fetchColonies(query, offset, limit=50)
  → GET /api/colonies?limit=50&offset=<n>&q=<query>
  → NamlahColonies.colonies (colonies.py:747)
  → res.partner (x_namlah_is_koloni=true, bukan koloni kota/pseudo)

KoloniSwitcherSheet.onTap → Navigator.pop(ColonyOption) → akun_screen.dart:495-504 (tanpa API/Odoo di sheet)
  → ApiClient.joinKoloni(koloniCode) (dipanggil pemanggil, bukan sheet)
  → POST /api/colonies/<code>/join
  → NamlahColonies.colonies_join (colonies.py:792)
  → x_namlah.membership / project.task status pending
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/koloni_switcher_sheet.dart:21-93,95-178` | search, paginasi, pilih koloni |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:296-319` (baca); `:334-356` (`joinKoloni` di pemanggil) | sheet hanya membaca daftar |
| Route | `GET /api/colonies?limit=50&offset=<n>&q=<query>` · `POST /api/colonies/<code>/join` (pemanggil) | `peran=['member'], scope=['koloni']` |
| Controller | `namlah-odoo-addons/namlah_api/controllers/colonies.py:747,792` | daftar dan pengajuan gabung |
| Model | `res.partner`, `x_namlah.membership`, `project.task` | join menunggu persetujuan Ratu tujuan |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `activeKoloniCode` | argumen konstruktor dari `api.identity?.koloniCode` | ya | dipakai untuk penanda "AKTIF", bukan filter server |
| `query` | `_searchController.text` | tidak | dikirim sebagai `q` bila tidak kosong |
| `offset` | `_colonies.length` saat `_load(reset: false)` | tidak | `0` saat reset |
| `limit` | konstanta klien `50` | tidak | server membatasi maksimal 100 |
| `_colonies`, `_total`, `_hasMore` | `ColonyPage` | — | halaman lama digabung saat `reset: false` |
| `_loading`, `_loadingMore`, `_error`, `_debounce` | state lokal | — | `_onScroll` diabaikan bila sedang memuat atau `!_hasMore` |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/koloni_switcher_sheet.dart:10-19,32-93,95-178`; pemanggil `apps/namlah_app/lib/screens/akun_screen.dart:483-505` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/fase1_parity.dart:296-319,334-356` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/colonies.py:747,792` (cross-check `scripts/api_route_inventory.json`) |
| Smoke test | `2026-11-27 (read-only)` — `GET /api/colonies` OK; teruji sebagian untuk daftar. `POST /api/colonies/<code>/join` (pemanggil) belum diuji; hasil bergantung seed koloni & membership. |

## 6. Gap & referensi

- Gap/risiko: komponen ini hanya memilih koloni dan mengembalikan nilai; ia tidak mengganti koloni aktif dengan sendirinya. Penggantian terjadi di pemanggil melalui `joinKoloni` dan dapat berstatus `pending` menunggu Ratu tujuan (`akun_screen.dart:495-504`). Daftar koloni tidak memfilter koloni yang sudah diikuti selain penanda visual "AKTIF". Status `Bergantung data/role` dipilih karena isi daftar dan izin gabung bergantung sesi/seed.
- Referensi: [`../menus/koloni.md`](../menus/koloni.md), [`../menus/akun-saya.md`](../menus/akun-saya.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
