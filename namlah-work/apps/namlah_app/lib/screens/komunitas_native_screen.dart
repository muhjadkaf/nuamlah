import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../widgets/empty_state.dart';
import '../widgets/hero_banner.dart';
import '../widgets/product_image.dart' show initialsOf;
import '../widgets/sarang_semut.dart';
import 'discuss_channel_list_screen.dart';
import 'article_screen.dart';
import 'post_thread_screen.dart';

/// Komunitas — Superapp anggota (native, Android/iOS-friendly).
///
/// Lima tab: Kabar (feed koloni), Artikel (blog koloni), Forum (ruang diskusi
/// Odoo `website_forum`), Channel (obrolan Discuss Odoo) dan Pesan (DM 1:1).
/// Seluruhnya native — tidak butuh WebView, jalan di Android lawas pun.
class KomunitasNativeScreen extends StatefulWidget {
  const KomunitasNativeScreen({super.key});

  @override
  State<KomunitasNativeScreen> createState() => _KomunitasNativeScreenState();
}

class _KomunitasNativeScreenState extends State<KomunitasNativeScreen> with SingleTickerProviderStateMixin {
  late final TabController _tabs = TabController(length: 5, vsync: this);
  final _composer = TextEditingController();
  final _search = TextEditingController();

  String? _forumFilter;
  String? _blogFilter;
  String? _contactFilter;

  List<ForumPost> _posts = const [];
  List<BlogPostSummary> _articles = const [];
  List<ForumSpace> _spaces = const [];
  int? _selectedSpaceId;
  List<ForumPost>? _spacePosts;
  bool _spaceLoading = false;
  String? _spaceError;
  bool _loading = true;
  bool _posting = false;
  String? _error;

  static const _tabIcons = [
    Icons.campaign_rounded,
    Icons.newspaper_rounded,
    Icons.forum_rounded,
    Icons.tag_rounded,
    Icons.chat_bubble_rounded,
  ];
  static const _tabLabels = ['Kabar', 'Artikel', 'Forum', 'Channel', 'Pesan'];

  @override
  void initState() {
    super.initState();
    _tabs.addListener(_onTabChanged);
    _load();
  }

  void _onTabChanged() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _tabs.removeListener(_onTabChanged);
    _tabs.dispose();
    _composer.dispose();
    _search.dispose();
    super.dispose();
  }

  String get _query => _search.text.trim().toLowerCase();

  bool _matchQuery(String text) => _query.isEmpty || text.toLowerCase().contains(_query);

  List<ForumPost> get _visiblePosts => _posts
      .where((p) => (_forumFilter == null || p.forum == _forumFilter) && _matchQuery('${p.title} ${p.body} ${p.author} ${p.forum}'))
      .toList();

  List<ForumPost> get _visibleSpacePosts => (_spacePosts ?? const [])
      .where((p) => _matchQuery('${p.title} ${p.body} ${p.author} ${p.forum}'))
      .toList();

  List<BlogPostSummary> get _visibleArticles => _articles
      .where((a) => (_blogFilter == null || a.blogName == _blogFilter) && _matchQuery('${a.name} ${a.subtitle} ${a.excerpt} ${a.blogName}'))
      .toList();

  bool get _filterActive => switch (_tabs.index) {
        1 => _blogFilter != null,
        4 => _contactFilter != null,
        3 => false,
        _ => _forumFilter != null,
      };

  List<String> get _forums => _posts.map((p) => p.forum).toSet().toList()..sort();

  List<String> get _blogs => _articles.map((a) => a.blogName).toSet().toList()..sort();

  String _searchHint() => switch (_tabs.index) {
        1 => 'Cari artikel…',
        2 => 'Cari topik diskusi…',
        3 => 'Cari channel…',
        4 => 'Cari anggota…',
        _ => 'Cari kabar…',
      };

  Future<void> _openFilterSheet() async {
    if (_tabs.index == 3) return; // Channel: belum ada filter
    final tab = _tabs.index;
    final title = switch (tab) {
      1 => 'Filter blog',
      4 => 'Filter anggota',
      _ => 'Filter forum',
    };
    final options = <(String?, String)>[
      switch (tab) {
        1 => (null, 'Semua blog'),
        4 => (null, 'Semua anggota'),
        _ => (null, 'Semua forum'),
      },
      if (tab == 1)
        for (final blog in _blogs) (blog, blog)
      else if (tab == 4) ...[
        ('ratu', 'Ratu Semut'),
        ('bukan', 'Semut lainnya'),
      ]
      else
        for (final forum in _forums) (forum, forum),
    ];
    final current = switch (tab) {
      1 => _blogFilter,
      4 => _contactFilter,
      _ => _forumFilter,
    };
    final picked = await showModalBottomSheet<(String?,)>(
      context: context,
      backgroundColor: nkCreamSoft,
      showDragHandle: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(22)),
        side: BorderSide(color: Color(0xFFE4E8DE), width: 1.4),
      ),
      builder: (context) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 4, 16, 20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(title, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: nkInk)),
              const SizedBox(height: 10),
              for (final (value, label) in options)
                ListTile(
                  leading: Icon(
                    current == value ? Icons.radio_button_checked_rounded : Icons.radio_button_unchecked_rounded,
                    color: current == value ? nkGreenDeep : nkMuted,
                  ),
                  title: Text(label, style: TextStyle(fontWeight: FontWeight.w800, color: current == value ? nkInk : nkMuted)),
                  onTap: () => Navigator.of(context).pop((value,)),
                ),
            ],
          ),
        ),
      ),
    );
    if (picked == null) return;
    final value = picked.$1;
    setState(() {
      if (tab == 1) {
        _blogFilter = value;
      } else if (tab == 4) {
        _contactFilter = value;
      } else {
        _forumFilter = value;
      }
    });
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final koloni = api.identity?.koloniCode ?? '';
    try {
      final results = await Future.wait([
        api.fetchPosts(koloniCode: koloni),
        api.fetchArticles(),
        api.fetchForumSpaces(),
      ]);
      if (!mounted) return;
      setState(() {
        _posts = results[0] as List<ForumPost>;
        _articles = results[1] as List<BlogPostSummary>;
        _spaces = results[2] as List<ForumSpace>;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.toString().contains('403')
            ? 'Akun Anda belum terhubung ke Semut/Koloni — Komunitas khusus anggota koloni.'
            : 'Kabar komunitas belum bisa dimuat. Periksa koneksi.';
        _loading = false;
      });
    }
  }

  Future<void> _loadSpacePosts() async {
    final spaceId = _selectedSpaceId;
    if (spaceId == null) {
      if (mounted) setState(() => _spacePosts = null);
      return;
    }
    setState(() {
      _spaceLoading = true;
      _spaceError = null;
    });
    try {
      final api = context.read<ApiClient>();
      final posts = await api.fetchPosts(forumId: spaceId);
      if (!mounted) return;
      setState(() {
        _spacePosts = posts;
        _spaceLoading = false;
        _spaceError = null;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _spacePosts = null;
        _spaceError = 'Gagal memuat ruang — coba lagi.';
        _spaceLoading = false;
      });
    }
  }

  void _selectSpace(int? id) {
    setState(() => _selectedSpaceId = id);
    _loadSpacePosts();
  }

  Future<void> _openThread(ForumPost post) async {
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => PostThreadScreen(post: post)));
    if (!mounted) return;
    await _load();
    if (_selectedSpaceId != null) await _loadSpacePosts();
  }

  Future<void> _openArticle(BlogPostSummary article) async {
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => ArticleScreen(article: article)));
  }

  Future<void> _post() async {
    final body = _composer.text.trim();
    if (body.isEmpty) return;
    final api = context.read<ApiClient>();
    setState(() => _posting = true);
    final forumId = _tabs.index == 2 ? _selectedSpaceId : null;
    final result = await api.createPost(
      body: body,
      koloniCode: api.identity?.koloniCode ?? '',
      semutId: api.identity?.semutId ?? '',
      forumId: forumId,
    );
    if (!mounted) return;
    if (result.ok) {
      _composer.clear();
      if (forumId != null) {
        await Future.wait([_load(), _loadSpacePosts()]);
      } else {
        await _load();
      }
    } else {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(result.error ?? 'Kabar gagal dikirim.')));
    }
    if (mounted) setState(() => _posting = false);
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        // Kontrol di body (bukan di banner) supaya banner bebas ciut saat scroll.
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 10, 12, 0),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _search,
                  onChanged: (_) => setState(() {}),
                  decoration: nkFieldDecoration(
                    hintText: _searchHint(),
                    suffixIcon: _search.text.isNotEmpty
                        ? IconButton(
                            icon: const Icon(Icons.close_rounded, size: 18, color: nkMuted),
                            onPressed: () {
                              _search.clear();
                              setState(() {});
                            },
                          )
                        : null,
                  ),
                ),
              ),
              if (_tabs.index != 3) ...[
                const SizedBox(width: 8),
                GestureDetector(
                  onTap: _openFilterSheet,
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 11),
                    decoration: BoxDecoration(
                      color: _filterActive ? nkGold : nkPaper,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: const Color(0xFFE4E8DE), width: 1.4),
                      boxShadow: const [BoxShadow(color: Color(0x1F000000), offset: Offset(0, 2), blurRadius: 6)],
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(Icons.filter_list_rounded, size: 15, color: nkInk),
                        const SizedBox(width: 5),
                        Text('Filter', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: nkInk)),
                      ],
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
        const SizedBox(height: 10),
        SizedBox(
          height: 34,
          child: ListView.builder(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 12),
            itemCount: _tabLabels.length,
            itemBuilder: (context, index) => NkTab(
              label: _tabLabels[index],
              icon: _tabIcons[index],
              selected: _tabs.index == index,
              onTap: () => _tabs.animateTo(index),
            ),
          ),
        ),
        const SizedBox(height: 10),
        Expanded(
          child: TabBarView(
            controller: _tabs,
            children: [
              _buildKabarTab(),
              _buildArticlesTab(),
              _buildForumTab(),
              const DiscussChannelListScreen(),
              _buildPesanTab(),
            ],
          ),
        ),
      ],
    );
  }

  // ----------------------------------------------------------------- KABAR

  Widget _buildKabarTab() {
    return RefreshIndicator(
      onRefresh: _load,
      color: nkGreen,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(parent: BouncingScrollPhysics()),
        padding: const EdgeInsets.fromLTRB(12, 2, 12, 130),
        children: [
          _NkComposerCard(
            controller: _composer,
            hint: 'Apa kabar koloni hari ini?',
            posting: _posting,
            onSubmit: _post,
          ),
          const SizedBox(height: 10),
          _buildCommon(onOpenPost: _openThread),
        ],
      ),
    );
  }

  // --------------------------------------------------------------- ARTIKEL

  Widget _buildArticlesTab() {
    if (_loading) {
      return const Center(child: CircularProgressIndicator(color: nkGreen));
    }
    final visible = _visibleArticles;
    if (_articles.isEmpty) {
      return ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        children: const [
          SizedBox(height: 90),
          EmptyState(icon: '📰', title: 'Belum ada artikel', description: 'Belum ada artikel koloni yang terbit. Tulis artikel lewat web?'),
        ],
      );
    }
    if (visible.isEmpty) {
      return ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        children: [
          const SizedBox(height: 90),
          const EmptyState(icon: '🔍', title: 'Tidak ada artikel cocok', description: 'Coba kata kunci atau blog lain.'),
          const SizedBox(height: 12),
          Center(child: OutlinedButton(onPressed: () => setState(() { _search.clear(); _blogFilter = null; }), child: const Text('Hapus pencarian & filter'))),
        ],
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: nkGreen,
      child: ListView.separated(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(12, 2, 12, 130),
        itemCount: visible.length,
        separatorBuilder: (_, __) => const SizedBox(height: 10),
        itemBuilder: (context, index) {
          final article = visible[index];
          return GestureDetector(
            onTap: () => _openArticle(article),
            child: Container(
              decoration: nkCardDecoration(radius: 16, shadow: 4),
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.newspaper_rounded, size: 14, color: nkGoldDeep),
                      const SizedBox(width: 6),
                      Flexible(
                        child: Text(
                          article.blogName.toUpperCase(),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 0.8, color: nkMuted),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text(article.name, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w900, color: nkInk, height: 1.3)),
                  if (article.subtitle.isNotEmpty) ...[
                    const SizedBox(height: 2),
                    Text(article.subtitle, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: nkInk)),
                  ],
                  if (article.excerpt.isNotEmpty) ...[
                    const SizedBox(height: 6),
                    Text(article.excerpt, maxLines: 3, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, color: nkMuted, height: 1.35)),
                  ],
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          '${article.authorName} · ${article.postDate}',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 10.5, color: nkMuted),
                        ),
                      ),
                      const Text('Baca', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w900, color: nkGreenDeep)),
                      const Icon(Icons.chevron_right_rounded, size: 16, color: nkGreenDeep),
                    ],
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  // ----------------------------------------------------------------- FORUM

  Widget _buildForumTab() {
    final selectedSpace = _spaces.where((s) => s.id == _selectedSpaceId).firstOrNull;
    return RefreshIndicator(
      onRefresh: () async {
        await _load();
        if (_selectedSpaceId != null) await _loadSpacePosts();
      },
      color: nkGreen,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(12, 2, 12, 130),
        children: [
          if (_spaces.isNotEmpty) ...[
            Wrap(
              children: [
                NkChoiceChip(label: 'Semua', selected: _selectedSpaceId == null, onTap: () => _selectSpace(null)),
                for (final space in _spaces)
                  NkChoiceChip(
                    label: space.name,
                    selected: _selectedSpaceId == space.id,
                    onTap: () => _selectSpace(_selectedSpaceId == space.id ? null : space.id),
                  ),
              ],
            ),
            const SizedBox(height: 2),
          ],
          if (selectedSpace != null) ...[
            Container(
              decoration: nkCardDecoration(radius: 16, shadow: 4),
              padding: const EdgeInsets.all(12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(selectedSpace.name, style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w900, color: nkInk)),
                  if (selectedSpace.description.isNotEmpty) ...[
                    const SizedBox(height: 2),
                    Text(selectedSpace.description, style: const TextStyle(fontSize: 11.5, color: nkMuted, height: 1.35)),
                  ],
                  const SizedBox(height: 10),
                  TextField(
                    controller: _composer,
                    minLines: 1,
                    maxLines: 4,
                    decoration: InputDecoration(
                      hintText: 'Mulai diskusi di ${selectedSpace.name}…',
                      border: InputBorder.none,
                      filled: false,
                      isDense: true,
                      hintStyle: const TextStyle(color: nkMuted, fontSize: 13),
                    ),
                  ),
                  const Divider(color: nkInk, thickness: 1.2),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.end,
                    children: [
                      _NkSendButton(onPressed: _posting ? null : _post, posting: _posting, label: 'Kirim'),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 10),
            if (_spaceLoading)
              const Padding(padding: EdgeInsets.only(top: 60), child: Center(child: CircularProgressIndicator(color: nkGreen)))
            else if (_spaceError != null)
              Padding(
                padding: const EdgeInsets.only(top: 60),
                child: Column(
                  children: [
                    Text(_spaceError!, textAlign: TextAlign.center, style: const TextStyle(color: nkMuted)),
                    const SizedBox(height: 12),
                    OutlinedButton(onPressed: _loadSpacePosts, child: const Text('Muat ulang')),
                  ],
                ),
              )
            else if (_visibleSpacePosts.isEmpty)
              const Padding(
                padding: EdgeInsets.only(top: 60),
                child: EmptyState(icon: '💬', title: 'Belum ada topik', description: 'Jadilah yang pertama menulis di ruang ini.'),
              )
            else
              for (final post in _visibleSpacePosts) Padding(padding: const EdgeInsets.only(bottom: 10), child: _NkPostCard(post: post, onTap: () => _openThread(post))),
          ] else
            _buildCommon(onOpenPost: _openThread),
        ],
      ),
    );
  }

  Widget _buildCommon({required void Function(ForumPost post) onOpenPost}) {
    if (_loading) {
      return const Padding(padding: EdgeInsets.only(top: 60), child: Center(child: CircularProgressIndicator(color: nkGreen)));
    }
    if (_error != null) {
      return Padding(
        padding: const EdgeInsets.only(top: 60),
        child: Column(
          children: [
            Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: nkMuted)),
            const SizedBox(height: 12),
            OutlinedButton(onPressed: _load, child: const Text('Muat ulang')),
          ],
        ),
      );
    }
    if (_posts.isEmpty) {
      return const Padding(
        padding: EdgeInsets.only(top: 50),
        child: EmptyState(icon: '📦', title: 'Belum ada kabar', description: 'Jadilah yang pertama menulis di ruang komunitas koloni Anda.'),
      );
    }
    final visible = _visiblePosts;
    if (visible.isEmpty) {
      return Padding(
        padding: const EdgeInsets.only(top: 60),
        child: Column(
          children: [
            const Icon(Icons.search_off_rounded, size: 38, color: nkMuted),
            const SizedBox(height: 10),
            const Text('Tidak ada kabar cocok. Coba kata kunci atau filter lain.', textAlign: TextAlign.center, style: TextStyle(color: nkMuted)),
            const SizedBox(height: 12),
            OutlinedButton(
              onPressed: () => setState(() { _search.clear(); _forumFilter = null; }),
              child: const Text('Hapus pencarian & filter'),
            ),
          ],
        ),
      );
    }
    return Column(
      children: [
        for (final post in visible) Padding(padding: const EdgeInsets.only(bottom: 10), child: _NkPostCard(post: post, onTap: () => onOpenPost(post))),
      ],
    );
  }

  // ----------------------------------------------------------------- PESAN

  Widget _buildPesanTab() => _PesanTab(query: _query, kindFilter: _contactFilter);
}

// ============================================================== WIDGETS ====

/// Kartu composer kabar — border ink + hard shadow.
class _NkComposerCard extends StatelessWidget {
  final TextEditingController controller;
  final String hint;
  final bool posting;
  final Future<void> Function() onSubmit;

  const _NkComposerCard({required this.controller, required this.hint, required this.posting, required this.onSubmit});

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: nkCardDecoration(radius: 16, shadow: 4),
      padding: const EdgeInsets.all(12),
      child: Column(
        children: [
          TextField(
            controller: controller,
            minLines: 1,
            maxLines: 3,
            decoration: InputDecoration(
              hintText: hint,
              border: InputBorder.none,
              filled: false,
              isDense: true,
              hintStyle: const TextStyle(color: nkMuted, fontSize: 13),
            ),
          ),
          const Divider(color: nkInk, thickness: 1.2),
          Row(
            mainAxisAlignment: MainAxisAlignment.end,
            children: [
              _NkSendButton(onPressed: posting ? null : onSubmit, posting: posting, label: 'Kirim'),
            ],
          ),
        ],
      ),
    );
  }
}

/// Tombol kirim hijau SARANG SEMUT — kotak, border ink, hard shadow.
class _NkSendButton extends StatelessWidget {
  final VoidCallback? onPressed;
  final bool posting;
  final String label;

  const _NkSendButton({required this.onPressed, required this.posting, required this.label});

  @override
  Widget build(BuildContext context) {
    final enabled = onPressed != null && !posting;
    return GestureDetector(
      onTap: enabled ? onPressed : null,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 9),
        decoration: BoxDecoration(
          color: enabled ? nkGreen : const Color(0xFFA9C6B2),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: const Color(0xFFE4E8DE), width: 1.4),
          boxShadow: const [BoxShadow(color: Color(0x1F000000), offset: Offset(0, 2), blurRadius: 6)],
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (posting)
              const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
            else
              const Icon(Icons.send_rounded, size: 15, color: Colors.white),
            const SizedBox(width: 7),
            const Text('Kirim', style: TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 12.5)),
          ],
        ),
      ),
    );
  }
}

class _NkPostCard extends StatelessWidget {
  final ForumPost post;
  final VoidCallback? onTap;

  const _NkPostCard({required this.post, this.onTap});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        decoration: nkCardDecoration(radius: 16, shadow: 4),
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (post.title.isNotEmpty && post.title != post.body) ...[
              Text(
                post.title.replaceFirst(RegExp(r'^\[[^\]]*\]\s*'), ''),
                style: const TextStyle(fontSize: 14.5, fontWeight: FontWeight.w900, color: nkInk),
              ),
              const SizedBox(height: 4),
            ],
            Text(stripHtml(post.body), maxLines: 6, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13, height: 1.4, color: nkInk)),
            const SizedBox(height: 10),
            Row(
              children: [
                NkAvatar(text: initialsOf(post.author), radius: 13),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    '${post.author} · ${post.forum} · ${timeAgo(post.createdAt)}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 10.5, color: nkMuted),
                  ),
                ),
                const SizedBox(width: 6),
                const Icon(Icons.mode_comment_outlined, size: 13, color: nkMuted),
                const SizedBox(width: 3),
                Text('${post.childCount}', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: nkMuted)),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

/// Tab Pesan — direktori anggota koloni; ketuk untuk DM.
class _PesanTab extends StatefulWidget {
  final String query;
  final String? kindFilter;

  const _PesanTab({required this.query, this.kindFilter});

  @override
  State<_PesanTab> createState() => _PesanTabState();
}

class _PesanTabState extends State<_PesanTab> {
  List<SocialContact> _contacts = const [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    try {
      final contacts = await api.fetchContacts(api.identity?.koloniCode ?? '');
      if (!mounted) return;
      setState(() {
        _contacts = contacts;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Kontak belum bisa dimuat.';
        _loading = false;
      });
    }
  }

  List<SocialContact> get _visibleContacts {
    final q = widget.query;
    return _contacts.where((c) {
      if (widget.kindFilter == 'ratu' && c.kind != 'ratu') return false;
      if (widget.kindFilter == 'bukan' && c.kind == 'ratu') return false;
      if (q.isEmpty) return true;
      return '${c.name} ${c.semutId} ${c.koloniName} ${c.roleCode}'.toLowerCase().contains(q);
    }).toList();
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator(color: nkGreen));
    if (_error != null) {
      return ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        children: [
          const SizedBox(height: 80),
          EmptyState(icon: '📇', title: 'Gagal memuat anggota', description: _error!),
          const SizedBox(height: 12),
          Center(child: OutlinedButton(onPressed: _load, child: const Text('Muat ulang'))),
        ],
      );
    }
    if (_contacts.isEmpty) {
      return ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        children: const [
          SizedBox(height: 80),
          EmptyState(icon: '🐜', title: 'Belum ada anggota', description: 'Belum ada anggota koloni lain yang bisa dikirimi pesan.'),
        ],
      );
    }
    final visible = _visibleContacts;
    if (visible.isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Text('Tidak ada anggota cocok. Coba kata kunci atau filter lain.', textAlign: TextAlign.center, style: TextStyle(color: nkMuted)),
        ),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: nkGreen,
      child: ListView.separated(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(12, 2, 12, 130),
        itemCount: visible.length,
        separatorBuilder: (_, __) => const SizedBox(height: 10),
        itemBuilder: (context, index) {
          final contact = visible[index];
          final isRatu = contact.kind == 'ratu';
          return GestureDetector(
            onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => DirectChatPage(contact: contact))),
            child: Container(
              decoration: nkCardDecoration(radius: 16, shadow: 3),
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  NkAvatar(text: initialsOf(contact.name), radius: 21, background: isRatu ? nkGold : nkGreen, foreground: isRatu ? nkInk : Colors.white),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          contact.name,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13, color: nkInk),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          [roleLabel(contact.roleCode), if (contact.semutId.isNotEmpty) contact.semutId, if (contact.koloniName.isNotEmpty) contact.koloniName].join(' · '),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 10.5, color: nkMuted),
                        ),
                      ],
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.all(7),
                    decoration: BoxDecoration(
                      color: nkCreamSoft,
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: const Color(0xFFE4E8DE), width: 1.4),
                    ),
                    child: const Icon(Icons.chat_bubble_outline_rounded, size: 15, color: nkInk),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }
}

/// Halaman chat DM 1:1 — native.
class DirectChatPage extends StatefulWidget {
  final SocialContact contact;

  const DirectChatPage({super.key, required this.contact});

  @override
  State<DirectChatPage> createState() => _DirectChatPageState();
}

class _DirectChatPageState extends State<DirectChatPage> {
  final _input = TextEditingController();
  final _scroll = ScrollController();
  final _banner = BannerCollapseController();
  Timer? _timer;

  List<ChatMessage> _messages = const [];
  bool _loading = true;
  bool _sending = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
    _timer = Timer.periodic(const Duration(seconds: 12), (_) => _load(silent: true));
  }

  @override
  void dispose() {
    _banner.dispose();
    _timer?.cancel();
    _input.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _load({bool silent = false}) async {
    final api = context.read<ApiClient>();
    try {
      final messages = await api.fetchMessages(koloniCode: api.identity?.koloniCode ?? widget.contact.koloniCode, partnerId: widget.contact.partnerId);
      if (!mounted) return;
      setState(() {
        _messages = messages;
        _loading = false;
      });
    } catch (e) {
      if (!mounted || silent) return;
      setState(() {
        _error = 'Pesan belum bisa dimuat.';
        _loading = false;
      });
    }
  }

  Future<void> _send() async {
    final text = _input.text.trim();
    if (text.isEmpty || _sending) return;
    final api = context.read<ApiClient>();
    setState(() => _sending = true);
    final koloni = api.identity?.koloniCode ?? widget.contact.koloniCode;
    final result = await api.sendMessage(koloniCode: koloni, partnerId: widget.contact.partnerId, body: text);
    if (!mounted) return;
    if (result.ok) {
      _input.clear();
      await _load();
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_scroll.hasClients) _scroll.jumpTo(_scroll.position.maxScrollExtent);
      });
    } else {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(result.error ?? 'Pesan gagal terkirim.')));
    }
    setState(() => _sending = false);
  }

  Future<void> _shareGuestLink() async {
    try {
      final result = await context.read<ApiClient>().fetchGuestCallLink(
        partnerId: widget.contact.partnerId,
      );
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
    final myPartnerId = context.read<ApiClient>().identity?.partnerId;
    return Scaffold(
      backgroundColor: nkCreamSoft,
      body: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: widget.contact.name,
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(
                icon: Icons.share_rounded,
                onTap: _shareGuestLink,
                tooltip: 'Salin tautan tamu',
              ),
            ],
          ),
          Expanded(child: _buildMessages(myPartnerId)),
          SafeArea(
            top: false,
            child: Container(
              padding: const EdgeInsets.fromLTRB(12, 8, 12, 8),
              decoration: const BoxDecoration(color: nkCreamSoft, border: Border(top: BorderSide(color: Color(0xFFE4E8DE), width: 1.4))),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Expanded(
                    child: TextField(
                      controller: _input,
                      minLines: 1,
                      maxLines: 5,
                      decoration: InputDecoration(
                        hintText: 'Tulis pesan…',
                        isDense: true,
                        filled: true,
                        fillColor: nkPaper,
                        hintStyle: const TextStyle(fontSize: 13, color: nkMuted),
                        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Color(0xFFE4E8DE), width: 1.4)),
                        enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Color(0xFFE4E8DE), width: 1.4)),
                        focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Color(0xFFE4E8DE), width: 1.4)),
                      ),
                      textInputAction: TextInputAction.send,
                      onSubmitted: (_) => _send(),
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
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildMessages(int? myPartnerId) {
    if (_loading) return const Center(child: CircularProgressIndicator(color: nkGreen));
    if (_error != null && _messages.isEmpty) return Center(child: Text(_error!, style: const TextStyle(color: nkMuted)));
    if (_messages.isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Text('Belum ada pesan. Sapa lebih dulu 👋', textAlign: TextAlign.center, style: TextStyle(color: nkMuted)),
        ),
      );
    }
    return ListView.builder(
      controller: _scroll,
      padding: const EdgeInsets.fromLTRB(12, 10, 12, 8),
      itemCount: _messages.length,
      itemBuilder: (context, index) {
        final message = _messages[index];
        final mine = myPartnerId != null && message.fromPartnerId == myPartnerId;
        return Padding(
          padding: const EdgeInsets.only(bottom: 8),
          child: Align(
            alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
            child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: MediaQuery.of(context).size.width * 0.78),
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
                decoration: BoxDecoration(
                  color: mine ? nkGreen : nkPaper,
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: const Color(0xFFE4E8DE), width: 1.4),
                  boxShadow: const [BoxShadow(color: Color(0x1F000000), offset: Offset(0, 2), blurRadius: 6)],
                ),
                child: Text(
                  stripHtml(message.body),
                  style: TextStyle(color: mine ? Colors.white : nkInk, fontSize: 13, height: 1.35),
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}
