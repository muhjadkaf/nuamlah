import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../home_shell_scope.dart';
import '../models.dart';
import '../widgets/hero_banner.dart';
import '../theme.dart';

/// Notifikasi — mirror Figma `Komunitas · Notifikasi` + kontrak `GET /api/social/unread`.
class NotifikasiScreen extends StatefulWidget {
  final VoidCallback onOpenKomunitas;
  final VoidCallback onOpenAktivitas;

  const NotifikasiScreen({super.key, required this.onOpenKomunitas, required this.onOpenAktivitas});

  @override
  State<NotifikasiScreen> createState() => _NotifikasiScreenState();
}

class _NotifikasiScreenState extends State<NotifikasiScreen> {
  UnreadCounts _counts = const UnreadCounts();
  bool _loading = true;
  bool _marking = false;
  String? _error;
  final _banner = BannerCollapseController();

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    try {
      final last = await api.lastReadTimes();
      final counts = await api.fetchUnread(
        chatSince: last['chat']?.isNotEmpty == true ? last['chat'] : null,
        forumSince: last['forum']?.isNotEmpty == true ? last['forum'] : null,
        articleSince: last['article']?.isNotEmpty == true ? last['article'] : null,
      );
      if (!mounted) return;
      setState(() {
        _counts = counts;
        _loading = false;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = 'Gagal memuat notifikasi — tarik ke bawah untuk coba lagi.';
      });
    }
  }

  Future<void> _markAll() async {
    setState(() => _marking = true);
    await context.read<ApiClient>().markAllRead();
    await _load();
    if (!mounted) return;
    setState(() => _marking = false);
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Semua ditandai dibaca.')));
  }

  @override
  Widget build(BuildContext context) {
    final total = _counts.total;

    return Scaffold(
      backgroundColor: kCream,
      body: NotificationListener<ScrollNotification>(
        onNotification: _banner.handleScroll,
        child: Column(
          children: [
            AppHeroBanner(
              controller: _banner,
              pageTitle: total > 0 ? 'Notifikasi · $total baru' : 'Notifikasi',
              onBack: () => Navigator.of(context).maybePop(),
              trailing: [
                HeroIconButton(
                  icon: Icons.person_rounded,
                  onTap: () {
                    final shell = HomeShellScope.of(context);
                    shell.onOpenAkun();
                    Navigator.of(context).maybePop();
                  },
                  tooltip: 'Akun',
                ),
              ],
            ),
            Expanded(
              child: _loading
                  ? const Center(child: CircularProgressIndicator(color: kGreen))
                  : RefreshIndicator(
              onRefresh: _load,
              color: kGreen,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(14, 14, 14, 20),
                children: [
                  if (_error != null) ...[
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(10),
                      margin: const EdgeInsets.only(bottom: 10),
                      decoration: BoxDecoration(color: const Color(0x1FFB6F5B), borderRadius: BorderRadius.circular(12)),
                      child: Row(
                        children: [
                          Expanded(child: Text(_error!, style: const TextStyle(color: Color(0xFFFFB4A6), fontSize: 11.5, fontWeight: FontWeight.w600))),
                          IconButton(tooltip: 'Coba lagi', onPressed: () { setState(() => _loading = true); _load(); }, icon: const Icon(Icons.refresh_rounded, color: Color(0xFFFFB4A6))),
                        ],
                      ),
                    ),
                  ],
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text('Menunggu dibacanya', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: kMuted)),
                      TextButton.icon(
                        onPressed: _marking ? null : _markAll,
                        icon: const Icon(Icons.done_all_rounded),
                        label: const Text('Tandai semua dibaca', style: TextStyle(fontWeight: FontWeight.w800, color: kGold)),
                        style: TextButton.styleFrom(foregroundColor: kGold),
                      ),
                    ],
                  ),
                  if (total == 0 && _error == null)
                    const Padding(
                      padding: EdgeInsets.symmetric(vertical: 24),
                      child: Text('Semua kabar sudah terbaca.', textAlign: TextAlign.center, style: TextStyle(fontSize: 12, color: kMuted)),
                    ),
                  _NotifRow(
                    icon: '💬',
                    bg: const Color(0xFFE9F0FF),
                    title: 'DM tidak dibaca',
                    body: _counts.dm > 0 ? '${_counts.dm} pesan langsung menunggu dibalas.' : 'Tidak ada pesan baru.',
                    dot: _counts.dm > 0,
                    onTap: widget.onOpenKomunitas,
                  ),
                  _NotifRow(
                    icon: '🍎',
                    bg: const Color(0xFFFFE8E0),
                    title: 'Ratu · Validasi produk',
                    body: 'Periksa antrean Perlu Validasi di Aktivitas.',
                    dot: false,
                    onTap: widget.onOpenAktivitas,
                  ),
                  _NotifRow(
                    icon: '📰',
                    bg: const Color(0xFFFFF4E0),
                    title: 'Komentar di Artikel',
                    body: _counts.articleComments > 0 ? '${_counts.articleComments} komentar baru pada artikel koloni.' : 'Tidak ada komentar baru.',
                    dot: _counts.articleComments > 0,
                    onTap: widget.onOpenKomunitas,
                  ),
                  _NotifRow(
                    icon: '🤝',
                    bg: const Color(0xFFEEF8EE),
                    title: 'Jejaring Koloni',
                    body: _counts.pendingLinks > 0 ? '${_counts.pendingLinks} link koloni menunggu jawaban Ratu.' : 'Tidak ada jejaring menunggu.',
                    dot: _counts.pendingLinks > 0,
                    onTap: widget.onOpenKomunitas,
                  ),
                  _NotifRow(
                    icon: '💬',
                    bg: const Color(0xFFEEF8EE),
                    title: 'Kabar Forum',
                    body: _counts.forum > 0 ? '${_counts.forum} postingan forum baru dari anggota lain.' : 'Tidak ada kabar forum baru.',
                    dot: _counts.forum > 0,
                    onTap: widget.onOpenKomunitas,
                  ),
                  const SizedBox(height: 16),
                  FilledButton.icon(
                    onPressed: widget.onOpenKomunitas,
                    icon: const Icon(Icons.groups_rounded),
                    label: const Text('Buka Komunitas'),
                    style: FilledButton.styleFrom(backgroundColor: kGreen, minimumSize: const Size.fromHeight(48)),
                  ),
                ],
              ),
            ),
          ),
          ],
        ),
      ),
    );
  }
}

class _NotifRow extends StatelessWidget {
  final String icon;
  final Color bg;
  final String title;
  final String body;
  final bool dot;
  final VoidCallback? onTap;

  const _NotifRow({required this.icon, required this.bg, required this.title, required this.body, required this.dot, this.onTap});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Card(
        color: dot ? const Color(0xFFF2F7F0) : Colors.white,
        child: ListTile(
          onTap: onTap,
          contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),
          leading: Container(
            width: 44,
            height: 44,
            alignment: Alignment.center,
            decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(12)),
            child: Text(icon, style: const TextStyle(fontSize: 22)),
          ),
          title: Text(title, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: kDeep)),
          subtitle: Text(body, style: const TextStyle(fontSize: 11, color: kInk)),
          trailing: dot ? Container(width: 8, height: 8, decoration: const BoxDecoration(color: Color(0xFFFF5340), shape: BoxShape.circle)) : null,
        ),
      ),
    );
  }
}
