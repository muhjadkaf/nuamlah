# `CheckoutScreen` — Doc Layar

> Menu induk: [`../menus/katalog-koloni.md`](../menus/katalog-koloni.md)
> File UI: `apps/namlah_app/lib/screens/checkout_screen.dart`
> Status: `API lengkap, belum diuji live`
> Review terakhir: 2026-11-27

## 1. Identitas & pemanggil

| Field | Nilai |
| --- | --- |
| Nama layar | `CheckoutScreen` |
| File | `apps/namlah_app/lib/screens/checkout_screen.dart` |
| Menu induk | Katalog Koloni |
| Dipanggil dari | `cart_screen.dart:214-219` (tombol “Lanjut ke Checkout”) |
| Argumen routed | tidak ada; membaca `CartStore` dan `ApiClient.identity` (`checkout_screen.dart:41-46,62-86`) |

## 2. Tampilan & interaksi

- **Tampilan utama:** ringkasan item `qty × nama` dan total dari keranjang; `SegmentedButton` “Cara menerima pesanan” (`deliver`/`pickup`); `SegmentedButton` “Cara bayar” dengan `cod` dan `qris` (label “QRIS · Xendit”); field nama/HP/alamat penerima, catatan, panel opsional pelanggan lain untuk Kasir/Ratu, dan tombol “Konfirmasi Pesanan” (`checkout_screen.dart:156-251`).
- **Aksi pengguna:** memilih fulfillment dan metode bayar; mengisi data penerima; membuka panel pelanggan lain; menekan konfirmasi; menutup dialog sukses (“Pesanan tercatat!”) lalu kembali ke halaman awal.
- **Empty/error state:** bila keranjang kosong, `_submit` langsung return; alamat wajib ≥ 6 karakter untuk `deliver`; error ditampilkan dalam kotak merah; catch koneksi menampilkan pesan bahwa pesanan tidak terkirim ganda karena `clientRef` tersimpan (`checkout_screen.dart:61-70,126-139,235-242`). Bila pembayaran online gagal tetapi order berhasil, dialog tetap muncul dengan catatan `paymentError`.

## 3. Alur data

```text
CheckoutScreen._submit (checkout_screen.dart:61-139)
  → CartStore.checkoutItems() (cart.dart:96-97) → [{productId, qty}]
  → ApiClient.checkoutGuest(items, fulfillment, ship*, note, clientRef, guest*, paymentMethod)
      (checkout_wallet.dart:4-31)
  → POST /api/checkout
  → NamlahCheckout.checkout (checkout.py:248-436)
  → sale.order + product.product + x_namlah.product.submission + res.partner
  → payment_xendit bila paymentMethod 'qris'/'xendit' (checkout.py:57-65,425-429)
  → payment.redirectUrl → launchUrl(externalApplication) (checkout_screen.dart:107-112)
  → cart.clear() → dialog sukses → popUntil(route.isFirst)
```

### Pilihan pembayaran `qris` / `xendit` dan riset biaya

- UI hanya menawarkan dua nilai: `cod` dan `qris` (`checkout_screen.dart:201-208`). Nilai `qris` dikirim sebagai `paymentMethod: qris` (`checkout_screen.dart:85`); kontrak klien juga menerima `xendit` (`checkout_wallet.dart:15`, `api_contract.dart:271-283`), tetapi tidak ada segmen UI terpisah untuk nilai itu.
- Server mengenali keduanya: `PAYMENT_LABELS` memuat `qris` = “QRIS (Xendit)” dan `xendit` = “Xendit (QRIS/e-wallet/VA)”, dengan `XENDIT_METHODS = ('qris', 'xendit')` (`checkout.py:57-65`). Keduanya melalui `_maybe_create_xendit_tx` dan dapat menghasilkan `redirectUrl` (`checkout.py:426-429`), yang dibuka klien di browser/PWA eksternal.
- [`../QRIS-COST-RESEARCH-2026-11-27.md`](../QRIS-COST-RESEARCH-2026-11-27.md): MDR QRIS 0% untuk UMI sampai Rp500.000 dan UKE/UME/UBE sampai Rp100.000, tetapi **biaya acquirer/gateway tetap ada** (`:10-18,63-75`). Riset merekomendasikan Fase 1 memakai jalur yang sudah ada, yaitu `/api/checkout` + Xendit, dan Fase 2 mengevaluasi acquirer bank langsung/klasifikasi UMI (`:89-109`). Jangan menjanjikan pembayaran “gratis”, jangan hardcode kredensial, dan jangan mengangkat angka tarif kontraktual sebagai fakta tanpa konfirmasi tertulis. Klien mati `createQrisInvoice()`/`checkQrisStatus()` tidak dipakai layar ini (`:18,94`).

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/checkout_screen.dart:30-46,61-139,190-251` | `_clientRef` dibuat sekali per instance widget |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/checkout_wallet.dart:4-31` | `dio.post('/api/checkout', data: ...)` |
| Route | `POST /api/checkout` | `peran=['member'], scope=['koloni']`; idempotensi via `clientRef` (`checkout.py:289-297`) |
| Controller | `namlah-odoo-addons/namlah_api/controllers/checkout.py:248-436` | validasi item/qty/alamat, pricelist, `sale.order`, pembayaran |
| Model | `sale.order`, `product.product`, `x_namlah.product.submission`, `res.partner` (`checkout.py:299-337`) | dispatcher `payment_xendit` bila tersedia (`checkout.py:186-243`) |
| Eksternal | halaman redirect Xendit via `url_launcher` (`checkout_screen.dart:6,107-112`) | bukan API baru di klien |

## 4. Parameter & state

| Parameter | Sumber | Wajib | Catatan |
| --- | --- | --- | --- |
| `items` | `CartStore.checkoutItems()` | ya | `{productId, qty}`; server membatasi qty 1–99 |
| `fulfillment` | `_fulfillment` (`deliver`/`pickup`) | ya | default `deliver` |
| `shipName`, `shipPhone`, `shipAddress` | controller teks penerima | ya untuk `deliver` | alamat minimal 6 karakter (UI dan server) |
| `note` | `_note` | tidak | ditrim server |
| `clientRef` | `_generateRef()` (`checkout_screen.dart:36-39`) | ya | kunci idempotensi; pola `flutter.<epoch36>.<rand>` |
| `guestName/Phone/Address` | panel opsional | tidak | dikirim sebagai `newCustomer*` bila diisi |
| `paymentMethod` | `_paymentMethod` | ya | `cod` atau `qris` dari UI; `xendit` tersedia di kontrak |
| `_busy`, `_error` | state lokal | ya | mencegah double submit |

## 5. Status & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/checkout_screen.dart:13-46,61-139,190-251` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/checkout_wallet.dart:4-31`; `api_contract.dart:271-283` |
| Route backend | `namlah-odoo-addons/namlah_api/controllers/checkout.py:248`; `scripts/api_route_inventory.json` → `POST /api/checkout` ada |
| Smoke test | `belum ada` — `POST /api/checkout` tidak termasuk 46 endpoint read-only 2026-11-27 (`Docs/MENU-SMOKE-2026-11-27.md:23-70`); write pembayaran belum diuji |

## 6. Gap & referensi

- Gap/risiko: tidak ada bukti live untuk pembuatan `sale.order`, invoice, maupun redirect Xendit; jangan klaim pembayaran berhasil. Metode `xendit` didukung server tetapi tidak bisa dipilih dari UI saat ini. `launchUrl` bergantung browser/URL handler; bila redirect gagal, order tetap tercatat dan pesan ditampilkan di dialog. Riset QRIS menekankan konfirmasi tarif tertulis dan rekonsiliasi notifikasi masuk sebelum penyerahan barang.
- Referensi: [`../menus/katalog-koloni.md`](../menus/katalog-koloni.md), [`cart-screen.md`](cart-screen.md), [`../QRIS-COST-RESEARCH-2026-11-27.md`](../QRIS-COST-RESEARCH-2026-11-27.md), `namlah-odoo-addons/namlah_api/controllers/checkout.py`.
