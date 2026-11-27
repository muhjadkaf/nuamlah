import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../api_client.dart';
import '../services/file_saver.dart';
import '../services/qr_exporter.dart';
import '../theme.dart';
import 'qr_form_screen.dart';

/// Manajemen QR Namlah — khusus Admin Institute.
/// Tab 1: daftar QR (cari, filter, CRUD, pilih banyak → export PNG/PDF).
/// Tab 2: kategori (kelola kategori + warna chip).
class QrManagerScreen extends StatefulWidget {
  const QrManagerScreen({super.key});

  @override
  State<QrManagerScreen> createState() => _QrManagerScreenState();
}

class _QrManagerScreenState extends State<QrManagerScreen> with SingleTickerProviderStateMixin {
  late final TabController _tab;

  final _search = TextEditingController();
  final _selected = <int>{};

  List<Map<String, dynamic>> _items = const [];
  List<Map<String, dynamic>> _categories = const [];
  bool _loading = true;
  String? _error;

  String _kindFilter = ''; // '', product, activity, custom
  String _statusFilter = ''; // '', active, draft
  int _categoryFilter = 0; // 0 = semua
  bool _selectionMode = false;

  bool get _isAdmin => (context.read<ApiClient>().identity?.roleCode ?? '').toLowerCase() == 'admin';

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 2, vsync: this);
    _search.addListener(() => setState(() {}));
    _load();
  }

  @override
  void dispose() {
    _tab.dispose();
    _search.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final results = await Future.wait([
        api.fetchQrCodes(limit: 500),
        api.fetchQrCategories(),
      ]);
      if (!mounted) return;
      setState(() {
        _items = (results[0] as ({List<Map<String, dynamic>> items, int total})).items;
        _categories = results[1] as List<Map<String, dynamic>>;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = '$e'.replaceAll('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  // ------------------------------------------------------------ filtering
  List<Map<String, dynamic>> _visibleItems() {
    final q = _search.text.trim().toLowerCase();
    return _items.where((item) {
      if (_kindFilter.isNotEmpty && item['kind'] != _kindFilter) return false;
      if (_statusFilter.isNotEmpty && item['status'] != _statusFilter) return false;
      if (_categoryFilter > 0 && (item['categoryId'] as num?)?.toInt() != _categoryFilter) return false;
      if (q.isEmpty) return true;
      final hay = [
        item['name'],
        item['code'],
        item['title'],
        item['body'],
        item['categoryName'],
        item['productName'],
      ].map((e) => (e as String? ?? '').toLowerCase()).join(' | ');
      return hay.contains(q);
    }).toList();
  }

  String _effectiveLabel(Map<String, dynamic> item) {
    final t = (item['title'] as String? ?? '').trim();
    if (t.isNotEmpty) return t;
    return (item['name'] as String? ?? 'QR').trim();
  }

  String _kindLabel(String kind) => switch (kind) {
        'product' => 'Produk',
        'activity' => 'Aktivitas',
        _ => 'Kustom',
      };

  IconData _kindIcon(String kind) => switch (kind) {
        'product' => Icons.shopping_bag_rounded,
        'activity' => Icons.flag_rounded,
        _ => Icons.interests_rounded,
      };

  void _toggleSelection(int id) {
    setState(() {
      if (!_selected.remove(id)) _selected.add(id);
      if (_selected.isEmpty) _selectionMode = false;
    });
  }

  void _toggleSelectAllVisible() {
    final visible = _visibleItems();
    final allSelected = visible.isNotEmpty && visible.every((i) => _selected.contains((i['id'] as num).toInt()));
    setState(() {
      if (allSelected) {
        for (final i in visible) {
          _selected.remove((i['id'] as num).toInt());
        }
        if (_selected.isEmpty) _selectionMode = false;
      } else {
        for (final i in visible) {
          _selected.add((i['id'] as num).toInt());
        }
        _selectionMode = true;
      }
    });
  }

  // --------------------------------------------------------------- actions
  Future<void> _openCreate() async {
    final changed = await Navigator.of(context).push<bool>(MaterialPageRoute(builder: (_) => const QrFormScreen()));
    if (changed == true) await _load();
  }

  Future<void> _openEdit(Map<String, dynamic> item) async {
    final changed = await Navigator.of(context).push<bool>(MaterialPageRoute(builder: (_) => QrFormScreen(existing: item)));
    if (changed == true) await _load();
  }

  Future<void> _confirmDelete(Map<String, dynamic> item) async {
    final api = context.read<ApiClient>();
    final name = (item['name'] as String? ?? 'QR').trim();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Hapus QR?'),
        content: Text('“$name” (kode ${item['code']}) akan dihapus permanen beserta statistik scan. Link yang sudah tercetak akan mati.'),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(false), child: const Text('Batal')),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Colors.redAccent),
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('Hapus'),
          ),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    try {
      await api.deleteQrCode((item['id'] as num).toInt());
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('QR dihapus.')));
      await _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))));
    }
  }

  Future<void> _downloadSinglePng(Map<String, dynamic> item) async {
    final spec = QrCardSpec(data: item['url'] as String, label: _effectiveLabel(item), code: item['code'] as String? ?? '');
    await _generateAndSave([spec], 'png-single', (specs) => renderQrCardPng(specs.first));
  }

  Future<void> _generateAndSave(List<QrCardSpec> specs, String kind, Future<Uint8List> Function(List<QrCardSpec>) build) async {
    setState(() => _generating = true);
    try {
      final bytes = await build(specs);
      if (!mounted) return;
      final filename = switch (kind) {
        'pdf' => 'QR-Namlah-${timestampSlug()}.pdf',
        'png-sheet' => 'QR-Namlah-lembar-${timestampSlug()}.png',
        _ => 'QR-Namlah-${specs.length == 1 ? (specs.first.code.isEmpty ? 'qr' : specs.first.code) : 'kartu'}-${timestampSlug()}.png',
      };
      final path = await saveBytes(bytes, filename);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(path == filename ? 'File diunduh: $filename' : 'Tersimpan di: $path'), duration: const Duration(seconds: 4)),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Gagal membuat file: $e')));
    } finally {
      if (mounted) setState(() => _generating = false);
    }
  }

  bool _generating = false;

  Future<void> _openExportSheet() async {
    final selectedItems = _items.where((i) => _selected.contains((i['id'] as num).toInt())).toList();
    if (selectedItems.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Pilih minimal 1 QR untuk diexport.')));
      return;
    }
    final labels = {for (final i in selectedItems) i['id']: _effectiveLabel(i)};
    final result = await showModalBottomSheet<({List<QrCardSpec> specs, String format})>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => _ExportSheet(items: selectedItems, initialLabels: labels),
    );
    if (result == null || !mounted) return;
    final (specs: specs, format: format) = result;
    if (format == 'pdf') {
      await _generateAndSave(specs, 'pdf', buildQrSheetPdf);
    } else if (specs.length == 1) {
      await _generateAndSave(specs, 'png-single', (s) => renderQrCardPng(s.first));
    } else {
      await _generateAndSave(specs, 'png-sheet', renderQrSheetPng);
    }
  }

  // ----------------------------------------------------------------- build
  @override
  Widget build(BuildContext context) {
    if (!_isAdmin) {
      return Scaffold(
        backgroundColor: kCream,
        appBar: AppBar(backgroundColor: kDeep, foregroundColor: kCream, title: const Text('QR Namlah')),
        body: const Center(
          child: Padding(
            padding: EdgeInsets.all(28),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.lock_rounded, size: 54, color: kMuted),
                SizedBox(height: 12),
                Text('Khusus Admin Institute', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 18, color: kInk)),
                SizedBox(height: 6),
                Text('Menu Manajemen QR hanya bisa dibuka oleh Administrator Institute (PT Lokal Karya Bakti).', textAlign: TextAlign.center, style: TextStyle(color: kMuted)),
              ],
            ),
          ),
        ),
      );
    }

    final visible = _visibleItems();
    final visibleSelected = visible.where((i) => _selected.contains((i['id'] as num).toInt())).length;

    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(
        backgroundColor: kDeep,
        foregroundColor: kCream,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('QR Namlah', style: TextStyle(fontWeight: FontWeight.w900)),
            Text('Engineering & export QR', style: TextStyle(fontSize: 10, color: kCream.withValues(alpha: 0.55))),
          ],
        ),
        actions: [
          if (_selectionMode)
            IconButton(
              tooltip: 'Pilih semua / lepas semua (yang tampil)',
              icon: Icon(visible.isNotEmpty && visibleSelected == visible.length ? Icons.deselect_rounded : Icons.select_all_rounded),
              onPressed: _toggleSelectAllVisible,
            )
          else
            IconButton(
              tooltip: 'Mode pilih banyak',
              icon: const Icon(Icons.checklist_rounded),
              onPressed: () => setState(() => _selectionMode = true),
            ),
          if (_selectionMode)
            IconButton(
              tooltip: 'Batalkan mode pilih',
              icon: const Icon(Icons.close_rounded),
              onPressed: () => setState(() {
                _selectionMode = false;
                _selected.clear();
              }),
            ),
          IconButton(tooltip: 'Muat ulang', icon: const Icon(Icons.refresh_rounded), onPressed: _load),
        ],
        bottom: TabBar(
          controller: _tab,
          labelColor: kGold,
          unselectedLabelColor: kCream.withValues(alpha: 0.55),
          indicatorColor: kGold,
          tabs: const [
            Tab(icon: Icon(Icons.qr_code_2_rounded), text: 'QR Code'),
            Tab(icon: Icon(Icons.category_rounded), text: 'Kategori'),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tab,
        children: [_buildQrTab(visible), _buildCategoryTab()],
      ),
      floatingActionButton: _selectionMode
          ? null
          : FloatingActionButton.extended(
              onPressed: _openCreate,
              backgroundColor: kGold,
              foregroundColor: kDeep,
              icon: const Icon(Icons.add_rounded),
              label: const Text('Tambah QR', style: TextStyle(fontWeight: FontWeight.w900)),
            ),
      bottomNavigationBar: _selectionMode
          ? SafeArea(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 10),
                child: Row(
                  children: [
                    Expanded(
                      child: Text('${_selected.length} QR dipilih', style: const TextStyle(fontWeight: FontWeight.w900, color: kInk)),
                    ),
                    FilledButton.icon(
                      onPressed: _generating ? null : _openExportSheet,
                      style: FilledButton.styleFrom(backgroundColor: kDeep, foregroundColor: kCream, padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 14), shape: const StadiumBorder()),
                      icon: _generating
                          ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: kCream))
                          : const Icon(Icons.picture_as_pdf_rounded),
                      label: Text(_generating ? 'Menggambar…' : 'Export', style: const TextStyle(fontWeight: FontWeight.w900)),
                    ),
                  ],
                ),
              ),
            )
          : null,
    );
  }

  Widget _buildQrTab(List<Map<String, dynamic>> visible) {
    if (_loading) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.cloud_off_rounded, size: 44, color: kMuted),
              const SizedBox(height: 10),
              Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted)),
              const SizedBox(height: 12),
              FilledButton.icon(onPressed: _load, icon: const Icon(Icons.refresh_rounded), label: const Text('Coba Lagi')),
            ],
          ),
        ),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: kGreen,
      child: CustomScrollView(
        slivers: [
          SliverToBoxAdapter(child: _buildFilterBar(visible.length)),
          if (visible.isEmpty)
            const SliverFillRemaining(
              hasScrollBody: false,
              child: Center(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.qr_code_2_rounded, size: 54, color: kMuted),
                    SizedBox(height: 10),
                    Text('Belum ada QR. Tekan “Tambah QR” untuk mulai.', textAlign: TextAlign.center, style: TextStyle(color: kMuted, fontWeight: FontWeight.w700)),
                  ],
                ),
              ),
            )
          else
            SliverPadding(
              padding: const EdgeInsets.fromLTRB(12, 4, 12, 96),
              sliver: SliverList.separated(
                itemCount: visible.length,
                separatorBuilder: (_, __) => const SizedBox(height: 8),
                itemBuilder: (context, i) => _buildCard(visible[i]),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildFilterBar(int visibleCount) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(12, 12, 12, 8),
      child: Column(
        children: [
          TextField(
            controller: _search,
            decoration: InputDecoration(
              hintText: 'Cari nama / kode / judul / produk…',
              prefixIcon: const Icon(Icons.search_rounded),
              isDense: true,
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(14)),
              filled: true,
              fillColor: Colors.white,
            ),
          ),
          const SizedBox(height: 8),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                _filterChip('Semua', _kindFilter.isEmpty && _statusFilter.isEmpty && _categoryFilter == 0, () {
                  setState(() {
                    _kindFilter = '';
                    _statusFilter = '';
                    _categoryFilter = 0;
                  });
                }),
                _filterChip('Produk', _kindFilter == 'product', () => setState(() => _kindFilter = _kindFilter == 'product' ? '' : 'product')),
                _filterChip('Aktivitas', _kindFilter == 'activity', () => setState(() => _kindFilter = _kindFilter == 'activity' ? '' : 'activity')),
                _filterChip('Kustom', _kindFilter == 'custom', () => setState(() => _kindFilter = _kindFilter == 'custom' ? '' : 'custom')),
                const SizedBox(width: 8),
                _filterChip('Aktif', _statusFilter == 'active', () => setState(() => _statusFilter = _statusFilter == 'active' ? '' : 'active')),
                _filterChip('Draft', _statusFilter == 'draft', () => setState(() => _statusFilter = _statusFilter == 'draft' ? '' : 'draft')),
                const SizedBox(width: 8),
                for (final c in _categories)
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: FilterChip(
                      selected: _categoryFilter == (c['id'] as num).toInt(),
                      label: Text(c['name'] as String),
                      avatar: CircleAvatar(radius: 6, backgroundColor: _hexColor(c['color'] as String? ?? '#1F7A4D')),
                      onSelected: (_) => setState(() => _categoryFilter = _categoryFilter == (c['id'] as num).toInt() ? 0 : (c['id'] as num).toInt()),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 4),
          Align(
            alignment: Alignment.centerLeft,
            child: Text('$visibleCount QR', style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
          ),
        ],
      ),
    );
  }

  Widget _filterChip(String label, bool selected, VoidCallback onTap) {
    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: FilterChip(selected: selected, label: Text(label), onSelected: (_) => onTap()),
    );
  }

  Color _hexColor(String hex) {
    final cleaned = hex.replaceFirst('#', '');
    final value = int.tryParse(cleaned.length == 6 ? 'FF$cleaned' : cleaned, radix: 16) ?? 0xFF1F7A4D;
    return Color(value);
  }

  Widget _buildCard(Map<String, dynamic> item) {
    final id = (item['id'] as num).toInt();
    final selected = _selected.contains(id);
    final kind = item['kind'] as String? ?? 'custom';
    final status = item['status'] as String? ?? 'draft';
    final scans = (item['scanCount'] as num?)?.toInt() ?? 0;
    final categoryColor = (item['categoryColor'] as String? ?? '').isNotEmpty ? _hexColor(item['categoryColor'] as String) : null;

    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(16),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () {
          if (_selectionMode) {
            _toggleSelection(id);
          } else {
            _openDetail(item);
          }
        },
        onLongPress: () {
          setState(() {
            _selectionMode = true;
            _selected.add(id);
          });
        },
        child: Container(
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: selected ? kGreen : const Color(0xFFE4E8DE), width: selected ? 2 : 1),
          ),
          child: Row(
            children: [
              if (_selectionMode)
                Checkbox(value: selected, onChanged: (_) => _toggleSelection(id), activeColor: kGreen),
              Container(
                width: 74,
                height: 74,
                padding: const EdgeInsets.all(4),
                decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE4E8DE))),
                child: QrImageView(
                  data: item['url'] as String? ?? '',
                  backgroundColor: Colors.white,
                  errorCorrectionLevel: QrErrorCorrectLevel.H,
                  eyeStyle: const QrEyeStyle(eyeShape: QrEyeShape.circle, color: kQrDeep),
                  dataModuleStyle: const QrDataModuleStyle(dataModuleShape: QrDataModuleShape.circle, color: kQrDeep),
                  embeddedImage: const AssetImage(kQrAssetLogo),
                  embeddedImageStyle: const QrEmbeddedImageStyle(size: Size(16, 16)),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(item['name'] as String? ?? '', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13, color: kInk)),
                    const SizedBox(height: 2),
                    Row(
                      children: [
                        Icon(_kindIcon(kind), size: 11, color: kMuted),
                        const SizedBox(width: 3),
                        Text(_kindLabel(kind), style: const TextStyle(fontSize: 10.5, color: kMuted, fontWeight: FontWeight.w700)),
                        if ((item['categoryName'] as String? ?? '').isNotEmpty) ...[
                          const SizedBox(width: 8),
                          Container(
                            width: 8,
                            height: 8,
                            decoration: BoxDecoration(color: categoryColor ?? kGreen, shape: BoxShape.circle),
                          ),
                          const SizedBox(width: 3),
                          Flexible(child: Text(item['categoryName'] as String, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5, color: kMuted, fontWeight: FontWeight.w700))),
                        ],
                      ],
                    ),
                    const SizedBox(height: 2),
                    Row(
                      children: [
                        Icon(Icons.qr_code_scanner_rounded, size: 11, color: kMuted),
                        const SizedBox(width: 3),
                        Text('$scans scan', style: const TextStyle(fontSize: 10, color: kMuted, fontWeight: FontWeight.w700)),
                        const Spacer(),
                        _statusDot(status),
                      ],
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

  Widget _statusDot(String status) {
    final active = status == 'active';
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: active ? const Color(0xFFE4F5EA) : const Color(0xFFFBF3D9),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        active ? 'AKTIF' : 'DRAFT',
        style: TextStyle(fontSize: 8.5, fontWeight: FontWeight.w900, letterSpacing: 0.8, color: active ? kGreen : const Color(0xFF8A6D1A)),
      ),
    );
  }

  Future<void> _openDetail(Map<String, dynamic> item) async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (sheetCtx) => _QrDetailSheet(
        item: item,
        effectiveLabel: _effectiveLabel(item),
        onEdit: () {
          Navigator.of(sheetCtx).pop();
          _openEdit(item);
        },
        onDelete: () {
          Navigator.of(sheetCtx).pop();
          _confirmDelete(item);
        },
        onDownload: () async {
          Navigator.of(sheetCtx).pop();
          await _downloadSinglePng(item);
        },
      ),
    );
  }

  // ------------------------------------------------------------ categories
  Widget _buildCategoryTab() {
    if (_loading) return const Center(child: CircularProgressIndicator(color: kGreen));
    final counts = <int, int>{};
    for (final i in _items) {
      final cid = (i['categoryId'] as num?)?.toInt() ?? 0;
      if (cid > 0) counts[cid] = (counts[cid] ?? 0) + 1;
    }
    return ListView(
      padding: const EdgeInsets.all(12),
      children: [
        if (_categories.isEmpty)
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 40),
            child: Center(child: Text('Belum ada kategori.\nTekan tombol + untuk menambahkan.', textAlign: TextAlign.center, style: TextStyle(color: kMuted, fontWeight: FontWeight.w700))),
          )
        else
          for (final c in _categories)
            Card(
              margin: const EdgeInsets.only(bottom: 8),
              child: ListTile(
                leading: CircleAvatar(backgroundColor: _hexColor(c['color'] as String? ?? '#1F7A4D'), child: const Icon(Icons.sell_rounded, color: Colors.white, size: 18)),
                title: Text(c['name'] as String? ?? '', style: const TextStyle(fontWeight: FontWeight.w800)),
                subtitle: Text('${counts[(c['id'] as num).toInt()] ?? 0} QR', style: const TextStyle(fontSize: 11, color: kMuted)),
                trailing: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    IconButton(icon: const Icon(Icons.edit_outlined, size: 20), onPressed: () => _editCategory(c)),
                    IconButton(icon: const Icon(Icons.delete_outline_rounded, size: 20, color: Colors.redAccent), onPressed: () => _deleteCategory(c)),
                  ],
                ),
              ),
            ),
        const SizedBox(height: 8),
        OutlinedButton.icon(
          onPressed: _addCategory,
          icon: const Icon(Icons.add_rounded),
          label: const Text('Tambah Kategori'),
          style: OutlinedButton.styleFrom(shape: const StadiumBorder(), padding: const EdgeInsets.symmetric(vertical: 12)),
        ),
      ],
    );
  }

  static const _categoryColors = ['#1F7A4D', '#0C2F21', '#F0B848', '#B45309', '#0F766E', '#4C1D95', '#9D174D', '#334155'];

  Future<void> _addCategory() => _editCategory(null);

  Future<void> _editCategory(Map<String, dynamic>? existing) async {
    final name = TextEditingController(text: existing?['name'] as String? ?? '');
    var color = existing?['color'] as String? ?? '#1F7A4D';
    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setLocal) => AlertDialog(
          title: Text(existing == null ? 'Kategori Baru' : 'Edit Kategori'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              TextField(controller: name, autofocus: true, decoration: const InputDecoration(labelText: 'Nama kategori', hintText: 'mis. Stiker Produk')),
              const SizedBox(height: 12),
              const Text('Warna chip', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12, color: kMuted)),
              const SizedBox(height: 6),
              Wrap(
                spacing: 8,
                children: [
                  for (final c in _categoryColors)
                    GestureDetector(
                      onTap: () => setLocal(() => color = c),
                      child: CircleAvatar(
                        radius: 16,
                        backgroundColor: _hexColor(c),
                        child: color == c ? const Icon(Icons.check_rounded, color: Colors.white, size: 18) : null,
                      ),
                    ),
                ],
              ),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.of(ctx).pop(false), child: const Text('Batal')),
            FilledButton(
              onPressed: () async {
                final value = name.text.trim();
                if (value.isEmpty) return;
                final api = ctx.read<ApiClient>();
                try {
                  if (existing == null) {
                    await api.createQrCategory({'name': value, 'color': color});
                  } else {
                    await api.updateQrCategory((existing['id'] as num).toInt(), {'name': value, 'color': color});
                  }
                  if (ctx.mounted) Navigator.of(ctx).pop(true);
                } catch (e) {
                  if (ctx.mounted) {
                    ScaffoldMessenger.of(ctx).showSnackBar(SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))));
                  }
                }
              },
              child: const Text('Simpan'),
            ),
          ],
        ),
      ),
    );
    if (saved == true) await _load();
  }

  Future<void> _deleteCategory(Map<String, dynamic> category) async {
    final name = category['name'] as String? ?? '';
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Hapus kategori?'),
        content: Text('Kategori “$name” dihapus. QR di dalamnya TIDAK ikut terhapus — hanya menjadi tanpa kategori.'),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(false), child: const Text('Batal')),
          FilledButton(style: FilledButton.styleFrom(backgroundColor: Colors.redAccent), onPressed: () => Navigator.of(ctx).pop(true), child: const Text('Hapus')),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    final api = context.read<ApiClient>();
    try {
      await api.deleteQrCategory((category['id'] as num).toInt());
      await _load();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Kategori dihapus.')));
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))));
    }
  }
}

// =================================================================== detail
class _QrDetailSheet extends StatelessWidget {
  const _QrDetailSheet({required this.item, required this.effectiveLabel, required this.onEdit, required this.onDelete, required this.onDownload});
  final Map<String, dynamic> item;
  final String effectiveLabel;
  final VoidCallback onEdit;
  final VoidCallback onDelete;
  final VoidCallback onDownload;

  @override
  Widget build(BuildContext context) {
    final url = item['url'] as String? ?? '';
    final scans = (item['scanCount'] as num?)?.toInt() ?? 0;
    return DraggableScrollableSheet(
      expand: false,
      initialChildSize: 0.88,
      minChildSize: 0.5,
      maxChildSize: 0.95,
      builder: (context, scrollController) => Container(
        decoration: const BoxDecoration(color: kCream, borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
        child: ListView(
          controller: scrollController,
          padding: const EdgeInsets.all(18),
          children: [
            Center(child: Container(width: 44, height: 5, decoration: BoxDecoration(color: const Color(0xFFD5DDD2), borderRadius: BorderRadius.circular(3)))),
            const SizedBox(height: 12),
            Center(
              child: Container(
                width: 250,
                decoration: const BoxDecoration(borderRadius: BorderRadius.all(Radius.circular(20)), boxShadow: [BoxShadow(color: Color(0x330C2F21), blurRadius: 18, offset: Offset(0, 8))]),
                clipBehavior: Clip.antiAlias,
                child: FutureBuilder<Uint8List>(
                  future: renderQrCardPng(QrCardSpec(data: url, label: effectiveLabel, code: item['code'] as String? ?? '')),
                  builder: (context, snap) {
                    final bytes = snap.data;
                    return AspectRatio(
                      aspectRatio: kQrCardAspect,
                      child: bytes == null ? Container(color: Colors.white, alignment: Alignment.center, child: const CircularProgressIndicator(strokeWidth: 2, color: kGreen)) : Image.memory(bytes, fit: BoxFit.cover, gaplessPlayback: true),
                    );
                  },
                ),
              ),
            ),
            const SizedBox(height: 12),
            Text(item['name'] as String? ?? '', textAlign: TextAlign.center, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 17, color: kInk)),
            const SizedBox(height: 4),
            Text(effectiveLabel, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted, fontWeight: FontWeight.w700)),
            const SizedBox(height: 10),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(Icons.qr_code_scanner_rounded, size: 14, color: kMuted),
                const SizedBox(width: 4),
                Text('$scans scan', style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
                const SizedBox(width: 16),
                const Icon(Icons.tag_rounded, size: 14, color: kMuted),
                const SizedBox(width: 4),
                Text(item['code'] as String? ?? '', style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700, fontFamily: 'monospace')),
              ],
            ),
            const SizedBox(height: 10),
            Container(
              decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(14), border: Border.all(color: const Color(0xFFE4E8DE))),
              padding: const EdgeInsets.fromLTRB(12, 8, 8, 8),
              child: Row(
                children: [
                  const Icon(Icons.link_rounded, size: 16, color: kGreen),
                  const SizedBox(width: 8),
                  Expanded(child: SelectableText(url, style: const TextStyle(fontSize: 11.5, color: kInk))),
                  IconButton(
                    tooltip: 'Salin URL',
                    icon: const Icon(Icons.copy_rounded, size: 18),
                    onPressed: () async {
                      await Clipboard.setData(ClipboardData(text: url));
                      if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('URL disalin.')));
                    },
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),
            Row(
              children: [
                Expanded(child: OutlinedButton.icon(onPressed: onDownload, icon: const Icon(Icons.image_rounded), label: const Text('PNG'), style: OutlinedButton.styleFrom(shape: const StadiumBorder()))),
                const SizedBox(width: 8),
                Expanded(child: OutlinedButton.icon(onPressed: onEdit, icon: const Icon(Icons.edit_rounded), label: const Text('Edit'), style: OutlinedButton.styleFrom(shape: const StadiumBorder()))),
                const SizedBox(width: 8),
                IconButton(onPressed: onDelete, tooltip: 'Hapus', icon: const Icon(Icons.delete_outline_rounded, color: Colors.redAccent)),
              ],
            ),
            const SizedBox(height: 12),
          ],
        ),
      ),
    );
  }
}

// =================================================================== export
class _ExportSheet extends StatefulWidget {
  const _ExportSheet({required this.items, required this.initialLabels});
  final List<Map<String, dynamic>> items;
  final Map<dynamic, String> initialLabels;

  @override
  State<_ExportSheet> createState() => _ExportSheetState();
}

class _ExportSheetState extends State<_ExportSheet> {
  late final Map<dynamic, TextEditingController> _labelControllers = {
    for (final item in widget.items) item['id']: TextEditingController(text: widget.initialLabels[item['id']] ?? ''),
  };
  String _format = 'pdf';
  bool _includeUrl = true;

  @override
  void dispose() {
    for (final c in _labelControllers.values) {
      c.dispose();
    }
    super.dispose();
  }

  void _submit() {
    final specs = [
      for (final item in widget.items)
        QrCardSpec(
          data: item['url'] as String,
          label: _labelControllers[item['id']]!.text.trim(),
          code: item['code'] as String? ?? '',
          showUrl: _includeUrl,
        ),
    ];
    Navigator.of(context).pop((specs: specs, format: _format));
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
      child: DraggableScrollableSheet(
        expand: false,
        initialChildSize: 0.85,
        minChildSize: 0.5,
        maxChildSize: 0.95,
        builder: (context, scrollController) => Container(
          decoration: const BoxDecoration(color: kCream, borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
          child: ListView(
            controller: scrollController,
            padding: const EdgeInsets.all(18),
            children: [
              Center(child: Container(width: 44, height: 5, decoration: BoxDecoration(color: const Color(0xFFD5DDD2), borderRadius: BorderRadius.circular(3)))),
              const SizedBox(height: 12),
              Text('Export ${widget.items.length} QR', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 18, color: kInk)),
              const SizedBox(height: 2),
              const Text('Atur teks di bawah tiap QR — mis. nama produk atau nama aktivitas.', style: TextStyle(fontSize: 11.5, color: kMuted)),
              const SizedBox(height: 14),
              const Text('Format file', style: TextStyle(fontWeight: FontWeight.w800, color: kInk)),
              const SizedBox(height: 6),
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'pdf', icon: Icon(Icons.picture_as_pdf_rounded), label: Text('PDF (cetak)')),
                  ButtonSegment(value: 'png', icon: Icon(Icons.image_rounded), label: Text('PNG (foto)')),
                ],
                selected: {_format},
                onSelectionChanged: (s) => setState(() => _format = s.first),
              ),
              const SizedBox(height: 8),
              SwitchListTile(
                value: _includeUrl,
                onChanged: (v) => setState(() => _includeUrl = v),
                activeThumbColor: kGreen,
                contentPadding: EdgeInsets.zero,
                title: const Text('Tampilkan URL kecil di bawah label', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: kInk)),
                subtitle: const Text('namlah.lokal.or.id/q/<kode> — bantu audit manual bila QR rusak', style: TextStyle(fontSize: 10.5)),
              ),
              const Divider(height: 20),
              const Text('Teks per QR', style: TextStyle(fontWeight: FontWeight.w800, color: kInk)),
              const SizedBox(height: 8),
              for (final item in widget.items)
                Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Row(
                    children: [
                      ClipRRect(
                        borderRadius: BorderRadius.circular(8),
                        child: QrImageView(
                          data: item['url'] as String? ?? '',
                          size: 54,
                          backgroundColor: Colors.white,
                          errorCorrectionLevel: QrErrorCorrectLevel.H,
                          eyeStyle: const QrEyeStyle(eyeShape: QrEyeShape.circle, color: kQrDeep),
                          dataModuleStyle: const QrDataModuleStyle(dataModuleShape: QrDataModuleShape.circle, color: kQrDeep),
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: TextField(
                          controller: _labelControllers[item['id']],
                          decoration: InputDecoration(
                            isDense: true,
                            labelText: item['name'] as String? ?? 'QR',
                            border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              const SizedBox(height: 8),
              FilledButton.icon(
                onPressed: _submit,
                style: FilledButton.styleFrom(backgroundColor: kDeep, foregroundColor: kCream, padding: const EdgeInsets.symmetric(vertical: 14), shape: const StadiumBorder()),
                icon: const Icon(Icons.download_rounded),
                label: const Text('Generate & Unduh', style: TextStyle(fontWeight: FontWeight.w900)),
              ),
              const SizedBox(height: 8),
            ],
          ),
        ),
      ),
    );
  }
}
