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
| Role yang melihat | semua, dengan syarat `identity?.koloniCode == 'mega_lokalkaryabakti'` pada UI; backend membatasi Ratu koloni Mega / admin (admin institute dikecualikan dari cek koloni) |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/mega_screen.dart` |
| Layar turunan | `widgets/product_image.dart` (gambar kandidat), `widgets/empty_state.dart` (error/empty), `widgets/hero_banner.dart` |

## 2. Perilaku semestinya

- **Happy path:** Akun dengan koloni aktif `mega_lokalkaryabakti` melihat submenu `Kurasi Mega` (`akun_screen.dart:274-283`) → `MegaScreen` memanggil `fetchMegaCandidates()` → kandidat dibagi menjadi "Antrean Kurasi" dan "Sudah Tayang" → admin/Ratu menekan tombol pilih/batalkan → `toggleMegaPick(submissionId, active)` menulis `x_namlah.mega.catalog.pick` → daftar dimuat ulang.
- **Empty state:** Antrean kosong → teks "Tidak ada antrean — semua sudah dikurasi."; kandidat tayang kosong → "Belum ada kurasi tayang." (`mega_screen.dart:102-110`).
- **Error state:** Fetch gagal → `EmptyState` berjudul "Kurasi tidak tersedia" dengan tombol Muat ulang (`mega_screen.dart:92-96`); toggle gagal → SnackBar dari `result.error` (`mega_screen.dart:66-70`). Backend mengembalikan `403` "Kurasi Mega hanya untuk Ratu koloni mega_lokalkaryabakti / admin." bila gate tidak terpenuhi, `400` bila `submissionId` tidak valid atau submission tidak `published`.
- **Batas kewenangan:** UI hanya menyembunyikan/menampilkan submenu berdasarkan kode koloni; ia **tidak** memeriksa `roleCode`. Backend `colonies.py:1123-1126,1158-1161` mengizinkan `is_admin(actor)` lintas koloni; selain itu wajib `actor['koloniCode'] == MEGA_CODE` **dan** `is_ratu_or_admin(actor)`. Kandidat yang diambil adalah submission `published` dari koloni selain Mega (`colonies.py:1129-1133`).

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
  → colonies.mega_picks_toggle (colonies.py:1154)
  → x_namlah.mega.catalog.pick.write/create + lampiran gambar produk
  → tidak ada
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `akun_screen.dart:274-283`; `mega_screen.dart:13-71,73-113` | Submenu bersyarat; dua seksi kandidat; `fetchMegaCandidates`/`toggleMegaPick` dipanggil di `:46,63` |
| Klien | `fase2_validasi_kurasi.dart:425-452` | Method klien dan payload; `MegaCandidate.fromJson` untuk daftar |
| Route | `GET /api/koloni/mega-picks`; `POST /api/koloni/mega-picks` | `peran=['member'], scope=['koloni']` di decorator; gate `is_admin` atau Ratu koloni Mega di handler |
| Controller | `colonies.py:1118-1193` | `MEGA_CODE = 'mega_lokalkaryabakti'` di `:27`; kandidat non-Mega yang published |
| Model | `x_namlah.product.submission`, `x_namlah.mega.catalog.pick`, `res.partner`, lampiran gambar | `.sudo()` digunakan untuk pencarian; ACL rinci: `perlu verifikasi` |
| Eksternal | tidak ada | Gambar diambil dari lampiran Odoo via widget `ProductImage` |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/koloni/mega-picks` | sesi Ratu koloni Mega / admin institute | `candidates[]` berisi `submissionId`, `productId`, `name`, `price`, `formattedPrice`, `image`, `storeName`, `sourceKoloniCode`, `curated` | `403` gate koloni/role tidak terpenuhi; `401` tanpa sesi |
| `POST /api/koloni/mega-picks` | `submissionId`, `active` | `id`, `active` (atau `ok: true`) | `400` `submissionId` tidak valid / submission tidak published; `403` gate koloni/role tidak terpenuhi |

## 5. Prasyarat & konfigurasi

- Seed/data minimum: actor dengan `identity.koloniCode == 'mega_lokalkaryabakti'` untuk melihat menu; selain itu actor wajib berrole Ratu koloni Mega untuk lulus backend (admin institute lintas koloni dikecualikan); submission produk berstatus `published` dari koloni anak; `x_namlah.mega.catalog.pick` tersedia.
- Parameter `ir.config_parameter`: tidak ada yang disetel khusus; flag keamanan mutasi umum tetap berlaku (`_decorators.py:91-95`). Kode koloni Mega adalah konstanta `MEGA_CODE` di `colonies.py:27`, bukan parameter.
- Layanan eksternal: tidak ada. Tampilan produk memakai lampiran Odoo; tidak ada katalog pihak ketiga yang dipanggil langsung.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `akun_screen.dart:274-283`; `mega_screen.dart:13-71,73-113` |
| Klien | `fase2_validasi_kurasi.dart:425-452` |
| Route backend | `colonies.py:1118,1153`; konstanta `MEGA_CODE` di `colonies.py:27`; gate di `:1123-1126,1158-1161` |
| Commit terakhir terkait | `4b7a144` (commit terakhir yang menyentuh grup berkas Akun/Kurasi Mega) |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- **RESOLVED 2026-11-27 (keputusan owner):** gate backend sekarang `koloni mega_lokalkaryabakti` + role Ratu/admin. Kedua handler `mega_picks` dan `mega_picks_toggle` (`colonies.py:1123-1126,1158-1161`) mengizinkan `is_admin(actor)` (administrator institute lintas koloni, dikecualikan dari cek koloni); selain itu wajib `actor.get('koloniCode') == MEGA_CODE` **dan** `is_ratu_or_admin(actor)`. Jika tidak, `403` dengan pesan "Kurasi Mega hanya untuk Ratu koloni mega_lokalkaryabakti / admin." Gap UI vs backend dinyatakan selesai; status doc sengaja tidak diubah.
- Sisa catatan: pengguna koloni Mega yang roleCode-nya bukan Ratu/admin tetap melihat menu tetapi ditolak backend dengan `403`. Toggle menulis `x_active` permanen dan dapat mengubah produk yang tayang di katalog Mega. Skrip verifikasi lama `verify_namlah_api.cjs:96-97` masih mengharapkan Ratu lokal (non-Mega) `403` — kini sesuai gate baru untuk non-admin.

## 8. Checklist smoke test

- [ ] Buka `Akun Saya` sebagai akun koloni `mega_lokalkaryabakti` → submenu `Kurasi Mega` tampil; sebagai koloni lain → tidak tampil.
- [ ] Empty state tampil bila antrean atau kurasi tayang kosong.
- [ ] Aksi utama berhasil (pilih kandidat → tayang, batalkan → kembali ke antrean).
- [ ] Origin/role jahat ditolak (`403`), termasuk non-Ratu/admin dan Ratu koloni non-Mega (admin institute tetap diizinkan).
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-WRITE-2026-11-27.md`](../MENU-WRITE-2026-11-27.md) — bukti 2026-11-27: akun `uji_ratu` dari `koloni_kaliwates` ditolak `403` saat membuka Kurasi Mega (gate koloni berfungsi).
- [`../MENU-MATRIX.md`](../MENU-MATRIX.md)
- [`../DASHBOARD-RATU.md`](../DASHBOARD-RATU.md)
- [`../PRODUK-KATALOG-2026-11-16.md`](../PRODUK-KATALOG-2026-11-16.md)
- [`../Perencanaan-Namlah.md`](../Perencanaan-Namlah.md)
- [`../ARSITEKTUR-NAMLAH-PROJECT.md`](../ARSITEKTUR-NAMLAH-PROJECT.md)
- [`../ADR-001-pemilik-modul-project.md`](../ADR-001-pemilik-modul-project.md)
- [`../VERSIONS.md`](../VERSIONS.md)
- `namlah-odoo-addons/README.md`
