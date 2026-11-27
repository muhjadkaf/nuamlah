import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:namlah_shared/namlah_shared.dart'
    show DriverJob, TripHistory, NamlahMapView, OjekRoute, rupiah;
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../services/trip_share.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';

/// Trip Rute — peta rute jemput → tujuan dengan jarak & estimasi waktu.
/// Rute dihitung ulang (OSRM/OpenStreetMap) setiap dibuka.
class TripRouteScreen extends StatefulWidget {
  const TripRouteScreen({
    super.key,
    required this.title,
    required this.pickupName,
    required this.dropoffName,
    this.pickup,
    this.dropoff,
    this.distanceMeters = 0,
    this.durationSeconds = 0,
    this.fare = 0,
    this.paymentMethod = 'cod',
    this.stageName = '',
    this.taskId,
  });

  factory TripRouteScreen.fromJob(DriverJob job) => TripRouteScreen(
        title: 'Rute Trip #${job.id}',
        pickupName: job.pickup,
        dropoffName: job.dropoff,
        pickup: (job.pickupLat != null && job.pickupLng != null) ? LatLng(job.pickupLat!, job.pickupLng!) : null,
        dropoff: (job.dropoffLat != null && job.dropoffLng != null) ? LatLng(job.dropoffLat!, job.dropoffLng!) : null,
        distanceMeters: job.distanceMeters,
        durationSeconds: job.durationSeconds,
        fare: job.fare,
        paymentMethod: job.paymentMethod,
        stageName: job.stageName,
        taskId: job.id,
      );

  factory TripRouteScreen.fromHistory(TripHistory trip) => TripRouteScreen(
        title: 'Rute Trip #${trip.id}',
        pickupName: trip.pickup,
        dropoffName: trip.dropoff,
        pickup: (trip.pickupLat != null && trip.pickupLng != null) ? LatLng(trip.pickupLat!, trip.pickupLng!) : null,
        dropoff: (trip.dropoffLat != null && trip.dropoffLng != null) ? LatLng(trip.dropoffLat!, trip.dropoffLng!) : null,
        distanceMeters: trip.distanceMeters,
        durationSeconds: trip.durationSeconds,
        fare: trip.fare,
        paymentMethod: trip.paymentMethod,
        stageName: trip.stageName,
        taskId: trip.id,
      );

  final String title;
  final String pickupName;
  final String dropoffName;
  final LatLng? pickup;
  final LatLng? dropoff;
  final int distanceMeters;
  final int durationSeconds;
  final int fare;
  final String paymentMethod;
  final String stageName;
  final int? taskId;

  @override
  State<TripRouteScreen> createState() => _TripRouteScreenState();
}

class _TripRouteScreenState extends State<TripRouteScreen> {
  final _banner = BannerCollapseController();
  final _mapController = MapController();
  OjekRoute? _route;
  bool _loading = true;
  String? _error;

  LatLng? get _pickup => widget.pickup;
  LatLng? get _dest => widget.dropoff;

  @override
  void initState() {
    super.initState();
    _loadRoute();
  }

  @override
  void dispose() {
    _banner.dispose();
    _mapController.dispose();
    super.dispose();
  }

  Future<void> _loadRoute() async {
    final pickup = _pickup;
    final dest = _dest;
    if (pickup == null || dest == null) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = 'Trip ini belum memiliki koordinat jemput/tujuan (dibuat sebelum fitur peta).';
      });
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    final route = await context.read<ApiClient>().computeOjekRoute(pickup, dest);
    if (!mounted) return;
    setState(() {
      _route = route;
      _loading = false;
    });
    try {
      final south = pickup.latitude < dest.latitude ? pickup.latitude : dest.latitude;
      final north = pickup.latitude >= dest.latitude ? pickup.latitude : dest.latitude;
      final west = pickup.longitude < dest.longitude ? pickup.longitude : dest.longitude;
      final east = pickup.longitude >= dest.longitude ? pickup.longitude : dest.longitude;
      _mapController.fitCamera(CameraFit.bounds(bounds: LatLngBounds(LatLng(south, west), LatLng(north, east)), padding: const EdgeInsets.all(56)));
    } catch (_) {/* abaikan bila map belum siap */}
  }

  String _kmText(num meters) => '${(meters / 1000).toStringAsFixed(1).replaceAll('.', ',')} km';

  @override
  Widget build(BuildContext context) {
    final job = widget;
    final pickup = _pickup;
    final dest = _dest;
    final route = _route;

    final markers = <Marker>[
      if (pickup != null)
        Marker(point: pickup, width: 44, height: 44, child: const Icon(Icons.location_on, color: kGreen, size: 40)),
      if (dest != null)
        Marker(point: dest, width: 44, height: 44, child: const Icon(Icons.location_on, color: Color(0xFFB3372A), size: 40)),
    ];
    final polyline = route != null && route.geometry.length > 1
        ? [Polyline(points: route.geometry, color: kGreen, strokeWidth: 5)]
        : const <Polyline>[];

    final distanceText = route != null ? _kmText(route.distanceMeters) : (job.distanceMeters > 0 ? _kmText(job.distanceMeters) : '—');
    final durationText = route != null
        ? '±${(route.durationSeconds / 60).ceil()} menit'
        : (job.durationSeconds > 0 ? '±${(job.durationSeconds / 60).ceil()} menit' : '—');
    final paymentLabel = job.paymentMethod == 'ewallet' ? 'E-Wallet' : 'COD (Tunai)';

    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Perjalanan Ojek',
            onBack: () => Navigator.of(context).maybePop(),
          ),
          Expanded(
            child: Scaffold(
      body: Column(
        children: [
          Expanded(
            child: Stack(
              children: [
                NamlahMapView(
                  mapController: _mapController,
                  initialCenter: pickup ?? const LatLng(-8.172, 113.699),
                  initialZoom: 14,
                  minZoom: 5,
                  children: [
                    if (polyline.isNotEmpty) PolylineLayer(polylines: polyline),
                    if (markers.isNotEmpty) MarkerLayer(markers: markers),
                  ],
                ),
                if (_loading)
                  const Positioned(top: 10, right: 10, child: Material(color: Colors.white, shape: CircleBorder(), child: Padding(padding: EdgeInsets.all(6), child: SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen))))),
                if (_error != null)
                  Positioned(
                    top: 10,
                    left: 10,
                    right: 10,
                    child: Material(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(12),
                      elevation: 3,
                      child: Padding(
                        padding: const EdgeInsets.all(10),
                        child: Text(_error!, style: const TextStyle(fontSize: 11.5, color: kMuted)),
                      ),
                    ),
                  ),
              ],
            ),
          ),
          SafeArea(
            top: false,
            child: Container(
              width: double.infinity,
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 14),
              decoration: const BoxDecoration(color: Colors.white, border: Border(top: BorderSide(color: Color(0xFFE4E8DE)))),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Row(
                    children: [
                      _chip(Icons.route_rounded, distanceText),
                      const SizedBox(width: 8),
                      _chip(Icons.timer_rounded, durationText),
                      const SizedBox(width: 8),
                      _chip(paymentLabel == 'COD (Tunai)' ? Icons.payments_outlined : Icons.account_balance_wallet_outlined, paymentLabel),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Padding(padding: EdgeInsets.only(top: 2), child: Icon(Icons.radio_button_checked_rounded, size: 16, color: kGreen)),
                      const SizedBox(width: 8),
                      Expanded(child: Text(job.pickupName.isEmpty ? 'Titik jemput' : job.pickupName, style: const TextStyle(fontSize: 12, color: kInk))),
                    ],
                  ),
                  Padding(padding: const EdgeInsets.only(left: 7), child: Container(width: 1.5, height: 8, color: const Color(0xFFC9D3C4))),
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Padding(padding: EdgeInsets.only(top: 2), child: Icon(Icons.location_on_rounded, size: 16, color: Color(0xFFB3372A))),
                      const SizedBox(width: 8),
                      Expanded(child: Text(job.dropoffName.isEmpty ? 'Tujuan' : job.dropoffName, style: const TextStyle(fontSize: 12, color: kInk))),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Row(
                    children: [
                      const Icon(Icons.payments_rounded, size: 16, color: kMuted),
                      const SizedBox(width: 6),
                      Text(rupiah(job.fare), style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w900, color: kDeep)),
                      const Spacer(),
                      Text(job.stageName, style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, color: kMuted)),
                    ],
                  ),
                  if (widget.taskId != null)
                    Align(
                      alignment: Alignment.centerRight,
                      child: TextButton.icon(
                        onPressed: () => copyTripLink(context, widget.taskId!),
                        style: TextButton.styleFrom(visualDensity: VisualDensity.compact, padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2)),
                        icon: const Icon(Icons.ios_share_rounded, size: 15, color: kGreen),
                        label: const Text('Bagikan trip', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kGreen)),
                      ),
                    ),
                ],
              ),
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

  Widget _chip(IconData icon, String label) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(999), border: Border.all(color: const Color(0xFFE4E8DE))),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 14, color: kDeep),
            const SizedBox(width: 5),
            Text(label, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kDeep)),
          ],
        ),
      );
}
