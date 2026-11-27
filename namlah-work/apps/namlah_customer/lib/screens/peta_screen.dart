import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/data_image.dart';
import 'katalog_screen.dart';
import 'package:namlah_shared/namlah_shared.dart' show rupiah, AngkotRoute, kAngkotRoutes, angkotRouteEnds, angkotRouteDistanceKm, angkotRouteDurationMin, angkotRouteFare, NamlahMapView;

class PetaScreen extends StatelessWidget {
  const PetaScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return const _PetaBody();
  }
}

class _PetaBody extends StatefulWidget {
  const _PetaBody();

  @override
  State<_PetaBody> createState() => _PetaBodyState();
}

class _PetaBodyState extends State<_PetaBody> {
  bool _showRoutes = false;
  String? _selectedRoute;
  bool _routesFitted = false;
  List<MapPoint> _points = const [];
  bool _pointsLoading = true;
  String? _pointsError;
  LatLng? _userPos;
  bool _locating = false;
  String? _locationNote;
  final MapController _mapController = MapController();

  @override
  void initState() {
    super.initState();
    _loadPoints();
  }

  Future<void> _loadPoints() async {
    final api = context.read<ApiClient>();
    // Deteksi/ pakai kota belanja aktif — peta hanya menampilkan toko di koloni itu.
    var active = api.activeCity;
    active ??= await api.loadSavedCity();
    active ??= await api.detectCity();
    // Peta mengikuti kota GPS/belanja aktif (mis. koloni_kota_jember → termasuk sub-koloni).
    final koloni = active?.code ?? 'mega_lokalkaryabakti';
    try {
      var points = await api.fetchMapPoints(koloni: koloni);
      // Beberapa koloni belum punya titik terdaftar — coba katalog tanpa filter.
      if (points.isEmpty) {
        try {
          points = await api.fetchMapPoints();
        } catch (_) {}
      }
      if (!mounted) return;
      setState(() {
        _points = points;
        _pointsLoading = false;
        _pointsError = null;
      });
      // Geser ke toko pertama bila ada.
      final first = points.where((p) => p.hasLocation).firstOrNull;
      if (first != null) {
        _mapController.move(LatLng(first.latitude!, first.longitude!), 13.5);
      }
    } catch (e) {
      if (!mounted) return;
      final raw = e.toString().replaceFirst('Exception: ', '');
      final needsSession = raw.toLowerCase().contains('sesi') ||
          raw.contains('403') ||
          raw.toLowerCase().contains('unauthorized');
      setState(() {
        _pointsLoading = false;
        _points = const [];
        _pointsError = needsSession
            ? 'Titik toko memerlukan sesi koloni. Masuk memakai PIN untuk melihatnya — peta dan jalur angkot tetap bisa dipakai.'
            : raw;
      });
    }
  }

  /// Tombol "Lokasi Saya": izinkan lokasi sekali, lalu geser kamera ke posisi pengguna.
  Future<void> _locateMe() async {
    if (_locating) return;
    setState(() {
      _locating = true;
      _locationNote = null;
    });
    final pos = await context.read<ApiClient>().getPosition();
    if (!mounted) return;
    if (pos == null) {
      setState(() {
        _locating = false;
        _locationNote = 'Lokasi belum tersedia. Izinkan akses lokasi di browser, lalu ketuk lagi.';
      });
      return;
    }
    final here = LatLng(pos.lat, pos.lng);
    setState(() {
      _userPos = here;
      _locating = false;
    });
    _mapController.move(here, 15);
  }

  Color _pointColor(MapPoint point) {
    return switch (point.koloniCode) {
      'mega_lokalkaryabakti' => kGold,
      'koloni_mitramart' => const Color(0xFF22C55E),
      _ => const Color(0xFF34D399),
    };
  }

  List<LatLng> _routePoints(AngkotRoute route) =>
      [for (final line in route.lines) for (final p in line) LatLng(p[0], p[1])];

  void _fitRoutes() {
    final all = kAngkotRoutes.expand(_routePoints).toList(growable: false);
    if (all.isEmpty) return;
    _mapController.fitCamera(CameraFit.bounds(bounds: LatLngBounds.fromPoints(all), padding: const EdgeInsets.all(28)));
  }

  void _focusRoute(AngkotRoute route) {
    final points = _routePoints(route);
    if (points.isEmpty) return;
    _mapController.fitCamera(CameraFit.bounds(bounds: LatLngBounds.fromPoints(points), padding: const EdgeInsets.all(44)));
  }

  void _onToggleRoutes(bool show) {
    setState(() => _showRoutes = show);
    if (show && !_routesFitted) {
      _routesFitted = true;
      // Delay sedikit agar layer jalur sudah terpasang sebelum kamera bergerak.
      Future<void>.delayed(const Duration(milliseconds: 120), _fitRoutes);
    }
  }

  List<Marker> _selectedRouteMarkers() {
    final matches = kAngkotRoutes.where((r) => r.code == _selectedRoute);
    if (matches.isEmpty) return const [];
    final (start, end) = angkotRouteEnds(matches.first);
    Widget tag(IconData icon, Color color) => Container(
          decoration: BoxDecoration(color: color, shape: BoxShape.circle, border: Border.all(color: Colors.white, width: 2), boxShadow: const [BoxShadow(color: Colors.black54, blurRadius: 6, offset: Offset(0, 2))]),
          alignment: Alignment.center,
          child: Icon(icon, color: Colors.white, size: 15),
        );
    return [
      Marker(point: LatLng(start[0], start[1]), width: 30, height: 30, alignment: Alignment.center, child: tag(Icons.play_arrow_rounded, const Color(0xFF16A34A))),
      Marker(point: LatLng(end[0], end[1]), width: 30, height: 30, alignment: Alignment.center, child: tag(Icons.flag_rounded, const Color(0xFFDC2626))),
    ];
  }

  void _openStore(MapPoint point) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: kSurface,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
      builder: (sheetContext) => DraggableScrollableSheet(
        expand: false,
        initialChildSize: 0.72,
        minChildSize: 0.4,
        maxChildSize: 0.92,
        builder: (_, controller) => ListView(
          controller: controller,
          padding: const EdgeInsets.fromLTRB(16, 10, 16, 24),
          children: [
            Center(
              child: Container(width: 44, height: 5, decoration: BoxDecoration(color: kSurface3, borderRadius: BorderRadius.circular(999))),
            ),
            const SizedBox(height: 12),
            if (point.image != null)
              ClipRRect(
                borderRadius: BorderRadius.circular(16),
                child: SizedBox(height: 160, child: DataImage(image: point.image, expand: true, radius: 16)),
              ),
            const SizedBox(height: 12),
            Text(point.name, style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 20, color: kInk)),
            const SizedBox(height: 4),
            if (point.street.isNotEmpty) Text(point.street, style: const TextStyle(color: kMuted, fontSize: 12)),
            const SizedBox(height: 8),
            _InfoRow(icon: Icons.phone_outlined, text: point.phone.isNotEmpty ? point.phone : 'Nomor telepon belum dicantumkan'),
            _InfoRow(icon: Icons.schedule_outlined, text: point.openHours.isNotEmpty ? point.openHours : 'Jam buka belum dicantumkan'),
            if (point.storeDescription.isNotEmpty) ...[
              const SizedBox(height: 8),
              Text(point.storeDescription, style: const TextStyle(color: kMuted, fontSize: 12.5, height: 1.4)),
            ],
            const SizedBox(height: 14),
            Text('PRODUK (${point.products.length})', style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
            const SizedBox(height: 8),
            if (point.products.isEmpty)
              const Text('Belum ada produk di titik ini.', style: TextStyle(color: kMuted, fontSize: 12))
            else
              ...point.products.take(kDesc).expand((p) => [
                    ListTile(
                      contentPadding: EdgeInsets.zero,
                      leading: DataImage(image: p.image, size: 44, radius: 10),
                      title: Text(p.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12.5, color: kInk)),
                      subtitle: Text(p.price > 0 ? '${rupiah(p.price)} · ${p.uom}' : 'Harga belum dicantumkan', style: const TextStyle(fontSize: 11, color: kMuted)),
                      trailing: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(color: p.sellOnLokalmart ? const Color(0xFF34D399) : kSurface2, borderRadius: BorderRadius.circular(8)),
                        child: Text(p.sellOnLokalmart ? 'DIJUAL' : 'PETA', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w800, color: p.sellOnLokalmart ? kBg : kMuted)),
                      ),
                      onTap: () {
                        Navigator.of(context).pop();
                        if (p.sellOnLokalmart) {
                          Navigator.of(context).push(MaterialPageRoute(builder: (_) => const KatalogScreen()));
                        } else {
                          ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Produk ini hanya tersedia di toko — kunjungi langsung.')));
                        }
                      },
                    ),
                    const Divider(height: 1),
                  ]),
          ],
        ),
      ),
    );
  }

  static const kDesc = 30;

  @override
  Widget build(BuildContext context) {
    final located = _points.where((p) => p.hasLocation).toList();
    return ListView(
      padding: const EdgeInsets.fromLTRB(14, 14, 14, 24),
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Radar Koloni & Armada', style: TextStyle(fontFamily: kFontDisplay, fontSize: 17, fontWeight: FontWeight.w800, letterSpacing: -0.3, color: kInk)),
                  SizedBox(height: 3),
                  Text('Telemetri kurir Namlah secara langsung', style: TextStyle(fontSize: 11.5, color: kMuted)),
                ],
              ),
            ),
            Material(
              color: kCard,
              borderRadius: BorderRadius.circular(999),
              child: InkWell(
                onTap: () => _onToggleRoutes(!_showRoutes),
                borderRadius: BorderRadius.circular(999),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                  decoration: BoxDecoration(borderRadius: BorderRadius.circular(999), border: Border.all(color: kLine)),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Container(width: 7, height: 7, decoration: BoxDecoration(shape: BoxShape.circle, color: _showRoutes ? kEmerald : kFaint)),
                      const SizedBox(width: 6),
                      Text(
                        'Jalur Feromon: ${_showRoutes ? 'ON' : 'OFF'}',
                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: _showRoutes ? kGold : kMuted),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 14),
        // Map panel
        Container(
          height: 320,
          decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(22)),
          clipBehavior: Clip.antiAlias,
          child: Stack(
            children: [
              Positioned.fill(
                child: NamlahMapView(
                  mapController: _mapController,
                  initialCenter: kJemberCenter,
                  initialZoom: 11.5,
                  minZoom: 10,
                  maxZoom: 16,
                  userAgentPackageName: 'app.lokalmart.namlah_customer',
                  children: [
                    CircleLayer(
                      circles: [
                        CircleMarker(
                          point: _userPos ?? kJemberCenter,
                          color: kEmerald.withValues(alpha: 0.16),
                          radius: 1800,
                          useRadiusInMeter: true,
                        ),
                      ],
                    ),
                    if (_showRoutes)
                      for (final route in [...kAngkotRoutes.where((r) => r.code != _selectedRoute), ...kAngkotRoutes.where((r) => r.code == _selectedRoute)])
                        PolylineLayer(
                          polylines: [
                            if (_selectedRoute == route.code)
                              for (final line in route.lines)
                                Polyline(points: line.map((p) => LatLng(p[0], p[1])).toList(), strokeWidth: 12, color: Colors.white.withValues(alpha: 0.55)),
                            for (final line in route.lines)
                              Polyline(
                                points: line.map((p) => LatLng(p[0], p[1])).toList(),
                                strokeWidth: _selectedRoute == route.code ? 6.5 : 3,
                                color: _parseColor(route.color).withValues(alpha: _selectedRoute == null || _selectedRoute == route.code ? 0.95 : 0.22),
                              ),
                          ],
                        ),
                    if (_showRoutes && _selectedRoute != null) MarkerLayer(markers: _selectedRouteMarkers()),
                    MarkerLayer(
                      markers: [
                        if (_userPos != null)
                          Marker(
                            point: _userPos!,
                            width: 26,
                            height: 26,
                            alignment: Alignment.center,
                            child: const _RadarUserMarker(),
                          ),
                        const Marker(point: kJemberCenter, width: 46, height: 46, alignment: Alignment.topCenter, child: Icon(Icons.location_on_rounded, color: Colors.white, size: 34)),
                        for (final point in located)
                          Marker(
                            point: LatLng(point.latitude!, point.longitude!),
                            width: 44,
                            height: 44,
                            alignment: Alignment.topCenter,
                            child: GestureDetector(
                              onTap: () => _openStore(point),
                              child: Icon(Icons.storefront_rounded, color: _pointColor(point), size: 32),
                            ),
                          ),
                      ],
                    ),
                  ],
                ),
              ),
              // Attribution
              Positioned(
                left: 8,
                bottom: 8,
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(color: Colors.black87, borderRadius: BorderRadius.circular(8)),
                  child: const Text('© OpenStreetMap contributors', style: TextStyle(fontSize: 8, color: Colors.white54)),
                ),
              ),
              // Badge toko
              Positioned(
                right: 10,
                top: 10,
                child: DecoratedBox(
                  decoration: BoxDecoration(color: Colors.black87, borderRadius: BorderRadius.circular(999)),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                    child: Text(
                      _pointsLoading ? 'memuat…' : '${located.length} toko${_pointsError != null ? ' · offline' : ''}',
                      style: const TextStyle(fontSize: 10, color: Colors.white70, fontWeight: FontWeight.w700),
                    ),
                  ),
                ),
              ),
              // Kontrol lokasi pengguna.
              Positioned(
                right: 10,
                bottom: 10,
                child: Material(
                  color: Colors.black87,
                  borderRadius: BorderRadius.circular(14),
                  child: IconButton(
                    tooltip: 'Lokasi Saya',
                    onPressed: _locating ? null : _locateMe,
                    icon: _locating
                        ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2.2, color: kGold))
                        : const Icon(Icons.my_location_rounded, color: kGold, size: 20),
                  ),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        if (_locationNote != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
              decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(12), border: Border.all(color: kGold.withValues(alpha: 0.35))),
              child: Row(
                children: [
                  const Icon(Icons.info_outline_rounded, size: 16, color: kGold),
                  const SizedBox(width: 8),
                  Expanded(child: Text(_locationNote!, style: const TextStyle(color: kMuted, fontSize: 11, height: 1.3))),
                ],
              ),
            ),
          ),
        _TelemetryCard(
          label: context.watch<ApiClient>().shoppingLabel,
          stores: located.length,
          routes: kAngkotRoutes.length,
        ),
        const SizedBox(height: 12),
        SwitchListTile(
          value: _showRoutes,
          onChanged: _onToggleRoutes,
          activeThumbColor: kGold,
          title: const Text('Tampilkan jalur angkot'),
          subtitle: const Text('12 jalur resmi Jember — ketuk kartu di bawah untuk jarak, waktu & tarif', style: TextStyle(fontSize: 11, color: kMuted)),
        ),
        const SizedBox(height: 6),
        if (!_showRoutes) ...[
          const Text('TOKO DI SEKITAR', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
          const SizedBox(height: 8),
          if (_pointsLoading)
            const Center(child: Padding(padding: EdgeInsets.symmetric(vertical: 24), child: CircularProgressIndicator(color: Colors.white)))
          else if (_pointsError != null)
            Center(
              child: Column(mainAxisSize: MainAxisSize.min, children: [
                const Icon(Icons.cloud_off_rounded, size: 36, color: kFaint),
                const SizedBox(height: 8),
                Text(_pointsError!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted)),
                const SizedBox(height: 10),
                TextButton(onPressed: _loadPoints, child: const Text('Muat ulang', style: TextStyle(color: kAccent, fontWeight: FontWeight.w700))),
              ]),
            )
          else if (located.isEmpty)
            const Center(child: Padding(padding: EdgeInsets.symmetric(vertical: 24), child: Text('Belum ada toko terdaftar di peta.', style: TextStyle(color: kMuted))))
          else
            ...located.map((point) => Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Card(
                    child: ListTile(
                      onTap: () => _openStore(point),
                      leading: DataImage(image: point.image, size: 44, radius: 12),
                      title: Text(point.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, color: kInk)),
                      subtitle: Text(
                        point.openHours.isNotEmpty ? point.openHours : (point.phone.isNotEmpty ? point.phone : '${point.products.length} produk'),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 10.5, color: kMuted),
                      ),
                      trailing: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                            decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(8)),
                            child: Text('${point.products.length} produk', style: const TextStyle(fontSize: 9, fontWeight: FontWeight.w700, color: kMuted)),
                          ),
                          const SizedBox(width: 6),
                          Icon(Icons.chevron_right_rounded, color: _pointColor(point)),
                        ],
                      ),
                    ),
                  ),
                )),
        ] else ...[
          Row(
            children: [
              const Text('JALUR ANGKOT · 12 JALUR', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
              const Spacer(),
              if (_selectedRoute != null)
                TextButton(onPressed: () => setState(() => _selectedRoute = null), child: const Text('Hapus pilihan', style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, color: kGold))),
            ],
          ),
          const SizedBox(height: 2),
          const Text('Ketuk kartu untuk menyorot jalur di peta & lihat rincian.', style: TextStyle(fontSize: 10, color: kMuted)),
          const SizedBox(height: 8),
          ...kAngkotRoutes.map((r) => Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: _AngkotRouteCard(
                  route: r,
                  selected: _selectedRoute == r.code,
                  onToggle: () => setState(() => _selectedRoute = _selectedRoute == r.code ? null : r.code),
                  onFocus: () => _focusRoute(r),
                ),
              )),
          const SizedBox(height: 2),
          const Text('Jarak dihitung dari poligon resmi; waktu = estimasi ±20 km/jam dalam kota & ±40 km/jam DAMRI (termasuk berhenti). Tarif: angkot kota Rp 4.000 · DAMRI (AKDP) Rp 15.000 — referensi, dapat berubah. Sumber poligon: Wikimedia Commons (ODbL-1.0).', style: TextStyle(fontSize: 9, color: kFaint, height: 1.35)),
        ],
      ],
    );
  }
}

class _InfoRow extends StatelessWidget {
  final IconData icon;
  final String text;

  const _InfoRow({required this.icon, required this.text});

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 6),
        child: Row(children: [Icon(icon, size: 16, color: kMuted), const SizedBox(width: 8), Expanded(child: Text(text, style: const TextStyle(fontSize: 12, color: kInk, fontWeight: FontWeight.w600)))]),
      );
}

const kJemberCenter = LatLng(-8.172, 113.699);

Color _parseColor(String hex) {
  var clean = hex.replaceAll('#', '');
  if (clean.length == 6) clean = 'FF$clean';
  return Color(int.parse('FF$clean', radix: 16));
}

class _AngkotRouteCard extends StatelessWidget {
  final AngkotRoute route;
  final bool selected;
  final VoidCallback onToggle;
  final VoidCallback onFocus;

  const _AngkotRouteCard({required this.route, required this.selected, required this.onToggle, required this.onFocus});

  Widget _badge(AngkotRoute route) {
    final isDamri = route.code.toUpperCase().startsWith('DAMRI');
    final color = _parseColor(route.color);
    return Container(
      constraints: const BoxConstraints(minWidth: 46, maxWidth: 64),
      height: 46,
      padding: const EdgeInsets.symmetric(horizontal: 6),
      decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(12), boxShadow: selected ? [BoxShadow(color: color.withValues(alpha: 0.45), blurRadius: 10, offset: const Offset(0, 3))] : null),
      alignment: Alignment.center,
      child: isDamri
          ? Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Text('DAMRI', style: TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 11, letterSpacing: 0.4, height: 1.1)),
                Text(route.code.replaceFirst(RegExp('^DAMRI-?', caseSensitive: false), ''), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: Colors.white70, fontWeight: FontWeight.w800, fontSize: 7.5, letterSpacing: 0.2)),
              ],
            )
          : Text(route.code, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 17)),
    );
  }

  @override
  Widget build(BuildContext context) {
    final km = angkotRouteDistanceKm(route);
    final min = angkotRouteDurationMin(km, isAkdp: route.code.toUpperCase().startsWith('DAMRI'));
    final fare = angkotRouteFare(route);
    return Card(
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16), side: selected ? BorderSide(color: _parseColor(route.color), width: 1.6) : BorderSide.none),
      child: InkWell(
        onTap: onToggle,
        child: Padding(
          padding: const EdgeInsets.all(10),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  _badge(route),
                  const SizedBox(width: 11),
                  Expanded(
                    child: Text(route.relation, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, color: kInk, height: 1.25)),
                  ),
                  const SizedBox(width: 6),
                  Icon(selected ? Icons.keyboard_arrow_up_rounded : Icons.keyboard_arrow_down_rounded, color: kMuted, size: 20),
                ],
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [
                  _StatChip(icon: Icons.route_rounded, text: '≈ ${km.toStringAsFixed(1)} km'),
                  _StatChip(icon: Icons.schedule_rounded, text: '± $min mnt'),
                  _StatChip(icon: Icons.payments_rounded, text: rupiah(fare)),
                ],
              ),
              if (selected) ...[
                const Divider(height: 20),
                Row(
                  children: [
                    TextButton.icon(
                      onPressed: onFocus,
                      icon: const Icon(Icons.center_focus_strong_rounded, size: 16),
                      label: const Text('Fokus di peta', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 11.5)),
                    ),
                    const Spacer(),
                    const Text('sekali jalan', style: TextStyle(fontSize: 9, color: kFaint, fontWeight: FontWeight.w700)),
                  ],
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _StatChip extends StatelessWidget {
  final IconData icon;
  final String text;

  const _StatChip({required this.icon, required this.text});

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
        decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(999)),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 12, color: kGold),
            const SizedBox(width: 4),
            Text(text, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: kInk)),
          ],
        ),
      );
}

class _RadarUserMarker extends StatefulWidget {
  const _RadarUserMarker();

  @override
  State<_RadarUserMarker> createState() => _RadarUserMarkerState();
}

class _RadarUserMarkerState extends State<_RadarUserMarker> with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(vsync: this, duration: const Duration(milliseconds: 2200))..repeat();

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      alignment: Alignment.center,
      children: [
        AnimatedBuilder(
          animation: _c,
          builder: (context, _) => Container(
            width: 26 + 26 * _c.value,
            height: 26 + 26 * _c.value,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              border: Border.all(color: kEmerald.withValues(alpha: (1 - _c.value) * 0.7), width: 1.5),
            ),
          ),
        ),
        Container(
          decoration: BoxDecoration(
            color: kEmerald,
            shape: BoxShape.circle,
            border: Border.all(color: Colors.white, width: 3),
            boxShadow: const [BoxShadow(color: Colors.black54, blurRadius: 8, offset: Offset(0, 2))],
          ),
          alignment: Alignment.center,
          child: const Icon(Icons.my_location_rounded, size: 12, color: Colors.white),
        ),
      ],
    );
  }
}

class _TelemetryCard extends StatelessWidget {
  final String label;
  final int stores;
  final int routes;

  const _TelemetryCard({required this.label, required this.stores, required this.routes});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(color: kCard, borderRadius: BorderRadius.circular(20), border: Border.all(color: kLine)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                decoration: BoxDecoration(color: kEmerald.withValues(alpha: 0.15), borderRadius: BorderRadius.circular(999)),
                child: const Text('HUB UTAMA AKTIF', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 0.6, color: kEmerald)),
              ),
              const Spacer(),
              Text('$stores toko · $routes rute', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kGold)),
            ],
          ),
          const SizedBox(height: 10),
          Text(label, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontFamily: kFontDisplay, fontSize: 14, fontWeight: FontWeight.w800, color: kInk)),
          const SizedBox(height: 4),
          const Text(
            'Titik konsolidasi hasil tani dan distribusi cepat radius 5 km tanpa biaya perantara.',
            style: TextStyle(fontSize: 11.5, color: kMuted, height: 1.4),
          ),
        ],
      ),
    );
  }
}
