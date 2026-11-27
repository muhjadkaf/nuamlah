# `KasirContactsScreen` — Doc Layar

> Menu induk: [`../menus/kasir.md`](../menus/kasir.md)
> File UI: `apps/namlah_app/lib/screens/kasir_contacts_screen.dart`
> Status: API lengkap, belum diuji live
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `KasirContactsScreen` |
| File | `apps/namlah_app/lib/screens/kasir_contacts_screen.dart` |
| Menu induk | `Kasir` |
| Dipanggil dari | `apps/namlah_app/lib/screens/kasir_screen.dart:173` (pilih/tambah pembeli); tombol "Pakai" mengembalikan kontak ke halaman kasir |
| Argumen routed | `startWithEditor` (`bool`, default `false`) — langsung membuka dialog tambah kontak bila `true` |

## 2. Tampilan & interaksi

- **Tampilan utama:** AppBar "Kontak Koloni", kolom pencarian nama/WA/alamat (debounce 350 ms), FAB "Tambah kontak", dan kartu daftar kontak dengan penanda "Pembeli saya"/"Kontak koloni" (`kasir_contacts_screen.dart:304-363,401-486`).
- **Aksi pengguna:** tombol cek "Pakai" memilih pembeli; ikon peta mengatur koordinat lewat `KasirLocationPickerScreen`; ikon jam membuka `KasirCustomerHistoryScreen`; ikon pensil membuka dialog edit (hanya bila `contact.canEdit`); tombol muat ulang/pull-to-refresh.
- **Empty/error state:** "Belum ada kontak" dengan ajakan menambah; kegagalan fetch/submit menampilkan pesan ramah `friendlyError` + tombol "Coba lagi"; dialog Simpan dinonaktifkan bila nama kosong atau sedang menyimpan.

## 3. Alur data

```text
KasirContactsScreen._load
  → ApiClient.fetchCashierContacts(query)
  → GET /api/cashier/contacts?q=<query>
  → NamlahKasir.contacts (cashier.py:321)
  → res.partner (pembeli buatan akun sendiri + kontak di bawah partner koloni)

_openEditor (kontak baru)
  → ApiClient.createCashierContact(name, phone, address, latitude?, longitude?)
  → POST /api/cashier/contacts
  → NamlahKasir.create_contact (cashier.py:363)
  → res.partner (type='delivery', x_namlah_partner_kind='buyer')

_openEditor (edit kontak) / _pickLocationFor
  → ApiClient.updateCashierContact(id, field opsional)
  → PUT /api/cashier/contacts/<id>
  → NamlahKasir.update_contact (cashier.py:406)
  → res.partner milik actor (canEdit=true)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/kasir_contacts_screen.dart:60-85,87-268,272-302,365-486` | fetch, dialog tambah/edit, picker, daftar |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/catalog_kasir.dart:255-315`; `packages/namlah_shared/lib/src/api_contract.dart:128-142` | method & payload |
| Route | `GET /api/cashier/contacts` · `POST /api/cashier/contacts` · `PUT /api/cashier/contacts/<id>` | `peran=['member'], scope=['koloni']` + gate role kasir/agen |
| Controller | `namlah-odoo-addons/namlah_api/controllers/cashier.py:321,363,406` | `contacts`, `create_contact`, `update_contact` |
| Model | `res.partner` | `source='own'` dapat diubah; `source='koloni'` baca saja |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `query` | `_search.text.trim()` | tidak | dikirim sebagai `q`; filter nama/telepon/alamat di server |
| `name` | dialog `TextEditingController` | ya | nama kosong menonaktifkan Simpan |
| `phone`, `address` | dialog | tidak | alamat opsional |
| `latitude`, `longitude` | hasil `KasirLocationPickerScreen` (`Navigator.pop<LatLng>`) | tidak | keduanya dikirim berpasangan |
| `id` | `KasirContact.id` | ya (edit) | dipakai pada `PUT /api/cashier/contacts/<id>` |
| `startWithEditor` | argumen konstruktor | tidak | efek hanya saat `initState` |
| `_contacts`, `_loading`, `_error`, `_debounce` | state lokal | — | hasil `friendlyError(e)` ditampilkan di body |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/kasir_contacts_screen.dart:23-51,60-85,87-302` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/catalog_kasir.dart:260-315` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/cashier.py:321,363,406` (cross-check `scripts/api_route_inventory.json`) |
| Smoke test | `2026-11-27 (read-only)` — `GET /api/cashier/contacts` OK (46 endpoint read-only, akun admin). Teruji sebagian; `POST /api/cashier/contacts` dan `PUT /api/cashier/contacts/<id>` belum diuji, begitu pula peran `kasir`/`agen`. |

## 6. Gap & referensi

- Gap/risiko: route `GET/POST /api/cashier/contacts` dan `PUT /api/cashier/contacts/<id>` **sudah ditambahkan 2026-11-27** (`cashier.py:321,363,406`; inventaris route diperbarui). `GET` masuk smoke 2026-11-27 dan OK; **`POST`/`PUT` belum diuji** sehingga alur tambah/edit/koordinat belum boleh dinyatakan lulus. Kontak koloni bersifat baca saja (`canEdit=false`); pengguna tidak boleh mengubahnya lewat dialog maupun picker. Mutasi wajib membawa header klien sesuai kontrak umum.
- Referensi: [`../menus/kasir.md`](../menus/kasir.md), [`../MENU-SMOKE-2026-11-27.md`](../MENU-SMOKE-2026-11-27.md), [`kasir-location-picker-screen.md`](kasir-location-picker-screen.md), [`kasir-customer-history-screen.md`](kasir-customer-history-screen.md).
