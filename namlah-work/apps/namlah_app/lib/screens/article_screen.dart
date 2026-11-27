import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/sarang_semut.dart';
import '../widgets/hero_banner.dart';

/// Halaman baca artikel Odoo (blog.post) — detail diambil dari
/// `GET /api/blog/posts?id=N`. Konten HTML dirender sebagai teks polos.
class ArticleScreen extends StatefulWidget {
  final BlogPostSummary article;

  const ArticleScreen({super.key, required this.article});

  @override
  State<ArticleScreen> createState() => _ArticleScreenState();
}

class _ArticleScreenState extends State<ArticleScreen> {
  final _banner = BannerCollapseController();

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }
  BlogPostDetail? _detail;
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
    final detail = await context.read<ApiClient>().fetchArticle(widget.article.id);
    if (!mounted) return;
    setState(() {
      _detail = detail;
      _loading = false;
      _error = detail == null ? 'Artikel belum bisa dibuka. Periksa koneksi.' : null;
    });
  }

  @override
  Widget build(BuildContext context) {
    final summary = widget.article;
    final title = _detail?.name ?? summary.name;
    final blogName = _detail?.blogName ?? summary.blogName;
    final subtitle = _detail?.subtitle ?? summary.subtitle;
    final author = _detail?.authorName ?? summary.authorName;
    final postDate = _detail?.postDate ?? summary.postDate;
    final visits = _detail?.visits ?? summary.visits;

    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Artikel',
            onBack: () => Navigator.of(context).maybePop(),
          ),
          Expanded(
            child: Scaffold(
      backgroundColor: nkCreamSoft,
      body: _loading
          ? const Center(child: CircularProgressIndicator(color: nkGreen))
          : _error != null
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(Icons.article_outlined, size: 40, color: nkMuted),
                        const SizedBox(height: 10),
                        Text(_error!, textAlign: TextAlign.center),
                        const SizedBox(height: 12),
                        OutlinedButton(onPressed: _load, child: const Text('Muat ulang')),
                      ],
                    ),
                  ),
                )
              : ListView(
                  padding: const EdgeInsets.fromLTRB(18, 16, 18, 48),
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.newspaper_rounded, size: 14, color: nkGoldDeep),
                        const SizedBox(width: 6),
                        Flexible(
                          child: Text(
                            blogName.toUpperCase(),
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, letterSpacing: 0.6, color: nkMuted),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Text(title, style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w900, color: nkInk, height: 1.25)),
                    if (subtitle.isNotEmpty && subtitle != 'false') ...[
                      const SizedBox(height: 6),
                      Text(subtitle, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w700, color: nkInk, height: 1.35)),
                    ],
                    const SizedBox(height: 8),
                    Text('$author · $postDate · $visits kunjungan', style: const TextStyle(fontSize: 10.5, color: nkMuted)),
                    const Divider(height: 28),
                    Text(
                      (_detail?.contentText.isNotEmpty ?? false) ? _detail!.contentText : summary.excerpt,
                      style: const TextStyle(fontSize: 13.5, color: nkInk, height: 1.55),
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
