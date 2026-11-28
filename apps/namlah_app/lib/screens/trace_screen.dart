import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../api_client.dart';
import '../widgets/qr_resolve_sheet.dart';
import '../widgets/qr_scanner_sheet.dart';
import 'auth_gate.dart';
import 'trace_batch.dart';
import 'trace_sheets.dart';

import '../theme.dart';

/// Tracing Namlah — serial produk & pelacakan kepemilikan/lokasi (Admin Institute).
/// Tab: Dashboard · Serial · Batch & Cetak.
class TraceScreen extends StatefulWidget {
  const TraceScreen({super.key});

  @override
  State<TraceScreen> createState() => _TraceScreenState();
}

class _TraceScreenState extends State<TraceScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tab;
  bool get _isAdmin => isInstituteAdmin(context);

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 3, vsync: this);
  }

  @override
  void dispose() {
    _tab.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_isAdmin) {
      return Scaffold(
        backgroundColor: kCream,
        appBar: AppBar(
          backgroundColor: kDeep,
          foregroundColor: kCream,
          title: const Text('Tracing Namlah'),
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
                  'Tracing Namlah hanya bisa dibuka oleh Administrator Institute.',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: kMuted),
                ),
              ],
            ),
          ),
        ),
      );
    }
    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(
        backgroundColor: kDeep,
        foregroundColor: kCream,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Tracing Namlah',
              style: TextStyle(fontWeight: FontWeight.w900),
            ),
            Text(
              'Serial produk & kepemilikan',
              style: TextStyle(
                fontSize: 10,
                color: kCream.withValues(alpha: 0.55),
              ),
            ),
          ],
        ),
        bottom: TabBar(
          controller: _tab,
          labelColor: kGold,
          unselectedLabelColor: kCream.withValues(alpha: 0.55),
          indicatorColor: kGold,
          tabs: const [
            Tab(icon: Icon(Icons.dashboard_rounded), text: 'Dashboard'),
            Tab(icon: Icon(Icons.qr_code_scanner_rounded), text: 'Serial'),
            Tab(icon: Icon(Icons.view_week_rounded), text: 'Batch & Cetak'),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tab,
        children: const [_DashboardTab(), _SerialTab(), _BatchTab()],
      ),
    );
  }
}

// =============================================================== dashboard
class _DashboardTab extends StatefulWidget {
  const _DashboardTab();

  @override
  State<_DashboardTab> createState() => _DashboardTabState();
}

class _DashboardTabState extends State<_DashboardTab> {
  Map<String, dynamic>? _summary;
  bool _loading = true;
  bool _seeding = false;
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
      final s = await context.read<ApiClient>().fetchTraceSummary();
      if (mounted) setState(() => _summary = s);
    } catch (e) {
      if (mounted) setState(() => _error = '$e'.replaceAll('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _seedDemo() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Isi Data Demo?'),
        content: const Text(
          'Membuat pabrik demo "Mitra Tani Kaliwates (DEMO)" + produk "Kopi Selasih 250g (DEMO)" + 1 batch 24 unit serial + 2 kardus berisi 8 unit. Aman dijalankan di staging — di DB produksi HANYA gunakan bila siap dihapus.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Batal'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('Seed'),
          ),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    setState(() => _seeding = true);
    try {
      final result = await context.read<ApiClient>().seedTraceDemo();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Seed selesai: ${result['totalUnits']} unit di batch ${result['batchCode']}',
          ),
        ),
      );
      await _load();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))),
      );
    } finally {
      if (mounted) setState(() => _seeding = false);
    }
  }

  @override
  Widget build(BuildContext context) {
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
    final s = _summary ?? const {};
    final byStatus =
        (s['byStatus'] as Map?)?.cast<String, dynamic>() ?? const {};
    int pick(String key) => (byStatus[key] as num?)?.toInt() ?? 0;

    return RefreshIndicator(
      onRefresh: _load,
      color: kGreen,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _kpiRow([
            _KpiTile(
              icon: Icons.inventory_2_rounded,
              value: '${s['totalUnits'] ?? 0}',
              label: 'TOTAL UNIT',
            ),
            _KpiTile(
              icon: Icons.storefront_rounded,
              value: '${pick('on_display')}',
              label: 'DI ETALASE',
            ),
            _KpiTile(
              icon: Icons.local_shipping_rounded,
              value: '${pick('in_transit')}',
              label: 'DALAM PERJALANAN',
            ),
            _KpiTile(
              icon: Icons.shopping_cart_checkout_rounded,
              value: '${pick('sold')}',
              label: 'TERJUAL',
            ),
            _KpiTile(
              icon: Icons.hourglass_bottom_rounded,
              value: '${s['nearExpiry30'] ?? 0}',
              label: '≤ 30 HARI',
            ),
            _KpiTile(
              icon: Icons.event_busy_rounded,
              value: '${s['expired'] ?? 0}',
              label: 'KADALUARSA',
            ),
          ]),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: _miniTile(
                  'Batch',
                  '${s['batches'] ?? 0}',
                  Icons.view_week_rounded,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: _miniTile(
                  'Kardus',
                  '${s['cartons'] ?? 0}',
                  Icons.inventory_rounded,
                ),
              ),
            ],
          ),
          const SizedBox(height: 18),
          const Text(
            'Aksi Cepat',
            style: TextStyle(
              fontWeight: FontWeight.w900,
              letterSpacing: 1.1,
              fontSize: 11,
              color: kMuted,
            ),
          ),
          const SizedBox(height: 8),
          OutlinedButton.icon(
            onPressed: _seeding ? null : _seedDemo,
            icon: _seeding
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.science_rounded),
            label: Text(
              _seeding ? 'Menyemai data…' : 'Seed Data Demo (Kopi Selasih)',
            ),
            style: OutlinedButton.styleFrom(
              shape: const StadiumBorder(),
              padding: const EdgeInsets.symmetric(vertical: 12),
            ),
          ),
          const SizedBox(height: 8),
          const Text(
            'Pelacakan penuh (scan-to-transfer, kardus, bulk edit) tersedia di tab Serial & Batch.',
            style: TextStyle(fontSize: 11, color: kMuted),
          ),
        ],
      ),
    );
  }

  Widget _kpiRow(List<_KpiTile> tiles) => LayoutBuilder(
    builder: (context, constraints) {
      final cols = constraints.maxWidth < 700 ? 2 : 3;
      return GridView.count(
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        crossAxisCount: cols,
        mainAxisSpacing: 10,
        crossAxisSpacing: 10,
        childAspectRatio: 2.15,
        children: tiles,
      );
    },
  );

  Widget _miniTile(String label, String value, IconData icon) => Container(
    padding: const EdgeInsets.all(12),
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(16),
      border: Border.all(color: const Color(0xFFE4E8DE)),
    ),
    child: Row(
      children: [
        Container(
          width: 44,
          height: 44,
          decoration: BoxDecoration(
            color: kCream,
            borderRadius: BorderRadius.circular(12),
          ),
          child: Icon(icon, color: kDeep),
        ),
        const SizedBox(width: 10),
        Column(
          mainAxisAlignment: MainAxisAlignment.center,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              value,
              style: const TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.w900,
                color: kInk,
              ),
            ),
            Text(
              label.toUpperCase(),
              style: const TextStyle(
                fontSize: 8.5,
                letterSpacing: 1.2,
                color: kMuted,
                fontWeight: FontWeight.w800,
              ),
            ),
          ],
        ),
      ],
    ),
  );
}

class _KpiTile extends StatelessWidget {
  const _KpiTile({
    required this.icon,
    required this.value,
    required this.label,
  });
  final IconData icon;
  final String value;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFFE4E8DE)),
      ),
      child: Row(
        children: [
          Container(
            width: 42,
            height: 42,
            decoration: BoxDecoration(
              color: kDeep,
              borderRadius: BorderRadius.circular(11),
            ),
            child: Icon(icon, color: kGold, size: 20),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  value,
                  style: const TextStyle(
                    fontSize: 21,
                    fontWeight: FontWeight.w900,
                    color: kInk,
                  ),
                ),
                Text(
                  label,
                  style: const TextStyle(
                    fontSize: 8,
                    letterSpacing: 0.7,
                    color: kMuted,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

// ================================================================ serial
class _SerialTab extends StatefulWidget {
  const _SerialTab();

  @override
  State<_SerialTab> createState() => _SerialTabState();
}

class _SerialTabState extends State<_SerialTab> {
  final _search = TextEditingController();
  List<Map<String, dynamic>> _items = const [];
  int _total = 0;
  bool _loading = true;
  String? _error;
  String _status = '';
  String _expiry = '';

  static const _statusChips = [
    ('', 'Semua'),
    ('in_stock', 'Di stok'),
    ('in_transit', 'Dalam perjalanan'),
    ('on_display', 'Di etalase'),
    ('sold', 'Terjual'),
    ('disposed', 'Dibuang'),
  ];
  static const _expiryChips = [
    ('', 'Semua expiry'),
    ('soon', '≤ 30 hari'),
    ('expired', 'Kadaluarsa'),
  ];

  @override
  void initState() {
    super.initState();
    _search.addListener(() => setState(() {}));
    _load();
  }

  @override
  void dispose() {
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
      final page = await api.fetchTraceUnits(
        q: _search.text,
        status: _status,
        expiry: _expiry,
        limit: 200,
      );
      if (!mounted) return;
      setState(() {
        _items = page.items;
        _total = page.total;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = '$e'.replaceAll('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _openScanner() async {
    // Layar tracing admin-only; baca peran sebelum async gap agar BuildContext
    // tidak dipakai setelah scanner menunggu hasil.
    final isAdmin = isInstituteAdmin(context);
    final raw = await showQrScannerSheet(
      context,
      title: 'Pindai QR / Serial Namlah',
    );
    if (raw == null || raw.isEmpty || !mounted) return;
    final code = raw.trim();

    // Serial trace (unit `NAM-<FAB>-...` / kardus `NAM-CTN-...`, atau URL
    // `/trace/<serial>`) tetap memakai traceLookup. Uppercase HANYA di sini:
    // kode identitas `/q/...` dan `SMT-...` harus dikirim apa adanya ke resolver.
    final traceSerial = _asTraceSerial(code);
    if (traceSerial != null) {
      await _openUnitByCode(traceSerial);
      return;
    }
    await showQrScanFlow(context, raw, isAdmin: isAdmin);
  }

  /// Kembalikan serial trace bila hasil scan memang serial/URL trace.
  String? _asTraceSerial(String raw) {
    var code = raw.trim();
    if (code.contains('/trace/')) {
      code = code.split('/trace/').last.split('?').first;
    } else {
      code = code.split('?').first;
    }
    code = code.trim();
    // Serial unit & kardus Namlah selalu diawali NAM- (case-insensitive saat scan).
    if (!RegExp(r'^NAM-', caseSensitive: false).hasMatch(code)) return null;
    return code.toUpperCase();
  }

  Future<void> _openUnitByCode(String code) async {
    try {
      final result = await context.read<ApiClient>().traceLookup(code);
      if (!mounted) return;
      if (result['kind'] == 'unit') {
        await _openUnit(Map<String, dynamic>.from(result['item'] as Map));
      } else if (result['kind'] == 'carton') {
        await _openCarton(Map<String, dynamic>.from(result['item'] as Map));
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))),
      );
    }
  }

  Future<void> _openUnit(Map<String, dynamic> item) async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) => TraceUnitDetailSheet(
        serial: item['serial'] as String,
        onChanged: () => _load(),
      ),
    );
  }

  Future<void> _openCarton(Map<String, dynamic> item) async {
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (ctx) =>
          TraceCartonDetailSheet(carton: item, onChanged: () => _load()),
    );
  }

  @override
  Widget build(BuildContext context) {
    return RefreshIndicator(
      onRefresh: _load,
      color: kGreen,
      child: CustomScrollView(
        slivers: [
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(12, 12, 12, 8),
              child: Column(
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: _search,
                          onSubmitted: (_) => _load(),
                          decoration: InputDecoration(
                            hintText: 'Cari serial / batch / pabrik…',
                            prefixIcon: const Icon(Icons.search_rounded),
                            isDense: true,
                            border: OutlineInputBorder(
                              borderRadius: BorderRadius.circular(14),
                            ),
                            filled: true,
                            fillColor: Colors.white,
                            suffixIcon: IconButton(
                              icon: const Icon(Icons.search_rounded),
                              onPressed: _load,
                            ),
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      IconButton.filled(
                        onPressed: _openScanner,
                        tooltip: 'Pindai QR / serial',
                        style: IconButton.styleFrom(
                          backgroundColor: kDeep,
                          foregroundColor: kGold,
                        ),
                        iconSize: 26,
                        icon: const Icon(Icons.qr_code_scanner_rounded),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: Row(
                      children: [
                        for (final (value, label) in _statusChips)
                          Padding(
                            padding: const EdgeInsets.only(right: 8),
                            child: FilterChip(
                              selected: _status == value,
                              label: Text(label),
                              onSelected: (_) {
                                setState(() => _status = value);
                                _load();
                              },
                            ),
                          ),
                        const SizedBox(width: 4),
                        for (final (value, label) in _expiryChips)
                          Padding(
                            padding: const EdgeInsets.only(right: 8),
                            child: FilterChip(
                              selected: _expiry == value,
                              label: Text(label),
                              onSelected: (_) {
                                setState(() => _expiry = value);
                                _load();
                              },
                            ),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 4),
                  Align(
                    alignment: Alignment.centerLeft,
                    child: Text(
                      '$_total serial',
                      style: const TextStyle(
                        fontSize: 11,
                        color: kMuted,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
          if (_loading)
            const SliverFillRemaining(
              child: Center(child: CircularProgressIndicator(color: kGreen)),
            )
          else if (_error != null)
            SliverFillRemaining(
              hasScrollBody: false,
              child: Center(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(
                        Icons.cloud_off_rounded,
                        size: 44,
                        color: kMuted,
                      ),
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
              ),
            )
          else if (_items.isEmpty)
            const SliverFillRemaining(
              hasScrollBody: false,
              child: Center(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.qr_code_2_rounded, size: 54, color: kMuted),
                    SizedBox(height: 10),
                    Text(
                      'Belum ada serial.\nTab Batch & Cetak → buat batch → generate serial.',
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
              padding: const EdgeInsets.fromLTRB(12, 4, 12, 32),
              sliver: SliverList.separated(
                itemCount: _items.length,
                separatorBuilder: (_, __) => const SizedBox(height: 8),
                itemBuilder: (context, i) => _buildUnitCard(_items[i]),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildUnitCard(Map<String, dynamic> item) {
    final days = (item['daysToExpiry'] as num?)?.toInt();
    final near = item['isNearExpiry'] == true;
    final expired = item['isExpired'] == true;
    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(16),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => _openUnit(item),
        child: Container(
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: const Color(0xFFE4E8DE)),
          ),
          child: Row(
            children: [
              Container(
                width: 56,
                height: 56,
                decoration: BoxDecoration(
                  color: kCream,
                  borderRadius: BorderRadius.circular(12),
                ),
                alignment: Alignment.center,
                child: QrImageView(
                  data: 'https://namlah.lokal.or.id/trace/${item['serial']}',
                  size: 46,
                  backgroundColor: Colors.white,
                  errorCorrectionLevel: QrErrorCorrectLevel.L,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      item['serial'] as String? ?? '',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontWeight: FontWeight.w900,
                        fontSize: 12,
                        fontFamily: 'monospace',
                        color: kInk,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      '${item['product']} · ${item['batchCode']}',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontSize: 10.5,
                        color: kMuted,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 3),
                    Row(
                      children: [
                        Flexible(
                          child: Text(
                            item['ownerName'] as String? ?? '-',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontSize: 10,
                              color: kInk,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        _statusChip(item['status'] as String? ?? 'in_stock'),
                        if (near) ...[
                          const SizedBox(width: 6),
                          _expiryBadge('$days hari', false),
                        ],
                        if (expired) ...[
                          const SizedBox(width: 6),
                          _expiryBadge('EXPIRED', true),
                        ],
                      ],
                    ),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right_rounded, color: kMuted),
            ],
          ),
        ),
      ),
    );
  }

  Widget _statusChip(String status) {
    final map = {
      'in_stock': ('STOK', const Color(0xFFE4F5EA), kGreen),
      'in_transit': (
        'TRANSIT',
        const Color(0xFFE7EEF9),
        const Color(0xFF1D4ED8),
      ),
      'on_display': (
        'ETALASE',
        const Color(0xFFFBF3D9),
        const Color(0xFF8A6D1A),
      ),
      'sold': ('TERJUAL', const Color(0xFFF1E8FD), const Color(0xFF6D28D9)),
      'disposed': ('DIBUANG', const Color(0xFFFEECEC), Colors.redAccent),
      'returned': ('RETUR', const Color(0xFFFFF0E0), const Color(0xFFB45309)),
      'expired': ('KADALUARSA', const Color(0xFFFEECEC), Colors.redAccent),
    };
    final (label, bg, fg) =
        map[status] ?? (status, const Color(0xFFEDEDED), kInk);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 8,
          fontWeight: FontWeight.w900,
          letterSpacing: 0.6,
          color: fg,
        ),
      ),
    );
  }

  Widget _expiryBadge(String text, bool expired) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
      decoration: BoxDecoration(
        color: expired ? const Color(0xFFFEECEC) : const Color(0xFFFFF4E5),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        text,
        style: TextStyle(
          fontSize: 8,
          fontWeight: FontWeight.w900,
          letterSpacing: 0.5,
          color: expired ? Colors.redAccent : const Color(0xFFB45309),
        ),
      ),
    );
  }
}

// ================================================================= batch
class _BatchTab extends StatefulWidget {
  const _BatchTab();

  @override
  State<_BatchTab> createState() => _BatchTabState();
}

class _BatchTabState extends State<_BatchTab> {
  List<Map<String, dynamic>> _batches = const [];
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
      final list = await context.read<ApiClient>().fetchTraceBatches();
      if (mounted) setState(() => _batches = list);
    } catch (e) {
      if (mounted) setState(() => _error = '$e'.replaceAll('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _createBatch() async {
    final created = await Navigator.of(
      context,
    ).push<bool>(MaterialPageRoute(builder: (_) => const TraceBatchFormPage()));
    if (created == true) await _load();
  }

  @override
  Widget build(BuildContext context) {
    return RefreshIndicator(
      onRefresh: _load,
      color: kGreen,
      child: ListView(
        padding: const EdgeInsets.all(12),
        children: [
          SizedBox(
            height: 46,
            child: FilledButton.icon(
              onPressed: _createBatch,
              style: FilledButton.styleFrom(
                backgroundColor: kGold,
                foregroundColor: kDeep,
                shape: const StadiumBorder(),
              ),
              icon: const Icon(Icons.add_rounded),
              label: const Text(
                'Batch Produksi Baru',
                style: TextStyle(fontWeight: FontWeight.w900),
              ),
            ),
          ),
          const SizedBox(height: 10),
          if (_loading)
            const Center(
              child: Padding(
                padding: EdgeInsets.all(40),
                child: CircularProgressIndicator(color: kGreen),
              ),
            ),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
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
          if (!_loading && _error == null && _batches.isEmpty)
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 48),
              child: Center(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.view_week_rounded, size: 54, color: kMuted),
                    SizedBox(height: 10),
                    Text(
                      'Belum ada batch.\nBuat batch produksi pertama atau pakai Seed Demo di tab Dashboard.',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        color: kMuted,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          for (final batch in _batches) _buildBatchCard(batch),
        ],
      ),
    );
  }

  Widget _buildBatchCard(Map<String, dynamic> batch) {
    final planned = (batch['qtyPlanned'] as num?)?.toInt() ?? 0;
    final generated = (batch['qtyGenerated'] as num?)?.toInt() ?? 0;
    final progress = planned > 0
        ? (generated / planned).clamp(0.0, 1.0)
        : (generated > 0 ? 1.0 : 0.0);
    final expiry = batch['expiryDate'] as String? ?? '';
    final status = batch['status'] as String? ?? 'draft';
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: InkWell(
        onTap: () async {
          await Navigator.of(context).push(
            MaterialPageRoute(
              builder: (_) =>
                  TraceBatchDetailScreen(batchId: (batch['id'] as num).toInt()),
            ),
          );
          if (mounted) _load();
        },
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      batch['code'] as String? ?? '',
                      style: const TextStyle(
                        fontWeight: FontWeight.w900,
                        fontFamily: 'monospace',
                        fontSize: 13,
                        color: kInk,
                      ),
                    ),
                  ),
                  _batchStatusChip(status),
                ],
              ),
              const SizedBox(height: 2),
              Text(
                '${batch['product']} · ${batch['factory']}',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 11.5,
                  color: kMuted,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 6),
              Row(
                children: [
                  const Icon(Icons.event_rounded, size: 12, color: kMuted),
                  const SizedBox(width: 4),
                  Text(
                    'Produksi ${batch['productionDate'] ?? '-'} · Kadaluarsa $expiry',
                    style: const TextStyle(
                      fontSize: 10,
                      color: kMuted,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const Spacer(),
                  Text(
                    '$generated/$planned',
                    style: const TextStyle(
                      fontSize: 10.5,
                      fontWeight: FontWeight.w900,
                      color: kInk,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              ClipRRect(
                borderRadius: BorderRadius.circular(6),
                child: LinearProgressIndicator(
                  value: progress,
                  minHeight: 6,
                  backgroundColor: const Color(0xFFE4E8DE),
                  color: progress >= 1 ? kGreen : kGold,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _batchStatusChip(String status) {
    final map = {
      'draft': ('DRAFT', const Color(0xFFFBF3D9), const Color(0xFF8A6D1A)),
      'printing': (
        'MENCETAK',
        const Color(0xFFE7EEF9),
        const Color(0xFF1D4ED8),
      ),
      'active': ('AKTIF', const Color(0xFFE4F5EA), kGreen),
      'closed': ('SELESAI', const Color(0xFFEDEDED), kMuted),
    };
    final (label, bg, fg) =
        map[status] ?? (status.toUpperCase(), const Color(0xFFEDEDED), kInk);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 8,
          fontWeight: FontWeight.w900,
          letterSpacing: 0.8,
          color: fg,
        ),
      ),
    );
  }
}
