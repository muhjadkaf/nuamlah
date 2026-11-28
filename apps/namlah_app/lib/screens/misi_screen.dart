import 'package:flutter/material.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/chatter_sheet.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import '../widgets/hero_banner.dart';
import '../widgets/activity_access_dialog.dart';
import '../widgets/template_action_dialog.dart';
import 'beranda_notifications_dialog.dart';

/// Misi Namlah — penugasan berbasis `roleCode`, terpisah dari Aktivitas.
///
/// Review real-time: ringkasan KPI, papan tiga status, riwayat/chatter,
/// dan notifikasi. Cache misi memakai key sendiri di `NamlahApi`.
class MisiScreen extends StatefulWidget {
  const MisiScreen({super.key});

  @override
  State<MisiScreen> createState() => _MisiScreenState();
}

enum _MisiStatus { akan, jalan, selesai }

_MisiStatus _statusOf(MissionTask task) {
  final text = '${task.stageName} ${task.stepCode} ${task.mobileStatus}'.toLowerCase();
  if (task.proofStatus == 'approved' ||
      text.contains('selesai') ||
      text.contains('done') ||
      text.contains('validasi') ||
      text.contains('laporan')) {
    return _MisiStatus.selesai;
  }
  if (text.contains('dalam_perjalanan') ||
      text.contains('pelaksanaan') ||
      text.contains('survey') ||
      text.contains('proses') ||
      task.proofStatus == 'pending' ||
      task.proofStatus == 'submitted') {
    return _MisiStatus.jalan;
  }
  return _MisiStatus.akan;
}

class _MisiScreenState extends State<MisiScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tab;
  final _banner = BannerCollapseController();
  List<MissionTask> _missions = const [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 3, vsync: this);
    _load(force: false);
  }

  @override
  void dispose() {
    _banner.dispose();
    _tab.dispose();
    super.dispose();
  }

  Future<void> _load({bool force = true}) async {
    setState(() {
      _loading = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    try {
      final rows = await api.fetchMissions(forceRefresh: force);
      if (!mounted) return;
      setState(() {
        _missions = rows;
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

  Future<void> _openDetail(MissionTask task) async {
    final api = context.read<ApiClient>();
    try {
      final detail = await api.fetchMissionDetail(task.id);
      if (!mounted || detail == null) return;
      setState(() {
        _missions = _missions.map((m) => m.id == detail.id ? detail : m).toList();
      });
    } catch (_) {
      // Detail opsional — daftar tetap memakai data dari cache/jaringan.
    }
    if (!mounted) return;
    final detailTask = _missions.firstWhere(
      (m) => m.id == task.id,
      orElse: () => task,
    );
    await showModalBottomSheet<void>(
      context: context,
      backgroundColor: kCream,
      isScrollControlled: true,
      showDragHandle: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(18, 6, 18, 20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text(
                'DETAIL MISI',
                style: TextStyle(
                  fontSize: 9,
                  fontWeight: FontWeight.w900,
                  letterSpacing: 1.2,
                  color: kMuted,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                detailTask.name,
                style: const TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w900,
                  color: kInk,
                ),
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 4,
                children: [
                  _Chip(label: 'Role: ${detailTask.roleCode.isEmpty ? "—" : detailTask.roleCode}'),
                  _Chip(label: 'Tahap: ${detailTask.stageName.isEmpty ? "—" : detailTask.stageName}'),
                  if (detailTask.templateCode.isNotEmpty)
                    _Chip(label: 'Template: ${detailTask.templateCode}'),
                ],
              ),
              const SizedBox(height: 14),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: () {
                        Navigator.of(ctx).pop();
                        showChatterSheet(
                          context,
                          model: 'project.task',
                          resId: detailTask.id,
                          title: 'Riwayat misi: ${detailTask.name}',
                        );
                      },
                      icon: const Icon(Icons.history_rounded, size: 16),
                      label: const Text('Riwayat'),
                      style: OutlinedButton.styleFrom(
                        foregroundColor: kDeep,
                        side: const BorderSide(color: kDeep),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: ElevatedButton.icon(
                      onPressed: () {
                        Navigator.of(ctx).pop();
                        showActivityAccessDialog(
                          context,
                          templateCode: detailTask.templateCode,
                          taskId: detailTask.id,
                          model: 'project.task',
                          resId: detailTask.id,
                        );
                      },
                      icon: const Icon(Icons.lock_open_rounded, size: 16),
                      label: const Text('Akses Data'),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: kDeep,
                        foregroundColor: kCream,
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _openNotifications() {
    showBerandaNotifications(context, (target, taskId) {
      if (target == 'tasks' || target == 'activities') {
        if (taskId != null) {
          final match = _missions.where((m) => m.id == taskId).toList();
          if (match.isNotEmpty) _openDetail(match.first);
        }
        return;
      }
      Navigator.of(context).maybePop();
    });
  }

  List<MissionTask> _inStatus(_MisiStatus status) =>
      _missions.where((m) => _statusOf(m) == status).toList();

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final identity = api.identity;
    final selesai = _inStatus(_MisiStatus.selesai).length;
    final jalan = _inStatus(_MisiStatus.jalan).length;
    final akan = _inStatus(_MisiStatus.akan).length;
    final butuhProof = _missions
        .where((m) => ['required', 'pending'].contains(m.proofStatus))
        .length;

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
                pageTitle: 'Misi Namlah',
                name: identity?.name ?? 'Semut',
                koloni: identity?.koloniCode ?? '',
                role: identity?.roleCode ?? '',
                semutId: identity?.semutId ?? '',
                onBack: () => Navigator.of(context).maybePop(),
                trailing: [
                  if (['ratu', 'admin']
                      .contains((identity?.roleCode ?? '').toLowerCase()))
                    HeroIconButton(
                      icon: Icons.fact_check_rounded,
                      onTap: () => showMisiTemplateActions(context),
                      tooltip: 'Aksi SOP misi',
                    ),
                  HeroIconButton(
                    icon: Icons.notifications_none_rounded,
                    onTap: _openNotifications,
                    tooltip: 'Notifikasi',
                  ),
                  HeroIconButton(
                    icon: Icons.refresh_rounded,
                    onTap: () => _load(),
                    tooltip: 'Muat ulang',
                  ),
                ],
                controls: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    _KpiRow(
                      total: _missions.length,
                      akan: akan,
                      jalan: jalan,
                      selesai: selesai,
                      butuhProof: butuhProof,
                    ),
                    Padding(
                      padding: const EdgeInsets.only(top: 10),
                      child: TabBar(
                        controller: _tab,
                        labelColor: kInk,
                        unselectedLabelColor: kMuted,
                        indicatorColor: kDeep,
                        isScrollable: true,
                        tabAlignment: TabAlignment.start,
                        tabs: [
                          Tab(text: 'Akan dilakukan ($akan)'),
                          Tab(text: 'Sedang berjalan ($jalan)'),
                          Tab(text: 'Selesai ($selesai)'),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              Expanded(
                child: _loading
                    ? const Center(
                        child: CircularProgressIndicator(color: kGreen),
                      )
                    : _error != null
                        ? EmptyState(
                            icon: '🛠',
                            title: 'Misi belum bisa dimuat',
                            description: _error!,
                            actionLabel: 'Muat ulang',
                            onAction: () => _load(),
                          )
                        : TabBarView(
                            controller: _tab,
                            children: [
                              _MisiList(
                                items: _inStatus(_MisiStatus.akan),
                                emptyLabel: 'Tidak ada misi yang akan dilakukan.',
                                onOpen: _openDetail,
                              ),
                              _MisiList(
                                items: _inStatus(_MisiStatus.jalan),
                                emptyLabel: 'Belum ada misi yang sedang berjalan.',
                                onOpen: _openDetail,
                              ),
                              _MisiList(
                                items: _inStatus(_MisiStatus.selesai),
                                emptyLabel: 'Belum ada misi selesai.',
                                onOpen: _openDetail,
                              ),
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

class _KpiRow extends StatelessWidget {
  final int total;
  final int akan;
  final int jalan;
  final int selesai;
  final int butuhProof;

  const _KpiRow({
    required this.total,
    required this.akan,
    required this.jalan,
    required this.selesai,
    required this.butuhProof,
  });

  @override
  Widget build(BuildContext context) {
    final items = [
      ('Total', '$total', Icons.flag_rounded),
      ('Akan', '$akan', Icons.schedule_rounded),
      ('Jalan', '$jalan', Icons.autorenew_rounded),
      ('Selesai', '$selesai', Icons.check_circle_rounded),
      ('Proof', '$butuhProof', Icons.fact_check_rounded),
    ];
    return SizedBox(
      height: 68,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        itemCount: items.length,
        separatorBuilder: (_, __) => const SizedBox(width: 8),
        itemBuilder: (context, index) {
          final (label, value, icon) = items[index];
          return Container(
            width: 96,
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
            decoration: BoxDecoration(
              color: kCream,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: kInk, width: 1.2),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Row(
                  children: [
                    Icon(icon, size: 14, color: kDeep),
                    const SizedBox(width: 4),
                    Text(label,
                        style: const TextStyle(fontSize: 11, color: kMuted)),
                  ],
                ),
                Text(value,
                    style: const TextStyle(
                        fontSize: 18, fontWeight: FontWeight.w700, color: kInk)),
              ],
            ),
          );
        },
      ),
    );
  }
}

class _MisiList extends StatelessWidget {
  final List<MissionTask> items;
  final String emptyLabel;
  final void Function(MissionTask) onOpen;

  const _MisiList({
    required this.items,
    required this.emptyLabel,
    required this.onOpen,
  });

  @override
  Widget build(BuildContext context) {
    if (items.isEmpty) {
      return EmptyState(
        icon: '🐜',
        title: 'Belum ada misi',
        description: emptyLabel,
      );
    }
    return ListView.separated(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      itemCount: items.length,
      separatorBuilder: (_, __) => const SizedBox(height: 10),
      itemBuilder: (context, index) {
        final task = items[index];
        final proof = task.proofStatus;
        return InkWell(
          onTap: () => onOpen(task),
          borderRadius: BorderRadius.circular(14),
          child: Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: kInk, width: 1.2),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        task.name,
                        style: const TextStyle(
                            fontSize: 15, fontWeight: FontWeight.w700, color: kInk),
                      ),
                    ),
                    if (proof == 'required' || proof == 'pending')
                      Container(
                        padding: const EdgeInsets.symmetric(
                            horizontal: 8, vertical: 3),
                        decoration: BoxDecoration(
                          color: const Color(0xFFFFF4E0),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Text('Proof: $proof',
                            style: const TextStyle(fontSize: 11, color: kInk)),
                      ),
                  ],
                ),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  runSpacing: 4,
                  children: [
                    _Chip(label: 'Role: ${task.roleCode.isEmpty ? "—" : task.roleCode}'),
                    _Chip(label: 'Tahap: ${task.stageName.isEmpty ? "—" : task.stageName}'),
                    if (task.templateCode.isNotEmpty)
                      _Chip(label: 'Template: ${task.templateCode}'),
                  ],
                ),
                const SizedBox(height: 8),
                const Row(
                  children: [
                    Icon(Icons.history_rounded, size: 14, color: kMuted),
                    SizedBox(width: 4),
                    Text('Ketuk untuk riwayat & audit',
                        style: TextStyle(fontSize: 11, color: kMuted)),
                  ],
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}

class _Chip extends StatelessWidget {
  final String label;

  const _Chip({required this.label});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: const Color(0xFFF2F7F0),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Text(label, style: const TextStyle(fontSize: 11, color: kInk)),
    );
  }
}
