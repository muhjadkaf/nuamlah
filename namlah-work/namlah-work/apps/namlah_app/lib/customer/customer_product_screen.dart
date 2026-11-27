import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models.dart';
import '../cart.dart';
import '../theme.dart';
import '../widgets/product_image.dart';
import 'lokalmart_theme.dart';

/// Detail produk customer (mirror dari katalog) — foto, harga, UOM, stok,
/// asal toko, dan tombol Pesan / Tambah ke Keranjang.
class CustomerProductScreen extends StatelessWidget {
  const CustomerProductScreen({super.key, required this.product});

  final CatalogProduct product;

  @override
  Widget build(BuildContext context) {
    final odooId = product.odooId;
    final hasOdoo = odooId > 0;
    final store = product.storeName.isNotEmpty ? product.storeName : product.koloniCode;
    return Scaffold(
      backgroundColor: cBg,
      appBar: AppBar(
        backgroundColor: cSurface,
        foregroundColor: kInk,
        elevation: 0,
        title: Text(product.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontFamily: kFontDisplay, fontSize: 14, fontWeight: FontWeight.w800)),
      ),
      body: SafeArea(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(
              child: ListView(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(16),
                    child: ProductImage(image: product.image, width: double.infinity, height: 260, borderRadius: BorderRadius.circular(16)),
                  ),
                  const SizedBox(height: 14),
                  Text(product.name, style: const TextStyle(fontFamily: kFontDisplay, fontSize: 19, fontWeight: FontWeight.w900, color: kInk, height: 1.25)),
                  const SizedBox(height: 4),
                  if (store.isNotEmpty) Text('Toko / koloni: $store', style: const TextStyle(fontSize: 11, color: kMuted)),
                  if (product.categoryPath.isNotEmpty) Text('Kategori: ${product.categoryPath}', style: const TextStyle(fontSize: 11, color: kMuted)),
                  const SizedBox(height: 12),
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(product.formattedPrice.isNotEmpty ? product.formattedPrice : rupiah(product.price), style: const TextStyle(fontFamily: kFontDisplay, fontSize: 24, fontWeight: FontWeight.w900, color: kInk)),
                      const SizedBox(width: 8),
                      Padding(padding: const EdgeInsets.only(bottom: 3), child: Text('/${product.uom}', style: const TextStyle(fontSize: 12, color: kMuted))),
                    ],
                  ),
                  if (product.stock != null) ...[
                    const SizedBox(height: 4),
                    Text(product.stock! > 0 ? 'Stok tersedia' : 'Stok habis', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: product.stock! > 0 ? kGreen : const Color(0xFFB3372A))),
                  ],
                  const SizedBox(height: 14),
                  if (hasOdoo)
                    FilledButton.icon(
                      onPressed: () {
                        final cart = context.read<CartStore>();
                        cart.add(odooId: odooId, name: product.name, price: product.price, image: product.image);
                        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Ditambahkan ke keranjang.')));
                      },
                      style: FilledButton.styleFrom(backgroundColor: cRoundBg, foregroundColor: cRoundFg, minimumSize: const Size.fromHeight(50)),
                      icon: const Icon(Icons.add_shopping_cart_rounded),
                      label: const Text('Tambah ke Keranjang', style: TextStyle(fontWeight: FontWeight.w800)),
                    ),
                  const SizedBox(height: 8),
                  Text('LokalMart — belanja produk koloni', textAlign: TextAlign.center, style: TextStyle(fontSize: 10, color: kMuted)),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
