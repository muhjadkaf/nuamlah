# `KasirLocationPickerScreen` — Doc Layar

> Menu induk: [`../menus/kasir.md`](../menus/kasir.md)
> File UI: `apps/namlah_app/lib/screens/kasir_location_picker_screen.dart`
> Status: Statis/simulasi
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `KasirLocationPickerScreen` |
| File | `apps/namlah_app/lib/screens/kasir_location_picker_screen.dart` |
| Menu induk | `Kasir` |
| Dipanggil dari | `apps/namlah_app/lib/screens/kasir_contacts_screen.dart:174-181` (dalam dialog tambah/edit) dan `:276-283` (langsung dari kartu kontak) |
| Argumen routed | `initial` (`LatLng?`, titik yang sudah ada), `contactName` (`String`, judul saja) |

## 2. Tampilan & interaksi

- **Tampilan utama:** Scaffold "Atur Lokasi" dengan `NamlahMapView` (tile OpenStreetMap), marker "KORDINAT" pada titik terpilih, dan kartu bawah berisi pesan status serta tombol "Pakai GPS" dan "Simpan Titik" (`kasir_location_picker_screen.dart:99-232`).
- **Aksi pengguna:** mengetuk peta memindahkan pin; "Pakai GPS" meminta izin `locationWhenInUse`, memeriksa layanan lokasi, lalu `Geolocator.getCurrentPosition`; "Simpan Titik" mengembalikan `LatLng` lewat `Navigator.pop(point)`. Peta dibuat ulang saat pusat berubah karena GPS (`ValueKey` pada `:119`).
- **Empty/error state:** bila belum ada titik, tombol Simpan dinonaktifkan dan teks meminta ketukan peta; izin ditolak/GPS mati/gagal membaca posisi memunculkan pesan merah; koordinat ditampilkan hingga enam desimal.

## 3. Alur data

```text
KasirLocationPickerScreen (tanpa API/Odoo di layar ini)
  → sumber data: argumen initial (LatLng? dari kontak), Geolocator (GPS perangkat),
    NamlahMapView / tile OpenStreetMap (peta), state lokal _point
  → Navigator.pop<LatLng>(_point) → kasir_contacts_screen.dart:182-184 / :284-301

Lanjutan di pemanggil (bukan layar ini):
KasirContactsScreen._openEditor / _pickLocationFor
  → ApiClient.createCashierContact / ApiClient.updateCashierContact(latitude, longitude)
  → POST /api/cashier/contacts · PUT /api/cashier/contacts/<id>
  → NamlahKasir.create_contact / update_contact (cashier.py:363,406)
  → res.partner (x_namlah_latitude, x_namlah_longitude)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/kasir_location_picker_screen.dart:32-97,99-232` | tanpa panggilan `ApiClient` langsung |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/catalog_kasir.dart:272-315` | dipanggil pemanggil setelah `pop` |
| Route | `POST /api/cashier/contacts` · `PUT /api/cashier/contacts/<id>` | milik layar induk, bukan picker |
| Controller | `namlah-odoo-addons/namlah_api/controllers/cashier.py:363,406` | menyimpan koordinat ke `res.partner` |
| Model | `res.partner` | `x_namlah_latitude`, `x_namlah_longitude` |
| Eksternal | Tile `https://tile.openstreetmap.org/{z}/{x}/{y}.png` via `NamlahMapView` (`packages/namlah_shared/lib/src/lokal_map_view.dart:6-14`) | bukan Odoo |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `initial` | argumen konstruktor | tidak | titik kontak saat edit; `null` → pusat default `LatLng(-8.172, 113.699)` |
| `contactName` | argumen konstruktor | tidak | hanya subtitle AppBar |
| `_point` | `initial` / ketukan peta / GPS | — | nilai yang dikembalikan ke pemanggil |
| `_initialCenter` | `initial` atau titik GPS | — | menentukan pusat peta & `ValueKey` |
| `_busy`, `_message`, `_messageError` | state lokal | — | pesan izin/GPS ditampilkan di kartu bawah |
| izin lokasi | `Permission.locationWhenInUse.request()` | ya (untuk GPS) | ditolak → pesan, bukan crash |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/kasir_location_picker_screen.dart:10-30,41-97,99-232` |
| Klien | `tidak ada di layar ini`; pemanggil: `packages/namlah_shared/lib/src/namlah_api_parts/catalog_kasir.dart:272-315` |
| Route backend | `tidak ada di layar ini`; tulisan koordinat: `namlah-odoo-addons/namlah_api/controllers/cashier.py:363,406` (cross-check `scripts/api_route_inventory.json`) |
| Smoke test | `belum ada` untuk picker (tanpa API/Odoo); `PUT /api/cashier/contacts/<id>` di pemanggil belum diuji live pada 2026-11-27 |

## 6. Gap & referensi

- Gap/risiko: layar ini hanya memilih titik; koordinat belum tersimpan sampai pemanggil berhasil memanggil `POST`/`PUT` kontak. Peta bergantung jaringan ke tile OpenStreetMap dan izin GPS perangkat; tidak ada fallback peta offline. Status `Statis/simulasi` dipakai karena layar ini tidak memakai Odoo, bukan berarti data GPSnya rekaan.
- Referensi: [`../menus/kasir.md`](../menus/kasir.md), [`kasir-contacts-screen.md`](kasir-contacts-screen.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md).
