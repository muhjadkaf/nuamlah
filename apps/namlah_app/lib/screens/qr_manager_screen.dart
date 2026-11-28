import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../api_client.dart';
import '../services/file_saver.dart';
import '../services/qr_exporter.dart';
import '../theme.dart';
import '../widgets/qr_landing_preview.dart';
import '../widgets/qr_resolve_sheet.dart';
import '../widgets/qr_scanner_sheet.dart';
import 'auth_gate.dart';
import 'qr_form_screen.dart';

/// Manajemen QR Namlah — khusus Admin Institute.
/// Tab 1: daftar QR (cari, filter, CRUD, pilih banyak → export PNG/PDF).
/// Tab 2: kategori (kelola kategori + warna chip).
class QrManagerScreen extends StatefulWidget {
  const QrManagerScreen({super.key});

  @override
  State<QrManagerScreen> createState() => _QrManagerScreenState();
}

class _QrManagerScreenState extends State<QrManagerScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tab;

  final _search = TextEditingController();
  final _ownerFilter = TextEditingController();
  final _selected = <int>{};
  Timer? _searchDebounce;

  List<Map<String, dynamic>> _items = const [];
  List<Map<String, dynamic>> _categories = const [];
  bool _loading = true;
  String? _error;

  String _kindFilter = ''; // '', product, activity, custom, identity
  String _statusFilter = ''; // '', active, draft
  String _identityTypeFilter =
      ''; // '', semut, product, serial, activity, custom
  bool _includeRevoked = false;
  int _categoryFilter = 0; // 0 = semua
  bool _selectionMode = false;
  bool _revoking = false;

  bool get _isAdmin => isInstituteAdmin(context);

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 2, vsync: this);
    _search.addListener(_onFilterTextChanged);
    _ownerFilter.addListener(_onFilterTextChanged);
    _load();
  }

  @override
  void dispose() {
    _searchDebounce?.cancel();
    _tab.dispose();
    _search.dispose();
    _ownerFilter.dispose();
    super.dispose();
  }

  void _onFilterTextChanged() {
    _searchDebounce?.cancel();
    _searchDebounce = Timer(const Duration(milliseconds: 350), () {
      if (mounted) _load();
    });
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      // Filter tambahan (identityType/ownerSemutId/includeRevoked) belum ada
      // di signature `fetchQrCodes` dari namlah_shared — pakai dio yang sama
      // (interceptor/sesi tetap aktif) agar backend yang melakukan filter.
      final params = <String, dynamic>{'limit': 500, 'offset': 0};
      final q = _search.text.trim();
      if (q.isNotEmpty) params['q'] = q;
      if (_categoryFilter > 0) params['category'] = _categoryFilter;
      if (_kindFilter.isNotEmpty) params['kind'] = _kindFilter;
      if (_statusFilter.isNotEmpty) params['status'] = _statusFilter;
      if (_identityTypeFilter.isNotEmpty) {
        params['identityType'] = _identityTypeFilter;
      }
      final owner = _ownerFilter.text.trim();
      if (owner.isNotEmpty) params['ownerSemutId'] = owner;
      if (_includeRevoked) params['includeRevoked'] = 'true';

      final res = await api.dio.get<dynamic>(
        '/api/qr',
        queryParameters: params,
      );
      final raw = res.data;
      final data = raw is Map
          ? Map<String, dynamic>.from(raw)
          : <String, dynamic>{};
      if (data['ok'] != true) {
        throw Exception('${data['error'] ?? 'Daftar QR gagal dimuat.'}');
      }
      final items = (data['items'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => Map<String, dynamic>.from(e))
          .toList();
      final categories = await api.fetchQrCategories();
      if (!mounted) return;
      setState(() {
        _items = items;
        _categories = categories;
        // Selection hanya berlaku untuk baris yang masih tampil setelah
        // filter berubah / revoke, agar jumlah dan aksi bulk tidak menyesatkan.
        _selected.retainWhere(
          (id) => items.any((i) => (i['id'] as num?)?.toInt() == id),
        );
        if (_selected.isEmpty) _selectionMode = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = '$e'.replaceAll('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _applyFilters(VoidCallback change) {
    // Batalkan debounce SETELAH perubahan: mengosongkan controller filter teks
    // memicu listener, dan kita tidak ingin _load() dua kali.
    setState(change);
    _searchDebounce?.cancel();
    _load();
  }

  // ------------------------------------------------------------ filtering
  /// Backend yang melakukan filtering (`q/kind/status/category/identityType/
  /// ownerSemutId/includeRevoked`). Jangan filter ulang di client — terutama
  /// untuk `status=revoked`, karena query alternate lama menyembunyikannya.
  List<Map<String, dynamic>> _visibleItems() => _items;

  String _effectiveLabel(Map<String, dynamic> item) {
    final t = (item['title'] as String? ?? '').trim();
    if (t.isNotEmpty) return t;
    return (item['name'] as String? ?? 'QR').trim();
  }

  String _kindLabel(String kind) => switch (kind) {
    'product' => 'Produk',
    'activity' => 'Aktivitas',
    'identity' => 'Identitas',
    _ => 'Kustom',
  };

  IconData _kindIcon(String kind) => switch (kind) {
    'product' => Icons.shopping_bag_rounded,
    'activity' => Icons.flag_rounded,
    'identity' => Icons.badge_outlined,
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
    final allSelected =
        visible.isNotEmpty &&
        visible.every((i) => _selected.contains((i['id'] as num).toInt()));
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
    final changed = await Navigator.of(
      context,
    ).push<bool>(MaterialPageRoute(builder: (_) => const QrFormScreen()));
    if (changed == true) await _load();
  }

  Future<void> _openEdit(Map<String, dynamic> item) async {
    if ('${item['status'] ?? ''}' == 'revoked') {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('QR yang sudah dicabut tidak bisa diedit.'),
          ),
        );
      }
      return;
    }
    final changed = await Navigator.of(context).push<bool>(
      MaterialPageRoute(builder: (_) => QrFormScreen(existing: item)),
    );
    if (changed == true) await _load();
  }

  Future<void> _confirmDelete(Map<String, dynamic> item) async {
    final api = context.read<ApiClient>();
    final name = (item['name'] as String? ?? 'QR').trim();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Hapus QR?'),
        content: Text(
          '“$name” (kode ${item['code']}) akan dihapus permanen beserta statistik scan. Link yang sudah tercetak akan mati.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Batal'),
          ),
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
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('QR dihapus.')));
      await _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))),
      );
    }
  }

  Future<void> _downloadSinglePng(Map<String, dynamic> item) async {
    final spec = QrCardSpec(
      data: item['url'] as String,
      label: _effectiveLabel(item),
      code: item['code'] as String? ?? '',
    );
    await _generateAndSave(
      [spec],
      'png-single',
      (specs) => renderQrCardPng(specs.first),
    );
  }

  Future<void> _generateAndSave(
    List<QrCardSpec> specs,
    String kind,
    Future<Uint8List> Function(List<QrCardSpec>) build,
  ) async {
    setState(() => _generating = true);
    try {
      final bytes = await build(specs);
      if (!mounted) return;
      final filename = switch (kind) {
        'pdf' => 'QR-Namlah-${timestampSlug()}.pdf',
        'png-sheet' => 'QR-Namlah-lembar-${timestampSlug()}.png',
        _ =>
          'QR-Namlah-${specs.length == 1 ? (specs.first.code.isEmpty ? 'qr' : specs.first.code) : 'kartu'}-${timestampSlug()}.png',
      };
      final path = await saveBytes(bytes, filename);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            path == filename
                ? 'File diunduh: $filename'
                : 'Tersimpan di: $path',
          ),
          duration: const Duration(seconds: 4),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Gagal membuat file: $e')));
    } finally {
      if (mounted) setState(() => _generating = false);
    }
  }

  bool _generating = false;

  Future<void> _openExportSheet() async {
    final selectedItems = _items
        .where((i) => _selected.contains((i['id'] as num).toInt()))
        .toList();
    if (selectedItems.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Pilih minimal 1 QR untuk diexport.')),
      );
      return;
    }
    final labels = {for (final i in selectedItems) i['id']: _effectiveLabel(i)};
    final result =
        await showModalBottomSheet<({List<QrCardSpec> specs, String format})>(
          context: context,
          isScrollControlled: true,
          backgroundColor: Colors.transparent,
          builder: (_) =>
              _ExportSheet(items: selectedItems, initialLabels: labels),
        );
    if (result == null || !mounted) return;
    final (specs: specs, format: format) = result;
    if (format == 'pdf') {
      await _generateAndSave(specs, 'pdf', buildQrSheetPdf);
    } else if (specs.length == 1) {
      await _generateAndSave(
        specs,
        'png-single',
        (s) => renderQrCardPng(s.first),
      );
    } else {
      await _generateAndSave(specs, 'png-sheet', renderQrSheetPng);
    }
  }

  // ------------------------------------------------------- scan / resolver
  Future<void> _openScanner() async {
    final isAdmin = _isAdmin;
    final raw = await showQrScannerSheet(
      context,
      title: 'Pindai QR / kartu anggota',
    );
    if (raw == null || raw.isEmpty || !mounted) return;
    await showQrScanFlow(
      context,
      raw,
      isAdmin: isAdmin,
      actions: defaultQrResolveActions(
        context,
        isAdmin: isAdmin,
        onChanged: _load,
      ),
    );
  }

  Future<void> _openLanding(Map<String, dynamic> item) async {
    final raw = (item['url'] as String? ?? '').trim();
    if (raw.isEmpty) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('URL landing belum tersedia.')),
        );
      }
      return;
    }
    final root = context.read<ApiClient>().baseUrl.replaceAll(
      RegExp(r'/+$'),
      '',
    );
    final url = raw.startsWith('http://') || raw.startsWith('https://')
        ? raw
        : '$root${raw.startsWith('/') ? '' : '/'}$raw';
    await showQrLandingPreview(context, url: url, title: _effectiveLabel(item));
  }

  Future<void> _openTransactions(Map<String, dynamic> item) async {
    final api = context.read<ApiClient>();
    final id = (item['id'] as num).toInt();
    final limit = ((item['transactionLimit'] as num?)?.toInt() ?? 5).clamp(
      1,
      20,
    );
    await showQrTransactionsSheet(
      context,
      title: 'Transaksi · ${_effectiveLabel(item)}',
      loader: () => api.fetchQrTransactions(id, limit: limit),
    );
  }

  // ---------------------------------------------------------- revoke / export
  Future<bool> _confirmRevoke(String description) async {
    final typed = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Cabut QR permanen?'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(description, style: const TextStyle(height: 1.4)),
            const SizedBox(height: 10),
            TextField(
              controller: typed,
              decoration: const InputDecoration(
                labelText: 'Ketik CABUT untuk mengonfirmasi',
              ),
              textCapitalization: TextCapitalization.characters,
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Batal'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Colors.redAccent),
            onPressed: () => Navigator.of(
              ctx,
            ).pop(typed.text.trim().toUpperCase() == 'CABUT'),
            child: const Text('Cabut permanen'),
          ),
        ],
      ),
    );
    typed.dispose();
    return ok == true;
  }

  Future<void> _revokeOne(Map<String, dynamic> item) async {
    final api = context.read<ApiClient>();
    final id = (item['id'] as num).toInt();
    final ok = await _confirmRevoke(
      '“${_effectiveLabel(item)}” (${item['code'] ?? ''}) akan dicabut permanen. '
      'Kode lama kembali 410 selamanya dan TIDAK bisa diaktifkan lagi.',
    );
    if (!ok || !mounted) return;
    try {
      await api.revokeQrCode(id);
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('QR dicabut permanen.')));
      await _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))),
      );
    }
  }

  Future<void> _bulkRevoke() async {
    final targets = _items.where((i) {
      final selected = _selected.contains((i['id'] as num).toInt());
      return selected && '${i['status'] ?? ''}' != 'revoked';
    }).toList();
    if (targets.isEmpty) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text(
              'Tidak ada QR aktif/draft yang dipilih untuk dicabut.',
            ),
          ),
        );
      }
      return;
    }
    final ok = await _confirmRevoke(
      '${targets.length} QR akan dicabut permanen. Kode lama tidak dapat diaktifkan kembali '
      'dan tidak ada tombol reaktivasi.',
    );
    if (!ok || !mounted) return;
    final api = context.read<ApiClient>();
    setState(() => _revoking = true);
    var failed = 0;
    for (final item in targets) {
      try {
        await api.revokeQrCode((item['id'] as num).toInt());
      } catch (_) {
        failed++;
      }
    }
    if (!mounted) return;
    setState(() {
      _revoking = false;
      _selected.clear();
      _selectionMode = false;
    });
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          failed == 0
              ? '${targets.length} QR dicabut permanen.'
              : '${targets.length - failed} QR dicabut, $failed gagal.',
        ),
      ),
    );
    await _load();
  }

  Future<String?> _pickRegistryFormat() {
    return showModalBottomSheet<String>(
      context: context,
      backgroundColor: kCream,
      showDragHandle: true,
      builder: (ctx) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              'Export registry QR',
              style: TextStyle(
                fontWeight: FontWeight.w900,
                fontSize: 16,
                color: kInk,
              ),
            ),
            const SizedBox(height: 4),
            ListTile(
              leading: const Icon(Icons.table_chart_rounded, color: kGreen),
              title: const Text('CSV'),
              subtitle: const Text(
                'Kode, jenis, identitas, pemilik, status, scan count',
              ),
              onTap: () => Navigator.of(ctx).pop('csv'),
            ),
            ListTile(
              leading: const Icon(Icons.data_object_rounded, color: kDeep),
              title: const Text('JSON'),
              subtitle: const Text('Dump registry untuk backup / audit'),
              onTap: () => Navigator.of(ctx).pop('json'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _exportRegistry() async {
    final format = await _pickRegistryFormat();
    if (format == null || !mounted) return;
    try {
      final api = context.read<ApiClient>();
      final data = await api.exportQrRegistry(format);
      if (data['ok'] != true) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              'Export gagal: ${data['error'] ?? 'Permintaan export ditolak.'}',
            ),
          ),
        );
        return;
      }
      final filename =
          '${data['filename'] ?? 'qr-registry-${timestampSlug()}.${format.toLowerCase()}'}';
      final content = '${data['content'] ?? ''}';
      final path = await saveBytes(utf8.encode(content), filename);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            path == filename ? 'Diunduh: $filename' : 'Tersimpan: $path',
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Export gagal: ${'$e'.replaceAll('Exception: ', '')}'),
        ),
      );
    }
  }

  // ----------------------------------------------------------------- build
  @override
  Widget build(BuildContext context) {
    if (!_isAdmin) {
      return Scaffold(
        backgroundColor: kCream,
        appBar: AppBar(
          backgroundColor: kDeep,
          foregroundColor: kCream,
          title: const Text('QR Namlah'),
        ),
        body: const Center(
          child: Padding(
            padding: EdgeInsets.all(28),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(Icons.lock_rounded, size: 54, color: kMuted),
                SizedBox(height: 12),
                Text(
                  'Khusus Admin Institute',
                  style: TextStyle(
                    fontWeight: FontWeight.w900,
                    fontSize: 18,
                    color: kInk,
                  ),
                ),
                SizedBox(height: 6),
                Text(
                  'Menu Manajemen QR hanya bisa dibuka oleh Administrator Institute (PT Lokal Karya Bakti).',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: kMuted),
                ),
              ],
            ),
          ),
        ),
      );
    }

    final visible = _visibleItems();
    final visibleSelected = visible
        .where((i) => _selected.contains((i['id'] as num).toInt()))
        .length;

    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(
        backgroundColor: kDeep,
        foregroundColor: kCream,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'QR Namlah',
              style: TextStyle(fontWeight: FontWeight.w900),
            ),
            Text(
              'Engineering & export QR',
              style: TextStyle(
                fontSize: 10,
                color: kCream.withValues(alpha: 0.55),
              ),
            ),
          ],
        ),
        actions: [
          if (_selectionMode)
            IconButton(
              tooltip: 'Pilih semua / lepas semua (yang tampil)',
              icon: Icon(
                visible.isNotEmpty && visibleSelected == visible.length
                    ? Icons.deselect_rounded
                    : Icons.select_all_rounded,
              ),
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
          IconButton(
            tooltip: 'Pindai QR',
            icon: const Icon(Icons.qr_code_scanner_rounded),
            onPressed: _openScanner,
          ),
          IconButton(
            tooltip: 'Export registry CSV / JSON',
            icon: const Icon(Icons.file_download_outlined),
            onPressed: _exportRegistry,
          ),
          IconButton(
            tooltip: 'Muat ulang',
            icon: const Icon(Icons.refresh_rounded),
            onPressed: _load,
          ),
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
              label: const Text(
                'Tambah QR',
                style: TextStyle(fontWeight: FontWeight.w900),
              ),
            ),
      bottomNavigationBar: _selectionMode
          ? SafeArea(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 10),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        '${_selected.length} QR dipilih',
                        style: const TextStyle(
                          fontWeight: FontWeight.w900,
                          color: kInk,
                        ),
                      ),
                    ),
                    IconButton(
                      tooltip: 'Cabut permanen QR terpilih',
                      icon: const Icon(
                        Icons.block_rounded,
                        color: Colors.redAccent,
                      ),
                      onPressed: _generating || _revoking ? null : _bulkRevoke,
                    ),
                    FilledButton.icon(
                      onPressed: _generating || _revoking
                          ? null
                          : _openExportSheet,
                      style: FilledButton.styleFrom(
                        backgroundColor: kDeep,
                        foregroundColor: kCream,
                        padding: const EdgeInsets.symmetric(
                          horizontal: 18,
                          vertical: 14,
                        ),
                        shape: const StadiumBorder(),
                      ),
                      icon: _generating || _revoking
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: kCream,
                              ),
                            )
                          : const Icon(Icons.picture_as_pdf_rounded),
                      label: Text(
                        _generating
                            ? 'Menggambar…'
                            : _revoking
                            ? 'Mencabut…'
                            : 'Export',
                        style: const TextStyle(fontWeight: FontWeight.w900),
                      ),
                    ),
                  ],
                ),
              ),
            )
          : null,
    );
  }

  Widget _buildQrTab(List<Map<String, dynamic>> visible) {
    if (_loading) {
      return const Center(child: CircularProgressIndicator(color: kGreen));
    }
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.cloud_off_rounded, size: 44, color: kMuted),
              const SizedBox(height: 10),
              Text(
                _error!,
                textAlign: TextAlign.center,
                style: const TextStyle(color: kMuted),
              ),
              const SizedBox(height: 12),
              FilledButton.icon(
                onPressed: _load,
                icon: const Icon(Icons.refresh_rounded),
                label: const Text('Coba Lagi'),
              ),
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
                    Text(
                      'Belum ada QR. Tekan “Tambah QR” untuk mulai.',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        color: kMuted,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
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
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(14),
              ),
              filled: true,
              fillColor: Colors.white,
            ),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: _ownerFilter,
            decoration: InputDecoration(
              hintText: 'Owner Semut-ID (pemilik transaksi)',
              prefixIcon: const Icon(Icons.badge_outlined),
              suffixIcon: _ownerFilter.text.isEmpty
                  ? null
                  : IconButton(
                      tooltip: 'Hapus filter owner',
                      icon: const Icon(Icons.close_rounded, size: 18),
                      onPressed: () =>
                          _applyFilters(() => _ownerFilter.clear()),
                    ),
              isDense: true,
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(14),
              ),
              filled: true,
              fillColor: Colors.white,
            ),
          ),
          const SizedBox(height: 8),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                _filterChip(
                  'Semua',
                  _kindFilter.isEmpty &&
                      _statusFilter.isEmpty &&
                      _identityTypeFilter.isEmpty &&
                      _categoryFilter == 0 &&
                      !_includeRevoked,
                  () => _applyFilters(() {
                    _kindFilter = '';
                    _statusFilter = '';
                    _identityTypeFilter = '';
                    _categoryFilter = 0;
                    _includeRevoked = false;
                    _search.clear();
                    _ownerFilter.clear();
                  }),
                ),
                _filterChip(
                  'Produk',
                  _kindFilter == 'product',
                  () => _applyFilters(
                    () =>
                        _kindFilter = _kindFilter == 'product' ? '' : 'product',
                  ),
                ),
                _filterChip(
                  'Aktivitas',
                  _kindFilter == 'activity',
                  () => _applyFilters(
                    () => _kindFilter = _kindFilter == 'activity'
                        ? ''
                        : 'activity',
                  ),
                ),
                _filterChip(
                  'Identitas',
                  _kindFilter == 'identity',
                  () => _applyFilters(
                    () => _kindFilter = _kindFilter == 'identity'
                        ? ''
                        : 'identity',
                  ),
                ),
                _filterChip(
                  'Kustom',
                  _kindFilter == 'custom',
                  () => _applyFilters(
                    () => _kindFilter = _kindFilter == 'custom' ? '' : 'custom',
                  ),
                ),
                const SizedBox(width: 8),
                _filterChip(
                  'Aktif',
                  _statusFilter == 'active',
                  () => _applyFilters(
                    () => _statusFilter = _statusFilter == 'active'
                        ? ''
                        : 'active',
                  ),
                ),
                _filterChip(
                  'Draft',
                  _statusFilter == 'draft',
                  () => _applyFilters(
                    () =>
                        _statusFilter = _statusFilter == 'draft' ? '' : 'draft',
                  ),
                ),
                _filterChip(
                  'Dicabut',
                  _statusFilter == 'revoked',
                  () => _applyFilters(
                    () => _statusFilter = _statusFilter == 'revoked'
                        ? ''
                        : 'revoked',
                  ),
                ),
                const SizedBox(width: 8),
                _filterChip(
                  'Termasuk dicabut',
                  _includeRevoked,
                  () => _applyFilters(() => _includeRevoked = !_includeRevoked),
                ),
                const SizedBox(width: 8),
                for (final c in _categories)
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: FilterChip(
                      selected: _categoryFilter == (c['id'] as num).toInt(),
                      label: Text(c['name'] as String),
                      avatar: CircleAvatar(
                        radius: 6,
                        backgroundColor: _hexColor(
                          c['color'] as String? ?? '#1F7A4D',
                        ),
                      ),
                      onSelected: (_) => _applyFilters(() {
                        final id = (c['id'] as num).toInt();
                        _categoryFilter = _categoryFilter == id ? 0 : id;
                      }),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 4),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                const SizedBox(width: 2),
                _filterChip(
                  'Semua identitas',
                  _identityTypeFilter.isEmpty,
                  () => _applyFilters(() => _identityTypeFilter = ''),
                ),
                for (final (value, label) in _identityTypes)
                  _filterChip(
                    label,
                    _identityTypeFilter == value,
                    () => _applyFilters(
                      () => _identityTypeFilter = _identityTypeFilter == value
                          ? ''
                          : value,
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 4),
          Align(
            alignment: Alignment.centerLeft,
            child: Text(
              '$visibleCount QR',
              style: const TextStyle(
                fontSize: 11,
                color: kMuted,
                fontWeight: FontWeight.w700,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _filterChip(String label, bool selected, VoidCallback onTap) {
    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: FilterChip(
        selected: selected,
        label: Text(label),
        onSelected: (_) => onTap(),
      ),
    );
  }

  Color _hexColor(String hex) {
    final cleaned = hex.replaceFirst('#', '');
    final value =
        int.tryParse(cleaned.length == 6 ? 'FF$cleaned' : cleaned, radix: 16) ??
        0xFF1F7A4D;
    return Color(value);
  }

  Widget _buildCard(Map<String, dynamic> item) {
    final id = (item['id'] as num).toInt();
    final selected = _selected.contains(id);
    final kind = item['kind'] as String? ?? 'custom';
    final status = item['status'] as String? ?? 'draft';
    final scans = (item['scanCount'] as num?)?.toInt() ?? 0;
    final categoryColor = (item['categoryColor'] as String? ?? '').isNotEmpty
        ? _hexColor(item['categoryColor'] as String)
        : null;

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
            border: Border.all(
              color: selected ? kGreen : const Color(0xFFE4E8DE),
              width: selected ? 2 : 1,
            ),
          ),
          child: Row(
            children: [
              if (_selectionMode)
                Checkbox(
                  value: selected,
                  onChanged: (_) => _toggleSelection(id),
                  activeColor: kGreen,
                ),
              Container(
                width: 74,
                height: 74,
                padding: const EdgeInsets.all(4),
                decoration: BoxDecoration(
                  color: kCream,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: const Color(0xFFE4E8DE)),
                ),
                child: QrImageView(
                  data: item['url'] as String? ?? '',
                  backgroundColor: Colors.white,
                  errorCorrectionLevel: QrErrorCorrectLevel.H,
                  eyeStyle: const QrEyeStyle(
                    eyeShape: QrEyeShape.circle,
                    color: kQrDeep,
                  ),
                  dataModuleStyle: const QrDataModuleStyle(
                    dataModuleShape: QrDataModuleShape.circle,
                    color: kQrDeep,
                  ),
                  embeddedImage: const AssetImage(kQrAssetLogo),
                  embeddedImageStyle: const QrEmbeddedImageStyle(
                    size: Size(16, 16),
                  ),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      item['name'] as String? ?? '',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontWeight: FontWeight.w900,
                        fontSize: 13,
                        color: kInk,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Row(
                      children: [
                        Icon(_kindIcon(kind), size: 11, color: kMuted),
                        const SizedBox(width: 3),
                        Text(
                          _kindLabel(kind),
                          style: const TextStyle(
                            fontSize: 10.5,
                            color: kMuted,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        if ((item['categoryName'] as String? ?? '')
                            .isNotEmpty) ...[
                          const SizedBox(width: 8),
                          Container(
                            width: 8,
                            height: 8,
                            decoration: BoxDecoration(
                              color: categoryColor ?? kGreen,
                              shape: BoxShape.circle,
                            ),
                          ),
                          const SizedBox(width: 3),
                          Flexible(
                            child: Text(
                              item['categoryName'] as String,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontSize: 10.5,
                                color: kMuted,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                          ),
                        ],
                      ],
                    ),
                    const SizedBox(height: 2),
                    Row(
                      children: [
                        Icon(
                          Icons.qr_code_scanner_rounded,
                          size: 11,
                          color: kMuted,
                        ),
                        const SizedBox(width: 3),
                        Text(
                          '$scans scan',
                          style: const TextStyle(
                            fontSize: 10,
                            color: kMuted,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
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
    final revoked = status == 'revoked';
    final active = status == 'active';
    final background = revoked
        ? const Color(0xFFFEECEC)
        : active
        ? const Color(0xFFE4F5EA)
        : const Color(0xFFFBF3D9);
    final foreground = revoked
        ? Colors.redAccent
        : active
        ? kGreen
        : const Color(0xFF8A6D1A);
    final label = revoked
        ? 'DICABUT'
        : active
        ? 'AKTIF'
        : 'DRAFT';
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 8.5,
          fontWeight: FontWeight.w900,
          letterSpacing: 0.8,
          color: foreground,
        ),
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
        onLanding: () async {
          Navigator.of(sheetCtx).pop();
          await _openLanding(item);
        },
        onTransactions: () async {
          Navigator.of(sheetCtx).pop();
          await _openTransactions(item);
        },
        onRevoke: () async {
          Navigator.of(sheetCtx).pop();
          await _revokeOne(item);
        },
        onExport: () async {
          Navigator.of(sheetCtx).pop();
          await _exportRegistry();
        },
      ),
    );
  }

  // ------------------------------------------------------------ categories
  Widget _buildCategoryTab() {
    if (_loading) {
      return const Center(child: CircularProgressIndicator(color: kGreen));
    }
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.cloud_off_rounded, size: 44, color: kMuted),
              const SizedBox(height: 10),
              Text(
                _error!,
                textAlign: TextAlign.center,
                style: const TextStyle(color: kMuted),
              ),
              const SizedBox(height: 12),
              FilledButton.icon(
                onPressed: _load,
                icon: const Icon(Icons.refresh_rounded),
                label: const Text('Coba Lagi'),
              ),
            ],
          ),
        ),
      );
    }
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
            child: Center(
              child: Text(
                'Belum ada kategori.\nTekan tombol + untuk menambahkan.',
                textAlign: TextAlign.center,
                style: TextStyle(color: kMuted, fontWeight: FontWeight.w700),
              ),
            ),
          )
        else
          for (final c in _categories)
            Card(
              margin: const EdgeInsets.only(bottom: 8),
              child: ListTile(
                leading: CircleAvatar(
                  backgroundColor: _hexColor(
                    c['color'] as String? ?? '#1F7A4D',
                  ),
                  child: const Icon(
                    Icons.sell_rounded,
                    color: Colors.white,
                    size: 18,
                  ),
                ),
                title: Text(
                  c['name'] as String? ?? '',
                  style: const TextStyle(fontWeight: FontWeight.w800),
                ),
                subtitle: Text(
                  '${counts[(c['id'] as num).toInt()] ?? 0} QR',
                  style: const TextStyle(fontSize: 11, color: kMuted),
                ),
                trailing: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    IconButton(
                      icon: const Icon(Icons.edit_outlined, size: 20),
                      onPressed: () => _editCategory(c),
                    ),
                    IconButton(
                      icon: const Icon(
                        Icons.delete_outline_rounded,
                        size: 20,
                        color: Colors.redAccent,
                      ),
                      onPressed: () => _deleteCategory(c),
                    ),
                  ],
                ),
              ),
            ),
        const SizedBox(height: 8),
        OutlinedButton.icon(
          onPressed: _addCategory,
          icon: const Icon(Icons.add_rounded),
          label: const Text('Tambah Kategori'),
          style: OutlinedButton.styleFrom(
            shape: const StadiumBorder(),
            padding: const EdgeInsets.symmetric(vertical: 12),
          ),
        ),
      ],
    );
  }

  static const _identityTypes = [
    ('semut', 'Semut-ID'),
    ('product', 'Produk'),
    ('serial', 'Serial'),
    ('activity', 'Aktivitas'),
    ('custom', 'Kustom'),
  ];

  static const _categoryColors = [
    '#1F7A4D',
    '#0C2F21',
    '#F0B848',
    '#B45309',
    '#0F766E',
    '#4C1D95',
    '#9D174D',
    '#334155',
  ];

  Future<void> _addCategory() => _editCategory(null);

  Future<void> _editCategory(Map<String, dynamic>? existing) async {
    final name = TextEditingController(
      text: existing?['name'] as String? ?? '',
    );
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
              TextField(
                controller: name,
                autofocus: true,
                decoration: const InputDecoration(
                  labelText: 'Nama kategori',
                  hintText: 'mis. Stiker Produk',
                ),
              ),
              const SizedBox(height: 12),
              const Text(
                'Warna chip',
                style: TextStyle(
                  fontWeight: FontWeight.w800,
                  fontSize: 12,
                  color: kMuted,
                ),
              ),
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
                        child: color == c
                            ? const Icon(
                                Icons.check_rounded,
                                color: Colors.white,
                                size: 18,
                              )
                            : null,
                      ),
                    ),
                ],
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: const Text('Batal'),
            ),
            FilledButton(
              onPressed: () async {
                final value = name.text.trim();
                if (value.isEmpty) return;
                final api = ctx.read<ApiClient>();
                try {
                  if (existing == null) {
                    await api.createQrCategory({'name': value, 'color': color});
                  } else {
                    await api.updateQrCategory(
                      (existing['id'] as num).toInt(),
                      {'name': value, 'color': color},
                    );
                  }
                  if (ctx.mounted) Navigator.of(ctx).pop(true);
                } catch (e) {
                  if (ctx.mounted) {
                    ScaffoldMessenger.of(ctx).showSnackBar(
                      SnackBar(
                        content: Text('$e'.replaceAll('Exception: ', '')),
                      ),
                    );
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
        content: Text(
          'Kategori “$name” dihapus. QR di dalamnya TIDAK ikut terhapus — hanya menjadi tanpa kategori.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Batal'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Colors.redAccent),
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('Hapus'),
          ),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    final api = context.read<ApiClient>();
    try {
      await api.deleteQrCategory((category['id'] as num).toInt());
      await _load();
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Kategori dihapus.')));
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))),
      );
    }
  }
}

// =================================================================== detail
String _identityTypeLabelText(String type) => switch (type) {
  'semut' => 'Semut-ID',
  'product' => 'Produk',
  'serial' => 'Serial',
  'activity' => 'Aktivitas',
  'custom' => 'Kustom',
  _ => type,
};

class _QrDetailSheet extends StatelessWidget {
  const _QrDetailSheet({
    required this.item,
    required this.effectiveLabel,
    required this.onEdit,
    required this.onDelete,
    required this.onDownload,
    required this.onLanding,
    required this.onTransactions,
    required this.onRevoke,
    required this.onExport,
  });

  final Map<String, dynamic> item;
  final String effectiveLabel;
  final VoidCallback onEdit;
  final VoidCallback onDelete;
  final VoidCallback onDownload;
  final VoidCallback onLanding;
  final VoidCallback onTransactions;
  final VoidCallback onRevoke;
  final VoidCallback onExport;

  @override
  Widget build(BuildContext context) {
    final url = item['url'] as String? ?? '';
    final scans = (item['scanCount'] as num?)?.toInt() ?? 0;
    final status = '${item['status'] ?? 'draft'}';
    final revoked = status == 'revoked';
    final identityType = '${item['identityType'] ?? ''}';
    final identityKey = '${item['identityKey'] ?? ''}';
    final ownerSemutId = '${item['ownerSemutId'] ?? ''}';
    final showTransactions = item['showTransactions'] == true;
    final transactionLimit = ((item['transactionLimit'] as num?)?.toInt() ?? 5)
        .clamp(1, 20);
    final identityRows = <(String, String)>[
      if (identityType.isNotEmpty)
        ('Jenis identitas', _identityTypeLabelText(identityType)),
      if (identityKey.isNotEmpty) ('Kunci identitas', identityKey),
      if (ownerSemutId.isNotEmpty) ('Owner Semut-ID', ownerSemutId),
      if (showTransactions)
        ('Transaksi di landing', 'Aktif · $transactionLimit terakhir'),
    ];

    return DraggableScrollableSheet(
      expand: false,
      initialChildSize: 0.88,
      minChildSize: 0.5,
      maxChildSize: 0.95,
      builder: (context, scrollController) => Container(
        decoration: const BoxDecoration(
          color: kCream,
          borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        ),
        child: ListView(
          controller: scrollController,
          padding: const EdgeInsets.all(18),
          children: [
            Center(
              child: Container(
                width: 44,
                height: 5,
                decoration: BoxDecoration(
                  color: const Color(0xFFD5DDD2),
                  borderRadius: BorderRadius.circular(3),
                ),
              ),
            ),
            const SizedBox(height: 12),
            Center(
              child: Container(
                width: 250,
                decoration: const BoxDecoration(
                  borderRadius: BorderRadius.all(Radius.circular(20)),
                  boxShadow: [
                    BoxShadow(
                      color: Color(0x330C2F21),
                      blurRadius: 18,
                      offset: Offset(0, 8),
                    ),
                  ],
                ),
                clipBehavior: Clip.antiAlias,
                child: FutureBuilder<Uint8List>(
                  future: renderQrCardPng(
                    QrCardSpec(
                      data: url,
                      label: effectiveLabel,
                      code: item['code'] as String? ?? '',
                    ),
                  ),
                  builder: (context, snap) {
                    final bytes = snap.data;
                    return AspectRatio(
                      aspectRatio: kQrCardAspect,
                      child: bytes == null
                          ? Container(
                              color: Colors.white,
                              alignment: Alignment.center,
                              child: const CircularProgressIndicator(
                                strokeWidth: 2,
                                color: kGreen,
                              ),
                            )
                          : Image.memory(
                              bytes,
                              fit: BoxFit.cover,
                              gaplessPlayback: true,
                            ),
                    );
                  },
                ),
              ),
            ),
            const SizedBox(height: 12),
            Text(
              item['name'] as String? ?? '',
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontWeight: FontWeight.w900,
                fontSize: 17,
                color: kInk,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              effectiveLabel,
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 12,
                color: kMuted,
                fontWeight: FontWeight.w700,
              ),
            ),
            const SizedBox(height: 8),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 9,
                    vertical: 3,
                  ),
                  decoration: BoxDecoration(
                    color: revoked
                        ? const Color(0xFFFEECEC)
                        : status == 'active'
                        ? const Color(0xFFE4F5EA)
                        : const Color(0xFFFBF3D9),
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    revoked
                        ? 'DICABUT PERMANEN'
                        : status == 'active'
                        ? 'AKTIF'
                        : 'DRAFT',
                    style: TextStyle(
                      fontSize: 9,
                      fontWeight: FontWeight.w900,
                      letterSpacing: 0.7,
                      color: revoked
                          ? Colors.redAccent
                          : status == 'active'
                          ? kGreen
                          : const Color(0xFF8A6D1A),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(
                  Icons.qr_code_scanner_rounded,
                  size: 14,
                  color: kMuted,
                ),
                const SizedBox(width: 4),
                Text(
                  '$scans scan',
                  style: const TextStyle(
                    fontSize: 11,
                    color: kMuted,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(width: 16),
                const Icon(Icons.tag_rounded, size: 14, color: kMuted),
                const SizedBox(width: 4),
                Text(
                  item['code'] as String? ?? '',
                  style: const TextStyle(
                    fontSize: 11,
                    color: kMuted,
                    fontWeight: FontWeight.w700,
                    fontFamily: 'monospace',
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Container(
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: const Color(0xFFE4E8DE)),
              ),
              padding: const EdgeInsets.fromLTRB(12, 8, 8, 8),
              child: Row(
                children: [
                  const Icon(Icons.link_rounded, size: 16, color: kGreen),
                  const SizedBox(width: 8),
                  Expanded(
                    child: SelectableText(
                      url,
                      style: const TextStyle(fontSize: 11.5, color: kInk),
                    ),
                  ),
                  IconButton(
                    tooltip: 'Salin URL',
                    icon: const Icon(Icons.copy_rounded, size: 18),
                    onPressed: () async {
                      await Clipboard.setData(ClipboardData(text: url));
                      if (context.mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(content: Text('URL disalin.')),
                        );
                      }
                    },
                  ),
                ],
              ),
            ),
            if (identityRows.isNotEmpty) ...[
              const SizedBox(height: 10),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.fromLTRB(14, 10, 14, 10),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: const Color(0xFFE4E8DE)),
                ),
                child: Column(
                  children: [
                    for (final (label, value) in identityRows)
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 3),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            SizedBox(
                              width: 118,
                              child: Text(
                                label,
                                style: const TextStyle(
                                  fontSize: 10.5,
                                  color: kMuted,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                            Expanded(
                              child: Text(
                                value,
                                style: const TextStyle(
                                  fontSize: 11.5,
                                  color: kInk,
                                  fontWeight: FontWeight.w800,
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
            const SizedBox(height: 14),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                _detailAction(
                  icon: Icons.open_in_new_rounded,
                  label: 'Buka landing',
                  color: kGreen,
                  onTap: onLanding,
                ),
                _detailAction(
                  icon: Icons.receipt_long_rounded,
                  label: 'Transaksi',
                  color: const Color(0xFF0F766E),
                  onTap: onTransactions,
                ),
                _detailAction(
                  icon: Icons.download_rounded,
                  label: 'Export registry',
                  color: kDeep,
                  onTap: onExport,
                ),
                if (!revoked)
                  _detailAction(
                    icon: Icons.block_rounded,
                    label: 'Cabut permanen',
                    color: Colors.redAccent,
                    onTap: onRevoke,
                  ),
                _detailAction(
                  icon: Icons.image_rounded,
                  label: 'Unduh PNG',
                  color: kDeep,
                  onTap: onDownload,
                ),
                if (!revoked)
                  _detailAction(
                    icon: Icons.edit_rounded,
                    label: 'Edit',
                    color: kDeep,
                    onTap: onEdit,
                  ),
                _detailAction(
                  icon: Icons.delete_outline_rounded,
                  label: 'Hapus',
                  color: Colors.redAccent,
                  onTap: onDelete,
                ),
              ],
            ),
            const SizedBox(height: 12),
          ],
        ),
      ),
    );
  }

  Widget _detailAction({
    required IconData icon,
    required String label,
    required Color color,
    required VoidCallback onTap,
  }) {
    return FilledButton.icon(
      onPressed: onTap,
      style: FilledButton.styleFrom(
        backgroundColor: color,
        foregroundColor: Colors.white,
        shape: const StadiumBorder(),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
      ),
      icon: Icon(icon, size: 17),
      label: Text(
        label,
        style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12),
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
    for (final item in widget.items)
      item['id']: TextEditingController(
        text: widget.initialLabels[item['id']] ?? '',
      ),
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
      padding: EdgeInsets.only(
        bottom: MediaQuery.of(context).viewInsets.bottom,
      ),
      child: DraggableScrollableSheet(
        expand: false,
        initialChildSize: 0.85,
        minChildSize: 0.5,
        maxChildSize: 0.95,
        builder: (context, scrollController) => Container(
          decoration: const BoxDecoration(
            color: kCream,
            borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
          ),
          child: ListView(
            controller: scrollController,
            padding: const EdgeInsets.all(18),
            children: [
              Center(
                child: Container(
                  width: 44,
                  height: 5,
                  decoration: BoxDecoration(
                    color: const Color(0xFFD5DDD2),
                    borderRadius: BorderRadius.circular(3),
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Text(
                'Export ${widget.items.length} QR',
                style: const TextStyle(
                  fontWeight: FontWeight.w900,
                  fontSize: 18,
                  color: kInk,
                ),
              ),
              const SizedBox(height: 2),
              const Text(
                'Atur teks di bawah tiap QR — mis. nama produk atau nama aktivitas.',
                style: TextStyle(fontSize: 11.5, color: kMuted),
              ),
              const SizedBox(height: 14),
              const Text(
                'Format file',
                style: TextStyle(fontWeight: FontWeight.w800, color: kInk),
              ),
              const SizedBox(height: 6),
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(
                    value: 'pdf',
                    icon: Icon(Icons.picture_as_pdf_rounded),
                    label: Text('PDF (cetak)'),
                  ),
                  ButtonSegment(
                    value: 'png',
                    icon: Icon(Icons.image_rounded),
                    label: Text('PNG (foto)'),
                  ),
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
                title: const Text(
                  'Tampilkan URL kecil di bawah label',
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w700,
                    color: kInk,
                  ),
                ),
                subtitle: const Text(
                  'namlah.lokal.or.id/q/<kode> — bantu audit manual bila QR rusak',
                  style: TextStyle(fontSize: 10.5),
                ),
              ),
              const Divider(height: 20),
              const Text(
                'Teks per QR',
                style: TextStyle(fontWeight: FontWeight.w800, color: kInk),
              ),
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
                          eyeStyle: const QrEyeStyle(
                            eyeShape: QrEyeShape.circle,
                            color: kQrDeep,
                          ),
                          dataModuleStyle: const QrDataModuleStyle(
                            dataModuleShape: QrDataModuleShape.circle,
                            color: kQrDeep,
                          ),
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: TextField(
                          controller: _labelControllers[item['id']],
                          decoration: InputDecoration(
                            isDense: true,
                            labelText: item['name'] as String? ?? 'QR',
                            border: OutlineInputBorder(
                              borderRadius: BorderRadius.circular(12),
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              const SizedBox(height: 8),
              FilledButton.icon(
                onPressed: _submit,
                style: FilledButton.styleFrom(
                  backgroundColor: kDeep,
                  foregroundColor: kCream,
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  shape: const StadiumBorder(),
                ),
                icon: const Icon(Icons.download_rounded),
                label: const Text(
                  'Generate & Unduh',
                  style: TextStyle(fontWeight: FontWeight.w900),
                ),
              ),
              const SizedBox(height: 8),
            ],
          ),
        ),
      ),
    );
  }
}
