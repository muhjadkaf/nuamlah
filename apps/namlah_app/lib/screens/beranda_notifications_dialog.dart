import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../cart.dart';
import '../models.dart';
import '../theme.dart';

/// Tampilkan pop-up Notifikasi beranda (lonceng di banner).
/// Item yang bisa diklik → navigasi ke layar lebih dalam via [onOpenTarget].
Future<void> showBerandaNotifications(BuildContext context, void Function(String target, int? taskId) onOpenTarget) {
  return showDialog<void>(
    context: context,
    builder: (ctx) => _BerandaNotificationsDialog(onOpenTarget: onOpenTarget),
  );
}

IconData _iconFor(String key) => switch (key) {
      'community' => Icons.chat_bubble_rounded,
      'chatter' => Icons.forum_rounded,
      'activities' => Icons.today_rounded,
      'tasks' => Icons.task_alt_rounded,
      'trips' => Icons.two_wheeler_rounded,
      'cart' => Icons.shopping_bag_rounded,
      'bills' => Icons.receipt_long_rounded,
      _ => Icons.notifications_active_rounded,
    };

Color _tintFor(String key) => switch (key) {
      'community' => const Color(0xFFE9F0FF),
      'chatter' => const Color(0xFFEAF7EE),
      'activities' => const Color(0xFFFFF4E0),
      'tasks' => const Color(0xFFF2F7F0),
      'trips' => const Color(0xFFE7F5EB),
      'cart' => const Color(0xFFFFE8E0),
      'bills' => const Color(0xFFF3E9FF),
      _ => const Color(0xFFF0EDE4),
    };

class _BerandaNotificationsDialog extends StatefulWidget {
  const _BerandaNotificationsDialog({required this.onOpenTarget});
  final void Function(String target, int? taskId) onOpenTarget;

  @override
  State<_BerandaNotificationsDialog> createState() => _BerandaNotificationsDialogState();
}

class _BerandaNotificationsDialogState extends State<_BerandaNotificationsDialog> {
  late Future<BerandaNotifications> _future = _load();
  bool _marking = false;

  /// Muat dari server; bila gagal (backend belum di-update) fallback ke /api/social/unread.
  Future<BerandaNotifications> _load() async {
    final api = context.read<ApiClient>();
    final last = await api.lastReadTimes();
    try {
      return await api.fetchBerandaNotifications(
        since: last['beranda'],
        chat: last['chat'],
        forum: last['forum'],
        article: last['article'],
      );
    } catch (_) {
      final counts = await api.fetchUnread(
        chatSince: last['chat']?.isNotEmpty == true ? last['chat'] : null,
        forumSince: last['forum']?.isNotEmpty == true ? last['forum'] : null,
        articleSince: last['article']?.isNotEmpty == true ? last['article'] : null,
      );
      final items = <BerandaNotifItem>[];
      if (counts.dm > 0) items.add(BerandaNotifItem(title: 'DM tidak dibaca', sub: '${counts.dm} pesan langsung menunggu dibalas.', meta: '${counts.dm}', target: 'komunitas'));
      if (counts.forum > 0) items.add(BerandaNotifItem(title: 'Kabar Forum', sub: '${counts.forum} postingan forum baru.', meta: '${counts.forum}', target: 'komunitas'));
      if (counts.articleComments > 0) items.add(BerandaNotifItem(title: 'Komentar Artikel', sub: '${counts.articleComments} komentar baru.', meta: '${counts.articleComments}', target: 'komunitas'));
      if (counts.pendingLinks > 0) items.add(BerandaNotifItem(title: 'Jejaring Koloni', sub: '${counts.pendingLinks} link menunggu jawaban.', meta: '${counts.pendingLinks}', target: 'komunitas'));
      if (items.isEmpty) {
        return const BerandaNotifications(total: 0, sections: []);
      }
      return BerandaNotifications(total: counts.total, sections: [
        BerandaNotifSection(key: 'community', label: 'Pesan Komunitas', icon: 'community', count: counts.total, items: items),
      ]);
    }
  }

  /// Keranjang lokal (client-side) untuk role biasa — ditambahkan bila > 0.
  BerandaNotifSection? _localCartSection(BuildContext context) {
    final api = context.read<ApiClient>();
    final role = api.identity?.roleCode?.toLowerCase() ?? '';
    if (role == 'kasir' || role == 'agen') return null; // sudah dilayani server
    final cart = context.watch<CartStore>();
    if (cart.count == 0) return null;
    return BerandaNotifSection(
      key: 'cart',
      label: 'Keranjang Saya',
      icon: 'cart',
      count: cart.count,
      items: [
        BerandaNotifItem(
          title: '${cart.count} item di keranjang',
          sub: 'Total ${_rp(cart.total)} · buka Katalog untuk checkout',
          meta: '${cart.count}',
          target: 'checkout',
        ),
      ],
    );
  }

  static String _rp(num v) => 'Rp ${v.toStringAsFixed(0).replaceAllMapped(RegExp(r'(\d{1,3})(?=(\d{3})+(?!\d))'), (m) => '${m[1]}.')}';

  Future<void> _markAll() async {
    setState(() => _marking = true);
    try {
      await context.read<ApiClient>().markAllRead();
    } catch (_) {
      // abaikan — dialog tetap dimuat ulang
    }
    if (!mounted) return;
    setState(() {
      _marking = false;
      _future = _load();
    });
  }

  void _open(String target, [int? taskId]) {
    Navigator.of(context).pop();
    widget.onOpenTarget(target, taskId);
  }

  @override
  Widget build(BuildContext context) {
    final localCart = _localCartSection(context);
    return Dialog(
      insetPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 32),
      backgroundColor: Colors.transparent,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 460, maxHeight: 600),
        child: Container(
          decoration: BoxDecoration(
            color: kCream,
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: kInk, width: 1.8),
            boxShadow: const [BoxShadow(offset: Offset(4, 4), color: Color(0x33000000))],
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              // ── Header ────────────────────────────────────────────────
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 14, 6, 0),
                child: Row(
                  children: [
                    Container(
                      width: 42,
                      height: 42,
                      alignment: Alignment.center,
                      decoration: BoxDecoration(
                        color: kGold,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: kInk, width: 1.4),
                      ),
                      child: const Icon(Icons.notifications_rounded, color: kInk, size: 20),
                    ),
                    const SizedBox(width: 10),
                    const Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Notifikasi', style: TextStyle(fontSize: 15.5, fontWeight: FontWeight.w900, color: kInk)),
                          Text('Ketuk item untuk membuka detail', style: TextStyle(fontSize: 10, color: kMuted, fontWeight: FontWeight.w600)),
                        ],
                      ),
                    ),
                    IconButton(tooltip: 'Tutup', icon: const Icon(Icons.close_rounded), color: kInk, onPressed: () => Navigator.of(context).pop()),
                  ],
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 2, 16, 0),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.end,
                  children: [
                    TextButton.icon(
                      onPressed: _marking ? null : _markAll,
                      icon: const Icon(Icons.done_all_rounded, size: 17),
                      label: const Text('Tandai semua dibaca', style: TextStyle(fontWeight: FontWeight.w800, color: kDeep, fontSize: 11.5)),
                    ),
                  ],
                ),
              ),
              const Divider(height: 12, thickness: 1.2, indent: 16, endIndent: 16),
              // ── Daftar seksi ──────────────────────────────────────────
              Flexible(
                child: FutureBuilder<BerandaNotifications>(
                  future: _future,
                  builder: (context, snapshot) {
                    if (snapshot.connectionState != ConnectionState.done) {
                      return const Padding(
                        padding: EdgeInsets.symmetric(vertical: 34),
                        child: Column(
                          children: [
                            CircularProgressIndicator(strokeWidth: 2, color: kGreen),
                            SizedBox(height: 10),
                            Text('Memuat notifikasi…', style: TextStyle(fontSize: 12, color: kMuted, fontWeight: FontWeight.w600)),
                          ],
                        ),
                      );
                    }
                    final sections = <BerandaNotifSection>[
                      ...?snapshot.data?.sections,
                      if (localCart != null) localCart,
                    ];
                    if (sections.isEmpty) {
                      return const Padding(
                        padding: EdgeInsets.symmetric(vertical: 30, horizontal: 24),
                        child: Column(
                          children: [
                            Icon(Icons.notifications_off_rounded, size: 42, color: kMuted),
                            SizedBox(height: 10),
                            Text('Semua kabar sudah terbaca.', style: TextStyle(fontSize: 12.5, color: kMuted, fontWeight: FontWeight.w700)),
                          ],
                        ),
                      );
                    }
                    return ListView(
                      padding: const EdgeInsets.fromLTRB(12, 0, 12, 8),
                      shrinkWrap: true,
                      children: [for (final section in sections) _SectionBlock(section: section, onOpen: _open)],
                    );
                  },
                ),
              ),
              const Divider(height: 12, thickness: 1.2, indent: 16, endIndent: 16),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 0, 16, 14),
                child: Row(
                  children: [
                    const Expanded(
                      child: Text(
                        'Kabar muncul dari chatter, activities, tugas, keranjang, tagihan & komunitas.',
                        style: TextStyle(fontSize: 9.5, color: kMuted, fontWeight: FontWeight.w600),
                      ),
                    ),
                    const SizedBox(width: 10),
                    TextButton(
                      onPressed: () => Navigator.of(context).pop(),
                      child: const Text('Tutup', style: TextStyle(color: kMuted, fontWeight: FontWeight.w800)),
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

class _SectionBlock extends StatelessWidget {
  const _SectionBlock({required this.section, required this.onOpen});
  final BerandaNotifSection section;
  final void Function(String target, int? taskId) onOpen;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Container(
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: const Color(0xFFE4E8DE)),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(12, 10, 12, 6),
              child: Row(
                children: [
                  Container(
                    width: 28,
                    height: 28,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      color: _tintFor(section.key),
                      borderRadius: BorderRadius.circular(9),
                      border: Border.all(color: kInk, width: 1.1),
                    ),
                    child: Icon(_iconFor(section.key), size: 16, color: kInk),
                  ),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      section.label.toUpperCase(),
                      style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w900, color: kMuted, letterSpacing: 0.6),
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
                    decoration: BoxDecoration(color: kInk, borderRadius: BorderRadius.circular(20)),
                    child: Text(
                      '${section.count}',
                      style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w900, color: kGold),
                    ),
                  ),
                ],
              ),
            ),
            for (final item in section.items)
              InkWell(
                onTap: item.target.isEmpty ? null : () => onOpen(item.target, item.taskId),
                borderRadius: BorderRadius.circular(12),
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(12, 6, 10, 6),
                  child: Row(
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(item.title, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: kInk)),
                            if (item.sub.isNotEmpty)
                              Padding(
                                padding: const EdgeInsets.only(top: 2),
                                child: Text(item.sub, maxLines: 2, style: const TextStyle(fontSize: 10.5, color: kMuted, height: 1.3)),
                              ),
                          ],
                        ),
                      ),
                      if (item.meta.isNotEmpty) ...[
                        const SizedBox(width: 8),
                        Text(item.meta, style: const TextStyle(fontSize: 9, fontWeight: FontWeight.w800, color: kMuted)),
                      ],
                      const SizedBox(width: 4),
                      const Icon(Icons.chevron_right_rounded, size: 16, color: kMuted),
                    ],
                  ),
                ),
              ),
            const SizedBox(height: 4),
          ],
        ),
      ),
    );
  }
}
