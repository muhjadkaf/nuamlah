import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';
import '../widgets/chatter_sheet.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import '../widgets/selection_field.dart';
import '../widgets/activity_access_dialog.dart';
import '../widgets/template_action_dialog.dart';
import 'create_koloni_screen.dart';
import 'koloni_admin_screen.dart';
import 'trip_route_screen.dart';

/// Aktivitas — papan Kanban tugas Odoo per koloni (baca, tarik horizontal)
/// + strip milestone eLearning koloni (bergabung / selesai / lulus kuis).
class AktivitasScreen extends StatefulWidget {
  const AktivitasScreen({super.key});

  @override
  State<AktivitasScreen> createState() => _AktivitasScreenState();
}

class _AktivitasScreenState extends State<AktivitasScreen> {
  List<KanbanPhase> _phases = const [];
  List<ElearningEvent> _learning = const [];
  bool _loading = true;
  String? _error;
  // Akun admin tidak terikat koloni — admin memilih koloni yang papan tugasnya ingin dilihat (pilihan hanya untuk sesi ini).
  String? _pickedKoloni;
  List<ColonyOption> _colonies = const [];
  bool _coloniesLoaded = false;
  bool _loadingColonies = false;
  String? _coloniesError;
  String _groupBy = 'stage';
  final _collapsedStages = <int>{};

  // Tab kedua: katalog template program kerja milik platform Sarang Semut.
  int _tab = 0;
  List<WorkTemplate> _templates = const [];
  bool _templateLoading = false;
  String? _templateError;
  int? _applyingTemplateId;
  int? _templateAssigneeId;

  void _toggleStage(int stageId) {
    setState(() {
      if (_collapsedStages.contains(stageId)) {
        _collapsedStages.remove(stageId);
      } else {
        _collapsedStages.add(stageId);
      }
    });
  }

  final _banner = BannerCollapseController();
  final _search = TextEditingController();
  final _searchFocus = FocusNode();
  String _filter = 'all';
  bool _tripOnly = false;

  static bool _matchStage(String name, String filter) {
    final n = name.trim().toLowerCase();
    if (filter == 'all') return true;
    if (filter == 'today') return n.contains('today') || n.contains('hari ini');
    if (filter == 'week') return n.contains('week') || n.contains('minggu');
    return n.contains('month') || n.contains('bulan');
  }

  static String _filterLabel(String filter) {
    switch (filter) {
      case 'today':
        return 'Hari Ini';
      case 'week':
        return 'Minggu Ini';
      case 'month':
        return 'Bulan Ini';
      default:
        return 'Semua';
    }
  }

  Widget _buildControls(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        HeroSearchField(
          controller: _search,
          focusNode: _searchFocus,
          hintText: 'Cari tugas, proyek, atau nama…',
        ),
        const SizedBox(height: 10),
        SizedBox(
          height: 34,
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            physics: const BouncingScrollPhysics(),
            child: Row(
              children: [
                for (final entry in const [
                  ('all', 'Semua'),
                  ('today', 'Hari Ini'),
                  ('week', 'Minggu Ini'),
                  ('month', 'Bulan Ini'),
                ])
                  HeroChip(
                    label: entry.$2,
                    active: _filter == entry.$1,
                    onTap: () => setState(() => _filter = entry.$1),
                  ),
                HeroChip(
                  label: 'Trip Ojék',
                  icon: Icons.two_wheeler_rounded,
                  active: _tripOnly,
                  onTap: () => setState(() => _tripOnly = !_tripOnly),
                ),
                Container(
                  width: 1.4,
                  height: 18,
                  margin: const EdgeInsets.only(left: 3, right: 10),
                  color: const Color(0x4D000000),
                ),
                HeroChip(
                  label: 'Tahap',
                  icon: Icons.view_kanban_rounded,
                  active: _groupBy == 'stage',
                  onTap: () => setState(() => _groupBy = 'stage'),
                ),
                HeroChip(
                  label: 'Proyek',
                  icon: Icons.workspaces_rounded,
                  active: _groupBy == 'project',
                  onTap: () => setState(() => _groupBy = 'project'),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  List<KanbanPhase> get _visiblePhases {
    final q = _search.text.trim().toLowerCase();
    bool matchQuery(KanbanTask t) {
      if (_tripOnly && !t.isTrip) return false;
      if (q.isEmpty) return true;
      return '${t.name} ${t.userNames.join(' ')} ${t.project} ${t.pickup} ${t.dropoff}'
          .toLowerCase()
          .contains(q);
    }

    final stageFiltered = _phases.where(
      (phase) => _matchStage(phase.name, _filter),
    );
    if (_groupBy == 'project') {
      final byProject = <String, List<KanbanTask>>{};
      for (final phase in stageFiltered) {
        for (final task in phase.tasks) {
          if (!matchQuery(task)) continue;
          byProject.putIfAbsent(task.project, () => []).add(task);
        }
      }
      final sorted = byProject.entries.toList()
        ..sort((a, b) => b.value.length.compareTo(a.value.length));
      return [
        for (var i = 0; i < sorted.length; i++)
          KanbanPhase(
            id: -(i + 1),
            name: sorted[i].key,
            tasks: sorted[i].value,
          ),
      ];
    }
    return stageFiltered.map((phase) {
      if (q.isEmpty && !_tripOnly) return phase;
      final filtered = phase.tasks.where(matchQuery).toList();
      return KanbanPhase(id: phase.id, name: phase.name, tasks: filtered);
    }).toList();
  }

  @override
  void dispose() {
    _banner.dispose();
    _search.removeListener(_onSearchChanged);
    _search.dispose();
    _searchFocus.dispose();
    super.dispose();
  }

  Widget _eLearningStrip() {
    return SizedBox(
      height: 108,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.fromLTRB(12, 8, 12, 4),
        itemCount: _learning.length,
        separatorBuilder: (_, __) => const SizedBox(width: 10),
        itemBuilder: (context, index) => _LearningCard(event: _learning[index]),
      ),
    );
  }

  void _onSearchChanged() {
    if (mounted) setState(() {});
  }

  @override
  void initState() {
    super.initState();
    _search.addListener(_onSearchChanged);
    _load();
  }

  String _effectiveKoloni(ApiClient api) =>
      _pickedKoloni ?? api.identity?.koloniCode?.trim() ?? '';

  Future<void> _openChatter(KanbanTask task) {
    return showChatterSheet(
      context,
      model: 'project.task',
      resId: task.id,
      title: task.name,
    );
  }

  Future<void> _setStage(KanbanTask task, String stageCode) async {
    final api = context.read<ApiClient>();
    final error = await api.setTaskStage(taskId: task.id, stageCode: stageCode);
    if (!mounted) return;
    if (error != null) {
      ScaffoldMessenger.maybeOf(
        context,
      )?.showSnackBar(SnackBar(content: Text(error)));
      return;
    }
    _load();
  }

  /// Hanya Ratu/admin yang boleh mengelola tugas (selain chip tahap & chatter).
  bool _canManage(ApiClient api) {
    final role = api.identity?.roleCode ?? '';
    return role == 'admin' || role == 'ratu';
  }

  Future<void> _showTaskEditor({KanbanTask? task, String? stage}) async {
    final api = context.read<ApiClient>();
    final deadline = task?.deadline ?? '';
    final saved = await showModalBottomSheet<bool>(
      context: context,
      backgroundColor: kCream,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        side: BorderSide(color: kInk, width: 2),
      ),
      builder: (_) => _TaskEditorSheet(
        isNew: task == null,
        initialTitle: task?.name ?? '',
        initialKoloni: task == null ? _effectiveKoloni(api) : '',
        initialStage: task?.stageKey ?? stage ?? '',
        initialDueDate: deadline.length >= 10
            ? deadline.substring(0, 10)
            : deadline,
        colonies: _colonies,
        onSave: (values) async {
          try {
            if (task == null) {
              final result = await api.createTask(
                title: values.title,
                koloniCode: values.koloniCode.isEmpty
                    ? null
                    : values.koloniCode,
                assigneePartnerId: values.assigneePartnerId,
                stageCode: values.stageCode.isEmpty ? null : values.stageCode,
                dueDate: values.dueDate.isEmpty ? null : values.dueDate,
                description: values.description.isEmpty
                    ? null
                    : values.description,
                kind: values.kind.isEmpty ? 'umum' : values.kind,
              );
              return result.ok ? null : (result.error ?? 'Tugas gagal dibuat.');
            }
            return await api.updateTask(
              task.id,
              title: values.title,
              assigneePartnerId: values.assigneePartnerId,
              stageCode: values.stageCode.isEmpty ? null : values.stageCode,
              dueDate: values.dueDate.isEmpty ? null : values.dueDate,
              description: values.description.isEmpty
                  ? null
                  : values.description,
            );
          } catch (e) {
            return friendlyError(e);
          }
        },
      ),
    );
    if (saved != true || !mounted) return;
    await _load();
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          task == null ? 'Tugas baru dibuat.' : 'Tugas diperbarui.',
        ),
      ),
    );
  }

  Future<void> _deleteTask(KanbanTask task) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        backgroundColor: kCream,
        title: const Text(
          'Hapus tugas?',
          style: TextStyle(color: kInk, fontWeight: FontWeight.w900),
        ),
        content: Text(
          'Tugas "${task.name}" akan dihapus. Tindakan ini tidak bisa dibatalkan.',
          style: const TextStyle(fontSize: 12, color: kMuted),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Batal'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            style: FilledButton.styleFrom(
              backgroundColor: const Color(0xFFB3372A),
              foregroundColor: Colors.white,
            ),
            child: const Text('Hapus'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    String? error;
    try {
      error = await context.read<ApiClient>().deleteTask(task.id);
    } catch (e) {
      error = friendlyError(e);
    }
    if (!mounted) return;
    if (error != null) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(error)));
      return;
    }
    await _load();
    if (!mounted) return;
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(const SnackBar(content: Text('Tugas dihapus.')));
  }

  Future<void> _loadColonies() async {
    if (_loadingColonies || _coloniesLoaded) return;
    final api = context.read<ApiClient>();
    setState(() {
      _loadingColonies = true;
      _coloniesError = null;
    });
    try {
      final page = await api.fetchColonies(limit: 200);
      if (!mounted) return;
      setState(() {
        _colonies = page.colonies;
        _coloniesLoaded = true;
        _loadingColonies = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _coloniesError = api.errorMessage(
          e,
          'Daftar koloni tidak dapat dimuat.',
        );
        _loadingColonies = false;
      });
    }
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final koloni = _effectiveKoloni(api);
    if (koloni.isEmpty) {
      // Admin tanpa koloni: tampilkan pemilih koloni, bukan papan (dan jangan panggil API dengan koloni kosong).
      await _loadColonies();
      if (!mounted) return;
      setState(() => _loading = false);
      return;
    }
    try {
      final results = await Future.wait([
        api.fetchKanban(koloni),
        api.fetchElearningMilestones(koloni),
      ]);
      if (!mounted) return;
      setState(() {
        _phases = results[0] as List<KanbanPhase>;
        _learning = results[1] as List<ElearningEvent>;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = api.errorMessage(
          e,
          'Kanban belum bisa dimuat. Periksa koneksi.',
        );
        _loading = false;
      });
    }
  }

  void _pickKoloni(String code) {
    setState(() => _pickedKoloni = code);
    _load();
  }

  void _changeKoloni() {
    setState(() {
      _pickedKoloni = null;
      _error = null;
    });
    _load();
  }

  Widget _buildKoloniPicker() {
    if (_loadingColonies) {
      return const Center(child: CircularProgressIndicator(color: kGreen));
    }
    if (_coloniesError != null) {
      return EmptyState(
        icon: '📡',
        title: 'Daftar koloni belum bisa dimuat',
        description: _coloniesError!,
        actionLabel: 'Coba lagi',
        onAction: () {
          setState(() {
            _coloniesLoaded = false;
            _coloniesError = null;
          });
          _load();
        },
      );
    }
    if (_colonies.isEmpty) {
      return EmptyState(
        icon: '🌱',
        title: 'Belum ada koloni',
        description: 'Tidak ada koloni yang bisa ditampilkan untuk akun ini.',
        actionLabel: 'Muat ulang',
        onAction: () {
          setState(() => _coloniesLoaded = false);
          _load();
        },
      );
    }
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(18, 14, 18, 6),
          child: Row(
            children: [
              const Icon(Icons.view_kanban_rounded, size: 15, color: kMuted),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  'Akun admin tidak terikat koloni — pilih papan yang ingin dilihat',
                  style: const TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 11.5,
                    color: kMuted,
                    height: 1.35,
                  ),
                ),
              ),
            ],
          ),
        ),
        Expanded(
          child: ListView.separated(
            padding: const EdgeInsets.fromLTRB(14, 2, 14, 120),
            itemCount: _colonies.length,
            separatorBuilder: (_, __) => const SizedBox(height: 8),
            itemBuilder: (context, index) {
              final c = _colonies[index];
              final initial = c.name.trim().isNotEmpty
                  ? c.name.trim()[0].toUpperCase()
                  : '?';
              return Material(
                color: const Color(0xFFFFFFFF),
                borderRadius: BorderRadius.circular(16),
                child: InkWell(
                  borderRadius: BorderRadius.circular(16),
                  onTap: () => _pickKoloni(c.koloniCode),
                  child: Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(color: const Color(0xFFE4E8DE)),
                    ),
                    child: Row(
                      children: [
                        CircleAvatar(
                          radius: 19,
                          backgroundColor: kDeep,
                          child: Text(
                            initial,
                            style: const TextStyle(
                              color: kGold,
                              fontWeight: FontWeight.w900,
                              fontSize: 15,
                            ),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                c.name.isNotEmpty ? c.name : c.koloniCode,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  fontSize: 12.5,
                                  fontWeight: FontWeight.w800,
                                  color: kInk,
                                ),
                              ),
                              const SizedBox(height: 2),
                              Text(
                                c.koloniCode,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  fontSize: 10,
                                  color: kMuted,
                                  fontFamily: 'monospace',
                                  letterSpacing: 0.3,
                                ),
                              ),
                            ],
                          ),
                        ),
                        const Icon(
                          Icons.chevron_right_rounded,
                          size: 20,
                          color: kMuted,
                        ),
                      ],
                    ),
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildContent() {
    if (_loading) {
      return const Center(child: CircularProgressIndicator(color: kGreen));
    }
    final api = context.read<ApiClient>();
    final canManage = _canManage(api);
    if (_effectiveKoloni(api).isEmpty) return _buildKoloniPicker();
    if (_error != null) {
      return EmptyState(
        icon: '🛠',
        title: 'Papan belum bisa dimuat',
        description: _error!,
        actionLabel: 'Muat ulang',
        onAction: _load,
      );
    }
    if (_phases.isEmpty) {
      return EmptyState(
        icon: '📦',
        title: 'Katalog masih kosong',
        description:
            'Belum ada project/tugas untuk koloni "${_effectiveKoloni(api)}". '
            'Hubungi Ratu Koloni agar project ditautkan.',
        actionLabel: 'Muat ulang',
        onAction: _load,
      );
    }

    final totalTasks = _visiblePhases.fold<int>(
      0,
      (sum, phase) => sum + phase.tasks.length,
    );

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(14, 8, 14, 0),
          child: Row(
            children: [
              const Icon(Icons.view_kanban_rounded, size: 14, color: kMuted),
              const SizedBox(width: 6),
              Text(
                '${_visiblePhases.length} ${_groupBy == 'project' ? 'proyek' : 'stage'} · $totalTasks tugas',
                style: const TextStyle(
                  fontWeight: FontWeight.w700,
                  fontSize: 11.5,
                  color: kMuted,
                ),
              ),
              if (_filter != 'all') ...[
                const SizedBox(width: 8),
                InkWell(
                  onTap: () => setState(() => _filter = 'all'),
                  borderRadius: BorderRadius.circular(8),
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 3,
                    ),
                    decoration: BoxDecoration(
                      color: const Color(0xFFEAF1EA),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          _filterLabel(_filter),
                          style: const TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w800,
                            color: kDeep,
                          ),
                        ),
                        const SizedBox(width: 4),
                        const Icon(Icons.close_rounded, size: 12, color: kDeep),
                      ],
                    ),
                  ),
                ),
              ],
              if (_pickedKoloni != null) ...[
                const Spacer(),
                InkWell(
                  onTap: _changeKoloni,
                  borderRadius: BorderRadius.circular(8),
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 4,
                    ),
                    decoration: BoxDecoration(
                      color: const Color(0xFFEAF1EA),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(
                          Icons.swap_horiz_rounded,
                          size: 13,
                          color: kDeep,
                        ),
                        const SizedBox(width: 5),
                        Text(
                          _pickedKoloni!,
                          style: const TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w800,
                            color: kDeep,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
              if (_learning.isNotEmpty) ...[
                const Spacer(),
                const Icon(Icons.school_rounded, size: 14, color: kMuted),
                const SizedBox(width: 6),
                Text(
                  '${_learning.length} belajar',
                  style: const TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 11.5,
                    color: kMuted,
                  ),
                ),
              ],
            ],
          ),
        ),
        if (_learning.isNotEmpty) _eLearningStrip(),
        Expanded(
          child: _visiblePhases.isEmpty
              ? const Center(child: Text('Tidak ada tugas yang cocok.'))
              : LayoutBuilder(
                  builder: (context, constraints) {
                    final screenWidth = MediaQuery.of(context).size.width;
                    final colWidth = screenWidth < 600
                        ? screenWidth * 0.85
                        : 380.0;
                    return ListView.builder(
                      scrollDirection: Axis.horizontal,
                      padding: const EdgeInsets.fromLTRB(12, 4, 12, 14),
                      itemCount: _visiblePhases.length,
                      itemBuilder: (context, index) {
                        final phase = _visiblePhases[index];
                        if (_collapsedStages.contains(phase.id)) {
                          return _CollapsedStageColumn(
                            phase: phase,
                            onToggle: () => _toggleStage(phase.id),
                          );
                        }
                        return Container(
                          width: colWidth,
                          margin: const EdgeInsets.only(right: 10),
                          decoration: BoxDecoration(
                            color: const Color(0xFFF2F5EE),
                            borderRadius: BorderRadius.circular(18),
                            border: Border.all(color: const Color(0xFFE4E8DE)),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              Padding(
                                padding: const EdgeInsets.fromLTRB(
                                  14,
                                  10,
                                  6,
                                  4,
                                ),
                                child: Row(
                                  children: [
                                    Expanded(
                                      child: Text(
                                        phase.name.toUpperCase(),
                                        maxLines: 1,
                                        overflow: TextOverflow.ellipsis,
                                        style: const TextStyle(
                                          fontWeight: FontWeight.w900,
                                          fontSize: 12,
                                          letterSpacing: 0.6,
                                          color: kDeep,
                                        ),
                                      ),
                                    ),
                                    Container(
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 8,
                                        vertical: 2,
                                      ),
                                      decoration: const BoxDecoration(
                                        color: kDeep,
                                        borderRadius: BorderRadius.all(
                                          Radius.circular(10),
                                        ),
                                      ),
                                      child: Text(
                                        '${phase.tasks.length}',
                                        style: const TextStyle(
                                          color: kGold,
                                          fontSize: 11,
                                          fontWeight: FontWeight.w900,
                                        ),
                                      ),
                                    ),
                                    IconButton(
                                      onPressed: () => _toggleStage(phase.id),
                                      tooltip: 'Lipat kolom',
                                      padding: EdgeInsets.zero,
                                      constraints: const BoxConstraints(
                                        minWidth: 34,
                                        minHeight: 34,
                                      ),
                                      icon: const Icon(
                                        Icons.unfold_less_rounded,
                                        size: 20,
                                        color: kDeep,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                              Expanded(
                                child: phase.tasks.isEmpty
                                    ? const Center(
                                        child: Text(
                                          '—',
                                          style: TextStyle(color: kMuted),
                                        ),
                                      )
                                    : ListView.separated(
                                        padding: const EdgeInsets.fromLTRB(
                                          10,
                                          2,
                                          10,
                                          10,
                                        ),
                                        itemCount: phase.tasks.length,
                                        separatorBuilder: (_, __) =>
                                            const SizedBox(height: 8),
                                        itemBuilder: (context, taskIndex) =>
                                            _TaskCard(
                                              task: phase.tasks[taskIndex],
                                              onChatter: _openChatter,
                                              onAccess: (t) =>
                                                  showActivityAccessDialog(
                                                context,
                                                taskId: t.id,
                                                model: 'project.task',
                                                resId: t.id,
                                              ),
                                              onSetStage: _setStage,
                                              onEdit: canManage
                                                  ? (t, s) => _showTaskEditor(
                                                      task: t,
                                                      stage: s,
                                                    )
                                                  : null,
                                              onDelete: canManage
                                                  ? _deleteTask
                                                  : null,
                                              stage: _groupBy == 'stage'
                                                  ? phase.name
                                                  : null,
                                              stageNames: _phases
                                                  .map((p) => p.name)
                                                  .toList(),
                                            ),
                                      ),
                              ),
                            ],
                          ),
                        );
                      },
                    );
                  },
                ),
        ),
      ],
    );
  }

  // ------------------------------------------------ template program kerja

  Widget _buildTemplateTabs() {
    Widget tab(int index, String label) {
      final active = _tab == index;
      return Expanded(
        child: InkWell(
          onTap: () {
            setState(() => _tab = index);
            if (index == 1 && _templates.isEmpty && !_templateLoading) {
              _loadTemplates();
            }
          },
          borderRadius: BorderRadius.circular(10),
          child: Container(
            padding: const EdgeInsets.symmetric(vertical: 10),
            decoration: BoxDecoration(
              color: active ? kDeep : Colors.transparent,
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: kInk, width: active ? 1.8 : 1),
            ),
            alignment: Alignment.center,
            child: Text(
              label,
              style: TextStyle(
                fontSize: 13,
                fontWeight: active ? FontWeight.w700 : FontWeight.w500,
                color: active ? kCream : kInk,
              ),
            ),
          ),
        ),
      );
    }

    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: Row(children: [
        tab(0, 'Kanban'),
        const SizedBox(width: 8),
        tab(1, 'Template program kerja'),
      ]),
    );
  }

  Future<void> _loadTemplates() async {
    setState(() {
      _templateLoading = true;
      _templateError = null;
    });
    final api = context.read<ApiClient>();
    try {
      final rows = await api.fetchWorkTemplates();
      if (!mounted) return;
      setState(() {
        _templates = rows;
        _templateLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _templateError = friendlyError(e);
        _templateLoading = false;
      });
    }
  }

  Future<void> _applyTemplate(WorkTemplate template) async {
    final api = context.read<ApiClient>();
    if (!_canManage(api)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Hanya Ratu/admin yang boleh memakai template.')),
      );
      return;
    }
    final koloniCode = _effectiveKoloni(api);
    final membersFuture = api.fetchKoloniMemberOptions(koloniCode: koloniCode);
    int? selectedAssignee = _templateAssigneeId;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDialogState) => AlertDialog(
          backgroundColor: kCream,
          title: Text('Pakai template ${template.templateCode}?'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  template.isMisi
                      ? 'Sistem akan membuat satu misi per role: ${template.roleCodes.join(", ")}.'
                      : 'Sistem akan membuat satu aktivitas untuk koloni ini.',
                ),
                if (template.requireActiveTask) ...[
                  const SizedBox(height: 8),
                  const Text(
                    'Template ini mewajibkan tugas aktif sebelum pelaksanaan lapangan.',
                    style: TextStyle(fontSize: 12, color: kDeep),
                  ),
                ],
                const SizedBox(height: 12),
                FutureBuilder<
                    List<({int partnerId, String name, String semutId, String role})>>(
                  future: membersFuture,
                  builder: (context, snapshot) {
                    final members = snapshot.data ?? const [];
                    return DropdownButtonFormField<int?>(
                      key: ValueKey(selectedAssignee),
                      initialValue: selectedAssignee,
                      isExpanded: true,
                      decoration: const InputDecoration(
                        labelText: 'Penerima tugas (opsional)',
                        helperText: 'Pilih kurir/kasir/anggota sesuai role template.',
                      ),
                      items: [
                        const DropdownMenuItem<int?>(
                          value: null,
                          child: Text('Tanpa penerima'),
                        ),
                        for (final member in members)
                          DropdownMenuItem<int?>(
                            value: member.partnerId,
                            child: Text(
                              member.name.isEmpty
                                  ? member.semutId
                                  : '${member.name} · ${member.role}',
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                      ],
                      onChanged: (value) =>
                          setDialogState(() => selectedAssignee = value),
                    );
                  },
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(false),
              child: const Text('Batal', style: TextStyle(color: kInk)),
            ),
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(true),
              child: const Text('Pakai', style: TextStyle(color: kDeep)),
            ),
          ],
        ),
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() => _templateAssigneeId = selectedAssignee);

    setState(() => _applyingTemplateId = template.id);
    try {
      final result = await api.applyWorkTemplate(
        templateId: template.id,
        koloniCode: koloniCode,
        assigneePartnerId: selectedAssignee,
        roleCodes: template.isMisi ? template.roleCodes : null,
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            result.ok
                ? '${result.tasks.length} tugas dibuat dari template ${template.templateCode}.'
                : (result.error ?? 'Template gagal dipakai.'),
          ),
        ),
      );
      if (result.ok) {
        await _load();
      }
    } finally {
      if (mounted) setState(() => _applyingTemplateId = null);
    }
  }

  Widget _buildTemplateTab() {
    final api = context.watch<ApiClient>();
    if (_templateLoading) {
      return const Center(child: CircularProgressIndicator(color: kGreen));
    }
    if (_templateError != null) {
      return EmptyState(
        icon: '🛠',
        title: 'Katalog template belum bisa dimuat',
        description: _templateError!,
        actionLabel: 'Muat ulang',
        onAction: _loadTemplates,
      );
    }
    if (_templates.isEmpty) {
      return EmptyState(
        icon: '📋',
        title: 'Belum ada template',
        description: 'Katalog template program kerja Sarang Semut kosong.',
        actionLabel: 'Muat ulang',
        onAction: _loadTemplates,
      );
    }
    return ListView.separated(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      itemCount: _templates.length,
      separatorBuilder: (_, __) => const SizedBox(height: 10),
      itemBuilder: (context, index) {
        final template = _templates[index];
        final applying = _applyingTemplateId == template.id;
        return Container(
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
                      template.name,
                      style: const TextStyle(
                          fontSize: 15, fontWeight: FontWeight.w700, color: kInk),
                    ),
                  ),
                  Container(
                    padding:
                        const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: template.isMisi
                          ? const Color(0xFFFFF4E0)
                          : const Color(0xFFEAF7EE),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(
                      template.isMisi ? 'Misi' : 'Aktivitas',
                      style: const TextStyle(fontSize: 11, color: kInk),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 4,
                children: [
                  Text('Kode: ${template.templateCode}',
                      style: const TextStyle(fontSize: 11, color: kMuted)),
                  Text('Menu: ${template.menuCode}',
                      style: const TextStyle(fontSize: 11, color: kMuted)),
                  if (template.sopVersion != null)
                    Text('SOP v${template.sopVersion}',
                        style: const TextStyle(fontSize: 11, color: kMuted)),
                  if (template.roleCodes.isNotEmpty)
                    Text('Role: ${template.roleCodes.join(", ")}',
                        style: const TextStyle(fontSize: 11, color: kMuted)),
                  Text('Proof: ${template.requiredProof}',
                      style: const TextStyle(fontSize: 11, color: kMuted)),
                  if (template.requireActiveTask)
                    const Text('Wajib tugas aktif',
                        style: TextStyle(fontSize: 11, color: kDeep)),
                ],
              ),
              if (template.sop.isNotEmpty) ...[
                const SizedBox(height: 8),
                Text(template.sop,
                    style: const TextStyle(fontSize: 12, color: kInk)),
              ],
              const SizedBox(height: 10),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  const Expanded(
                    child: Text('Milik platform Sarang Semut (baca saja)',
                        style: TextStyle(fontSize: 11, color: kMuted)),
                  ),
                  if (_canManage(api))
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        if (template.hasAction)
                          TextButton.icon(
                            onPressed: () => showTemplateActionDialog(
                              context,
                              template: template,
                              koloniCode: _effectiveKoloni(api),
                            ),
                            icon: const Icon(Icons.fact_check_rounded, size: 16),
                            label: const Text('Jalankan SOP'),
                            style: TextButton.styleFrom(foregroundColor: kDeep),
                          ),
                        ElevatedButton(
                          onPressed: applying
                              ? null
                              : () => _applyTemplate(template),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: kDeep,
                            foregroundColor: kCream,
                            padding: const EdgeInsets.symmetric(
                                horizontal: 14, vertical: 8),
                          ),
                          child: applying
                              ? const SizedBox(
                                  width: 14,
                                  height: 14,
                                  child: CircularProgressIndicator(strokeWidth: 2),
                                )
                              : const Text('Pakai template'),
                        ),
                      ],
                    ),
                ],
              ),
            ],
          ),
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final identity = api.identity;
    final identityKoloni = identity?.koloniCode?.trim() ?? '';
    final koloni = _pickedKoloni ?? identityKoloni;
    final name = (identity?.name?.trim().isNotEmpty ?? false)
        ? identity!.name!.trim()
        : 'Semut';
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
              pageTitle: 'Aktivitas',
              onBack: () => Navigator.of(context).maybePop(),
              onSearch: () {
                _banner.expand();
                _searchFocus.requestFocus();
              },
              trailing: [
                if (_canManage(api))
                  HeroChip(
                    label: 'Tugas baru',
                    icon: Icons.add_task_rounded,
                    active: true,
                    onTap: () => _showTaskEditor(),
                  ),
                HeroIconButton(
                  icon: Icons.refresh_rounded,
                  onTap: _load,
                  tooltip: 'Muat ulang',
                ),
              ],
              controls: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                mainAxisSize: MainAxisSize.min,
                children: [
                  _buildControls(context),
                  _buildTemplateTabs(),
                ],
              ),
            ),
            Expanded(
              child: IndexedStack(
                index: _tab,
                children: [
                  _buildContent(),
                  _buildTemplateTab(),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _LearningCard extends StatelessWidget {
  final ElearningEvent event;

  const _LearningCard({required this.event});

  static (IconData icon, Color color, String label) _kindMeta(String kind) {
    switch (kind) {
      case 'course_completed':
        return (Icons.check_circle_rounded, const Color(0xFF1F7A4D), 'SELESAI');
      case 'quiz_passed':
        return (
          Icons.workspace_premium_rounded,
          const Color(0xFFB58B2A),
          'LULUS KUIS',
        );
      default:
        return (Icons.menu_book_rounded, const Color(0xFF0C2F21), 'BERGABUNG');
    }
  }

  static String _fmtUpdated(String updatedAt) {
    final dt = DateTime.tryParse(updatedAt);
    if (dt == null) return '';
    const months = [
      'Jan',
      'Feb',
      'Mar',
      'Apr',
      'Mei',
      'Jun',
      'Jul',
      'Agu',
      'Sep',
      'Okt',
      'Nov',
      'Des',
    ];
    final local = dt.toLocal();
    final hh = local.hour.toString().padLeft(2, '0');
    final mm = local.minute.toString().padLeft(2, '0');
    return '${local.day} ${months[local.month - 1]} · $hh:$mm';
  }

  @override
  Widget build(BuildContext context) {
    final (icon, color, label) = _kindMeta(event.kind);
    return Container(
      width: 236,
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: const Color(0xFFFFFBEC),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0xFFE8D9A0)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, size: 15, color: color),
              const SizedBox(width: 6),
              Text(
                label,
                style: TextStyle(
                  fontSize: 9,
                  fontWeight: FontWeight.w900,
                  letterSpacing: 0.8,
                  color: color,
                ),
              ),
              const Spacer(),
              Text(
                _fmtUpdated(event.updatedAt),
                style: const TextStyle(
                  fontSize: 9.5,
                  fontWeight: FontWeight.w700,
                  color: kMuted,
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Expanded(
            child: Text(
              event.title,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.w800,
                height: 1.25,
                color: kInk,
              ),
            ),
          ),
          Text(
            event.detail,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(fontSize: 9, color: kMuted),
          ),
        ],
      ),
    );
  }
}

class _TaskCard extends StatelessWidget {
  final KanbanTask task;
  final String? stage;
  final void Function(KanbanTask task)? onChatter;
  final void Function(KanbanTask task)? onAccess;
  final void Function(KanbanTask task, String stage)? onSetStage;
  final void Function(KanbanTask task, String? stage)? onEdit;
  final void Function(KanbanTask task)? onDelete;
  final List<String> stageNames;

  const _TaskCard({
    required this.task,
    this.stage,
    this.onChatter,
    this.onAccess,
    this.onSetStage,
    this.onEdit,
    this.onDelete,
    this.stageNames = const [],
  });

  @override
  Widget build(BuildContext context) {
    final overdue =
        task.deadline != null &&
        DateTime.tryParse(task.deadline!)?.isBefore(DateTime.now()) == true;
    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(16),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () {
          HapticFeedback.selectionClick();
          if (task.isTrip && task.hasTripCoords) {
            _openTripRoute(context, task, stage);
          } else {
            _showTaskSheet(
              context,
              task,
              stage,
              stageNames: stageNames,
              onSetStage: onSetStage,
            );
          }
        },
        borderRadius: BorderRadius.circular(16),
        child: Container(
          padding: const EdgeInsets.all(11),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: kInk, width: 1.6),
            boxShadow: const [
              BoxShadow(
                color: Color(0x1A000000),
                offset: Offset(2, 2),
                blurRadius: 0,
              ),
            ],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                task.name,
                style: const TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                  height: 1.3,
                  color: kInk,
                ),
              ),
              const SizedBox(height: 6),
              Row(
                children: [
                  const Icon(Icons.folder_outlined, size: 12, color: kMuted),
                  const SizedBox(width: 4),
                  Expanded(
                    child: Text(
                      task.project,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 10, color: kMuted),
                    ),
                  ),
                  const Icon(
                    Icons.chevron_right_rounded,
                    size: 15,
                    color: kMuted,
                  ),
                ],
              ),
              if (task.isTrip)
                Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Row(
                    children: [
                      const Icon(
                        Icons.two_wheeler_rounded,
                        size: 13,
                        color: kGreen,
                      ),
                      const SizedBox(width: 4),
                      Expanded(
                        child: Text(
                          task.hasTripCoords
                              ? '${task.pickup.isEmpty ? 'Jemput' : task.pickup} → ${task.dropoff.isEmpty ? 'Tujuan' : task.dropoff}'
                              : '${task.pickup.isEmpty ? 'Jemput' : task.pickup} → ${task.dropoff.isEmpty ? 'Tujuan' : task.dropoff} · tanpa koordinat',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w700,
                            color: kDeep,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              const SizedBox(height: 8),
              Row(
                children: [
                  if (task.userNames.isNotEmpty) ...[
                    ...task.userNames
                        .take(3)
                        .map(
                          (name) => Container(
                            margin: const EdgeInsets.only(right: 3),
                            padding: const EdgeInsets.symmetric(
                              horizontal: 6,
                              vertical: 2,
                            ),
                            decoration: BoxDecoration(
                              color: kGold,
                              borderRadius: BorderRadius.circular(8),
                              border: Border.all(color: kInk, width: 1.2),
                            ),
                            child: Text(
                              name.split(' ').first,
                              style: const TextStyle(
                                fontSize: 9,
                                fontWeight: FontWeight.w800,
                                color: kInk,
                              ),
                            ),
                          ),
                        ),
                    const Spacer(),
                  ] else
                    const Spacer(),
                  if (task.deadline != null && task.deadline!.isNotEmpty)
                    Row(
                      children: [
                        Icon(
                          Icons.event_rounded,
                          size: 12,
                          color: overdue ? const Color(0xFFB3372A) : kMuted,
                        ),
                        const SizedBox(width: 3),
                        Text(
                          task.deadline!.substring(
                            0,
                            task.deadline!.length >= 10
                                ? 10
                                : task.deadline!.length,
                          ),
                          style: TextStyle(
                            fontSize: 9.5,
                            fontWeight: FontWeight.w700,
                            color: overdue ? const Color(0xFFB3372A) : kMuted,
                          ),
                        ),
                      ],
                    ),
                  if (onAccess != null)
                    IconButton(
                      onPressed: () => onAccess!(task),
                      tooltip: 'Akses Data',
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints(
                        minWidth: 36,
                        minHeight: 36,
                      ),
                      icon: const Icon(
                        Icons.lock_open_rounded,
                        size: 17,
                        color: kDeep,
                      ),
                    ),
                  if (onChatter != null)
                    IconButton(
                      onPressed: () => onChatter!(task),
                      tooltip: 'Chatter',
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints(
                        minWidth: 36,
                        minHeight: 36,
                      ),
                      icon: const Icon(
                        Icons.forum_rounded,
                        size: 17,
                        color: kMuted,
                      ),
                    ),
                  if (onEdit != null || onDelete != null)
                    PopupMenuButton<String>(
                      tooltip: 'Aksi tugas',
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints(
                        minWidth: 34,
                        minHeight: 34,
                      ),
                      icon: const Icon(
                        Icons.more_vert_rounded,
                        size: 18,
                        color: kMuted,
                      ),
                      onSelected: (value) {
                        if (value == 'edit') {
                          onEdit?.call(task, stage);
                        } else if (value == 'delete') {
                          onDelete?.call(task);
                        }
                      },
                      itemBuilder: (_) => [
                        if (onEdit != null)
                          const PopupMenuItem<String>(
                            value: 'edit',
                            child: Row(
                              children: [
                                Icon(Icons.edit_rounded, size: 16),
                                SizedBox(width: 8),
                                Text('Edit'),
                              ],
                            ),
                          ),
                        if (onDelete != null)
                          const PopupMenuItem<String>(
                            value: 'delete',
                            child: Row(
                              children: [
                                Icon(
                                  Icons.delete_outline_rounded,
                                  size: 16,
                                  color: Color(0xFFB3372A),
                                ),
                                SizedBox(width: 8),
                                Text(
                                  'Hapus',
                                  style: TextStyle(color: Color(0xFFB3372A)),
                                ),
                              ],
                            ),
                          ),
                      ],
                    ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

const _overdueColor = Color(0xFFB3372A);

String _fmtTanggalLong(String iso) {
  final dt = DateTime.tryParse(iso);
  if (dt == null) return iso;
  const months = [
    'Jan',
    'Feb',
    'Mar',
    'Apr',
    'Mei',
    'Jun',
    'Jul',
    'Agu',
    'Sep',
    'Okt',
    'Nov',
    'Des',
  ];
  return '${dt.day} ${months[dt.month - 1]} ${dt.year}';
}

/// Kartu trip di Kanban membuka rute langsung, bukan sheet tugas umum.
void _openTripRoute(BuildContext context, KanbanTask task, String? stage) {
  Navigator.of(context).push(
    MaterialPageRoute(
      builder: (_) => TripRouteScreen(
        title: 'Rute Trip #${task.id}',
        pickupName: task.pickup,
        dropoffName: task.dropoff,
        pickup: LatLng(task.pickupLat!, task.pickupLng!),
        dropoff: LatLng(task.dropoffLat!, task.dropoffLng!),
        fare: task.fare,
        stageName: task.stageKey.isEmpty ? (stage ?? '') : task.stageKey,
        taskId: task.id,
      ),
    ),
  );
}

void _showTaskSheet(
  BuildContext context,
  KanbanTask task,
  String? stage, {
  List<String> stageNames = const [],
  void Function(KanbanTask task, String stage)? onSetStage,
}) {
  final overdue =
      task.deadline != null &&
      DateTime.tryParse(task.deadline!)?.isBefore(DateTime.now()) == true;
  showModalBottomSheet<void>(
    context: context,
    backgroundColor: kCream,
    isScrollControlled: true,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      side: BorderSide(color: kInk, width: 2),
    ),
    builder: (sheetContext) => SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(18, 10, 18, 18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          mainAxisSize: MainAxisSize.min,
          children: [
            Center(
              child: Container(
                width: 40,
                height: 4.5,
                decoration: BoxDecoration(
                  color: const Color(0xFFD8D8D0),
                  borderRadius: BorderRadius.circular(3),
                ),
              ),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Container(
                  width: 46,
                  height: 46,
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(13),
                    border: Border.all(color: kInk, width: 1.8),
                    boxShadow: const [
                      BoxShadow(
                        color: Color(0x1A000000),
                        offset: Offset(2, 2),
                        blurRadius: 0,
                      ),
                    ],
                  ),
                  child: const Icon(
                    Icons.view_kanban_rounded,
                    size: 22,
                    color: kInk,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'TUGAS KOLONI',
                        style: TextStyle(
                          fontSize: 8.5,
                          fontWeight: FontWeight.w900,
                          letterSpacing: 1.4,
                          color: kMuted,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        task.project,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          fontSize: 11.5,
                          fontWeight: FontWeight.w800,
                          color: kDeep,
                        ),
                      ),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 9,
                    vertical: 4,
                  ),
                  decoration: BoxDecoration(
                    color: kGold,
                    borderRadius: BorderRadius.circular(999),
                    border: Border.all(color: kInk, width: 1.5),
                  ),
                  child: Text(
                    '#${task.id}',
                    style: const TextStyle(
                      fontSize: 9.5,
                      fontWeight: FontWeight.w900,
                      color: kInk,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            Text(
              task.name,
              style: const TextStyle(
                fontSize: 16.5,
                fontWeight: FontWeight.w900,
                height: 1.3,
                color: kInk,
              ),
            ),
            const SizedBox(height: 16),
            _TaskInfoRow(
              icon: Icons.person_rounded,
              label: 'Ditugaskan',
              child: Text(
                task.userNames.isNotEmpty
                    ? task.userNames.join(' · ')
                    : 'Belum ditugaskan',
                style: const TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                  color: kInk,
                ),
              ),
            ),
            _TaskInfoRow(
              icon: Icons.event_rounded,
              label: 'Tenggat',
              child: Row(
                children: [
                  Text(
                    task.deadline != null && task.deadline!.isNotEmpty
                        ? _fmtTanggalLong(task.deadline!)
                        : 'Tanpa tenggat',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w700,
                      color: overdue ? _overdueColor : kInk,
                    ),
                  ),
                  if (overdue) ...[
                    const SizedBox(width: 8),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 7,
                        vertical: 2,
                      ),
                      decoration: BoxDecoration(
                        color: _overdueColor,
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: const Text(
                        'TERLAMBAT',
                        style: TextStyle(
                          fontSize: 8,
                          fontWeight: FontWeight.w900,
                          letterSpacing: 0.8,
                          color: Colors.white,
                        ),
                      ),
                    ),
                  ],
                ],
              ),
            ),
            if (stage != null)
              _TaskInfoRow(
                icon: Icons.flag_rounded,
                label: 'Tahap',
                child: Text(
                  stage,
                  style: const TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w700,
                    color: kInk,
                  ),
                ),
              ),
            if (stageNames.isNotEmpty)
              Column(
                children: [
                  const SizedBox(height: 12),
                  const Text(
                    'Atur Tahap',
                    style: TextStyle(
                      fontSize: 10,
                      fontWeight: FontWeight.w800,
                      color: kMuted,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      for (final s in stageNames)
                        FilterChip(
                          label: Text(s),
                          selected: s == stage,
                          onSelected: (_) => onSetStage?.call(task, s),
                        ),
                    ],
                  ),
                ],
              ),
            const SizedBox(height: 18),
            FilledButton.icon(
              onPressed: () => Navigator.of(sheetContext).maybePop(),
              icon: const Icon(Icons.check_rounded),
              label: const Text('Tutup'),
              style: FilledButton.styleFrom(
                backgroundColor: kGold,
                foregroundColor: kInk,
                side: const BorderSide(color: kInk, width: 1.8),
                padding: const EdgeInsets.symmetric(vertical: 13),
                textStyle: const TextStyle(
                  fontWeight: FontWeight.w900,
                  letterSpacing: 0.4,
                ),
              ),
            ),
          ],
        ),
      ),
    ),
  );
}

class _TaskInfoRow extends StatelessWidget {
  final IconData icon;
  final String label;
  final Widget child;

  const _TaskInfoRow({
    required this.icon,
    required this.label,
    required this.child,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 30,
            height: 30,
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(9),
              border: Border.all(color: kInk, width: 1.3),
            ),
            child: Icon(icon, size: 15, color: kDeep),
          ),
          const SizedBox(width: 9),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  label.toUpperCase(),
                  style: const TextStyle(
                    fontSize: 8,
                    fontWeight: FontWeight.w900,
                    letterSpacing: 1.1,
                    color: kMuted,
                  ),
                ),
                const SizedBox(height: 2),
                child,
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Kolom stage yang dilipat menjadi strip vertikal kurus (lipat / buka dengan tap).
class _CollapsedStageColumn extends StatelessWidget {
  final KanbanPhase phase;
  final VoidCallback onToggle;

  const _CollapsedStageColumn({required this.phase, required this.onToggle});

  @override
  Widget build(BuildContext context) {
    final label = phase.name.toUpperCase();
    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: Material(
        color: const Color(0xFFF2F5EE),
        borderRadius: BorderRadius.circular(16),
        child: InkWell(
          onTap: onToggle,
          borderRadius: BorderRadius.circular(16),
          child: Container(
            width: 46,
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: const Color(0xFFE4E8DE)),
            ),
            child: Column(
              children: [
                const SizedBox(height: 10),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 7,
                    vertical: 3,
                  ),
                  decoration: const BoxDecoration(
                    color: kDeep,
                    borderRadius: BorderRadius.all(Radius.circular(8)),
                  ),
                  child: Text(
                    '${phase.tasks.length}',
                    style: const TextStyle(
                      color: kGold,
                      fontSize: 10,
                      fontWeight: FontWeight.w900,
                    ),
                  ),
                ),
                Expanded(
                  child: Center(
                    child: RotatedBox(
                      quarterTurns: 3,
                      child: Text(
                        label.length > 26
                            ? '${label.substring(0, 26)}...'
                            : label,
                        maxLines: 1,
                        style: const TextStyle(
                          fontSize: 10.5,
                          fontWeight: FontWeight.w900,
                          letterSpacing: 1.0,
                          color: kDeep,
                        ),
                      ),
                    ),
                  ),
                ),
                const Icon(
                  Icons.keyboard_arrow_right_rounded,
                  size: 20,
                  color: kDeep,
                ),
                const SizedBox(height: 10),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

const _taskKinds = <String, String>{
  'umum': 'Umum',
  'jastip': 'Jastip',
  'kurir': 'Kurir',
  'ojek_lokal': 'Ojek lokal',
};

typedef _TaskFormValues = ({
  String title,
  String koloniCode,
  int? assigneePartnerId,
  String stageCode,
  String dueDate,
  String description,
  String kind,
});

/// Form tugas (buat/edit) bergaya kertas kuning dengan border tinta.
class _TaskEditorSheet extends StatefulWidget {
  final bool isNew;
  final String initialTitle;
  final String initialKoloni;
  final String initialStage;
  final String initialDueDate;
  final List<ColonyOption> colonies;
  final Future<String?> Function(_TaskFormValues values) onSave;

  const _TaskEditorSheet({
    required this.isNew,
    required this.initialTitle,
    required this.initialKoloni,
    required this.initialStage,
    required this.initialDueDate,
    required this.colonies,
    required this.onSave,
  });

  @override
  State<_TaskEditorSheet> createState() => _TaskEditorSheetState();
}

class _TaskEditorSheetState extends State<_TaskEditorSheet> {
  late final TextEditingController _title = TextEditingController(
    text: widget.initialTitle,
  );
  late String _koloniCode = widget.initialKoloni;
  int? _assigneePartnerId;
  late String _stageCode = widget.initialStage;
  String _kind = 'umum';
  late final TextEditingController _dueDate = TextEditingController(
    text: widget.initialDueDate,
  );
  late final TextEditingController _description = TextEditingController();
  late List<ColonyOption> _colonies = List.of(widget.colonies);
  List<({int id, String stageCode, String name})> _stages = const [];
  List<({int partnerId, String name, String semutId, String role})> _members =
      const [];
  bool _saving = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadRefs();
  }

  @override
  void dispose() {
    _title.dispose();
    _dueDate.dispose();
    _description.dispose();
    super.dispose();
  }

  Future<void> _loadRefs() async {
    final api = context.read<ApiClient>();
    final koloni = _koloniCode.trim().isEmpty ? null : _koloniCode.trim();
    try {
      final stages = await api.fetchTaskStages(koloniCode: koloni);
      if (mounted) setState(() => _stages = stages);
    } catch (_) {
      // Opsi tahap kosong bila endpoint belum tersedia.
    }
    try {
      final members = await api.fetchKoloniMemberOptions(koloniCode: koloni);
      if (mounted) setState(() => _members = members);
    } catch (_) {
      // Opsi anggota kosong bila belum ada akses.
    }
  }

  Widget _field(
    TextEditingController controller, {
    required String label,
    IconData? icon,
    TextInputType keyboardType = TextInputType.text,
    List<TextInputFormatter>? inputFormatters,
    int maxLines = 1,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: TextField(
        controller: controller,
        keyboardType: keyboardType,
        inputFormatters: inputFormatters,
        maxLines: maxLines,
        decoration: InputDecoration(
          labelText: label,
          prefixIcon: icon == null ? null : Icon(icon, size: 18),
          alignLabelWithHint: maxLines > 1,
        ),
      ),
    );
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
    await _loadRefs();
    return code;
  }

  Future<int?> _createMember() async {
    final partnerId = await Navigator.of(context).push<int?>(
      MaterialPageRoute(
        builder: (_) => KoloniScreen(
          selectionMode: true,
          initialKoloniCode: _koloniCode.trim().isEmpty
              ? null
              : _koloniCode.trim(),
        ),
      ),
    );
    if (partnerId != null) await _loadRefs();
    return partnerId;
  }

  Future<void> _submit() async {
    final title = _title.text.trim();
    if (title.isEmpty) {
      setState(() => _error = 'Judul tugas wajib diisi.');
      return;
    }
    final due = _dueDate.text.trim();
    if (due.isNotEmpty && !RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(due)) {
      setState(() => _error = 'Tenggat harus berformat YYYY-MM-DD.');
      return;
    }

    setState(() {
      _saving = true;
      _error = null;
    });
    final error = await widget.onSave((
      title: title,
      koloniCode: _koloniCode.trim(),
      assigneePartnerId: _assigneePartnerId,
      stageCode: _stageCode.trim(),
      dueDate: due,
      description: _description.text.trim(),
      kind: _kind,
    ));
    if (!mounted) return;
    if (error != null) {
      setState(() {
        _error = error;
        _saving = false;
      });
      return;
    }
    Navigator.of(context).pop(true);
  }

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: Padding(
        padding: EdgeInsets.fromLTRB(
          18,
          10,
          18,
          18 + MediaQuery.of(context).viewInsets.bottom,
        ),
        child: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            mainAxisSize: MainAxisSize.min,
            children: [
              Center(
                child: Container(
                  width: 40,
                  height: 4.5,
                  decoration: BoxDecoration(
                    color: const Color(0xFFD8D8D0),
                    borderRadius: BorderRadius.circular(3),
                  ),
                ),
              ),
              const SizedBox(height: 14),
              Text(
                widget.isNew ? 'Tugas baru' : 'Edit tugas',
                style: const TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w900,
                  color: kInk,
                ),
              ),
              const SizedBox(height: 14),
              _field(
                _title,
                label: 'Judul tugas',
                icon: Icons.checklist_rounded,
              ),
              if (widget.isNew) ...[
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
                  createLabel: '+ Buat koloni baru',
                  currentLabel: _koloniCode,
                  onChanged: (value) {
                    setState(() => _koloniCode = value ?? '');
                    _loadRefs();
                  },
                  onCreate: _createKoloni,
                ),
                SelectionField<String>(
                  label: 'Jenis (kind)',
                  value: _kind,
                  emptyLabel: null,
                  options: [
                    for (final entry in _taskKinds.entries)
                      SelectionOption<String>(
                        value: entry.key,
                        label: entry.value,
                      ),
                  ],
                  onChanged: (value) =>
                      setState(() => _kind = value ?? 'umum'),
                ),
              ],
              SelectionField<int>(
                label: 'Penerima tugas (opsional)',
                value: _assigneePartnerId,
                options: [
                  for (final member in _members)
                    SelectionOption<int>(
                      value: member.partnerId,
                      label: member.name.isEmpty
                          ? member.semutId
                          : member.name,
                      subtitle: member.semutId.isEmpty ? null : member.semutId,
                    ),
                ],
                createLabel: '+ Undang anggota baru',
                currentLabel: _assigneePartnerId?.toString(),
                onChanged: (value) =>
                    setState(() => _assigneePartnerId = value),
                onCreate: _createMember,
              ),
              SelectionField<String>(
                label: 'Tahap (opsional)',
                value: _stageCode.isEmpty ? null : _stageCode,
                options: [
                  for (final stage in _stages)
                    SelectionOption<String>(
                      value: stage.stageCode,
                      label: stage.name,
                    ),
                ],
                currentLabel: _stageCode,
                onChanged: (value) => setState(() => _stageCode = value ?? ''),
              ),
              _field(
                _dueDate,
                label: 'Tenggat (YYYY-MM-DD)',
                icon: Icons.event_outlined,
              ),
              _field(
                _description,
                label: 'Deskripsi (opsional)',
                icon: Icons.notes_rounded,
                maxLines: 3,
              ),
              if (_error != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Text(
                    _error!,
                    style: const TextStyle(
                      fontSize: 11.5,
                      fontWeight: FontWeight.w700,
                      color: Color(0xFFB3372A),
                    ),
                  ),
                ),
              const SizedBox(height: 6),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: _saving
                          ? null
                          : () => Navigator.of(context).pop(false),
                      child: const Text('Batal'),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: FilledButton.icon(
                      onPressed: _saving ? null : _submit,
                      icon: _saving
                          ? const SizedBox(
                              width: 14,
                              height: 14,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: kInk,
                              ),
                            )
                          : const Icon(Icons.save_rounded),
                      label: Text(_saving ? 'Menyimpan…' : 'Simpan'),
                      style: FilledButton.styleFrom(
                        backgroundColor: kGold,
                        foregroundColor: kInk,
                        side: const BorderSide(color: kInk, width: 1.8),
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
}
