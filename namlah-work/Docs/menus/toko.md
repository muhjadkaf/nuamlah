# `Toko` — Arsitektur & Review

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
| Label launcher | `Toko` |
| Kategori | `Niaga` |
| Role yang melihat | `ratu`, `admin` |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/toko_screen.dart` |
| Layar turunan | `koloni_switcher_sheet` (pilih koloni untuk Ratu), dialog edit toko, dialog peta lokasi, form tambah UMKM |

## 2. Perilaku semestinya

- **Happy path:** Buka menu → pilih partner toko/UMKM → profil toko tampil → ubah nama/telepon/alamat/jam buka/deskripsi/gambar → simpan → profil dimuat ulang. Ratu/admin juga bisa mendaftarkan UMKM baru dan memperbarui koordinat toko.
- **Empty state:** "Belum ada toko UMKM" dengan tab "Tambah Toko".
- **Error state:** Ratu hanya melihat partner dalam koloninya; admin lintas koloni. Role `umkm` tanpa kuis `/slides/6` ditolak `403` pada mutasi toko.
- **Batas kewenangan:** Ratu tidak boleh menarget partner di koloni lain; admin boleh. `partnerId` dari non-ratu/admin diabaikan dan tetap mengarah ke toko koloni sendiri.

## 3. Arsitektur (alur data)

```text
UI widget (TokoScreen)
  → ApiClient.fetchUmkmPartners
  → GET /api/umkm/partners
  → NamlahUmkm.partner_options + umkm.py
  → res.partner (koloni aktif untuk Ratu, lintas untuk admin)

UI widget (TokoScreen)
  → ApiClient.fetchStore
  → GET /api/umkm/store
  → NamlahUmkm.store_profile + umkm.py
  → res.partner (x_namlah_is_koloni / x_namlah_partner_kind)

UI widget (TokoScreen → Simpan)
  → ApiClient.updateStore
  → POST /api/umkm/store
  → NamlahUmkm.store_update + umkm.py
  → res.partner + attachment gambar

UI widget (TokoScreen → Lokasi)
  → ApiClient.updateStoreLocation
  → POST /api/umkm/store/location
  → NamlahUmkm.store_location + umkm.py
  → res.partner (x_namlah_latitude/longitude)

UI widget (TokoScreen → Tambah Toko)
  → ApiClient.createUmkmStore
  → POST /api/umkm/store/create
  → controller misc.py:498
  → res.partner + membership koloni
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `toko_screen.dart:125,145,155,227,302,383,412` | pilih partner, profil, edit, lokasi, daftar |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/driver_umkm.dart:118-242` | `fetchStore`, `updateStore`, `createUmkmStore`, `updateStoreLocation` |
| Route | `GET /api/umkm/partners`, `GET/POST /api/umkm/store`, `POST /api/umkm/store/location`, `POST /api/umkm/store/create` | `peran=['member']`, `scope=['koloni']` |
| Controller | `umkm.py:139,184,219,350`; `misc.py:498` | guard ratu/admin & onboarding |
| Model | `res.partner` | field `x_namlah_*` toko; `umkm.py:77-107` |
| Eksternal | tidak ada | — |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/umkm/partners` | `koloniCode`, `q` opsional | `partners[]`, `total` | `403` bila bukan ratu/admin |
| `GET /api/umkm/store` | `partnerId` opsional | `store` | `401/403/404` |
| `POST /api/umkm/store` | field toko + `partnerId` opsional | `ok`, `partnerId` | `403` Ratu lintas koloni / onboarding |
| `POST /api/umkm/store/location` | `latitude`, `longitude`, `partnerId` opsional | `ok`, `partnerId` | `400` koordinat tidak valid; `403` scope |
| `POST /api/umkm/store/create` | `businessName`, `phone`, `koloniCode`, alamat, koordinat | `partnerId`, `semutId` | `403` role; `400` koloni invalid |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: `res.partner` bertipe toko koloni/UMKM dengan `x_namlah_koloni_code`, dan akun ratu/admin dengan koloni aktif.
- Parameter `ir.config_parameter`: tidak ada yang perlu disetel khusus untuk profil toko.
- Layanan eksternal: tidak ada. Mutasi API wajib membawa header `X-Namlah-Client` (`_decorators.py:95`).
- Onboarding: role `umkm` wajib lulus kursus `/slides/6` (`umkm.py:190,225,294,341`); ratu/admin dibypass.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `toko_screen.dart:125,145,155,227,302,383,412,651` |
| Klien | `driver_umkm.dart:118-242` |
| Route backend | `umkm.py:139,184,219,350`; `misc.py:498` |
| Commit terakhir terkait | `39ce073` |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: tidak ada route yang hilang untuk alur ratu/admin; hasil bergantung partner yang tersedia dan hak lintas koloni.
- Risiko: Ratu tanpa koloni aktif tidak melihat partner; gambar toko besar dapat gagal diunggah; perubahan lokasi perlu koordinat valid.
- Perlu keputusan owner: tetapkan apakah admin boleh mengubah toko UMKM lintas koloni secara bebas dan batas ukuran gambar toko.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `ratu`/`admin` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (edit profil, simpan lokasi, daftar UMKM).
- [ ] Origin/role jahat ditolak (`403`).
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../JASTIP-NAMLAH-2026-11-17.md`](../JASTIP-NAMLAH-2026-11-17.md)
- [`../API-SESSION-TENANT.md`](../API-SESSION-TENANT.md)
- `namlah-odoo-addons/README.md`
