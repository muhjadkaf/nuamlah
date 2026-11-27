import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'cart_screen.dart';

class PosScreen extends StatefulWidget {
  const PosScreen({super.key});

  @override
  State<PosScreen> createState() => _PosScreenState();
}

class _PosScreenState extends State<PosScreen> {
  final _search = TextEditingController();
  Timer? _searchDebounce;
  List<CatalogProduct> _products = const [];
  List<CatalogProduct> _serverProducts = const [];
  bool _searching = false;
  String? _searchError;
  List<CartItem> _cart = const [];
  bool _loading = true;
  String? _error;
  String _category = 'Semua';

  @override
  void initState() {
    super.initState();
    _load();
    _loadCart();
  }

  @override
  void dispose() {
    _searchDebounce?.cancel();
    _search.dispose();
    super.dispose();
  }

  void _onQueryChanged() {
    _searchDebounce?.cancel();
    final query = _search.text.trim();
    if (query.length < 2) {
      setState(() {
        _serverProducts = const [];
        _searching = false;
        _searchError = null;
      });
      return;
    }
    setState(() {
      _searching = true;
      _searchError = null;
    });
    _searchDebounce = Timer(const Duration(milliseconds: 600), () async {
      final api = context.read<ApiClient>();
      try {
        final products = await api.fetchCatalog(query: query);
        if (!mounted) return;
        setState(() {
          _serverProducts = products;
          _searching = false;
          _searchError = null;
        });
      } catch (_) {
        if (!mounted) return;
        setState(() {
          _searching = false;
          _searchError = 'Pencarian gagal — periksa koneksi lalu coba lagi.';
        });
      }
    });
  }

  Future<void> _load({bool force = false}) async {
    final api = context.read<ApiClient>();
    try {
      final products = await api.fetchCatalog(forceRefresh: force);
      if (!mounted) return;
      setState(() {
        _products = products;
        _loading = false;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  Future<void> _loadCart() async {
    final api = context.read<ApiClient>();
    try {
      final items = await api.loadCart();
      if (!mounted) return;
      setState(() => _cart = items);
    } catch (e) {
      debugPrint('PosScreen: keranjang gagal dimuat: $e');
    }
  }

  Future<void> _refreshCartFromDisk() => _loadCart();

  int get _cartCount => _cart.fold(0, (sum, item) => sum + item.qty);
  double get _cartTotal => _cart.fold(0, (sum, item) => sum + item.lineTotal);

  List<String> get _categories {
    final set = _products.map((p) => p.category).toSet().toList()..sort();
    return ['Semua', ...set];
  }

  List<CatalogProduct> get _sourceForVisible {
    final query = _search.text.trim();
    if (query.length >= 2) return _serverProducts;
    return _products;
  }

  List<CatalogProduct> get _visible {
    final query = _search.text.trim().toLowerCase();
    return _sourceForVisible.where((p) {
      if (_category != 'Semua' && p.category != _category) return false;
      if (query.isEmpty) return true;
      if (_search.text.trim().length >= 2) return true;
      return '${p.name} ${p.code} ${p.storeName} ${p.category}'.toLowerCase().contains(query);
    }).toList();
  }

  Future<void> _addToCart(CatalogProduct product) async {
    final api = context.read<ApiClient>();
    final next = List<CartItem>.from(_cart);
    final existing = next.where((e) => e.odooId == product.odooId).firstOrNull;
    if (existing != null) {
      existing.qty += 1;
    } else {
      next.add(CartItem(odooId: product.odooId, name: product.name, price: product.price, image: product.image, storeName: product.storeName, uom: product.uom));
    }
    try {
      await api.saveCart(next);
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Gagal menyimpan keranjang — coba lagi.')));
      return;
    }
    if (!mounted) return;
    setState(() => _cart = next);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('"${product.name}" masuk keranjang'), duration: const Duration(milliseconds: 900)));
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator(color: Colors.white));
    if (_error != null) {
      return Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.cloud_off_rounded, size: 46, color: kFaint),
            const SizedBox(height: 10),
            Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted)),
            const SizedBox(height: 12),
            FilledButton(onPressed: _load, style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: const Text('Muat ulang')),
          ],
        ),
      );
    }
    final visible = _visible;
    return Stack(
      children: [
        Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(14, 10, 14, 4),
              child: TextField(
                controller: _search,
                onChanged: (_) {
                  _onQueryChanged();
                },
                decoration: InputDecoration(
                  hintText: 'Cari produk, toko, atau kode…',
                  prefixIcon: const Icon(Icons.search_rounded, color: kMuted, size: 20),
                  suffixIcon: _searching
                      ? const Padding(padding: EdgeInsets.all(12), child: SizedBox(height: 18, width: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white70)))
                      : (_search.text.isNotEmpty
                          ? IconButton(icon: const Icon(Icons.close_rounded, size: 18, color: kMuted), onPressed: () { _search.clear(); _onQueryChanged(); })
                          : null),
                  border: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide.none),
                  enabledBorder: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide(color: kLine)),
                  focusedBorder: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide(color: Colors.white, width: 1.4)),
                ),
              ),
            ),
            if (_searchError != null)
              Padding(
                padding: const EdgeInsets.fromLTRB(14, 2, 14, 0),
                child: InkWell(
                  onTap: _onQueryChanged,
                  child: Container(
                    width: double.infinity,
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                    decoration: BoxDecoration(color: const Color(0x1FFB6F5B), borderRadius: BorderRadius.circular(10)),
                    child: Row(
                      children: [
                        const Icon(Icons.refresh_rounded, size: 14, color: Color(0xFFFFB4A6)),
                        const SizedBox(width: 6),
                        Expanded(child: Text('$_searchError Ketuk untuk coba lagi.', style: const TextStyle(color: Color(0xFFFFB4A6), fontSize: 11, fontWeight: FontWeight.w600))),
                      ],
                    ),
                  ),
                ),
              ),
            SizedBox(
              height: 44,
              child: ListView(
                scrollDirection: Axis.horizontal,
                padding: const EdgeInsets.symmetric(horizontal: 12),
                children: [
                  for (final cat in _categories)
                    Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: _CategoryChip(label: cat, selected: _category == cat, onTap: () => setState(() => _category = cat)),
                    ),
                ],
              ),
            ),
            Expanded(
              child: RefreshIndicator(
                onRefresh: () => _load(force: true),
                color: Colors.white,
                child: visible.isEmpty
                    ? ListView(children: const [SizedBox(height: 90), Icon(Icons.inventory_2_outlined, size: 46, color: kFaint), SizedBox(height: 10), Padding(padding: EdgeInsets.symmetric(horizontal: 40), child: Text('Tidak ada produk cocok.', textAlign: TextAlign.center, style: TextStyle(color: kMuted)))])
                    : GridView.builder(
                        padding: const EdgeInsets.fromLTRB(12, 6, 12, 120),
                        gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                          crossAxisCount: 2,
                          childAspectRatio: 0.62,
                          mainAxisSpacing: 10,
                          crossAxisSpacing: 10,
                        ),
                        itemCount: visible.length,
                        itemBuilder: (context, index) => _ProductTile(product: visible[index], onAdd: _addToCart),
                      ),
              ),
            ),
          ],
        ),
        // Floating cart bar
        if (_cartCount > 0)
          Positioned(
            left: 12,
            right: 12,
            bottom: 14,
            child: Material(
              color: Colors.white,
              borderRadius: BorderRadius.circular(999),
              elevation: 6,
              child: InkWell(
                borderRadius: BorderRadius.circular(999),
                onTap: () async {
                  await Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CartScreen()));
                  await _refreshCartFromDisk();
                },
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
                  child: Row(
                    children: [
                      const Icon(Icons.shopping_cart_rounded, color: kBg, size: 20),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text('$_cartCount item · ${rupiah(_cartTotal)}', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 15, color: kBg)),
                      ),
                      const Icon(Icons.arrow_forward_rounded, color: kBg, size: 20),
                    ],
                  ),
                ),
              ),
            ),
          ),
      ],
    );
  }
}

class _CategoryChip extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;

  const _CategoryChip({required this.label, required this.selected, required this.onTap});

  @override
  Widget build(BuildContext context) => Material(
        color: selected ? Colors.white : kSurface2,
        borderRadius: BorderRadius.circular(999),
        child: InkWell(
          borderRadius: BorderRadius.circular(999),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
            child: Text(label, maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, color: selected ? kBg : kInk)),
          ),
        ),
      );
}

class _ProductTile extends StatelessWidget {
  final CatalogProduct product;
  final ValueChanged<CatalogProduct> onAdd;

  const _ProductTile({required this.product, required this.onAdd});

  @override
  Widget build(BuildContext context) {
    return Material(
      color: kSurface,
      borderRadius: BorderRadius.circular(18),
      child: InkWell(
        borderRadius: BorderRadius.circular(18),
        onTap: () => onAdd(product),
        child: Padding(
          padding: const EdgeInsets.all(8),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Expanded(child: DataImage(image: product.image, radius: 12, expand: true)),
              const SizedBox(height: 7),
              Text(product.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, height: 1.25, color: kInk)),
              const SizedBox(height: 2),
              Row(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Expanded(child: Text(product.formattedPrice.isNotEmpty ? product.formattedPrice : rupiah(product.price), style: const TextStyle(fontFamily: kFontDisplay, fontSize: 12.5, fontWeight: FontWeight.w800, color: kInk))),
                  Container(
                    width: 26,
                    height: 26,
                    decoration: const BoxDecoration(color: Colors.white, shape: BoxShape.circle),
                    alignment: Alignment.center,
                    child: const Icon(Icons.add_rounded, size: 16, color: kBg),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
