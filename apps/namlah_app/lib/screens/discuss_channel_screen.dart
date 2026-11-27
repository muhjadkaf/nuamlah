import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../widgets/friendly_error.dart';
import '../widgets/hero_banner.dart';
import '../widgets/product_image.dart' show initialsOf;
import '../widgets/sarang_semut.dart';
import 'call_screen.dart';

/// Percakapan dalam satu channel Discuss (Odoo Discuss).
/// Gaya SARANG SEMUT: bubble cream/green border ink + hard shadow,
/// pemisah tanggal, muat pesan lama saat scroll ke atas, polling 5 detik.
class DiscussChannelScreen extends StatefulWidget {
  const DiscussChannelScreen({super.key, required this.channel});

  final DiscussChannel channel;

  @override
  State<DiscussChannelScreen> createState() => _DiscussChannelScreenState();
}

class _DiscussChannelScreenState extends State<DiscussChannelScreen> {
  final _scroll = ScrollController();
  final _text = TextEditingController();
  final _banner = BannerCollapseController();
  List<DiscussMessage>? _messages;
  Object? _error;
  bool _hasMore = true;
  bool _loadingMore = false;
  bool _sending = false;
  Timer? _timer;

  DiscussChannel get channel => widget.channel;

  @override
  void initState() {
    super.initState();
    _loadInitial();
    _timer = Timer.periodic(const Duration(seconds: 5), (_) => _pollNewest());
    _scroll.addListener(_onScroll);
  }

  @override
  void dispose() {
    _banner.dispose();
    _timer?.cancel();
    _scroll.dispose();
    _text.dispose();
    super.dispose();
  }

  Future<void> _loadInitial() async {
    try {
      final result = await context.read<ApiClient>().fetchDiscussMessages(channelId: channel.id);
      if (!mounted) return;
      setState(() {
        _messages = result.messages;
        _hasMore = result.hasMore;
        _error = null;
      });
      await context.read<ApiClient>().markDiscussChannelSeen(channel.id);
      _scrollToBottom();
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e);
    }
  }

  Future<void> _pollNewest() async {
    if (!mounted || _messages == null) return;
    final newest = _messages!.isEmpty ? null : _messages!.last.id;
    try {
      final result = await context.read<ApiClient>().fetchDiscussMessages(channelId: channel.id);
      if (!mounted || _messages == null) return;
      final existing = {for (final m in _messages!) m.id};
      final merged = List<DiscussMessage>.of(_messages!)
        ..addAll(result.messages.where((m) => !existing.contains(m.id) && (newest == null || m.id > newest)));
      merged.sort((a, b) => a.id.compareTo(b.id));
      if (merged.length != _messages!.length) {
        setState(() {
          _messages = merged;
          _error = null;
        });
        await context.read<ApiClient>().markDiscussChannelSeen(channel.id);
      }
    } catch (_) {
      // Abaikan polling gagal sesaat — jangan ganggu tampilan.
    }
  }

  Future<void> _loadMore() async {
    if (!_hasMore || _loadingMore || _messages == null || _messages!.isEmpty) return;
    setState(() => _loadingMore = true);
    try {
      final result = await context.read<ApiClient>().fetchDiscussMessages(channelId: channel.id, before: _messages!.first.id);
      if (!mounted) return;
      setState(() {
        _messages = [...result.messages, ..._messages!];
        _hasMore = result.hasMore;
        _loadingMore = false;
      });
    } catch (_) {
      if (mounted) setState(() => _loadingMore = false);
    }
  }

  void _onScroll() {
    if (_scroll.position.pixels >= _scroll.position.maxScrollExtent - 200) {
      _loadMore();
    }
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) {
        _scroll.jumpTo(_scroll.position.minScrollExtent);
      }
    });
  }

  Future<void> _send() async {
    final body = _text.text.trim();
    if (body.isEmpty || _sending) return;
    setState(() => _sending = true);
    try {
      await context.read<ApiClient>().postDiscussMessage(channelId: channel.id, body: body);
      if (!mounted) return;
      _text.clear();
      await _loadInitial();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e')));
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  Future<void> _shareGuestLink() async {
    try {
      final result = await context.read<ApiClient>().fetchGuestCallLink(channelId: channel.id);
      await Clipboard.setData(ClipboardData(text: result.inviteUrl));
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Tautan tamu disalin. Bagikan ke orang yang ingin diundang.')),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e')));
    }
  }

  @override
  Widget build(BuildContext context) {
    final media = MediaQuery.of(context);
    return Scaffold(
      backgroundColor: nkCreamSoft,
      body: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: channel.name,
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(
                icon: Icons.phone_rounded,
                onTap: () => Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => CallScreen(channelId: channel.id, channelName: channel.name),
                  ),
                ),
                tooltip: 'Telepon channel',
              ),
              HeroIconButton(
                icon: Icons.share_rounded,
                onTap: _shareGuestLink,
                tooltip: 'Salin tautan tamu',
              ),
            ],
          ),
          Expanded(child: _buildBody()),
          _buildInputBar(media),
        ],
      ),
    );
  }

  Widget _buildBody() {
    if (_messages == null && _error == null) {
      return const Center(child: CircularProgressIndicator(color: nkGreen));
    }
    if (_error != null && _messages == null) {
      return ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        children: [
          const SizedBox(height: 90),
          const Icon(Icons.forum_outlined, size: 46, color: nkMuted),
          const SizedBox(height: 12),
          const Center(child: Text('Gagal memuat percakapan', style: TextStyle(fontWeight: FontWeight.w900, color: nkInk))),
          const SizedBox(height: 4),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 32),
            child: Text(friendlyError(_error!), textAlign: TextAlign.center, style: const TextStyle(fontSize: 11, color: nkMuted)),
          ),
          const SizedBox(height: 14),
          Center(
            child: OutlinedButton.icon(
              onPressed: _loadInitial,
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Coba lagi'),
              style: OutlinedButton.styleFrom(
                foregroundColor: nkInk,
                side: const BorderSide(color: Color(0xFFE4E8DE), width: 1.4),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
              ),
            ),
          ),
        ],
      );
    }
    final messages = _messages ?? const <DiscussMessage>[];
    final items = _threadItems(messages).reversed.toList(growable: false);
    return ListView.builder(
      controller: _scroll,
      reverse: true,
      physics: const BouncingScrollPhysics(parent: AlwaysScrollableScrollPhysics()),
      padding: const EdgeInsets.fromLTRB(12, 12, 12, 8),
      itemCount: items.length,
      itemBuilder: (context, index) => items[index],
    );
  }

  List<Widget> _threadItems(List<DiscussMessage> messages) {
    final items = <Widget>[];
    DateTime? lastDay;
    for (final message in messages) {
      final day = _dayOf(message.date);
      if (day != null && (lastDay == null || !_sameDay(day, lastDay))) {
        items.add(_DateSeparator(day: day));
        lastDay = day;
      }
      items.add(_Bubble(message: message));
    }
    return items;
  }

  static DateTime? _dayOf(String iso) {
    final parsed = DateTime.tryParse(iso);
    if (parsed == null) return null;
    final local = parsed.toLocal();
    return DateTime(local.year, local.month, local.day);
  }

  static bool _sameDay(DateTime a, DateTime b) => a.year == b.year && a.month == b.month && a.day == b.day;

  Widget _buildInputBar(MediaQueryData media) {
    final bottomPad = math.max(media.viewInsets.bottom, media.viewPadding.bottom) + 8;

    if (!channel.canPost) {
      return Container(
        width: double.infinity,
        padding: EdgeInsets.fromLTRB(16, 10, 16, bottomPad + 6),
        decoration: const BoxDecoration(color: nkCream, border: Border(top: BorderSide(color: Color(0xFFE4E8DE), width: 1.4))),
        child: const Row(
          children: [
            Icon(Icons.lock_outline_rounded, size: 16, color: nkInk),
            SizedBox(width: 8),
            Expanded(
              child: Text(
                'Channel read-only — hanya admin/owner (Ratu) yang bisa menulis.',
                style: TextStyle(fontSize: 11.5, color: nkInk, fontWeight: FontWeight.w600),
              ),
            ),
          ],
        ),
      );
    }
    return Container(
      padding: EdgeInsets.fromLTRB(12, 8, 12, bottomPad),
      decoration: const BoxDecoration(color: nkCreamSoft, border: Border(top: BorderSide(color: Color(0xFFE4E8DE), width: 1.4))),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.end,
        children: [
          Expanded(
            child: TextField(
              controller: _text,
              minLines: 1,
              maxLines: 5,
              style: const TextStyle(fontSize: 13.5, color: nkInk),
              textInputAction: TextInputAction.send,
              onSubmitted: (_) => _send(),
              decoration: InputDecoration(
                hintText: 'Tulis pesan…',
                hintStyle: const TextStyle(fontSize: 13, color: nkMuted),
                filled: true,
                fillColor: nkPaper,
                isDense: true,
                contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Color(0xFFE4E8DE), width: 1.4)),
                enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Color(0xFFE4E8DE), width: 1.4)),
                focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Color(0xFFE4E8DE), width: 1.4)),
              ),
            ),
          ),
          const SizedBox(width: 8),
          GestureDetector(
            onTap: _sending ? null : _send,
            child: Container(
              width: 46,
              height: 46,
              decoration: BoxDecoration(
                color: _sending ? const Color(0xFFA9C6B2) : nkGreen,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: const Color(0xFFE4E8DE), width: 1.4),
                boxShadow: const [BoxShadow(color: Color(0x1F000000), offset: Offset(0, 2), blurRadius: 6)],
              ),
              alignment: Alignment.center,
              child: _sending
                  ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2.2, color: Colors.white))
                  : const Icon(Icons.send_rounded, size: 19, color: Colors.white),
            ),
          ),
        ],
      ),
    );
  }
}

class _DateSeparator extends StatelessWidget {
  final DateTime day;

  const _DateSeparator({required this.day});

  static const _months = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];

  String _label() {
    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    final yesterday = today.subtract(const Duration(days: 1));
    if (day == today) return 'Hari ini';
    if (day == yesterday) return 'Kemarin';
    return '${day.day} ${_months[day.month - 1]} ${day.year}';
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Center(
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
          decoration: BoxDecoration(
            color: nkGold,
            borderRadius: BorderRadius.circular(999),
            border: Border.all(color: const Color(0xFFE4E8DE), width: 1.4),
          ),
          child: Text(_label(), style: const TextStyle(fontSize: 9.5, fontWeight: FontWeight.w900, letterSpacing: 0.4, color: nkInk)),
        ),
      ),
    );
  }
}

class _Bubble extends StatelessWidget {
  const _Bubble({required this.message});

  final DiscussMessage message;

  @override
  Widget build(BuildContext context) {
    final isSelf = message.isSelf;
    final bubble = Container(
      constraints: BoxConstraints(maxWidth: MediaQuery.of(context).size.width * 0.78),
      decoration: BoxDecoration(
        color: isSelf ? nkGreen : nkPaper,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0xFFE4E8DE), width: 1.4),
        boxShadow: const [BoxShadow(color: Color(0x1F000000), offset: Offset(0, 2), blurRadius: 6)],
      ),
      padding: const EdgeInsets.fromLTRB(12, 8, 12, 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          if (!isSelf) ...[
            Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                NkAvatar(text: initialsOf(message.author), radius: 9, background: nkInk, foreground: nkGold),
                const SizedBox(width: 6),
                Flexible(
                  child: Text(
                    message.author,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w900, color: nkInk),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 4),
          ],
          Text(
            message.body.isEmpty ? '(lampiran/kosong)' : stripHtml(message.body),
            style: TextStyle(fontSize: 13, height: 1.4, color: isSelf ? Colors.white : nkInk),
          ),
          const SizedBox(height: 3),
          Text(
            timeAgo(message.date),
            style: TextStyle(fontSize: 9, color: isSelf ? Colors.white70 : nkMuted),
          ),
        ],
      ),
    );

    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Align(
        alignment: isSelf ? Alignment.centerRight : Alignment.centerLeft,
        child: bubble,
      ),
    );
  }
}
