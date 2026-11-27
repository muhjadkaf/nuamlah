# `Kurasi Mega` — Arsitektur & Review

> Status: Bergantung data/role
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/akun_screen.dart` → submenu `Kurasi Mega`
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
| Label launcher | `Kurasi Mega` (submenu `Akun Saya`, bukan entri `_allActions()`) |
| Kategori | `(submenu Akun)` |
| Role yang melihat | semua, dengan syarat `identity?.koloniCode == 'mega_lokalkaryabakti'` pada UI; backend tetap membatasi Ratu/admin |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/mega_screen.dart` |
| Layar turunan | `widgets/product_image.dart` (gambar kandidat), `widgets/empty_state.dart` (error/empty), `widgets/hero_banner.dart` |

## 2. Perilaku semestinya

- **Happy path:** Akun dengan koloni aktif `mega_lokalkaryabakti` melihat submenu `Kurasi Mega` (`akun_screen.dart:274-283`) → `MegaScreen` memanggil `fetchMegaCandidates()` → kandidat dibagi menjadi "Antrean Kurasi" dan "Sudah Tayang" → admin/Ratu menekan tombol pilih/batalkan → `toggleMegaPick(submissionId, active)` menulis `x_namlah.mega.catalog.pick` → daftar dimuat ulang.
- **Empty state:** Antrean kosong → teks "Tidak ada antrean — semua sudah dikurasi."; kandidat tayang kosong → "Belum ada kurasi tayang." (`mega_screen.dart:102-110`).
- **Error state:** Fetch gagal → `EmptyState` berjudul "Kurasi tidak tersedia" dengan tombol Muat ulang (`mega_screen.dart:92-96`); toggle gagal → SnackBar dari `result.error` (`mega_screen.dart:66-70`). Backend mengembalikan `403` bila bukan Ratu/admin, `400` bila `submissionId` tidak valid atau submission tidak `published`.
- **Batas kewenangan:** UI hanya menyembunyikan/menampilkan submenu berdasarkan kode koloni; ia **tidak** memeriksa `roleCode`. Backend `colonies.py:1123-1124,1156-1157` hanya memanggil `is_ratu_or_admin(actor)` dan tidak memverifikasi bahwa actor benar-benar berkode `mega_lokalkaryabakti`. Kandidat yang diambil adalah submission `published` dari koloni selain Mega (`colonies.py:1126-1130`).

## 3. Arsitektur (alur data)

```text
UI submenu (AkunScreen, syarat koloni Mega)
  → Navigator.push(const MegaScreen())               (akun_screen.dart:274-283)
  → tanpa route tambahan; identitas berasal dari ApiClient.identity

UI widget (MegaScreen._load)
  → ApiClient.fetchMegaCandidates()
  → GET /api/koloni/mega-picks
  → colonies.mega_picks (colonies.py:1118)
  → x_namlah.product.submission (published, x_koloni_code != MEGA_CODE)
    + x_namlah.mega.catalog.pick (x_active) + res.partner (toko)
  → tidak ada layanan eksternal

UI widget (_toggle)
  → ApiClient.toggleMegaPick(submissionId, active)
  → POST /api/koloni/mega-picks
  → colonies.mega_picks_toggle (colonies.py:1151)
  → x_namlah.mega.catalog.pick.write/create + lampiran gambar produk
  → tidak ada
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `akun_screen.dart:274-283`; `mega_screen.dart:13-71,73-113` | Submenu bersyarat; dua seksi kandidat; `fetchMegaCandidates`/`toggleMegaPick` dipanggil di `:46,63` |
| Klien | `fase2_validasi_kurasi.dart:425-452` | Method klien dan payload; `MegaCandidate.fromJson` untuk daftar |
| Route | `GET /api/koloni/mega-picks`; `POST /api/koloni/mega-picks` | `peran=['member'], scope=['koloni']` di decorator; `is_ratu_or_admin` di handler |
| Controller | `colonies.py:1118-1184` | `MEGA_CODE = 'mega_lokalkaryabakti'` di `:27`; kandidat non-Mega yang published |
| Model | `x_namlah.product.submission`, `x_namlah.mega.catalog.pick`, `res.partner`, lampiran gambar | `.sudo()` digunakan untuk pencarian; ACL rinci: `perlu verifikasi` |
| Eksternal | tidak ada | Gambar diambil dari lampiran Odoo via widget `ProductImage` |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/koloni/mega-picks` | sesi Ratu/admin | `candidates[]` berisi `submissionId`, `productId`, `name`, `price`, `formattedPrice`, `image`, `storeName`, `sourceKoloniCode`, `curated` | `403` bukan Ratu/admin; `401` tanpa sesi |
| `POST /api/koloni/mega-picks` | `submissionId`, `active` | `id`, `active` (atau `ok: true`) | `400` `submissionId` tidak valid / submission tidak published; `403` bukan Ratu/admin |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: actor dengan `identity.koloniCode == 'mega_lokalkaryabakti'` untuk melihat menu; actor berrole Ratu/admin untuk lulus backend; submission produk berstatus `published` dari koloni anak; `x_namlah.mega.catalog.pick` tersedia.
- Parameter `ir.config_parameter`: tidak ada yang disetel khusus; flag keamanan mutasi umum tetap berlaku (`_decorators.py:91-95`). Kode koloni Mega adalah konstanta `MEGA_CODE` di `colonies.py:27`, bukan parameter.
- Layanan eksternal: tidak ada. Tampilan produk memakai lampiran Odoo; tidak ada katalog pihak ketiga yang dipanggil langsung.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `akun_screen.dart:274-283`; `mega_screen.dart:13-71,73-113` |
| Klien | `fase2_validasi_kurasi.dart:425-452` |
| Route backend | `colonies.py:1118,1151`; konstanta `MEGA_CODE` di `colonies.py:27` |
| Commit terakhir terkait | `4b7a144` (commit terakhir yang menyentuh grup berkas Akun/Kurasi Mega) |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: UI memakai syarat koloni `mega_lokalkaryabakti`, tetapi backend hanya memeriksa `is_ratu_or_admin(actor)` (`colonies.py:1123-1124,1156-1157`) tanpa membandingkan `actor['koloniCode']` dengan `MEGA_CODE`. Skrip verifikasi lama `verify_namlah_api.cjs:96-97` justru mengharapkan Ratu lokal (non-Mega) mendapat `403`; audit statis terhadap controller saat ini tidak mendukung ekspektasi tersebut.
- Risiko: Ratu/admin koloni lain dapat memanggil `GET/POST /api/koloni/mega-picks` langsung walaupun menu disembunyikan. Sebaliknya, pengguna koloni Mega yang roleCode-nya bukan Ratu/admin melihat menu tetapi akan ditolak backend dengan `403`. Toggle menulis `x_active` permanen dan dapat mengubah produk yang tayang di katalog Mega.
- Perlu keputusan owner: mana yang menjadi source-of-truth — kode koloni Mega di UI atau role Ratu/admin di backend. Disarankan menambahkan pemeriksaan `actor['koloniCode'] == MEGA_CODE` di kedua handler bila hanya Ratu Mega yang boleh kurasi, lalu menyelaraskan `verify_namlah_api.cjs`.

## 8. Checklist smoke test

- [ ] Buka `Akun Saya` sebagai akun koloni `mega_lokalkaryabakti` → submenu `Kurasi Mega` tampil; sebagai koloni lain → tidak tampil.
- [ ] Empty state tampil bila antrean atau kurasi tayang kosong.
- [ ] Aksi utama berhasil (pilih kandidat → tayang, batalkan → kembali ke antrean).
- [ ] Origin/role jahat ditolak (`403`), termasuk non-Ratu/admin dan Ratu koloni non-Mega bila keputusan owner memperketat backend.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../DASHBOARD-RATU.md`](../DASHBOARD-RATU.md)
- [`../PRODUK-KATALOG-2026-11-16.md`](../PRODUK-KATALOG-2026-11-16.md)
- [`../Perencanaan-Namlah.md`](../Perencanaan-Namlah.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/README.md`
