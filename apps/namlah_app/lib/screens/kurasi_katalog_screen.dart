import 'dart:async';

import 'package:flutter/material.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/chatter_sheet.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import '../widgets/hero_banner.dart';
import '../widgets/product_image.dart';

/// Kurasi Katalog — pindahkan produk antar katalog: Namlah koloni (published),
/// Jastip (toko eksternal), dan Barang Bekas. Fokus menu ini: *pemindahan*,
/// berbeda dengan Validasi Produk (review foto/deskripsi/harga sampai terbit).
class KurasiKatalogScreen extends StatefulWidget {
  const KurasiKatalogScreen({super.key});

  @override
  State<KurasiKatalogScreen> createState() => _KurasiKatalogScreenState();
}

class _KurasiKatalogScreenState extends State<KurasiKatalogScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tab;
  final _banner = BannerCollapseController();

  static const _tabs = <(String, String, String?)>[
    ('Namlah Koloni', 'koloni', null),
    ('Jastip', 'jastip', null),
    ('Barang Bekas', 'koloni', 'usedgoods'),
  ];

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: _tabs.length, vsync: this);
  }

  @override
  void dispose() {
    _banner.dispose();
    _tab.dispose();
    super.dispose();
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
                pageTitle: 'Kurasi Katalog',
                onBack: () => Navigator.of(context).maybePop(),
                controls: Padding(
                  padding: const EdgeInsets.fromLTRB(0, 0, 0, 10),
                  child: TabBar(
                    controller: _tab,
                    labelColor: kInk,
                    unselectedLabelColor: kMuted,
                    indicatorColor: kDeep,
                    tabs: [for (final t in _tabs) Tab(text: t.$1)],
                  ),
                ),
              ),
              Expanded(
                child: TabBarView(
                  controller: _tab,
                  children: [
                    for (final t in _tabs)
                      _MoverList(
                        scope: t.$2,
                        kind: t.$3,
                        key: ValueKey('mover-${t.$1}'),
                      ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _MoverList extends StatefulWidget {
  const _MoverList({super.key, required this.scope, this.kind});

  final String scope;
  final String? kind;

  @override
  State<_MoverList> createState() => _MoverListState();
}

class _MoverListState extends State<_MoverList>
    with AutomaticKeepAliveClientMixin {
  final _search = TextEditingController();
  final _scroll = ScrollController();
  final Set<int> _selected = {};
  Timer? _debounce;

  List<CatalogProduct> _items = const [];
  int _offset = 0;
  bool _hasMore = false;
  bool _loading = true;
  bool _loadingMore = false;
  bool _moving = false;
  String? _error;
  static const _limit = 24;

  @override
  bool get wantKeepAlive => true;

  @override
  void initState() {
    super.initState();
    _scroll.addListener(_onScroll);
    _search.addListener(_onSearch);
    _load();
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _search.dispose();
    _scroll.dispose();
    super.dispose();
  }

  void _onSearch() {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 350), () => _load());
  }

  void _onScroll() {
    if (!_scroll.hasClients) return;
    if (_scroll.position.pixels >= _scroll.position.maxScrollExtent - 220) {
      if (_hasMore && !_loadingMore && !_loading) _load(append: true);
    }
  }

  String get _q => _search.text.trim();

  Future<void> _load({bool append = false}) async {
    setState(() {
      if (append) {
        _loadingMore = true;
      } else {
        _items = [];
        _offset = 0;
        _hasMore = false;
        _loading = true;
        _error = null;
      }
    });
    final api = context.read<ApiClient>();
    try {
      final page = await api.fetchCatalogPage(
        offset: append ? _offset : 0,
        limit: _limit,
        scope: widget.scope == 'jastip' ? 'jastip' : null,
        kind: widget.kind,
        query: _q.isEmpty ? null : _q,
      );
      if (!mounted) return;
      setState(() {
        _items = append ? [..._items, ...page.products] : page.products;
        _offset = append
            ? _offset + page.products.length
            : page.products.length;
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

  void _toggle(int submissionId) {
    setState(() {
      _selected.contains(submissionId)
          ? _selected.remove(submissionId)
          : _selected.add(submissionId);
    });
  }

  Future<void> _openTargetSheet() async {
    final colonies = <ColonyOption>[];
    try {
      final api = context.read<ApiClient>();
      var page = await api.fetchColonies(limit: 100);
      colonies.addAll(page.colonies);
      while (page.hasMore && colonies.length < 400) {
        page = await api.fetchColonies(offset: colonies.length, limit: 100);
        colonies.addAll(page.colonies);
      }
    } catch (_) {
      /* koloni fallback — hanya Global & coding manual */
    }
    if (!mounted) return;
    final result =
        await showModalBottomSheet<
          ({String? koloniCode, String? kind, String? categoryPath})
        >(
          context: context,
          isScrollControlled: true,
          backgroundColor: kCream,
          showDragHandle: true,
          builder: (_) => _TargetSheet(colonies: colonies, scope: widget.scope),
        );
    if (result == null) return;
    await _move(result.koloniCode, result.kind, result.categoryPath);
  }

  Future<void> _move(
    String? koloniCode,
    String? kind,
    String? categoryPath,
  ) async {
    setState(() => _moving = true);
    final api = context.read<ApiClient>();
    final out = await api.moveProducts(
      submissionIds: _selected.toList(growable: false),
      koloniCode: koloniCode,
      categoryPath: categoryPath,
      kind: kind,
    );
    if (!mounted) return;
    setState(() => _moving = false);
    if (out.ok) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            out.failedCount > 0
                ? 'Pindah berhasil ${out.moved} produk · ${out.failedCount} gagal (lihat detail).'
                : '${out.moved} produk dipindah.',
          ),
        ),
      );
      setState(_selected.clear);
      await _load();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(out.error ?? 'Produk gagal dipindahkan.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    super.build(context); // AutomaticKeepAliveClientMixin
    final selectedCount = _selected.length;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 10, 12, 6),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _search,
                  decoration: const InputDecoration(
                    isDense: true,
                    hintText: 'Cari produk…',
                    prefixIcon: Icon(Icons.search_rounded, size: 18),
                  ),
                ),
              ),
              const SizedBox(width: 4),
              IconButton(
                tooltip: 'Pilih semua di layar',
                icon: Icon(
                  selectedCount > 0 &&
                          selectedCount >=
                              _items.where((p) => p.submissionId > 0).length
                      ? Icons.check_box_rounded
                      : Icons.check_box_outline_blank_rounded,
                  color: kDeep,
                ),
                onPressed: () {
                  setState(() {
                    final pageIds = _items
                        .where((p) => p.submissionId > 0)
                        .map((p) => p.submissionId)
                        .toList();
                    final allSelected =
                        pageIds.isNotEmpty && pageIds.every(_selected.contains);
                    if (allSelected) {
                      _selected.removeAll(pageIds);
                    } else {
                      _selected.addAll(pageIds);
                    }
                  });
                },
              ),
              IconButton(
                tooltip: 'Muat ulang',
                onPressed: () => _load(),
                icon: const Icon(Icons.refresh_rounded, color: kDeep),
              ),
            ],
          ),
        ),
        Expanded(child: _body()),
        if (selectedCount > 0)
          Container(
            padding: const EdgeInsets.fromLTRB(14, 8, 14, 12),
            decoration: BoxDecoration(
              color: kCream,
              border: Border(
                top: BorderSide(color: const Color(0xFFE4E8DE), width: 1),
              ),
            ),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    '$selectedCount produk dipilih',
                    style: const TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w800,
                      color: kDeep,
                    ),
                  ),
                ),
                TextButton(
                  onPressed: () => setState(_selected.clear),
                  child: const Text('Bersihkan'),
                ),
                const SizedBox(width: 6),
                FilledButton.icon(
                  onPressed: _moving ? null : _openTargetSheet,
                  style: FilledButton.styleFrom(
                    backgroundColor: kGreen,
                    foregroundColor: Colors.white,
                  ),
                  icon: _moving
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : const Icon(Icons.swap_horiz_rounded, size: 18),
                  label: const Text('Pindahkan'),
                ),
              ],
            ),
          ),
      ],
    );
  }

  Widget _body() {
    if (_loading) {
      return const Center(child: CircularProgressIndicator(color: kGreen));
    }
    if (_error != null) {
      return EmptyState(
        icon: '🛠',
        title: 'Katalog belum bisa dimuat',
        description: _error!,
        actionLabel: 'Muat ulang',
        onAction: () => _load(),
      );
    }
    if (_items.isEmpty) {
      return EmptyState(
        icon: '📦',
        title: 'Belum ada produk',
        description: 'Tidak ada produk di tab ini.',
        actionLabel: 'Muat ulang',
        onAction: () => _load(),
      );
    }
    return ListView.separated(
      controller: _scroll,
      padding: const EdgeInsets.fromLTRB(12, 2, 12, 16),
      itemCount: _items.length + (_loadingMore ? 1 : 0),
      separatorBuilder: (_, __) => const SizedBox(height: 8),
      itemBuilder: (context, index) {
        if (index >= _items.length) {
          return const Padding(
            padding: EdgeInsets.symmetric(vertical: 10),
            child: Center(
              child: CircularProgressIndicator(color: kGreen, strokeWidth: 2),
            ),
          );
        }
        final item = _items[index];
        final selectable = item.submissionId > 0;
        final checked = selectable && _selected.contains(item.submissionId);
        return Card(
          child: InkWell(
            borderRadius: BorderRadius.circular(14),
            onTap: selectable ? () => _toggle(item.submissionId) : null,
            child: Padding(
              padding: const EdgeInsets.all(10),
              child: Row(
                children: [
                  Checkbox(
                    value: checked,
                    onChanged: selectable
                        ? (_) => _toggle(item.submissionId)
                        : null,
                    activeColor: kGreen,
                  ),
                  const SizedBox(width: 6),
                  ProductImage(
                    image: item.image,
                    width: 46,
                    height: 46,
                    borderRadius: BorderRadius.circular(10),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          item.name,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 12,
                            fontWeight: FontWeight.w800,
                            height: 1.25,
                            color: kInk,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          [
                            if (item.category.isNotEmpty) item.category,
                            if (item.koloniCode.isNotEmpty) item.koloniCode,
                            item.kind,
                          ].join(' · '),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 9.5, color: kMuted),
                        ),
                        Text(
                          item.formattedPrice.isNotEmpty
                              ? item.formattedPrice
                              : rupiah(item.price),
                          style: const TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w900,
                            color: kGreen,
                          ),
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    onPressed: selectable
                        ? () => showChatterSheet(
                            context,
                            model: 'x_namlah.product.submission',
                            resId: item.submissionId,
                            title: item.name,
                          )
                        : null,
                    tooltip: 'Chatter',
                    icon: const Icon(
                      Icons.forum_rounded,
                      size: 19,
                      color: kMuted,
                    ),
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}

class _TargetSheet extends StatefulWidget {
  const _TargetSheet({required this.colonies, required this.scope});

  final List<ColonyOption> colonies;
  final String scope;

  @override
  State<_TargetSheet> createState() => _TargetSheetState();
}

class _TargetSheetState extends State<_TargetSheet> {
  String?
  _koloniCode; // null = tidak diubah; 'global' = lepas koloni; kode = set
  String? _kind; // null = tidak diubah
  String? _categoryPath; // null = tidak diubah
  String? _categoryError;

  Future<void> _pickCategory() async {
    List<CategoryNode> roots = const [];
    String? err;
    try {
      final api = context.read<ApiClient>();
      roots = await api.fetchCategoryTree(
        scope: widget.scope == 'jastip' ? 'jastip' : null,
      );
    } catch (e) {
      err = friendlyError(e);
    }
    if (!mounted) return;
    if (err != null) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(err)));
      return;
    }
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: const Color(0xFF0C2F21),
      builder: (_) => SizedBox(
        height: MediaQuery.of(context).size.height * 0.72,
        child: CategoryTreeSheet(
          roots: roots,
          selectedPath: _categoryPath,
          totalCount: 0,
          palette: const CategoryTreePalette.namlah(),
          onSelect: (path) {
            setState(() {
              _categoryPath = path;
              _categoryError = null;
            });
            Navigator.of(context).pop();
          },
        ),
      ),
    );
    if (!mounted) return;
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.fromLTRB(
        18,
        4,
        18,
        MediaQuery.of(context).viewInsets.bottom + 16,
      ),
      child: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Row(
              children: [
                Icon(Icons.swap_horiz_rounded, size: 20, color: kDeep),
                SizedBox(width: 8),
                Text(
                  'Pindahkan produk',
                  style: TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w800,
                    color: kDeep,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String?>(
              initialValue: _koloniCode,
              decoration: const InputDecoration(
                labelText: 'Koloni tujuan',
                isDense: true,
              ),
              isExpanded: true,
              items: <DropdownMenuItem<String?>>[
                const DropdownMenuItem<String?>(
                  value: null,
                  child: Text('Tidak diubah'),
                ),
                const DropdownMenuItem<String?>(
                  value: 'global',
                  child: Text('Global (semua koloni)'),
                ),
                for (final c in widget.colonies)
                  DropdownMenuItem<String?>(
                    value: c.koloniCode,
                    child: Text(
                      '${c.name} — ${c.koloniCode}',
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
              ],
              onChanged: (v) => setState(() => _koloniCode = v),
            ),
            const SizedBox(height: 10),
            DropdownButtonFormField<String?>(
              initialValue: _kind,
              decoration: const InputDecoration(
                labelText: 'Jenis produk (kind)',
                isDense: true,
              ),
              isExpanded: true,
              items: const <DropdownMenuItem<String?>>[
                DropdownMenuItem<String?>(
                  value: null,
                  child: Text('Tidak diubah'),
                ),
                DropdownMenuItem<String?>(
                  value: 'koloni',
                  child: Text('Namlah Koloni'),
                ),
                DropdownMenuItem<String?>(
                  value: 'jastip',
                  child: Text('Jastip'),
                ),
                DropdownMenuItem<String?>(
                  value: 'usedgoods',
                  child: Text('Barang Bekas'),
                ),
                DropdownMenuItem<String?>(
                  value: 'survey',
                  child: Text('Survey'),
                ),
                DropdownMenuItem<String?>(value: 'umkm', child: Text('UMKM')),
              ],
              onChanged: (v) => setState(() => _kind = v),
            ),
            const SizedBox(height: 10),
            OutlinedButton.icon(
              onPressed: _pickCategory,
              icon: const Icon(Icons.account_tree_rounded, size: 18),
              label: Text(
                _categoryPath == null
                    ? 'Pilih kategori…'
                    : 'Kategori: ${_categoryPath!.split(' / ').last}',
                overflow: TextOverflow.ellipsis,
              ),
            ),
            if (_categoryPath != null)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  _categoryPath!,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 10.5, color: kMuted),
                ),
              ),
            if (_categoryError != null)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  _categoryError!,
                  style: const TextStyle(
                    fontSize: 10.5,
                    color: Color(0xFFB3372A),
                  ),
                ),
              ),
            const SizedBox(height: 14),
            FilledButton.icon(
              onPressed: () {
                if (_koloniCode == null &&
                    _kind == null &&
                    _categoryPath == null) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(
                      content: Text(
                        'Pilih minimal satu: koloni, jenis, atau kategori.',
                      ),
                    ),
                  );
                  return;
                }
                Navigator.of(context).pop((
                  koloniCode: _koloniCode,
                  kind: _kind,
                  categoryPath: _categoryPath,
                ));
              },
              icon: const Icon(Icons.swap_horiz_rounded),
              label: const Text('Pindahkan'),
              style: FilledButton.styleFrom(
                backgroundColor: kGreen,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(vertical: 13),
              ),
            ),
            const SizedBox(height: 6),
            TextButton(
              onPressed: () => Navigator.of(context).pop(),
              child: const Text('Batal'),
            ),
          ],
        ),
      ),
    );
  }
}
