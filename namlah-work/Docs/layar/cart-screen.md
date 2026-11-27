# `CartScreen` — Doc Layar

> Menu induk: [`../menus/katalog-koloni.md`](../menus/katalog-koloni.md)
> File UI: `apps/namlah_app/lib/screens/cart_screen.dart`
> Status: `Statis/simulasi`
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `CartScreen` |
| File | `apps/namlah_app/lib/screens/cart_screen.dart` |
| Menu induk | Katalog Koloni (juga diakses dari Akun Saya dan beranda pelanggan) |
| Dipanggil dari | `catalog_screen.dart:928`; `akun_screen.dart:302-304`; `customer/customer_home_screen.dart:158`; `customer/customer_account_screen.dart:109`; `cart_screen.dart:215-219` → `CheckoutScreen` |
| Argumen routed | tidak ada; data berasal dari `CartStore` global |

## 2. Tampilan & interaksi

- **Tampilan utama:** `Scaffold` dengan `AppHeroBanner` “Keranjang”, daftar `Card` berisi `ProductImage`, nama, `rupiah(item.price)`, kontrol qty (`−`/`+`), subtotal per item, dan tombol hapus; panel bawah berisi total, keterangan pembayaran, dan tombol “Lanjut ke Checkout” (`cart_screen.dart:31-243`).
- **Aksi pengguna:** ubah jumlah lewat `cart.setQty(odooId, qty)`; hapus lewat `cart.remove(odooId)`; lanjut checkout lewat `Navigator.push` ke `CheckoutScreen`; kembali lewat banner.
- **Empty/error state:** bila `cart.items.isEmpty`, tampil `_EmptyCart` dengan ikon keranjang, “Keranjang masih kosong”, dan petunjuk membuka tab Katalog (`cart_screen.dart:43-44,246-278`). Parser keranjang rusak dibersihkan saat `CartStore.init()` (`cart.dart:35-52`).

## 3. Alur data

```text
CartScreen.build (cart_screen.dart:28-30)
  → context.watch<CartStore>()
  → tanpa API/Odoo
  → SharedPreferences key 'namlah_cart_v1' (cart.dart:26-57)
  → CartStore.items → qty/total lokal
  → CartScreen → CheckoutScreen (checkout dimulai di layar berikutnya)
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/cart_screen.dart:28-30,43-243,246-278` | seluruh data dari state lokal |
| Klien | tidak ada | `ApiClient` tidak dipanggil di file ini |
| Route | `tanpa route` | tidak ada `/api/...` dari layar ini |
| Controller | `tidak ada (Odoo)` | `CartStore` di `apps/namlah_app/lib/cart.dart:27-97` |
| Model | `CartItem` (`cart.dart:6-24`) | `{odooId, name, price, image, qty}`; `checkoutItems()` di `cart.dart:96-97` |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `cart.items` | `CartStore` via `context.watch` | ya | daftar `CartItem` lokal |
| `item.odooId` | `CartItem` | ya | kunci untuk `setQty`/`remove` |
| `item.qty` | `CartItem` | ya | `qty <= 0` → item dihapus (`cart.dart:72-82`) |
| `cart.total` | getter `CartStore` (`cart.dart:33`) | ya | `Σ price × qty` |
| `_banner` | `BannerCollapseController` | ya | hero banner |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/cart_screen.dart:11-30,43-243,246-278` |
| Klien | `tidak ada` — `cart_screen.dart:1-9` hanya import `cart.dart`, tema, dan widget |
| Route backend | `tidak ada` — keranjang disimpan lokal di `apps/namlah_app/lib/cart.dart:26-57` |
| Smoke test | `belum ada` (tidak relevan; tanpa endpoint Odoo) |

## 6. Gap & referensi

- Gap/risiko: nama dan harga berasal dari data lokal saat produk ditambahkan, sehingga dapat outdated terhadap katalog/server; validasi stok dan published hanya terjadi saat checkout. Teks “Pembayaran: COD atau transfer ke rekening koloni” (`cart_screen.dart:203-212`) belum menyebut opsi `qris`/`xendit` yang tersedia di [`checkout-screen.md`](checkout-screen.md). Keranjang tidak tersinkron antarperangkat.
- Referensi: [`../menus/katalog-koloni.md`](../menus/katalog-koloni.md), [`checkout-screen.md`](checkout-screen.md), `apps/namlah_app/lib/cart.dart`, [`../QRIS-COST-RESEARCH-2026-11-27.md`](../QRIS-COST-RESEARCH-2026-11-27.md).
