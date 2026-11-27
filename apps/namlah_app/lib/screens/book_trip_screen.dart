import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';
import 'package:namlah_shared/namlah_shared.dart'
    show NamlahMapView, OnlineDriver, OjekPlace, OjekRoute, rupiah;
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';

/// Pesan Ojek — pilih titik jemput & tujuan di peta, lihat rute, jarak,
/// estimasi waktu tempuh, lalu ongkos rekomendasi (bisa diubah ojek sendiri).
///
/// Routing: OSRM public (OpenStreetMap) — data sama seperti OpenRouteService
/// tetapi tanpa API key. Nominatim (OSM) dipakai untuk pencarian alamat.
class BookTripScreen extends StatefulWidget {
  const BookTripScreen({super.key, this.driver});

  /// Driver online yang dipilih di tab "Cari Ojek" (opsional).
  final OnlineDriver? driver;

  @override
  State<BookTripScreen> createState() => _BookTripScreenState();
}

class _BookTripScreenState extends State<BookTripScreen> {
  final _banner = BannerCollapseController();
  final _mapController = MapController();
  final _pickupCtrl = TextEditingController();
  final _destCtrl = TextEditingController();
  final _fareCtrl = TextEditingController(text: '10000');
  final _noteCtrl = TextEditingController();

  OjekPlace? _pickup;
  OjekPlace? _dest;
  OjekRoute? _route;
  bool _loadingRoute = false;
  bool _submitting = false;
  bool _fareDirty = false;

  List<OjekPlace> _pickupResults = const [];
  List<OjekPlace> _destResults = const [];
  bool _searchingPickup = false;
  bool _searchingDest = false;
  Timer? _pickupDebounce;
  Timer? _destDebounce;

  /// Tap di peta mengisi field yang sedang aktif.
  bool _settingPickupOnMap = true;
  String _payment = 'cod';

  static const _kStartCenter = LatLng(-8.172, 113.699); // Jember / Kaliwates

  @override
  void dispose() {
    _banner.dispose();
    _mapController.dispose();
    _pickupCtrl.dispose();
    _destCtrl.dispose();
    _fareCtrl.dispose();
    _noteCtrl.dispose();
    _pickupDebounce?.cancel();
    _destDebounce?.cancel();
    super.dispose();
  }

  // ---------------------------------------------------------- pencarian alamat

  void _onQueryChanged({required bool pickup, required String query}) {
    final debounce = pickup ? _pickupDebounce : _destDebounce;
    debounce?.cancel();
    final timer = Timer(const Duration(milliseconds: 450), () => _runSearch(pickup: pickup, query: query));
    if (pickup) {
      _pickupDebounce = timer;
    } else {
      _destDebounce = timer;
    }
  }

  Future<void> _runSearch({required bool pickup, required String query}) async {
    final q = query.trim();
    if (q.length < 3) {
      if (!mounted) return;
      setState(() {
        if (pickup) {
          _pickupResults = const [];
          _searchingPickup = false;
        } else {
          _destResults = const [];
          _searchingDest = false;
        }
      });
      return;
    }
    setState(() {
      if (pickup) {
        _searchingPickup = true;
      } else {
        _searchingDest = true;
      }
    });
    final results = await context.read<ApiClient>().searchOjekPlace(q);
    if (!mounted) return;
    setState(() {
      if (pickup) {
        _pickupResults = results;
        _searchingPickup = false;
      } else {
        _destResults = results;
        _searchingDest = false;
      }
    });
  }

  void _selectPlace({required bool pickup, required OjekPlace place}) {
    setState(() {
      if (pickup) {
        _pickup = place;
        _pickupCtrl.text = place.displayName;
        _pickupResults = const [];
      } else {
        _dest = place;
        _destCtrl.text = place.displayName;
        _destResults = const [];
      }
    });
    _recalcRoute();
  }

  Future<void> _setPointFromMap(LatLng point) async {
    final place = OjekPlace(displayName: 'Titik di peta (${point.latitude.toStringAsFixed(5)}, ${point.longitude.toStringAsFixed(5)})', lat: point.latitude, lng: point.longitude);
    setState(() {
      if (_settingPickupOnMap) {
        _pickup = place;
        _pickupCtrl.text = place.displayName;
        _pickupResults = const [];
        _settingPickupOnMap = false;
      } else {
        _dest = place;
        _destCtrl.text = place.displayName;
        _destResults = const [];
        _settingPickupOnMap = true;
      }
    });
    await _recalcRoute();
  }

  Future<void> _useCurrentLocation() async {
    final position = await _readPosition();
    if (!mounted) return;
    if (position == null) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Izin/lokasi GPS tidak tersedia. Aktifkan lokasi di browser.')));
      return;
    }
    final place = OjekPlace(displayName: 'Lokasi saya (GPS)', lat: position.latitude, lng: position.longitude);
    setState(() {
      _pickup = place;
      _pickupCtrl.text = place.displayName;
      _pickupResults = const [];
    });
    await _recalcRoute();
  }

  Future<Position?> _readPosition() async {
    try {
      final serviceEnabled = await Geolocator.isLocationServiceEnabled();
      if (!serviceEnabled) return null;
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) permission = await Geolocator.requestPermission();
      if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) return null;
      return await Geolocator.getCurrentPosition();
    } catch (_) {
      return null;
    }
  }

  // ---------------------------------------------------------- rute & tarif

  Future<void> _recalcRoute() async {
    final origin = _pickup?.latLng;
    final destination = _dest?.latLng;
    if (origin == null || destination == null) return;
    setState(() => _loadingRoute = true);
    final route = await context.read<ApiClient>().computeOjekRoute(origin, destination);
    if (!mounted) return;
    setState(() {
      _route = route;
      _loadingRoute = false;
      if (!_fareDirty) {
        _fareCtrl.text = '${route.recommendedFare()}';
      }
    });
    try {
      final south = origin.latitude < destination.latitude ? origin.latitude : destination.latitude;
      final north = origin.latitude >= destination.latitude ? origin.latitude : destination.latitude;
      final west = origin.longitude < destination.longitude ? origin.longitude : destination.longitude;
      final east = origin.longitude >= destination.longitude ? origin.longitude : destination.longitude;
      _mapController.fitCamera(CameraFit.bounds(bounds: LatLngBounds(LatLng(south, west), LatLng(north, east)), padding: const EdgeInsets.fromLTRB(48, 48, 48, 48)));
    } catch (_) {/* peta belum siap */}
  }

  double? _parseFare() {
    final raw = _fareCtrl.text.trim().replaceAll('.', '').replaceAll(',', '.');
    final value = double.tryParse(raw);
    if (value == null || value < 0) return null;
    return value;
  }

  String _kmText(num meters) => '${(meters / 1000).toStringAsFixed(1).replaceAll('.', ',')} km';

  Future<void> _submit() async {
    if (_pickup == null || _dest == null) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Pilih titik jemput & tujuan dulu.')));
      return;
    }
    final fare = _parseFare();
    if (fare == null) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Ongkos tidak valid.')));
      return;
    }
    setState(() => _submitting = true);
    final result = await context.read<ApiClient>().bookTrip(
          pickup: _pickup!.displayName,
          dropoff: _dest!.displayName,
          fare: fare,
          notes: _noteCtrl.text.trim(),
          driverPartnerId: widget.driver?.partnerId ?? 0,
          originLat: _pickup!.lat,
          originLng: _pickup!.lng,
          destLat: _dest!.lat,
          destLng: _dest!.lng,
          distanceMeters: _route?.distanceMeters ?? 0,
          durationSeconds: _route?.durationSeconds ?? 0,
          paymentMethod: _payment,
          routePoints: _route?.geometry
                  .map((p) => <double>[p.latitude, p.longitude])
                  .toList() ??
              const [],
        );
    if (!mounted) return;
    setState(() => _submitting = false);
    if (result.ok) {
      Navigator.of(context).pop(result);
      return;
    }
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(result.error ?? 'Gagal memesan trip.')));
  }

  // ------------------------------------------------------------------ build

  @override
  Widget build(BuildContext context) {
    final markers = <Marker>[
      if (_pickup != null)
        Marker(
          point: _pickup!.latLng,
          width: 44,
          height: 44,
          child: const Column(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.location_on, color: kGreen, size: 40)]),
        ),
      if (_dest != null)
        Marker(
          point: _dest!.latLng,
          width: 44,
          height: 44,
          child: const Icon(Icons.location_on, color: Color(0xFFB3372A), size: 40),
        ),
    ];
    final polyline = _route != null && _route!.geometry.length > 1
        ? [Polyline(points: _route!.geometry, color: kGreen, strokeWidth: 5)]
        : const <Polyline>[];

    final route = _route;

    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: widget.driver?.name == null ? 'Pesan Ojek' : 'Ojek · ${widget.driver!.name}',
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
                  initialCenter: _kStartCenter,
                  initialZoom: 13,
                  minZoom: 5,
                  onTap: (_, latLng) => _setPointFromMap(latLng),
                  children: [
                    if (polyline.isNotEmpty) PolylineLayer(polylines: polyline),
                    if (markers.isNotEmpty) MarkerLayer(markers: markers),
                  ],
                ),
                Positioned(
                  top: 10,
                  left: 10,
                  child: Material(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(12),
                    elevation: 3,
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      child: Text('Tap peta untuk ${_settingPickupOnMap ? "jemput" : "tujuan"}', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kInk)),
                    ),
                  ),
                ),
                if (_loadingRoute)
                  const Positioned(top: 10, right: 10, child: Material(color: Colors.white, shape: CircleBorder(), child: Padding(padding: EdgeInsets.all(6), child: SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen))))),
              ],
            ),
          ),
          ConstrainedBox(
            constraints: BoxConstraints(maxHeight: MediaQuery.of(context).size.height * 0.58),
            child: SingleChildScrollView(
              padding: const EdgeInsets.fromLTRB(14, 10, 14, 14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                mainAxisSize: MainAxisSize.min,
                children: [
                  _searchField(
                    label: 'Titik jemput *',
                    hint: 'Ketik alamat atau nama tempat…',
                    controller: _pickupCtrl,
                    active: _settingPickupOnMap,
                    searching: _searchingPickup,
                    results: _pickupResults,
                    leading: const Icon(Icons.radio_button_checked_rounded, color: kGreen, size: 20),
                    trailing: IconButton(
                      tooltip: 'Pakai lokasi saya',
                      onPressed: _useCurrentLocation,
                      icon: const Icon(Icons.my_location_rounded, color: kGreen),
                    ),
                    onFocus: () => setState(() => _settingPickupOnMap = true),
                    onChanged: (v) => _onQueryChanged(pickup: true, query: v),
                    onSelected: (p) => _selectPlace(pickup: true, place: p),
                  ),
                  const SizedBox(height: 8),
                  _searchField(
                    label: 'Tujuan *',
                    hint: 'Ketik alamat atau nama tempat…',
                    controller: _destCtrl,
                    active: !_settingPickupOnMap,
                    searching: _searchingDest,
                    results: _destResults,
                    leading: const Icon(Icons.location_on_rounded, color: Color(0xFFB3372A), size: 20),
                    onFocus: () => setState(() => _settingPickupOnMap = false),
                    onChanged: (v) => _onQueryChanged(pickup: false, query: v),
                    onSelected: (p) => _selectPlace(pickup: false, place: p),
                  ),
                  const SizedBox(height: 10),
                  Container(
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(14), border: Border.all(color: const Color(0xFFE4E8DE))),
                    child: Row(
                      children: [
                        const Icon(Icons.route_rounded, size: 18, color: kMuted),
                        const SizedBox(width: 6),
                        Expanded(
                          child: Text(
                            route == null
                                ? 'Isi jemput & tujuan untuk melihat jarak + estimasi.'
                                : '≈ ${_kmText(route.distanceMeters)}  ·  ±${(route.durationSeconds / 60).ceil()} menit perjalanan',
                            style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w800, color: kInk),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: _fareCtrl,
                    keyboardType: TextInputType.number,
                    onChanged: (_) => setState(() => _fareDirty = true),
                    decoration: InputDecoration(
                      labelText: 'Ongkos (Rp)',
                      prefixText: 'Rp ',
                      helperText: route == null
                          ? 'Rekomendasi muncul setelah rute terhitung.'
                          : 'Rekomendasi Namlah ${rupiah(route.recommendedFare())} — bisa diubah (mis. oleh ojek).',
                    ),
                  ),
                  const SizedBox(height: 10),
                  SegmentedButton<String>(
                    segments: const [
                      ButtonSegment(value: 'cod', label: Text('COD (Tunai)'), icon: Icon(Icons.payments_outlined, size: 16)),
                      ButtonSegment(value: 'ewallet', label: Text('E-Wallet'), icon: Icon(Icons.account_balance_wallet_outlined, size: 16)),
                    ],
                    selected: {_payment},
                    showSelectedIcon: false,
                    onSelectionChanged: (set) => setState(() => _payment = set.first),
                  ),
                  if (_payment == 'ewallet')
                    const Padding(
                      padding: EdgeInsets.only(top: 4),
                      child: Text('E-Wallet dipotong saldo saat driver menyelesaikan trip. Pembayaran digital (Xendit/QRIS) menyusul.', style: TextStyle(fontSize: 9.5, color: kMuted)),
                    ),
                  const SizedBox(height: 8),
                  TextField(controller: _noteCtrl, decoration: const InputDecoration(labelText: 'Catatan (opsional)', hintText: 'mis. jemput di depan warung, bawa motor matic'), maxLines: 2, maxLength: 200),
                  const SizedBox(height: 4),
                  FilledButton.icon(
                    onPressed: (_pickup == null || _dest == null || _submitting) ? null : _submit,
                    style: FilledButton.styleFrom(backgroundColor: kGreen, minimumSize: const Size.fromHeight(50)),
                    icon: _submitting ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Icon(Icons.two_wheeler_rounded),
                    label: Text(_submitting ? 'Mengirim…' : 'Pesan Sekarang', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 14)),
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

  Widget _searchField({
    required String label,
    required String hint,
    required TextEditingController controller,
    required bool active,
    required bool searching,
    required List<OjekPlace> results,
    required Icon leading,
    Widget? trailing,
    required VoidCallback onFocus,
    required ValueChanged<String> onChanged,
    required ValueChanged<OjekPlace> onSelected,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        TextField(
          controller: controller,
          onTap: onFocus,
          onChanged: onChanged,
          decoration: InputDecoration(
            labelText: label,
            hintText: hint,
            prefixIcon: leading,
            suffixIcon: searching ? const Padding(padding: EdgeInsets.all(12), child: SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen))) : trailing,
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(14),
              borderSide: BorderSide(color: active ? kGreen : const Color(0xFFE4E8DE), width: 1.6),
            ),
          ),
        ),
        if (results.isNotEmpty)
          ConstrainedBox(
            constraints: const BoxConstraints(maxHeight: 150),
            child: Container(
              margin: const EdgeInsets.only(top: 4),
              decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE4E8DE))),
              child: ListView.separated(
                shrinkWrap: true,
                padding: EdgeInsets.zero,
                itemCount: results.length,
                separatorBuilder: (_, __) => const Divider(height: 1),
                itemBuilder: (context, index) {
                  final place = results[index];
                  return ListTile(
                    dense: true,
                    leading: const Icon(Icons.place_outlined, size: 18, color: kMuted),
                    title: Text(place.displayName, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5)),
                    onTap: () => onSelected(place),
                  );
                },
              ),
            ),
          ),
      ],
    );
  }
}
