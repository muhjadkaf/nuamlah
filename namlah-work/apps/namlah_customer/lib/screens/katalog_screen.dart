import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../cart_actions.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/data_image.dart';
import '../widgets/city_badge.dart';
import 'package:namlah_shared/namlah_shared.dart' show CategoryNode, CategoryTreeSheet, CategoryTreePalette;
import 'detail_produk_screen.dart';
import 'keranjang_screen.dart';
import 'package:namlah_shared/namlah_shared.dart' show rupiah;

class KatalogScreen extends StatefulWidget {
  const KatalogScreen({super.key, this.jastip = false});

  /// true = katalog Jastip (jasa titip Mega Koloni), false = katalog LokalMart (koloni).
  final bool jastip;

  @override
  State<KatalogScreen> createState() => _KatalogScreenState();
}

class _KatalogScreenState extends State<KatalogScreen> {
  static const int _pageSize = 24;

  final _search = TextEditingController();
  final _scroll = ScrollController();
  Timer? _searchDebounce;

  List<CatalogProduct> _products = const [];
  String? _categoryPath;
  List<CategoryNode> _treeRoots = const [];
  Map<String, int> _catCounts = const {};
  int _total = 0;
  bool _hasMore = true;
  bool _loading = true;
  bool _loadingMore = false;
  bool _searching = false;
  bool _searchMode = false;
  String? _error;
  List<CartItem> _cart = const [];

  @override
  void initState() {
    super.initState();
    _scroll.addListener(_onScroll);
    _loadInitial();
    _loadCart();
  }

  @override
  void dispose() {
    _searchDebounce?.cancel();
    _search.dispose();
    _scroll.dispose();
    super.dispose();
  }

  void _onScroll() {
    if (_searchMode || _loading || _loadingMore || !_hasMore) return;
    final pos = _scroll.position;
    if (pos.pixels > pos.maxScrollExtent - 600) {
      _loadMore();
    }
  }

  String? get _activeCategoryPath => _categoryPath;

  /// Ambil halaman katalog sesuai mode (LokalMart vs Jastip).
  Future<CatalogPage> _fetchPage({int offset = 0, int limit = _pageSize, String? categoryPath, String? q}) {
    final api = context.read<ApiClient>();
    if (widget.jastip) return api.fetchJastipPage(offset: offset, limit: limit, q: q);
    return api.fetchCatalogPage(offset: offset, limit: limit, categoryPath: categoryPath, forceRefresh: offset == 0 && categoryPath == null);
  }

  Map<String, int> _indexCounts(List<CategoryNode> roots) {
    final out = <String, int>{};
    void walk(List<CategoryNode> nodes) {
      for (final node in nodes) {
        out[node.path] = node.count;
        walk(node.children);
      }
    }
    walk(roots);
    return out;
  }

  /// Muat katalog: tampilkan cache dulu (instan), lalu refresh halaman pertama di belakang layar.
  Future<void> _loadInitial() async {
    final api = context.read<ApiClient>();
    if (!widget.jastip) {
      try {
        final tree = await api.fetchCategoryTree();
        if (mounted) setState(() { _treeRoots = tree; _catCounts = _indexCounts(tree); });
      } catch (_) {/* tree kategori opsional */}
      final cached = await api.loadCatalogCache();
      if (cached != null && mounted) {
        setState(() {
          _products = cached.products;
          _total = cached.total;
          _hasMore = cached.hasMore;
          _loading = false;
          _error = null;
        });
      }
    }
    try {
      final page = await _fetchPage(offset: 0, limit: _pageSize, categoryPath: _activeCategoryPath);
      if (!mounted) return;
      setState(() {
        _products = page.products;
        _total = page.total;
        _hasMore = page.hasMore;
        _loading = false;
        _error = null;
      });
    } catch (e) {
      if (!widget.jastip && _products.isNotEmpty) return; // cache LokalMart masih layak tampil
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  Future<void> _reloadFirstPage() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final page = await _fetchPage(offset: 0, limit: _pageSize, categoryPath: _activeCategoryPath);
      if (!mounted) return;
      setState(() {
        _products = page.products;
        _total = page.total;
        _hasMore = page.hasMore;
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

  Future<void> _loadMore() async {
    setState(() => _loadingMore = true);
    try {
      final page = await _fetchPage(offset: _products.length, limit: _pageSize, categoryPath: _activeCategoryPath);
      if (!mounted) return;
      setState(() {
        final seen = _products.map((item) => item.odooId).toSet();
        _products = [..._products, ...page.products.where((item) => !seen.contains(item.odooId))];
        _total = page.total;
        _hasMore = page.hasMore;
        _loadingMore = false;
      });
    } catch (_) {
      if (mounted) {
        setState(() => _loadingMore = false);
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: const Text('Gagal memuat halaman berikutnya'), action: SnackBarAction(label: 'Coba lagi', onPressed: _loadMore), duration: const Duration(seconds: 4)));
      }
    }
  }

  Future<void> _runSearch(String query) async {
    final api = context.read<ApiClient>();
    setState(() => _searching = true);
    try {
      if (widget.jastip) {
        final page = await api.fetchJastipPage(offset: 0, limit: 48, q: query);
        if (!mounted) return;
        setState(() {
          _products = page.products;
          _total = page.total;
          _hasMore = page.hasMore;
          _searching = false;
          _error = null;
        });
        return;
      }
      final products = await api.fetchCatalog(query: query);
      if (!mounted) return;
      setState(() {
        _products = products;
        _total = products.length;
        _hasMore = false;
        _searching = false;
        _error = null;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _searching = false;
        _error = 'Pencarian gagal — periksa jaringan Anda';
      });
    }
  }

  void _onQueryChanged() {
    _searchDebounce?.cancel();
    final query = _search.text.trim();
    if (query.length < 2) {
      if (_searchMode) {
        setState(() => _searchMode = false);
        _reloadFirstPage(); // kembali ke mode jelajah
      }
      return;
    }
    setState(() => _searchMode = true);
    _searchDebounce = Timer(const Duration(milliseconds: 600), () => _runSearch(query));
  }

  void _openCategorySheet() {
    _searchDebounce?.cancel();
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: const Color(0xFF131316),
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
      builder: (ctx) => SizedBox(
        height: MediaQuery.of(ctx).size.height * 0.85,
        child: CategoryTreeSheet(
          palette: const CategoryTreePalette.lokalmart(),
          roots: _treeRoots,
          selectedPath: _categoryPath,
          totalCount: _total,
          onSelect: (path) {
            Navigator.of(ctx).pop();
            _onCategorySelect(path);
          },
        ),
      ),
    );
  }

  void _onCategorySelect(String? path) {
    _searchDebounce?.cancel();
    setState(() {
      _categoryPath = path;
      _searchMode = false;
      _search.clear();
      _products = const [];
      _hasMore = true;
    });
    _reloadFirstPage();
  }

  Future<void> _loadCart() async {
    final api = context.read<ApiClient>();
    final cart = await api.loadCart();
    if (!mounted) return;
    setState(() => _cart = cart);
  }

  int get _cartCount => _cart.fold(0, (s, i) => s + i.qty);

  List<CatalogProduct> get _visible {
    final query = _search.text.trim().toLowerCase();
    if (_searchMode || query.isEmpty) return _products;
    // Penyaringan lokal untuk teks pendek (hasil sudah dari server / kategori aktif).
    return _products.where((p) => '${p.name} ${p.code} ${p.storeName} ${p.category}'.toLowerCase().contains(query)).toList();
  }

  Future<void> _add(CatalogProduct p) async {
    final messenger = ScaffoldMessenger.of(context);
    final api = context.read<ApiClient>();
    try {
      final next = await addCatalogProductToCart(api, p);
      if (!mounted) return;
      setState(() => _cart = next);
      messenger.showSnackBar(SnackBar(content: Text('"${p.name}" masuk keranjang'), duration: const Duration(milliseconds: 900)));
    } catch (_) {
      if (!mounted) return;
      messenger.showSnackBar(const SnackBar(content: Text('Gagal menambah ke keranjang — coba lagi')));
    }
  }

  @override
  Widget build(BuildContext context) {
    final visible = _visible;

    return Scaffold(
      backgroundColor: kBg,
      appBar: widget.jastip
          ? null
          : AppBar(
              backgroundColor: kBg,
              foregroundColor: kInk,
              elevation: 0,
              title: const Text('Katalog Produk', style: TextStyle(fontFamily: kFontDisplay, color: kInk)),
              actions: [
                IconButton(
                  onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const KeranjangScreen())).then((_) => _loadCart()),
                  icon: Badge(isLabelVisible: _cartCount > 0, label: Text('$_cartCount'), backgroundColor: Colors.white, textColor: kBg, child: const Icon(Icons.shopping_cart_rounded, color: kInk)),
                ),
              ],
            ),
      body: Column(
        children: [
          if (widget.jastip) ...[
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 14, 16, 8),
              child: Row(
                children: [
                  const Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('Jastip Rute Koloni', style: TextStyle(fontFamily: kFontDisplay, fontSize: 17, fontWeight: FontWeight.w800, letterSpacing: -0.3, color: kInk)),
                        SizedBox(height: 3),
                        Text('Titip belanja searah perjalanan kurir semut', style: TextStyle(fontSize: 11.5, color: kMuted)),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                    decoration: BoxDecoration(color: kEmerald.withValues(alpha: 0.12), borderRadius: BorderRadius.circular(999), border: Border.all(color: kEmerald.withValues(alpha: 0.3))),
                    child: const Text('0% Ongkos', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: kEmerald)),
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 0, 16, 6),
              child: Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(color: kEmerald.withValues(alpha: 0.1), borderRadius: BorderRadius.circular(16), border: Border.all(color: kEmerald.withValues(alpha: 0.3))),
                child: Row(
                  children: [
                    Container(
                      width: 30,
                      height: 30,
                      decoration: BoxDecoration(color: kEmerald.withValues(alpha: 0.2), borderRadius: BorderRadius.circular(9)),
                      alignment: Alignment.center,
                      child: const Text('0%', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: kEmerald)),
                    ),
                    const SizedBox(width: 10),
                    const Expanded(
                      child: Text(
                        'Ongkos titip 100% diterima kurir koloni yang melintas searah rute Anda.',
                        style: TextStyle(fontSize: 11, color: kInk, height: 1.35),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 8, 14, 4),
            child: TextField(
              controller: _search,
              onChanged: (_) => _onQueryChanged(),
              decoration: InputDecoration(
                hintText: widget.jastip ? 'Cari jasa titip…' : 'Cari produk, toko, atau kode…',
                prefixIcon: const Icon(Icons.search_rounded, size: 20, color: kMuted),
                suffixIcon: _searching
                    ? const Padding(padding: EdgeInsets.all(12), child: SizedBox(height: 18, width: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white70)))
                    : (_search.text.isNotEmpty
                        ? IconButton(icon: const Icon(Icons.close_rounded, size: 18, color: kMuted), onPressed: () { _search.clear(); _onQueryChanged(); })
                        : null),
                border: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide(color: kLine)),
                enabledBorder: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide(color: kLine)),
                focusedBorder: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide(color: Colors.white, width: 1.4)),
              ),
            ),
          ),
          if (!widget.jastip)
          SizedBox(
            height: 48,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
              child: Row(
                children: [
                  Expanded(
                    child: InkWell(
                      onTap: _openCategorySheet,
                      borderRadius: BorderRadius.circular(999),
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
                        decoration: BoxDecoration(
                          color: _categoryPath != null ? kGold : kSurface2,
                          borderRadius: BorderRadius.circular(999),
                          border: Border.all(color: kLine),
                        ),
                        child: Row(
                          children: [
                            Icon(Icons.account_tree_rounded, size: 15, color: _categoryPath != null ? const Color(0xFF0A0A0B) : kMuted),
                            const SizedBox(width: 7),
                            Expanded(
                              child: Text(
                                _categoryPath == null
                                    ? 'Semua kategori ($_total)'
                                    : '${_categoryPath!.split(' / ').last} (${_catCounts[_categoryPath] ?? _total})',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: TextStyle(color: _categoryPath != null ? const Color(0xFF0A0A0B) : kInk, fontWeight: FontWeight.w800, fontSize: 12),
                              ),
                            ),
                            Icon(Icons.keyboard_arrow_down_rounded, size: 16, color: _categoryPath != null ? const Color(0xFF0A0A0B) : kMuted),
                          ],
                        ),
                      ),
                    ),
                  ),
                  if (_categoryPath != null)
                    IconButton(
                      onPressed: () => _onCategorySelect(null),
                      icon: const Icon(Icons.close_rounded, size: 18, color: kMuted),
                    ),
                ],
              ),
            ),
          ),
          if (_total > 0)
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 0, 16, 4),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      _searchMode ? '${visible.length} hasil pencarian' : '$_total produk · ${_treeRoots.length} kategori utama',
                      style: const TextStyle(fontSize: 10.5, color: kFaint, fontWeight: FontWeight.w600),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  if (_categoryPath != null)
                    TextButton.icon(
                      onPressed: () => _onCategorySelect(null),
                      icon: const Icon(Icons.close_rounded, size: 14, color: kMuted),
                      label: const Text('Hapus kategori', style: TextStyle(fontSize: 10.5, color: kMuted)),
                      style: TextButton.styleFrom(padding: EdgeInsets.zero, minimumSize: Size.zero, tapTargetSize: MaterialTapTargetSize.shrinkWrap),
                    ),
                ],
              ),
            ),
          if (_loadingMore) const SizedBox(height: 2, child: LinearProgressIndicator(color: Colors.white, backgroundColor: kSurface2, minHeight: 2)),
          Expanded(
            child: RefreshIndicator(
              color: Colors.white,
              onRefresh: () async {
                if (_searchMode) {
                  await _runSearch(_search.text.trim());
                } else {
                  await _reloadFirstPage();
                }
              },
              child: _loading
                  ? const Center(child: CircularProgressIndicator(color: Colors.white))
                  : _error != null && _products.isEmpty
                      ? ListView(children: [const SizedBox(height: 80), const Icon(Icons.cloud_off_rounded, size: 46, color: kFaint), const SizedBox(height: 10), Padding(padding: const EdgeInsets.symmetric(horizontal: 40), child: Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted))), const SizedBox(height: 16), Center(child: OutlinedButton(onPressed: () => _searchMode ? _runSearch(_search.text.trim()) : _reloadFirstPage(), child: const Text('Coba lagi')))])
                      : visible.isEmpty
                          ? ListView(children: const [SizedBox(height: 90), Icon(Icons.inventory_2_outlined, size: 46, color: kFaint), SizedBox(height: 10), Padding(padding: EdgeInsets.symmetric(horizontal: 40), child: Text('Tidak ada produk cocok.', textAlign: TextAlign.center, style: TextStyle(color: kMuted)))])
                          : GridView.builder(
                              controller: _scroll,
                              padding: const EdgeInsets.fromLTRB(12, 6, 12, 24),
                              gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                                crossAxisCount: 2,
                                childAspectRatio: 0.62,
                                mainAxisSpacing: 10,
                                crossAxisSpacing: 10,
                              ),
                              itemCount: visible.length,
                              itemBuilder: (context, index) => _ProductTile(product: visible[index], onAdd: _add, onOpen: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => DetailProdukScreen(product: visible[index]))).then((_) => _loadCart())),
                            ),
            ),
          ),
        ],
      ),
    );
  }
}

class _ProductTile extends StatelessWidget {
  final CatalogProduct product;
  final ValueChanged<CatalogProduct> onAdd;
  final VoidCallback onOpen;

  const _ProductTile({required this.product, required this.onAdd, required this.onOpen});

  @override
  Widget build(BuildContext context) {
    return Material(
      color: kSurface,
      borderRadius: BorderRadius.circular(18),
      child: InkWell(
        borderRadius: BorderRadius.circular(18),
        onTap: onOpen,
        child: Padding(
          padding: const EdgeInsets.all(8),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Expanded(child: DataImage(image: product.image, expand: true, radius: 12)),
              const SizedBox(height: 8),
              Text(product.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, height: 1.25, color: kInk)),
              const SizedBox(height: 4),
              if (product.availableCities.isNotEmpty)
                Padding(
                  padding: const EdgeInsets.only(bottom: 2),
                  child: CityBadge(cities: product.availableCities),
                ),
              Row(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Expanded(child: Text(product.formattedPrice.isNotEmpty ? product.formattedPrice : rupiah(product.price), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 12, color: kInk))),
                  Semantics(
                    button: true,
                    label: 'Tambah ${product.name} ke keranjang',
                    child: GestureDetector(
                      onTap: () => onAdd(product),
                      child: Container(
                        width: 26,
                        height: 26,
                        decoration: const BoxDecoration(color: Colors.white, shape: BoxShape.circle),
                        alignment: Alignment.center,
                        child: const Icon(Icons.add_rounded, size: 16, color: kBg),
                      ),
                    ),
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
