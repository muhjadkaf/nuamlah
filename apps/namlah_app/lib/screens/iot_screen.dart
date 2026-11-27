import 'dart:async';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import '../widgets/hero_banner.dart';
import '../widgets/selection_field.dart';
import 'create_koloni_screen.dart';

// Pemilih berkas dart:html hanya dipakai di web. Helper tidak boleh dibuat di
// file lain, jadi library ini mengimpor dirinya sendiri sebagai fallback.
// ignore: avoid_web_libraries_in_flutter, deprecated_member_use
import 'iot_screen.dart' if (dart.library.html) 'dart:html' as webfile;

class FileUploadInputElement {
  String accept = '';
  bool multiple = false;
  List<dynamic>? files;
  Stream<dynamic> get onChange => const Stream<dynamic>.empty();
  void click() {}
  void remove() {}
}

class FileReader {
  Stream<dynamic> get onLoadEnd => const Stream<dynamic>.empty();
  Object? get result => null;
  void readAsDataUrl(dynamic blob) {}
}

final dynamic document = null;

typedef _PickedFile = ({String name, String base64});

Future<_PickedFile?> _pickWebFile(String accept) async {
  if (!kIsWeb) return null;
  final input = webfile.FileUploadInputElement()..accept = accept;
  final done = Completer<_PickedFile?>();
  StreamSubscription<dynamic>? readerSub;
  final subscription = input.onChange.listen((_) {
    final files = input.files;
    if (files == null || files.isEmpty) {
      if (!done.isCompleted) done.complete(null);
      return;
    }
    final file = files.first;
    final reader = webfile.FileReader();
    readerSub = reader.onLoadEnd.listen((_) {
      final uri = reader.result as String? ?? '';
      final comma = uri.indexOf(',');
      final data = comma >= 0 ? uri.substring(comma + 1) : uri;
      if (!done.isCompleted) done.complete((name: '${file.name}', base64: data));
    });
    reader.readAsDataUrl(file);
  });
  webfile.document.body?.append(input);
  input.click();
  final picked = await done.future;
  await subscription.cancel();
  await readerSub?.cancel();
  input.remove();
  return picked;
}

// Dua method API sempat punya dua bentuk signature (posisional/bernama).
// Pemanggilan dinamis menerima keduanya tanpa mengubah shared package.
Future<String?> _setCameraStatus(ApiClient api, int id, String status) async {
  try {
    return await (api as dynamic).setIotCameraStatus(id, status) as String?;
  } on NoSuchMethodError {
    return await (api as dynamic).setIotCameraStatus(id, status: status) as String?;
  }
}

Future<String?> _uploadCameraSnapshot(ApiClient api, int id, String imageBase64) async {
  try {
    return await (api as dynamic).uploadIotCameraSnapshot(id, imageBase64) as String?;
  } on NoSuchMethodError {
    return await (api as dynamic).uploadIotCameraSnapshot(id, imageBase64: imageBase64) as String?;
  }
}

/// CCTV Kios — daftar kios & kamera koloni (`/api/iot/*`).
/// Monitoring dipakai semua anggota; tab Kelola Kios hanya ratu/admin.
class IotScreen extends StatefulWidget {
  const IotScreen({super.key});

  @override
  State<IotScreen> createState() => _IotScreenState();
}

class _IotScreenState extends State<IotScreen> with SingleTickerProviderStateMixin {
  final _banner = BannerCollapseController();
  final _search = TextEditingController();
  late final TabController _tabs = TabController(length: 2, vsync: this);
  IotSitePage _page = const IotSitePage(sites: []);
  bool _loading = true;
  String? _error;

  bool get _canManage {
    final role = context.read<ApiClient>().identity?.roleCode?.toLowerCase() ?? '';
    return role == 'admin' || role == 'ratu';
  }

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _banner.dispose();
    _search.dispose();
    _tabs.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final page = await context.read<ApiClient>().fetchIotSites(q: _search.text.trim());
      if (!mounted) return;
      setState(() {
        _page = page;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = friendlyError(e);
      });
    }
  }

  Widget _buildMonitoring() {
    final scope = _page.scope == 'all'
        ? 'Semua koloni'
        : (_page.scope.isEmpty ? 'Koloni saya' : 'Koloni ${_page.scope}');
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 10, 12, 4),
          child: TextField(
            controller: _search,
            textInputAction: TextInputAction.search,
            onSubmitted: (_) => _load(),
            decoration: InputDecoration(
              hintText: 'Cari nama kios atau alamat…',
              prefixIcon: const Icon(Icons.search_rounded, size: 18),
              suffixIcon: IconButton(
                icon: const Icon(Icons.arrow_circle_right_rounded),
                tooltip: 'Cari',
                onPressed: _load,
              ),
              isDense: true,
            ),
          ),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 4),
          child: Align(
            alignment: Alignment.centerLeft,
            child: Text('$scope · ${_page.total} kios', style: const TextStyle(fontSize: 11, color: kMuted)),
          ),
        ),
        Expanded(
          child: Scaffold(
            body: _loading
                ? const Center(child: CircularProgressIndicator(color: kGreen))
                : _error != null
                    ? Center(
                        child: Padding(
                          padding: const EdgeInsets.all(24),
                          child: Column(mainAxisSize: MainAxisSize.min, children: [
                            const Icon(Icons.wifi_off_rounded, size: 40, color: kMuted),
                            const SizedBox(height: 10),
                            Text(_error!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted)),
                            const SizedBox(height: 10),
                            OutlinedButton(onPressed: _load, child: const Text('Coba lagi')),
                          ]),
                        ),
                      )
                    : _page.sites.isEmpty
                        ? const EmptyState(
                            icon: '📷',
                            title: 'Belum ada kios',
                            description: 'Kamera CCTV kios akan tampil di sini setelah didaftarkan.',
                          )
                        : RefreshIndicator(
                            onRefresh: _load,
                            color: kGreen,
                            child: ListView.separated(
                              padding: const EdgeInsets.fromLTRB(12, 8, 12, 30),
                              itemCount: _page.sites.length,
                              separatorBuilder: (_, __) => const SizedBox(height: 8),
                              itemBuilder: (context, i) {
                                final site = _page.sites[i];
                                return Card(
                                  child: ListTile(
                                    leading: CircleAvatar(
                                      backgroundColor: kGreen.withValues(alpha: 0.12),
                                      child: const Icon(Icons.videocam_rounded, color: kGreen, size: 20),
                                    ),
                                    title: Text(site.name, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                                    subtitle: Text(
                                      [site.address, site.koloniCode.isEmpty ? '' : 'Koloni ${site.koloniCode}']
                                          .where((s) => s.isNotEmpty)
                                          .join(' · '),
                                      style: const TextStyle(fontSize: 11, color: kMuted),
                                    ),
                                    trailing: Column(
                                      mainAxisAlignment: MainAxisAlignment.center,
                                      crossAxisAlignment: CrossAxisAlignment.end,
                                      children: [
                                        Text('${site.onlineCount}/${site.cameraCount} online',
                                            style: TextStyle(
                                              fontSize: 10.5,
                                              fontWeight: FontWeight.w700,
                                              color: site.onlineCount > 0 ? kGreen : kMuted,
                                            )),
                                        const Icon(Icons.chevron_right_rounded, size: 18, color: kMuted),
                                      ],
                                    ),
                                    onTap: () => Navigator.of(context).push(
                                      MaterialPageRoute(builder: (_) => IotCameraScreen(site: site)),
                                    ),
                                  ),
                                );
                              },
                            ),
                          ),
          ),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final canManage = _canManage;
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'CCTV Kios',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(icon: Icons.refresh_rounded, onTap: _load, tooltip: 'Muat ulang'),
              if (canManage)
                HeroIconButton(
                  icon: Icons.admin_panel_settings_rounded,
                  onTap: () => _tabs.animateTo(1),
                  tooltip: 'Kelola Kios',
                ),
            ],
          ),
          if (canManage)
            Padding(
              padding: const EdgeInsets.fromLTRB(12, 6, 12, 2),
              child: TabBar(
                controller: _tabs,
                labelColor: kGreen,
                unselectedLabelColor: kMuted,
                indicatorColor: kGold,
                labelStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800),
                tabs: const [
                  Tab(icon: Icon(Icons.dashboard_rounded, size: 18), text: 'Monitoring'),
                  Tab(icon: Icon(Icons.settings_rounded, size: 18), text: 'Kelola Kios'),
                ],
              ),
            ),
          Expanded(
            child: canManage
                ? TabBarView(controller: _tabs, children: [_buildMonitoring(), const _IotManageScreen()])
                : _buildMonitoring(),
          ),
        ],
      ),
    );
  }
}

/// Grid kamera satu kios. Snapshot diambil lewat Dio agar cookie sesi ikut
/// juga di mobile (bukan hanya di web same-origin).
class IotCameraScreen extends StatefulWidget {
  const IotCameraScreen({super.key, required this.site});

  final IotSite site;

  @override
  State<IotCameraScreen> createState() => _IotCameraScreenState();
}

class _IotCameraScreenState extends State<IotCameraScreen> {
  final _banner = BannerCollapseController();
  final _snapshots = <int, Uint8List>{};
  List<IotCamera> _cameras = const [];
  bool _loading = true;
  String? _error;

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

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final page = await context.read<ApiClient>().fetchIotCameras(widget.site.id);
      if (!mounted) return;
      setState(() {
        _cameras = page.cameras;
        _loading = false;
      });
      for (final cam in page.cameras.where((c) => c.hasSnapshot)) {
        await _loadSnapshot(cam);
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = friendlyError(e);
      });
    }
  }

  Future<void> _loadSnapshot(IotCamera cam) async {
    if (_snapshots.containsKey(cam.id)) return;
    try {
      final api = context.read<ApiClient>();
      final res = await api.dio.get<List<int>>(
        api.iotSnapshotUrl(cam.id),
        options: Options(responseType: ResponseType.bytes),
      );
      if (!mounted || res.data == null) return;
      setState(() => _snapshots[cam.id] = Uint8List.fromList(res.data!));
    } catch (_) {
      // Snapshot opsional — grid tetap tampil dengan ikon status.
    }
  }

  Future<void> _openStream(IotCamera cam) async {
    final uri = Uri.tryParse(cam.streamUrl);
    if (uri == null) return;
    try {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Stream tidak bisa dibuka di perangkat ini.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: widget.site.name,
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(icon: Icons.refresh_rounded, onTap: _load, tooltip: 'Muat ulang'),
            ],
          ),
          Expanded(
            child: Scaffold(
              body: _loading
                  ? const Center(child: CircularProgressIndicator(color: kGreen))
                  : _error != null
                      ? Center(
                          child: Padding(
                            padding: const EdgeInsets.all(24),
                            child: Column(mainAxisSize: MainAxisSize.min, children: [
                              const Icon(Icons.wifi_off_rounded, size: 40, color: kMuted),
                              const SizedBox(height: 10),
                              Text(_error!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted)),
                              const SizedBox(height: 10),
                              OutlinedButton(onPressed: _load, child: const Text('Coba lagi')),
                            ]),
                          ),
                        )
                      : _cameras.isEmpty
                          ? const EmptyState(
                              icon: '📷',
                              title: 'Belum ada kamera aktif',
                              description: 'Kamera akan tampil setelah didaftarkan di backend Odoo.',
                            )
                          : RefreshIndicator(
                              onRefresh: _load,
                              color: kGreen,
                              child: GridView.builder(
                                padding: const EdgeInsets.fromLTRB(12, 12, 12, 30),
                                gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                                  crossAxisCount: 2,
                                  mainAxisSpacing: 10,
                                  crossAxisSpacing: 10,
                                  childAspectRatio: 0.92,
                                ),
                                itemCount: _cameras.length,
                                itemBuilder: (context, i) {
                                  final cam = _cameras[i];
                                  final bytes = _snapshots[cam.id];
                                  return Card(
                                    clipBehavior: Clip.antiAlias,
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.stretch,
                                      children: [
                                        Expanded(
                                          child: bytes != null
                                              ? Image.memory(bytes, fit: BoxFit.cover, gaplessPlayback: true)
                                              : Container(
                                                  color: kGreen.withValues(alpha: 0.07),
                                                  child: const Icon(Icons.videocam_off_rounded, size: 34, color: kMuted),
                                                ),
                                        ),
                                        Padding(
                                          padding: const EdgeInsets.fromLTRB(8, 6, 8, 8),
                                          child: Column(
                                            crossAxisAlignment: CrossAxisAlignment.start,
                                            children: [
                                              Text(cam.name, maxLines: 1, overflow: TextOverflow.ellipsis,
                                                  style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800)),
                                              const SizedBox(height: 2),
                                              Row(
                                                children: [
                                                  Icon(Icons.circle, size: 8, color: cam.isOnline ? kGreen : kMuted),
                                                  const SizedBox(width: 4),
                                                  Text(cam.statusLabel, style: TextStyle(fontSize: 9.5, color: cam.isOnline ? kGreen : kMuted)),
                                                  if (cam.lastSeen.isNotEmpty) ...[
                                                    const Spacer(),
                                                    Text(cam.lastSeen, style: const TextStyle(fontSize: 9, color: kMuted)),
                                                  ],
                                                ],
                                              ),
                                              if (cam.canStream)
                                                Align(
                                                  alignment: Alignment.centerRight,
                                                  child: TextButton.icon(
                                                    onPressed: () => _openStream(cam),
                                                    icon: const Icon(Icons.play_arrow_rounded, size: 15),
                                                    label: const Text('Live', style: TextStyle(fontSize: 10)),
                                                  ),
                                                ),
                                            ],
                                          ),
                                        ),
                                      ],
                                    ),
                                  );
                                },
                              ),
                            ),
            ),
          ),
        ],
      ),
    );
  }
}

// =============================================================== kelola kios

class _IotManageScreen extends StatefulWidget {
  const _IotManageScreen();

  @override
  State<_IotManageScreen> createState() => _IotManageScreenState();
}

class _IotManageScreenState extends State<_IotManageScreen> {
  final _search = TextEditingController();
  List<IotSite> _sites = const [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  void _snack(String message, {bool ok = false}) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message, style: TextStyle(color: ok ? kGreen : kInk, fontWeight: FontWeight.w700))),
    );
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final page = await context.read<ApiClient>().fetchIotSites(q: _search.text.trim(), limit: 100);
      if (!mounted) return;
      setState(() {
        _sites = page.sites;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = friendlyError(e);
        _loading = false;
      });
    }
  }

  Future<bool> _confirm(String title, String message) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(title),
        content: Text(message),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(false), child: const Text('Batal')),
          FilledButton(onPressed: () => Navigator.of(ctx).pop(true), child: const Text('Ya, lanjutkan')),
        ],
      ),
    );
    return ok == true;
  }

  Future<void> _showSiteForm({IotSite? site}) async {
    final api = context.read<ApiClient>();
    final saved = await showDialog<bool>(
      context: context,
      builder: (_) => _IotSiteFormDialog(
        site: site,
        onSave: (name, koloniCode, address, note, sequence, active) async {
          if (site == null) {
            return api.createIotSite(
              name: name,
              koloniCode: koloniCode,
              address: address,
              note: note,
              sequence: sequence,
              active: active ?? true,
            );
          }
          final error = await api.updateIotSite(
            site.id,
            name: name,
            koloniCode: koloniCode,
            address: address,
            note: note,
            sequence: sequence,
            active: active,
          );
          return (ok: error == null, error: error, id: site.id);
        },
      ),
    );
    if (saved == true && mounted) {
      _snack('Kios tersimpan.', ok: true);
      await _load();
    }
  }

  Future<void> _deleteSite(IotSite site) async {
    final api = context.read<ApiClient>();
    if (!await _confirm('Hapus kios?', '"${site.name}" dan kamera di dalamnya akan dihapus.')) return;
    String? error;
    try {
      error = await api.deleteIotSite(site.id);
    } catch (e) {
      error = friendlyError(e);
    }
    if (!mounted) return;
    _snack(error ?? 'Kios dihapus.', ok: error == null);
    if (error == null) await _load();
  }

  Future<void> _openCameras(IotSite site) async {
    await Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => _IotCameraManageScreen(site: site)),
    );
    if (mounted) await _load();
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 10, 12, 4),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _search,
                  textInputAction: TextInputAction.search,
                  onSubmitted: (_) => _load(),
                  decoration: InputDecoration(
                    hintText: 'Cari kios…',
                    prefixIcon: const Icon(Icons.search_rounded, size: 18),
                    isDense: true,
                  ),
                ),
              ),
              const SizedBox(width: 8),
              IconButton(icon: const Icon(Icons.refresh_rounded), tooltip: 'Muat ulang', onPressed: _load),
              FilledButton.icon(
                onPressed: () => _showSiteForm(),
                icon: const Icon(Icons.add_rounded, size: 17),
                label: const Text('Kios', style: TextStyle(fontSize: 11.5)),
              ),
            ],
          ),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 4),
          child: Align(
            alignment: Alignment.centerLeft,
            child: Text('KELOLA KIOS · ${_sites.length} kios',
                style: const TextStyle(fontSize: 10.5, color: kMuted, fontWeight: FontWeight.w700)),
          ),
        ),
        Expanded(
          child: _loading
              ? const Center(child: CircularProgressIndicator(color: kGreen))
              : _error != null
                  ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Column(mainAxisSize: MainAxisSize.min, children: [
                      const Icon(Icons.wifi_off_rounded, size: 36, color: kMuted),
                      const SizedBox(height: 8),
                      Text(_error!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted)),
                      const SizedBox(height: 8),
                      OutlinedButton(onPressed: _load, child: const Text('Coba lagi')),
                    ])))
                  : _sites.isEmpty
                      ? const EmptyState(icon: '🏪', title: 'Belum ada kios', description: 'Tambah kios lalu daftarkan kameranya.')
                      : RefreshIndicator(
                          onRefresh: _load,
                          color: kGreen,
                          child: ListView.separated(
                            padding: const EdgeInsets.fromLTRB(12, 4, 12, 30),
                            itemCount: _sites.length,
                            separatorBuilder: (_, __) => const SizedBox(height: 8),
                            itemBuilder: (context, i) {
                              final site = _sites[i];
                              return Card(
                                child: ListTile(
                                  leading: CircleAvatar(
                                    backgroundColor: kGreen.withValues(alpha: 0.1),
                                    child: const Icon(Icons.storefront_rounded, color: kGreen, size: 19),
                                  ),
                                  title: Text(site.name, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                                  subtitle: Text(
                                    [site.address, site.koloniCode.isEmpty ? '' : 'Koloni ${site.koloniCode}', '${site.cameraCount} kamera']
                                        .where((s) => s.isNotEmpty)
                                        .join(' · '),
                                    style: const TextStyle(fontSize: 10.5, color: kMuted),
                                  ),
                                  onTap: () => _openCameras(site),
                                  trailing: PopupMenuButton<String>(
                                    onSelected: (value) {
                                      if (value == 'cameras') _openCameras(site);
                                      if (value == 'edit') _showSiteForm(site: site);
                                      if (value == 'delete') _deleteSite(site);
                                    },
                                    itemBuilder: (_) => const [
                                      PopupMenuItem(value: 'cameras', child: Text('Kelola kamera')),
                                      PopupMenuItem(value: 'edit', child: Text('Ubah kios')),
                                      PopupMenuItem(value: 'delete', child: Text('Hapus')),
                                    ],
                                  ),
                                ),
                              );
                            },
                          ),
                        ),
        ),
      ],
    );
  }
}

class _IotCameraManageScreen extends StatefulWidget {
  const _IotCameraManageScreen({required this.site});

  final IotSite site;

  @override
  State<_IotCameraManageScreen> createState() => _IotCameraManageScreenState();
}

class _IotCameraManageScreenState extends State<_IotCameraManageScreen> {
  final _banner = BannerCollapseController();
  final _snapshots = <int, Uint8List>{};
  List<IotCamera> _cameras = const [];
  bool _loading = true;
  String? _error;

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

  void _snack(String message, {bool ok = false}) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message, style: TextStyle(color: ok ? kGreen : kInk, fontWeight: FontWeight.w700))),
    );
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final page = await context.read<ApiClient>().fetchIotCameras(widget.site.id);
      if (!mounted) return;
      setState(() {
        _cameras = page.cameras;
        _loading = false;
      });
      for (final cam in page.cameras.where((c) => c.hasSnapshot)) {
        await _loadSnapshot(cam);
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = friendlyError(e);
        _loading = false;
      });
    }
  }

  Future<void> _loadSnapshot(IotCamera cam) async {
    if (_snapshots.containsKey(cam.id)) return;
    try {
      final api = context.read<ApiClient>();
      final res = await api.dio.get<List<int>>(
        api.iotSnapshotUrl(cam.id),
        options: Options(responseType: ResponseType.bytes),
      );
      if (!mounted || res.data == null) return;
      setState(() => _snapshots[cam.id] = Uint8List.fromList(res.data!));
    } catch (_) {
      // Snapshot opsional.
    }
  }

  List<DropdownMenuItem<String>> _statusItems(String current) {
    const values = ['online', 'offline', 'maintenance'];
    final items = values
        .map((v) => DropdownMenuItem(value: v, child: Text(v[0].toUpperCase() + v.substring(1),
            style: const TextStyle(fontSize: 10.5))))
        .toList();
    if (!values.contains(current)) {
      items.add(DropdownMenuItem(value: current, child: Text(current, style: const TextStyle(fontSize: 10.5))));
    }
    return items;
  }

  Future<bool> _confirm(String title, String message) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(title),
        content: Text(message),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(false), child: const Text('Batal')),
          FilledButton(onPressed: () => Navigator.of(ctx).pop(true), child: const Text('Ya, lanjutkan')),
        ],
      ),
    );
    return ok == true;
  }

  Future<void> _showCameraForm({IotCamera? camera}) async {
    final api = context.read<ApiClient>();
    final saved = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      backgroundColor: kCream,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
      builder: (_) => _IotCameraFormSheet(api: api, siteId: widget.site.id, camera: camera),
    );
    if (saved == true && mounted) {
      _snack('Kamera tersimpan.', ok: true);
      await _load();
    }
  }

  Future<void> _setStatus(IotCamera cam, String status) async {
    final api = context.read<ApiClient>();
    String? error;
    try {
      error = await _setCameraStatus(api, cam.id, status);
    } catch (e) {
      error = friendlyError(e);
    }
    if (!mounted) return;
    _snack(error ?? 'Status kamera diperbarui.', ok: error == null);
    if (error == null) await _load();
  }

  Future<void> _heartbeat(IotCamera cam) async {
    final api = context.read<ApiClient>();
    String? error;
    try {
      error = await api.iotCameraHeartbeat(cam.id);
    } catch (e) {
      error = friendlyError(e);
    }
    if (!mounted) return;
    _snack(error ?? 'Heartbeat terkirim.', ok: error == null);
    if (error == null) await _load();
  }

  Future<void> _uploadSnapshot(IotCamera cam) async {
    if (!kIsWeb) {
      _snack('Unggah snapshot hanya tersedia di versi web (browser).');
      return;
    }
    final picked = await _pickWebFile('.png,.jpg,.jpeg,.webp');
    if (!mounted || picked == null) return;
    final api = context.read<ApiClient>();
    String? error;
    try {
      error = await _uploadCameraSnapshot(api, cam.id, picked.base64);
    } catch (e) {
      error = friendlyError(e);
    }
    if (!mounted) return;
    _snack(error ?? 'Snapshot diunggah.', ok: error == null);
    if (error == null) {
      setState(() => _snapshots.remove(cam.id));
      await _load();
    }
  }

  Future<void> _deleteCamera(IotCamera cam) async {
    final api = context.read<ApiClient>();
    if (!await _confirm('Hapus kamera?', '"${cam.name}" akan dihapus dari kios ini.')) return;
    String? error;
    try {
      error = await api.deleteIotCamera(cam.id);
    } catch (e) {
      error = friendlyError(e);
    }
    if (!mounted) return;
    _snack(error ?? 'Kamera dihapus.', ok: error == null);
    if (error == null) await _load();
  }

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Kamera · ${widget.site.name}',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(icon: Icons.refresh_rounded, onTap: _load, tooltip: 'Muat ulang'),
            ],
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 8, 10, 4),
            child: Row(
              children: [
                const Expanded(child: Text('KELOLA KAMERA',
                    style: TextStyle(fontSize: 10, fontWeight: FontWeight.w900, letterSpacing: 1.3, color: kMuted))),
                FilledButton.icon(
                  onPressed: () => _showCameraForm(),
                  icon: const Icon(Icons.add_rounded, size: 17),
                  label: const Text('Kamera', style: TextStyle(fontSize: 11.5)),
                ),
              ],
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator(color: kGreen))
                : _error != null
                    ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Column(mainAxisSize: MainAxisSize.min, children: [
                        const Icon(Icons.wifi_off_rounded, size: 36, color: kMuted),
                        const SizedBox(height: 8),
                        Text(_error!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted)),
                        const SizedBox(height: 8),
                        OutlinedButton(onPressed: _load, child: const Text('Coba lagi')),
                      ])))
                    : _cameras.isEmpty
                        ? const EmptyState(icon: '📷', title: 'Belum ada kamera', description: 'Tambahkan kamera pertama untuk kios ini.')
                        : ListView.separated(
                            padding: const EdgeInsets.fromLTRB(12, 4, 12, 30),
                            itemCount: _cameras.length,
                            separatorBuilder: (_, __) => const SizedBox(height: 8),
                            itemBuilder: (context, i) {
                              final cam = _cameras[i];
                              final bytes = _snapshots[cam.id];
                              return Card(
                                child: Padding(
                                  padding: const EdgeInsets.all(10),
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.stretch,
                                    children: [
                                      Row(
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          ClipRRect(
                                            borderRadius: BorderRadius.circular(8),
                                            child: SizedBox(
                                              width: 66,
                                              height: 50,
                                              child: bytes != null
                                                  ? Image.memory(bytes, fit: BoxFit.cover, gaplessPlayback: true)
                                                  : Container(
                                                      color: kGreen.withValues(alpha: 0.08),
                                                      child: const Icon(Icons.videocam_off_rounded, color: kMuted, size: 22),
                                                    ),
                                            ),
                                          ),
                                          const SizedBox(width: 10),
                                          Expanded(
                                            child: Column(
                                              crossAxisAlignment: CrossAxisAlignment.start,
                                              children: [
                                                Text(cam.name, maxLines: 1, overflow: TextOverflow.ellipsis,
                                                    style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w800)),
                                                const SizedBox(height: 2),
                                                Text('${cam.streamType.toUpperCase()} · ${cam.statusLabel}',
                                                    style: TextStyle(fontSize: 10.5, color: cam.isOnline ? kGreen : kMuted)),
                                                if (cam.note.isNotEmpty)
                                                  Text(cam.note, maxLines: 1, overflow: TextOverflow.ellipsis,
                                                      style: const TextStyle(fontSize: 9.5, color: kMuted)),
                                              ],
                                            ),
                                          ),
                                          IconButton(
                                            icon: const Icon(Icons.edit_rounded, size: 17),
                                            tooltip: 'Ubah kamera',
                                            onPressed: () => _showCameraForm(camera: cam),
                                          ),
                                          IconButton(
                                            icon: const Icon(Icons.delete_outline_rounded, size: 17),
                                            tooltip: 'Hapus kamera',
                                            onPressed: () => _deleteCamera(cam),
                                          ),
                                        ],
                                      ),
                                      const SizedBox(height: 8),
                                      Row(
                                        children: [
                                          Expanded(
                                            child: DropdownButtonFormField<String>(
                                              initialValue: cam.status,
                                              isDense: true,
                                              decoration: const InputDecoration(labelText: 'Status', isDense: true),
                                              items: _statusItems(cam.status),
                                              onChanged: (v) {
                                                if (v != null && v != cam.status) _setStatus(cam, v);
                                              },
                                            ),
                                          ),
                                          const SizedBox(width: 6),
                                          IconButton(
                                            icon: const Icon(Icons.favorite_border_rounded, size: 18),
                                            tooltip: 'Heartbeat',
                                            onPressed: () => _heartbeat(cam),
                                          ),
                                          IconButton(
                                            icon: const Icon(Icons.camera_alt_outlined, size: 18),
                                            tooltip: 'Unggah snapshot',
                                            onPressed: () => _uploadSnapshot(cam),
                                          ),
                                        ],
                                      ),
                                    ],
                                  ),
                                ),
                              );
                            },
                          ),
          ),
        ],
      ),
    );
  }
}

class _IotSiteFormDialog extends StatefulWidget {
  const _IotSiteFormDialog({required this.onSave, this.site});

  final IotSite? site;
  final Future<({bool ok, String? error, int? id})> Function(
    String name,
    String? koloniCode,
    String? address,
    String? note,
    int sequence,
    bool? active,
  )
  onSave;

  @override
  State<_IotSiteFormDialog> createState() => _IotSiteFormDialogState();
}

class _IotSiteFormDialogState extends State<_IotSiteFormDialog> {
  late final TextEditingController _name = TextEditingController(text: widget.site?.name ?? '');
  late String _koloniCode = widget.site?.koloniCode ?? '';
  List<ColonyOption> _colonies = const [];
  late final TextEditingController _address = TextEditingController(text: widget.site?.address ?? '');
  late final TextEditingController _note = TextEditingController();
  late final TextEditingController _sequence = TextEditingController(text: '10');
  bool _active = true;
  bool _activeTouched = false;
  bool _saving = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadColonies();
  }

  @override
  void dispose() {
    _name.dispose();
    _address.dispose();
    _note.dispose();
    _sequence.dispose();
    super.dispose();
  }

  Future<void> _loadColonies() async {
    try {
      final page = await context.read<ApiClient>().fetchColonies(limit: 200);
      if (!mounted) return;
      setState(() => _colonies = page.colonies);
    } catch (_) {
      // Koloni terpilih tetap tersedia sebagai opsi tunggal.
    }
  }

  Future<String?> _createKoloni() async {
    final code = await Navigator.of(context).push<String>(
      MaterialPageRoute(
        builder: (_) => const CreateKoloniScreen(selectionMode: true),
      ),
    );
    if (code == null || !mounted) return code;
    setState(() {
      _koloniCode = code;
      _colonies = [
        ..._colonies.where((c) => c.koloniCode != code),
        ColonyOption(id: 0, name: code, koloniCode: code),
      ];
    });
    return code;
  }

  Future<void> _save() async {
    final name = _name.text.trim();
    if (name.isEmpty) {
      setState(() => _error = 'Nama kios wajib diisi.');
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    ({bool ok, String? error, int? id}) result = (
      ok: false,
      error: null,
      id: null,
    );
    try {
      result = await widget.onSave(
        name,
        _koloniCode.trim(),
        _address.text.trim(),
        _note.text.trim(),
        int.tryParse(_sequence.text.trim()) ?? 10,
        _activeTouched ? _active : null,
      );
    } catch (e) {
      result = (ok: false, error: friendlyError(e), id: null);
    }
    if (!mounted) return;
    setState(() => _saving = false);
    if (!result.ok) {
      setState(() => _error = result.error ?? 'Gagal menyimpan kios.');
      return;
    }
    Navigator.of(context).pop(true);
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(widget.site == null ? 'Tambah Kios' : 'Ubah Kios'),
      content: SingleChildScrollView(
        child: SizedBox(
          width: 340,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(controller: _name, autofocus: true, decoration: const InputDecoration(labelText: 'Nama kios *', isDense: true)),
              const SizedBox(height: 10),
              SelectionField<String>(
                label: 'Koloni',
                value: _koloniCode.isEmpty ? null : _koloniCode,
                options: [
                  for (final colony in _colonies)
                    SelectionOption<String>(
                      value: colony.koloniCode,
                      label: colony.name.isEmpty
                          ? colony.koloniCode
                          : '${colony.name} · ${colony.koloniCode}',
                    ),
                ],
                currentLabel: _koloniCode,
                createLabel: '+ Buat koloni baru',
                onChanged: (value) =>
                    setState(() => _koloniCode = value ?? ''),
                onCreate: _createKoloni,
              ),
              const SizedBox(height: 10),
              TextField(controller: _address, decoration: const InputDecoration(labelText: 'Alamat', isDense: true)),
              const SizedBox(height: 10),
              TextField(controller: _note, maxLines: 2, decoration: const InputDecoration(labelText: 'Catatan', isDense: true)),
              const SizedBox(height: 10),
              TextField(controller: _sequence, keyboardType: TextInputType.number,
                  decoration: const InputDecoration(labelText: 'Urutan', isDense: true)),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                dense: true,
                title: const Text('Aktif', style: TextStyle(fontSize: 12)),
                value: _active,
                onChanged: (v) => setState(() {
                  _active = v;
                  _activeTouched = true;
                }),
              ),
              if (_error != null) Text(_error!, style: const TextStyle(fontSize: 11, color: Colors.redAccent)),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.of(context).pop(false), child: const Text('Batal')),
        FilledButton(onPressed: _saving ? null : _save, child: const Text('Simpan')),
      ],
    );
  }
}

class _IotCameraFormSheet extends StatefulWidget {
  const _IotCameraFormSheet({required this.api, required this.siteId, this.camera});

  final ApiClient api;
  final int siteId;
  final IotCamera? camera;

  @override
  State<_IotCameraFormSheet> createState() => _IotCameraFormSheetState();
}

class _IotCameraFormSheetState extends State<_IotCameraFormSheet> {
  late final TextEditingController _name = TextEditingController(text: widget.camera?.name ?? '');
  late final TextEditingController _streamUrl = TextEditingController(text: widget.camera?.streamUrl ?? '');
  late final TextEditingController _note = TextEditingController(text: widget.camera?.note ?? '');
  late final TextEditingController _username = TextEditingController();
  late final TextEditingController _password = TextEditingController();
  late final TextEditingController _sequence = TextEditingController(text: '10');
  String _streamType = 'hls';
  String _status = 'offline';
  bool _sequenceTouched = false;
  String? _snapshotBase64;
  bool _saving = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    final type = widget.camera?.streamType ?? '';
    if (type.isNotEmpty) _streamType = type;
    final status = widget.camera?.status ?? '';
    if (status.isNotEmpty) _status = status;
  }

  @override
  void dispose() {
    _name.dispose();
    _streamUrl.dispose();
    _note.dispose();
    _username.dispose();
    _password.dispose();
    _sequence.dispose();
    super.dispose();
  }

  Widget _field(String label, TextEditingController controller, {bool obscure = false, int maxLines = 1}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: TextField(
        controller: controller,
        obscureText: obscure,
        maxLines: maxLines,
        decoration: InputDecoration(labelText: label, isDense: true),
      ),
    );
  }

  List<DropdownMenuItem<String>> _items(List<String> values, String current) {
    final items = values.map((v) => DropdownMenuItem(value: v, child: Text(v))).toList();
    if (!values.contains(current)) {
      items.add(DropdownMenuItem(value: current, child: Text(current)));
    }
    return items;
  }

  Future<void> _pickSnapshot() async {
    if (!kIsWeb) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Unggah snapshot hanya tersedia di versi web (browser).')),
        );
      }
      return;
    }
    final picked = await _pickWebFile('.png,.jpg,.jpeg,.webp');
    if (!mounted || picked == null) return;
    setState(() => _snapshotBase64 = picked.base64);
  }

  Future<void> _save() async {
    final name = _name.text.trim();
    final streamUrl = _streamUrl.text.trim();
    if (name.isEmpty || streamUrl.isEmpty) {
      setState(() => _error = 'Nama dan URL stream wajib diisi.');
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    final note = _note.text.trim();
    final username = _username.text.trim();
    final password = _password.text;
    final sequence = int.tryParse(_sequence.text.trim()) ?? 10;
    String? error;
    try {
      if (widget.camera == null) {
        error = await widget.api.createIotCamera(
          siteId: widget.siteId,
          name: name,
          streamUrl: streamUrl,
          streamType: _streamType,
          status: _status,
          sequence: sequence,
          note: note.isEmpty ? null : note,
          username: username.isEmpty ? null : username,
          password: password.isEmpty ? null : password,
          snapshotBase64: _snapshotBase64,
        );
      } else {
        error = await widget.api.updateIotCamera(
          widget.camera!.id,
          name: name,
          streamUrl: streamUrl,
          streamType: _streamType,
          status: _status,
          sequence: _sequenceTouched ? sequence : null,
          note: note.isEmpty ? null : note,
          username: username.isEmpty ? null : username,
          password: password.isEmpty ? null : password,
          snapshotBase64: _snapshotBase64,
        );
      }
    } catch (e) {
      error = friendlyError(e);
    }
    if (!mounted) return;
    setState(() => _saving = false);
    if (error != null) {
      setState(() => _error = error);
      return;
    }
    Navigator.of(context).pop(true);
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.fromLTRB(18, 14, 18, MediaQuery.of(context).viewInsets.bottom + 18),
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                const Icon(Icons.videocam_rounded, size: 20, color: kGreen),
                const SizedBox(width: 8),
                Expanded(child: Text(widget.camera == null ? 'Tambah Kamera' : 'Ubah Kamera',
                    style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: kInk))),
                IconButton(onPressed: () => Navigator.of(context).pop(false), icon: const Icon(Icons.close_rounded)),
              ],
            ),
            const SizedBox(height: 8),
            _field('Nama kamera *', _name),
            _field('URL stream *', _streamUrl),
            Row(
              children: [
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: DropdownButtonFormField<String>(
                      initialValue: _streamType,
                      isExpanded: true,
                      decoration: const InputDecoration(labelText: 'Tipe stream', isDense: true),
                      items: _items(['hls', 'mjpeg', 'webrtc', 'iframe'], _streamType),
                      onChanged: (v) => setState(() => _streamType = v ?? 'hls'),
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: DropdownButtonFormField<String>(
                      initialValue: _status,
                      isExpanded: true,
                      decoration: const InputDecoration(labelText: 'Status', isDense: true),
                      items: _items(['online', 'offline', 'maintenance'], _status),
                      onChanged: (v) => setState(() => _status = v ?? 'offline'),
                    ),
                  ),
                ),
              ],
            ),
            _field('Catatan', _note),
            TextField(
              controller: _sequence,
              keyboardType: TextInputType.number,
              onChanged: (_) => _sequenceTouched = true,
              decoration: const InputDecoration(labelText: 'Urutan', isDense: true),
            ),
            const SizedBox(height: 10),
            const Text('KREDENSIAL (opsional · tidak ditampilkan setelah disimpan)',
                style: TextStyle(fontSize: 10, fontWeight: FontWeight.w900, color: kMuted)),
            const SizedBox(height: 6),
            _field('Username kamera', _username),
            _field('Password kamera', _password, obscure: true),
            const Divider(height: 18),
            Row(
              children: [
                Expanded(child: Text(
                  _snapshotBase64 == null ? 'Snapshot: belum dipilih' : 'Snapshot: dipilih',
                  style: const TextStyle(fontSize: 11, color: kMuted),
                )),
                OutlinedButton.icon(
                  onPressed: _pickSnapshot,
                  icon: const Icon(Icons.image_rounded, size: 15),
                  label: const Text('Pilih snapshot', style: TextStyle(fontSize: 11)),
                ),
              ],
            ),
            if (!kIsWeb)
              const Padding(
                padding: EdgeInsets.only(top: 8),
                child: Text('Pemilihan snapshot hanya tersedia di aplikasi web.',
                    style: TextStyle(fontSize: 10.5, color: kMuted)),
              ),
            if (_error != null) ...[
              const SizedBox(height: 8),
              Text(_error!, style: const TextStyle(fontSize: 11, color: Colors.redAccent)),
            ],
            const SizedBox(height: 10),
            FilledButton.icon(
              onPressed: _saving ? null : _save,
              icon: _saving
                  ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.save_rounded, size: 17),
              label: const Text('Simpan kamera'),
            ),
          ],
        ),
      ),
    );
  }
}
