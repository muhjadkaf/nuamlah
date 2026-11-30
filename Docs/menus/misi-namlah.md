# `Misi Namlah` — Arsitektur & Review

> Status: API lengkap, teruji live (pemisahan Aktivitas/Misi sudah diterapkan di root)
> Review terakhir: 2026-11-27 (hasil wawancara owner)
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
| Label launcher | `Misi Namlah` |
| Kategori | `Koloni` |
| Role yang melihat | actor dengan `x_namlah_role_code` yang sesuai (kurir, surveyor, driver, kasir, dll.) |
| `instituteOnly` | tidak |
| Alias | tidak ada — alias lama ke `AktivitasScreen` sudah dihapus |
| File UI utama | `apps/namlah_app/lib/screens/misi_screen.dart` (aktif) |
| UI saat ini | `beranda_screen.dart` → `MisiScreen()` (layar sendiri) |
| Pemilik domain | `namlah_project` (ADR-001), action `action_namlah_missions` |
| Penentu Misi | `x_namlah_role_code` terisi; `x_namlah_plan_code` hanya metadata opsional |
| Asal penugasan | Ratu/admin, manual atau dari template jenis misi yang dipilih di tab `Aktivitas` |
| Akses data | lewat tugas aktif atau grant `x_namlah.data_access`; Ratu/admin bypass dengan alasan tercatat; member dapat membatalkan pengajuan `requested` miliknya sendiri |

## 2. Perilaku semestinya

- **Happy path:** Ratu/admin memilih template jenis misi dari tab
  "Template program kerja" di `Aktivitas` (atau membuat task manual) → menetapkan
  `roleCode` dan penerima → actor dengan role itu membuka `Misi Namlah` →
  `MisiScreen()` menampilkan task yang
  `x_namlah_role_code`-nya cocok dalam scope koloni → actor melihat detail,
  `stepCode`, proof, dan `planCode` bila ada → mutasi lewat Service API
  `namlah_project` dan event `misi.*` tercatat.
- **Empty state:** Tidak ada task untuk role/koloni actor → daftar kosong dengan
  tombol muat ulang; misi tidak ditemukan atau di luar koloni → `404`.
- **Error state:** `401` tanpa sesi, `403` actor tanpa koloni atau role tidak
  sesuai, `409` proof wajib belum terpenuhi; error tidak jatuh ke layar
  `Aktivitas`.
- **Batas kewenangan:** Ratu/admin membuat dan menetapkan; actor hanya memproses
  misi yang sesuai `roleCode` dan koloninya. Mutasi wajib melewati Service API
  `namlah_create_mission`, `namlah_assign`, `namlah_set_stage`,
  `namlah_submit_proof`, `namlah_decide_proof`.

## 3. Arsitektur (alur data aktual)

```text
Ratu/admin (tab Template di Aktivitas)
  → pilih template jenis misi dari katalog pusat
  → project.task ber-roleCode milik namlah_project
  → event misi.* tercatat

Ratu/admin (Aktivitas, manual)
  → buat task + tetapkan x_namlah_role_code
  → project.task milik namlah_project

Launcher BerandaScreen('Misi Namlah')
  → Navigator.push(const MisiScreen())      (aktif)
  → klien endpoint misi khusus              (aktif: /api/missions*)
  → filter roleCode + koloni di server
  → project.task dengan x_namlah_role_code terisi
  → Service API namlah_project + event misi.*
  → hook konsumen (WA/Telegram/audit), bukan override write()

AktivitasScreen                            (tidak dipakai untuk menu ini)
  → route Kanban penugasan Ratu/admin      (bukan pengganti misi)
```

| Komponen | Lokasi | Status |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/misi_screen.dart` | Aktif: Kanban tiga status, KPI, chatter, notifikasi, aksi SOP |
| Launcher | `beranda_screen.dart` | `MisiScreen()` langsung (alias dihapus) |
| Klien | `namlah_shared/lib/src/namlah_api_parts/misi.dart` | Aktif; cache terpisah dari Aktivitas |
| Route backend | `/api/missions`, `/api/missions/<id>`, `/api/activity/templates*`, `/api/activity/access*` | Aktif di root; inventory root 281 route/102 file per 30 Nov 2026 (263/282 adalah angka historis) |
| Action/menu Odoo | `namlah_project/views/menu_views.xml` (`action_namlah_missions`) | Domain `x_namlah_role_code != False` |
| Model | `project.task` (`x_namlah_role_code`, `x_namlah_plan_code`), `x_namlah.event` | Milik `namlah_project` (ADR-001) |
| Eksternal | tidak ada | — |

## 4. Kontrak data ringkas

| Kontrak | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| Daftar misi | `roleCode` dari actor + scope koloni | `missions[]` berisi `roleCode`, `assignee`, `stepCode`, `proof`, `planCode` opsional | `401` sesi, `403` scope/role |
| Detail misi | id/plan opsional | satu misi + tahapan + status proof | `404` tidak ada / di luar koloni |
| Mutasi misi | `stepCode`, `proof`, `assignee` lewat Service API | `ok: true` + event `misi.*` tercatat | `403` role/scope, `409` proof belum penuh |
| Akses data | `GET /api/activity/access`, `POST .../request`, `POST .../<id>/grant\|reject\|revoke`, `GET .../check` | `accesses[]`/`access` memuat `partnerId`, `requestedBy`, `grantedBy`, `roleCode`; `check` → `allowed` + sumber `task`/`grant`/`ratu`/`none` | `403` pesan "Ajukan lewat Aktivitas/Misi Namlah.", `400` alasan wajib |
| Cached data | SharedPreferences khusus misi | penanda \"data tersimpan — bukan data terbaru\" bila stale | — |

Endpoint di atas sudah aktif dan terdaftar di inventaris route. Route Kanban
`Aktivitas` tidak dipakai sebagai pengganti. Rincian keputusan ada di
[`../RENCANA-PEMISAHAN-AKTIVITAS-MISI.md`](../RENCANA-PEMISAHAN-AKTIVITAS-MISI.md).

### Tombol **Batalkan** / **Cabut** (status akhir 2026-11-28)

Kedua tombol memanggil endpoint yang sama, `POST /api/activity/access/<id>/revoke`,
tetapi kewenangannya berbeda:

- **Member — Batalkan:** hanya untuk pengajuan berstatus `requested` yang
  `partnerId`-nya sama dengan actor. Alasan wajib; state akhir `revoked` lewat
  `action_cancel()` dan event `data_access.cancelled`. Tidak boleh membatalkan
  grant `granted` milik orang lain.
- **Ratu/admin — Cabut:** untuk akses berstatus `granted`. Alasan wajib; state
  akhir `revoked` lewat `action_revoke()` dan event `data_access.revoked`.
  Pengajuan `requested` milik member diputus lewat `/grant` atau `/reject`,
  bukan lewat `/revoke`.

Tabel daftar dan respons aksi mengirim `partnerId`, `requestedBy`, `grantedBy`,
dan `roleCode` supaya klien dapat membedakan pemohon dan pemutus. Kontrak penuh
ada di [`../SOP-GERAK-DATA.md`](../SOP-GERAK-DATA.md#kontrak-apiactivityaccess)
dan [`../GATE-MATRIX.md`](../GATE-MATRIX.md).

## 5. Prasyarat & konfigurasi

- `project.task` dengan `x_namlah_role_code` terisi; `x_namlah_plan_code`,
  `x_namlah_template_code`, stage `step_code`, dan `required_proof` bersifat
  metadata/lifecycle pendukung.
- Actor dengan koloni aktif dan `x_namlah_role_code` yang menjadi dasar filter.
- Flag keamanan umum `namlah_api` berlaku; tidak ada `ir.config_parameter`
  khusus menu ini.
- Tidak ada kredensial atau layanan eksternal yang disimpan di repo.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| Alias saat ini | tidak ada; launcher langsung membuka `MisiScreen()` |
| Definisi role | field `x_namlah_role_code` ada di `project.task` dan `res.partner` |
| Domain action | `menu_views.xml` memakai `x_namlah_role_code != False` |
| UI misi terpisah | `misi_screen.dart` aktif |
| Endpoint misi khusus | `/api/missions*` aktif; guard memetakan ke `misi-namlah` |
| Service API & event | `namlah_project/models/mission_service.py` (pemilik, ADR-001) |
| Template jenis misi | 39 template aktif, termasuk misi undang Semut ID dan peran kasir/agen |
| Aksi keanggotaan | tombol aksi SOP memanggil `/api/activity/templates/<id>/membership` |
| Audit | `x_namlah.event` dengan `x_type='membership.*'`, dibaca lewat `/audit` |
| Akses record | endpoint `/api/activity/access*` aktif di root; grant tersimpan di `x_namlah.data_access`; event `data_access.cancelled` untuk **Batalkan** member |
| Proof gate | `namlah_project` menolak fold saat `required`/`pending` (`409`); lihat [`../SOP-GERAK-DATA.md`](../SOP-GERAK-DATA.md) |
| Smoke test | 2026-11-27: login OK, katalog/misi/audit `200/ok=true`, negatif `400`/`404` |

## 7. Gap, risiko & keputusan owner

- Selesai: launcher tidak lagi alias; domain action dan daftar misi berbasis
  `x_namlah_role_code`, bukan `plan_code`.
- Catatan terbuka (bukan penghalang): event `misi.*` lama masih dipublish untuk
  task berkode koloni; pemisahan event khusus role belum diubah karena menyentuh
  alur lama. Perlu dicatat saat audit event.
- Keputusan owner 2026-11-27: alias **dihapus**, Misi = penugasan per role,
  `namlah_project` tetap pemilik tunggal. Lihat
  [`../RENCANA-PEMISAHAN-AKTIVITAS-MISI.md`](../RENCANA-PEMISAHAN-AKTIVITAS-MISI.md).
- Selesai di root: katalog template, tab di `Aktivitas`, dan cetakan template
  jenis misi (D1–D2) sudah aktif; `MisiScreen`, `/api/missions*`,
  `/api/activity/templates*`, audit `membership.*`, dan endpoint akses
  `/api/activity/access*` tidak lagi hanya ada di salinan mirror lama
  `namlah-work/` (**riwayat; sudah dihapus 28 Nov 2026**, commit `24f3c7a`;
  sumber sekarang root `namlah-odoo-addons/`).
- Keputusan lanjutan: template diakses lewat tab di `Aktivitas` (bukan menu
  tersendiri), dikelola pusat, dan jenis template menentukan apakah hasilnya
  Aktivitas atau Misi. Misi dari template tetap berbasis `roleCode`.

## 8. Checklist smoke test (target)

- [ ] Launcher `Misi Namlah` membuka `MisiScreen`, bukan `AktivitasScreen`.
- [ ] Daftar hanya berisi task dengan `roleCode` sesuai actor dan koloninya.
- [ ] Detail misi menampilkan `stepCode`, proof, dan `planCode` bila ada.
- [ ] Mutasi lewat Service API menghasilkan event `misi.*` yang terverifikasi.
- [ ] `401`/`403`/`404`/`409` sesuai kontrak; actor tanpa koloni ditolak.
- [ ] Member melihat **Batalkan** hanya pada `requested` milik sendiri; alasan wajib dan event `data_access.cancelled` tercatat.
- [ ] Ratu/admin melihat **Cabut** pada `granted`; alasan wajib dan event `data_access.revoked` tercatat; `requested` diputus lewat **Setujui**/**Tolak**.
- [ ] Cache misi terpisah dari cache `Aktivitas`.
- [ ] Template jenis misi dari tab `Aktivitas` menghasilkan task ber-`roleCode` dan event `misi.*`.
- [ ] Kanban tiga status, KPI, riwayat/audit, dan notifikasi tampil sesuai role/koloni.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../SOP-GERAK-DATA.md`](../SOP-GERAK-DATA.md) — alur tugas aktif, proof, dan akses record
- [`../GATE-MATRIX.md`](../GATE-MATRIX.md)
- [`aktivitas.md`](aktivitas.md)
- [`../RENCANA-PEMISAHAN-AKTIVITAS-MISI.md`](../RENCANA-PEMISAHAN-AKTIVITAS-MISI.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md)
