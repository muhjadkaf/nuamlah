import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/banner_controls.dart';
import '../widgets/empty_state.dart';
import '../widgets/product_image.dart';
import '../widgets/hero_banner.dart';

/// Katalog Jastip â€” etalase PRODUK TOKO LUAR (Alfamart, MR DIY, dll)
/// yang dipegang tim Namlah untuk jasa titip (jastip). Display-only:
/// barang dibelikan di toko luar, lalu diantarkan ke koloni.
class JastipScreen extends StatefulWidget {
  const JastipScreen({super.key});

  @override
  State<JastipScreen> createState() => _JastipScreenState();
}

class _JastipScreenState extends State<JastipScreen> {
  final _banner = BannerCollapseController();
  final _search = TextEditingController();
  final _scroll = ScrollController();
  List<NamlahProduct> _products = const [];
  bool _loading = true;
  bool _loadingMore = false;
  bool _hasMore = false;
  int _serverTotal = 0;
  int _serverOffset = 0;
  String? _error;

  // Tree kategori (dari server â€” scope jastip)
  String? _categoryPath;
  List<CategoryNode> _treeRoots = const [];
  Map<String, int> _catCounts = const {};

  @override
  void initState() {
    super.initState();
    _load();
    _scroll.addListener(_maybeLoadMore);
  }

  @override
  void dispose() {
    _banner.dispose();
    _search.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      try {
        final tree = await api.fetchCategoryTree(scope: 'jastip');
        if (mounted) {
          setState(() {
            _treeRoots = tree;
            final counts = <String, int>{};
            void walk(List<CategoryNode> nodes) {
              for (final node in nodes) {
                counts[node.path] = node.count;
                walk(node.children);
              }
            }
            walk(tree);
            _catCounts = counts;
          });
        }
      } catch (_) {/* tree kategori opsional */}
      final page = await api.fetchCatalogPage(offset: 0, limit: 48, categoryPath: _categoryPath, scope: 'jastip', forceRefresh: true);
      if (!mounted) return;
      setState(() {
        _products = page.products;
        _serverOffset = page.products.length;
        _hasMore = page.hasMore;
        _serverTotal = page.total;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _error = 'Gagal memuat katalog jastip. Tarik ke bawah untuk coba lagi.';
        _loading = false;
      });
    }
  }

  void _maybeLoadMore() {
    if (_loadingMore || !_hasMore || _loading) return;
    if (_scroll.position.extentAfter < 600) _loadMore();
  }

  Future<void> _loadMore() async {
    final api = context.read<ApiClient>();
    setState(() => _loadingMore = true);
    try {
      final page = await api.fetchCatalogPage(offset: _serverOffset, limit: 48, categoryPath: _categoryPath, scope: 'jastip');
      if (!mounted) return;
      setState(() {
        _products = [..._products, ...page.products];
        _serverOffset += page.products.length;
        _hasMore = page.hasMore;
        _serverTotal = page.total;
      });
    } catch (_) {/* biarkan user tarik-refresh */}
    if (!mounted) return;
    setState(() => _loadingMore = false);
  }

  List<NamlahProduct> get _visible {
    final query = _search.text.trim().toLowerCase();
    return _products.where((p) {
      if (query.isEmpty) return true;
      final hay = '${p.name} ${p.storeName} ${p.category} ${p.categoryPath} ${p.code}'.toLowerCase();
      return query.split(' ').every((w) => hay.contains(w));
    }).toList();
  }

  Future<void> _openCategorySheet() async {
    if (_treeRoots.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Tree kategori belum tersedia saat ini. Coba lagi nanti.')));
      return;
    }
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: kDeep,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(28))),
      builder: (ctx) => SizedBox(
        height: MediaQuery.of(ctx).size.height * 0.9,
        child: CategoryTreeSheet(
          palette: const CategoryTreePalette.namlah(),
          roots: _treeRoots,
          selectedPath: _categoryPath,
          totalCount: _serverTotal,
          onSelect: (path) {
            Navigator.of(ctx).pop();
            setState(() => _categoryPath = path);
            _load();
          },
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final visible = _visible;

    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Katalog Jastip',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(icon: Icons.refresh_rounded, onTap: _load, tooltip: 'Muat ulang'),
            ],
          ),
          Expanded(
            child: Scaffold(
      body: RefreshIndicator(
        onRefresh: _load,
        color: kGreen,
        child: _buildBody(visible),
      ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildBody(List<NamlahProduct> visible) {
    if (_loading) {
      return const Center(child: CircularProgressIndicator(color: kGreen));
    }
    if (_error != null) {
      return ListView(
        children: [
          const SizedBox(height: 80),
          const Icon(Icons.cloud_off_rounded, size: 44, color: kMuted),
          const SizedBox(height: 10),
          Padding(padding: const EdgeInsets.symmetric(horizontal: 32), child: Text(_error!, textAlign: TextAlign.center)),
          const SizedBox(height: 10),
          Center(child: OutlinedButton(onPressed: _load, child: const Text('Coba lagi'))),
        ],
      );
    }
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 8, 12, 6),
          child: TextField(
            controller: _search,
            onChanged: (_) => setState(() {}),
            decoration: bannerSearchDecoration(
              hintText: 'Cari produk, toko luar, atau kodeâ€¦',
              suffixIcon: _search.text.isNotEmpty
                  ? IconButton(icon: const Icon(Icons.close_rounded, size: 18, color: kMuted), onPressed: () { _search.clear(); setState(() {}); })
                  : null,
            ),
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 0, 12, 2),
          child: Row(
            children: [
              Expanded(
                child: InkWell(
                  onTap: _openCategorySheet,
                  borderRadius: BorderRadius.circular(14),
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                    decoration: BoxDecoration(
                      color: _categoryPath != null ? kGold : const Color(0x0F1F7A4D),
                      borderRadius: BorderRadius.circular(14),
                      border: Border.all(color: kGold.withValues(alpha: 0.7)),
                    ),
                    child: Row(
                      children: [
                        Icon(Icons.account_tree_rounded, size: 15, color: _categoryPath != null ? kDeep : kGreen),
                        const SizedBox(width: 6),
                        Expanded(
                          child: Text(
                            _categoryPath == null
                                ? 'Semua kategori ($_serverTotal)'
                                : '${_categoryPath!.split(' / ').last} (${_catCounts[_categoryPath] ?? _serverTotal})',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: _categoryPath != null ? kDeep : kDeep),
                          ),
                        ),
                        Icon(Icons.keyboard_arrow_down_rounded, size: 16, color: _categoryPath != null ? kDeep : kGreen),
                      ],
                    ),
                  ),
                ),
              ),
              if (_categoryPath != null)
                IconButton(
                  onPressed: () {
                    setState(() => _categoryPath = null);
                    _load();
                  },
                  icon: const Icon(Icons.close_rounded, size: 18, color: kMuted),
                ),
            ],
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 2, 12, 6),
          child: Row(
            children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: const BoxDecoration(color: kGold, borderRadius: BorderRadius.all(Radius.circular(6))),
                child: const Text('JASTIP', style: TextStyle(fontSize: 8, fontWeight: FontWeight.w900, color: kDeep, letterSpacing: 0.7)),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  _serverTotal > 0 ? '$_serverTotal produk toko luar Â· jasa titip' : 'Etalase toko luar Â· jasa titip',
                  style: const TextStyle(fontSize: 10, color: kMuted, fontWeight: FontWeight.w600),
                ),
              ),
            ],
          ),
        ),
        if (visible.isEmpty)
          Expanded(
            child: ListView(
              shrinkWrap: false,
              children: const [
                SizedBox(height: 60),
                EmptyState(icon: '📦', title: 'Produk tidak ditemukan', description: 'Coba kata kunci lain atau pilih kategori lain.'),
              ],
            ),
          )
        else
          Expanded(
            child: LayoutBuilder(
              builder: (context, constraints) {
                final w = constraints.maxWidth;
                final cols = w < 720 ? 2 : (w < 1120 ? 3 : 4);
                final ratio = w < 720 ? 0.82 : (w < 1120 ? 1.13 : 1.35);
                return Align(
                  alignment: Alignment.topCenter,
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 1280),
                    child: Column(
                      children: [
                        Expanded(
                          child: GridView.builder(
                            controller: _scroll,
                            padding: const EdgeInsets.fromLTRB(12, 4, 12, 12),
                            gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                              crossAxisCount: cols,
                              childAspectRatio: ratio,
                              mainAxisSpacing: 10,
                              crossAxisSpacing: 10,
                            ),
                            itemCount: visible.length,
                            itemBuilder: (context, i) => _JastipCard(product: visible[i], onTap: () => _showDetail(context, visible[i])),
                          ),
                        ),
                        if (_loadingMore || _hasMore)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 12, top: 2),
                            child: _loadingMore
                                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen))
                                : const Text('Gulir untuk memuat lebih banyakâ€¦', style: TextStyle(fontSize: 10, color: kMuted, fontWeight: FontWeight.w600)),
                          ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),
      ],
    );
  }

  void _showDetail(BuildContext context, NamlahProduct p) {
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: kCream,
      showDragHandle: true,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
      builder: (context) => SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(18, 12, 18, 18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ProductImage(image: p.image, height: 180, width: double.infinity, borderRadius: BorderRadius.circular(16)),
              const SizedBox(height: 12),
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: const BoxDecoration(color: kGold, borderRadius: BorderRadius.all(Radius.circular(6))),
                    child: const Text('JASTIP', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w900, color: kDeep, letterSpacing: 0.7)),
                  ),
                  const SizedBox(width: 10),
                  Text(p.formattedPrice, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w900, color: kGreen)),
                ],
              ),
              const SizedBox(height: 10),
              Text(p.name, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: kDeep)),
              const SizedBox(height: 4),
              Text('Toko asal: ${p.storeName.isNotEmpty ? p.storeName : 'Toko luar (jastip)'}', style: const TextStyle(fontSize: 12, color: kMuted)),
              if (p.categoryPath.isNotEmpty) Text('Kategori: ${p.categoryPath}', style: const TextStyle(fontSize: 11, color: kMuted)),
              const SizedBox(height: 10),
              const Text(
                'Barang jastip dibelikan oleh tim Namlah di toko luar (mis. Alfamart, MR DIY), lalu diantarkan ke koloni. Harga belum termasuk ongkir & upah titip.',
                style: TextStyle(fontSize: 10, color: kMuted, height: 1.5),
              ),
              const SizedBox(height: 14),
              SizedBox(
                width: double.infinity,
                child: FilledButton.icon(
                  onPressed: () {
                    Navigator.of(context).pop();
                    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
                      content: Text('Untuk memesan jastip, hubungi CS melalui menu Komunitas lalu sebut nama produk ini.'),
                      duration: Duration(seconds: 4),
                    ));
                  },
                  icon: const Icon(Icons.chat_rounded, size: 18),
                  label: const Text('Pesan via CS (Komunitas)'),
                  style: FilledButton.styleFrom(
                    backgroundColor: kGreen,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 13),
                    textStyle: const TextStyle(fontWeight: FontWeight.w800),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _JastipCard extends StatelessWidget {
  const _JastipCard({required this.product, required this.onTap});
  final NamlahProduct product;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Stack(
              children: [
                ProductImage(image: product.image, height: 88, width: double.infinity),
                const Positioned(
                  top: 6,
                  right: 6,
                  child: DecoratedBox(
                    decoration: BoxDecoration(color: kDeep, borderRadius: BorderRadius.all(Radius.circular(8))),
                    child: Padding(
                      padding: EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                      child: Text('JASTIP', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w900, color: kGold, letterSpacing: 0.6)),
                    ),
                  ),
                ),
              ],
            ),
            Expanded(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(8, 6, 8, 6),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(product.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, height: 1.15, color: kInk)),
                    const SizedBox(height: 2),
                    Text(product.formattedPrice, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: kGreen)),
                    const Spacer(),
                    Text(product.storeName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 8.5, color: kMuted)),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
