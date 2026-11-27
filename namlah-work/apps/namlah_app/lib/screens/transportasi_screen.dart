import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:namlah_shared/namlah_shared.dart'
    show AngkotRoute, TransportAttribution, TransportRoute, TransportRouteDetail, rupiah;

import '../api_client.dart';
import '../theme.dart';
import 'map_screen.dart';
import '../widgets/empty_state.dart';
import '../widgets/hero_banner.dart';

/// Transportasi — daftar rute dari katalog Odoo (`/api/transport/routes`).
/// Jarak, durasi, dan tarif berasal dari API; tidak dihitung ulang di klien.
/// Sementara API gagal, data terakhir yang berhasil diambil ditampilkan dari
/// cache dengan penanda "data tersimpan — bukan data terbaru".
class TransportasiScreen extends StatefulWidget {
  const TransportasiScreen({super.key});

  @override
  State<TransportasiScreen> createState() => _TransportasiScreenState();
}

class _TransportasiScreenState extends State<TransportasiScreen> {
  final _banner = BannerCollapseController();

  static const _routesCacheKey = 'namlah_transport_routes_cache_v1';
  static const _sourcesCacheKey = 'namlah_transport_sources_cache_v1';

  String _filter = 'all'; // all | kota | akdp
  List<TransportRoute> _routes = const [];
  List<TransportAttribution> _sources = const [];
  bool _loading = true;
  String? _error;
  DateTime? _cachedAt;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }

  List<TransportRoute> get _visible => switch (_filter) {
        'kota' => _routes.where((r) => !r.isAkdp).toList(),
        'akdp' => _routes.where((r) => r.isAkdp).toList(),
        _ => _routes,
      };

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    setState(() {
      _loading = true;
      _error = null;
    });

    List<TransportRoute>? freshRoutes;
    Object? routesError;
    try {
      freshRoutes = await api.fetchTransportRoutes(mode: 'all');
    } catch (e) {
      routesError = e;
    }
    List<TransportAttribution>? freshSources;
    try {
      freshSources = await api.fetchTransportSources();
    } catch (e) {
      debugPrint('TransportasiScreen: atribusi gagal dimuat: $e');
    }
    if (!mounted) return;

    if (freshRoutes != null) {
      // Salin ke variabel final agar promosi null-safe berlaku di dalam closure.
      final routes = freshRoutes;
      final sources = freshSources ?? _sources;
      setState(() {
        _routes = routes;
        _sources = sources;
        _cachedAt = null;
        _error = null;
        _loading = false;
      });
      await _saveCache(routes, sources);
      return;
    }

    final cached = await _readCache();
    if (!mounted) return;
    if (cached != null) {
      setState(() {
        _routes = cached.routes;
        _sources = cached.sources.isNotEmpty ? cached.sources : _sources;
        _cachedAt = cached.savedAt;
        _error = null;
        _loading = false;
      });
    } else {
      setState(() {
        _routes = const [];
        _loading = false;
        _error = 'Data rute tidak bisa dimuat: ${routesError ?? 'tidak ada cache tersimpan'}';
      });
    }
  }

  Future<void> _saveCache(List<TransportRoute> routes, List<TransportAttribution> sources) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final savedAtMs = DateTime.now().millisecondsSinceEpoch;
      await prefs.setString(_routesCacheKey, json.encode({
            'savedAtMs': savedAtMs,
            'routes': routes.map((e) => e.toJson()).toList(),
          }));
      await prefs.setString(_sourcesCacheKey, json.encode({
            'savedAtMs': savedAtMs,
            'sources': sources.map((e) => e.toJson()).toList(),
          }));
    } catch (e) {
      debugPrint('TransportasiScreen: gagal menyimpan cache rute: $e');
    }
  }

  Future<({List<TransportRoute> routes, List<TransportAttribution> sources, DateTime savedAt})?> _readCache() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final rawRoutes = prefs.getString(_routesCacheKey);
      if (rawRoutes == null || rawRoutes.isEmpty) return null;
      final routeMap = json.decode(rawRoutes) as Map<String, dynamic>;
      final savedAtMs = (routeMap['savedAtMs'] as num?)?.toInt() ?? 0;
      if (savedAtMs <= 0) return null;
      final routes = (routeMap['routes'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => TransportRoute.fromJson(Map<String, dynamic>.from(e)))
          .toList();
      final rawSources = prefs.getString(_sourcesCacheKey);
      var sources = <TransportAttribution>[];
      if (rawSources != null && rawSources.isNotEmpty) {
        final sourceMap = json.decode(rawSources) as Map<String, dynamic>;
        sources = (sourceMap['sources'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => TransportAttribution.fromJson(Map<String, dynamic>.from(e)))
            .toList();
      }
      return (
        routes: routes,
        sources: sources,
        savedAt: DateTime.fromMillisecondsSinceEpoch(savedAtMs),
      );
    } catch (e) {
      debugPrint('TransportasiScreen: cache rute tidak bisa dibaca: $e');
      return null;
    }
  }

  Color _color(TransportRoute r) {
    final hex = r.color.replaceFirst('#', '');
    final value = int.tryParse(hex.length == 6 ? 'FF$hex' : hex, radix: 16);
    return value != null ? Color(value) : kGreen;
  }

  String _distance(TransportRoute r) => r.distanceKm == null ? '— km' : '${r.distanceKm!.toStringAsFixed(1)} km';

  String _duration(TransportRoute r) => r.durationMin == null ? '— mnt' : '±${r.durationMin} mnt';

  String _fare(TransportRoute r) => r.fareEstimate == null ? 'tarif —' : rupiah(r.fareEstimate!);

  @override
  Widget build(BuildContext context) {
    final kotaCount = _routes.where((r) => !r.isAkdp).length;
    final akdpCount = _routes.length - kotaCount;
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Transportasi',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(icon: Icons.refresh_rounded, onTap: _load, tooltip: 'Muat ulang'),
            ],
          ),
          Expanded(
            child: Scaffold(
              body: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
                    decoration: const BoxDecoration(color: kDeep, border: Border(bottom: BorderSide(color: kGold, width: 2))),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text('Moda Kota — Jember & Ambulu–Candipuro', style: TextStyle(color: Color(0xFFB9CDC0), fontSize: 11, fontWeight: FontWeight.w700, letterSpacing: 0.8)),
                        const SizedBox(height: 4),
                        Text(
                          '$kotaCount rute angkot kota · $akdpCount rute DAMRI/AKDP terdaftar',
                          style: const TextStyle(color: kCream, fontSize: 15, fontWeight: FontWeight.w900),
                        ),
                        const SizedBox(height: 2),
                        const Text('Tarif referensi — konfirmasi ke operator / Dinas Perhubungan Jember.', style: TextStyle(color: Color(0xFFB9CDC0), fontSize: 10)),
                      ],
                    ),
                  ),
                  if (_cachedAt != null)
                    Padding(
                      padding: const EdgeInsets.fromLTRB(12, 8, 12, 0),
                      child: Text(
                        'data tersimpan — bukan data terbaru · ${_formatSavedAt(_cachedAt!)}',
                        style: const TextStyle(color: Color(0xFF8A5A00), fontSize: 11, fontWeight: FontWeight.w800),
                      ),
                    ),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(12, 10, 12, 0),
                    child: SingleChildScrollView(
                      scrollDirection: Axis.horizontal,
                      child: Row(
                        children: [
                          for (final (value, label) in const [
                            ('all', 'Semua'),
                            ('kota', 'Angkot Kota'),
                            ('akdp', 'DAMRI / AKDP'),
                          ])
                            Padding(
                              padding: const EdgeInsets.only(right: 8),
                              child: ChoiceChip(
                                label: Text(label),
                                selected: _filter == value,
                                onSelected: (_) => setState(() => _filter = value),
                              ),
                            ),
                        ],
                      ),
                    ),
                  ),
                  if (_error != null)
                    Padding(
                      padding: const EdgeInsets.fromLTRB(12, 10, 12, 0),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(_error!, style: const TextStyle(color: Color(0xFFB3372A), fontSize: 12)),
                          TextButton.icon(
                            onPressed: _load,
                            icon: const Icon(Icons.refresh_rounded, size: 16),
                            label: const Text('Coba lagi'),
                          ),
                        ],
                      ),
                    ),
                  Expanded(
                    child: _loading
                        ? const Center(child: CircularProgressIndicator(color: kGreen))
                        : _visible.isEmpty
                            ? EmptyState(icon: '🚌', title: 'Belum ada rute', description: 'Periksa koneksi lalu muat ulang daftar rute.', actionLabel: 'Coba lagi', onAction: _load)
                            : ListView.separated(
                                padding: const EdgeInsets.fromLTRB(12, 10, 12, 30),
                                itemCount: _visible.length,
                                separatorBuilder: (_, __) => const SizedBox(height: 8),
                                itemBuilder: (context, i) {
                                  final route = _visible[i];
                                  return Material(
                                    color: Colors.white,
                                    borderRadius: BorderRadius.circular(14),
                                    child: InkWell(
                                      onTap: () => _showRouteSheet(route),
                                      borderRadius: BorderRadius.circular(14),
                                      child: Padding(
                                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                                        child: Row(
                                          children: [
                                            Container(
                                              width: 46,
                                              height: 46,
                                              alignment: Alignment.center,
                                              decoration: BoxDecoration(color: _color(route), borderRadius: BorderRadius.circular(11), border: Border.all(color: kInk, width: 1.4)),
                                              child: Text(route.code, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 13)),
                                            ),
                                            const SizedBox(width: 12),
                                            Expanded(
                                              child: Column(
                                                crossAxisAlignment: CrossAxisAlignment.start,
                                                children: [
                                                  Text(route.relation, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, color: kInk, height: 1.3)),
                                                  const SizedBox(height: 2),
                                                  Text('${route.isAkdp ? 'DAMRI' : 'Angkot'} · ${_distance(route)} · ${_duration(route)} · ${_fare(route)}', style: const TextStyle(fontSize: 10.5, color: kMuted, fontWeight: FontWeight.w600)),
                                                ],
                                              ),
                                            ),
                                            const Icon(Icons.chevron_right_rounded, color: kMuted),
                                          ],
                                        ),
                                      ),
                                    ),
                                  );
                                },
                              ),
                  ),
                  if (_sources.isNotEmpty)
                    Container(
                      padding: const EdgeInsets.fromLTRB(12, 8, 12, 10),
                      decoration: const BoxDecoration(border: Border(top: BorderSide(color: Color(0xFFE4E8DE)))),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text('Sumber data:', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, color: kMuted, letterSpacing: 0.5)),
                          const SizedBox(height: 2),
                          for (final source in _sources)
                            Padding(
                              padding: const EdgeInsets.only(top: 2),
                              child: Text(source.displayLabel, style: const TextStyle(fontSize: 9.5, color: kMuted)),
                            ),
                        ],
                      ),
                    ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Future<void> _showRouteSheet(TransportRoute route) async {
    final api = context.read<ApiClient>();
    TransportRouteDetail detail;
    try {
      detail = await api.fetchTransportRoute(route.id);
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Detail rute tidak bisa dimuat: $e')));
      return;
    }
    if (!mounted) return;
    final item = detail.route.id == route.id ? detail.route : route;
    final attribution = detail.attribution?.displayLabel ?? '';
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (sheetContext) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 4, 20, 18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  Container(
                    width: 48,
                    height: 48,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(color: _color(item), borderRadius: BorderRadius.circular(11), border: Border.all(color: kInk, width: 1.4)),
                    child: Text(item.code, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 14)),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(item.relation, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 14, color: kInk)),
                        Text(item.isAkdp ? 'DAMRI / AKDP — antar kota' : 'Angkot kota', style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              Row(
                children: [
                  _Stat(label: 'JARAK', value: _distance(item)),
                  const SizedBox(width: 8),
                  _Stat(label: '± WAKTU', value: _duration(item)),
                  const SizedBox(width: 8),
                  _Stat(label: 'TARIF', value: _fare(item)),
                ],
              ),
              const SizedBox(height: 14),
              FilledButton.icon(
                onPressed: () {
                  Navigator.of(sheetContext).pop();
                  // Polyline hanya ada di detail; teruskan sebagai AngkotRoute
                  // lewat arguments route ke MapScreen (tanpa mengubah peta).
                  final angkotRoute = AngkotRoute(
                    code: item.code,
                    relation: item.relation,
                    color: item.color,
                    // Detail API berupa titik datar; bungkus sebagai satu jalur
                    // sesuai bentuk `AngkotRoute.lines` yang dipakai MapScreen.
                    lines: [detail.lines.map((p) => <double>[p[0], p[1]]).toList()],
                  );
                  Navigator.of(context).push(MaterialPageRoute<void>(
                    builder: (_) => const MapScreen(),
                    settings: RouteSettings(name: '/transport/route', arguments: angkotRoute),
                  ));
                },
                style: FilledButton.styleFrom(backgroundColor: kDeep),
                icon: const Icon(Icons.map_rounded, size: 18),
                label: const Text('Lihat rute di Peta Koloni', style: TextStyle(fontWeight: FontWeight.w800)),
              ),
              const SizedBox(height: 6),
              Text(
                attribution.isEmpty ? 'Atribusi sumber data tersedia pada daftar rute.' : 'Sumber data: $attribution',
                textAlign: TextAlign.center,
                style: const TextStyle(fontSize: 9.5, color: kMuted),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

String _twoDigits(int value) => value.toString().padLeft(2, '0');

String _formatSavedAt(DateTime time) {
  return '${time.year.toString().padLeft(4, '0')}-${_twoDigits(time.month)}-${_twoDigits(time.day)} ${_twoDigits(time.hour)}:${_twoDigits(time.minute)}';
}

class _Stat extends StatelessWidget {
  const _Stat({required this.label, required this.value});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 6),
        decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE4E8DE))),
        child: Column(
          children: [
            Text(label, style: const TextStyle(fontSize: 9, fontWeight: FontWeight.w800, color: kMuted, letterSpacing: 0.7)),
            const SizedBox(height: 2),
            Text(value, style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w900, color: kDeep)),
          ],
        ),
      ),
    );
  }
}
