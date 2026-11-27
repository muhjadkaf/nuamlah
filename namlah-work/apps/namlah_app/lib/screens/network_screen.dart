import 'package:flutter/material.dart';
import '../widgets/friendly_error.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import 'create_koloni_screen.dart';
import '../widgets/hero_banner.dart';

/// Jejaring Koloni — koneksi antar-koloni (`GET /api/koloni/network`).
class NetworkScreen extends StatefulWidget {
  const NetworkScreen({super.key});

  @override
  State<NetworkScreen> createState() => _NetworkScreenState();
}

class _ProposePayload {
  final String to;
  final String message;
  const _ProposePayload({required this.to, required this.message});
}

class _NetworkScreenState extends State<NetworkScreen> {
  final _banner = BannerCollapseController();
  List<KoloniNetworkNode> _network = const [];
  List<KoloniLinkRow> _links = const [];
  bool _loading = true;
  String? _error;
  final _search = TextEditingController();

  /// Putusan jejaring hanya untuk Ratu/admin.
  bool get _isManager {
    final role = context.read<ApiClient>().identity?.roleCode?.toLowerCase() ?? '';
    return role == 'admin' || role == 'ratu';
  }

  /// Backend: x_status = 'proposed' untuk pengajuan yang menunggu keputusan.
  bool _isPendingLink(KoloniLinkRow link) {
    final status = link.status.toLowerCase();
    return status == 'proposed' || status == 'pending';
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
    super.dispose();
  }

  List<KoloniNetworkNode> get _visibleNetwork {
    final q = _search.text.trim().toLowerCase();
    if (q.isEmpty) return _network;
    return _network.where((n) => '${n.name} ${n.koloniCode}'.toLowerCase().contains(q)).toList();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final result = await context.read<ApiClient>().fetchNetwork();
      if (!mounted) return;
      setState(() {
        _network = result.network;
        _links = result.links;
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

  /// Action yang diterima PATCH `/api/koloni/network/<id>`: approve / reject / withdraw.
  Future<void> _review(KoloniLinkRow link, String action) async {
    if (!_isManager) return;
    final result = await context.read<ApiClient>().reviewKoloniLink(link.id, action);
    if (!mounted) return;
    final label = switch (action) {
      'approve' => 'Disetujui.',
      'reject' => 'Ditolak.',
      'withdraw' => 'Dibatalkan.',
      _ => 'Keputusan tersimpan.',
    };
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(result.ok ? label : (result.error ?? 'Gagal memproses keterkaitan.'))));
    if (result.ok) await _load();
  }

  Widget _reviewButton(String label, Color color, VoidCallback onTap) {
    return Expanded(
      child: Material(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(11),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: Padding(padding: const EdgeInsets.symmetric(vertical: 9), child: Center(child: Text(label, style: TextStyle(color: color, fontSize: 11, fontWeight: FontWeight.w800)))),
        ),
      ),
    );
  }

  Future<void> _propose(KoloniNetworkNode? initialNode) async {
    final candidates = _network.where((n) => !n.isMe).toList();
    if (candidates.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Belum ada koloni lain yang bisa menjadi mitra aliansi.')));
      return;
    }
    KoloniNetworkNode selected = initialNode ?? candidates.first;
    final controller = TextEditingController();
    final composed = await showDialog<_ProposePayload>(
      context: context,
      builder: (dialogContext) {
        String validation = '';
        return StatefulBuilder(
          builder: (ctx, setLocalState) => AlertDialog(
            title: const Text('Ajukan Aliansi'),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Koloni tujuan', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: Color(0xFF6B7A6D), letterSpacing: 1)),
                const SizedBox(height: 6),
                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<KoloniNetworkNode>(
                        key: ValueKey(selected.koloniCode),
                        initialValue: selected,
                        isExpanded: true,
                        items: [for (final node in candidates) DropdownMenuItem(value: node, child: Text(node.name, overflow: TextOverflow.ellipsis, maxLines: 1))],
                        onChanged: (v) => setLocalState(() => selected = v ?? selected),
                      ),
                    ),
                    const SizedBox(width: 8),
                    IconButton.filledTonal(
                      tooltip: 'Buat koloni baru',
                      onPressed: () async {
                        final code = await Navigator.of(ctx).push<String>(
                          MaterialPageRoute(
                            builder: (_) => const CreateKoloniScreen(selectionMode: true),
                          ),
                        );
                        final clean = (code ?? '').trim();
                        if (clean.isEmpty) return;
                        setLocalState(() {
                          if (!candidates.any((n) => n.koloniCode == clean)) {
                            candidates.add(KoloniNetworkNode(
                              odooId: 0,
                              name: clean,
                              koloniCode: clean,
                              isMe: false,
                              isMega: false,
                              linked: false,
                              pending: null,
                              linkId: null,
                            ));
                          }
                          selected = candidates.firstWhere((n) => n.koloniCode == clean);
                        });
                      },
                      icon: const Icon(Icons.add_rounded),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: controller,
                  maxLines: 3,
                  decoration: const InputDecoration(hintText: 'Pesan untuk Ratu koloni tujuan…'),
                ),
                if (validation.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  Text(validation, style: const TextStyle(color: Color(0xFFB3372A), fontSize: 11.5, fontWeight: FontWeight.w700)),
                ],
              ],
            ),
            actions: [
              TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Batal')),
              FilledButton(
                onPressed: () {
                  final text = controller.text.trim();
                  if (text.isEmpty) {
                    setLocalState(() => validation = 'Tulis pesan singkat untuk Ratu koloni tujuan.');
                    return;
                  }
                  Navigator.of(ctx).pop(_ProposePayload(to: selected.koloniCode, message: text));
                },
                child: const Text('Kirim'),
              ),
            ],
          ),
        );
      },
    );
    controller.dispose();
    if (composed == null || !mounted) return;
    final result = await context.read<ApiClient>().proposeLink(toKoloniCode: composed.to, message: composed.message);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(result.ok ? 'Aliansi diajukan ke $composed.to.' : (result.error ?? 'Pengajuan gagal.'))));
    if (result.ok) await _load();
  }

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Jejaring Koloni',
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
              ? EmptyState(icon: '🛠', title: 'Sistem sedang sibuk', description: _error!, actionLabel: 'Muat ulang', onAction: _load)
              : RefreshIndicator(
                  onRefresh: _load,
                  color: kGreen,
                  child: ListView(
                    padding: const EdgeInsets.fromLTRB(14, 14, 14, 20),
                    children: [
                      SizedBox(
                        width: double.infinity,
                        child: FilledButton.icon(
                          onPressed: () => _propose(null),
                          icon: const Icon(Icons.hub_rounded),
                          label: const Text('Ajukan Aliansi'),
                          style: FilledButton.styleFrom(backgroundColor: kDeep, minimumSize: const Size.fromHeight(50)),
                        ),
                      ),
                      const SizedBox(height: 12),
                      const Text('KONEKSI ANTAR KOLONI', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w900, color: kGreen, letterSpacing: 0.6)),
                      const SizedBox(height: 8),
                      Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: TextField(
                          controller: _search,
                          onChanged: (_) => setState(() {}),
                          decoration: const InputDecoration(hintText: 'Cari koloni (nama atau kode)…', prefixIcon: Icon(Icons.search_rounded), isDense: true),
                        ),
                      ),
                      for (final node in _visibleNetwork.where((n) => !n.isMe))
                        Card(
                          child: ListTile(
                            leading: CircleAvatar(backgroundColor: node.linked ? kGreen : const Color(0xFFEAF1EA), child: Text(node.koloniCode.isNotEmpty ? node.koloniCode.substring(0, 1).toUpperCase() : '?', style: TextStyle(color: node.linked ? Colors.white : kDeep, fontWeight: FontWeight.w900))),
                            title: Text(node.name, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w800, color: kDeep)),
                            subtitle: Text([if (node.isMega) 'Mega Koloni', node.koloniCode].join(' · '), style: const TextStyle(fontSize: 10, color: kMuted)),
                            trailing: node.linked
                                ? const Chip(label: Text('APPROVED', style: TextStyle(fontSize: 9, color: Colors.white)), backgroundColor: kGreen, side: BorderSide.none, visualDensity: VisualDensity.compact)
                                : node.pending != null
                                    ? const Chip(label: Text('PENDING', style: TextStyle(fontSize: 9, color: Color(0xFF8A5A00))), backgroundColor: Color(0xFFFBF3D9), side: BorderSide.none, visualDensity: VisualDensity.compact)
                                    : TextButton(onPressed: () => _propose(node), child: const Text('Ajukan', style: TextStyle(fontWeight: FontWeight.w800))),
                          ),
                        ),
                      const SizedBox(height: 10),
                      FilledButton.icon(
                        onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CreateKoloniScreen())),
                        icon: const Icon(Icons.add_rounded),
                        label: const Text('Buat Koloni Baru'),
                        style: FilledButton.styleFrom(backgroundColor: kDeep, minimumSize: const Size.fromHeight(48)),
                      ),
                      const SizedBox(height: 18),
                      const Text('RIWAYAT LINK', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w900, color: kGreen, letterSpacing: 0.6)),
                      const SizedBox(height: 8),
                      if (_links.isEmpty) const Text('Belum ada riwayat keterkaitan.', style: TextStyle(fontSize: 11, color: kMuted)),
                      for (final link in _links)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 8),
                          child: Card(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                ListTile(
                                  leading: const Icon(Icons.link_rounded, color: kDeep),
                                  title: Text('${link.fromCode} ↔ ${link.toCode}', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: kDeep)),
                                  subtitle: Text([link.status, if (link.message.isNotEmpty) link.message, timeAgo(link.createdAt)].join(' · '), style: const TextStyle(fontSize: 10, color: kMuted)),
                                  trailing: Chip(
                                    label: Text(link.status.toUpperCase(), style: TextStyle(fontSize: 9, color: link.status == 'approved' ? Colors.white : kDeep)),
                                    backgroundColor: link.status == 'approved' ? kGreen : const Color(0xFFFBF3D9),
                                    side: BorderSide.none,
                                    visualDensity: VisualDensity.compact,
                                  ),
                                ),
                                if (_isManager && _isPendingLink(link))
                                  Padding(
                                    padding: const EdgeInsets.fromLTRB(12, 0, 12, 10),
                                    child: Row(
                                      children: [
                                        _reviewButton('Setuju', kGreen, () => _review(link, 'approve')),
                                        const SizedBox(width: 8),
                                        _reviewButton('Tolak', const Color(0xFFB3372A), () => _review(link, 'reject')),
                                        const SizedBox(width: 8),
                                        _reviewButton('Batalkan', kDeep, () => _review(link, 'withdraw')),
                                      ],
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
          ),
        ],
      ),
    );
  }
}
