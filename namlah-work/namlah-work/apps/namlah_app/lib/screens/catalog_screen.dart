import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';

import '../api_client.dart';
import '../cart.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';
import '../widgets/product_image.dart';
import 'cart_screen.dart';

class CatalogScreen extends StatefulWidget {
  const CatalogScreen({super.key});

  @override
  State<CatalogScreen> createState() => _CatalogScreenState();
}

enum _SortMode { defaultOrder, name, priceAsc, priceDesc, stock, nearest }

class _CatalogScreenState extends State<CatalogScreen> {
  final _search = TextEditingController();
  final _searchFocus = FocusNode();
  final _banner = BannerCollapseController();
  List<NamlahProduct> _products = const [];
  bool _loading = true;
  String? _error;

  // GPS / lokasi pengguna
  LatLng _userLocation = const LatLng(-8.172, 113.699); // default: Jember
  bool _gpsActive = false;
  double? _radiusKm; // null = semua jarak

  // Tree kategori (dari server — multi-level)
  String? _categoryPath;
  List<CategoryNode> _treeRoots = const [];
  Map<String, int> _catCounts = const {};

  // Filter
  String? _storeFilter;
  String _origin = 'semua'; // semua | saya | mega | mitra
  double? _priceMin;
  double? _priceMax;
  bool _inStockOnly = false;
  bool _usedgoodsOnly = false;
  _SortMode _sort = _SortMode.defaultOrder;

  // Server-side paginasi (offset) — kategori memakai filter server supaya
  // jumlah yang tampil cocok dengan tree (mis. "Sayur (112)").
  final ScrollController _scroll = ScrollController();
  int _serverOffset = 0;
  bool _hasMore = false;
  int _serverTotal = 0;
  bool _loadingMore = false;

  @override
  void initState() {
    super.initState();
    _search.addListener(_onSearchChanged);
    _load();
    _loadGpsLocation();
    _scroll.addListener(_maybeLoadMore);
  }

  void _onSearchChanged() {
    if (mounted) setState(() {});
  }

  Future<void> _loadGpsLocation() async {
    try {
      final serviceEnabled = await Geolocator.isLocationServiceEnabled();
      if (!serviceEnabled) return;
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.deniedForever || permission == LocationPermission.denied) return;
      final pos = await Geolocator.getCurrentPosition(locationSettings: AndroidSettings(accuracy: LocationAccuracy.medium));
      if (!mounted) return;
      setState(() {
        _userLocation = LatLng(pos.latitude, pos.longitude);
        _gpsActive = true;
      });
    } catch (_) {
      /* pakai default Jember */
    }
  }

  @override
  void dispose() {
    _banner.dispose();
    _searchFocus.dispose();
    _search.removeListener(_onSearchChanged);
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
        final tree = await api.fetchCategoryTree();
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
      final page = await api.fetchCatalogPage(offset: 0, limit: 48, categoryPath: _categoryPath, forceRefresh: true);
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
        _error = 'Katalog belum bisa dimuat. Periksa koneksi lalu coba lagi.';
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
      final page = await api.fetchCatalogPage(offset: _serverOffset, limit: 48, categoryPath: _categoryPath);
      if (!mounted) return;
      setState(() {
        _products = [..._products, ...page.products];
        _serverOffset += page.products.length;
        _hasMore = page.hasMore;
        _serverTotal = page.total;
      });
    } catch (_) {/* biarkan user refresh/tarik */}
    if (!mounted) return;
    setState(() => _loadingMore = false);
  }

  /// Pecah complete_name Odoo menjadi segmen path yang bersih:
  /// "Alfagift / Alfagift · Makanan Ringan" → ["Alfagift", "Makanan Ringan"]
  /// "Amigoo Jember / Amigoo Jember · Philips" → ["Amigoo Jember", "Philips"]
  List<String> _splitPath(String raw) {
    final parts = raw.split(' / ').map((s) => s.trim()).where((s) => s.isNotEmpty).toList();
    if (parts.length >= 2) {
      final parent = parts[parts.length - 2].toLowerCase();
      final leaf = parts.last;
      if (leaf.toLowerCase().startsWith('$parent ·')) {
        parts[parts.length - 1] = leaf.substring(leaf.indexOf('·') + 1).trim();
      }
    }
    return parts;
  }

  List<String> _pathOf(NamlahProduct product) {
    final raw = product.categoryPath.isNotEmpty ? product.categoryPath : product.category;
    return _splitPath(raw);
  }

  List<String> get _stores => _products.map((p) => p.storeName).where((s) => s.trim().isNotEmpty).toSet().toList()..sort();

  bool _matchesTree(NamlahProduct p) {
    if (_categoryPath == null || _categoryPath!.isEmpty) return true;
    final wanted = _categoryPath!.toLowerCase().split(' / ').map((s) => s.trim()).where((s) => s.isNotEmpty).toList();
    if (wanted.isEmpty) return true;
    final segs = _pathOf(p).map((s) => s.toLowerCase()).toList();
    if (segs.length < wanted.length) return false;
    for (var i = 0; i < wanted.length; i++) {
      if (segs[i] != wanted[i]) return false;
    }
    return true;
  }

  bool _matchesFilters(NamlahProduct p) {
    if (_usedgoodsOnly && p.kind != 'usedgoods') return false;
    if (_inStockOnly && (p.stock == null || p.stock! <= 0)) return false;
    if (_priceMin != null && p.price < _priceMin!) return false;
    if (_priceMax != null && p.price > _priceMax!) return false;
    if (_storeFilter != null && p.storeName != _storeFilter) return false;
    if (_radiusKm != null) {
      if (p.storeLat == null || p.storeLng == null) return false;
      final d = Distance().as(LengthUnit.Kilometer, _userLocation, LatLng(p.storeLat!, p.storeLng!));
      if (d > _radiusKm!) return false;
    }
    if (_origin != 'semua') {
      final me = context.read<ApiClient>().identity?.koloniCode ?? '';
      if (_origin == 'saya' && p.koloniCode != me) return false;
      if (_origin == 'mega' && p.koloniCode != 'mega_lokalkaryabakti') return false;
      if (_origin == 'mitra' && p.koloniCode != 'koloni_mitramart') return false;
    }
    return true;
  }

  List<NamlahProduct> get _visible {
    final query = _search.text.trim().toLowerCase();
    final filtered = _products.where((p) {
      if (!_matchesTree(p)) return false;
      if (!_matchesFilters(p)) return false;
      if (query.isNotEmpty && !'${p.name} ${p.storeName} ${p.category} ${p.categoryPath}'.toLowerCase().contains(query)) return false;
      return true;
    }).toList();
    switch (_sort) {
      case _SortMode.name:
        filtered.sort((a, b) => a.name.toLowerCase().compareTo(b.name.toLowerCase()));
        break;
      case _SortMode.priceAsc:
        filtered.sort((a, b) => a.price.compareTo(b.price));
        break;
      case _SortMode.priceDesc:
        filtered.sort((a, b) => b.price.compareTo(a.price));
        break;
      case _SortMode.stock:
        filtered.sort((a, b) => (b.stock ?? 0).compareTo(a.stock ?? 0));
        break;
      case _SortMode.nearest:
        filtered.sort((a, b) {
          double distanceOf(NamlahProduct p) => (p.storeLat == null || p.storeLng == null) ? 9999 : Distance().as(LengthUnit.Kilometer, _userLocation, LatLng(p.storeLat!, p.storeLng!));
          return distanceOf(a).compareTo(distanceOf(b));
        });
        break;
      case _SortMode.defaultOrder:
        break;
    }
    return filtered;
  }

  int get _activeFilterCount {
    var n = 0;
    if (_usedgoodsOnly) n++;
    if (_inStockOnly) n++;
    if (_priceMin != null || _priceMax != null) n++;
    if (_storeFilter != null) n++;
    if (_origin != 'semua') n++;
    if (_radiusKm != null) n++;
    if (_sort != _SortMode.defaultOrder) n++;
    return n;
  }

  int get _usedgoodsCount => _products.where((p) => p.kind == 'usedgoods').length;

  void _clearFilters() {
    final hadCategory = _categoryPath != null;
    setState(() {
      _priceMin = null;
      _priceMax = null;
      _inStockOnly = false;
      _usedgoodsOnly = false;
      _storeFilter = null;
      _origin = 'semua';
      _radiusKm = null;
      _sort = _SortMode.defaultOrder;
      if (hadCategory) _categoryPath = null;
    });
    if (hadCategory) _load();
  }

  Future<void> _openFilterSheet() async {
    await showModalBottomSheet<void>(
      context: context,
      backgroundColor: kCream,
      isScrollControlled: true,
      showDragHandle: true,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
      builder: (sheetContext) => _FilterSheet(
        origin: _origin,
        priceMin: _priceMin,
        priceMax: _priceMax,
        inStockOnly: _inStockOnly,
        store: _storeFilter,
        sort: _sort,
        stores: _stores,
        onApply: ({required double? priceMin, required double? priceMax, required String? store, required String? origin, required bool inStockOnly, required _SortMode sort, required double? radiusKm}) {
          setState(() {
            _priceMin = priceMin;
            _priceMax = priceMax;
            _storeFilter = store;
            _origin = origin ?? 'semua';
            _inStockOnly = inStockOnly;
            _sort = sort;
            _radiusKm = radiusKm;
          });
        },
        radiusKm: _radiusKm,
        gpsActive: _gpsActive,
        onReset: () {
          _clearFilters();
          Navigator.of(sheetContext).pop();
        },
      ),
    ); // sheet tertutup — state sudah diperbarui lewat onApply
  }

  void _openCategorySheet() {
    showModalBottomSheet<void>(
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
          totalCount: _products.length,
          onSelect: (path) {
            Navigator.of(ctx).pop();
            setState(() {
              _categoryPath = path;
            });
            _load();
          },
        ),
      ),
    );
  }

  Widget _buildHeroControls() {
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        HeroSearchField(
          controller: _search,
          focusNode: _searchFocus,
          hintText: 'Cari produk, toko, atau kode…',
        ),
        const SizedBox(height: 10),
        SizedBox(
          height: 38,
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            physics: const BouncingScrollPhysics(),
            child: Row(
              children: [
                HeroChip(
                  label: _categoryPath == null
                      ? 'Semua kategori ($_serverTotal)'
                      : '${_categoryPath!.split(' / ').last} (${_catCounts[_categoryPath] ?? _serverTotal})',
                  icon: Icons.account_tree_rounded,
                  active: _categoryPath != null,
                  onTap: _openCategorySheet,
                ),
                if (_usedgoodsCount > 0)
                  HeroChip(
                    label: 'Bekas $_usedgoodsCount',
                    icon: Icons.recycling_rounded,
                    active: _usedgoodsOnly,
                    onTap: () => setState(() => _usedgoodsOnly = !_usedgoodsOnly),
                  ),
                HeroChip(
                  label: _activeFilterCount > 0 ? 'Filter ($_activeFilterCount)' : 'Filter',
                  icon: Icons.tune_rounded,
                  active: _activeFilterCount > 0,
                  onTap: _openFilterSheet,
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final cart = context.watch<CartStore>();
    final api = context.watch<ApiClient>();
    final identity = api.identity;
    final koloni = identity?.koloniCode?.trim() ?? '';
    final name = (identity?.name?.trim().isNotEmpty ?? false) ? identity!.name!.trim() : 'Semut';
    final role = identity?.roleCode ?? '';
    final semutId = identity?.semutId ?? '';

    return Scaffold(
      backgroundColor: kCream,
      floatingActionButton: _CartFab(count: cart.count, total: cart.total),
      body: NotificationListener<ScrollNotification>(
        onNotification: _banner.handleScroll,
        child: Column(
          children: [
            AppHeroBanner(
              controller: _banner,
              name: name,
              koloni: koloni,
              role: role,
              semutId: semutId,
              pageTitle: 'Katalog Koloni',
              onBack: () => Navigator.of(context).maybePop(),
              controls: _buildHeroControls(),
            ),
            Expanded(
              child: RefreshIndicator(
                onRefresh: _load,
                color: kGreen,
                child: _buildBody(_visible),
              ),
            ),
          ],
        ),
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
          const SizedBox(height: 14),
          Center(child: OutlinedButton(onPressed: _load, child: const Text('Muat ulang'))),
        ],
      );
    }
    if (visible.isEmpty) {
      return ListView(
        children: const [
          SizedBox(height: 90),
          Icon(Icons.inventory_2_outlined, size: 44, color: kMuted),
          SizedBox(height: 10),
          Padding(padding: EdgeInsets.symmetric(horizontal: 32), child: Text('Tidak ada produk cocok dengan filter/kategori ini. Coba kata kunci lain, atau reset filter.', textAlign: TextAlign.center)),
        ],
      );
    }
    return LayoutBuilder(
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
                    itemBuilder: (context, index) => _ProductCard(product: visible[index]),
                  ),
                ),
                if (_loadingMore || _hasMore)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 150, top: 2),
                    child: Center(
                      child: _loadingMore
                          ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen))
                          : const Text('Gulir untuk memuat lebih banyak…', style: TextStyle(fontSize: 10, color: kMuted, fontWeight: FontWeight.w600)),
                    ),
                  ),
              ],
            ),
          ),
        );
      },
    );
  }
}

/// Bottom sheet filter: harga, stok, koloni asal, toko, urutan.
class _FilterSheet extends StatefulWidget {
  final String origin;
  final double? priceMin;
  final double? priceMax;
  final bool inStockOnly;
  final String? store;
  final _SortMode sort;
  final List<String> stores;
  final double? radiusKm;
  final bool gpsActive;
  final void Function({required double? priceMin, required double? priceMax, required String? store, required String? origin, required bool inStockOnly, required _SortMode sort, required double? radiusKm}) onApply;
  final VoidCallback onReset;

  const _FilterSheet({
    required this.origin,
    required this.priceMin,
    required this.priceMax,
    required this.inStockOnly,
    required this.store,
    required this.sort,
    required this.stores,
    required this.radiusKm,
    required this.gpsActive,
    required this.onApply,
    required this.onReset,
  });

  @override
  State<_FilterSheet> createState() => _FilterSheetState();
}

class _FilterSheetState extends State<_FilterSheet> {
  late String _origin;
  late bool _inStockOnly;
  late String? _store;
  late _SortMode _sort;
  double? _radiusKm;
  final _minCtrl = TextEditingController();
  final _maxCtrl = TextEditingController();

  // Preset harga (dalam rupiah)
  static const _presets = [
    (label: 'Semua', min: null, max: null),
    (label: '< 25 rb', min: null, max: 25000.0),
    (label: '25–50 rb', min: 25000.0, max: 50000.0),
    (label: '50–100 rb', min: 50000.0, max: 100000.0),
    (label: '> 100 rb', min: 100000.0, max: null),
  ];

  @override
  void initState() {
    super.initState();
    _origin = widget.origin;
    _inStockOnly = widget.inStockOnly;
    _store = widget.store;
    _sort = widget.sort;
    _radiusKm = widget.radiusKm;
    if (widget.priceMin != null) _minCtrl.text = widget.priceMin!.toStringAsFixed(0);
    if (widget.priceMax != null) _maxCtrl.text = widget.priceMax!.toStringAsFixed(0);
  }

  @override
  void dispose() {
    _minCtrl.dispose();
    _maxCtrl.dispose();
    super.dispose();
  }

  void _applyPreset(double? min, double? max) {
    setState(() {
      _minCtrl.text = min == null ? '' : min.toStringAsFixed(0);
      _maxCtrl.text = max == null ? '' : max.toStringAsFixed(0);
    });
  }

  void _submit() {
    widget.onApply(
      priceMin: double.tryParse(_minCtrl.text.trim()),
      priceMax: double.tryParse(_maxCtrl.text.trim()),
      store: _store,
      origin: _origin,
      inStockOnly: _inStockOnly,
      sort: _sort,
      radiusKm: _radiusKm,
    );
    Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: SingleChildScrollView(
        padding: EdgeInsets.fromLTRB(20, 4, 20, MediaQuery.of(context).viewInsets.bottom + 18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                const Expanded(child: Text('Filter Katalog', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900, color: kDeep))),
                TextButton(onPressed: widget.onReset, child: const Text('Reset')),
              ],
            ),
            const SizedBox(height: 4),
            const Text('HARGA', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.1, color: kMuted)),
            const SizedBox(height: 6),
            Wrap(
              spacing: 8,
              runSpacing: 6,
              children: [
                for (final preset in _presets)
                  ChoiceChip(
                    label: Text(preset.label),
                    selected: _matchesPreset(preset.min, preset.max),
                    onSelected: (_) => _applyPreset(preset.min, preset.max),
                    selectedColor: kGreen,
                    labelStyle: TextStyle(color: _matchesPreset(preset.min, preset.max) ? Colors.white : kDeep, fontWeight: FontWeight.w800),
                  ),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(child: TextField(controller: _minCtrl, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Min (Rp)', isDense: true))),
                const SizedBox(width: 8),
                Expanded(child: TextField(controller: _maxCtrl, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Maks (Rp)', isDense: true))),
              ],
            ),
            const SizedBox(height: 14),
            const Text('LOKASI (jarak toko dari Anda)', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.1, color: kMuted)),
            const SizedBox(height: 4),
            Text(
              widget.gpsActive ? 'Titik acuan: lokasi GPS perangkat' : 'Titik acuan: Jember (GPS tidak aktif)',
              style: const TextStyle(fontSize: 9.5, color: kMuted),
            ),
            const SizedBox(height: 6),
            Wrap(
              spacing: 8,
              runSpacing: 6,
              children: [
                for (final option in const [
                  (label: 'Semua', value: null),
                  (label: '< 5 km', value: 5.0),
                  (label: '< 10 km', value: 10.0),
                  (label: '< 25 km', value: 25.0),
                  (label: '< 50 km', value: 50.0),
                ])
                  ChoiceChip(
                    label: Text(option.label),
                    selected: _radiusKm == option.value,
                    onSelected: (_) => setState(() => _radiusKm = option.value),
                    selectedColor: kGreen,
                    labelStyle: TextStyle(color: _radiusKm == option.value ? Colors.white : kDeep, fontWeight: FontWeight.w800, fontSize: 11),
                  ),
              ],
            ),
            const SizedBox(height: 14),
            const Text('KETERSEDIAAN', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.1, color: kMuted)),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              value: _inStockOnly,
              onChanged: (value) => setState(() => _inStockOnly = value),
              title: const Text('Hanya yang tersedia'),
              subtitle: const Text('Sembunyikan stok habis/kosong'),
              activeThumbColor: kGreen,
            ),
            const SizedBox(height: 6),
            const Text('ASAL PRODUK', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.1, color: kMuted)),
            const SizedBox(height: 6),
            _ChoiceRow<String>(
              options: const [
                (value: 'semua', label: 'Semua'),
                (value: 'saya', label: 'Koloni saya'),
                (value: 'mega', label: 'Mega Koloni'),
                (value: 'mitra', label: 'Mitra Mart'),
              ],
              selected: _origin,
              onSelected: (value) => setState(() => _origin = value),
            ),
            const SizedBox(height: 6),
            const Text('TOKO', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.1, color: kMuted)),
            const SizedBox(height: 2),
            DropdownButtonFormField<String?>(
              initialValue: _store,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Toko/penyedia', isDense: true),
              items: [
                const DropdownMenuItem(value: null, child: Text('Semua toko')),
                for (final store in widget.stores) DropdownMenuItem(value: store, child: Text(store, overflow: TextOverflow.ellipsis)),
              ],
              onChanged: (value) => setState(() => _store = value),
            ),
            const SizedBox(height: 14),
            const Text('URUTKAN', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.1, color: kMuted)),
            const SizedBox(height: 6),
            _ChoiceRow<_SortMode>(
              options: const [
                (value: _SortMode.defaultOrder, label: 'Default'),
                (value: _SortMode.name, label: 'Nama A–Z'),
                (value: _SortMode.priceAsc, label: 'Harga termurah'),
                (value: _SortMode.priceDesc, label: 'Harga termahal'),
                (value: _SortMode.stock, label: 'Stok terbanyak'),
                (value: _SortMode.nearest, label: 'Terdekat'),
              ],
              selected: _sort,
              onSelected: (value) => setState(() => _sort = value),
            ),
            const SizedBox(height: 12),
            FilledButton(
              onPressed: _submit,
              style: FilledButton.styleFrom(backgroundColor: kGreen, minimumSize: const Size.fromHeight(48)),
              child: const Text('Terapkan Filter', style: TextStyle(fontWeight: FontWeight.w800)),
            ),
          ],
        ),
      ),
    );
  }

  bool _matchesPreset(double? min, double? max) {
    final curMin = double.tryParse(_minCtrl.text.trim());
    final curMax = double.tryParse(_maxCtrl.text.trim());
    return curMin == min && curMax == max;
  }
}

/// Baris chip pilihan (pengganti RadioListTile yang deprecated).
class _ChoiceRow<T> extends StatelessWidget {
  final List<({T value, String label})> options;
  final T selected;
  final ValueChanged<T> onSelected;

  const _ChoiceRow({required this.options, required this.selected, required this.onSelected});

  @override
  Widget build(BuildContext context) {
    return Wrap(
      spacing: 8,
      runSpacing: 6,
      children: options
          .map((option) => ChoiceChip(
                label: Text(option.label),
                selected: option.value == selected,
                onSelected: (_) => onSelected(option.value),
                selectedColor: kGreen,
                labelStyle: TextStyle(color: option.value == selected ? Colors.white : kDeep, fontWeight: FontWeight.w800, fontSize: 11),
              ))
          .toList(),
    );
  }
}

class _ProductCard extends StatelessWidget {
  final NamlahProduct product;

  const _ProductCard({required this.product});

  @override
  Widget build(BuildContext context) {
    final cart = context.read<CartStore>();
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => _showDetail(context, product),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Stack(
              children: [
                ProductImage(image: product.image, height: 88, width: double.infinity),
                if (product.price == 0)
                  const Positioned(
                    top: 6,
                    left: 6,
                    child: DecoratedBox(
                      decoration: BoxDecoration(color: kGold, borderRadius: BorderRadius.all(Radius.circular(8))),
                      child: Padding(
                        padding: EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                        child: Text('GRATIS', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w900, color: kDeep, letterSpacing: 0.6)),
                      ),
                    ),
                  ),
                if (product.kind == 'usedgoods')
                  const Positioned(
                    top: 6,
                    right: 6,
                    child: DecoratedBox(
                      decoration: BoxDecoration(color: kDeep, borderRadius: BorderRadius.all(Radius.circular(8))),
                      child: Padding(
                        padding: EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                        child: Text('BEKAS', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w900, color: kGold, letterSpacing: 0.6)),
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
                    Text(product.price == 0 ? 'GRATIS' : (product.formattedPrice.isNotEmpty ? product.formattedPrice : rupiah(product.price)),
                        style: TextStyle(fontSize: product.price == 0 ? 13.5 : 12, fontWeight: FontWeight.w900, color: product.price == 0 ? const Color(0xFFB58B2A) : kGreen)),
                    const Spacer(),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Expanded(child: Text(product.kind == 'usedgoods' ? 'Bekas · ${product.category}' : product.category, maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(fontSize: 8, color: product.kind == 'usedgoods' ? const Color(0xFF8A5A00) : kMuted, fontWeight: FontWeight.w800))),
                        InkResponse(
                          radius: 16,
                          onTap: () {
                            cart.add(odooId: product.odooId, name: product.name, price: product.price, image: product.image);
                            ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('"${product.name}" masuk keranjang'), duration: const Duration(milliseconds: 1100)));
                          },
                          child: const CircleAvatar(radius: 13, backgroundColor: kDeep, child: Icon(Icons.add_rounded, size: 15, color: kGold)),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _showDetail(BuildContext context, NamlahProduct product) {
    final cart = context.read<CartStore>();
    var qty = 1;
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: kCream,
      showDragHandle: true,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
      builder: (context) => StatefulBuilder(
        builder: (context, setSheetState) => SafeArea(
          child: Padding(
            padding: EdgeInsets.fromLTRB(18, 0, 18, MediaQuery.of(context).viewInsets.bottom + 14),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Stack(
                  children: [
                    ProductImage(image: product.image, height: 180, width: double.infinity, borderRadius: BorderRadius.circular(16)),
                    if (product.price == 0)
                      const Positioned(
                        top: 8,
                        left: 8,
                        child: DecoratedBox(
                          decoration: BoxDecoration(color: kGold, borderRadius: BorderRadius.all(Radius.circular(10))),
                          child: Padding(
                            padding: EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                            child: Text('GRATIS', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: kDeep, letterSpacing: 0.7)),
                          ),
                        ),
                      ),
                    if (product.kind == 'usedgoods')
                      const Positioned(
                        top: 8,
                        right: 8,
                        child: DecoratedBox(
                          decoration: BoxDecoration(color: kDeep, borderRadius: BorderRadius.all(Radius.circular(10))),
                          child: Padding(
                            padding: EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                            child: Text('BEKAS', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w900, color: kGold, letterSpacing: 0.7)),
                          ),
                        ),
                      ),
                  ],
                ),
                const SizedBox(height: 12),
                Text(product.name, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800, color: kDeep)),
                const SizedBox(height: 2),
                Text('${product.storeName} · ${product.category}', style: const TextStyle(fontSize: 11.5, color: kMuted)),
                const SizedBox(height: 8),
                Text(product.price == 0 ? 'GRATIS' : (product.formattedPrice.isNotEmpty ? product.formattedPrice : rupiah(product.price)),
                    style: TextStyle(fontSize: 19, fontWeight: FontWeight.w900, color: product.price == 0 ? const Color(0xFFB58B2A) : kGreen)),
                const SizedBox(height: 14),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text('Jumlah', style: TextStyle(fontWeight: FontWeight.w800)),
                    Row(
                      children: [
                        IconButton(onPressed: () => setSheetState(() => qty = (qty - 1).clamp(1, 999)), icon: const Icon(Icons.remove_circle_outline_rounded)),
                        Text('$qty', style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900)),
                        IconButton(onPressed: () => setSheetState(() => qty = (qty + 1).clamp(1, 999)), icon: const Icon(Icons.add_circle_outline_rounded)),
                      ],
                    ),
                  ],
                ),
                FilledButton.icon(
                  onPressed: () {
                    cart.add(odooId: product.odooId, name: product.name, price: product.price, image: product.image, qty: qty);
                    Navigator.of(context).pop();
                    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$qty × "${product.name}" masuk keranjang'), duration: const Duration(milliseconds: 1200)));
                  },
                  icon: const Icon(Icons.add_shopping_cart_rounded),
                  label: const Text('Tambah ke Keranjang'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _CartFab extends StatelessWidget {
  final int count;
  final double total;

  const _CartFab({required this.count, required this.total});

  @override
  Widget build(BuildContext context) {
    if (count == 0) return const SizedBox.shrink();
    return FloatingActionButton.extended(
      heroTag: 'cart-fab',
      backgroundColor: kDeep,
      foregroundColor: kGold,
      onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CartScreen())),
      icon: Badge(
        label: Text('$count'),
        backgroundColor: const Color(0xFFFF5340),
        child: const Icon(Icons.shopping_cart_rounded),
      ),
      label: Text(rupiah(total), style: const TextStyle(fontWeight: FontWeight.w900)),
    );
  }
}
