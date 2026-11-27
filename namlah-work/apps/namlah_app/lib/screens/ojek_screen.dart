import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import 'package:namlah_shared/namlah_shared.dart'
    show BookTripResult, DataImage, NamlahMapView, OnlineDriver, TransportProfile, TripHistory, rupiah;

import 'book_trip_screen.dart';
import 'paket_screen.dart';
import 'trip_history_screen.dart';
import '../api_client.dart';
import '../services/driver_gps_service.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import 'task_map_screen.dart';
import '../widgets/hero_banner.dart';

const _kTransportRoles = {'ojek', 'becak', 'taxi', 'angkutan', 'kurir', 'angkot', 'buskota', 'kereta', 'shuttle', 'antarkota'};

bool _isTransportRole(String? role) => _kTransportRoles.contains((role ?? '').toLowerCase());

/// Ringkasan performa ojék yang dihitung dari riwayat trip milik driver.
class _DriverStats {
  const _DriverStats({
    required this.tripsToday,
    required this.fareToday,
    required this.fareDone,
    required this.done,
    required this.rating,
    required this.rated,
  });

  final int tripsToday;
  final int fareToday;
  final int fareDone;
  final int done;
  final double? rating;
  final int rated;
}

/// Ojek — aplikasi untuk semut pengemudi ojek & semut yang butuh ojek.
///
/// Driver: isi kendaraan + WA, aktifkan "Tampil di Peta", dan app akan meng-publish
/// posisi GPS ke Odoo selama menu ini dibuka. Semut lain: lihat pin ojek di Peta,
/// tap → foto + WhatsApp + kendaraan → Hubungi WA.
class OjekScreen extends StatefulWidget {
  const OjekScreen({super.key});

  @override
  State<OjekScreen> createState() => _OjekScreenState();
}

class _OjekScreenState extends State<OjekScreen> with SingleTickerProviderStateMixin {
  late final TabController _tab;
  late final bool _isDriverRole;
  late final bool _canMonitor;
  final _banner = BannerCollapseController();

  @override
  void initState() {
    super.initState();
    final role = (context.read<ApiClient>().identity?.roleCode ?? '').toLowerCase();
    // Admin/ratu hanya memantau — tidak boleh tampil sebagai ojék di peta.
    _isDriverRole = _isTransportRole(role);
    _canMonitor = _isDriverRole || role == 'ratu' || role == 'admin';
    _tab = TabController(
      length: 2 + (_isDriverRole ? 1 : 0) + (_canMonitor ? 1 : 0),
      vsync: this,
    );
  }

  @override
  void dispose() {
    _banner.dispose();
    _tab.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      body: NotificationListener<ScrollNotification>(
        onNotification: _banner.handleScroll,
        child: ColoredBox(
          color: kCream,
          child: Column(
            children: [
              AppHeroBanner(
                controller: _banner,
                pageTitle: 'Ojek',
                onBack: () => Navigator.of(context).maybePop(),
                controls: Padding(
                  padding: const EdgeInsets.fromLTRB(0, 0, 0, 10),
                  child: TabBar(
                    controller: _tab,
                    labelColor: kInk,
                    unselectedLabelColor: kMuted,
                    indicatorColor: kDeep,
                    tabs: [
                      const Tab(text: 'Cari Ojek'),
                      const Tab(text: 'Riwayat Trip'),
                      if (_isDriverRole) const Tab(text: 'Driver Saya'),
                      if (_canMonitor) const Tab(text: 'Peta Trip'),
                    ],
                  ),
                ),
              ),
              Expanded(
                child: TabBarView(
                  controller: _tab,
                  children: [
                    const _CustomerTab(),
                    const TripHistoryView(),
                    if (_isDriverRole)
                      _DriverTab(
                        onOpenTripMap: () => _tab.animateTo(2 + (_isDriverRole ? 1 : 0)),
                      ),
                    if (_canMonitor) const _DriverTripMapTab(),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

// ============================================================ CUSTOMER

class _CustomerTab extends StatefulWidget {
  const _CustomerTab();

  @override
  State<_CustomerTab> createState() => _CustomerTabState();
}

class _CustomerTabState extends State<_CustomerTab> {
  static const _defaultCenter = LatLng(-8.172, 113.699);
  static const _distance = Distance();

  final _mapController = MapController();
  List<OnlineDriver> _drivers = const [];
  Position? _myPosition;
  OnlineDriver? _selected;
  bool _loading = true;
  String? _error;
  String? _locationNote;
  Timer? _refreshTimer;

  @override
  void initState() {
    super.initState();
    _load();
    _detectMyLocation();
    // Posisi driver berubah cepat; ambil ulang daftar aktif tiap 15 detik.
    _refreshTimer = Timer.periodic(const Duration(seconds: 15), (_) {
      if (mounted) _load(silent: true);
    });
  }

  @override
  void dispose() {
    _refreshTimer?.cancel();
    _mapController.dispose();
    super.dispose();
  }

  List<OnlineDriver> get _nearby {
    final active = _drivers.where((d) => d.latitude != 0 && d.longitude != 0).toList();
    final me = _myPosition;
    if (me == null) return active;
    final here = LatLng(me.latitude, me.longitude);
    active.sort((a, b) => _meters(a, here).compareTo(_meters(b, here)));
    return active;
  }

  double _meters(OnlineDriver d, LatLng here) =>
      _distance.as(LengthUnit.Meter, LatLng(d.latitude, d.longitude), here);

  LatLng get _center {
    final me = _myPosition;
    if (me != null) return LatLng(me.latitude, me.longitude);
    final list = _nearby;
    if (list.isEmpty) return _defaultCenter;
    return LatLng(
      list.map((d) => d.latitude).reduce((a, b) => a + b) / list.length,
      list.map((d) => d.longitude).reduce((a, b) => a + b) / list.length,
    );
  }

  Future<void> _load({bool silent = false}) async {
    if (!silent) {
      setState(() {
        _loading = true;
        _error = null;
      });
    }
    try {
      final drivers = await context.read<ApiClient>().fetchOnlineTransport(role: 'ojek');
      if (!mounted) return;
      setState(() {
        _drivers = drivers;
        _loading = false;
        if (_selected != null) {
          final updated = drivers.where((d) => d.partnerId == _selected!.partnerId);
          if (updated.isNotEmpty) _selected = updated.first;
        }
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = friendlyError(e);
      });
    }
  }

  Future<void> _detectMyLocation({bool requestPermission = true}) async {
    try {
      final enabled = await Geolocator.isLocationServiceEnabled();
      if (!enabled) {
        if (mounted) setState(() => _locationNote = 'Lokasi perangkat mati. Aktifkan Lokasi untuk melihat ojék terdekat.');
        return;
      }
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied && requestPermission) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) {
        if (mounted) setState(() => _locationNote = 'Izin lokasi belum diberikan. Izinkan di Opera/perangkat agar titik Anda tampil di peta.');
        return;
      }
      final pos = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(accuracy: LocationAccuracy.medium),
      );
      if (!mounted) return;
      setState(() {
        _myPosition = pos;
        _locationNote = null;
      });
      _mapController.move(LatLng(pos.latitude, pos.longitude), 14.5);
    } catch (_) {
      if (mounted) setState(() => _locationNote = 'Posisi gagal dibaca. Periksa izin lokasi lalu coba lagi.');
    }
  }

  Future<void> _openWhatsapp(OnlineDriver driver) async {
    var digits = driver.phone.replaceAll(RegExp(r'[^0-9]'), '');
    if (digits.startsWith('0')) digits = '62${digits.substring(1)}';
    if (!digits.startsWith('62')) digits = '62$digits';
    final text = Uri.encodeComponent('Halo ${driver.name} — saya semut ${driver.koloniCode.isNotEmpty ? driver.koloniCode : ''} dari Namlah, mau tanya ojek.');
    final uri = Uri.parse('https://wa.me/$digits?text=$text');
    final ok = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!ok && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('WhatsApp tidak bisa dibuka. Pastikan aplikasi terpasang.')));
    }
  }

  Future<void> _bookDriver(OnlineDriver driver) async {
    final result = await Navigator.of(context).push<BookTripResult>(
      MaterialPageRoute(builder: (_) => BookTripScreen(driver: driver)),
    );
    if (result != null && result.ok && mounted) {
      final so = result.saleOrderName.isNotEmpty ? ' · ${result.saleOrderName}' : '';
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Trip #${result.taskId} dibuat$so — rute tersimpan di Odoo dan detail diteruskan ke WhatsApp pengemudi.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final nearby = _nearby;
    final me = _myPosition;
    return Stack(
      children: [
        NamlahMapView(
          mapController: _mapController,
          initialCenter: _center,
          initialZoom: 14,
          minZoom: 5,
          maxZoom: 19,
          onTap: (_, __) => setState(() => _selected = null),
          children: [
            if (me != null)
              MarkerLayer(
                markers: [
                  Marker(
                    point: LatLng(me.latitude, me.longitude),
                    width: 34,
                    height: 34,
                    child: const CircleAvatar(
                      backgroundColor: Color(0xFF1E64D8),
                      child: Icon(Icons.my_location_rounded, color: Colors.white, size: 18),
                    ),
                  ),
                ],
              ),
            MarkerLayer(
              markers: [
                for (final d in nearby)
                  Marker(
                    point: LatLng(d.latitude, d.longitude),
                    width: 52,
                    height: 56,
                    child: GestureDetector(
                      onTap: () => setState(() => _selected = d),
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Container(
                            padding: const EdgeInsets.all(7),
                            decoration: BoxDecoration(
                              color: kGreen,
                              shape: BoxShape.circle,
                              border: Border.all(color: Colors.white, width: 2),
                              boxShadow: const [BoxShadow(blurRadius: 5, color: Colors.black45)],
                            ),
                            child: const Icon(Icons.two_wheeler_rounded, size: 22, color: Colors.white),
                          ),
                          const SizedBox(height: 2),
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
                            decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(8)),
                            child: Text(
                              d.name.trim().isEmpty ? 'Ojék' : d.name.trim().split(' ').first,
                              style: const TextStyle(fontSize: 8, fontWeight: FontWeight.w900, color: kDeep),
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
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
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(Icons.two_wheeler_rounded, size: 16, color: kGreen),
                  const SizedBox(width: 6),
                  Text('${nearby.length} ojék aktif · ketuk pin',
                      style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kDeep)),
                  const SizedBox(width: 4),
                  IconButton(
                    visualDensity: VisualDensity.compact,
                    padding: EdgeInsets.zero,
                    constraints: const BoxConstraints(minWidth: 28, minHeight: 28),
                    tooltip: 'Muat ulang',
                    onPressed: () => _load(),
                    icon: const Icon(Icons.refresh_rounded, size: 17, color: kMuted),
                  ),
                ],
              ),
            ),
          ),
        ),
        Positioned(
          top: 10,
          right: 10,
          child: Material(
            color: Colors.white,
            borderRadius: BorderRadius.circular(999),
            elevation: 3,
            child: IconButton(
              tooltip: 'Kembali ke lokasi saya',
              onPressed: () => _detectMyLocation(requestPermission: false),
              icon: const Icon(Icons.gps_fixed_rounded, size: 20, color: kDeep),
            ),
          ),
        ),
        if (_error != null)
          Positioned(
            top: 58,
            left: 10,
            right: 10,
            child: Material(
              color: kCream,
              borderRadius: BorderRadius.circular(10),
              elevation: 2,
              child: Padding(
                padding: const EdgeInsets.all(10),
                child: Row(children: [
                  Expanded(child: Text(_error!, style: const TextStyle(fontSize: 10.5, color: kMuted))),
                  TextButton(onPressed: () => _load(), child: const Text('Coba lagi')),
                ]),
              ),
            ),
          ),
        if (_locationNote != null)
          Positioned(
            top: _error != null ? 108 : 58,
            left: 10,
            right: 10,
            child: Material(
              color: const Color(0xFFFFF3E0),
              borderRadius: BorderRadius.circular(10),
              elevation: 2,
              child: Padding(
                padding: const EdgeInsets.all(10),
                child: Row(children: [
                  const Icon(Icons.location_disabled_rounded, size: 16, color: Color(0xFFB26A00)),
                  const SizedBox(width: 6),
                  Expanded(child: Text(_locationNote!, style: const TextStyle(fontSize: 10, color: Color(0xFF7A4A00), height: 1.3))),
                  TextButton(onPressed: _openLocationSettings, child: const Text('Pengaturan')),
                ]),
              ),
            ),
          ),
        if (!_loading && nearby.isEmpty && _error == null)
          Align(
            child: Card(
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 12),
                child: EmptyState(
                  icon: '🛵',
                  title: 'Belum ada ojék online',
                  description: 'Pin ojék muncul di sini saat driver mengaktifkan "Tampil di Peta".',
                ),
              ),
            ),
          ),
        if (_selected != null) Positioned(bottom: 12, left: 12, right: 12, child: _driverCard(_selected!)),
      ],
    );
  }

  Widget _driverCard(OnlineDriver d) {
    final me = _myPosition;
    final distance = me == null
        ? null
        : _meters(d, LatLng(me.latitude, me.longitude));
    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(16),
      elevation: 5,
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Row(
          children: [
            DataImage(image: d.image, size: 58, radius: 16),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Row(children: [
                    Expanded(child: Text(d.name.isEmpty ? d.semutId : d.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13, color: kInk))),
                    const SizedBox(width: 4),
                    Container(padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2), decoration: BoxDecoration(color: kGreen, borderRadius: BorderRadius.circular(999)), child: const Text('AKTIF', style: TextStyle(color: Colors.white, fontSize: 8, fontWeight: FontWeight.w900))),
                  ]),
                  if (d.vehicleLabel.isNotEmpty)
                    Text('🛵 ${d.vehicleLabel}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5, color: kInk, fontWeight: FontWeight.w700)),
                  Row(children: [
                    const Icon(Icons.star_rounded, size: 12, color: kGold),
                    const SizedBox(width: 3),
                    Text(d.customerRatingAvg == null ? 'Belum dinilai' : d.customerRatingAvg!.toStringAsFixed(1), style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: kInk)),
                    if (distance != null) ...[
                      const SizedBox(width: 10),
                      Icon(Icons.near_me_rounded, size: 12, color: kGreen),
                      const SizedBox(width: 3),
                      Text(distance < 1000 ? '${distance.round()} m' : '${(distance / 1000).toStringAsFixed(1)} km', style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: kDeep)),
                    ],
                  ]),
                  if (d.locationUpdatedAt != null)
                    Text('Lokasi ±${d.locationUpdatedAt}', style: const TextStyle(fontSize: 9, color: kMuted)),
                ],
              ),
            ),
            Column(mainAxisSize: MainAxisSize.min, children: [
              IconButton(
                tooltip: 'Hubungi via WhatsApp',
                onPressed: d.phone.trim().isEmpty ? null : () => _openWhatsapp(d),
                style: IconButton.styleFrom(backgroundColor: const Color(0xFF25D366)),
                icon: const Icon(Icons.chat_rounded, color: Colors.white, size: 19),
              ),
              TextButton(
                style: TextButton.styleFrom(visualDensity: VisualDensity.compact, padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2)),
                onPressed: () => _bookDriver(d),
                child: const Text('Pesan', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 11, color: Color(0xFF1F7A4D))),
              ),
            ]),
          ],
        ),
      ),
    );
  }

  Future<void> _openLocationSettings() async {
    final opened = await openAppSettings();
    if (!opened && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Buka izin lokasi di browser/perangkat secara manual.')),
      );
    }
  }
}

// ============================================================ DRIVER

class _DriverTab extends StatefulWidget {
  const _DriverTab({required this.onOpenTripMap});

  /// Beralih ke tab peta trip tanpa membuka route baru.
  final VoidCallback onOpenTripMap;

  @override
  State<_DriverTab> createState() => _DriverTabState();
}

class _DriverTabState extends State<_DriverTab> {
  /// GPS sengaja memakai singleton global: tetap publish walau tab Ojek ditutup.
  final DriverGpsService _gps = DriverGpsService.instance;

  TransportProfile? _profile;
  bool get _active => _gps.active;
  String? _updatedAt;
  bool _loading = true;
  String? _error;

  List<TripHistory> _driverTrips = const [];
  bool _statsLoading = true;
  String? _statsError;

  final _vehicleType = TextEditingController();
  final _vehiclePlate = TextEditingController();
  final _vehicleColor = TextEditingController();
  final _phone = TextEditingController();
  bool _saving = false;
  bool _toggling = false;

  @override
  void initState() {
    super.initState();
    _gps.addListener(_onGpsChanged);
    _load();
  }

  @override
  void dispose() {
    _gps.removeListener(_onGpsChanged);
    // Jangan hentikan GPS di sini — layanan ini milik seluruh aplikasi.
    _vehicleType.dispose();
    _vehiclePlate.dispose();
    _vehicleColor.dispose();
    _phone.dispose();
    super.dispose();
  }

  void _onGpsChanged() {
    if (!mounted) return;
    setState(() {
      _updatedAt = _gps.lastPublished == null ? _profile?.locationUpdatedAt : 'baru saja';
      _toggling = _gps.busy;
    });
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final api = context.read<ApiClient>();
      final p = await api.fetchTransportProfile();
      if (!mounted) return;
      if (p != null) {
        _vehicleType.text = p.vehicleType;
        _vehiclePlate.text = p.vehiclePlate;
        _vehicleColor.text = p.vehicleColor;
        _phone.text = p.phone;
      }
      // Pasang klien & sinkron status sekali; timer GPS tidak ikut lifecycle tab.
      await _gps.attach(api, profile: p);
      if (!mounted) return;
      setState(() {
        _profile = p;
        _updatedAt = p?.locationUpdatedAt;
        _loading = false;
      });
      await _loadStats(api);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = friendlyError(e);
      });
    }
  }

  Future<void> _loadStats(ApiClient api) async {
    setState(() {
      _statsLoading = true;
      _statsError = null;
    });
    try {
      final trips = await api.fetchTripHistory();
      if (!mounted) return;
      setState(() {
        _driverTrips = trips.where((t) => t.myRole == 'driver').toList();
        _statsLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _statsLoading = false;
        _statsError = friendlyError(e);
      });
    }
  }

  _DriverStats get _stats {
    final now = DateTime.now();
    final startToday = DateTime(now.year, now.month, now.day);
    var tripsToday = 0;
    var fareToday = 0;
    var fareDone = 0;
    var done = 0;
    var ratingSum = 0;
    var ratingCount = 0;
    for (final t in _driverTrips) {
      final created = DateTime.tryParse(t.createdAt ?? '');
      if (created != null && !created.isBefore(startToday)) {
        tripsToday++;
        fareToday += t.fare;
      }
      if (t.stage == 'done') {
        done++;
        fareDone += t.fare;
      }
      if (t.customerRating > 0) {
        ratingSum += t.customerRating;
        ratingCount++;
      }
    }
    return _DriverStats(
      tripsToday: tripsToday,
      fareToday: fareToday,
      fareDone: fareDone,
      done: done,
      rating: ratingCount == 0 ? null : ratingSum / ratingCount,
      rated: ratingCount,
    );
  }

  Future<void> _toggleActive(bool value) async {
    setState(() => _toggling = true);
    final ok = await _gps.setActive(value);
    if (!mounted) return;
    setState(() => _toggling = false);
    final message = ok
        ? (value
            ? 'GPS aktif. Posisi Anda terus dikirim walau menu Ojek ditutup.'
            : 'GPS dimatikan. Pin Anda hilang dari peta.')
        : (_gps.message ?? _gps.permissionMessage ?? 'GPS gagal diubah.');
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _openLocationSettings() async {
    final opened = await openAppSettings();
    if (!opened && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Pengaturan lokasi tidak bisa dibuka. Buka izin lokasi di browser/perangkat secara manual.')),
      );
    }
  }

  Future<void> _save() async {
    if (_saving) return;
    setState(() => _saving = true);
    final api = context.read<ApiClient>();
    final error = await api.saveTransportProfile(
          vehicleType: _vehicleType.text.trim(),
          vehiclePlate: _vehiclePlate.text.trim(),
          vehicleColor: _vehicleColor.text.trim(),
          phone: _phone.text.trim(),
        );
    if (!mounted) return;
    setState(() => _saving = false);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error ?? 'Tersimpan.')));
  }

  Widget _buildDashboardCard() {
    final s = _stats;
    final tileWidth = (MediaQuery.sizeOf(context).width - 74) / 2;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(Icons.insights_rounded, size: 18, color: kGreen),
                const SizedBox(width: 8),
                const Text('Dashboard Ojék', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 14, color: kDeep)),
                const Spacer(),
                if (!_statsLoading && _statsError == null)
                  TextButton(
                    onPressed: () => _loadStats(context.read<ApiClient>()),
                    child: const Text('Muat ulang', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800)),
                  ),
              ],
            ),
            const SizedBox(height: 8),
            if (_statsLoading)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 16),
                child: Center(child: SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen))),
              )
            else if (_statsError != null)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Text(_statsError!, style: const TextStyle(fontSize: 11, color: kMuted)),
              )
            else
              Wrap(
                spacing: 10,
                runSpacing: 10,
                children: [
                  SizedBox(width: tileWidth, child: _statTile('Trip hari ini', '${s.tripsToday}', Icons.two_wheeler_rounded, kGreen)),
                  SizedBox(width: tileWidth, child: _statTile('Penghasilan hari ini', rupiah(s.fareToday), Icons.payments_rounded, kDeep)),
                  SizedBox(width: tileWidth, child: _statTile('Trip selesai', '${s.done}', Icons.check_circle_rounded, kGreen)),
                  SizedBox(width: tileWidth, child: _statTile('Total trip selesai', rupiah(s.fareDone), Icons.account_balance_wallet_rounded, kDeep)),
                  SizedBox(
                    width: double.infinity,
                    child: _statTile(
                      'Rating rata-rata',
                      s.rating == null ? 'Belum ada rating' : '${s.rating!.toStringAsFixed(1)} ★ (${s.rated} ulasan)',
                      Icons.star_rounded,
                      const Color(0xFFE5A100),
                    ),
                  ),
                ],
              ),
          ],
        ),
      ),
    );
  }

  Widget _statTile(String label, String value, IconData icon, Color color) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE4E8DE))),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(children: [Icon(icon, size: 15, color: color), const SizedBox(width: 6), Expanded(child: Text(label, style: const TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, color: kMuted)))]),
          const SizedBox(height: 8),
          Text(value, style: TextStyle(fontSize: 14, fontWeight: FontWeight.w900, color: color)),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_error != null) {
      return Center(child: Padding(padding: const EdgeInsets.all(24), child: Column(mainAxisSize: MainAxisSize.min, children: [const Icon(Icons.wifi_off_rounded, size: 40, color: kMuted), const SizedBox(height: 10), Text(_error!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted)), const SizedBox(height: 10), OutlinedButton(onPressed: _load, child: const Text('Coba lagi'))])));
    }
    final p = _profile;
    if (p == null) {
      return const Center(child: Text('Profil pengemudi tidak ditemukan.', style: TextStyle(color: kMuted)));
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: kGreen,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 30),
        children: [
          Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(16), border: Border.all(color: const Color(0xFFE4E8DE))),
            child: Row(
              children: [
                DataImage(image: p.image, size: 76, radius: 20),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(p.name, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 16, color: kDeep)),
                      Text(p.semutId, style: const TextStyle(fontSize: 10.5, color: kMuted, letterSpacing: 0.8, fontWeight: FontWeight.w800)),
                      const SizedBox(height: 4),
                      Wrap(spacing: 6, children: [
                        Chip(label: Text(p.roleCode.toUpperCase(), style: const TextStyle(fontSize: 9, fontWeight: FontWeight.w800)), visualDensity: VisualDensity.compact, backgroundColor: kCream, side: const BorderSide(color: Color(0xFFD5DDD2))),
                        Chip(label: Text(p.koloniCode, style: const TextStyle(fontSize: 9, fontWeight: FontWeight.w800)), visualDensity: VisualDensity.compact, backgroundColor: kCream, side: const BorderSide(color: Color(0xFFD5DDD2))),
                      ]),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),
          Card(
            color: _active ? const Color(0xFFEAF5EE) : Colors.white,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(16, 6, 16, 12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    value: _active,
                    onChanged: _toggling ? null : _toggleActive,
                    activeThumbColor: kGreen,
                    title: const Text('Tampil di Peta', style: TextStyle(fontWeight: FontWeight.w800, color: kDeep)),
                    subtitle: Text(_active ? 'ONLINE — semut di koloni bisa melihat & menghubungi Anda' : 'OFFLINE — pin Anda tidak tampil di peta'),
                    secondary: Icon(_active ? Icons.check_circle_rounded : Icons.radio_button_unchecked_rounded, color: _active ? kGreen : kMuted),
                  ),
                  if (_gps.permissionMessage != null) ...[
                    const SizedBox(height: 4),
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(color: const Color(0xFFFFF3E0), borderRadius: BorderRadius.circular(10)),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Icon(Icons.location_disabled_rounded, size: 17, color: Color(0xFFB26A00)),
                          const SizedBox(width: 8),
                          Expanded(child: Text(_gps.permissionMessage!, style: const TextStyle(fontSize: 10.5, color: Color(0xFF7A4A00), height: 1.35))),
                        ],
                      ),
                    ),
                    const SizedBox(height: 8),
                    OutlinedButton.icon(
                      onPressed: _openLocationSettings,
                      icon: const Icon(Icons.settings_applications_rounded, size: 16),
                      label: const Text('Buka pengaturan lokasi', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800)),
                    ),
                  ],
                  const SizedBox(height: 6),
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(_active ? Icons.battery_charging_full_rounded : Icons.info_outline_rounded, size: 15, color: _active ? kGreen : kMuted),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          _active
                              ? 'GPS tetap aktif walau menu Ojek ditutup. Posisi dikirim saat Anda bergerak (±5 detik) + sinyal tiap 30 detik; matikan manual lewat toggle ini.'
                              : 'Aktifkan agar posisi Anda terus dikirim ke koloni, walau menu Ojek ditutup.',
                          style: const TextStyle(fontSize: 10, color: kMuted, height: 1.35),
                        ),
                      ),
                    ],
                  ),
                  if (_active && _updatedAt != null) ...[
                    const SizedBox(height: 5),
                    Text('Posisi terakhir: $_updatedAt', style: const TextStyle(fontSize: 9.5, color: kMuted)),
                  ],
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          _buildDashboardCard(),
          const SizedBox(height: 14),
          const Text('Kendaraan & WhatsApp', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, color: kMuted, letterSpacing: 0.4)),
          const SizedBox(height: 8),
          TextField(controller: _vehicleType, decoration: const InputDecoration(labelText: 'Jenis kendaraan', hintText: 'mis. Honda Vario 125'), textCapitalization: TextCapitalization.sentences),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(flex: 2, child: TextField(controller: _vehiclePlate, decoration: const InputDecoration(labelText: 'Plat nomor', hintText: 'L 1234 AB'), textCapitalization: TextCapitalization.characters)),
              const SizedBox(width: 10),
              Expanded(child: TextField(controller: _vehicleColor, decoration: const InputDecoration(labelText: 'Warna', hintText: 'Merah'))),
            ],
          ),
          const SizedBox(height: 10),
          TextField(controller: _phone, decoration: const InputDecoration(labelText: 'Nomor WhatsApp', hintText: '08xxxxxxxxxx', prefixIcon: Icon(Icons.chat_rounded)), keyboardType: TextInputType.phone),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: widget.onOpenTripMap,
            style: FilledButton.styleFrom(backgroundColor: kDeep, minimumSize: const Size.fromHeight(46)),
            icon: const Icon(Icons.map_rounded, size: 18),
            label: const Text('Peta Trip — Antrean & Trip Saya', style: TextStyle(fontWeight: FontWeight.w800)),
          ),
          const SizedBox(height: 10),
          FilledButton.icon(
            onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const PaketScreen())),
            style: FilledButton.styleFrom(backgroundColor: const Color(0xFF1F7A4D), minimumSize: const Size.fromHeight(46)),
            icon: const Icon(Icons.assignment_rounded, size: 18),
            label: const Text('Antrean Trip Saya (Paket)', style: TextStyle(fontWeight: FontWeight.w800)),
          ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: _saving ? null : _save,
            style: FilledButton.styleFrom(backgroundColor: kDeep, minimumSize: const Size.fromHeight(48)),
            icon: _saving ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Icon(Icons.save_rounded, size: 18),
            label: const Text('Simpan Profil', style: TextStyle(fontWeight: FontWeight.w800)),
          ),
          const SizedBox(height: 10),
          const Text(
            'Privasi: lokasi hanya dibagikan selama toggle "Tampil di Peta" aktif. Dimatikan manual kapan pun; browser/perangkat tetap perlu mengizinkan akses lokasi.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 9.5, color: kMuted, height: 1.4),
          ),
        ],
      ),
    );
  }
}

// ============================================================ DRIVER TRIP MAP

/// Peta kerja pengemudi: antrean trip yang bisa diambil + trip yang ditugaskan.
///
/// Isi peta memakai [TaskMapView] yang sama dengan menu "Peta Trip" di Beranda;
/// server (`/api/transport/map`) yang membatasi task dan aksi sesuai role, jadi
/// ojék hanya melihat trip yang memang boleh ia kerjakan.
class _DriverTripMapTab extends StatelessWidget {
  const _DriverTripMapTab();

  @override
  Widget build(BuildContext context) {
    return const TaskMapView(
      emptyTitle: 'Belum ada trip untuk Anda',
      emptyDescription: 'Trip yang menunggu diambil atau ditugaskan ke Anda akan muncul di sini secara langsung.',
    );
  }
}
