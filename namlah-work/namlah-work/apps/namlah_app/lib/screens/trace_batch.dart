import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../api_client.dart';
import '../services/file_saver.dart';
import '../services/qr_exporter.dart';
import '../theme.dart';

// ========================================================= batch detail
class TraceBatchDetailScreen extends StatefulWidget {
  const TraceBatchDetailScreen({super.key, required this.batchId});
  final int batchId;

  @override
  State<TraceBatchDetailScreen> createState() => _TraceBatchDetailScreenState();
}

class _TraceBatchDetailScreenState extends State<TraceBatchDetailScreen> {
  Map<String, dynamic>? _batch;
  bool _loading = true;
  bool _generating = false;
  String? _error;
  final Set<int> _selected = {};
  final _qty = TextEditingController(text: '24');

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _qty.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final batch = await context.read<ApiClient>().fetchTraceBatch(widget.batchId);
      if (mounted) setState(() => _batch = batch);
    } catch (e) {
      if (mounted) setState(() => _error = '$e'.replaceAll('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  List<Map<String, dynamic>> _units() {
    final raw = (_batch?['units'] as List?) ?? const [];
    return raw.whereType<Map>().map((e) => Map<String, dynamic>.from(e)).toList();
  }

  int _unitId(Map<String, dynamic> u) => (u['id'] as num).toInt();

  void _toggleAllVisible() {
    final units = _units();
    final allSelected = units.isNotEmpty && units.every((u) => _selected.contains(_unitId(u)));
    setState(() {
      if (allSelected) {
        _selected.clear();
      } else {
        _selected.addAll(units.map(_unitId));
      }
    });
  }

  Future<void> _generate() async {
    final qty = int.tryParse(_qty.text.trim()) ?? 0;
    if (qty <= 0) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Qty harus > 0')));
      return;
    }
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Generate serial?'),
        content: Text('Akan membuat $qty serial baru untuk batch ${_batch?['code']}.'),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(false), child: const Text('Batal')),
          FilledButton(onPressed: () => Navigator.of(ctx).pop(true), child: const Text('Generate')),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    setState(() => _generating = true);
    try {
      final result = await context.read<ApiClient>().generateTraceSerials(widget.batchId, qty);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('${result['generated']} serial dibuat. Contoh: ${result['sampleSerial']}')));
      await _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))));
    } finally {
      if (mounted) setState(() => _generating = false);
    }
  }

  Future<void> _bulkSetOwner() async {
    final batch = _batch;
    if (batch == null) return;
    final chosen = await showModalBottomSheet<({String kind, int partnerId, int companyId})>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => const _BulkOwnerPickerSheet(),
    );
    if (chosen == null || !mounted) return;
    try {
      final updated = await context.read<ApiClient>().traceBulkEdit(
        filters: {'batchId': widget.batchId},
        set: {
          'owner': {'kind': chosen.kind, 'partnerId': chosen.partnerId, 'companyId': chosen.companyId},
        },
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$updated unit di-set pemiliknya.')));
      await _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))));
    }
  }

  Future<void> _bulkSetStatus() async {
    const statuses = ['in_stock', 'in_transit', 'on_display', 'sold', 'returned'];
    final chosen = await showDialog<String>(
      context: context,
      builder: (ctx) => SimpleDialog(
        title: const Text('Set status semua unit di batch'),
        children: [
          for (final s in statuses)
            SimpleDialogOption(
              onPressed: () => Navigator.of(ctx).pop(s),
              child: Padding(padding: const EdgeInsets.symmetric(vertical: 4), child: Text(s.replaceAll('_', ' ').toUpperCase(), style: const TextStyle(fontWeight: FontWeight.w800))),
            ),
        ],
      ),
    );
    if (chosen == null || !mounted) return;
    try {
      final updated = await context.read<ApiClient>().traceBulkEdit(
        filters: {'batchId': widget.batchId},
        set: {'status': chosen},
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$updated unit di-set statusnya.')));
      await _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))));
    }
  }

  Future<void> _printSelected() async {
    final units = _units().where((u) => _selected.contains(_unitId(u))).toList();
    if (units.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Pilih minimal 1 unit dulu.')));
      return;
    }
    final specs = [
      for (final u in units)
        QrCardSpec(
          data: 'https://namlah.lokal.or.id/trace/${u['serial']}',
          label: (u['product'] as String?)?.isNotEmpty ?? false ? u['product'] as String : u['serial'] as String,
          code: u['serial'] as String,
          footerText: 'namlah.lokal.or.id/trace/${u['serial']}',
        ),
    ];
    try {
      final bytes = await buildQrSheetPdf(specs);
      if (!mounted) return;
      final filename = 'QR-Trace-${_batch?['code'] ?? 'batch'}-${timestampSlug()}.pdf';
      final path = await saveBytes(bytes, filename);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(path.contains('/') || path.contains('\\') ? 'Tersimpan di: $path' : 'File diunduh: $filename')));
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Gagal membuat PDF: $e')));
    }
  }

  Future<void> _createCarton() async {
    final ids = _selected.toList();
    if (ids.length < 2) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Kardus minimal berisi 2 serial.')));
      return;
    }
    try {
      final result = await context.read<ApiClient>().createTraceCarton(ids);
      if (!mounted) return;
      final code = result['code'] as String? ?? '';
      setState(() => _selected.clear());
      final download = await showDialog<bool>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: const Text('Kardus dibuat ✓'),
          content: Text('Kode: $code\n\nIsi: ${result['unitCount']} unit. Unduh kartu QR kardus sekarang?'),
          actions: [
            TextButton(onPressed: () => Navigator.of(ctx).pop(false), child: const Text('Nanti')),
            FilledButton(onPressed: () => Navigator.of(ctx).pop(true), child: const Text('Unduh PNG')),
          ],
        ),
      );
      if (download == true && mounted) {
        final spec = QrCardSpec(
          data: 'https://namlah.lokal.or.id/trace/$code',
          label: code,
          code: code,
          footerText: 'KARDUS · ${result['unitCount']} unit',
        );
        try {
          final bytes = await renderQrCardPng(spec);
          if (!mounted) return;
          final path = await saveBytes(bytes, 'QR-Trace-$code-${timestampSlug()}.png');
          if (!mounted) return;
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(path.contains('/') || path.contains('\\') ? 'Tersimpan di: $path' : 'File diunduh: $path')));
        } catch (e) {
          if (!mounted) return;
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Gagal membuat kartu: $e')));
        }
      }
      await _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))));
    }
  }

  @override
  Widget build(BuildContext context) {
    final units = _units();
    final batch = _batch;
    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(
        backgroundColor: kDeep,
        foregroundColor: kCream,
        title: Text(batch?['code'] as String? ?? 'Batch', style: const TextStyle(fontWeight: FontWeight.w900, fontFamily: 'monospace')),
        actions: [
          IconButton(tooltip: 'Pilih/lepas semua', icon: const Icon(Icons.select_all_rounded), onPressed: _toggleAllVisible),
          IconButton(tooltip: 'Muat ulang', icon: const Icon(Icons.refresh_rounded), onPressed: _load),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator(color: kGreen))
          : _error != null
              ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Column(mainAxisSize: MainAxisSize.min, children: [const Icon(Icons.cloud_off_rounded, size: 44, color: kMuted), const SizedBox(height: 10), Text(_error!, textAlign: TextAlign.center), const SizedBox(height: 12), FilledButton.icon(onPressed: _load, icon: const Icon(Icons.refresh_rounded), label: const Text('Coba Lagi'))])))
              : ListView(
                  padding: const EdgeInsets.all(12),
                  children: [
                    _headerCard(batch!),
                    const SizedBox(height: 10),
                    _generateBar(),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        Expanded(child: OutlinedButton.icon(onPressed: _bulkSetOwner, icon: const Icon(Icons.person_rounded, size: 18), label: const Text('Owner massal'))),
                        const SizedBox(width: 8),
                        Expanded(child: OutlinedButton.icon(onPressed: _bulkSetStatus, icon: const Icon(Icons.toggle_on_rounded, size: 18), label: const Text('Status massal'))),
                      ],
                    ),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        const Text('Unit Serial', style: TextStyle(fontWeight: FontWeight.w900, color: kInk)),
                        const Spacer(),
                        Text('${_selected.length} terpilih', style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
                      ],
                    ),
                    const SizedBox(height: 6),
                    for (final unit in units) _unitTile(unit),
                    const SizedBox(height: 80),
                  ],
                ),
      bottomNavigationBar: _selected.isEmpty
          ? null
          : SafeArea(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(12, 8, 12, 10),
                child: Row(
                  children: [
                    Expanded(child: Text('${_selected.length} unit dipilih', style: const TextStyle(fontWeight: FontWeight.w900, color: kInk))),
                    FilledButton.icon(
                      onPressed: _printSelected,
                      style: FilledButton.styleFrom(backgroundColor: kDeep, foregroundColor: kCream),
                      icon: const Icon(Icons.picture_as_pdf_rounded),
                      label: const Text('PDF'),
                    ),
                    const SizedBox(width: 8),
                    FilledButton.tonalIcon(
                      onPressed: _createCarton,
                      icon: const Icon(Icons.inventory_2_rounded),
                      label: const Text('Kardus'),
                    ),
                  ],
                ),
              ),
            ),
    );
  }

  Widget _headerCard(Map<String, dynamic> batch) {
    final planned = (batch['qtyPlanned'] as num?)?.toInt() ?? 0;
    final generated = (batch['qtyGenerated'] as num?)?.toInt() ?? 0;
    return Container(
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(16), border: Border.all(color: const Color(0xFFE4E8DE))),
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(child: Text('${batch['product']} · ${batch['factory']}', maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13, color: kInk))),
              _statusPill(batch['status'] as String? ?? 'draft'),
            ],
          ),
          const SizedBox(height: 6),
          Text('Produksi ${batch['productionDate']} · Kadaluarsa ${batch['expiryDate']}', style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
          const SizedBox(height: 6),
          Row(
            children: [
              const Text('Serial dibuat:', style: TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
              const SizedBox(width: 6),
              Text('$generated / $planned', style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w900, color: kInk)),
            ],
          ),
          const SizedBox(height: 6),
          ClipRRect(
            borderRadius: BorderRadius.circular(6),
            child: LinearProgressIndicator(value: planned > 0 ? (generated / planned).clamp(0.0, 1.0) : (generated > 0 ? 1.0 : 0.0), minHeight: 7, backgroundColor: const Color(0xFFE4E8DE), color: kGreen),
          ),
        ],
      ),
    );
  }

  Widget _generateBar() => Row(
        children: [
          const Icon(Icons.qr_code_2_rounded, color: kDeep),
          const SizedBox(width: 8),
          const Expanded(child: Text('Generate serial baru', style: TextStyle(fontWeight: FontWeight.w800, color: kInk))),
          SizedBox(
            width: 84,
            child: TextField(
              controller: _qty,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(isDense: true, contentPadding: EdgeInsets.symmetric(horizontal: 10, vertical: 8), labelText: 'Qty'),
            ),
          ),
          const SizedBox(width: 8),
          FilledButton(
            onPressed: _generating ? null : _generate,
            style: FilledButton.styleFrom(backgroundColor: kDeep, foregroundColor: kCream),
            child: _generating ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: kCream)) : const Text('Generate'),
          ),
        ],
      );

  Widget _statusPill(String status) {
    final map = {'draft': ('DRAFT', const Color(0xFFFBF3D9), const Color(0xFF8A6D1A)), 'printing': ('MENCETAK', const Color(0xFFE7EEF9), const Color(0xFF1D4ED8)), 'active': ('AKTIF', const Color(0xFFE4F5EA), kGreen), 'closed': ('SELESAI', const Color(0xFFEDEDED), kMuted)};
    final (label, bg, fg) = map[status] ?? (status.toUpperCase(), const Color(0xFFEDEDED), kInk);
    return Container(padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3), decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(999)), child: Text(label, style: TextStyle(fontSize: 8, fontWeight: FontWeight.w900, letterSpacing: 0.8, color: fg)));
  }

  Widget _unitTile(Map<String, dynamic> unit) {
    final unitId = _unitId(unit);
    final selected = _selected.contains(unitId);
    return Card(
      margin: const EdgeInsets.only(bottom: 6),
      child: CheckboxListTile(
        value: selected,
        onChanged: (_) => setState(() { selected ? _selected.remove(unitId) : _selected.add(unitId); }),
        activeColor: kGreen,
        dense: true,
        controlAffinity: ListTileControlAffinity.leading,
        title: Text(unit['serial'] as String? ?? '', style: const TextStyle(fontFamily: 'monospace', fontSize: 12, fontWeight: FontWeight.w800)),
        subtitle: Text('${unit['ownerName']} · ${unit['status']}${(unit['cartonCode'] as String? ?? '').isNotEmpty ? ' · ${unit['cartonCode']}' : ''}', style: const TextStyle(fontSize: 10)),
        secondary: QrImageView(data: 'https://namlah.lokal.or.id/trace/${unit['serial']}', size: 40, padding: EdgeInsets.zero),
      ),
    );
  }
}

// ========================================================== bulk picker
class _BulkOwnerPickerSheet extends StatefulWidget {
  const _BulkOwnerPickerSheet();

  @override
  State<_BulkOwnerPickerSheet> createState() => _BulkOwnerPickerSheetState();
}

class _BulkOwnerPickerSheetState extends State<_BulkOwnerPickerSheet> {
  String _kind = 'koloni';
  Map<String, dynamic>? _selected;
  List<Map<String, dynamic>> _options = const [];
  bool _searching = false;
  final _search = TextEditingController();

  @override
  void initState() {
    super.initState();
    _search.addListener(_onQuery);
    _loadKoloni();
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  Future<void> _loadKoloni() async {
    setState(() => _searching = true);
    try {
      final page = await context.read<ApiClient>().fetchColonies(query: _search.text.trim(), limit: 20);
      if (mounted) setState(() => _options = page.colonies.map((c) => {'id': c.id, 'name': c.name, 'sub': c.koloniCode}).toList());
    } catch (_) {
      if (mounted) setState(() => _options = const []);
    } finally {
      if (mounted) setState(() => _searching = false);
    }
  }

  Future<void> _searchPartners() async {
    setState(() => _searching = true);
    try {
      final items = await context.read<ApiClient>().tracePartners(_search.text.trim());
      if (mounted) setState(() => _options = items.map((p) => {'id': p['id'], 'name': p['name'], 'sub': p['ref']}).toList());
    } catch (_) {
      if (mounted) setState(() => _options = const []);
    } finally {
      if (mounted) setState(() => _searching = false);
    }
  }

  void _onQuery() {
    if (_kind == 'koloni') {
      _loadKoloni();
    } else {
      _searchPartners();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: const BoxDecoration(color: kCream, borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
      padding: const EdgeInsets.all(16),
      child: SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Set Owner Massal', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 16, color: kInk)),
            const SizedBox(height: 10),
            SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'koloni', label: Text('Koloni')),
                ButtonSegment(value: 'partner', label: Text('Mitra/PT')),
                ButtonSegment(value: 'konsumen', label: Text('Konsumen')),
              ],
              selected: {_kind},
              onSelectionChanged: (s) {
                setState(() { _kind = s.first; _selected = null; _options = const []; _search.clear(); });
                if (_kind == 'koloni') _loadKoloni();
              },
            ),
            const SizedBox(height: 10),
            if (_kind != 'konsumen') ...[
              TextField(controller: _search, decoration: const InputDecoration(labelText: 'Cari…', isDense: true, prefixIcon: Icon(Icons.search_rounded))),
              const SizedBox(height: 6),
              if (_selected != null)
                Chip(label: Text(_selected!['name'] as String), onDeleted: () => setState(() => _selected = null)),
              SizedBox(
                height: 160,
                child: _searching
                    ? const Center(child: CircularProgressIndicator(strokeWidth: 2, color: kGreen))
                    : ListView(
                        shrinkWrap: true,
                        children: [
                          for (final opt in _options)
                            ListTile(
                              dense: true,
                              title: Text(opt['name'] as String? ?? '', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
                              subtitle: (opt['sub'] as String? ?? '').isNotEmpty ? Text(opt['sub'] as String, style: const TextStyle(fontSize: 10)) : null,
                              onTap: () => setState(() => _selected = opt),
                            ),
                        ],
                      ),
              ),
            ],
            const SizedBox(height: 10),
            FilledButton.icon(
              onPressed: (_kind != 'konsumen' && _selected == null)
                  ? null
                  : () => Navigator.of(context).pop((
                        kind: _kind,
                        partnerId: _kind == 'partner' ? (_selected?['id'] as num?)?.toInt() ?? 0 : 0,
                        companyId: _kind == 'koloni' ? (_selected?['id'] as num?)?.toInt() ?? 0 : 0,
                      )),
              style: FilledButton.styleFrom(backgroundColor: kDeep, foregroundColor: kCream, padding: const EdgeInsets.symmetric(horizontal: 26, vertical: 12), shape: const StadiumBorder()),
              icon: const Icon(Icons.check_rounded),
              label: const Text('Terapkan ke Semua Unit', style: TextStyle(fontWeight: FontWeight.w900)),
            ),
          ],
        ),
      ),
    );
  }
}

// ========================================================== batch form
class TraceBatchFormPage extends StatefulWidget {
  const TraceBatchFormPage({super.key});

  @override
  State<TraceBatchFormPage> createState() => _TraceBatchFormPageState();
}

class _TraceBatchFormPageState extends State<TraceBatchFormPage> {
  final _code = TextEditingController();
  final _factoryCode = TextEditingController();
  final _qtyPlanned = TextEditingController(text: '100');
  final _searchProduct = TextEditingController();
  final _searchFactory = TextEditingController();

  DateTime _production = DateTime.now();
  DateTime? _expiry;
  String _firstOwnerKind = 'factory';
  Map<String, dynamic>? _product;
  Map<String, dynamic>? _factory;
  bool _saving = false;
  List<Map<String, dynamic>> _productHits = const [];
  List<Map<String, dynamic>> _factoryHits = const [];

  @override
  void dispose() {
    _code.dispose();
    _factoryCode.dispose();
    _qtyPlanned.dispose();
    _searchProduct.dispose();
    _searchFactory.dispose();
    super.dispose();
  }

  Future<void> _pickDate({required bool expiry}) async {
    final picked = await showDatePicker(
      context: context,
      initialDate: expiry ? (_expiry ?? _production.add(const Duration(days: 180))) : _production,
      firstDate: DateTime(2020),
      lastDate: DateTime(2035),
    );
    if (picked == null) return;
    setState(() {
      if (expiry) {
        _expiry = picked;
      } else {
        _production = picked;
      }
    });
  }

  Future<void> _searchProducts(String q) async {
    if (q.trim().length < 2) {
      setState(() => _productHits = const []);
      return;
    }
    try {
      final page = await context.read<ApiClient>().fetchCatalogPage(query: q.trim(), limit: 6);
      if (mounted) setState(() => _productHits = page.products.map((p) => {'id': p.odooId, 'name': p.name, 'sub': p.formattedPrice}).toList());
    } catch (_) {
      if (mounted) setState(() => _productHits = const []);
    }
  }

  Future<void> _searchFactories(String q) async {
    try {
      final items = await context.read<ApiClient>().tracePartners(q);
      if (mounted) setState(() => _factoryHits = items.map((p) => {'id': p['id'], 'name': p['name'], 'sub': p['ref']}).toList());
    } catch (_) {
      if (mounted) setState(() => _factoryHits = const []);
    }
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    try {
      await context.read<ApiClient>().createTraceBatch({
        if (_code.text.trim().isNotEmpty) 'code': _code.text.trim().toUpperCase(),
        if (_factory != null) 'factoryId': _factory!['id'],
        if (_factoryCode.text.trim().isNotEmpty) 'factoryCode': _factoryCode.text.trim().toUpperCase(),
        if (_product != null) 'productId': _product!['id'],
        'productionDate': _production.toIso8601String().split('T').first,
        if (_expiry != null) 'expiryDate': _expiry!.toIso8601String().split('T').first,
        'qtyPlanned': int.tryParse(_qtyPlanned.text.trim()) ?? 100,
        'firstOwnerKind': _firstOwnerKind,
      });
      if (!mounted) return;
      Navigator.of(context).pop(true);
    } catch (e) {
      if (!mounted) return;
      setState(() => _saving = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(backgroundColor: kDeep, foregroundColor: kCream, title: const Text('Batch Produksi Baru', style: TextStyle(fontWeight: FontWeight.w900))),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
          child: SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              onPressed: _saving ? null : _save,
              style: FilledButton.styleFrom(backgroundColor: kDeep, foregroundColor: kCream, padding: const EdgeInsets.symmetric(vertical: 13), shape: const StadiumBorder()),
              icon: _saving ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kCream)) : const Icon(Icons.save_rounded),
              label: const Text('Buat Batch', style: TextStyle(fontWeight: FontWeight.w900)),
            ),
          ),
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text('Kode batch (kosong = otomatis)', style: TextStyle(fontWeight: FontWeight.w700, color: kMuted, fontSize: 11)),
          const SizedBox(height: 4),
          TextField(controller: _code, decoration: const InputDecoration(hintText: 'mis. KALI-2607-001 (kosongkan untuk auto)')),
          const SizedBox(height: 14),
          const Text('Pabrik / Manufaktur', style: TextStyle(fontWeight: FontWeight.w700, color: kMuted, fontSize: 11)),
          const SizedBox(height: 4),
          TextField(
            controller: _searchFactory,
            onChanged: _searchFactories,
            decoration: const InputDecoration(labelText: 'Cari mitra/pabrik…', prefixIcon: Icon(Icons.search_rounded)),
          ),
          if (_factory != null)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: InputChip(
                avatar: const Icon(Icons.factory_rounded, size: 16),
                label: Text(_factory!['name'] as String, style: const TextStyle(fontWeight: FontWeight.w800)),
                onDeleted: () => setState(() => _factory = null),
              ),
            ),
          if (_factoryHits.isNotEmpty)
            Container(
              margin: const EdgeInsets.only(top: 6),
              decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE4E8DE))),
              constraints: const BoxConstraints(maxHeight: 170),
              child: ListView(
                shrinkWrap: true,
                children: [
                  for (final hit in _factoryHits)
                    ListTile(
                      dense: true,
                      title: Text(hit['name'] as String? ?? '', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                      subtitle: (hit['sub'] as String? ?? '').isNotEmpty ? Text(hit['sub'] as String, style: const TextStyle(fontSize: 10)) : null,
                      onTap: () => setState(() {
                        _factory = hit;
                        _factoryHits = const [];
                        _searchFactory.clear();
                        if (_factoryCode.text.trim().isEmpty) {
                          final ref = (hit['sub'] as String? ?? '').replaceAll(' ', '').toUpperCase();
                          if (ref.isNotEmpty && ref.length <= 6) _factoryCode.text = ref;
                        }
                      }),
                    ),
                ],
              ),
            ),
          const SizedBox(height: 12),
          TextField(controller: _factoryCode, decoration: const InputDecoration(labelText: 'Kode pabrik untuk serial (opsional, maks 6 char)', hintText: 'mis. KALI')),
          const SizedBox(height: 14),
          const Text('Produk', style: TextStyle(fontWeight: FontWeight.w700, color: kMuted, fontSize: 11)),
          const SizedBox(height: 4),
          TextField(
            controller: _searchProduct,
            onChanged: _searchProducts,
            decoration: const InputDecoration(labelText: 'Cari produk…', prefixIcon: Icon(Icons.search_rounded)),
          ),
          if (_product != null)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: InputChip(
                avatar: const Icon(Icons.shopping_bag_rounded, size: 16),
                label: Text(_product!['name'] as String, style: const TextStyle(fontWeight: FontWeight.w800)),
                onDeleted: () => setState(() => _product = null),
              ),
            ),
          if (_productHits.isNotEmpty)
            Container(
              margin: const EdgeInsets.only(top: 6),
              decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE4E8DE))),
              constraints: const BoxConstraints(maxHeight: 170),
              child: ListView(
                shrinkWrap: true,
                children: [
                  for (final hit in _productHits)
                    ListTile(
                      dense: true,
                      title: Text(hit['name'] as String? ?? '', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                      subtitle: (hit['sub'] as String? ?? '').isNotEmpty ? Text(hit['sub'] as String, style: const TextStyle(fontSize: 10)) : null,
                      onTap: () => setState(() { _product = hit; _productHits = const []; _searchProduct.clear(); }),
                    ),
                ],
              ),
            ),
          const SizedBox(height: 14),
          Row(
            children: [
              Expanded(
                child: InkWell(
                  onTap: () => _pickDate(expiry: false),
                  child: InputDecorator(decoration: const InputDecoration(labelText: 'Tanggal Produksi'), child: Text('${_production.day}/${_production.month}/${_production.year}')),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: InkWell(
                  onTap: () => _pickDate(expiry: true),
                  child: InputDecorator(decoration: const InputDecoration(labelText: 'Kadaluarsa'), child: Text(_expiry == null ? 'tidak diisi' : '${_expiry!.day}/${_expiry!.month}/${_expiry!.year}')),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          TextField(controller: _qtyPlanned, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Qty rencana')),
          const SizedBox(height: 14),
          const Text('Owner awal serial', style: TextStyle(fontWeight: FontWeight.w700, color: kMuted, fontSize: 11)),
          const SizedBox(height: 6),
          SegmentedButton<String>(
            segments: const [
              ButtonSegment(value: 'factory', icon: Icon(Icons.factory_rounded), label: Text('Pabrik')),
              ButtonSegment(value: 'buyer', icon: Icon(Icons.shopping_cart_rounded), label: Text('Buyer langsung')),
            ],
            selected: {_firstOwnerKind},
            onSelectionChanged: (s) => setState(() => _firstOwnerKind = s.first),
          ),
          const SizedBox(height: 20),
        ],
      ),
    );
  }
}
