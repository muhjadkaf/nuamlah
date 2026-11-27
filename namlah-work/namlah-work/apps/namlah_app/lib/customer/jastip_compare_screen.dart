import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:namlah_shared/namlah_shared.dart' show JastipCompareGroup, JastipCompareSupplier, rupiah;
import '../api_client.dart';
import '../cart.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import '../widgets/hero_banner.dart';

/// Jastip — Bandingkan Harga: produk yang sama dari beberapa toko supplier,
/// ditampilkan rentang harga termurah → termahal & tombol langsung ke keranjang.
class JastipCompareScreen extends StatefulWidget {
  const JastipCompareScreen({super.key});

  @override
  State<JastipCompareScreen> createState() => _JastipCompareScreenState();
}

class _JastipCompareScreenState extends State<JastipCompareScreen> {
  final _search = TextEditingController();
  final _searchFocus = FocusNode();
  final _scroll = ScrollController();
  final _banner = BannerCollapseController();

  List<JastipCompareGroup> _groups = const [];
  bool _loading = true;
  String? _error;
  final Set<String> _expanded = {};
  Timer? _debounce;

  @override
  void initState() {
    super.initState();
    _load();
    _search.addListener(_onSearchText);
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _banner.dispose();
    _search.removeListener(_onSearchText);
    _search.dispose();
    _searchFocus.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final api = context.read<ApiClient>();
      final page = await api.fetchJastipCompare(q: _search.text.trim().isEmpty ? null : _search.text.trim(), limit: 80);
      if (!mounted) return;
      setState(() {
        _groups = page.groups;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = friendlyError(e);
        _loading = false;
      });
    }
  }

  void _onSearchText() {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 350), _load);
  }

  Widget _body() {
    if (_loading) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_error != null) {
      return EmptyState(icon: '⚠️', title: 'Jastip belum bisa dimuat', description: _error!, actionLabel: 'Muat ulang', onAction: _load);
    }
    if (_groups.isEmpty) {
      return EmptyState(
        icon: '🔍',
        title: 'Tidak ada produk cocok',
        description: _search.text.trim().isEmpty ? 'Katalog jastip belum tersedia.' : 'Coba kata kunci lain: "${_search.text.trim()}".',
        actionLabel: 'Muat ulang',
        onAction: _load,
      );
    }
    return RefreshIndicator(
      color: kGreen,
      onRefresh: _load,
      child: ListView.separated(
        controller: _scroll,
        padding: const EdgeInsets.fromLTRB(12, 10, 12, 130),
        itemCount: _groups.length,
        separatorBuilder: (_, __) => const SizedBox(height: 8),
        itemBuilder: (context, index) => _CompareCard(
          group: _groups[index],
          expanded: _expanded.contains(_groups[index].key),
          onToggle: () => setState(() {
            final key = _groups[index].key;
            if (_expanded.contains(key)) {
              _expanded.remove(key);
            } else {
              _expanded.add(key);
            }
          }),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      body: NotificationListener<ScrollNotification>(
        onNotification: _banner.handleScroll,
        child: ColoredBox(
          color: kCream,
          child: Column(
            children: [
              AppHeroBanner(
                controller: _banner,
                pageTitle: 'Jastip · Banding Harga',
                onBack: () => Navigator.of(context).maybePop(),
                controls: HeroSearchField(controller: _search, focusNode: _searchFocus, hintText: 'Cari oatmeal, beras, beras rojo lele…'),
              ),
              Expanded(child: _body()),
            ],
          ),
        ),
      ),
    );
  }
}

class _CompareCard extends StatelessWidget {
  const _CompareCard({required this.group, required this.expanded, required this.onToggle});

  final JastipCompareGroup group;
  final bool expanded;
  final VoidCallback onToggle;

  @override
  Widget build(BuildContext context) {
    return DecoratedBox(
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(16), border: Border.all(color: kInk, width: 1.4)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          InkWell(
            onTap: onToggle,
            borderRadius: BorderRadius.vertical(top: expanded ? Radius.zero : const Radius.circular(16)),
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Container(padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2), decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(6)), child: Text('${group.count} toko', style: const TextStyle(fontSize: 9, fontWeight: FontWeight.w800, color: kDeep))),
                            const SizedBox(width: 6),
                            if (group.avgPrice > 0)
                              Text('Rata-rata \u0026${rupiah(group.avgPrice.toInt())}', style: const TextStyle(fontSize: 9, color: kMuted)),
                          ],
                        ),
                        const SizedBox(height: 4),
                        Text(group.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 12.5, color: kInk, height: 1.25)),
                        const SizedBox(height: 4),
                        Text('${rupiah(group.minPrice.toInt())} – ${rupiah(group.maxPrice.toInt())}', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 14, color: kDeep)),
                      ],
                    ),
                  ),
                  Icon(expanded ? Icons.expand_less_rounded : Icons.expand_more_rounded, color: kDeep),
                ],
              ),
            ),
          ),
          if (expanded) ...[
            const Divider(height: 1),
            ...group.suppliers.take(8).map((s) => _SupplierRow(supplier: s, productName: group.name)),
            if (group.suppliers.length > 8)
              Padding(
                padding: const EdgeInsets.all(10),
                child: Text('+${group.suppliers.length - 8} toko lainnya', textAlign: TextAlign.center, style: const TextStyle(fontSize: 10, color: kMuted)),
              ),
          ],
        ],
      ),
    );
  }
}

class _SupplierRow extends StatelessWidget {
  const _SupplierRow({required this.supplier, required this.productName});

  final JastipCompareSupplier supplier;
  final String productName;

  @override
  Widget build(BuildContext context) {
    final cart = context.watch<CartStore>();
    final canAdd = supplier.odooId != null && supplier.odooId! > 0;
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(supplier.storeName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kDeep)),
                Text('${supplier.uom} • ${supplier.since.isEmpty ? 'harga toko' : 'harga per ${supplier.since}'}', style: const TextStyle(fontSize: 8.5, color: kMuted)),
              ],
            ),
          ),
          Text(rupiah(supplier.price.toInt()), style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: kInk)),
          const SizedBox(width: 8),
          if (canAdd)
            InkWell(
              onTap: () {
                cart.add(odooId: supplier.odooId!, name: productName, price: supplier.price);
                ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Ditambahkan: $productName (${supplier.storeName})')));
              },
              borderRadius: BorderRadius.circular(99),
              child: Container(width: 32, height: 32, decoration: BoxDecoration(color: kGold, borderRadius: BorderRadius.circular(99), border: Border.all(color: kInk, width: 1.6)), child: const Icon(Icons.add_rounded, size: 18, color: kInk)),
            )
          else
            const SizedBox(width: 32, height: 32),
        ],
      ),
    );
  }
}
