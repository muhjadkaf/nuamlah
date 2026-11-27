import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api_client.dart';
import '../kai/kai_route.dart';
import '../kai/kai_timetable.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';

const kMapCenter = LatLng(-8.172, 113.699);
const kStasiunJember = LatLng(-8.1647, 113.7037); // Stasiun Jember (JR) — data OSM

const _kindLabel = {
  'umkm': 'UMKM',
  'kurir': 'Kurir',
  'ojek': 'Ojek',
  'becak': 'Becak',
  'taxi': 'Taxi',
  'angkot': 'Angkot',
  'buskota': 'Bus Kota',
  'kereta': 'Kereta',
  'shuttle': 'Shuttle',
  'antarkota': 'Bus Antar Kota',
  'angkutan': 'Angkutan',
  'koloni': 'Koloni',
  'member': 'Semut',
};

const _kindColor = {
  'umkm': Color(0xFF1F7A4D),
  'kurir': Color(0xFF274B8A),
  'ojek': Color(0xFFB3560E),
  'becak': Color(0xFF8A5A00),
  'taxi': Color(0xFFB38A00),
  'angkot': Color(0xFF8A3B12),
  'buskota': Color(0xFF1F7A4D),
  'kereta': Color(0xFF6A3FA0),
  'shuttle': Color(0xFF0E6EA8),
  'antarkota': Color(0xFF0F6F6A),
  'angkutan': Color(0xFFB3560E),
  'koloni': Color(0xFF6A3FA0),
  'member': Color(0xFF5B6B57),
};

class MapScreen extends StatefulWidget {
  const MapScreen({super.key});

  @override
  State<MapScreen> createState() => _MapScreenState();
}

class _MapScreenState extends State<MapScreen> {
  List<PartnerPin> _pins = const [];
  List<_AngkotRoute> _routes = const [];
  List<Polyline> _railPolylines = const [];
  List<CircleMarker<Object>> _railStationCircles = const [];
  KaiTimetable? _timetable;
  List<KaiPosition> _keretaPositions = const [];
  bool _loading = true;
  String? _error;
  bool _showAngkot = true;
  bool _showStasiun = true;
  bool _showKeretaMarkers = true;
  String _kaClassFilter = 'all'; // all | ekonomi | eksekutif | komuter
  String _filter = 'all';
  final Set<String> _hiddenRouteCodes = {};
  final Set<String> _expandedCats = {'angkot'};
  final _banner = BannerCollapseController();

  Timer? _keretaTimer;

  @override
  void initState() {
    super.initState();
    _loadAll();
    _keretaTimer = Timer.periodic(const Duration(seconds: 30), (_) {
      if (mounted && _timetable != null) setState(() => _keretaPositions = estimateTrainPositions(_timetable!, DateTime.now()));
    });
  }

  @override
  void dispose() {
    _keretaTimer?.cancel();
    _banner.dispose();
    super.dispose();
  }

  Future<void> _loadAll() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final api = context.read<ApiClient>();
      final koloni = api.identity?.koloniCode ?? '';
      final pins = await api.fetchPins(koloni);
      final routes = await _loadAngkot();
      final rail = await _loadRail();
      final timetable = await KaiTimetable.load().catchError((Object e) {
        debugPrint('MapScreen: GAPEKA 2025 gagal dimuat: $e');
        return KaiTimetable(stations: const [], trains: const []);
      });
      if (!mounted) return;
      if (routes.isEmpty) {

        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Data jalur angkot belum bisa dimuat.')));
      }
      // Rute yang dipilih di TransportasiScreen dikirim lewat arguments;
      // tampilkan sebagai satu-satunya jalur angkot agar mudah dilihat.
      final argument = ModalRoute.of(context)?.settings.arguments;
      final selected = argument is AngkotRoute ? _fromApiRoute(argument) : null;
      setState(() {
        _pins = pins.where((p) => p.latitude != 0 && p.longitude != 0).toList();
        _routes = selected != null ? [selected] : [...routes, ...rail.pseudo];
        _railPolylines = rail.lines;
        _railStationCircles = rail.circles;
        _timetable = timetable;
        _keretaPositions = estimateTrainPositions(timetable, DateTime.now());
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Pin peta belum bisa dimuat. Periksa koneksi lalu coba lagi.';
        _loading = false;
      });
    }
  }

  /// Jalur rel pulau Jawa dari OpenStreetMap (data © OpenStreetMap contributors, ODbL).
  /// Dikembalikan sebagai satu-satunya list objek Polyline/CircleMarker yang sudah jadi
  /// agar layer tidak dibangun ulang tiap setState.
  Future<({List<Polyline> lines, List<CircleMarker<Object>> circles, List<_AngkotRoute> pseudo})> _loadRail() async {
    try {
      final raw = await rootBundle.loadString('assets/data/rail_lines.json');
      final decoded = json.decode(raw) as Map<String, dynamic>;
      const railColor = Color(0xFF6A3FA0);
      const stationColor = Color(0xFFD97D02);

      final lines = <Polyline>[];
      for (final rawLine in (decoded['lines'] as List? ?? const [])) {
        final pts = ((rawLine as Map<String, dynamic>)['pts'] as List)
            .map((p) => LatLng((p as List)[0] as double, p[1] as double))
            .toList();
        if (pts.length >= 2) {
          lines.add(Polyline(points: pts, strokeWidth: 1.7, color: railColor.withValues(alpha: 0.8)));
        }
      }
      final circles = <CircleMarker<Object>>[];
      for (final rawStation in (decoded['stations'] as List? ?? const [])) {
        final s = rawStation as Map<String, dynamic>;
        circles.add(CircleMarker(
          point: LatLng((s['la'] as num).toDouble(), (s['ln'] as num).toDouble()),
          radius: 3.2,
          color: stationColor.withValues(alpha: 0.35),
          borderColor: stationColor,
          borderStrokeWidth: 0.8,
        ));
      }
      final pseudo = <_AngkotRoute>[
        _AngkotRoute(code: 'RAIL-LINES', name: 'Jalur Rel Pulau Jawa (${lines.length} ruas)', color: railColor, lines: const []),
        _AngkotRoute(code: 'RAIL-STATIONS', name: '${circles.length} Stasiun di Pulau Jawa', color: stationColor, lines: const []),
      ];
      return (lines: lines, circles: circles, pseudo: pseudo);
    } catch (e) {
      debugPrint('MapScreen: jalur rel gagal dimuat: $e');
      return (lines: <Polyline>[], circles: <CircleMarker>[], pseudo: <_AngkotRoute>[]);
    }
  }

  /// Konversi rute dari endpoint detail API ke bentuk internal peta.
  _AngkotRoute _fromApiRoute(AngkotRoute source) {
    final hex = source.color.replaceFirst('#', '');
    final parsed = int.tryParse(hex.length == 6 ? 'FF$hex' : hex, radix: 16);
    return _AngkotRoute(
      code: source.code,
      name: source.relation,
      color: Color(parsed ?? 0xFF8A3B12),
      lines: source.lines
          .map((line) => line.map((p) => LatLng(p[0], p[1])).toList())
          .toList(),
    );
  }

  Future<List<_AngkotRoute>> _loadAngkot() async {
    try {
      final raw = await rootBundle.loadString('assets/data/angkot_routes.json');
      final decoded = json.decode(raw) as List<dynamic>;
      return decoded.map((e) {
        final map = Map<String, dynamic>.from(e as Map);
        final color = Color(int.parse('FF${(map['color'] as String? ?? '#888888').replaceFirst('#', '')}', radix: 16));
        final lines = (map['lines'] as List<dynamic>? ?? const [])
            .map((line) => (line as List<dynamic>).map((p) {
                  final pair = p as List<dynamic>;
                  return LatLng((pair[0] as num).toDouble(), (pair[1] as num).toDouble());
                }).toList())
            .toList();
        return _AngkotRoute(code: '${map['code']}', name: '${map['name']}', color: color, lines: lines);
      }).toList();
    } catch (e) {
      debugPrint('MapScreen: jalur angkot gagal dimuat: $e');
      return const [];
    }
  }

  String _pinKind(PartnerPin pin) => pin.isTransport ? pin.roleCode.toLowerCase() : pin.partnerKind.toLowerCase();

  List<PartnerPin> get _filteredPins {
    if (_filter == 'all') return _pins;
    return _pins.where((p) => _pinKind(p) == _filter).toList();
  }

  Set<String> get _kindsPresent => _pins.map((p) => _pinKind(p)).toSet();

  List<_AngkotRoute> get _visibleRoutes => _routes.where((r) => !_hiddenRouteCodes.contains(r.code)).toList();

  @override
  Widget build(BuildContext context) {
    final filtered = _filteredPins;
    final api = context.watch<ApiClient>();
    final identity = api.identity;
    final koloni = identity?.koloniCode?.trim() ?? '';
    final name = (identity?.name?.trim().isNotEmpty ?? false) ? identity!.name!.trim() : 'Semut';
    final role = identity?.roleCode ?? '';
    final semutId = identity?.semutId ?? '';
    return NotificationListener<ScrollNotification>(
      onNotification: _banner.handleScroll,
      child: ColoredBox(
        color: kCream,
        child: Column(
          children: [
            AppHeroBanner(
              controller: _banner,
              name: name,
              koloni: koloni,
              role: role,
              semutId: semutId,
              pageTitle: 'Peta Koloni',
              onBack: () => Navigator.of(context).maybePop(),
              controls: _buildHeroControls(),
            ),
          Expanded(
            child: Stack(
        children: [
        NamlahMapView(
          initialCenter: kMapCenter,
          initialZoom: 12.6,
          maxZoom: 18.5,
          userAgentPackageName: 'app.lokalmart.namlah',
          children: [
            if (_showAngkot && !_hiddenRouteCodes.contains('RAIL-LINES'))
              PolylineLayer(polylines: _railPolylines),
            if (_showAngkot && !_hiddenRouteCodes.contains('RAIL-STATIONS'))
              CircleLayer(circles: _railStationCircles),
            if (_showAngkot)
              PolylineLayer(
                polylines: [
                  for (final route in _visibleRoutes.where((r) => !r.code.startsWith('RAIL-')))
                    for (final line in route.lines)
                      Polyline(points: line, strokeWidth: 4, color: route.color.withValues(alpha: 0.85)),
                ],
              ),
            MarkerLayer(
              markers: [
                for (final pin in filtered)
                  Marker(
                    point: LatLng(pin.latitude, pin.longitude),
                    width: 40,
                    height: 40,
                    child: GestureDetector(
                      onTap: () => _showPinSheet(context, pin),
                      child: Icon(
                        pin.isTransport ? Icons.two_wheeler_rounded : Icons.location_on_rounded,
                                        size: pin.isTransport ? 30 : 34,
                                        color: _kindColor[_pinKind(pin)] ?? _kindColor['member'],
                        shadows: const [Shadow(blurRadius: 2, color: Colors.black54, offset: Offset(0, 1))],
                      ),
                    ),
                  ),
              ],
            ),
            Positioned(
              right: 8,
              bottom: 100,
              child: const RichAttributionWidget(
                attributions: [TextSourceAttribution('© OpenStreetMap contributors · Jalur angkot: Wikimedia Commons (ODbL) · Jalur rel: OpenStreetMap (ODbL)')],
              ),
            ),
            if (_showStasiun) // Stasiun Jember + marker KA (GAPEKA 2025, estimasi)
              MarkerLayer(
                markers: [
                  Marker(
                    point: kStasiunJember,
                    width: 36,
                    height: 36,
                    child: GestureDetector(
                      onTap: () => _showKeretaSheet(context),
                      child: const Icon(Icons.train_rounded, color: Color(0xFF6A3FA0), size: 30, shadows: [Shadow(blurRadius: 2, color: Colors.black54, offset: Offset(0, 1))]),
                    ),
                  ),
                  if (_showKeretaMarkers)
                    for (final pos in _keretaPositions)
                      if (_passesKaClassFilter(pos.train))
                        Marker(
                        point: pos.position,
                        width: 26,
                        height: 26,
                        child: GestureDetector(
                          onTap: () => _showKeretaDetail(context, pos),
                          child: const Icon(Icons.directions_railway_filled_rounded, color: Color(0xFFB3372A), size: 22, shadows: [Shadow(blurRadius: 2, color: Colors.black54, offset: Offset(0, 1))]),
                        ),
                      ),
                ],
              ),
          ],
        ),
        if (_loading)
          const Center(child: CircularProgressIndicator(color: kGold)),
                if (_error != null && !_loading)
                  Center(
                    child: Container(
                      margin: const EdgeInsets.all(24),
                      padding: const EdgeInsets.all(18),
                      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(18)),
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const Icon(Icons.cloud_off_rounded, size: 40, color: kMuted),
                          const SizedBox(height: 8),
                          Text(_error!, textAlign: TextAlign.center),
                          const SizedBox(height: 12),
                          OutlinedButton(onPressed: _loadAll, child: const Text('Muat ulang')),
                        ],
                      ),
                    ),
                  ),
            ],
          ),
        ),
      ],
    ),
      ),
    );
  }

  Widget _buildHeroControls() {
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SizedBox(
          height: 30,
          child: ListView(
            scrollDirection: Axis.horizontal,
            clipBehavior: Clip.none,
            physics: const BouncingScrollPhysics(),
            children: [
              HeroChip(label: 'Semua', active: _filter == 'all', onTap: () => setState(() => _filter = 'all')),
              for (final kind in const ['umkm', 'ojek', 'kurir', 'becak', 'taxi', 'angkot', 'buskota', 'kereta', 'shuttle', 'antarkota', 'angkutan', 'koloni', 'member'])
                if (_kindsPresent.contains(kind))
                  HeroChip(
                    label: _kindLabel[kind]!,
                    active: _filter == kind,
                    dot: _kindColor[kind],
                    onTap: () => setState(() => _filter = _filter == kind ? 'all' : kind),
                  ),
            ],
          ),
        ),
        const SizedBox(height: 8),
        SizedBox(
          height: 34,
          child: ListView(
            scrollDirection: Axis.horizontal,
            clipBehavior: Clip.none,
            physics: const BouncingScrollPhysics(),
            children: [
              HeroChip(
                label: 'Moda Transportasi',
                icon: Icons.account_tree_rounded,
                onTap: _openTransportSheet,
              ),
              HeroChip(
                label: _showAngkot ? 'Sembunyikan Jalur' : 'Tampilkan Jalur',
                icon: Icons.directions_bus_rounded,
                active: _showAngkot,
                onTap: () => setState(() => _showAngkot = !_showAngkot),
              ),
            ],
          ),
        ),
      ],
    );
  }

  bool _passesKaClassFilter(KaiTrain train) {
    switch (_kaClassFilter) {
      case 'ekonomi':
        return classifyKaiTrain(train) == KaiTrainClass.ekonomi;
      case 'eksekutif':
        return classifyKaiTrain(train) == KaiTrainClass.eksekutif;
      case 'komuter':
        final c = classifyKaiTrain(train);
        return c == KaiTrainClass.commuter || c == KaiTrainClass.bandara;
      default:
        return true;
    }
  }

  Future<void> _openTransportSheet() {
    return showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (context) => _TransportSheet(
        routes: _routes,
        timetable: _timetable,
        showRoutes: _showAngkot,
        hiddenRouteCodes: _hiddenRouteCodes,
        expandedCats: _expandedCats,
        showStasiun: _showStasiun,
        onToggleStasiun: (value) => setState(() => _showStasiun = value),
        showKeretaMarkers: _showKeretaMarkers,
        onToggleKeretaMarkers: (value) => setState(() => _showKeretaMarkers = value),
        kaClassFilter: _kaClassFilter,
        onKaClassFilter: (value) => setState(() => _kaClassFilter = value),
        onShowKeretaSheet: () => _showKeretaSheet(context),
        onSelectAll: () => setState(() => _hiddenRouteCodes.clear()),
        onToggleShowRoutes: (value) => setState(() => _showAngkot = value),
        onToggleRoute: (code, show) => setState(() {
          if (show) {
            _hiddenRouteCodes.remove(code);
          } else {
            _hiddenRouteCodes.add(code);
          }
        }),
        onClearAll: () => setState(() => _hiddenRouteCodes.addAll(_routes.map((r) => r.code))),
        onToggleCategory: (id) => setState(() {
          if (_expandedCats.contains(id)) {
            _expandedCats.remove(id);
          } else {
            _expandedCats.add(id);
          }
        }),
      ),
    );
  }

  void _showKeretaSheet(BuildContext context) {
    final tt = _timetable;
    final jemberTrains = tt != null ? trainsAtStation(tt, 'JR') : const <({KaiTrain train, KaiStation station, int arrivMs, int departMs})>[];
    final keberangkatan = <({KaiTrain train, KaiStation station, int arrivMs, int departMs})>[];
    final kedatangan = <({KaiTrain train, KaiStation station, int arrivMs, int departMs})>[];
    final lewat = <({KaiTrain train, KaiStation station, int arrivMs, int departMs})>[];
    for (final r in jemberTrains) {
      final stopsHere = r.departMs > r.arrivMs;
      final isOrigin = r.train.from == 'JR';
      final isTerminus = r.train.to == 'JR';
      if (isOrigin || stopsHere) keberangkatan.add(r);
      if (isTerminus) kedatangan.add(r);
      if (!isOrigin && !stopsHere && !isTerminus) lewat.add(r);
    }
    keberangkatan.sort((a, b) => a.departMs.compareTo(b.departMs));
    kedatangan.sort((a, b) => a.arrivMs.compareTo(b.arrivMs));
    lewat.sort((a, b) => a.arrivMs.compareTo(b.arrivMs));
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (sheetContext) => DraggableScrollableSheet(
        initialChildSize: 0.8,
        minChildSize: 0.45,
        maxChildSize: 0.98,
        expand: false,
        snap: true,
        builder: (context, scrollController) => Container(
          decoration: const BoxDecoration(
            color: kCream,
            borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
          ),
          child: SafeArea(
            child: Column(
              children: [
                const SizedBox(height: 10),
                Container(width: 40, height: 4, decoration: BoxDecoration(color: const Color(0xFFD5DDD2), borderRadius: BorderRadius.circular(2))),
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 10, 8, 4),
                  child: Row(
                    children: [
                      const CircleAvatar(radius: 17, backgroundColor: kDeep, child: Icon(Icons.train_rounded, size: 20, color: kGold)),
                      const SizedBox(width: 10),
                      const Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('Kereta API — Stasiun Jember (JR)', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: kDeep)),
                            Text('Jalan Wijaya Kusuma No. 5, Jemberlor, Patrang', style: TextStyle(fontSize: 10, color: kMuted)),
                          ],
                        ),
                      ),
                      IconButton(onPressed: () => Navigator.of(sheetContext).pop(), icon: const Icon(Icons.close_rounded)),
                    ],
                  ),
                ),
                const Padding(
                  padding: EdgeInsets.fromLTRB(16, 0, 16, 6),
                  child: Text('GAPEKA 2025 (arsip resmi, bukan real-time) · GAPEKA 2026 berlaku 1 Des 2026 · posisi diperkirakan dari jadwal', style: TextStyle(fontSize: 9.5, color: kMuted)),
                ),
                const Divider(height: 1),
                Expanded(
                  child: jemberTrains.isEmpty
                      ? const Center(child: Text('Jadwal GAPEKA belum bisa dimuat.', style: TextStyle(color: kMuted, fontSize: 12)))
                      : ListView(
                          controller: scrollController,
                          padding: const EdgeInsets.fromLTRB(16, 12, 16, 26),
                          children: [
                            _kaiSheetSection('KEBERANGKATAN — GAPEKA 2025', keberangkatan, departure: true),
                            const SizedBox(height: 12),
                            _kaiSheetSection('KEDATANGAN — GAPEKA 2025', kedatangan, departure: false),
                            const SizedBox(height: 12),
                            _kaiSheetSection('LEWAT TANPA BERHENTI (Ls)', lewat, departure: false, passThrough: true),
                            const SizedBox(height: 10),
                            const Text(
                              'Sumber: GAPEKA 2025 (PT KAI) lewat API publik gapeka2025.com · Posisi/estimasi diperkirakan dari jadwal, bukan data real-time. Konfirmasi jadwal & tiket lewat Access by KAI.',
                              style: TextStyle(fontSize: 9, color: kMuted, height: 1.5),
                            ),
                          ],
                        ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _kaiSheetSection(String header, List<({KaiTrain train, KaiStation station, int arrivMs, int departMs})> rows, {required bool departure, bool passThrough = false}) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(header, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 0.8, color: kMuted)),
        const SizedBox(height: 6),
        if (rows.isEmpty)
          const Padding(
            padding: EdgeInsets.only(bottom: 6),
            child: Text('—', style: TextStyle(color: kMuted, fontSize: 11)),
          )
        else
          for (final row in rows)
            Card(
              margin: const EdgeInsets.only(bottom: 8),
              elevation: 0,
              color: Colors.white,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14), side: const BorderSide(color: Color(0xFFE4E8DE))),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Row(
                  children: [
                    CircleAvatar(
                      radius: 19,
                      backgroundColor: kDeep,
                      child: Text(row.train.code.split('-').first.trim(), style: const TextStyle(color: kGold, fontWeight: FontWeight.w900, fontSize: 10)),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('KA ${row.train.code} · ${row.train.name}', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, color: kDeep)),
                          const SizedBox(height: 2),
                          Text(row.train.relation, style: const TextStyle(fontSize: 11, color: kInk)),
                        ],
                      ),
                    ),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        Text(
                          formatKaiMs(departure ? row.departMs : row.arrivMs),
                          style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 19, color: kGreen, height: 1.0),
                        ),
                        Text(passThrough ? 'lewat' : (departure ? 'berangkat' : 'tiba'), style: const TextStyle(fontSize: 9.5, color: kMuted)),
                      ],
                    ),
                  ],
                ),
              ),
            ),
      ],
    );
  }

  void _showKeretaDetail(BuildContext context, KaiPosition pos) {
    final train = pos.train;
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      backgroundColor: kCream,
      builder: (sheetContext) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 4, 20, 18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  CircleAvatar(radius: 22, backgroundColor: kDeep, child: Text(train.code.split('-').first.trim(), style: const TextStyle(color: kGold, fontWeight: FontWeight.w900, fontSize: 12))),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('KA ${train.code} · ${train.name}', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: kDeep)),
                        Text(train.relation, style: const TextStyle(fontSize: 11.5, color: kInk)),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  Icon(pos.status == 'dwell' ? Icons.schedule_rounded : Icons.location_on_rounded, size: 15, color: kGreen),
                  const SizedBox(width: 6),
                  Expanded(child: Text(pos.desc, style: const TextStyle(fontSize: 11.5, color: kMuted, height: 1.35))),
                ],
              ),
              const SizedBox(height: 10),
              const Text('GAPEKA 2025 (arsip resmi) — estimasi dari jadwal, bukan real-time. Konfirmasi via Access by KAI.', style: TextStyle(fontSize: 9, color: kMuted)),
            ],
          ),
        ),
      ),
    );
  }

  void _showPinSheet(BuildContext context, PartnerPin pin) {
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: kCream,
      showDragHandle: true,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
      builder: (context) {
        final kind = _pinKind(pin);
        final kindLabel = _kindLabel[kind] ?? kind;
        final digits = pin.phone.replaceAll(RegExp(r'[^0-9]'), '');
        var waDigits = digits;
        if (waDigits.startsWith('0')) waDigits = '62${waDigits.substring(1)}';
        if (waDigits.isNotEmpty && !waDigits.startsWith('62')) waDigits = '62$waDigits';
        return SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(20, 4, 20, 16),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    if (pin.isTransport) DataImage(image: pin.image, size: 64, radius: 18),
                    if (pin.isTransport) const SizedBox(width: 12),
                    Expanded(child: Text(pin.name, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w800, color: kDeep))),
                  ],
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  children: [
                    Chip(label: Text(kindLabel), visualDensity: VisualDensity.compact),
                    if (pin.semutId.isNotEmpty) Chip(label: Text(pin.semutId), visualDensity: VisualDensity.compact),
                    if (pin.koloniCode.isNotEmpty) Chip(label: Text(pin.koloniCode), visualDensity: VisualDensity.compact),
                  ],
                ),
                if (pin.isTransport && pin.vehicleLabel.isNotEmpty) ...[
                  const SizedBox(height: 10),
                  ListTile(
                    contentPadding: EdgeInsets.zero,
                    leading: const CircleAvatar(backgroundColor: Color(0xFFEAF1EA), child: Icon(Icons.two_wheeler_rounded, color: kGreen)),
                    title: Text(pin.vehicleLabel, style: const TextStyle(fontWeight: FontWeight.w800, color: kInk)),
                    subtitle: pin.transportRoute.isNotEmpty ? Text('Rute: ${pin.transportRoute}', style: const TextStyle(fontSize: 11, color: kMuted)) : const Text('Sedang aktif di peta koloni', style: TextStyle(fontSize: 11, color: kMuted)),
                  ),
                ],
                if (pin.phone.isNotEmpty) ...[
                  const SizedBox(height: 10),
                  ListTile(
                    contentPadding: EdgeInsets.zero,
                    leading: const CircleAvatar(backgroundColor: Color(0xFFEAF1EA), child: Icon(Icons.call_rounded, color: kGreen)),
                    title: Text(pin.phone),
                    subtitle: const Text("Ketuk ikon untuk hubungi", style: TextStyle(fontSize: 10, color: kMuted)),
                  ),
                  Row(
                    children: [
                      Expanded(
                        child: OutlinedButton.icon(
                          onPressed: () async {
                            final messenger = ScaffoldMessenger.of(context);
                            bool opened = false;
                            try { opened = await launchUrl(Uri(scheme: 'tel', path: pin.phone)); } catch (_) { opened = false; }
                            if (!opened && context.mounted) {
                              messenger.showSnackBar(SnackBar(content: Text('Tidak bisa membuka telepon — angka: ${pin.phone}')));
                            }
                          },
                          icon: const Icon(Icons.call_rounded, size: 17),
                          label: const Text('Telepon'),
                        ),
                      ),
                      const SizedBox(width: 8),
                      if (waDigits.isNotEmpty)
                        Expanded(
                          child: FilledButton.icon(
                            onPressed: () => launchUrl(Uri.parse('https://wa.me/$waDigits'), mode: LaunchMode.externalApplication),
                            style: FilledButton.styleFrom(backgroundColor: const Color(0xFF25D366)),
                            icon: const Icon(Icons.chat_rounded, size: 17, color: Colors.white),
                            label: const Text('WhatsApp', style: TextStyle(color: Colors.white, fontWeight: FontWeight.w800)),
                          ),
                        ),
                    ],
                  ),
                ],

              ],
            ),
          ),
        );
      },
    );
  }
}

class _AngkotRoute {
  final String code;
  final String name;
  final Color color;
  final List<List<LatLng>> lines;

  const _AngkotRoute({required this.code, required this.name, required this.color, required this.lines});
}

/// Kategori moda transportasi — data hanya tersedia untuk angkot & DAMRI (bus kota).
class _TransportCategory {
  final String id;
  final String name;
  final String icon;
  final String description;
  final bool Function(_AngkotRoute route)? match;

  const _TransportCategory({required this.id, required this.name, required this.icon, required this.description, this.match});
}

bool _isDamriRoute(_AngkotRoute r) => r.code.startsWith('DAMRI');
bool _isAngkotRoute(_AngkotRoute r) => !r.code.startsWith('DAMRI');
bool _isRailRoute(_AngkotRoute r) => r.code.startsWith('RAIL-');

const _kTransportCategories = <_TransportCategory>[
  _TransportCategory(id: 'angkot', name: 'Angkot Kota', icon: '🚌', description: 'Angkot dan bus kota Jember — trayek permanen dari Dinas Perhubungan', match: _isAngkotRoute),
  _TransportCategory(id: 'damri', name: 'DAMRI / AKDP', icon: '🚐', description: 'DAMRI antar kota/antar provinsi (AKDP) — Ambulu–Candipuro, Andongrejo, Payangan', match: _isDamriRoute),
  _TransportCategory(id: 'rel', name: 'Jalur Rel', icon: '🚆', description: 'Rel kereta api Pulau Jawa — geometri dari OpenStreetMap', match: _isRailRoute),
  _TransportCategory(id: 'koloni', name: 'Koloni & UMKM', icon: '🏪', description: 'Titik koloni dan UMKM koloni — ditampilkan sebagai pin di peta'),
];

class _TransportSheet extends StatelessWidget {
  const _TransportSheet({
    required this.routes,
    required this.timetable,
    required this.showRoutes,
    required this.hiddenRouteCodes,
    required this.expandedCats,
    required this.onSelectAll,
    required this.onClearAll,
    required this.onToggleShowRoutes,
    required this.onToggleRoute,
    required this.onToggleCategory,
    required this.showStasiun,
    required this.onToggleStasiun,
    required this.showKeretaMarkers,
    required this.onToggleKeretaMarkers,
    required this.kaClassFilter,
    required this.onKaClassFilter,
    required this.onShowKeretaSheet,
  });

  final List<_AngkotRoute> routes;
  final KaiTimetable? timetable;
  final bool showRoutes;
  final Set<String> hiddenRouteCodes;
  final Set<String> expandedCats;
  final VoidCallback onSelectAll;
  final VoidCallback onClearAll;
  final ValueChanged<bool> onToggleShowRoutes;
  final void Function(String code, bool show) onToggleRoute;
  final void Function(String id) onToggleCategory;
  final bool showStasiun;
  final ValueChanged<bool> onToggleStasiun;
  final bool showKeretaMarkers;
  final ValueChanged<bool> onToggleKeretaMarkers;
  final String kaClassFilter;
  final ValueChanged<String> onKaClassFilter;
  final VoidCallback onShowKeretaSheet;

  static const _classChips = [
    ('all', 'Semua kelas'),
    ('ekonomi', 'Ekonomi'),
    ('eksekutif', 'Eksekutif'),
    ('komuter', 'KRL & Bandara'),
  ];

  /// Stasiun Jember — rows for today (filtered from GAPEKA timetable).
  List<({KaiTrain train, KaiStation station, int arrivMs, int departMs})> get _jemberRows {
    final tt = timetable;
    if (tt == null) return const [];
    return trainsAtStation(tt, 'JR');
  }

  List<({KaiTrain train, KaiStation station, int arrivMs, int departMs})> get _upcomingRows {
    final nowMin = DateTime.now().hour * 60 + DateTime.now().minute;
    final future = _jemberRows.where((r) => r.departMs ~/ 60000 >= nowMin).toList()..sort((a, b) => a.departMs.compareTo(b.departMs));
    return future.take(8).toList();
  }

  /// Waktu relatif ("±12 mnt lagi" / "30 mnt lalu").
  String _countdownText(({KaiTrain train, KaiStation station, int arrivMs, int departMs}) row) {
    final now = DateTime.now();
    final nowMin = now.hour * 60 + now.minute;
    final t = row.departMs ~/ 60000;
    if (nowMin < t) return '±${t - nowMin} mnt lagi';
    final ago = nowMin - t;
    return ago == 0 ? 'berangkat' : (ago < 60 ? '$ago mnt lalu' : 'lebih dari 1 jam lalu');
  }

  Widget _kaMiniHeader(String text) => Padding(
        padding: const EdgeInsets.fromLTRB(4, 2, 4, 6),
        child: Text(
          text,
          style: const TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, letterSpacing: 0.8, color: kMuted),
        ),
      );

  Widget _scheduleRow(BuildContext context, ({KaiTrain train, KaiStation station, int arrivMs, int departMs}) row) {
    final nowMin = DateTime.now().hour * 60 + DateTime.now().minute;
    final departed = nowMin >= row.departMs ~/ 60000;
    final stopsHere = row.departMs > row.arrivMs;
    final isPass = !stopsHere && row.train.from != 'JR' && row.train.to != 'JR';
    return ListTile(
      dense: true,
      contentPadding: const EdgeInsets.symmetric(horizontal: 4, vertical: 0),
      onTap: onShowKeretaSheet,
      leading: CircleAvatar(
        radius: 15,
        backgroundColor: kGreen,
        child: Text(row.train.code.split('-').first.trim(), style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800, fontSize: 9)),
      ),
      title: Text('${row.train.name} · KA ${row.train.code}', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: kDeep)),
      subtitle: Text('${row.train.relation} · ${isPass ? 'lewat' : 'tiba/berangkat ${formatKaiMs(row.arrivMs)}–${formatKaiMs(row.departMs)}'}', style: const TextStyle(fontSize: 10.5, color: kMuted)),
      trailing: Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
        decoration: BoxDecoration(
          color: departed ? const Color(0xFFEDEDEA) : const Color(0xFFFBF3D9),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Text(
          _countdownText(row),
          style: TextStyle(
            fontSize: 9.5,
            fontWeight: FontWeight.w800,
            color: departed ? const Color(0xFF6B7A6D) : const Color(0xFF8A5A00),
          ),
        ),
      ),
    );
  }

  Widget _keretaSection(BuildContext context) {
    final rows = _jemberRows;
    final upcoming = _upcomingRows;
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        CheckboxListTile(
          value: showStasiun,
          onChanged: (checked) => onToggleStasiun(checked ?? false),
          dense: true,
          contentPadding: const EdgeInsets.symmetric(horizontal: 4),
          controlAffinity: ListTileControlAffinity.leading,
          title: const Text('Stasiun Jember (JR)', style: TextStyle(fontSize: 12.5)),
          secondary: const Icon(Icons.train_rounded, color: Color(0xFF6A3FA0)),
          activeColor: kGreen,
        ),
        CheckboxListTile(
          value: showKeretaMarkers,
          onChanged: (checked) => onToggleKeretaMarkers(checked ?? false),
          dense: true,
          contentPadding: const EdgeInsets.symmetric(horizontal: 4),
          controlAffinity: ListTileControlAffinity.leading,
          title: const Text('Estimasi KA Jawa (GAPEKA 2025)', style: TextStyle(fontSize: 12.5)),
          secondary: const Icon(Icons.directions_railway_filled_rounded, color: Color(0xFFB3372A)),
          activeColor: kGreen,
        ),
        if (showKeretaMarkers)
          Padding(
            padding: const EdgeInsets.fromLTRB(4, 0, 4, 4),
            child: SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(
                children: [
                  for (final (value, label) in _classChips)
                    Padding(
                      padding: const EdgeInsets.only(right: 6),
                      child: FilterChip(
                        label: Text(label, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800)),
                        selected: kaClassFilter == value,
                        onSelected: (_) => onKaClassFilter(value),
                        selectedColor: kGreen,
                        checkmarkColor: Colors.white,
                        labelStyle: TextStyle(color: kaClassFilter == value ? Colors.white : kDeep),
                        backgroundColor: kCream,
                        side: const BorderSide(color: Color(0xFFD5DDD2)),
                        visualDensity: VisualDensity.compact,
                      ),
                    ),
                ],
              ),
            ),
          ),
        const Divider(height: 14),
        if (rows.isEmpty)
          _kaMiniHeader('JADWAL KA JR — GAPEKA 2025')
        else ...[
          _kaMiniHeader('KA SINGGAH/LEWAT JR — ${rows.length} HARI INI (mulai sekarang)'),
          for (final r in upcoming) _scheduleRow(context, r),
          if (rows.length > upcoming.length)
            Padding(
              padding: const EdgeInsets.only(left: 44, bottom: 6),
              child: Text('+${rows.length - upcoming.length} lagi hari ini — lihat semua di bawah.', style: const TextStyle(fontSize: 10, color: kMuted)),
            ),
        ],
        const Divider(height: 14),
        SizedBox(
          width: double.infinity,
          child: FilledButton.icon(
            onPressed: onShowKeretaSheet,
            icon: const Icon(Icons.calendar_month_rounded),
            label: const Text('Lihat semua jadwal Stasiun Jember'),
            style: FilledButton.styleFrom(backgroundColor: kDeep, minimumSize: const Size.fromHeight(44)),
          ),
        ),
        const SizedBox(height: 6),
        const Text(
          'Sumber: GAPEKA 2025 (PT KAI) via API publik gapeka2025.com. Posisi KA diperkirakan dari jadwal — bukan real-time. GAPEKA 2026 berlaku 1 Des 2026.',
          textAlign: TextAlign.center,
          style: TextStyle(fontSize: 9, color: kMuted, height: 1.4),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final angkotRoutes = routes.where(_isAngkotRoute).toList();
    final damriRoutes = routes.where(_isDamriRoute).toList();
    final railRoutes = routes.where(_isRailRoute).toList();
    return DraggableScrollableSheet(
      initialChildSize: 0.72,
      minChildSize: 0.42,
      maxChildSize: 0.96,
      expand: false,
      snap: true,
      builder: (context, scrollController) => Container(
        decoration: const BoxDecoration(
          color: kCream,
          borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
          boxShadow: [BoxShadow(color: Color(0x33000000), blurRadius: 24)],
        ),
        child: Column(
          children: [
            const SizedBox(height: 10),
            Container(width: 40, height: 4, decoration: BoxDecoration(color: const Color(0xFFD5DDD2), borderRadius: BorderRadius.circular(2))),
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 8, 6),
              child: Row(
                children: [
                  const Icon(Icons.account_tree_rounded, color: kDeep),
                  const SizedBox(width: 8),
                  const Expanded(child: Text('Moda Transportasi', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 16, color: kDeep))),
                  TextButton(onPressed: onSelectAll, child: const Text('Pilih semua')),
                  TextButton(onPressed: onClearAll, child: const Text('Bersihkan')),
                ],
              ),
            ),
            Divider(height: 1, color: const Color(0xFF223026)),
            Expanded(
              child: ListView(
                controller: scrollController,
                padding: const EdgeInsets.fromLTRB(12, 8, 12, 26),
                children: [
                  _keretaSection(context),
                  const SizedBox(height: 14),
                  for (final category in _kTransportCategories) ...[
                    Row(
                      children: [
                        Text(category.icon, style: const TextStyle(fontSize: 14)),
                        const SizedBox(width: 8),
                        Expanded(child: Text(category.name.toUpperCase(), style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w900, letterSpacing: 0.8, color: kMuted))),
                        GestureDetector(
                          onTap: () => onToggleCategory(category.id),
                          child: Padding(
                            padding: const EdgeInsets.all(4),
                            child: Icon(expandedCats.contains(category.id) ? Icons.expand_less_rounded : Icons.expand_more_rounded, color: kMuted),
                          ),
                        ),
                      ],
                    ),
                    if (expandedCats.contains(category.id)) ...[
                      Text(category.description, style: const TextStyle(fontSize: 10.5, color: kMuted, height: 1.4)),
                      const SizedBox(height: 6),
                      _routeList(railRoutes.isNotEmpty && category.match == _isRailRoute ? railRoutes : category.match == _isDamriRoute ? damriRoutes : angkotRoutes),
                      const SizedBox(height: 10),
                    ],
                  ],
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 0, 16, 14),
              child: Text(
                'Angkot: Wikimedia Commons (ODbL) · Rel: OpenStreetMap (ODbL) · Jadwal KA: GAPEKA 2025 (PT KAI) — bukan real-time.',
                textAlign: TextAlign.center,
                style: const TextStyle(fontSize: 9, color: kMuted, height: 1.4),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _routeList(List<_AngkotRoute> routes) {
    if (routes.isEmpty) {
      return const Text('Belum ada rute.', style: TextStyle(fontSize: 11, color: kMuted));
    }
    return Column(
      children: [
        for (final route in routes)
          CheckboxListTile(
            value: !hiddenRouteCodes.contains(route.code),
            onChanged: (checked) => onToggleRoute(route.code, checked ?? true),
            dense: true,
            contentPadding: const EdgeInsets.symmetric(horizontal: 4),
            controlAffinity: ListTileControlAffinity.leading,
            secondary: Container(
              width: 34,
              height: 34,
              alignment: Alignment.center,
              decoration: BoxDecoration(color: route.color, borderRadius: BorderRadius.circular(8), border: Border.all(color: kInk, width: 1.2)),
              child: Text(route.code.split('-').first, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 12)),
            ),
            title: Text(route.name, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: kInk), maxLines: 1, overflow: TextOverflow.ellipsis),
            activeColor: kGreen,
          ),
      ],
    );
  }
}
