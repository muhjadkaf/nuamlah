import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:namlah_shared/namlah_shared.dart'
    show NamlahMapView, TaskMapPoint, TaskMapSnapshot, TaskMapTask, rupiah;
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api_client.dart';
import '../services/task_map_bus.dart';
import '../services/trip_share.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import '../widgets/hero_banner.dart';
import 'call_screen.dart';
import 'login_screen.dart';

/// Peta Task Realtime — satu peta untuk satu atau banyak task.
///
/// Server yang menentukan task mana yang tampil dan aksi apa yang diizinkan
/// (`/api/transport/map`). Odoo Bus hanya memberi sinyal perubahan, lalu layar
/// ini mengambil ulang snapshot yang sudah difilter server.
class TaskMapScreen extends StatefulWidget {
  const TaskMapScreen({super.key});

  @override
  State<TaskMapScreen> createState() => _TaskMapScreenState();
}

class _TaskMapScreenState extends State<TaskMapScreen> {
  final _banner = BannerCollapseController();
  final _viewKey = GlobalKey<TaskMapViewState>();

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Peta Trip',
            onBack: () => Navigator.of(context).maybePop(),
            name: '',
            trailing: [
              IconButton(
                tooltip: 'Muat ulang',
                onPressed: () => _viewKey.currentState?.refresh(),
                icon: const Icon(Icons.refresh_rounded, color: kInk),
              ),
            ],
          ),
          Expanded(child: TaskMapView(key: _viewKey)),
        ],
      ),
    );
  }
}

/// Isi peta task tanpa Scaffold/AppHeroBanner sendiri, supaya bisa dipakai ulang
/// sebagai tab di menu lain (khususnya menu Ojek untuk membantu pengemudi
/// mengerjakan antrean & trip yang ditugaskan).
class TaskMapView extends StatefulWidget {
  const TaskMapView({
    super.key,
    this.showFilters = true,
    this.emptyTitle = 'Belum ada trip',
    this.emptyDescription = 'Task yang boleh Anda lihat akan muncul di peta ini secara langsung.',
  });

  final bool showFilters;
  final String emptyTitle;
  final String emptyDescription;

  @override
  State<TaskMapView> createState() => TaskMapViewState();
}

class TaskMapViewState extends State<TaskMapView> {
  static const _defaultCenter = LatLng(-8.172, 113.699);

  final _mapController = MapController();

  TaskMapBus? _bus;
  StreamSubscription<TaskMapBusUpdate>? _busSub;
  StreamSubscription<TaskMapBusStatus>? _statusSub;
  Timer? _refetchTimer;

  TaskMapSnapshot? _snapshot;
  bool _loading = true;
  String? _error;
  String _kind = '';
  String _stage = '';
  TaskMapBusStatus _busStatus = TaskMapBusStatus.idle;
  int? _busyTaskId;

  List<TaskMapTask> get _tasks => _snapshot?.tasks ?? const [];

  @override
  void initState() {
    super.initState();
    final bus = TaskMapBus(context.read<ApiClient>().dio);
    _bus = bus;
    _busSub = bus.updates.listen((_) => _scheduleRefetch());
    _statusSub = bus.status.listen(_onBusStatus);
    _load();
  }

  @override
  void dispose() {
    _refetchTimer?.cancel();
    _busSub?.cancel();
    _statusSub?.cancel();
    _bus?.dispose();
    _mapController.dispose();
    super.dispose();
  }

  /// Dipanggil tombol muat ulang pada AppHeroBanner layar standalone.
  Future<void> refresh() => _load();

  void _onBusStatus(TaskMapBusStatus status) {
    if (!mounted) return;
    setState(() => _busStatus = status);
    if (status == TaskMapBusStatus.sessionExpired) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Sesi berakhir. Silakan masuk lagi.')),
      );
      Navigator.of(context).pushAndRemoveUntil(
        MaterialPageRoute(builder: (_) => const LoginScreen()),
        (route) => false,
      );
    }
  }

  void _scheduleRefetch() {
    // Debounce: beberapa task bisa berubah bersamaan saat driver bergerak.
    _refetchTimer?.cancel();
    _refetchTimer = Timer(const Duration(milliseconds: 350), () {
      if (mounted) _load(showSpinner: false);
    });
  }

  Future<void> _load({bool showSpinner = true}) async {
    if (showSpinner) {
      setState(() {
        _loading = true;
        _error = null;
      });
    }
    try {
      final snapshot = await context.read<ApiClient>().fetchTaskMap(
            kind: _kind.isEmpty ? null : _kind,
            stage: _stage.isEmpty ? null : _stage,
          );
      if (!mounted) return;
      setState(() {
        _snapshot = snapshot;
        _loading = false;
        _error = null;
      });
      _bus?.start(last: snapshot.busLastId);
      _fitToTasks(snapshot.tasks);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = friendlyError(e);
      });
    }
  }

  void _fitToTasks(List<TaskMapTask> tasks) {
    final points = <LatLng>[
      for (final task in tasks)
        if (task.pickup.hasCoords) LatLng(task.pickup.lat!, task.pickup.lng!),
      for (final task in tasks)
        if (task.dropoff.hasCoords) LatLng(task.dropoff.lat!, task.dropoff.lng!),
      for (final task in tasks)
        if (task.hasLiveDriver) LatLng(task.driver!.lat!, task.driver!.lng!),
    ];
    if (points.isEmpty) return;
    try {
      if (points.length == 1) {
        _mapController.move(points.first, 14);
        return;
      }
      final south = points.map((p) => p.latitude).reduce((a, b) => a < b ? a : b);
      final north = points.map((p) => p.latitude).reduce((a, b) => a > b ? a : b);
      final west = points.map((p) => p.longitude).reduce((a, b) => a < b ? a : b);
      final east = points.map((p) => p.longitude).reduce((a, b) => a > b ? a : b);
      _mapController.fitCamera(
        CameraFit.bounds(
          bounds: LatLngBounds(LatLng(south, west), LatLng(north, east)),
          padding: const EdgeInsets.all(64),
        ),
      );
    } catch (_) {/* map belum siap — abaikan */}
  }

  Future<void> _openNavigation(TaskMapPoint point, String provider) async {
    if (!point.hasCoords) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Koordinat titik ini belum tersedia.')),
        );
      }
      return;
    }
    final lat = point.lat!;
    final lng = point.lng!;
    final uri = provider == 'waze'
        ? Uri.parse('https://waze.com/ul?ll=$lat,$lng&navigate=yes')
        : Uri.parse('https://www.google.com/maps/dir/?api=1&destination=$lat,$lng');
    try {
      final opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
      if (!opened && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Aplikasi peta tidak bisa dibuka.')),
        );
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Aplikasi peta tidak bisa dibuka.')),
        );
      }
    }
  }

  void _showNavigationSheet(TaskMapPoint point, String label) {
    if (!point.hasCoords) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Koordinat titik ini belum tersedia.')),
      );
      return;
    }
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: kCream,
      showDragHandle: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(22)),
      ),
      builder: (sheetContext) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 4, 20, 8),
              child: Text('Navigasi ke $label',
                  style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w900, color: kInk)),
            ),
            ListTile(
              leading: const Icon(Icons.navigation_rounded, color: kGreen),
              title: const Text('Google Maps'),
              subtitle: const Text('Buka rute di Google Maps'),
              onTap: () {
                Navigator.of(sheetContext).pop();
                _openNavigation(point, 'google');
              },
            ),
            ListTile(
              leading: const Icon(Icons.alt_route_rounded, color: kDeep),
              title: const Text('Waze'),
              subtitle: const Text('Buka rute di Waze'),
              onTap: () {
                Navigator.of(sheetContext).pop();
                _openNavigation(point, 'waze');
              },
            ),
            const SizedBox(height: 8),
          ],
        ),
      ),
    );
  }

  void _openTripCall(TaskMapTask task) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => CallScreen(
          taskId: task.taskId,
          channelName: 'Trip #${task.taskId}',
        ),
      ),
    );
  }

  Future<void> _act(TaskMapTask task, String action, {int score = 0}) async {
    setState(() => _busyTaskId = task.taskId);
    final api = context.read<ApiClient>();
    String? error;
    switch (action) {
      case 'accept':
        error = await api.acceptJob(task.taskId);
        break;
      case 'complete':
        error = await api.completeJob(task.taskId);
        break;
      case 'rate':
        error = await api.rateTrip(
          taskId: task.taskId,
          score: score,
          role: task.myRole == 'driver' ? 'driver' : 'customer',
        );
        break;
    }
    if (!mounted) return;
    setState(() => _busyTaskId = null);
    final messages = {
      'accept': 'Trip diambil.',
      'complete': 'Trip selesai.',
      'rate': 'Rating tersimpan.',
    };
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(error ?? messages[action] ?? 'Berhasil.')),
    );
    if (error == null) {
      Navigator.of(context).maybePop();
      _load(showSpinner: false);
    }
  }

  /// Trip tanpa koordinat tidak punya marker, tapi tetap harus bisa dibuka.
  void _showTaskList() {
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      backgroundColor: kCream,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(22)),
      ),
      builder: (sheetContext) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 4, 20, 10),
              child: Row(
                children: [
                  const Icon(Icons.format_list_bulleted_rounded, size: 18, color: kGreen),
                  const SizedBox(width: 8),
                  Text('Daftar trip (${_tasks.length})', style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w900, color: kInk)),
                ],
              ),
            ),
            Flexible(
              child: ListView.separated(
                shrinkWrap: true,
                padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                separatorBuilder: (_, __) => const SizedBox(height: 8),
                itemCount: _tasks.length,
                itemBuilder: (context, i) {
                  final task = _tasks[i];
                  return Card(
                    margin: EdgeInsets.zero,
                    child: ListTile(
                      leading: CircleAvatar(
                        backgroundColor: _stageColor(task.stage),
                        child: const Icon(Icons.two_wheeler_rounded, size: 18, color: Colors.white),
                      ),
                      title: Text('Trip #${task.taskId} · ${task.name}',
                          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: kInk)),
                      subtitle: Text(
                        '${task.stageName} · ${task.pickup.label} → ${task.dropoff.label}'
                        '${task.hasCoords ? '' : ' · tanpa koordinat'}',
                        style: const TextStyle(fontSize: 10, color: kMuted),
                      ),
                      trailing: rupiah(task.fare) == 'Rp 0'
                          ? null
                          : Text(rupiah(task.fare), style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w900, color: kDeep)),
                      onTap: () {
                        Navigator.of(sheetContext).pop();
                        _showTaskSheet(task);
                      },
                    ),
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _showTaskSheet(TaskMapTask task) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      showDragHandle: true,
      backgroundColor: kCream,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(22)),
      ),
      builder: (sheetContext) => SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 4, 20, 20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            mainAxisSize: MainAxisSize.min,
            children: [
              Row(
                children: [
                  CircleAvatar(
                    radius: 20,
                    backgroundColor: kDeep,
                    child: Icon(
                      task.myRole == 'driver' ? Icons.two_wheeler_rounded : Icons.local_shipping_rounded,
                      color: kGold,
                      size: 20,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('Trip #${task.taskId} · ${task.name}',
                            style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w900, color: kInk)),
                        Text('${_kindLabel[task.kind] ?? task.kind} · ${task.counterpart}',
                            style: const TextStyle(fontSize: 11, color: kMuted)),
                      ],
                    ),
                  ),
                  _stageChip(task.stage, task.stageName),
                ],
              ),
              const SizedBox(height: 14),
              _infoRow(Icons.radio_button_checked_rounded, 'Jemput', task.pickup.label),
              _infoRow(Icons.location_on_rounded, 'Tujuan', task.dropoff.label),
              if (task.templateCode.isNotEmpty || task.etaSeconds > 0)
                Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Text(
                    [
                      if (task.templateCode.isNotEmpty) 'Template: ${task.templateCode}',
                      if (task.etaSeconds > 0) 'ETA ±${(task.etaSeconds / 60).ceil()} menit',
                    ].join(' · '),
                    style: const TextStyle(fontSize: 10, color: kMuted),
                  ),
                ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Text(rupiah(task.fare), style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w900, color: kDeep)),
                  const SizedBox(width: 8),
                  _tinyChip(task.paymentMethod == 'ewallet' ? Icons.account_balance_wallet_outlined : Icons.payments_outlined,
                      task.paymentMethod == 'ewallet' ? 'E-Wallet' : 'COD'),
                  if (task.distanceMeters > 0) ...[
                    const Spacer(),
                    Text('${(task.distanceMeters / 1000).toStringAsFixed(1)} km',
                        style: const TextStyle(fontSize: 11, color: kMuted)),
                  ],
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: task.pickup.hasCoords
                          ? () => _showNavigationSheet(task.pickup, 'titik jemput')
                          : null,
                      icon: const Icon(Icons.navigation_rounded, size: 17),
                      label: const Text('Navigasi Jemput', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800)),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: task.dropoff.hasCoords
                          ? () => _showNavigationSheet(task.dropoff, 'tujuan')
                          : null,
                      icon: const Icon(Icons.flag_rounded, size: 17),
                      label: const Text('Navigasi Tujuan', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800)),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 6),
              OutlinedButton.icon(
                onPressed: () => _openTripCall(task),
                style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(42)),
                icon: const Icon(Icons.call_rounded, size: 17, color: kGreen),
                label: const Text('Telepon LiveKit ke lawan trip', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800)),
              ),
              const SizedBox(height: 6),
              OutlinedButton.icon(
                onPressed: () => copyTripLink(sheetContext, task.taskId),
                style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(42)),
                icon: const Icon(Icons.ios_share_rounded, size: 17, color: kDeep),
                label: const Text('Bagikan tautan trip', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800)),
              ),
              if (task.driver != null) ...[
                const SizedBox(height: 12),
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: kSurface2,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: kLine),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.two_wheeler_rounded, size: 18, color: kGreen),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          task.hasLiveDriver
                              ? '${task.driver!.name} · posisi langsung'
                              : '${task.driver!.name} · posisi belum segar',
                          style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: kInk),
                        ),
                      ),
                      if (task.hasLiveDriver)
                        const Icon(Icons.gps_fixed_rounded, size: 16, color: kGreen),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 16),
              if (_busyTaskId == task.taskId)
                const Center(child: CircularProgressIndicator(color: kGreen))
              else ...[
                if (task.canAccept)
                  FilledButton.icon(
                    onPressed: () => _act(task, 'accept'),
                    icon: const Icon(Icons.check_rounded, size: 18),
                    label: const Text('Terima Trip'),
                  ),
                if (task.canComplete)
                  FilledButton.icon(
                    onPressed: () => _act(task, 'complete'),
                    icon: const Icon(Icons.done_all_rounded, size: 18),
                    label: const Text('Selesaikan Trip'),
                  ),
                if (task.canRate)
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('Nilai perjalanan ini:',
                          style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kMuted)),
                      const SizedBox(height: 4),
                      Row(
                        children: [
                          for (var i = 1; i <= 5; i++)
                            InkWell(
                              borderRadius: BorderRadius.circular(999),
                              onTap: () => _act(task, 'rate', score: i),
                              child: const Padding(
                                padding: EdgeInsets.all(4),
                                child: Icon(Icons.star_border_rounded, size: 26, color: kGold),
                              ),
                            ),
                        ],
                      ),
                    ],
                  ),
                if (!task.canAccept && !task.canComplete && !task.canRate)
                  const Text('Hanya pemantauan — tidak ada aksi untuk peran Anda.',
                      style: TextStyle(fontSize: 11, color: kMuted)),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _infoRow(IconData icon, String label, String value) => Padding(
        padding: const EdgeInsets.only(bottom: 8),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, size: 16, color: kGreen),
            const SizedBox(width: 8),
            SizedBox(width: 52, child: Text(label, style: const TextStyle(fontSize: 11, color: kMuted))),
            Expanded(child: Text(value.isEmpty ? '-' : value, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: kInk))),
          ],
        ),
      );

  Widget _tinyChip(IconData icon, String label) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
        decoration: BoxDecoration(
          color: kSurface3,
          borderRadius: BorderRadius.circular(999),
        ),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          Icon(icon, size: 13, color: kDeep),
          const SizedBox(width: 4),
          Text(label, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: kDeep)),
        ]),
      );

  Widget _stageChip(String stage, String label) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
        decoration: BoxDecoration(color: _stageColor(stage), borderRadius: BorderRadius.circular(999)),
        child: Text(label, style: const TextStyle(color: Colors.white, fontSize: 9.5, fontWeight: FontWeight.w800)),
      );

  Color _stageColor(String stage) => switch (stage) {
        'waiting' => const Color(0xFFB58B2A),
        'enroute' => kDeep,
        'done' => kGreen,
        _ => kMuted,
      };

  @override
  Widget build(BuildContext context) {
    final polylines = <Polyline>[
      for (final task in _tasks)
        if (task.routePoints.length > 1)
          Polyline(
            points: task.routePoints.map((p) => LatLng(p[0], p[1])).toList(),
            color: _stageColor(task.stage).withValues(alpha: 0.85),
            strokeWidth: 5,
          ),
    ];
    final markers = <Marker>[
      for (final task in _tasks) ...[
        if (task.pickup.hasCoords)
          Marker(
            point: LatLng(task.pickup.lat!, task.pickup.lng!),
            width: 40,
            height: 40,
            child: GestureDetector(
              onTap: () => _showTaskSheet(task),
              child: const Icon(Icons.radio_button_checked_rounded, size: 34, color: kGreen,
                  shadows: [Shadow(blurRadius: 3, color: Colors.black54)]),
            ),
          ),
        if (task.dropoff.hasCoords)
          Marker(
            point: LatLng(task.dropoff.lat!, task.dropoff.lng!),
            width: 40,
            height: 40,
            child: GestureDetector(
              onTap: () => _showTaskSheet(task),
              child: const Icon(Icons.location_on_rounded, size: 36, color: Color(0xFFB3372A),
                  shadows: [Shadow(blurRadius: 3, color: Colors.black54)]),
            ),
          ),
        if (task.hasLiveDriver)
          Marker(
            point: LatLng(task.driver!.lat!, task.driver!.lng!),
            width: 40,
            height: 40,
            child: GestureDetector(
              onTap: () => _showTaskSheet(task),
              child: const CircleAvatar(
                backgroundColor: kGold,
                child: Icon(Icons.two_wheeler_rounded, size: 21, color: kDeep),
              ),
            ),
          ),
      ],
    ];

    return Column(
      children: [
        if (widget.showFilters) _filterPanel(),
        Expanded(
          child: Stack(
            children: [
              NamlahMapView(
                mapController: _mapController,
                initialCenter: _defaultCenter,
                initialZoom: 12.6,
                minZoom: 5,
                maxZoom: 19,
                children: [
                  if (polylines.isNotEmpty) PolylineLayer(polylines: polylines),
                  if (markers.isNotEmpty) MarkerLayer(markers: markers),
                ],
              ),
              Positioned(
                top: 10,
                right: 10,
                child: _busBadge(),
              ),
              Positioned(
                bottom: 10,
                right: 10,
                child: Material(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(999),
                  elevation: 3,
                  child: IconButton(
                    tooltip: 'Muat ulang peta',
                    onPressed: () => _load(),
                    icon: const Icon(Icons.refresh_rounded, size: 19, color: kDeep),
                  ),
                ),
              ),
              if (!_loading && _error == null && _tasks.isNotEmpty)
                Positioned(
                  bottom: 10,
                  left: 10,
                  child: Material(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(999),
                    elevation: 3,
                    child: TextButton.icon(
                      onPressed: _showTaskList,
                      icon: const Icon(Icons.format_list_bulleted_rounded, size: 17, color: kDeep),
                      label: Text('Daftar trip (${_tasks.length})',
                          style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kDeep)),
                    ),
                  ),
                ),
              if (!_loading && _error == null && _tasks.isNotEmpty && markers.isEmpty)
                Positioned(
                  top: 10,
                  left: 58,
                  right: 10,
                  child: Material(
                    color: const Color(0xFFFFF3E0),
                    borderRadius: BorderRadius.circular(10),
                    elevation: 2,
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                      child: Text(
                        '${_tasks.length} trip belum punya koordinat, jadi tidak ada pin. Ketuk “Daftar trip” untuk melihat dan mengerjakannya.',
                        style: const TextStyle(fontSize: 10, color: Color(0xFF7A4A00), height: 1.3),
                      ),
                    ),
                  ),
                ),
              if (_loading)
                const Positioned(
                  top: 10,
                  left: 10,
                  child: Material(
                    color: Colors.white,
                    shape: CircleBorder(),
                    elevation: 3,
                    child: Padding(
                      padding: EdgeInsets.all(7),
                      child: SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen)),
                    ),
                  ),
                ),
              if (!_loading && _error != null)
                Positioned(
                  left: 12,
                  right: 12,
                  top: 12,
                  child: Material(
                    color: kCream,
                    borderRadius: BorderRadius.circular(12),
                    elevation: 3,
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Row(
                        children: [
                          Expanded(child: Text(_error!, style: const TextStyle(fontSize: 11, color: kMuted))),
                          TextButton(onPressed: () => _load(), child: const Text('Coba lagi')),
                        ],
                      ),
                    ),
                  ),
                ),
              if (!_loading && _error == null && _tasks.isEmpty)
                Align(
                  child: Card(
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 12),
                      child: EmptyState(
                        icon: '🗺️',
                        title: widget.emptyTitle,
                        description: widget.emptyDescription,
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _filterPanel() {
    return Container(
      width: double.infinity,
      color: kSurface2,
      padding: const EdgeInsets.fromLTRB(12, 8, 8, 4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _chipRow(
            label: 'Jenis',
            items: const [
              ('', 'Semua'),
              ('ojek_lokal', 'Ojek'),
              ('kurir', 'Kurir'),
              ('jastip', 'Jastip'),
            ],
            value: _kind,
            onChanged: (value) {
              setState(() => _kind = value);
              _load();
            },
          ),
          _chipRow(
            label: 'Status',
            items: const [
              ('', 'Semua'),
              ('waiting', 'Menunggu'),
              ('enroute', 'Jalan'),
              ('done', 'Selesai'),
            ],
            value: _stage,
            onChanged: (value) {
              setState(() => _stage = value);
              _load();
            },
          ),
          _summaryRow(),
        ],
      ),
    );
  }

  Widget _summaryRow() {
    final counts = <String, int>{'waiting': 0, 'enroute': 0, 'done': 0};
    for (final task in _tasks) {
      counts[task.stage] = (counts[task.stage] ?? 0) + 1;
    }
    return Padding(
      padding: const EdgeInsets.fromLTRB(48, 2, 4, 4),
      child: Row(
        children: [
          _countChip('Menunggu', counts['waiting'] ?? 0, const Color(0xFFB58B2A)),
          const SizedBox(width: 6),
          _countChip('Jalan', counts['enroute'] ?? 0, kDeep),
          const SizedBox(width: 6),
          _countChip('Selesai', counts['done'] ?? 0, kGreen),
          const Spacer(),
          Text('${_tasks.length} trip', style: const TextStyle(fontSize: 10, color: kMuted)),
        ],
      ),
    );
  }

  Widget _countChip(String label, int count, Color color) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
        decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(999)),
        child: Text('$label $count',
            style: const TextStyle(fontSize: 9, fontWeight: FontWeight.w800, color: Colors.white)),
      );

  Widget _busBadge() {
    final (label, color) = switch (_busStatus) {
      TaskMapBusStatus.connected => ('LIVE', kGreen),
      TaskMapBusStatus.reconnecting => ('RECONNECTING', const Color(0xFFB58B2A)),
      TaskMapBusStatus.sessionExpired => ('LOGIN ULANG', const Color(0xFFB3372A)),
      TaskMapBusStatus.stopped => ('PAUSE', kMuted),
      TaskMapBusStatus.idle => ('CONNECTING', kMuted),
    };
    return Material(
      color: color,
      borderRadius: BorderRadius.circular(999),
      elevation: 2,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
        child: Text(label, style: const TextStyle(color: Colors.white, fontSize: 9, fontWeight: FontWeight.w900)),
      ),
    );
  }

  Widget _chipRow({
    required String label,
    required List<(String, String)> items,
    required String value,
    required ValueChanged<String> onChanged,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Row(
        children: [
          SizedBox(width: 48, child: Text(label, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: kMuted))),
          Expanded(
            child: SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(
                children: [
                  for (final (key, text) in items)
                    Padding(
                      padding: const EdgeInsets.only(right: 6),
                      child: ChoiceChip(
                        label: Text(text, style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: value == key ? kDeep : kInk)),
                        selected: value == key,
                        selectedColor: kGold,
                        backgroundColor: kSurface2,
                        visualDensity: VisualDensity.compact,
                        onSelected: (_) => onChanged(key),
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
}

const _kindLabel = <String, String>{
  'ojek_lokal': 'Ojek Lokal',
  'kurir': 'Kurir',
  'jastip': 'Jastip',
};
