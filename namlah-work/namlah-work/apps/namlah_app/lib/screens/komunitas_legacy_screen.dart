import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/hero_banner.dart';
import '../widgets/product_image.dart';
import 'article_screen.dart';
import 'post_thread_screen.dart';

/// Komunitas V1 — Beranda (kabar), Artikel, Diskusi (ruang forum), Pesan (DM).
class KomunitasLegacyScreen extends StatefulWidget {
  const KomunitasLegacyScreen({super.key});

  @override
  State<KomunitasLegacyScreen> createState() => _KomunitasScreenState();
}

class _KomunitasScreenState extends State<KomunitasLegacyScreen> with SingleTickerProviderStateMixin {
  late final TabController _tabs;
  final _banner = BannerCollapseController();
  final _composer = TextEditingController();
  final _search = TextEditingController();
  final _searchFocus = FocusNode();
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

  @override
  void initState() {
    super.initState();
    _tabs = TabController(length: 4, vsync: this);
    _tabs.addListener(_onTabChanged);
    _load();
  }

  void _onTabChanged() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _banner.dispose();
    _tabs.removeListener(_onTabChanged);
    _tabs.dispose();
    _composer.dispose();
    _search.dispose();
    _searchFocus.dispose();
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

  List<String> get _forums => _posts.map((p) => p.forum).toSet().toList()..sort();

  List<String> get _blogs => _articles.map((a) => a.blogName).toSet().toList()..sort();

  Future<void> _openFilterSheet() async {
    final tab = _tabs.index;
    final title = switch (tab) {
      1 => 'Filter blog',
      3 => 'Filter anggota',
      _ => 'Filter forum',
    };
    final options = <(String?, String)>[
      switch (tab) {
        1 => (null, 'Semua blog'),
        3 => (null, 'Semua anggota'),
        _ => (null, 'Semua forum'),
      },
      if (tab == 1)
        for (final blog in _blogs) (blog, blog)
      else if (tab == 3) ...[
        ('ratu', 'Ratu Semut'),
        ('bukan', 'Semut lainnya'),
      ]
      else
        for (final forum in _forums) (forum, forum),
    ];
    final current = switch (tab) {
      1 => _blogFilter,
      3 => _contactFilter,
      _ => _forumFilter,
    };
    final picked = await showModalBottomSheet<(String?,)>(
      context: context,
      backgroundColor: kCream,
      showDragHandle: true,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
      builder: (context) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 4, 16, 20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(title, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: kDeep)),
              const SizedBox(height: 10),
              for (final (value, label) in options)
                ListTile(
                  leading: Icon(current == value ? Icons.radio_button_checked_rounded : Icons.radio_button_unchecked_rounded, color: current == value ? kGreen : kMuted),
                  title: Text(label, style: TextStyle(fontWeight: FontWeight.w800, color: current == value ? kDeep : kInk)),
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
      } else if (tab == 3) {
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
        _error = 'Kabar komunitas belum bisa dimuat. Periksa koneksi.';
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
    final result = await api.createPost(body: body, koloniCode: api.identity?.koloniCode ?? '', semutId: api.identity?.semutId ?? '', forumId: forumId);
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
    setState(() => _posting = false);
  }

  @override
  Widget build(BuildContext context) {
    return NotificationListener<ScrollNotification>(
      onNotification: _banner.handleScroll,
      child: ColoredBox(
        color: kCream,
        child: Column(
          children: [
            AppHeroBanner(
              controller: _banner,
              name: (context.read<ApiClient>().identity?.name?.trim().isNotEmpty ?? false)
                  ? context.read<ApiClient>().identity!.name!.trim()
                  : 'Semut',
              koloni: context.read<ApiClient>().identity?.koloniCode?.trim() ?? '',
              role: context.read<ApiClient>().identity?.roleCode ?? '',
              semutId: context.read<ApiClient>().identity?.semutId ?? '',
              pageTitle: 'Komunitas',
              onBack: () => Navigator.of(context).maybePop(),
              controls: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  TabBar(
                    controller: _tabs,
                    isScrollable: true,
                    tabAlignment: TabAlignment.start,
                    dividerColor: Colors.transparent,
                    labelColor: kInk,
                    unselectedLabelColor: kMuted,
                    indicatorColor: kDeep,
                    indicatorWeight: 3,
                    labelStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800),
                    unselectedLabelStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
                    tabs: const [
                      Tab(text: 'Beranda'),
                      Tab(text: 'Artikel'),
                      Tab(text: 'Diskusi'),
                      Tab(text: 'Pesan'),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      Expanded(
                        child: HeroSearchField(
                          controller: _search,
                          focusNode: _searchFocus,
                          hintText: switch (_tabs.index) {
                            1 => 'Cari artikel...',
                            3 => 'Cari anggota...',
                            _ => 'Cari komunitas...',
                          },
                        ),
                      ),
                      const SizedBox(width: 8),
                      HeroIconButton(
                        icon: Icons.filter_list_rounded,
                        onTap: _openFilterSheet,
                        tooltip: 'Filter',
                      ),
                    ],
                  ),
                ],
              ),
            ),
        Expanded(
          child: TabBarView(
            controller: _tabs,
            children: [
              _buildFeedTab(),
              _buildArticlesTab(),
              _buildDiscussTab(),
              MessagesTab(query: _query, kindFilter: _contactFilter),
            ],
          ),
        ),
      ],
      ),
    ),
    );
  }

  Widget _buildFeedTab() {
    return RefreshIndicator(
      onRefresh: _load,
      color: kGreen,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(12, 12, 12, 130),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Column(
                children: [
                  TextField(
                    controller: _composer,
                    maxLines: 2,
                    minLines: 1,
                    decoration: const InputDecoration(hintText: 'Apa kabar koloni?', border: InputBorder.none, filled: false, isDense: true),
                  ),
                  const Divider(),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.end,
                    children: [
                      FilledButton.icon(
                        onPressed: _posting ? null : _post,
                        style: FilledButton.styleFrom(backgroundColor: kGreen),
                        icon: _posting
                            ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                            : const Icon(Icons.send_rounded, size: 16),
                        label: const Text('Kirim'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 10),
          _buildCommon(leading: null, onOpenPost: _openThread),
        ],
      ),
    );
  }

  Widget _buildDiscussTab() {
    final selectedSpace = _spaces.where((s) => s.id == _selectedSpaceId).firstOrNull;
    return RefreshIndicator(
      onRefresh: () async {
        await _load();
        if (_selectedSpaceId != null) await _loadSpacePosts();
      },
      color: kGreen,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(12, 12, 12, 130),
        children: [
          if (_spaces.isNotEmpty)
            Wrap(
              spacing: 8,
              runSpacing: 6,
              children: [
                ChoiceChip(
                  label: const Text('Semua'),
                  selected: _selectedSpaceId == null,
                  onSelected: (_) => _selectSpace(null),
                ),
                for (final space in _spaces)
                  ChoiceChip(
                    label: Text(space.name),
                    selected: _selectedSpaceId == space.id,
                    onSelected: (_) => _selectSpace(_selectedSpaceId == space.id ? null : space.id),
                  ),
              ],
            ),
          if (_spaces.isNotEmpty) const SizedBox(height: 10),
          if (selectedSpace != null) ...[
            Card(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(12, 10, 12, 10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(selectedSpace.name, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w900, color: kDeep)),
                    if (selectedSpace.description.isNotEmpty) ...[
                      const SizedBox(height: 2),
                      Text(selectedSpace.description, style: const TextStyle(fontSize: 11.5, color: kMuted, height: 1.35)),
                    ],
                    const SizedBox(height: 8),
                    TextField(
                      controller: _composer,
                      maxLines: 2,
                      minLines: 1,
                      decoration: InputDecoration(hintText: 'Mulai diskusi di ${selectedSpace.name}…', border: InputBorder.none, filled: false, isDense: true),
                    ),
                    const Divider(),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.end,
                      children: [
                        FilledButton.icon(
                          onPressed: _posting ? null : _post,
                          style: FilledButton.styleFrom(backgroundColor: kGreen),
                          icon: _posting
                              ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                              : const Icon(Icons.send_rounded, size: 16),
                          label: const Text('Kirim'),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 10),
            if (_spaceLoading)
              const Padding(padding: EdgeInsets.only(top: 60), child: Center(child: CircularProgressIndicator(color: kGreen)))
            else if (_spaceError != null)
              Padding(
                padding: const EdgeInsets.only(top: 60),
                child: Center(child: Column(children: [Text(_spaceError!), const SizedBox(height: 12), OutlinedButton(onPressed: _loadSpacePosts, child: const Text('Muat ulang'))])),
              )
            else ...[
              if (_visibleSpacePosts.isEmpty)
                const Padding(
                  padding: EdgeInsets.only(top: 70),
                  child: EmptyState(icon: '💬', title: 'Belum ada topik', description: 'Jadi yang pertama menulis di ruang ini.'),
                )
              else
                for (final post in _visibleSpacePosts) Padding(padding: const EdgeInsets.only(bottom: 10), child: _PostCard(post: post, onTap: () => _openThread(post))),
            ],
          ] else
            _buildCommon(leading: null, onOpenPost: _openThread),
        ],
      ),
    );
  }

  Widget _buildCommon({Widget? leading, required void Function(ForumPost post) onOpenPost}) {
    if (_loading) {
      return const Padding(padding: EdgeInsets.only(top: 60), child: Center(child: CircularProgressIndicator(color: kGreen)));
    }
    if (_error != null) {
      return Padding(
        padding: const EdgeInsets.only(top: 60),
        child: Center(child: Column(children: [Text(_error!), const SizedBox(height: 12), OutlinedButton(onPressed: _load, child: const Text('Muat ulang'))])),
      );
    }
    if (_posts.isEmpty) {
      return const Padding(
        padding: EdgeInsets.only(top: 70),
        child: EmptyState(icon: '📦', title: 'Belum ada kabar', description: 'Jadilah yang pertama menulis di ruang komunitas koloni Anda.'),
      );
    }
    final visible = _visiblePosts;
    if (visible.isEmpty) {
      return Padding(
        padding: const EdgeInsets.only(top: 70),
        child: Center(child: Column(children: [const Icon(Icons.search_off_rounded, size: 38, color: kMuted), const SizedBox(height: 10), const Text('Tidak ada kabar cocok. Coba kata kunci atau filter lain.', textAlign: TextAlign.center), const SizedBox(height: 12), OutlinedButton(onPressed: () => setState(() { _search.clear(); _forumFilter = null; }), child: const Text('Hapus pencarian & filter'))])),
      );
    }
    return Column(
      children: [
        if (leading != null) leading,
        for (final post in visible) Padding(padding: const EdgeInsets.only(bottom: 10), child: _PostCard(post: post, onTap: () => onOpenPost(post))),
      ],
    );
  }

  Widget _buildArticlesTab() {
    if (_loading) {
      return const Center(child: CircularProgressIndicator(color: kGreen));
    }
    final visible = _visibleArticles;
    if (_articles.isEmpty) {
      return ListView(
        children: const [
          SizedBox(height: 90),
          Icon(Icons.newspaper_rounded, size: 42, color: kMuted),
          SizedBox(height: 10),
          Padding(padding: EdgeInsets.symmetric(horizontal: 40), child: Text('Belum ada artikel koloni.', textAlign: TextAlign.center)),
        ],
      );
    }
    if (visible.isEmpty) {
      return ListView(
        children: [
          const SizedBox(height: 90),
          const Icon(Icons.search_off_rounded, size: 42, color: kMuted),
          const SizedBox(height: 10),
          const Padding(padding: EdgeInsets.symmetric(horizontal: 40), child: Text('Tidak ada artikel cocok. Coba kata kunci atau blog lain.', textAlign: TextAlign.center)),
          const SizedBox(height: 12),
          Center(child: OutlinedButton(onPressed: () => setState(() { _search.clear(); _blogFilter = null; }), child: const Text('Hapus pencarian & filter'))),
        ],
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: kGreen,
      child: ListView.separated(
        padding: const EdgeInsets.fromLTRB(12, 12, 12, 130),
        itemCount: visible.length,
        separatorBuilder: (_, __) => const SizedBox(height: 10),
        itemBuilder: (context, index) {
          final article = visible[index];
          return Card(
            clipBehavior: Clip.antiAlias,
            child: InkWell(
              onTap: () => _openArticle(article),
              borderRadius: BorderRadius.circular(12),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.newspaper_rounded, size: 14, color: kGold),
                        const SizedBox(width: 6),
                        Flexible(
                          child: Text(article.blogName.toUpperCase(), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 0.6, color: kMuted)),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Text(article.name, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w800, color: kDeep, height: 1.3)),
                    if (article.subtitle.isNotEmpty) ...[const SizedBox(height: 2), Text(article.subtitle, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: kInk))],
                    if (article.excerpt.isNotEmpty) ...[const SizedBox(height: 6), Text(article.excerpt, maxLines: 3, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, color: kMuted, height: 1.35))],
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        Expanded(
                          child: Text('${article.authorName} · ${article.postDate}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5, color: kMuted)),
                        ),
                        const Text('Baca', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: kGreen)),
                        const Icon(Icons.chevron_right_rounded, size: 16, color: kGreen),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}

class _PostCard extends StatelessWidget {
  final ForumPost post;
  final VoidCallback? onTap;

  const _PostCard({required this.post, this.onTap});

  @override
  Widget build(BuildContext context) {
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (post.title.isNotEmpty && post.title != post.body) ...[
                Text(post.title.replaceFirst(RegExp(r'^\[[^\]]*\]\s*'), ''), style: const TextStyle(fontSize: 14.5, fontWeight: FontWeight.w800, color: kDeep)),
                const SizedBox(height: 4),
              ],
              Text(post.body, maxLines: 6, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13, height: 1.4, color: kInk)),
              const SizedBox(height: 10),
              Row(
                children: [
                  CircleAvatar(radius: 13, backgroundColor: kGreen, child: Text(initialsOf(post.author), style: const TextStyle(fontSize: 9, color: Colors.white, fontWeight: FontWeight.w800))),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text('${post.author} · ${post.forum} · ${timeAgo(post.createdAt)}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5, color: kMuted)),
                  ),
                  const SizedBox(width: 6),
                  Icon(Icons.mode_comment_outlined, size: 13, color: kMuted),
                  const SizedBox(width: 3),
                  Text('${post.childCount}', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kMuted)),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class MessagesTab extends StatefulWidget {
  final String query;
  final String? kindFilter;

  const MessagesTab({super.key, this.query = '', this.kindFilter});

  @override
  State<MessagesTab> createState() => _MessagesTabState();
}

class _MessagesTabState extends State<MessagesTab> {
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
    final q = widget.query.trim().toLowerCase();
    return _contacts.where((c) {
      if (widget.kindFilter == 'ratu' && c.kind != 'ratu') return false;
      if (widget.kindFilter == 'bukan' && c.kind == 'ratu') return false;
      if (q.isEmpty) return true;
      return '${c.name} ${c.semutId} ${c.koloniName} ${c.roleCode}'.toLowerCase().contains(q);
    }).toList();
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_error != null) {
      return Center(child: Column(mainAxisSize: MainAxisSize.min, children: [Text(_error!), const SizedBox(height: 12), OutlinedButton(onPressed: _load, child: const Text('Muat ulang'))]));
    }
    if (_contacts.isEmpty) {
      return const Center(child: Text('Belum ada anggota koloni lain.'));
    }
    final visible = _visibleContacts;
    if (visible.isEmpty) {
      return const Center(child: Text('Tidak ada anggota cocok. Coba kata kunci atau filter lain.'));
    }
    return RefreshIndicator(
      onRefresh: _load,
      color: kGreen,
      child: ListView.separated(
        padding: const EdgeInsets.all(12),
        itemCount: visible.length,
        separatorBuilder: (_, __) => const SizedBox(height: 8),
        itemBuilder: (context, index) {
          final contact = visible[index];
          final isRatu = contact.kind == 'ratu';
          return Card(
            child: ListTile(
              leading: CircleAvatar(backgroundColor: isRatu ? kGold : kGreen, child: Text(initialsOf(contact.name), style: TextStyle(color: isRatu ? kDeep : Colors.white, fontWeight: FontWeight.w800, fontSize: 12))),
              title: Text(contact.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
              subtitle: Text([_contactRole(contact.roleCode), if (contact.semutId.isNotEmpty) contact.semutId, if (contact.koloniName.isNotEmpty) contact.koloniName].join(' · '), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11)),
              trailing: const Icon(Icons.chat_bubble_outline_rounded, size: 18, color: kGreen),
              onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => ChatPage(contact: contact))),
            ),
          );
        },
      ),
    );
  }

  String _contactRole(String role) => roleLabel(role);
}

class ChatPage extends StatefulWidget {
  final SocialContact contact;

  const ChatPage({super.key, required this.contact});

  @override
  State<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends State<ChatPage> {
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
    } else {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(result.error ?? 'Pesan gagal terkirim.')));
    }
    setState(() => _sending = false);
  }

  @override
  Widget build(BuildContext context) {
    final myPartnerId = context.read<ApiClient>().identity?.partnerId;
    return Scaffold(
      backgroundColor: kCream,
      body: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: widget.contact.name,
            onBack: () => Navigator.of(context).maybePop(),
          ),
          Expanded(child: _buildMessages(myPartnerId)),
          SafeArea(
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
              decoration: const BoxDecoration(color: Colors.white, border: Border(top: BorderSide(color: Color(0xFFE4E8DE)))),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _input,
                      decoration: const InputDecoration(hintText: 'Tulis pesan…', isDense: true, contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10)),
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
    );
  }

  Widget _buildMessages(int? myPartnerId) {
    if (_loading) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_error != null && _messages.isEmpty) return Center(child: Text(_error!));
    if (_messages.isEmpty) {
      return const Center(child: Text('Belum ada pesan. Sapa lebih dulu 👋'));
    }
    return ListView.builder(
      controller: _scroll,
      padding: const EdgeInsets.fromLTRB(12, 10, 12, 8),
      itemCount: _messages.length,
      itemBuilder: (context, index) {
        final message = _messages[index];
        final mine = myPartnerId != null && message.fromPartnerId == myPartnerId;
        return Align(
          alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
          child: Container(
            margin: const EdgeInsets.symmetric(vertical: 3),
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            constraints: const BoxConstraints(maxWidth: 280),
            decoration: BoxDecoration(
              color: mine ? kGreen : Colors.white,
              borderRadius: BorderRadius.only(
                topLeft: const Radius.circular(14),
                topRight: const Radius.circular(14),
                bottomLeft: Radius.circular(mine ? 14 : 2),
                bottomRight: Radius.circular(mine ? 2 : 14),
              ),
              border: mine ? null : Border.all(color: const Color(0xFFE4E8DE)),
            ),
            child: Text(message.body, style: TextStyle(color: mine ? Colors.white : kInk, fontSize: 13, height: 1.35)),
          ),
        );
      },
    );
  }
}
