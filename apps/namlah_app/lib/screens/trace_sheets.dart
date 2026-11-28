import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../api_client.dart';
import '../services/file_saver.dart';
import '../services/qr_exporter.dart';
import '../theme.dart';

Future<void> _printSpecs(BuildContext context, List<QrCardSpec> specs, String filenamePrefix) async {
  final messenger = ScaffoldMessenger.of(context);
  messenger.showSnackBar(const SnackBar(content: Text('Membuat PDF…')));
  try {
    final bytes = await buildQrSheetPdf(specs);
    final filename = '$filenamePrefix-${timestampSlug()}.pdf';
    final path = await saveBytes(bytes, filename);
    messenger.showSnackBar(SnackBar(content: Text(path == filename ? 'File diunduh: $filename' : 'Tersimpan di: $path')));
  } catch (e) {
    messenger.showSnackBar(SnackBar(content: Text('Gagal membuat PDF: $e')));
  }
}

// ============================================================ unit detail
class TraceUnitDetailSheet extends StatefulWidget {
  const TraceUnitDetailSheet({super.key, required this.serial, required this.onChanged});
  final String serial;
  final VoidCallback onChanged;

  @override
  State<TraceUnitDetailSheet> createState() => TraceUnitDetailSheetState();
}

class TraceUnitDetailSheetState extends State<TraceUnitDetailSheet> {
  Map<String, dynamic>? _item;
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final item = await context.read<ApiClient>().fetchTraceUnit(widget.serial);
      if (mounted) setState(() => _item = item);
    } catch (e) {
      if (mounted) setState(() => _error = '$e'.replaceAll('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _transfer() async {
    final done = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => TraceTransferSheet(code: widget.serial),
    );
    if (done == true && mounted) {
      widget.onChanged();
      await _load();
    }
  }

  Future<void> _edit() async {
    final done = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => TraceEditUnitSheet(serial: widget.serial, current: _item ?? const {}),
    );
    if (done == true && mounted) {
      widget.onChanged();
      await _load();
    }
  }

  Future<void> _printSingle() async {
    final item = _item;
    if (item == null) return;
    final url = 'https://namlah.lokal.or.id/trace/${item['serial']}';
    final spec = QrCardSpec(
      data: url,
      label: ((item['product'] as String?)?.isNotEmpty ?? false) ? item['product'] as String : item['serial'] as String,
      code: item['serial'] as String,
      footerText: 'namlah.lokal.or.id/trace/${item['serial']}',
    );
    final bytes = await renderQrCardPng(spec);
    if (!mounted) return;
    final path = await saveBytes(bytes, 'QR-Trace-${item['serial']}-${timestampSlug()}.png');
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(path.contains('/') || path.contains('\\') ? 'Tersimpan di: $path' : 'File diunduh: $path')));
  }

  @override
  Widget build(BuildContext context) {
    return DraggableScrollableSheet(
      expand: false,
      initialChildSize: 0.9,
      minChildSize: 0.5,
      maxChildSize: 0.97,
      builder: (context, scrollController) => Container(
        decoration: const BoxDecoration(color: kCream, borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
        child: ListView(
          controller: scrollController,
          padding: const EdgeInsets.all(16),
          children: [
            Center(child: Container(width: 44, height: 5, decoration: BoxDecoration(color: const Color(0xFFD5DDD2), borderRadius: BorderRadius.circular(3)))),
            const SizedBox(height: 12),
            if (_loading)
              const Center(child: Padding(padding: EdgeInsets.all(40), child: CircularProgressIndicator(color: kGreen)))
            else if (_error != null)
              _errorBox(_error!)
            else if (_item != null) ...[
              Center(
                child: Container(
                  width: 150,
                  height: 150,
                  padding: const EdgeInsets.all(8),
                  decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(16), border: Border.all(color: const Color(0xFFE4E8DE))),
                  child: QrImageView(
                    data: 'https://namlah.lokal.or.id/trace/${_item!['serial']}',
                    errorCorrectionLevel: QrErrorCorrectLevel.M,
                  ),
                ),
              ),
              const SizedBox(height: 10),
              Text(_item!['serial'] as String? ?? '', textAlign: TextAlign.center, style: const TextStyle(fontFamily: 'monospace', fontSize: 15, fontWeight: FontWeight.w900, letterSpacing: 1.5, color: kInk)),
              Text('${_item!['product']} · ${_item!['batchCode']} · ${_item!['factory']}', textAlign: TextAlign.center, style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
              const SizedBox(height: 12),
              _infoGrid([
                ('Produksi', '${_item!['productionDate']}'),
                ('Kadaluarsa', '${_item!['expiryDate']}'),
                ('Status', _statusLabel(_item!['status'] as String? ?? '')),
                ('Pemilik', '${_item!['ownerName']}'),
                ('Lokasi', '${_item!['location'] ?? '-'}'),
                ('Scan terakhir', '${_item!['lastScanAt'] ?? '-'}'),
                if ((_item!['soName'] as String? ?? '').isNotEmpty) ('SO', '${_item!['soName']}'),
              ]),
              const SizedBox(height: 14),
              Row(
                children: [
                  Expanded(child: FilledButton.icon(onPressed: _transfer, style: FilledButton.styleFrom(backgroundColor: kDeep, foregroundColor: kCream, shape: const StadiumBorder()), icon: const Icon(Icons.swap_horiz_rounded), label: const Text('Transfer / Scan'))),
                  const SizedBox(width: 8),
                  Expanded(child: OutlinedButton.icon(onPressed: _edit, style: OutlinedButton.styleFrom(shape: const StadiumBorder()), icon: const Icon(Icons.edit_rounded), label: const Text('Edit'))),
                  IconButton(onPressed: _printSingle, tooltip: 'Unduh kartu', icon: const Icon(Icons.image_rounded)),
                ],
              ),
              const SizedBox(height: 6),
              const Divider(height: 24),
              const Text('Riwayat Perpindahan', style: TextStyle(fontWeight: FontWeight.w900, color: kInk)),
              const SizedBox(height: 6),
              ..._ledgerTiles((_item!['ledger'] as List?) ?? const []),
            ],
          ],
        ),
      ),
    );
  }

  Widget _errorBox(String error) => Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          children: [
            const Icon(Icons.cloud_off_rounded, size: 44, color: kMuted),
            const SizedBox(height: 10),
            Text(error, textAlign: TextAlign.center, style: const TextStyle(color: kMuted)),
            const SizedBox(height: 12),
            FilledButton.icon(onPressed: _load, icon: const Icon(Icons.refresh_rounded), label: const Text('Coba Lagi')),
          ],
        ),
      );

  Widget _infoGrid(List<(String, String)> entries) => GridView.count(
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        crossAxisCount: 2,
        childAspectRatio: 3.1,
        crossAxisSpacing: 8,
        mainAxisSpacing: 8,
        children: [
          for (final (label, value) in entries)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
              decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE4E8DE))),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(label.toUpperCase(), style: const TextStyle(fontSize: 8, letterSpacing: 1, color: kMuted, fontWeight: FontWeight.w800)),
                  Text(value, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: kInk)),
                ],
              ),
            ),
        ],
      );

  List<Widget> _ledgerTiles(List<dynamic> ledger) {
    if (ledger.isEmpty) {
      return const [Padding(padding: EdgeInsets.symmetric(vertical: 10), child: Text('Belum ada riwayat.', style: TextStyle(color: kMuted)))];
    }
    return [
      for (final row in ledger)
        Padding(
          padding: const EdgeInsets.only(bottom: 8),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.arrow_circle_right_rounded, size: 16, color: kGreen),
              const SizedBox(width: 8),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('${row['fromName']?.toString().isEmpty ?? true ? 'Pembuat' : row['fromName']} → ${row['toName']}', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: kInk)),
                    Text('${row['at']} · ${row['method']}${(row['note'] as String?)?.isNotEmpty ?? false ? ' · ${row['note']}' : ''}', style: const TextStyle(fontSize: 10, color: kMuted)),
                  ],
                ),
              ),
            ],
          ),
        ),
    ];
  }

  String _statusLabel(String status) {
    const map = {'in_stock': 'Di stok', 'in_transit': 'Dalam perjalanan', 'on_display': 'Di etalase', 'sold': 'Terjual', 'expired': 'Kadaluarsa', 'disposed': 'Dibuang', 'returned': 'Retur'};
    return map[status] ?? status;
  }
}

// ========================================================== carton detail
class TraceCartonDetailSheet extends StatelessWidget {
  const TraceCartonDetailSheet({super.key, required this.carton, required this.onChanged});
  final Map<String, dynamic> carton;
  final VoidCallback onChanged;

  Future<void> _transfer(BuildContext context) async {
    final done = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => TraceTransferSheet(code: carton['code'] as String),
    );
    if (done == true) onChanged();
  }

  Future<void> _printCarton(BuildContext context) async {
    final spec = QrCardSpec(
      data: 'https://namlah.lokal.or.id/trace/${carton['code']}',
      label: carton['code'] as String,
      code: carton['code'] as String,
      footerText: 'NAM-CTN · manifest ${carton['unitCount']} unit',
    );
    await _printSpecs(context, [spec], 'QR-Trace-kardus');
  }

  @override
  Widget build(BuildContext context) {
    final units = (carton['units'] as List?) ?? const [];
    return DraggableScrollableSheet(
      expand: false,
      initialChildSize: 0.85,
      minChildSize: 0.5,
      maxChildSize: 0.97,
      builder: (context, scrollController) => Container(
        decoration: const BoxDecoration(color: kCream, borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
        child: ListView(
          controller: scrollController,
          padding: const EdgeInsets.all(16),
          children: [
            Center(child: Container(width: 44, height: 5, decoration: BoxDecoration(color: const Color(0xFFD5DDD2), borderRadius: BorderRadius.circular(3)))),
            const SizedBox(height: 12),
            Row(
              children: [
                Container(
                  width: 72,
                  height: 72,
                  padding: const EdgeInsets.all(4),
                  decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE4E8DE))),
                  child: QrImageView(data: 'https://namlah.lokal.or.id/trace/${carton['code']}', size: 64),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(carton['code'] as String? ?? '', style: const TextStyle(fontFamily: 'monospace', fontWeight: FontWeight.w900, fontSize: 16, color: kInk)),
                      Text('Kardus · ${carton['unitCount']} unit · ${carton['status']}', style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
                      Text('${carton['factory']} → ${carton['ownerName']}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11, color: kMuted)),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(child: FilledButton.icon(onPressed: () => _transfer(context), style: FilledButton.styleFrom(backgroundColor: kDeep, foregroundColor: kCream, shape: const StadiumBorder()), icon: const Icon(Icons.swap_horiz_rounded), label: const Text('Transfer kardus'))),
                const SizedBox(width: 8),
                IconButton.filledTonal(onPressed: () => _printCarton(context), tooltip: 'Unduh kartu kardus', icon: const Icon(Icons.image_rounded)),
              ],
            ),
            const SizedBox(height: 12),
            const Text('Isi Kardus', style: TextStyle(fontWeight: FontWeight.w900, color: kInk)),
            const SizedBox(height: 6),
            for (final unit in units)
              ListTile(
                dense: true,
                leading: const Icon(Icons.qr_code_2_rounded, size: 20, color: kDeep),
                title: Text(unit['serial'] as String? ?? '', style: const TextStyle(fontFamily: 'monospace', fontSize: 12, fontWeight: FontWeight.w700)),
                subtitle: Text('${unit['product']} · ${unit['status']}', style: const TextStyle(fontSize: 10.5)),
                trailing: Text(unit['ownerName'] as String? ?? '', style: const TextStyle(fontSize: 10.5, color: kMuted)),
              ),
          ],
        ),
      ),
    );
  }
}

// ============================================================ transfer
class TraceTransferSheet extends StatefulWidget {
  const TraceTransferSheet({super.key, required this.code});
  final String code;

  @override
  State<TraceTransferSheet> createState() => TraceTransferSheetState();
}

class TraceTransferSheetState extends State<TraceTransferSheet> {
  String _kind = 'koloni';
  List<Map<String, dynamic>> _options = const [];
  Map<String, dynamic>? _selected;
  bool _searching = false;
  bool _submitting = false;
  String? _error;
  final _search = TextEditingController();
  final _location = TextEditingController();
  final _note = TextEditingController();
  Timer? _debounce;

  @override
  void initState() {
    super.initState();
    _search.addListener(_onQueryChanged);
    _loadKoloni();
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _search.dispose();
    _location.dispose();
    _note.dispose();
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

  void _onQueryChanged() {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 350), () {
      if (!mounted) return;
      if (_kind == 'koloni') {
        _loadKoloni();
      } else if (_kind == 'partner') {
        _searchPartners();
      }
    });
  }

  Future<void> _submit() async {
    setState(() {
      _submitting = true;
      _error = null;
    });
    try {
      final api = context.read<ApiClient>();
      await api.traceTransfer(
        code: widget.code,
        toKind: _kind,
        toPartnerId: _kind == 'partner' ? (_selected?['id'] as num?)?.toInt() : null,
        toCompanyId: _kind == 'koloni' ? (_selected?['id'] as num?)?.toInt() : null,
        location: _location.text.trim().isEmpty ? null : _location.text.trim(),
        note: _note.text.trim().isEmpty ? null : _note.text.trim(),
      );
      if (!mounted) return;
      Navigator.of(context).pop(true);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _submitting = false;
        _error = '$e'.replaceAll('Exception: ', '');
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
      child: Container(
        decoration: const BoxDecoration(color: kCream, borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
        constraints: BoxConstraints(maxHeight: MediaQuery.of(context).size.height * 0.88),
        padding: const EdgeInsets.all(16),
        child: ListView(
          shrinkWrap: true,
          children: [
            Center(child: Container(width: 44, height: 5, decoration: BoxDecoration(color: const Color(0xFFD5DDD2), borderRadius: BorderRadius.circular(3)))),
            const SizedBox(height: 10),
            Text('Transfer · ${widget.code}', style: const TextStyle(fontFamily: 'monospace', fontWeight: FontWeight.w900, fontSize: 13, color: kInk)),
            const SizedBox(height: 10),
            const Text('Pindahkan kepemilikan ke:', style: TextStyle(fontWeight: FontWeight.w800, color: kInk)),
            const SizedBox(height: 6),
            SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'koloni', icon: Icon(Icons.holiday_village_rounded), label: Text('Koloni')),
                ButtonSegment(value: 'partner', icon: Icon(Icons.factory_rounded), label: Text('Mitra/PT')),
                ButtonSegment(value: 'konsumen', icon: Icon(Icons.person_rounded), label: Text('Konsumen')),
              ],
              selected: {_kind},
              onSelectionChanged: (s) {
                setState(() {
                  _kind = s.first;
                  _selected = null;
                  _options = const [];
                  _search.clear();
                });
                if (_kind == 'koloni') _loadKoloni();
              },
            ),
            const SizedBox(height: 10),
            if (_kind != 'konsumen') ...[
              TextField(
                controller: _search,
                decoration: InputDecoration(
                  labelText: _kind == 'koloni' ? 'Cari koloni…' : 'Cari mitra/PT…',
                  prefixIcon: const Icon(Icons.search_rounded),
                  suffixIcon: _searching ? const Padding(padding: EdgeInsets.all(12), child: SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))) : null,
                  isDense: true,
                ),
              ),
              const SizedBox(height: 6),
              if (_selected != null)
                Chip(
                  avatar: const Icon(Icons.check_circle_rounded, color: kGreen),
                  label: Text(_selected!['name'] as String, style: const TextStyle(fontWeight: FontWeight.w800)),
                  onDeleted: () => setState(() => _selected = null),
                ),
              if (_options.isNotEmpty)
                Container(
                  constraints: const BoxConstraints(maxHeight: 170),
                  decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE4E8DE))),
                  child: ListView(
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
            ] else ...[
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 8),
                child: Text('Pemilik akhir akan dicatat sebagai "Konsumen" (tanpa identitas perorangan).', style: TextStyle(fontSize: 11.5, color: kMuted)),
              ),
            ],
            const SizedBox(height: 10),
            TextField(controller: _location, decoration: const InputDecoration(labelText: 'Lokasi (opsional)', hintText: 'mis. Etalase A2 / Gudang Kaliwates', isDense: true)),
            const SizedBox(height: 8),
            TextField(controller: _note, decoration: const InputDecoration(labelText: 'Catatan (opsional)', isDense: true)),
            if (_error != null) Padding(padding: const EdgeInsets.only(top: 10), child: Text(_error!, style: const TextStyle(color: Colors.redAccent, fontWeight: FontWeight.w700, fontSize: 12))),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: _submitting || (_kind != 'konsumen' && _selected == null) ? null : _submit,
              style: FilledButton.styleFrom(backgroundColor: kDeep, foregroundColor: kCream, padding: const EdgeInsets.symmetric(vertical: 13), shape: const StadiumBorder()),
              icon: _submitting ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kCream)) : const Icon(Icons.swap_horiz_rounded),
              label: Text(_submitting ? 'Memproses…' : 'Transfer Sekarang', style: const TextStyle(fontWeight: FontWeight.w900)),
            ),
            const SizedBox(height: 4),
          ],
        ),
      ),
    );
  }
}

// ============================================================== unit edit
class TraceEditUnitSheet extends StatefulWidget {
  const TraceEditUnitSheet({super.key, required this.serial, required this.current});
  final String serial;
  final Map<String, dynamic> current;

  @override
  State<TraceEditUnitSheet> createState() => TraceEditUnitSheetState();
}

class TraceEditUnitSheetState extends State<TraceEditUnitSheet> {
  late final TextEditingController _location = TextEditingController(text: widget.current['location'] as String? ?? '');
  late final TextEditingController _note = TextEditingController();
  String _status = 'in_stock';
  bool _saving = false;

  static const _statuses = [
    ('in_stock', 'Di stok'), ('in_transit', 'Dalam perjalanan'), ('on_display', 'Di etalase'),
    ('sold', 'Terjual'), ('disposed', 'Dibuang'), ('returned', 'Retur'),
  ];

  @override
  void initState() {
    super.initState();
    _status = widget.current['status'] as String? ?? 'in_stock';
  }

  @override
  void dispose() {
    _location.dispose();
    _note.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    try {
      await context.read<ApiClient>().updateTraceUnit(widget.serial, {
        'status': _status,
        'location': _location.text.trim(),
        if (_note.text.trim().isNotEmpty) 'note': _note.text.trim(),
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
    return Container(
      decoration: const BoxDecoration(color: kCream, borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom + 16, left: 16, right: 16, top: 16),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Center(child: Container(width: 44, height: 5, decoration: BoxDecoration(color: const Color(0xFFD5DDD2), borderRadius: BorderRadius.circular(3)))),
          const SizedBox(height: 10),
          Text('Edit · ${widget.serial}', style: const TextStyle(fontFamily: 'monospace', fontWeight: FontWeight.w900, fontSize: 13, color: kInk)),
          const SizedBox(height: 10),
          const Text('Status', style: TextStyle(fontWeight: FontWeight.w800, color: kInk)),
          const SizedBox(height: 6),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final (value, label) in _statuses)
                ChoiceChip(selected: _status == value, label: Text(label), onSelected: (_) => setState(() => _status = value)),
            ],
          ),
          const SizedBox(height: 10),
          TextField(controller: _location, decoration: const InputDecoration(labelText: 'Lokasi', hintText: 'mis. Etalase A2 / Gudang')),
          const SizedBox(height: 8),
          TextField(controller: _note, decoration: const InputDecoration(labelText: 'Catatan (opsional)')),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: _saving ? null : _save,
            style: FilledButton.styleFrom(backgroundColor: kDeep, foregroundColor: kCream, padding: const EdgeInsets.symmetric(horizontal: 26, vertical: 13), shape: const StadiumBorder()),
            icon: _saving ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kCream)) : const Icon(Icons.save_rounded),
            label: const Text('Simpan', style: TextStyle(fontWeight: FontWeight.w900)),
          ),
        ],
      ),
    );
  }
}
