import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import '../widgets/friendly_error.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';
import '../widgets/chatter_sheet.dart';
import '../widgets/empty_state.dart';
import '../widgets/product_image.dart';

/// Validasi Ratu — antrean submission produk (`GET /api/products/submissions?scope=queue`).
class RatuScreen extends StatefulWidget {
  const RatuScreen({super.key});

  @override
  State<RatuScreen> createState() => _RatuScreenState();
}

class _RatuScreenState extends State<RatuScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tab;
  final _banner = BannerCollapseController();
  List<ProductSubmission> _pending = const [];
  List<ProductSubmission> _published = const [];
  List<ProductSubmission> _rejected = const [];
  List<Map<String, dynamic>> _roleTasks = const [];
  List<Map<String, dynamic>> _roleMemory = const [];
  List<Map<String, dynamic>> _joinTasks = const [];
  bool _loading = true;
  String? _error;
  final Set<int> _busy = {};

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 4, vsync: this);
    _load();
  }

  @override
  void dispose() {
    _banner.dispose();
    _tab.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    try {
      final results = await Future.wait([
        api.fetchSubmissionQueue(status: 'pending'),
        api.fetchSubmissionQueue(status: 'published'),
        api.fetchSubmissionQueue(status: 'rejected'),
      ]);
      List<Map<String, dynamic>> roleTasks = const [];
      List<Map<String, dynamic>> roleMemory = const [];
      try {
        final queue = await api.fetchRoleQueue();
        roleTasks = queue.tasks;
        roleMemory = queue.memory;
      } catch (_) {
        /* antrean role opsional — tidak menggagalkan layar */
      }
      List<Map<String, dynamic>> joinTasks = const [];
      try {
        joinTasks = await api.fetchColonyJoinRequests(scope: 'queue');
      } catch (_) {
        /* antrean koloni opsional — tidak menggagalkan layar */
      }
      if (!mounted) return;
      setState(() {
        _pending = results[0];
        _published = results[1];
        _rejected = results[2];
        _roleTasks = roleTasks;
        _roleMemory = roleMemory;
        _joinTasks = joinTasks;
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

  Future<void> _decideRole(
    int? taskId,
    String? requestId,
    String action,
  ) async {
    final api = context.read<ApiClient>();
    if (taskId == null && (requestId == null || requestId.isEmpty)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Item tidak valid — muat ulang halaman.')),
      );
      return;
    }
    final result = taskId != null
        ? await api.decideRoleTask(taskId, action)
        : await api.decideRoleRequest(requestId!, action);
    if (!mounted) return;
    if (result.ok) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            action == 'approve'
                ? 'Role disetujui — task selesai.'
                : 'Role ditolak — task selesai.',
          ),
        ),
      );
      await _load();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(result.error ?? 'Keputusan gagal.')),
      );
    }
  }

  Future<void> _decideJoin(int taskId, String action) async {
    final api = context.read<ApiClient>();
    final result = await api.decideColonyJoinRequest(taskId, action);
    if (!mounted) return;
    if (result.ok) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            action == 'approve'
                ? 'Permintaan diterima — anggota pindah koloni.'
                : 'Permintaan ditolak.',
          ),
        ),
      );
      await _load();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(result.error ?? 'Keputusan gagal.')),
      );
    }
  }

  Future<void> _patch(
    ProductSubmission item,
    String action, {
    String? reason,
    Map<String, dynamic>? edits,
  }) async {
    setState(() => _busy.add(item.id));
    final result = await context.read<ApiClient>().patchSubmission(
      item.id,
      action,
      reason: reason,
      edits: edits,
    );
    if (!mounted) return;
    setState(() => _busy.remove(item.id));
    if (result.ok) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            action == 'publish'
                ? '"${item.name}" terbit di katalog.'
                : '"${item.name}" ditolak.',
          ),
        ),
      );
      await _load();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(result.error ?? 'Validasi gagal.')),
      );
    }
  }

  Future<void> _openChatter(ProductSubmission item) {
    return showChatterSheet(context, model: 'x_namlah.product.submission', resId: item.id, title: item.name);
  }

  Future<void> _publishSheet(ProductSubmission item) async {
    List<ColonyOption> kolonis = const [];
    try {
      final page = await context.read<ApiClient>().fetchColonies(limit: 200);
      kolonis = page.colonies;
    } catch (_) {
      /* koloni gagal dimuat — tetap bisa diterbitkan */
    }
    if (!mounted) return;
    final result = await showModalBottomSheet<Map<String, dynamic>>(
      context: context,
      isScrollControlled: true,
      backgroundColor: kCream,
      showDragHandle: true,
      builder: (_) => _PublishSheet(item: item, kolonis: kolonis),
    );
    if (result == null) return;
    final edits = <String, dynamic>{
      'name': result['name'],
      'price': result['price'],
      'uom': result['uom'],
      'koloniCode': result['koloniCode'] ?? '',
      if ((result['category'] as String?)?.isNotEmpty ?? false) 'category': result['category'],
      if ((result['image'] as String?)?.isNotEmpty ?? false) 'image': result['image'],
      'notes': result['notes'] ?? '',
    };
    await _patch(item, 'publish', edits: edits);
  }

  Future<void> _rejectDialog(ProductSubmission item) async {
    final controller = TextEditingController();
    final reason = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Alasan penolakan'),
        content: TextField(
          controller: controller,
          maxLines: 3,
          decoration: const InputDecoration(
            hintText: 'Mis. foto buram, harga tidak wajar…',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Batal'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(controller.text.trim()),
            child: const Text('Tolak'),
          ),
        ],
      ),
    );
    controller.dispose();
    if (reason != null && mounted) await _patch(item, 'reject', reason: reason);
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
                pageTitle: 'Aktivitas Koloni',
                onBack: () => Navigator.of(context).maybePop(),
                controls: Padding(
                  padding: const EdgeInsets.fromLTRB(0, 0, 0, 10),
                  child: TabBar(
                    controller: _tab,
                    labelColor: kInk,
                    unselectedLabelColor: kMuted,
                    indicatorColor: kDeep,
                    isScrollable: true,
                    tabAlignment: TabAlignment.start,
                    tabs: [
                      Tab(text: 'Perlu Validasi (${_pending.length})'),
                      const Tab(text: 'Terbit'),
                      const Tab(text: 'Ditolak'),
                      Tab(
                        text:
                            'Permintaan (${_roleTasks.length + _joinTasks.length + _roleMemory.length})',
                      ),
                    ],
                  ),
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
                        title: 'Sistem sedang sibuk',
                        description: _error!,
                        actionLabel: 'Muat ulang',
                        onAction: _load,
                      )
                    : TabBarView(
                        controller: _tab,
                        children: [
                          _SubmissionList(
                            items: _pending,
                            busy: _busy,
                            onPublish: (i) => _publishSheet(i),
                            onReject: _rejectDialog,
                            emptyLabel: 'Semua produk sudah divalidasi.',
                            onChatter: (i) => _openChatter(i),
                          ),
                          _SubmissionList(
                            items: _published,
                            busy: _busy,
                            onPublish: null,
                            onReject: null,
                            emptyLabel: 'Belum ada produk terbit.',
                            onChatter: (i) => _openChatter(i),
                          ),
                          _SubmissionList(
                            items: _rejected,
                            busy: _busy,
                            onPublish: null,
                            onReject: null,
                            emptyLabel: 'Tidak ada produk ditolak.',
                            onChatter: (i) => _openChatter(i),
                          ),
                          _RoleQueueList(
                            tasks: _roleTasks,
                            memory: _roleMemory,
                            onDecide: _decideRole,
                            joinTasks: _joinTasks,
                            onDecideJoin: _decideJoin,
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

/// Review lengkap produk — Foto, Deskripsi, Harga dan terbitkan.
class _PublishSheet extends StatefulWidget {
  const _PublishSheet({required this.item, required this.kolonis});

  final ProductSubmission item;
  final List<ColonyOption> kolonis;

  @override
  State<_PublishSheet> createState() => _PublishSheetState();
}

class _PublishSheetState extends State<_PublishSheet> {
  late final TextEditingController _nameCtrl;
  late final TextEditingController _priceCtrl;
  late final TextEditingController _uomCtrl;
  late final TextEditingController _categoryCtrl;
  late final TextEditingController _notesCtrl;
  late String _selectedKoloni;
  String? _imageDataUri;

  ProductSubmission get item => widget.item;

  @override
  void initState() {
    super.initState();
    _nameCtrl = TextEditingController(
      text: item.barcodeMatch ? item.name : (item.name.startsWith('Produk Baru') || item.name.startsWith('Produk #') ? '' : item.name),
    );
    _priceCtrl = TextEditingController(text: item.price > 0 ? item.price.toStringAsFixed(0) : '');
    _uomCtrl = TextEditingController(text: item.uom.isNotEmpty ? item.uom : 'Unit');
    _categoryCtrl = TextEditingController(text: item.category);
    _notesCtrl = TextEditingController(text: item.notes);
    _selectedKoloni = item.koloniCode;
  }

  @override
  void dispose() {
    _nameCtrl.dispose();
    _priceCtrl.dispose();
    _uomCtrl.dispose();
    _categoryCtrl.dispose();
    _notesCtrl.dispose();
    super.dispose();
  }

  Future<void> _pickImage(ImageSource source) async {
    try {
      final picked = await ImagePicker().pickImage(source: source, maxWidth: 1280, imageQuality: 82, maxHeight: 1280);
      if (picked == null) return;
      final bytes = await picked.readAsBytes();
      final ext = picked.path.split('.').last.toLowerCase();
      final mime = ext == 'png' ? 'png' : (ext == 'webp' ? 'webp' : 'jpeg');
      if (!mounted) return;
      setState(() => _imageDataUri = 'data:image/$mime;base64,${base64Encode(bytes)}');
    } catch (_) {/* abaikan */}
  }

  @override
  Widget build(BuildContext context) {
    final koloniCodes = <String>['', ...widget.kolonis.map((k) => k.koloniCode)];
    final shownImage = _imageDataUri ?? item.image;
    return Padding(
      padding: EdgeInsets.fromLTRB(18, 4, 18, MediaQuery.of(context).viewInsets.bottom + 16),
      child: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                const Icon(Icons.fact_check_rounded, size: 20, color: kDeep),
                const SizedBox(width: 8),
                Expanded(child: Text(item.barcodeMatch ? 'Verifikasi produk terdaftar' : 'Produk baru — tulis nama', style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: kDeep))),
              ],
            ),
            const SizedBox(height: 10),
            if (item.barcode.isNotEmpty)
              DecoratedBox(
                decoration: BoxDecoration(color: item.barcodeMatch ? const Color(0xFFE8F4EC) : const Color(0xFFFBF3D9), borderRadius: BorderRadius.circular(10)),
                child: Padding(
                  padding: const EdgeInsets.all(10),
                  child: Row(
                    children: [
                      Icon(item.barcodeMatch ? Icons.check_circle_rounded : Icons.new_releases_rounded, size: 18, color: item.barcodeMatch ? kGreen : const Color(0xFF8A6D1A)),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          item.barcodeMatch
                              ? 'Barcode terdaftar → ${item.linkedProductName.isNotEmpty ? item.linkedProductName : item.name}'
                              : 'Barcode ${item.barcode} — belum ada di database. Ratu menulis nama & menerbitkan sebagai produk baru.',
                          style: const TextStyle(fontSize: 10.5, color: kInk, height: 1.35),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            const SizedBox(height: 10),
            // ─── FOTO ─────────────────────────────────────────────
            Row(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                ClipRRect(
                  borderRadius: BorderRadius.circular(12),
                  child: ProductImage(image: shownImage, width: 88, height: 88, borderRadius: BorderRadius.circular(12)),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          const Icon(Icons.photo_camera_outlined, size: 16, color: kDeep),
                          const SizedBox(width: 6),
                          const Text('FOTO PRODUK', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w900, letterSpacing: 1.1, color: kDeep)),
                          const SizedBox(width: 6),
                          if (_imageDataUri != null)
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                              decoration: BoxDecoration(color: kGold, borderRadius: BorderRadius.circular(8)),
                              child: const Text('Foto baru', style: TextStyle(fontSize: 8.5, fontWeight: FontWeight.w900, color: kInk)),
                            ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Row(
                        children: [
                          OutlinedButton.icon(onPressed: () => _pickImage(ImageSource.gallery), icon: const Icon(Icons.photo_library_rounded, size: 16), label: const Text('Galeri')),
                          const SizedBox(width: 6),
                          OutlinedButton.icon(onPressed: () => _pickImage(ImageSource.camera), icon: const Icon(Icons.photo_camera_rounded, size: 16), label: const Text('Kamera')),
                        ],
                      ),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            TextField(controller: _nameCtrl, textCapitalization: TextCapitalization.words, decoration: const InputDecoration(labelText: 'Nama produk *')),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(flex: 2, child: TextField(controller: _priceCtrl, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Harga', prefixText: 'Rp '))),
                const SizedBox(width: 10),
                Expanded(child: TextField(controller: _uomCtrl, decoration: const InputDecoration(labelText: 'Satuan'))),
              ],
            ),
            const SizedBox(height: 10),
            TextField(controller: _categoryCtrl, decoration: const InputDecoration(labelText: 'Kategori')),
            const SizedBox(height: 10),
            // ─── DESKRIPSI ────────────────────────────────────────
            TextField(
              controller: _notesCtrl,
              minLines: 2,
              maxLines: 4,
              textCapitalization: TextCapitalization.sentences,
              decoration: const InputDecoration(labelText: 'Deskripsi', hintText: 'Kondisi, bahan, ukuran…'),
            ),
            const SizedBox(height: 10),
            const Text('KOLONI TUJUAN', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: kMuted, letterSpacing: 1.1)),
            const SizedBox(height: 6),
            DropdownButtonFormField<String>(
              initialValue: _selectedKoloni,
              decoration: const InputDecoration(labelText: 'Koloni (terima)', hintText: 'Global atau pilih koloni'),
              isExpanded: true,
              items: [
                for (final code in koloniCodes)
                  DropdownMenuItem(value: code, child: Text(code.isEmpty ? 'Global (semua koloni)' : code, overflow: TextOverflow.ellipsis)),
              ],
              onChanged: (v) => setState(() => _selectedKoloni = v ?? _selectedKoloni),
            ),
            const SizedBox(height: 6),
            // ─── CHATTER ──────────────────────────────────────────
            TextButton.icon(
              onPressed: () => showChatterSheet(context, model: 'x_namlah.product.submission', resId: item.id, title: item.name),
              icon: const Icon(Icons.forum_rounded, size: 18, color: kMuted),
              label: const Text('Lihat / kirim pesan chatter', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, color: kMuted)),
            ),
            const SizedBox(height: 8),
            FilledButton.icon(
              onPressed: () {
                final name = _nameCtrl.text.trim();
                if (name.length < 2) {
                  ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Nama produk wajib diisi.')));
                  return;
                }
                Navigator.of(context).pop({
                  'name': name,
                  'price': double.tryParse(_priceCtrl.text.trim().replaceAll('.', '').replaceAll(',', '.')) ?? 0,
                  'uom': _uomCtrl.text.trim().isEmpty ? 'Unit' : _uomCtrl.text.trim(),
                  'category': _categoryCtrl.text.trim(),
                  'koloniCode': _selectedKoloni,
                  'notes': _notesCtrl.text.trim(),
                  'image': _imageDataUri,
                });
              },
              icon: const Icon(Icons.published_with_changes_rounded, size: 18),
              label: const Text('Simpan & Terbitkan'),
              style: FilledButton.styleFrom(backgroundColor: kGreen, foregroundColor: Colors.white, padding: const EdgeInsets.symmetric(vertical: 13)),
            ),
            const SizedBox(height: 6),
            TextButton(
              onPressed: () => Navigator.of(context).pop(),
              child: const Text('Batal'),
            ),
          ],
        ),
      ),
    );
  }
}

class _RoleQueueList extends StatelessWidget {
  final List<Map<String, dynamic>> tasks;
  final List<Map<String, dynamic>> memory;
  final List<Map<String, dynamic>> joinTasks;
  final Future<void> Function(int taskId, String action)? onDecideJoin;
  final Future<void> Function(int? taskId, String? requestId, String action)
  onDecide;

  const _RoleQueueList({
    required this.tasks,
    required this.memory,
    required this.onDecide,
    this.joinTasks = const [],
    this.onDecideJoin,
  });

  @override
  Widget build(BuildContext context) {
    if (tasks.isEmpty && memory.isEmpty && joinTasks.isEmpty) {
      return const EmptyState(
        icon: '👤',
        title: 'Tidak ada pengajuan',
        description:
            'Pengajuan role & pengajuan bergabung anggota akan muncul di sini sebagai task project.',
      );
    }
    return ListView(
      padding: const EdgeInsets.all(12),
      children: [
        if (joinTasks.isNotEmpty) ...[
          const Padding(
            padding: EdgeInsets.only(top: 2, bottom: 6),
            child: Text(
              'Pengajuan Bergabung Koloni',
              style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.w900,
                letterSpacing: 0.4,
                color: kMuted,
              ),
            ),
          ),
          for (final t in joinTasks)
            _roleCard(
              context,
              title: '${t['x_namlah_semut_id'] ?? ''} ingin bergabung',
              subtitle:
                  '${t['name'] ?? ''} · ${timeAgo('${t['create_date'] ?? ''}')}',
              taskId: (t['id'] as num?)?.toInt(),
              requestId: null,
              join: true,
            ),
        ],
        if (tasks.isNotEmpty) ...[
          const Padding(
            padding: EdgeInsets.only(top: 10, bottom: 6),
            child: Text(
              'Pengajuan Role',
              style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.w900,
                letterSpacing: 0.4,
                color: kMuted,
              ),
            ),
          ),
          for (final t in tasks)
            _roleCard(
              context,
              title:
                  '${t['x_namlah_semut_id'] ?? ''} → ${t['x_namlah_role_code'] ?? ''}',
              subtitle:
                  '${t['name'] ?? ''} · ${timeAgo('${t['create_date'] ?? ''}')}',
              taskId: (t['id'] as num?)?.toInt(),
              requestId: null,
            ),
        ],
        for (final m in memory)
          _roleCard(
            context,
            title: '${m['semutId'] ?? ''} → ${m['roleCode'] ?? ''}',
            subtitle:
                '${m['status'] ?? ''} · ${timeAgo('${m['createdAt'] ?? ''}')}',
            taskId: null,
            requestId: '${m['id'] ?? ''}',
          ),
      ],
    );
  }

  Widget _roleCard(
    BuildContext context, {
    required String title,
    required String subtitle,
    required int? taskId,
    required String? requestId,
    bool join = false,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: const TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w800,
                  color: kDeep,
                ),
              ),
              const SizedBox(height: 2),
              Text(
                subtitle,
                style: const TextStyle(fontSize: 10, color: kMuted),
              ),
              const SizedBox(height: 8),
              Row(
                mainAxisAlignment: MainAxisAlignment.end,
                children: [
                  OutlinedButton(
                    onPressed: () =>
                        (join && taskId != null && onDecideJoin != null)
                        ? onDecideJoin!(taskId, 'reject')
                        : onDecide(taskId, requestId, 'reject'),
                    child: const Text('Tolak'),
                  ),
                  const SizedBox(width: 8),
                  FilledButton(
                    onPressed: () =>
                        (join && taskId != null && onDecideJoin != null)
                        ? onDecideJoin!(taskId, 'approve')
                        : onDecide(taskId, requestId, 'approve'),
                    style: FilledButton.styleFrom(backgroundColor: kGreen),
                    child: const Text('Terima'),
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

class _SubmissionList extends StatelessWidget {
  final List<ProductSubmission> items;
  final Set<int> busy;
  final Future<void> Function(ProductSubmission item)? onPublish;
  final Future<void> Function(ProductSubmission item)? onReject;
  final void Function(ProductSubmission item)? onChatter;
  final String emptyLabel;

  const _SubmissionList({
    required this.items,
    required this.busy,
    required this.onPublish,
    required this.onReject,
    required this.emptyLabel,
    this.onChatter,
  });

  @override
  Widget build(BuildContext context) {
    if (items.isEmpty) {
      return EmptyState(
        icon: '📦',
        title: 'Belum ada produk',
        description: emptyLabel,
      );
    }
    return ListView.separated(
      padding: const EdgeInsets.all(12),
      itemCount: items.length,
      separatorBuilder: (_, __) => const SizedBox(height: 10),
      itemBuilder: (context, index) {
        final item = items[index];
        final isBusy = busy.contains(item.id);
        return Card(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    ProductImage(
                      image: item.image,
                      width: 52,
                      height: 52,
                      borderRadius: BorderRadius.circular(12),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            item.name,
                            style: const TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w800,
                              color: kDeep,
                            ),
                          ),
                          Text(
                            [
                              if (item.submittedByName.isNotEmpty)
                                item.submittedByName,
                              if (item.storeName.isNotEmpty) item.storeName,
                              timeAgo(item.createdAt),
                            ].join(' · '),
                            style: const TextStyle(fontSize: 10, color: kMuted),
                          ),
                          Text(
                            rupiah(item.price),
                            style: const TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w900,
                              color: kGreen,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                if (item.barcode.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Wrap(
                    spacing: 6,
                    runSpacing: 4,
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 3,
                        ),
                        decoration: BoxDecoration(
                          color: item.barcodeMatch
                              ? const Color(0xFFE8F4EC)
                              : const Color(0xFFFBF3D9),
                          borderRadius: BorderRadius.circular(999),
                        ),
                        child: Text(
                          item.barcodeMatch ? 'BC terdaftar' : 'BC baru',
                          style: const TextStyle(
                            fontSize: 9,
                            fontWeight: FontWeight.w800,
                            color: kDeep,
                          ),
                        ),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 3,
                        ),
                        decoration: BoxDecoration(
                          color: const Color(0xFFEDEFF1),
                          borderRadius: BorderRadius.circular(999),
                        ),
                        child: Text(
                          'BC ${item.barcode}',
                          style: const TextStyle(
                            fontSize: 9,
                            fontWeight: FontWeight.w700,
                            color: kMuted,
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
                if (item.notes.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Text(
                    item.notes,
                    style: const TextStyle(fontSize: 11, color: kInk),
                  ),
                ],
                if (item.status == 'rejected' &&
                    item.rejectionReason.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Text(
                    'Alasan: ${item.rejectionReason}',
                    style: const TextStyle(
                      fontSize: 10,
                      color: Color(0xFFB3372A),
                    ),
                  ),
                ],
                if (onPublish != null || onReject != null || onChatter != null) ...[
                  const SizedBox(height: 8),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.end,
                    children: [
                      if (onChatter != null)
                        IconButton(
                          onPressed: isBusy ? null : () => onChatter!(item),
                          tooltip: 'Chatter',
                          icon: const Icon(Icons.forum_rounded, size: 18, color: kMuted),
                        ),
                      if (onReject != null) ...[
                        OutlinedButton(
                          onPressed: isBusy ? null : () => onReject!(item),
                          child: const Text('Tolak'),
                        ),
                        if (onPublish != null) const SizedBox(width: 8),
                      ],
                      if (onPublish != null)
                        FilledButton(
                          onPressed: isBusy ? null : () => onPublish!(item),
                          style: FilledButton.styleFrom(backgroundColor: kGreen),
                          child: const Text('Terbitkan'),
                        ),
                    ],
                  ),
                ],
              ],
            ),
          ),
        );
      },
    );
  }
}
