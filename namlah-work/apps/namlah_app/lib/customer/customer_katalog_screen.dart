import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../cart.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import '../widgets/hero_banner.dart';
import '../widgets/product_image.dart';
import 'customer_product_screen.dart';
import 'lokalmart_theme.dart';

enum _KatFilter { semua, koloni, jastip, bekas }

/// Katalog pelanggan LokalMart — mobile-first: grid besar, chip jenis, pencarian.
/// Offline-first: `fetchCatalogPage` jatuh ke SnapshotStore tanpa jaringan.
class CustomerKatalogScreen extends StatefulWidget {
  const CustomerKatalogScreen({super.key});

  @override
  State<CustomerKatalogScreen> createState() => _CustomerKatalogScreenState();
}

class _CustomerKatalogScreenState extends State<CustomerKatalogScreen> {
  final _search = TextEditingController();
  final _searchFocus = FocusNode();
  final _scroll = ScrollController();
  final _banner = BannerCollapseController();

  List<CatalogProduct> _products = const [];
  bool _loading = true;
  bool _loadingMore = false;
  bool _hasMore = false;
  int _nextOffset = 0;
  String? _error;
  _KatFilter _filter = _KatFilter.semua;
  Timer? _debounce;

  @override
  void initState() {
    super.initState();
    _load();
    _scroll.addListener(_onScroll);
    _search.addListener(_onSearchText);
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _banner.dispose();
    _searchFocus.dispose();
    _search.removeListener(_onSearchText);
    _search.dispose();
    _scroll.dispose();
    super.dispose();
  }

  void _onSearchText() {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 350), _load);
  }

  void _onScroll() {
    if (_scroll.position.pixels >= _scroll.position.maxScrollExtent - 220) {
      if (_hasMore && !_loadingMore && !_loading) _load(append: true);
    }
  }

  String get _q => _search.text.trim();
  String? get _kind => switch (_filter) {
        _KatFilter.semua || _KatFilter.koloni => null, // scope default
        _KatFilter.jastip => 'jastip',
        _KatFilter.bekas => 'usedgoods',
      };
  String? get _scope => _filter == _KatFilter.jastip ? 'jastip' : null;

  Future<void> _load({bool append = false}) async {
    setState(() {
      if (append) {
        _loadingMore = true;
      } else {
        _loading = true;
        _error = null;
        _products = const [];
        _nextOffset = 0;
        _hasMore = false;
      }
    });
    try {
      final api = context.read<ApiClient>();
      final page = await api.fetchCatalogPage(
        scope: _scope,
        kind: _kind,
        query: _q.isEmpty ? null : _q,
        offset: append ? _nextOffset : 0,
        limit: 24,
        forceRefresh: !append,
      );
      if (!mounted) return;
      setState(() {
        _products = append ? [..._products, ...page.products] : page.products;
        _nextOffset = _products.length;
        _hasMore = page.hasMore;
        _loading = false;
        _loadingMore = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = friendlyError(e);
        _loading = false;
        _loadingMore = false;
      });
    }
  }

  void _setFilter(_KatFilter f) {
    if (_filter == f) return;
    setState(() => _filter = f);
    _load();
  }

  Widget _chip(String label, _KatFilter f) => HeroChip(
        label: label,
        active: _filter == f,
        onTap: () => _setFilter(f),
      );

  Future<void> _addToCart(CatalogProduct p) async {
    if (p.odooId <= 0) return;
    await context.read<CartStore>().add(odooId: p.odooId, name: p.name, price: p.price, image: p.image);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('"${p.name}" masuk keranjang'), duration: const Duration(milliseconds: 900)));
  }

  Widget _body() {
    if (_loading) {
      return Center(child: const Padding(padding: EdgeInsets.all(40), child: CircularProgressIndicator(color: kAccent)));
    }
    if (_error != null) {
      return EmptyState(icon: '⚠️', title: 'Katalog belum bisa dimuat', description: _error!, actionLabel: 'Muat ulang', onAction: _load);
    }
    if (_products.isEmpty) {
      return EmptyState(icon: '🛒', title: 'Tidak ada produk', description: _q.isNotEmpty ? 'Coba kata kunci lain: "$_q".' : 'Belum ada di kategori ini.', actionLabel: 'Muat ulang', onAction: _load);
    }
    return RefreshIndicator(
      color: kAccent,
      onRefresh: _load,
      child: GridView.builder(
        gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
          crossAxisCount: 2,
          mainAxisSpacing: 10,
          crossAxisSpacing: 10,
          childAspectRatio: kDark ? 0.62 : 0.72,
        ),
        padding: const EdgeInsets.fromLTRB(12, 12, 12, 130),
        itemCount: _products.length + (_loadingMore ? 1 : 0),
        itemBuilder: (context, index) {
          if (index >= _products.length) {
            return Padding(padding: const EdgeInsets.symmetric(vertical: 12), child: Center(child: CircularProgressIndicator(color: kAccent, strokeWidth: 2)));
          }
          final p = _products[index];
          return Material(
            color: cSurface,
            borderRadius: BorderRadius.circular(kDark ? 18 : 16),
            child: InkWell(
              onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => CustomerProductScreen(product: p))),
              borderRadius: BorderRadius.circular(kDark ? 18 : 16),
              child: Padding(
                padding: const EdgeInsets.all(8),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(child: ProductImage(image: p.image, width: double.infinity, height: double.infinity, borderRadius: BorderRadius.circular(kDark ? 12 : 10))),
                    const SizedBox(height: 6),
                    Text(p.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: TextStyle(fontSize: kDark ? 11.5 : 10.5, fontWeight: kDark ? FontWeight.w700 : FontWeight.w800, color: kInk, height: 1.2)),
                    const SizedBox(height: 2),
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.center,
                      children: [
                        Expanded(
                          child: Text(
                            p.formattedPrice.isNotEmpty ? p.formattedPrice : rupiah(p.price),
                            style: TextStyle(fontFamily: kFontDisplay, fontSize: 12, fontWeight: FontWeight.w900, color: kDark ? kInk : kDeep),
                          ),
                        ),
                        if (kDark && p.odooId > 0)
                          Semantics(
                            button: true,
                            label: 'Tambah ${p.name} ke keranjang',
                            child: GestureDetector(
                              onTap: () => _addToCart(p),
                              child: const CircleAvatar(radius: 13, backgroundColor: cRoundBg, child: Icon(Icons.add_rounded, size: 16, color: cRoundFg)),
                            ),
                          ),
                      ],
                    ),
                    Text(p.koloniCode.isNotEmpty ? p.koloniCode : p.storeName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 8.5, color: kMuted)),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: cBg,
      body: NotificationListener<ScrollNotification>(
        onNotification: _banner.handleScroll,
        child: ColoredBox(
          color: cBg,
          child: Column(
            children: [
              AppHeroBanner(
                controller: _banner,
                pageTitle: 'Katalog LokalMart',
                onBack: () => Navigator.of(context).maybePop(),
                controls: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    HeroSearchField(controller: _search, focusNode: _searchFocus, hintText: 'Cari produk, toko, atau kode…'),
                    const SizedBox(height: 8),
                    SizedBox(
                      height: 36,
                      child: ListView(
                        scrollDirection: Axis.horizontal,
                        physics: const BouncingScrollPhysics(),
                        padding: const EdgeInsets.symmetric(horizontal: 2),
                        children: [
                          _chip('Semua', _KatFilter.semua),
                          const SizedBox(width: 6),
                          _chip('Koloni', _KatFilter.koloni),
                          const SizedBox(width: 6),
                          _chip('Jastip', _KatFilter.jastip),
                          const SizedBox(width: 6),
                          _chip('Bekas', _KatFilter.bekas),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              Expanded(child: _body()),
            ],
          ),
        ),
      ),
    );
  }
}
