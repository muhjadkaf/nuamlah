import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../widgets/hero_banner.dart';
import 'create_koloni_screen.dart';
import 'network_screen.dart';

// Tema Lokalmart Studio (dark navy + cyan/warm) — konsisten dengan survey/toko
const _bg = Color(0xFF050914);
const _panel = Color(0xFF101D33);
const _panel2 = Color(0xFF162640);
const _line = Color(0xFF263854);
const _text = Color(0xFFF4F8FF);
const _muted = Color(0xFF9FB1CE);
const _accent = Color(0xFF56E4FF);
const _accent2 = Color(0xFFA88BFF);
const _warm = Color(0xFFFB923C);
const _ok = Color(0xFF39DC86);
//const _warn = Color(0xFFFFD166);
const _err = Color(0xFFFF6473);

/// roleCode yang diterima endpoint undang/ubah role koloni (colonies.py).
const _koloniRoleCodes = ['member', 'surveyor', 'driver', 'kurir', 'kasir', 'agen', 'umkm', 'koperasi', 'ratu', 'admin'];


InputDecoration _studioInput(String label, {String? hint, Widget? suffix}) {
  return InputDecoration(
    labelText: label,
    hintText: hint,
    suffixIcon: suffix,
    filled: true,
    fillColor: const Color(0xFF091222),
    labelStyle: const TextStyle(color: _muted, fontWeight: FontWeight.w700),
    hintStyle: const TextStyle(color: Color(0xFF5B6E93), fontWeight: FontWeight.w500),
    contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
    border: OutlineInputBorder(borderRadius: BorderRadius.circular(15), borderSide: const BorderSide(color: _line)),
    enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(15), borderSide: const BorderSide(color: _line)),
    focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(15), borderSide: const BorderSide(color: _accent, width: 1.6)),
  );
}

/// Koloni — menu admin: kelola semua koloni & anggotanya.
/// Tab: Daftar Koloni · Permintaan · Buat Koloni
class KoloniScreen extends StatefulWidget {
  /// Dipakai dropdown anggota: setelah mengundang anggota, pop dengan partnerId.
  final bool selectionMode;
  final String? initialKoloniCode;

  const KoloniScreen({
    super.key,
    this.selectionMode = false,
    this.initialKoloniCode,
  });

  @override
  State<KoloniScreen> createState() => _KoloniScreenState();
}

class _KoloniScreenState extends State<KoloniScreen> with SingleTickerProviderStateMixin {
  final _banner = BannerCollapseController();
  late final TabController _tab;

  // --- list
  final _search = TextEditingController();
  List<ColonyOption> _colonies = [];
  int _total = 0;
  bool _loadingList = true;
  String? _listError;

  // --- pending
  List<Map<String, dynamic>> _roleQueue = const [];
  List<Map<String, dynamic>> _joinQueue = const [];
  bool _loadingPending = true;
  String? _pendingError;

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 3, vsync: this);
    _loadList();
    _loadPending();
  }

  @override
  void dispose() {
    _banner.dispose();
    _tab.dispose();
    _search.dispose();
    super.dispose();
  }

  Future<void> _loadList() async {
    setState(() {
      _loadingList = true;
      _listError = null;
    });
    try {
      final api = context.read<ApiClient>();
      final page = await api.fetchColonies(query: _search.text.trim(), offset: 0, limit: 200);
      if (!mounted) return;
      setState(() {
        _colonies = page.colonies;
        _total = page.total;
        _loadingList = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _colonies = const [];
        _loadingList = false;
        _listError = _friendly(e);
      });
    }
  }

  String _friendly(Object e) => 'Gagal memuat. Periksa koneksi/peran Anda.';

  Future<void> _loadPending() async {
    setState(() {
      _loadingPending = true;
      _pendingError = null;
    });
    try {
      final api = context.read<ApiClient>();
      final roleQueue = await api.fetchRoleQueue();
      final joinQueue = await api.fetchColonyJoinRequests(scope: 'queue');
      if (!mounted) return;
      setState(() {
        _roleQueue = roleQueue.tasks;
        _joinQueue = joinQueue;
        _loadingPending = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _roleQueue = const [];
        _joinQueue = const [];
        _loadingPending = false;
        _pendingError = _friendly(e);
      });
    }
  }

  Future<void> _decideRole(int taskId, String action) async {
    final ok = await context.read<ApiClient>().decideRoleTask(taskId, action);
    if (!ok.ok) {
      _snack(ok.error ?? 'Keputusan gagal.');
      return;
    }
    _snack(action == 'approve' ? 'Disetujui.' : 'Ditolak.', ok: true);
    await _loadPending();
  }

  Future<void> _decideJoin(int taskId, String action) async {
    final ok = await context.read<ApiClient>().decideColonyJoinRequest(taskId, action);
    if (!ok.ok) {
      _snack(ok.error ?? 'Keputusan gagal.');
      return;
    }
    _snack(action == 'approve' ? 'Disetujui.' : 'Ditolak.', ok: true);
    await _loadPending();
  }

  Future<void> _showDetail(ColonyOption colony) async {
    final picked = await showModalBottomSheet<int?>(
      context: context,
      isScrollControlled: true,
      backgroundColor: _panel,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(26))),
      builder: (context) => _ColonyDetailSheet(
        colony: colony,
        selectionMode: widget.selectionMode,
      ),
    );
    if (widget.selectionMode && picked != null && mounted) {
      Navigator.of(context).pop(picked);
    }
  }

  void _snack(String message, {bool ok = false}) => ScaffoldMessenger.of(context).showSnackBar(SnackBar(backgroundColor: _panel2, content: Text(message, style: TextStyle(color: ok ? _ok : _err, fontWeight: FontWeight.w600))));

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: _bg,
      body: SafeArea(
        child: Column(
          children: [
            AppHeroBanner(
              controller: _banner,
              pageTitle: 'Kelola Koloni',
              onBack: () => Navigator.of(context).maybePop(),
            ),
            // --- Hero heading strip
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 10, 16, 6),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text('KOLONI', style: TextStyle(color: _muted, fontSize: 9.5, fontWeight: FontWeight.w800, letterSpacing: 2.4)),
                        const SizedBox(height: 4),
                        const Text('Gerbang Semut.', style: TextStyle(color: _text, fontSize: 23, fontWeight: FontWeight.w900, letterSpacing: -0.6, height: 1)),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                    decoration: BoxDecoration(color: _accent.withValues(alpha: 0.14), border: Border.all(color: _accent.withValues(alpha: 0.5)), borderRadius: BorderRadius.circular(999)),
                    child: Text('$_total koloni', style: const TextStyle(color: _accent, fontSize: 10, fontWeight: FontWeight.w900, letterSpacing: 1.1)),
                  ),
                ],
              ),
            ),
            // --- Tabs
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
              child: Container(
                padding: const EdgeInsets.all(4),
                decoration: BoxDecoration(color: _panel, borderRadius: BorderRadius.circular(17), border: Border.all(color: _line)),
                child: Row(
                  children: [
                    _tabPill(0, 'Daftar'),
                    _tabPill(1, 'Permintaan'),
                    _tabPill(2, 'Buat'),
                  ],
                ),
              ),
            ),
            Expanded(
              child: TabBarView(
                controller: _tab,
                children: [_buildList(), _buildPending(), _buildCreate()],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _tabPill(int index, String label) {
    final selected = _tab.index == index;
    return Expanded(
      child: GestureDetector(
        onTap: () => setState(() => _tab.index = index),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
          padding: const EdgeInsets.symmetric(vertical: 11),
          decoration: BoxDecoration(gradient: selected ? const LinearGradient(colors: [_accent, _accent2]) : null, borderRadius: BorderRadius.circular(13)),
          child: Center(child: Text(label.toUpperCase(), style: TextStyle(fontWeight: FontWeight.w900, fontSize: 11, color: selected ? const Color(0xFF06111E) : _muted, letterSpacing: 0.8))),
        ),
      ),
    );
  }

  Widget _buildList() {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(14, 6, 14, 6),
          child: TextField(
            controller: _search,
            onSubmitted: (_) => _loadList(),
            style: const TextStyle(color: _text),
            decoration: _studioInput('Cari koloni', hint: 'Nama atau kode…', suffix: IconButton(icon: const Icon(Icons.search_rounded, color: _accent), onPressed: _loadList)),
          ),
        ),
        Expanded(
          child: _loadingList
              ? const Center(child: CircularProgressIndicator(color: _accent))
              : _listError != null
                  ? Center(
                      child: Column(mainAxisSize: MainAxisSize.min, children: [
                        const Icon(Icons.cloud_off_rounded, size: 40, color: _muted),
                        const SizedBox(height: 10),
                        Text(_listError!, style: const TextStyle(color: _muted, fontSize: 12)),
                        const SizedBox(height: 14),
                        Material(
                          color: _panel2,
                          borderRadius: BorderRadius.circular(12),
                          clipBehavior: Clip.antiAlias,
                          child: InkWell(onTap: _loadList, child: const Padding(padding: EdgeInsets.symmetric(horizontal: 16, vertical: 10), child: Text('Muat ulang', style: TextStyle(color: _accent, fontWeight: FontWeight.w800)))),
                        ),
                      ]),
                    )
                  : _colonies.isEmpty
                      ? const Center(child: Text('Koloni tidak ditemukan.', style: TextStyle(color: _muted)))
                      : ListView.separated(
                          padding: const EdgeInsets.fromLTRB(14, 4, 14, 26),
                          itemCount: _colonies.length,
                          separatorBuilder: (_, __) => const SizedBox(height: 10),
                          itemBuilder: (context, i) {
                            final c = _colonies[i];
                            return Material(
                              color: _panel,
                              borderRadius: BorderRadius.circular(17),
                              clipBehavior: Clip.antiAlias,
                              child: InkWell(
                                onTap: () => _showDetail(c),
                                child: Padding(
                                  padding: const EdgeInsets.all(12),
                                  child: Row(
                                    children: [
                                      Container(
                                        width: 48,
                                        height: 48,
                                        alignment: Alignment.center,
                                        decoration: BoxDecoration(color: _panel2, borderRadius: BorderRadius.circular(13), border: Border.all(color: _line)),
                                        child: const Icon(Icons.hive_rounded, size: 22, color: _accent),
                                      ),
                                      const SizedBox(width: 12),
                                      Expanded(
                                        child: Column(
                                          crossAxisAlignment: CrossAxisAlignment.start,
                                          children: [
                                            Text(c.name.isNotEmpty ? c.name : '(tanpa nama)', maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(color: _text, fontWeight: FontWeight.w800, fontSize: 13)),
                                            const SizedBox(height: 2),
                                            Text(c.koloniCode, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: _muted, fontFamily: 'monospace', fontSize: 10, letterSpacing: 0.4)),
                                          ],
                                        ),
                                      ),
                                      const Icon(Icons.chevron_right_rounded, color: _accent),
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

  Widget _buildPending() {
    if (_loadingPending) {
      return const Center(child: CircularProgressIndicator(color: _accent));
    }
    if (_pendingError != null) {
      return Center(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          const Icon(Icons.cloud_off_rounded, size: 40, color: _muted),
          const SizedBox(height: 10),
          Text(_pendingError!, style: const TextStyle(color: _muted, fontSize: 12)),
          const SizedBox(height: 14),
          Material(
            color: _panel2,
            borderRadius: BorderRadius.circular(12),
            clipBehavior: Clip.antiAlias,
            child: InkWell(onTap: _loadPending, child: const Padding(padding: EdgeInsets.symmetric(horizontal: 16, vertical: 10), child: Text('Muat ulang', style: TextStyle(color: _accent, fontWeight: FontWeight.w800)))),
          ),
        ]),
      );
    }
    final hasData = _roleQueue.isNotEmpty || _joinQueue.isNotEmpty;
    if (!hasData) {
      return const Center(child: Text('Tidak ada permintaan menunggu.', style: TextStyle(color: _muted, fontWeight: FontWeight.w700)));
    }
    return RefreshIndicator(
      onRefresh: _loadPending,
      color: _accent,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(14, 8, 14, 26),
        children: [
          if (_joinQueue.isNotEmpty) ...[
            _sectionHeader('Permintaan Bergabung (${_joinQueue.length})'),
            const SizedBox(height: 6),
            for (final t in _joinQueue) _pendingCard(
              title: t['x_namlah_semut_id']?.toString() ?? '-',
              subtitle: '${t['x_namlah_koloni_code'] ?? ''} · ${t['create_date'] ?? ''}',
              action: ('Setujui', () => _decideJoin((t['id'] as num?)?.toInt() ?? 0, 'approve')),
              rejectAction: ('Tolak', () => _decideJoin((t['id'] as num?)?.toInt() ?? 0, 'reject')),
            ),
            const SizedBox(height: 12),
          ],
          if (_roleQueue.isNotEmpty) ...[
            _sectionHeader('Permintaan Role (${_roleQueue.length})'),
            const SizedBox(height: 6),
            for (final t in _roleQueue)
              _pendingCard(
                title: '${t['x_namlah_semut_id'] ?? '-'} · ${(t['x_namlah_role_code'] ?? '').toString().toUpperCase()}',
                subtitle: '${t['x_namlah_koloni_code'] ?? ''} · ${t['create_date'] ?? ''}',
                action: ('Setujui', () => _decideRole((t['id'] as num?)?.toInt() ?? 0, 'approve')),
                rejectAction: ('Tolak', () => _decideRole((t['id'] as num?)?.toInt() ?? 0, 'reject')),
              ),
          ],
        ],
      ),
    );
  }

  Widget _sectionHeader(String text) {
    return Text(text, style: const TextStyle(color: _warm, fontSize: 10, fontWeight: FontWeight.w900, letterSpacing: 1.6, height: 1));
  }

  Widget _pendingCard({required String title, required String subtitle, required (String, VoidCallback) action, required (String, VoidCallback) rejectAction}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(color: _panel, borderRadius: BorderRadius.circular(17), border: Border.all(color: _line)),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: const TextStyle(color: _text, fontWeight: FontWeight.w800, fontSize: 12.5)),
                  const SizedBox(height: 2),
                  Text(subtitle, style: const TextStyle(color: _muted, fontSize: 10, fontFamily: 'monospace')),
                ],
              ),
            ),
            const SizedBox(width: 8),
            Column(
              children: [
                SizedBox(height: 32, child: Material(color: _ok, borderRadius: BorderRadius.circular(11), clipBehavior: Clip.antiAlias, child: InkWell(onTap: action.$2, child: const Padding(padding: EdgeInsets.symmetric(horizontal: 12), child: Text('Setujui', style: TextStyle(color: Color(0xFF06111E), fontWeight: FontWeight.w900)))))),
                const SizedBox(height: 6),
                SizedBox(height: 32, child: Material(color: _panel2, borderRadius: BorderRadius.circular(11), clipBehavior: Clip.antiAlias, child: InkWell(onTap: rejectAction.$2, child: const Padding(padding: EdgeInsets.symmetric(horizontal: 12), child: Text('Tolak', style: TextStyle(color: _err, fontWeight: FontWeight.w800)))))),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildCreate() {
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 10, 16, 28),
      children: [
        const Padding(
          padding: EdgeInsets.fromLTRB(0, 4, 0, 10),
          child: Text('OPERASI KOLONI', style: TextStyle(color: _muted, fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 1.6)),
        ),
        _quickActionCard(
          icon: Icons.add_business_rounded,
          title: 'Buat Koloni Baru',
          subtitle: 'Daftarkan partner koloni & akun founder (Ratu) dalam satu langkah.',
          onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CreateKoloniScreen())),
        ),
        _quickActionCard(
          icon: Icons.hub_rounded,
          title: 'Jejaring Koloni',
          subtitle: 'Aliansi antar koloni — ajukan/tuju bonding dengan koloni tetangga.',
          onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const NetworkScreen())),
        ),
        _quickActionCard(
          icon: Icons.hive_rounded,
          title: 'Daftar Koloni',
          subtitle: 'Cari/jelajahi semua koloni di platform.',
          onTap: () => setState(() => _tab.index = 0),
        ),
        _quickActionCard(
          icon: Icons.pending_actions_rounded,
          title: 'Permintaan Menunggu',
          subtitle: '${_roleQueue.length + _joinQueue.length} permintaan role & join menunggu keputusan.',
          onTap: () => setState(() => _tab.index = 1),
        ),
      ],
    );
  }

  Widget _quickActionCard({required IconData icon, required String title, required String subtitle, required VoidCallback onTap}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Material(
        color: _panel,
        borderRadius: BorderRadius.circular(17),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Row(
              children: [
                Container(
                  width: 48,
                  height: 48,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(color: _panel2, borderRadius: BorderRadius.circular(13), border: Border.all(color: _line)),
                  child: Icon(icon, size: 22, color: _accent),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(title, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w800, color: _text)),
                      const SizedBox(height: 2),
                      Text(subtitle, style: const TextStyle(fontSize: 10, color: _muted, height: 1.4)),
                    ],
                  ),
                ),
                const Icon(Icons.chevron_right_rounded, color: _accent),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Bottom sheet — detail koloni: info + daftar anggota.
class _ColonyDetailSheet extends StatefulWidget {
  const _ColonyDetailSheet({
    required this.colony,
    this.selectionMode = false,
  });
  final ColonyOption colony;
  final bool selectionMode;

  @override
  State<_ColonyDetailSheet> createState() => _ColonyDetailSheetState();
}

class _ColonyDetailSheetState extends State<_ColonyDetailSheet> {
  bool _loading = true;
  KoloniDetail? _detail;
  String? _error;
  bool _busy = false;
  List<({String code, String label, bool privileged})> _roles = const [];

  /// Undang/ubah/hapus anggota hanya untuk Ratu/admin.
  bool get _isManager {
    final role = context.read<ApiClient>().identity?.roleCode?.toLowerCase() ?? '';
    return role == 'admin' || role == 'ratu';
  }

  /// Ambil id keanggotaan dari model KoloniDetail/KoloniMember.
  /// Akses dinamis menjaga kompatibilitas bila field belum tersedia di model.
  int _membershipIdOf(KoloniMember member) {
    try {
      final value = (member as dynamic).membershipId;
      if (value is num) return value.toInt();
      if (value is String) return int.tryParse(value) ?? 0;
    } catch (_) {/* model lama belum membawa membershipId */}
    return 0;
  }

  void _snack(String message, {bool ok = false}) => ScaffoldMessenger.of(context).showSnackBar(SnackBar(backgroundColor: _panel2, content: Text(message, style: TextStyle(color: ok ? _ok : _err, fontWeight: FontWeight.w600))));

  @override
  void initState() {
    super.initState();
    _load();
    _loadRoles();
  }

  Future<void> _loadRoles() async {
    try {
      final roles = await context.read<ApiClient>().fetchKoloniRoles();
      if (!mounted || roles.isEmpty) return;
      setState(() => _roles = roles);
    } catch (_) {
      // Fallback: daftar lokal dipakai bila endpoint belum tersedia.
    }
  }

  List<String> get _roleCodes =>
      _roles.isEmpty ? _koloniRoleCodes : _roles.map((r) => r.code).toList();

  String _roleLabel(String code) {
    for (final role in _roles) {
      if (role.code == code) return role.label;
    }
    return code.toUpperCase();
  }

  Future<void> _load() async {
    try {
      final api = context.read<ApiClient>();
      final detail = await api.fetchKoloniMembers(widget.colony.koloniCode);
      if (!mounted) return;
      setState(() {
        _detail = detail;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = 'Gagal memuat detail koloni.';
      });
    }
  }

  Future<void> _inviteMember() async {
    if (!_isManager) return;
    final email = TextEditingController();
    final name = TextEditingController();
    String roleCode = 'member';
    final payload = await showDialog<({String email, String name, String roleCode})>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (ctx, setLocalState) => AlertDialog(
          backgroundColor: _panel,
          title: const Text('Undang anggota', style: TextStyle(color: _text, fontWeight: FontWeight.w900, fontSize: 17)),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(controller: email, style: const TextStyle(color: _text), decoration: _studioInput('Email *'), keyboardType: TextInputType.emailAddress),
                const SizedBox(height: 10),
                TextField(controller: name, style: const TextStyle(color: _text), decoration: _studioInput('Nama *')),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  initialValue: roleCode,
                  dropdownColor: _panel2,
                  decoration: _studioInput('Role'),
                  items: [for (final role in _roleCodes) DropdownMenuItem(value: role, child: Text(_roleLabel(role), style: const TextStyle(color: _text)))],
                  onChanged: (v) => setLocalState(() => roleCode = v ?? 'member'),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Batal', style: TextStyle(color: _muted))),
            FilledButton(
              onPressed: () {
                final em = email.text.trim();
                if (!em.contains('@') || name.text.trim().isEmpty) {
                  ScaffoldMessenger.of(ctx).showSnackBar(const SnackBar(content: Text('Email dan nama wajib diisi.')));
                  return;
                }
                Navigator.of(ctx).pop((email: em, name: name.text.trim(), roleCode: roleCode));
              },
              style: FilledButton.styleFrom(backgroundColor: _accent, foregroundColor: const Color(0xFF06111E)),
              child: const Text('Undang'),
            ),
          ],
        ),
      ),
    );
    email.dispose();
    name.dispose();
    if (payload == null || !mounted) return;
    setState(() => _busy = true);
    final result = await context.read<ApiClient>().inviteKoloniMember(
          koloniCode: widget.colony.koloniCode,
          email: payload.email,
          name: payload.name,
          roleCode: payload.roleCode,
        );
    if (!mounted) return;
    setState(() => _busy = false);
    if (!result.ok) {
      _snack(result.error ?? 'Undangan anggota gagal.');
      return;
    }
    if (widget.selectionMode && result.partnerId != null) {
      if (mounted) Navigator.of(context).pop(result.partnerId);
      return;
    }
    _snack('Undangan dikirim ke ${payload.email}.', ok: true);
    await _load();
  }

  Future<void> _changeRole(KoloniMember member) async {
    if (!_isManager) return;
    final membershipId = _membershipIdOf(member);
    if (membershipId <= 0) {
      _snack('ID keanggotaan tidak tersedia. Tutup dan buka lagi detail koloni.');
      return;
    }
    String roleCode = _koloniRoleCodes.contains(member.role) ? member.role : 'member';
    final picked = await showDialog<String>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (ctx, setLocalState) => AlertDialog(
          backgroundColor: _panel,
          title: Text('Ubah role · ${member.name}', style: const TextStyle(color: _text, fontWeight: FontWeight.w900, fontSize: 17)),
          content: DropdownButtonFormField<String>(
            initialValue: roleCode,
            dropdownColor: _panel2,
            decoration: _studioInput('Role baru'),
            items: [for (final role in _roleCodes) DropdownMenuItem(value: role, child: Text(_roleLabel(role), style: const TextStyle(color: _text)))],
            onChanged: (v) => setLocalState(() => roleCode = v ?? 'member'),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Batal', style: TextStyle(color: _muted))),
            FilledButton(onPressed: () => Navigator.of(ctx).pop(roleCode), style: FilledButton.styleFrom(backgroundColor: _accent, foregroundColor: const Color(0xFF06111E)), child: const Text('Simpan')),
          ],
        ),
      ),
    );
    if (picked == null || !mounted) return;
    setState(() => _busy = true);
    final result = await context.read<ApiClient>().setKoloniMemberRole(membershipId, roleCode: picked, koloniCode: widget.colony.koloniCode);
    if (!mounted) return;
    setState(() => _busy = false);
    if (!result.ok) {
      _snack(result.error ?? 'Gagal mengubah role anggota.');
      return;
    }
    _snack('Role ${member.name} diubah menjadi $picked.', ok: true);
    await _load();
  }

  Future<void> _removeMember(KoloniMember member) async {
    if (!_isManager) return;
    final membershipId = _membershipIdOf(member);
    if (membershipId <= 0) {
      _snack('ID keanggotaan tidak tersedia. Tutup dan buka lagi detail koloni.');
      return;
    }
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        backgroundColor: _panel,
        title: const Text('Hapus anggota?', style: TextStyle(color: _text, fontWeight: FontWeight.w900, fontSize: 17)),
        content: Text('${member.name} akan dikeluarkan dari ${widget.colony.koloniCode}. Tindakan ini tidak dapat dibatalkan.', style: const TextStyle(color: _muted, fontSize: 12)),
        actions: [
          TextButton(onPressed: () => Navigator.of(dialogContext).pop(false), child: const Text('Batal', style: TextStyle(color: _muted))),
          FilledButton(onPressed: () => Navigator.of(dialogContext).pop(true), style: FilledButton.styleFrom(backgroundColor: _err, foregroundColor: Colors.white), child: const Text('Hapus')),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() => _busy = true);
    final result = await context.read<ApiClient>().removeKoloniMember(membershipId, koloniCode: widget.colony.koloniCode);
    if (!mounted) return;
    setState(() => _busy = false);
    if (!result.ok) {
      _snack(result.error ?? 'Gagal menghapus anggota.');
      return;
    }
    _snack('${member.name} dikeluarkan dari koloni.', ok: true);
    await _load();
  }

  String _kindLabel(String kind) {
    switch (kind) {
      case 'koloni': return 'Koloni';
      case 'ratu': return 'Ratu';
      case 'umkm': return 'UMKM';
      case 'semut': return 'Semut';
      case 'member': return 'Member';
      case 'surveyor': return 'Surveyor';
      case 'driver': return 'Driver';
      default: return kind;
    }
  }

  @override
  Widget build(BuildContext context) {
    return DraggableScrollableSheet(
      initialChildSize: 0.75,
      minChildSize: 0.4,
      maxChildSize: 0.95,
      expand: false,
      builder: (context, scroll) => Container(
        padding: const EdgeInsets.fromLTRB(16, 10, 16, 0),
        decoration: const BoxDecoration(color: _panel, borderRadius: BorderRadius.vertical(top: Radius.circular(26))),
        child: Column(
          children: [
            Container(width: 46, height: 5, decoration: BoxDecoration(color: _line, borderRadius: BorderRadius.circular(99))),
            const SizedBox(height: 12),
            Row(
              children: [
                Container(
                  width: 40,
                  height: 40,
                  decoration: const BoxDecoration(color: _panel2, borderRadius: BorderRadius.all(Radius.circular(14))),
                  child: Icon(Icons.hive_rounded, color: _accent, size: 22),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(widget.colony.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(color: _text, fontWeight: FontWeight.w800, fontSize: 15)),
                      Text(widget.colony.koloniCode, style: const TextStyle(color: _muted, fontFamily: 'monospace', fontSize: 10)),
                    ],
                  ),
                ),
                IconButton(
                  tooltip: 'Tutup',
                  onPressed: () => Navigator.of(context).pop(),
                  icon: const Icon(Icons.close_rounded, color: _text),
                ),
              ],
            ),
            const Divider(color: _line, height: 18),
            Expanded(
              child: _loading
                  ? const Center(child: CircularProgressIndicator(color: _accent))
                  : _error != null
                      ? Center(child: Text(_error!, style: const TextStyle(color: _err)))
                      : ListView(
                          controller: scroll,
                          padding: const EdgeInsets.only(bottom: 24),
                          children: [
                            if (_detail!.ratuName.isNotEmpty) ...[
                              const Text('RATU', style: TextStyle(color: _muted, fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 1.6)),
                              const SizedBox(height: 6),
                              _memberRow(_detail!.ratuName, _detail!.ratuSemutId, _warm, 'RATU'),
                              const SizedBox(height: 12),
                            ],
                            Row(
                              children: [
                                const Text('ANGGOTA', style: TextStyle(color: _muted, fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 1.6)),
                                const Spacer(),
                                if (_isManager)
                                  Material(
                                    color: _panel2,
                                    borderRadius: BorderRadius.circular(11),
                                    clipBehavior: Clip.antiAlias,
                                    child: InkWell(
                                      onTap: _busy ? null : _inviteMember,
                                      child: const Padding(
                                        padding: EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                                        child: Row(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.person_add_alt_1_rounded, size: 15, color: _accent), SizedBox(width: 5), Text('Undang anggota', style: TextStyle(color: _accent, fontSize: 10, fontWeight: FontWeight.w800))]),
                                      ),
                                    ),
                                  ),
                              ],
                            ),
                            const SizedBox(height: 6),
                            Wrap(
                              spacing: 6,
                              runSpacing: 6,
                              children: _detail!.byKind.entries.map((e) => Chip(label: Text('${_kindLabel(e.key)} · ${e.value}', style: const TextStyle(color: _text, fontSize: 10, fontWeight: FontWeight.w700)), backgroundColor: _panel2, side: const BorderSide(color: _line))).toList(),
                            ),
                            const SizedBox(height: 10),
                            for (final m in _detail!.members)
                              _memberRow(m.name, m.semutId, m.kind == 'umkm' ? _warm : _accent, m.kind, member: _isManager ? m : null),
                          ],
                        ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _memberRow(String name, String semut, Color color, String kindLabel, {KoloniMember? member}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        children: [
          Container(
            width: 34,
            height: 34,
            alignment: Alignment.center,
            decoration: BoxDecoration(color: _panel2, borderRadius: BorderRadius.circular(10), border: Border.all(color: _line)),
            child: Text(name.isNotEmpty ? name.substring(0, 1).toUpperCase() : '?', style: const TextStyle(color: _accent, fontWeight: FontWeight.w800)),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(name.isNotEmpty ? name : '(tanpa nama)', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: _text, fontWeight: FontWeight.w700, fontSize: 12)),
                Text(semut, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: _muted, fontFamily: 'monospace', fontSize: 9)),
              ],
            ),
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
            decoration: BoxDecoration(color: color.withValues(alpha: 0.14), border: Border.all(color: color.withValues(alpha: 0.5)), borderRadius: BorderRadius.circular(999)),
            child: Text(kindLabel.toUpperCase(), style: TextStyle(color: color, fontSize: 8, fontWeight: FontWeight.w800, letterSpacing: 0.7)),
          ),
          if (member != null) ...[
            const SizedBox(width: 4),
            IconButton(
              tooltip: 'Ubah role',
              icon: const Icon(Icons.manage_accounts_rounded, size: 18, color: _accent),
              onPressed: _busy ? null : () => _changeRole(member),
            ),
            IconButton(
              tooltip: 'Hapus anggota',
              icon: const Icon(Icons.person_remove_alt_1_rounded, size: 18, color: _err),
              onPressed: _busy ? null : () => _removeMember(member),
            ),
          ],
        ],
      ),
    );
  }
}
