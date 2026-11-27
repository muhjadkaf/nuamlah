# `<Nama Menu>` — Arsitektur & Review

> Status: <salah satu label di bawah>
> Review terakhir: <YYYY-MM-DD>
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## Label status (pakai persis)

| Label | Arti |
| --- | --- |
| `API lengkap, belum diuji live` | UI + method klien + route backend ditemukan oleh audit statis; smoke test per role belum tercatat. |
| `API lengkap, teruji live` | Ada bukti smoke test tanggal tertentu di `../MENU-SMOKE-YYYY-MM-DD.md`. |
| `teruji sebagian` | Ada bukti smoke test read-only pada 2026-11-27; endpoint utama/alur write atau role selain admin belum diuji. Bukan klaim alur lengkap lolos. |
| `Bergantung data/role` | Kode ada; perilaku bergantung seed, koloni, atau role tertentu. |
| `Alias menu lain` | Tidak punya layar sendiri; membuka menu lain. |
| `Statis/simulasi` | Tidak memakai Odoo; data lokal atau iframe simulasi. |
| `Gap teridentifikasi` | Ada ketidaksesuaian kode/kontrak yang belum diperbaiki. |

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `<persis seperti di _allActions()>` |
| Kategori | `Niaga` / `Koloni` / `Komunitas` / `Kurasi` / `Akun` |
| Role yang melihat | <daftar role; tulis `semua` bila tanpa pembatas> |
| `instituteOnly` | `ya` / `tidak` |
| Alias | <menu lain bila ini alias> |
| File UI utama | `apps/namlah_app/lib/screens/<file>.dart` |
| Layar turunan | <daftar file + kegunaan singkat> |

## 2. Perilaku semestinya

- **Happy path:** <langkah pengguna dari membuka menu sampai hasil akhir>.
- **Empty state:** <yang tampil bila belum ada data>.
- **Error state:** <pesan/perilaku bila server tidak terjangkau atau ditolak>.
- **Batas kewenangan:** <apa yang tidak boleh dilakukan role ini>.

## 3. Arsitektur (alur data)

```text
UI widget
  → ApiClient.<method>
  → <METHOD> /api/...
  → <controller Odoo + file>
  → <model Odoo / company scope>
  → <layanan eksternal bila ada>
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `...` | widget & state lokal |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/<file>.dart` | method & payload |
| Route | `<METHOD> /api/...` | `peran=[...]`, `scope=[...]` |
| Controller | `namlah-odoo-addons/<modul>/controllers/<file>.py` | guard deny-by-default |
| Model | `<model>` | ACL/company scope |
| Eksternal | <LiveKit/iframe/tidak ada> | bila relevan |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/...` | `<parameter>` | `<field utama>` | `401/403/404` + pesan |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: <...>.
- Parameter `ir.config_parameter`: <nama saja, tanpa nilai>.
- Layanan eksternal: <...>.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `<file:baris>` |
| Route backend | `<file:baris>` |
| Commit terakhir terkait | `<hash>` |
| Smoke test | `<tanggal>` / `belum ada` |

## 7. Gap, risiko & keputusan owner

- Gap: <...>.
- Risiko: <...>.
- Perlu keputusan owner: <... atau `tidak ada`>.

## 8. Checklist smoke test

- [ ] Buka menu sebagai `<role>` → layar tidak error.
- [ ] Empty state tampil bila data kosong.
- [ ] Aksi utama berhasil (<nama aksi>).
- [ ] Origin/role jahat ditolak (`403`).
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- <doc terkait>
- <README modul terkait>
- <ADR/keputusan terkait>
