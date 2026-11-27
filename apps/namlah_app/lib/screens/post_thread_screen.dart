import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/sarang_semut.dart';
import '../widgets/product_image.dart' show initialsOf;
import '../widgets/hero_banner.dart';

/// Halaman thread diskusi — baca topik + balasan, dan balas langsung.
/// Balasan dimuat via `GET /api/forum/posts?parentId=N`.
class PostThreadScreen extends StatefulWidget {
  final ForumPost post;

  const PostThreadScreen({super.key, required this.post});

  @override
  State<PostThreadScreen> createState() => _PostThreadScreenState();
}

class _PostThreadScreenState extends State<PostThreadScreen> {
  final _banner = BannerCollapseController();
  final _reply = TextEditingController();
  List<ForumPost> _replies = const [];
  bool _loading = true;
  bool _sending = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _banner.dispose();
    _reply.dispose();
    super.dispose();
  }

  Future<void> _load({bool silent = false}) async {
    if (!silent) {
      setState(() {
        _loading = true;
        _error = null;
      });
    }
    try {
      final replies = await context.read<ApiClient>().fetchPosts(parentId: widget.post.odooId);
      if (!mounted) return;
      setState(() {
        _replies = replies;
        _loading = false;
      });
    } catch (_) {
      if (!mounted || silent) return;
      setState(() {
        _error = 'Balasan belum bisa dimuat.';
        _loading = false;
      });
    }
  }

  Future<void> _send() async {
    final body = _reply.text.trim();
    if (body.isEmpty || _sending) return;
    final api = context.read<ApiClient>();
    setState(() => _sending = true);
    final rawTitle = 'Re: ${widget.post.title.isEmpty ? widget.post.body : widget.post.title}'.replaceFirst(RegExp(r'^\[[^\]]*\]\s*'), '');
    final result = await api.createPost(
      body: body,
      title: rawTitle.length <= 72 ? rawTitle : rawTitle.substring(0, 72),
      koloniCode: api.identity?.koloniCode ?? widget.post.koloniCode,
      semutId: api.identity?.semutId ?? '',
      forumId: widget.post.forumId,
      parentId: widget.post.odooId,
    );
    if (!mounted) return;
    setState(() => _sending = false);
    if (result.ok) {
      _reply.clear();
      await _load(silent: true);
    } else {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(result.error ?? 'Balasan gagal terkirim.')));
    }
  }

  @override
  Widget build(BuildContext context) {
    final post = widget.post;
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Diskusi',
            onBack: () => Navigator.of(context).maybePop(),
          ),
          Expanded(
            child: Scaffold(
      backgroundColor: nkCreamSoft,
      body: Column(
        children: [
          Expanded(
            child: ListView(
              padding: const EdgeInsets.fromLTRB(12, 12, 12, 24),
              children: [
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(14),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        if (post.title.isNotEmpty && post.title != post.body) ...[
                          Text(post.title.replaceFirst(RegExp(r'^\[[^\]]*\]\s*'), ''), style: const TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800, color: nkInk)),
                          const SizedBox(height: 4),
                        ],
                        Text(stripHtml(post.body), style: const TextStyle(fontSize: 13.5, height: 1.45, color: nkInk)),
                        const SizedBox(height: 10),
                        Row(
                          children: [
                            CircleAvatar(radius: 13, backgroundColor: nkGreen, child: Text(initialsOf(post.author), style: const TextStyle(fontSize: 9, color: Colors.white, fontWeight: FontWeight.w800))),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text('${post.author} · ${post.forum} · ${timeAgo(post.createdAt)}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5, color: nkMuted)),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    const Icon(Icons.forum_outlined, size: 16, color: nkMuted),
                    const SizedBox(width: 6),
                    Text('${_replies.length} balasan', style: const TextStyle(fontWeight: FontWeight.w800, color: nkInk)),
                  ],
                ),
                const SizedBox(height: 6),
                if (_loading)
                  const Padding(padding: EdgeInsets.only(top: 30), child: Center(child: CircularProgressIndicator(color: nkGreen)))
                else if (_error != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 30),
                    child: Column(children: [Text(_error!, textAlign: TextAlign.center), const SizedBox(height: 10), OutlinedButton(onPressed: _load, child: const Text('Muat ulang'))]),
                  )
                else if (_replies.isEmpty)
                  const Padding(padding: EdgeInsets.only(top: 30), child: Center(child: Text('Belum ada balasan. Jadi yang pertama membalas.', textAlign: TextAlign.center)))
                else
                  for (final reply in _replies)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: Card(
                        child: Padding(
                          padding: const EdgeInsets.all(12),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  CircleAvatar(radius: 11, backgroundColor: nkGreen, child: Text(initialsOf(reply.author), style: const TextStyle(fontSize: 8, color: Colors.white, fontWeight: FontWeight.w800))),
                                  const SizedBox(width: 8),
                                  Expanded(
                                    child: Text('${reply.author} · ${timeAgo(reply.createdAt)}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5, color: nkMuted)),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 6),
                              Text(stripHtml(reply.body), style: const TextStyle(fontSize: 12.5, height: 1.4, color: nkInk)),
                            ],
                          ),
                        ),
                      ),
                    ),
              ],
            ),
          ),
          SafeArea(
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
              decoration: const BoxDecoration(color: Colors.white, border: Border(top: BorderSide(color: Color(0xFFE4E8DE)))),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _reply,
                      minLines: 1,
                      maxLines: 3,
                      decoration: const InputDecoration(hintText: 'Tulis balasan…', isDense: true, contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10)),
                      textInputAction: TextInputAction.send,
                      onSubmitted: (_) => _send(),
                    ),
                  ),
                  const SizedBox(width: 6),
                  IconButton.filled(
                    onPressed: _sending ? null : _send,
                    icon: _sending ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Icon(Icons.send_rounded),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
            ),
          ),
        ],
      ),
    );
  }
}
