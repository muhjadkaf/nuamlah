import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/data_image.dart';
import 'checkout_screen.dart';
import 'package:namlah_shared/namlah_shared.dart' show rupiah;

class KeranjangScreen extends StatefulWidget {
  const KeranjangScreen({super.key});

  @override
  State<KeranjangScreen> createState() => _KeranjangScreenState();
}

class _KeranjangScreenState extends State<KeranjangScreen> {
  List<CartItem> _items = const [];

  double get _total => _items.fold(0, (sum, item) => sum + item.lineTotal);
  int get _count => _items.fold(0, (sum, item) => sum + item.qty);

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    final items = await api.loadCart();
    if (!mounted) return;
    setState(() => _items = items);
  }

  Future<void> _save(List<CartItem> items) async {
    final api = context.read<ApiClient>();
    final next = items.where((e) => e.qty > 0).toList();
    await api.saveCart(next);
    if (!mounted) return;
    setState(() => _items = next);
  }

  Future<void> _setQty(CartItem item, int qty) async {
    final next = List<CartItem>.from(_items);
    final index = next.indexWhere((e) => e.odooId == item.odooId);
    if (index < 0) return;
    if (qty <= 0) {
      next.removeAt(index);
    } else {
      next[index].qty = qty;
    }
    await _save(next);
  }

  Future<void> _clear() async {
    final count = _items.length;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Kosongkan keranjang?', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: Text(count == 1 ? '1 produk di keranjang akan dihapus.' : '$count produk di keranjang akan dihapus.', style: const TextStyle(color: kMuted)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Batal', style: TextStyle(color: kMuted))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: const Text('Hapus semua')),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    try {
      await context.read<ApiClient>().clearCart();
      if (!mounted) return;
      setState(() => _items = const []);
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Keranjang dikosongkan.')));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Gagal mengosongkan keranjang — coba lagi.')));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Keranjang Koloni · $_count', style: const TextStyle(fontFamily: kFontDisplay, color: kInk, fontWeight: FontWeight.w800, fontSize: 15)),
            const Text('0% potongan aplikasi • Langsung ke produsen', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w700, color: kEmerald)),
          ],
        ),
        actions: [TextButton(onPressed: _items.isEmpty ? null : _clear, child: const Text('Bersihkan', style: TextStyle(color: kMuted, fontWeight: FontWeight.w700)))],
      ),
      body: _items.isEmpty
          ? const Center(
              child: Column(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.shopping_cart_outlined, size: 52, color: kFaint), SizedBox(height: 12), Text('Keranjang kosong.', style: TextStyle(color: kMuted))]),
            )
          : ListView(
              padding: const EdgeInsets.fromLTRB(14, 12, 14, 24),
              children: [
                for (final item in _items) ...[
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(10),
                      child: Row(
                        children: [
                          DataImage(image: item.image, size: 62, radius: 12),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(item.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12.5, color: kInk)),
                                const SizedBox(height: 2),
                                Text(item.storeName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, color: kMuted)),
                                const SizedBox(height: 4),
                                Text(rupiah(item.lineTotal), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 12.5, color: kGold)),
                              ],
                            ),
                          ),
                          Column(
                            children: [
                              _QtyButton(icon: Icons.remove_rounded, onTap: () => _setQty(item, item.qty - 1)),
                              Padding(padding: const EdgeInsets.symmetric(vertical: 2), child: Text('${item.qty}', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 15, color: kInk))),
                              _QtyButton(icon: Icons.add_rounded, onTap: () => _setQty(item, item.qty + 1)),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 8),
                ],
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      children: [
                        Row(children: [const Expanded(child: Text('Subtotal', style: TextStyle(color: kMuted))), Text(rupiah(_total), style: const TextStyle(fontWeight: FontWeight.w700, color: kInk))]),
                        const Divider(height: 18),
                        Row(children: [const Expanded(child: Text('TOTAL', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 14, color: kInk))), Text(rupiah(_total), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 20, color: kGold))]),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                FilledButton.icon(
                  onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => CheckoutScreen(total: _total))).then((_) => _load()),
                  style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg, padding: const EdgeInsets.symmetric(vertical: 16)),
                  icon: const Icon(Icons.shopping_bag_rounded),
                  label: Text('CHECKOUT ${rupiah(_total)}', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 16, letterSpacing: 0.6)),
                ),
              ],
            ),
    );
  }
}

class _QtyButton extends StatelessWidget {
  final IconData icon;
  final VoidCallback onTap;

  const _QtyButton({required this.icon, required this.onTap});

  @override
  Widget build(BuildContext context) => SizedBox(
        width: 26,
        height: 26,
        child: Material(
          color: kSurface2,
          borderRadius: BorderRadius.circular(8),
          child: InkWell(borderRadius: BorderRadius.circular(8), onTap: onTap, child: Icon(icon, size: 16, color: kInk)),
        ),
      );
}
