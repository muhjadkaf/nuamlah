# `Jejaring Koloni` — Arsitektur & Review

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
| Label launcher | `Jejaring Koloni` |
| Kategori | `Koloni` |
| Role yang melihat | `ratu`, `admin` (`beranda_screen.dart:382-387`) |
| `instituteOnly` | tidak |
| Alias | tidak ada (juga dapat dibuka dari submenu Akun Saya) |
| File UI utama | `apps/namlah_app/lib/screens/network_screen.dart` |
| Layar turunan | `create_koloni_screen.dart` (membuat koloni calon mitra dari dialog pengajuan) |

## 2. Perilaku semestinya

- **Happy path:** Ratu/admin membuka menu → daftar node koloni dan keterkaitan dimuat dari `GET /api/koloni/network` → Ratu mencari koloni tujuan, menulis pesan, lalu mengajukan aliansi → baris berstatus `proposed` muncul pada koloni tujuan → Ratu koloni tujuan menyetujui atau menolak; pengusul dapat membatalkan → daftar dimuat ulang.
- **Empty state:** Tidak ada koloni lain → dialog pengajuan menampilkan pesan "Belum ada koloni lain yang bisa menjadi mitra aliansi." (`network_screen.dart:118-120`); belum ada link → daftar keterkaitan kosong.
- **Error state:** `friendlyError(e)` ditampilkan saat fetch gagal; aksi propose/review gagal → SnackBar berisi `result.error` (`network_screen.dart:78-99,211-214`). Backend mengembalikan `403` untuk bukan Ratu/admin, `404` bila koloni target tidak ada, `400` bila menautkan koloni ke dirinya sendiri, dan `403` bila Ratu mencoba menyetujui link yang bukan milik koloninya (`colonies.py:1043-1106`).
- **Batas kewenangan:** UI menguji `_isManager` dari `identity.roleCode` (`network_screen.dart:34-38`) dan backend memanggil `is_ratu_or_admin(actor)` pada ketiga handler (`colonies.py:990,1043,1085`). Hanya koloni tujuan yang boleh `approve`, hanya pengusul yang boleh `withdraw` (`colonies.py:1102-1106`). Mega otomatis dianggap `linked` (`colonies.py:1027-1028`).

## 3. Arsitektur (alur data)

> ADR-002 §11.1 (30 Nov 2026): `res.partner` di alur bawah adalah mirror
> komersial; unit koloni = `hr.department` + `x_namlah_koloni_code` + membership
> `active`. `POST /api/koloni/create` membuat department `draft` + membership
> `pending`; founder **belum** berstatus `ratu` sebelum approval admin Namlah.

```text
UI widget (NetworkScreen._load)
  → ApiClient.fetchNetwork()
  → GET /api/koloni/network
  → NamlahColonies.network (colonies.py:987)
  → res.partner (x_namlah_is_koloni) + x_namlah.koloni.link
  → tidak ada layanan eksternal

UI widget (dialog "Ajukan Aliansi")
  → ApiClient.proposeLink(toKoloniCode, message)
  → POST /api/koloni/network
  → colonies.network_propose (colonies.py:1040)
  → x_namlah.koloni.link.create(x_status='proposed')
  → tidak ada

UI widget (tombol Setujui/Tolak/Batalkan)
  → ApiClient.reviewKoloniLink(linkId, action)
  → PATCH /api/koloni/network/<linkId>
  → colonies.network_review (colonies.py:1082)
  → x_namlah.koloni.link.write(x_status)
  → tidak ada

UI widget (tombol "Buat koloni baru" di dialog)
  → ApiClient.createKoloni(...) lewat CreateKoloniScreen(selectionMode: true)
  → POST /api/koloni/create
  → semut.koloni_create (semut.py:370)
  → res.partner + res.users + x_namlah.membership
  → OTP email bersifat opsional/non-fatal
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `network_screen.dart:34-44,65-100,116-215`; `beranda_screen.dart:382-387,638-639` | Manager check, filter lokal, dialog propose, review |
| Klien | `fase2_validasi_kurasi.dart:366-423`; `fase2_validasi_kurasi.dart:454-489` | `fetchNetwork`, `proposeLink`, `reviewKoloniLink`, `createKoloni` |
| Route | `GET /api/koloni/network`; `POST /api/koloni/network`; `PATCH /api/koloni/network/<id>`; `POST /api/koloni/create` | `peran=['member'], scope=['koloni']` untuk jejaring; `peran=['ratu','admin']` untuk create; guard di handler |
| Controller | `colonies.py:987-1115`; `semut.py:370-484` | `is_ratu_or_admin` + validasi kepemilikan link |
| Model | `res.partner`, `x_namlah.koloni.link`, `x_namlah.membership`, `res.users` | ACL/company scope rinci: `perlu verifikasi` |
| Eksternal | tidak ada | Pesan aliansi disimpan di `x_message`, bukan layanan chat luar |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/koloni/network` | `offset`, `limit`, `q` opsional | `me`, `network[]`, `links[]` | `403` bukan ratu/admin |
| `POST /api/koloni/network` | `to`, `message` (maks. 500 karakter di server) | `id` link baru atau link existing (dedup) | `400` target kosong/sama; `403` role; `404` target tidak ada |
| `PATCH /api/koloni/network/<id>` | `action` = `approve`/`reject`/`withdraw`, `reason` opsional | `ok: true` | `400` action invalid; `403` role/kepemilikan; `404` link tidak ada |
| `POST /api/koloni/create` | `founderName`, `founderPhone`, `koloniName`, `kecamatan`, `password`, `founderEmail` opsional | `koloniCode`, `portalLogin`, `semutId`, `membershipId` + status `pending`/`approvalRequired` (bukan bukti role `ratu` aktif — ADR-002 §11.1) | `400` validasi; `403` role; `429` terlalu banyak percobaan |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: minimal dua unit koloni (`hr.department` + `x_namlah_koloni_code`, partner koloni sebagai mirror) dengan membership `active`, actor Ratu/admin dengan koloni aktif, serta akses tulis ke `x_namlah.koloni.link` (ADR-002 §11.1).
- Parameter `ir.config_parameter`: tidak ada yang khusus; flag keamanan mutasi `namlah.security.origin_check_enabled` dan `namlah.security.require_client_header` berlaku umum (`_decorators.py:91-95`).
- Layanan eksternal: tidak ada. Email OTP hanya dipakai jalur `createKoloni` bila `founderEmail` diisi (`semut.py:468-473`).

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `network_screen.dart:34-44,65-100,116-215`; `beranda_screen.dart:382-387` |
| Klien | `fase2_validasi_kurasi.dart:366-423,454-489` |
| Route backend | `colonies.py:987,1040,1082`; `semut.py:370` |
| Inventaris route | `scripts/api_route_inventory.json` memuat 3 entri `/api/koloni/network` (GET, POST, PATCH) |
| Commit terakhir terkait | `4b7a144` (commit terakhir yang menyentuh grup berkas Jejaring Koloni) |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: status bergantung pada seed koloni dan status link; tanpa koloni tujuan, alur utama tidak bisa diuji. Dekorator memakai `peran=['member']`, sehingga keamanan bergantung sepenuhnya pada guard `is_ratu_or_admin` di handler.
- Risiko: dedup link mengembalikan link lama apa pun statusnya (`proposed`/`approved`/`rejected`) tanpa pesan baru (`colonies.py:1059-1066`), sehingga pesan revisi tidak tersimpan. Ratu tidak dapat menyetujui link yang dikirimnya sendiri (`colonies.py:1103-1104`) — ini disengaja sebagai kontrol dua pihak.
- Perlu keputusan owner: apakah link `rejected` boleh diajukan ulang dengan pesan baru, dan apakah Ratu Mega perlu perlakuan aliansi khusus.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `ratu` dan `admin` → daftar koloni/link tampil tanpa error.
- [ ] Empty state tampil bila belum ada koloni lain atau link.
- [ ] Aksi utama berhasil (ajukan aliansi, setujui sebagai koloni tujuan, tolak, batalkan sebagai pengusul).
- [ ] Origin/role jahat ditolak (`403`), termasuk anggota biasa dan Ratu yang menyetujui link koloni lain.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../DASHBOARD-RATU.md`](../DASHBOARD-RATU.md)
- [`../Perencanaan-Namlah.md`](../Perencanaan-Namlah.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/README.md`
