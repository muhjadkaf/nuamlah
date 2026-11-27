import 'package:flutter/material.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:provider/provider.dart';

import '../cart.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';
import '../widgets/product_image.dart';
import 'checkout_screen.dart';

class CartScreen extends StatefulWidget {
  const CartScreen({super.key});

  @override
  State<CartScreen> createState() => _CartScreenState();
}

class _CartScreenState extends State<CartScreen> {
  final _banner = BannerCollapseController();

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final cart = context.watch<CartStore>();

    return Scaffold(
      backgroundColor: kCream,
      body: NotificationListener<ScrollNotification>(
        onNotification: _banner.handleScroll,
        child: Column(
          children: [
            AppHeroBanner(
              controller: _banner,
              pageTitle: 'Keranjang',
              onBack: () => Navigator.of(context).maybePop(),
            ),
            Expanded(
              child: cart.items.isEmpty
                  ? const _EmptyCart()
                  : Column(
                      children: [
                        Expanded(
                          child: ListView.separated(
                            padding: const EdgeInsets.all(12),
                            itemCount: cart.items.length,
                            separatorBuilder: (_, __) =>
                                const SizedBox(height: 10),
                            itemBuilder: (context, index) {
                              final item = cart.items[index];
                              return Card(
                                child: Padding(
                                  padding: const EdgeInsets.all(10),
                                  child: Row(
                                    children: [
                                      ProductImage(
                                        image: item.image,
                                        width: 64,
                                        height: 64,
                                        borderRadius: BorderRadius.circular(12),
                                      ),
                                      const SizedBox(width: 10),
                                      Expanded(
                                        child: Column(
                                          crossAxisAlignment:
                                              CrossAxisAlignment.start,
                                          children: [
                                            Text(
                                              item.name,
                                              maxLines: 2,
                                              overflow: TextOverflow.ellipsis,
                                              style: const TextStyle(
                                                fontSize: 12.5,
                                                fontWeight: FontWeight.w800,
                                              ),
                                            ),
                                            const SizedBox(height: 4),
                                            Text(
                                              rupiah(item.price),
                                              style: const TextStyle(
                                                fontSize: 11.5,
                                                color: kMuted,
                                              ),
                                            ),
                                            const SizedBox(height: 4),
                                            Row(
                                              children: [
                                                IconButton.outlined(
                                                  style: IconButton.styleFrom(
                                                    minimumSize: const Size(
                                                      30,
                                                      30,
                                                    ),
                                                    padding: EdgeInsets.zero,
                                                  ),
                                                  onPressed: () => cart.setQty(
                                                    item.odooId,
                                                    item.qty - 1,
                                                  ),
                                                  icon: const Icon(
                                                    Icons.remove,
                                                    size: 14,
                                                  ),
                                                ),
                                                SizedBox(
                                                  width: 30,
                                                  child: Text(
                                                    '${item.qty}',
                                                    textAlign: TextAlign.center,
                                                    style: const TextStyle(
                                                      fontWeight:
                                                          FontWeight.w900,
                                                    ),
                                                  ),
                                                ),
                                                IconButton.outlined(
                                                  style: IconButton.styleFrom(
                                                    minimumSize: const Size(
                                                      30,
                                                      30,
                                                    ),
                                                    padding: EdgeInsets.zero,
                                                  ),
                                                  onPressed: () => cart.setQty(
                                                    item.odooId,
                                                    item.qty + 1,
                                                  ),
                                                  icon: const Icon(
                                                    Icons.add,
                                                    size: 14,
                                                  ),
                                                ),
                                                const Spacer(),
                                                Text(
                                                  rupiah(item.price * item.qty),
                                                  style: const TextStyle(
                                                    fontSize: 12.5,
                                                    fontWeight: FontWeight.w900,
                                                    color: kDeep,
                                                  ),
                                                ),
                                                const SizedBox(width: 4),
                                                IconButton(
                                                  onPressed: () =>
                                                      cart.remove(item.odooId),
                                                  icon: const Icon(
                                                    Icons
                                                        .delete_outline_rounded,
                                                    color: Color(0xFFB3372A),
                                                  ),
                                                  tooltip: 'Hapus',
                                                ),
                                              ],
                                            ),
                                          ],
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                              );
                            },
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.fromLTRB(16, 12, 16, 20),
                          decoration: const BoxDecoration(
                            color: kDeep,
                            borderRadius: BorderRadius.vertical(
                              top: Radius.circular(22),
                            ),
                          ),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Row(
                                mainAxisAlignment:
                                    MainAxisAlignment.spaceBetween,
                                children: [
                                  const Text(
                                    'Total',
                                    style: TextStyle(
                                      color: kCream,
                                      fontSize: 13,
                                      fontWeight: FontWeight.w700,
                                    ),
                                  ),
                                  Text(
                                    rupiah(cart.total),
                                    style: const TextStyle(
                                      color: kGold,
                                      fontSize: 19,
                                      fontWeight: FontWeight.w900,
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 2),
                              const Align(
                                alignment: Alignment.centerLeft,
                                child: Text(
                                  'Pembayaran: COD atau transfer ke rekening koloni',
                                  style: TextStyle(
                                    color: Color(0xFFB9CDC0),
                                    fontSize: 10.5,
                                  ),
                                ),
                              ),
                              const SizedBox(height: 12),
                              FilledButton(
                                onPressed: () => Navigator.of(context).push(
                                  MaterialPageRoute(
                                    builder: (_) => const CheckoutScreen(),
                                  ),
                                ),
                                style: FilledButton.styleFrom(
                                  backgroundColor: kGold,
                                  foregroundColor: kDeep,
                                  minimumSize: const Size.fromHeight(50),
                                ),
                                child: const Text(
                                  'Lanjut ke Checkout',
                                  style: TextStyle(
                                    fontWeight: FontWeight.w900,
                                    fontSize: 14.5,
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
            ),
          ],
        ),
      ),
    );
  }
}

class _EmptyCart extends StatelessWidget {
  const _EmptyCart();

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.shopping_basket_outlined, size: 52, color: kMuted),
            const SizedBox(height: 12),
            const Text(
              'Keranjang masih kosong',
              style: TextStyle(
                fontWeight: FontWeight.w800,
                fontSize: 15,
                color: kDeep,
              ),
            ),
            const SizedBox(height: 4),
            const Text(
              'Geser ke tab Katalog lalu tambahkan produk koloni favorit Anda.',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 12, color: kMuted),
            ),
          ],
        ),
      ),
    );
  }
}
