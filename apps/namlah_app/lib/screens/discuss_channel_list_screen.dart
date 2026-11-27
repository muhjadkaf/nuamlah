import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../widgets/product_image.dart' show initialsOf;
import '../widgets/friendly_error.dart';
import '../widgets/sarang_semut.dart';
import 'discuss_channel_screen.dart';

/// Daftar channel Komunitas (Odoo Discuss) — pull-to-refresh + polling 8 detik.
/// Gaya SARANG SEMUT: kartu cream/paper border ink + hard shadow.
class DiscussChannelListScreen extends StatefulWidget {
  const DiscussChannelListScreen({super.key});

  @override
  State<DiscussChannelListScreen> createState() => _DiscussChannelListScreenState();
}

class _DiscussChannelListScreenState extends State<DiscussChannelListScreen> {
  List<DiscussChannel>? _channels;
  Object? _error;
  bool _refreshing = false;
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _load(initial: true);
    _timer = Timer.periodic(const Duration(seconds: 8), (_) => _load());
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _load({bool initial = false}) async {
    if (_refreshing && !initial) return;
    _refreshing = true;
    try {
      final channels = await context.read<ApiClient>().fetchDiscussChannels();
      if (!mounted) return;
      setState(() {
        _channels = channels;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e);
    } finally {
      _refreshing = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_channels == null && _error == null) {
      return const Center(child: CircularProgressIndicator(color: nkGreen));
    }
    if (_error != null && _channels == null) {
      return _ErrorView(error: _error!, onRetry: () => _load(initial: true));
    }
    final channels = _channels ?? const <DiscussChannel>[];
    if (channels.isEmpty) {
      return _EmptyView(onRetry: () => _load(initial: true));
    }
    return RefreshIndicator(
      color: nkGreen,
      onRefresh: () => _load(initial: true),
      child: ListView.builder(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(12, 2, 12, 130),
        itemCount: channels.length,
        itemBuilder: (context, index) => _ChannelTile(
          channel: channels[index],
          onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => DiscussChannelScreen(channel: channels[index]))),
        ),
      ),
    );
  }
}

class _ChannelTile extends StatelessWidget {
  const _ChannelTile({required this.channel, required this.onTap});

  final DiscussChannel channel;
  final VoidCallback onTap;

  static const _avatarColors = [nkGreen, Color(0xFFB3372A), Color(0xFF1D4E89), Color(0xFF8A5A00), Color(0xFF4A3A8C)];

  Color _avatarColor() {
    var hash = 0;
    for (final unit in channel.name.codeUnits) {
      hash = (hash * 31 + unit) & 0x7fffffff;
    }
    return _avatarColors[hash % _avatarColors.length];
  }

  @override
  Widget build(BuildContext context) {
    final preview = channel.lastMessage?.body;
    final subtitle = preview != null && preview.isNotEmpty
        ? '${channel.lastMessage!.author}: $preview'
        : (channel.description.isNotEmpty ? channel.description : 'Belum ada pesan');
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: GestureDetector(
        onTap: onTap,
        child: Container(
          decoration: nkCardDecoration(radius: 16, shadow: 4),
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              NkAvatar(text: initialsOf(channel.name), radius: 22, background: _avatarColor()),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        if (channel.isReadonly) ...[
                          const Icon(Icons.campaign_rounded, size: 15, color: nkGoldDeep),
                          const SizedBox(width: 4),
                        ],
                        Expanded(
                          child: Text(
                            channel.name,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13.5, color: nkInk),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 3),
                    Text(subtitle, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, color: nkMuted)),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              if (channel.unread > 0)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                  decoration: BoxDecoration(
                    color: nkGold,
                    borderRadius: BorderRadius.circular(999),
                    border: Border.all(color: const Color(0xFFE4E8DE), width: 1.4),
                    boxShadow: const [BoxShadow(color: Color(0x1F000000), offset: Offset(0, 2), blurRadius: 6)],
                  ),
                  child: Text(
                    channel.unread > 99 ? '99+' : '${channel.unread}',
                    style: const TextStyle(color: nkInk, fontSize: 10.5, fontWeight: FontWeight.w900),
                  ),
                )
              else
                const Icon(Icons.chevron_right_rounded, color: nkMuted),
            ],
          ),
        ),
      ),
    );
  }
}

class _ErrorView extends StatelessWidget {
  const _ErrorView({required this.error, required this.onRetry});

  final Object error;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      children: [
        const SizedBox(height: 70),
        const Icon(Icons.forum_outlined, size: 52, color: nkMuted),
        const SizedBox(height: 12),
        const Center(child: Text('Gagal memuat Channel', style: TextStyle(fontWeight: FontWeight.w900, color: nkInk))),
        const SizedBox(height: 4),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 32),
          child: Text(friendlyError(error), textAlign: TextAlign.center, style: const TextStyle(fontSize: 11.5, color: nkMuted)),
        ),
        const SizedBox(height: 16),
        Center(
          child: OutlinedButton.icon(
            onPressed: onRetry,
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
}

class _EmptyView extends StatelessWidget {
  const _EmptyView({required this.onRetry});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      children: [
        const SizedBox(height: 70),
        const Icon(Icons.forum_outlined, size: 52, color: nkMuted),
        const SizedBox(height: 12),
        const Center(child: Text('Belum ada channel', style: TextStyle(fontWeight: FontWeight.w900, color: nkInk))),
        const SizedBox(height: 4),
        const Padding(
          padding: EdgeInsets.symmetric(horizontal: 32),
          child: Text('Channel koloni belum dibuat. Hubungi Ratu Koloni.', textAlign: TextAlign.center, style: TextStyle(fontSize: 11.5, color: nkMuted)),
        ),
        const SizedBox(height: 16),
        Center(
          child: OutlinedButton.icon(
            onPressed: onRetry,
            icon: const Icon(Icons.refresh_rounded),
            label: const Text('Muat ulang'),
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
}
