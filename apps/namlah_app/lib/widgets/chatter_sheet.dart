import 'package:flutter/material.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'friendly_error.dart';

const _kChatterModelLabels = {
  'x_namlah.product.submission': 'Submission Produk',
  'project.task': 'Tugas',
};

/// Buka chatter record (mail.message) sebagai bottom sheet.
Future<void> showChatterSheet(
  BuildContext context, {
  required String model,
  required int resId,
  String? title,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    backgroundColor: kCream,
    showDragHandle: true,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
    ),
    builder: (ctx) => ChatterSheet(
      model: model,
      resId: resId,
      title: title ?? (_kChatterModelLabels[model] ?? 'Chatter'),
    ),
  );
}

/// Chatter per-record Odoo — `GET/POST /api/messages/<model>/<res_id>`.
class ChatterSheet extends StatefulWidget {
  const ChatterSheet({
    super.key,
    required this.model,
    required this.resId,
    required this.title,
  });

  final String model;
  final int resId;
  final String title;

  @override
  State<ChatterSheet> createState() => _ChatterSheetState();
}

class _ChatterSheetState extends State<ChatterSheet> {
  final _input = TextEditingController();
  final _scroll = ScrollController();
  List<ChatterMessage> _messages = const [];
  bool _loading = true;
  bool _posting = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _input.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final api = context.read<ApiClient>();
      final msgs = await api.fetchChatterMessages(
        model: widget.model,
        resId: widget.resId,
      );
      if (!mounted) return;
      setState(() {
        _messages = msgs;
        _loading = false;
      });
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_scroll.hasClients) {
          _scroll.jumpTo(_scroll.position.maxScrollExtent);
        }
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = friendlyError(e);
        _loading = false;
      });
    }
  }

  Future<void> _post() async {
    final body = _input.text.trim();
    if (body.length < 2) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Tulis pesan dulu.')));
      return;
    }
    setState(() => _posting = true);
    final api = context.read<ApiClient>();
    final result = await api.postChatterMessage(
      model: widget.model,
      resId: widget.resId,
      body: body,
    );
    if (!mounted) return;
    setState(() => _posting = false);
    if (result.ok) {
      _input.clear();
      setState(() {
        _messages = List.of(_messages)
          ..add(
            ChatterMessage(
              id: result.id ?? 0,
              date: DateTime.now().toUtc().toIso8601String(),
              body: body,
              authorName: api.identity?.name ?? 'Saya',
              type: 'comment',
            ),
          );
      });
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_scroll.hasClients) {
          _scroll.animateTo(
            _scroll.position.maxScrollExtent,
            duration: const Duration(milliseconds: 220),
            curve: Curves.easeOut,
          );
        }
      });
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(result.error ?? 'Pesan gagal terkirim.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final height = MediaQuery.of(context).size.height * 0.72;
    return SizedBox(
      height: height,
      child: Padding(
        padding: EdgeInsets.fromLTRB(
          16,
          0,
          16,
          MediaQuery.of(context).viewInsets.bottom + 12,
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                const Icon(Icons.forum_rounded, size: 18, color: kDeep),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    widget.title,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w800,
                      color: kDeep,
                    ),
                  ),
                ),
                Text(
                  _kChatterModelLabels[widget.model] ?? '',
                  style: const TextStyle(
                    fontSize: 9.5,
                    fontWeight: FontWeight.w800,
                    letterSpacing: 0.6,
                    color: kMuted,
                  ),
                ),
                IconButton(
                  onPressed: _load,
                  tooltip: 'Muat ulang',
                  icon: const Icon(
                    Icons.refresh_rounded,
                    size: 18,
                    color: kMuted,
                  ),
                ),
              ],
            ),
            const Divider(height: 6),
            Expanded(child: _body()),
            const SizedBox(height: 6),
            Row(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Expanded(
                  child: TextField(
                    controller: _input,
                    minLines: 1,
                    maxLines: 4,
                    textCapitalization: TextCapitalization.sentences,
                    decoration: const InputDecoration(
                      hintText: 'Tulis pesan di chatter…',
                      isDense: true,
                    ),
                    onSubmitted: (_) => _post(),
                  ),
                ),
                const SizedBox(width: 8),
                FilledButton(
                  onPressed: _posting ? null : _post,
                  style: FilledButton.styleFrom(
                    backgroundColor: kGreen,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 14,
                    ),
                  ),
                  child: _posting
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : const Text('Kirim'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _body() {
    if (_loading) {
      return const Center(child: CircularProgressIndicator(color: kGreen));
    }
    if (_error != null) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.cloud_off_rounded, size: 34, color: kMuted),
            const SizedBox(height: 8),
            Text(
              _error!,
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 11, color: kMuted),
            ),
            const SizedBox(height: 10),
            OutlinedButton(onPressed: _load, child: const Text('Muat ulang')),
          ],
        ),
      );
    }
    if (_messages.isEmpty) {
      return const Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.forum_outlined, size: 34, color: kMuted),
            SizedBox(height: 8),
            Text(
              'Belum ada pesan di chatter.',
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w700,
                color: kMuted,
              ),
            ),
          ],
        ),
      );
    }
    return ListView.separated(
      controller: _scroll,
      padding: const EdgeInsets.symmetric(vertical: 4),
      itemCount: _messages.length,
      separatorBuilder: (_, __) => const SizedBox(height: 8),
      itemBuilder: (context, index) {
        final msg = _messages[index];
        final who = msg.authorName.isEmpty ? 'Sistem' : msg.authorName;
        return Container(
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: const Color(0xFFE4E8DE)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      who,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontSize: 10.5,
                        fontWeight: FontWeight.w800,
                        color: kDeep,
                      ),
                    ),
                  ),
                  Text(
                    timeAgo(msg.date),
                    style: const TextStyle(
                      fontSize: 9,
                      fontWeight: FontWeight.w600,
                      color: kMuted,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 4),
              Text(
                msg.body,
                style: const TextStyle(
                  fontSize: 11.5,
                  color: kInk,
                  height: 1.35,
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
