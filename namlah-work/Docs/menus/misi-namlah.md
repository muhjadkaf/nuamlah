# `Misi Namlah` — Arsitektur & Review

> Status: Gap teridentifikasi (rencana pemisahan, belum diimplementasikan)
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
| Alias | tidak ada — alias lama ke `AktivitasScreen` wajib dihapus |
| File UI utama | `apps/namlah_app/lib/screens/misi_screen.dart` (rencana, belum dibuat) |
| UI saat ini | `aktivitas_screen.dart` lewat `beranda_screen.dart:580-582` (alias yang akan dihapus) |
| Pemilik domain | `namlah_project` (ADR-001), action `action_namlah_missions` |
| Penentu Misi | `x_namlah_role_code` terisi; `x_namlah_plan_code` hanya metadata opsional |

## 2. Perilaku semestinya

- **Happy path (target):** Ratu/admin menetapkan task kepada sebuah role → actor
  dengan role itu membuka `Misi Namlah` → `MisiScreen()` menampilkan task yang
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

## 3. Arsitektur (alur data target)

```text
Ratu/admin (Aktivitas)
  → buat task + tetapkan x_namlah_role_code
  → project.task milik namlah_project

Launcher BerandaScreen('Misi Namlah')
  → Navigator.push(const MisiScreen())      (rencana, belum dibuat)
  → klien endpoint misi khusus              (rencana, belum dibuat)
  → filter roleCode + koloni di server
  → project.task dengan x_namlah_role_code terisi
  → Service API namlah_project + event misi.*
  → hook konsumen (WA/Telegram/audit), bukan override write()

AktivitasScreen                            (tidak dipakai untuk menu ini)
  → route Kanban penugasan Ratu/admin      (bukan pengganti misi)
```

| Komponen | Lokasi | Status |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/misi_screen.dart` | Rencana, belum dibuat |
| Launcher | `beranda_screen.dart:580-582` | Masih alias; wajib diubah di D2 |
| Klien | method misi khusus di `namlah_shared` | Rencana, belum dibuat; cache terpisah |
| Route backend | endpoint misi khusus | Rencana, belum dibuat; inventaris menyusul di D1 |
| Action/menu Odoo | `namlah_project/views/menu_views.xml` (`action_namlah_missions`) | Ada, tetapi domain lama berbasis `plan_code` harus direvisi ke `roleCode` |
| Model | `project.task` (`x_namlah_role_code`, `x_namlah_plan_code`), `x_namlah.event` | Milik `namlah_project` (ADR-001) |
| Eksternal | tidak ada | — |

## 4. Kontrak data ringkas

| Kontrak | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| Daftar misi | `roleCode` dari actor + scope koloni | `missions[]` berisi `roleCode`, `assignee`, `stepCode`, `proof`, `planCode` opsional | `401` sesi, `403` scope/role |
| Detail misi | id/plan opsional | satu misi + tahapan + status proof | `404` tidak ada / di luar koloni |
| Mutasi misi | `stepCode`, `proof`, `assignee` lewat Service API | `ok: true` + event `misi.*` tercatat | `403` role/scope, `409` proof belum penuh |
| Cached data | SharedPreferences khusus misi | penanda \"data tersimpan — bukan data terbaru\" bila stale | — |

Endpoint di atas masih rencana, belum dibuat; jangan memakai route Kanban
`Aktivitas` sebagai pengganti. Penamaan path final dan pendaftaran inventaris
route dilakukan pada Fase D1 sesuai
[`../RENCANA-PEMISAHAN-AKTIVITAS-MISI.md`](../RENCANA-PEMISAHAN-AKTIVITAS-MISI.md).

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
| Alias saat ini | `beranda_screen.dart:580-582` mengarahkan `Misi Namlah` ke `AktivitasScreen` |
| Definisi role | field `x_namlah_role_code` ada di `project.task` dan `res.partner` |
| Domain action lama | `menu_views.xml` masih memakai `x_namlah_plan_code != False` |
| UI misi terpisah | belum ada (`MisiScreen` rencana) |
| Endpoint misi khusus | belum ada; inventaris route belum memuatnya |
| Service API & event | `namlah_project/models/mission_service.py` (pemilik, ADR-001) |
| Commit terakhir terkait | `4b7a144` (grup berkas Aktivitas yang masih dipakai alias) |
| Smoke test | belum ada; bukti `Aktivitas` tidak boleh dipakai untuk menu ini |

## 7. Gap, risiko & keputusan owner

- Gap: launcher masih alias; domain action backend masih berbasis `plan_code`,
  padahal owner menetapkan Misi = penugasan berbasis role.
- Risiko: perubahan pada `AktivitasScreen` masih ikut mengubah perilaku
  `Misi Namlah` sampai alias dihapus.
- Keputusan owner 2026-11-27: alias **dihapus**, Misi = penugasan per role,
  `namlah_project` tetap pemilik tunggal. Lihat
  [`../RENCANA-PEMISAHAN-AKTIVITAS-MISI.md`](../RENCANA-PEMISAHAN-AKTIVITAS-MISI.md).
- Belum diputuskan: menu template project/aktivitas; bila dibuat hasilnya
  mencetak Aktivitas, bukan Misi otomatis.

## 8. Checklist smoke test (target)

- [ ] Launcher `Misi Namlah` membuka `MisiScreen`, bukan `AktivitasScreen`.
- [ ] Daftar hanya berisi task dengan `roleCode` sesuai actor dan koloninya.
- [ ] Detail misi menampilkan `stepCode`, proof, dan `planCode` bila ada.
- [ ] Mutasi lewat Service API menghasilkan event `misi.*` yang terverifikasi.
- [ ] `401`/`403`/`404`/`409` sesuai kontrak; actor tanpa koloni ditolak.
- [ ] Cache misi terpisah dari cache `Aktivitas`.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`aktivitas.md`](aktivitas.md)
- [`../RENCANA-PEMISAHAN-AKTIVITAS-MISI.md`](../RENCANA-PEMISAHAN-AKTIVITAS-MISI.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md)
