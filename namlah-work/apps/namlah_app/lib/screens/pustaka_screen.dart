import 'dart:async';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import '../widgets/hero_banner.dart';
import '../widgets/selection_field.dart';
import 'create_koloni_screen.dart';
import 'pustaka_reader_screen.dart';

// Pemilih berkas dart:html hanya dipakai di web. Karena helper tidak boleh
// dibuat di file lain, library ini mengimpor dirinya sendiri sebagai fallback
// (stub dengan nama yang sama seperti API dart:html yang dipakai).
// ignore: avoid_web_libraries_in_flutter, deprecated_member_use
import 'pustaka_screen.dart' if (dart.library.html) 'dart:html' as webfile;

class FileUploadInputElement {
  String accept = '';
  bool multiple = false;
  List<dynamic>? files;
  Stream<dynamic> get onChange => const Stream<dynamic>.empty();
  void click() {}
  void remove() {}
}

class FileReader {
  Stream<dynamic> get onLoadEnd => const Stream<dynamic>.empty();
  Object? get result => null;
  void readAsDataUrl(dynamic blob) {}
}

final dynamic document = null;

typedef _PickedFile = ({String name, String base64});

Future<_PickedFile?> _pickWebFile(String accept) async {
  if (!kIsWeb) return null;
  final input = webfile.FileUploadInputElement()..accept = accept;
  final done = Completer<_PickedFile?>();
  StreamSubscription<dynamic>? readerSub;
  final subscription = input.onChange.listen((_) {
    final files = input.files;
    if (files == null || files.isEmpty) {
      if (!done.isCompleted) done.complete(null);
      return;
    }
    final file = files.first;
    final reader = webfile.FileReader();
    readerSub = reader.onLoadEnd.listen((_) {
      final uri = reader.result as String? ?? '';
      final comma = uri.indexOf(',');
      final data = comma >= 0 ? uri.substring(comma + 1) : uri;
      if (!done.isCompleted) done.complete((name: '${file.name}', base64: data));
    });
    reader.readAsDataUrl(file);
  });
  webfile.document.body?.append(input);
  input.click();
  final picked = await done.future;
  await subscription.cancel();
  await readerSub?.cancel();
  input.remove();
  return picked;
}

/// Pustaka digital koloni — katalog buku + progres baca (`/api/pustaka/*`).
/// Ratu/admin mendapat tab Kelola Pustaka; anggota biasa tetap melihat katalog.
class PustakaScreen extends StatefulWidget {
  const PustakaScreen({super.key});

  @override
  State<PustakaScreen> createState() => _PustakaScreenState();
}

class _PustakaScreenState extends State<PustakaScreen> with SingleTickerProviderStateMixin {
  final _banner = BannerCollapseController();
  final _search = TextEditingController();
  final _covers = <int, Uint8List>{};
  late final TabController _tabs = TabController(length: 2, vsync: this);
  List<PustakaCategory> _categories = const [];
  PustakaBookPage _page = const PustakaBookPage(books: []);
  int? _categoryId;
  bool _loading = true;
  String? _error;

  bool get _canManage {
    final role = context.read<ApiClient>().identity?.roleCode?.toLowerCase() ?? '';
    return role == 'admin' || role == 'ratu';
  }

  @override
  void initState() {
    super.initState();
    _loadCategories();
    _load();
  }

  @override
  void dispose() {
    _banner.dispose();
    _search.dispose();
    _tabs.dispose();
    super.dispose();
  }

  Future<void> _loadCategories() async {
    try {
      final rows = await context.read<ApiClient>().fetchPustakaCategories();
      if (!mounted) return;
      setState(() => _categories = rows);
    } catch (_) {
      // Kategori opsional — katalog tetap bisa dipakai tanpa filter.
    }
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final page = await context.read<ApiClient>().fetchPustakaBooks(
            q: _search.text.trim(),
            categoryId: _categoryId,
            limit: 50,
          );
      if (!mounted) return;
      setState(() {
        _page = page;
        _loading = false;
      });
      for (final book in page.books.where((b) => b.hasCover)) {
        await _loadCover(book);
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = friendlyError(e);
      });
    }
  }

  Future<void> _loadCover(PustakaBook book) async {
    if (_covers.containsKey(book.id)) return;
    try {
      final api = context.read<ApiClient>();
      final res = await api.dio.get<List<int>>(
        api.pustakaCoverUrl(book.id),
        options: Options(responseType: ResponseType.bytes),
      );
      if (!mounted || res.data == null) return;
      setState(() => _covers[book.id] = Uint8List.fromList(res.data!));
    } catch (_) {
      // Cover opsional.
    }
  }

  Future<void> _openBook(PustakaBook book) async {
    final changed = await Navigator.of(context).push<bool>(
      MaterialPageRoute(builder: (_) => PustakaBookScreen(bookId: book.id)),
    );
    if (changed == true && mounted) _load();
  }

  Widget _buildCatalog() {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 10, 12, 4),
          child: TextField(
            controller: _search,
            textInputAction: TextInputAction.search,
            onSubmitted: (_) => _load(),
            decoration: InputDecoration(
              hintText: 'Cari judul atau penulis…',
              prefixIcon: const Icon(Icons.search_rounded, size: 18),
              suffixIcon: IconButton(
                icon: const Icon(Icons.arrow_circle_right_rounded),
                tooltip: 'Cari',
                onPressed: _load,
              ),
              isDense: true,
            ),
          ),
        ),
        if (_categories.isNotEmpty)
          SizedBox(
            height: 42,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 12),
              itemCount: _categories.length + 1,
              separatorBuilder: (_, __) => const SizedBox(width: 6),
              itemBuilder: (context, i) {
                final id = i == 0 ? null : _categories[i - 1].id;
                final label = i == 0 ? 'Semua' : _categories[i - 1].name;
                final selected = _categoryId == id;
                return FilterChip(
                  label: Text(label, style: TextStyle(fontSize: 11, color: selected ? Colors.white : kInk)),
                  selected: selected,
                  backgroundColor: kCream,
                  selectedColor: kGreen,
                  onSelected: (_) {
                    setState(() => _categoryId = id);
                    _load();
                  },
                );
              },
            ),
          ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 4),
          child: Align(
            alignment: Alignment.centerLeft,
            child: Text('${_page.total} buku tersedia', style: const TextStyle(fontSize: 11, color: kMuted)),
          ),
        ),
        Expanded(
          child: Scaffold(
            body: _loading
                ? const Center(child: CircularProgressIndicator(color: kGreen))
                : _error != null
                    ? Center(
                        child: Padding(
                          padding: const EdgeInsets.all(24),
                          child: Column(mainAxisSize: MainAxisSize.min, children: [
                            const Icon(Icons.wifi_off_rounded, size: 40, color: kMuted),
                            const SizedBox(height: 10),
                            Text(_error!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted)),
                            const SizedBox(height: 10),
                            OutlinedButton(onPressed: _load, child: const Text('Coba lagi')),
                          ]),
                        ),
                      )
                    : _page.books.isEmpty
                        ? const EmptyState(
                            icon: '📚',
                            title: 'Belum ada buku',
                            description: 'Katalog pustaka akan tampil di sini setelah buku diterbitkan.',
                          )
                        : RefreshIndicator(
                            onRefresh: _load,
                            color: kGreen,
                            child: ListView.separated(
                              padding: const EdgeInsets.fromLTRB(12, 8, 12, 30),
                              itemCount: _page.books.length,
                              separatorBuilder: (_, __) => const SizedBox(height: 8),
                              itemBuilder: (context, i) {
                                final book = _page.books[i];
                                final bytes = _covers[book.id];
                                return Card(
                                  child: ListTile(
                                    leading: SizedBox(
                                      width: 42,
                                      height: 56,
                                      child: bytes != null
                                          ? ClipRRect(
                                              borderRadius: BorderRadius.circular(4),
                                              child: Image.memory(bytes, fit: BoxFit.cover, gaplessPlayback: true),
                                            )
                                          : Container(
                                              decoration: BoxDecoration(
                                                color: kGreen.withValues(alpha: 0.1),
                                                borderRadius: BorderRadius.circular(4),
                                              ),
                                              child: const Icon(Icons.menu_book_rounded, color: kGreen, size: 22),
                                            ),
                                    ),
                                    title: Text(book.title, maxLines: 2, overflow: TextOverflow.ellipsis,
                                        style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
                                    subtitle: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        const SizedBox(height: 2),
                                        Text(
                                          [book.author, book.category].where((s) => s.isNotEmpty).join(' · '),
                                          style: const TextStyle(fontSize: 11, color: kMuted),
                                        ),
                                        if (book.percent > 0)
                                          Padding(
                                            padding: const EdgeInsets.only(top: 5),
                                            child: LinearProgressIndicator(
                                              value: (book.percent / 100).clamp(0.0, 1.0),
                                              color: kGreen,
                                              minHeight: 3,
                                            ),
                                          ),
                                      ],
                                    ),
                                    trailing: const Icon(Icons.chevron_right_rounded, size: 18, color: kMuted),
                                    onTap: () => _openBook(book),
                                  ),
                                );
                              },
                            ),
                          ),
          ),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final canManage = _canManage;
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Pustaka',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(icon: Icons.refresh_rounded, onTap: _load, tooltip: 'Muat ulang'),
              HeroIconButton(
                icon: Icons.person_rounded,
                onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const PustakaMyLibraryScreen())),
                tooltip: 'Pustaka Saya',
              ),
              if (canManage)
                HeroIconButton(
                  icon: Icons.admin_panel_settings_rounded,
                  onTap: () => _tabs.animateTo(1),
                  tooltip: 'Kelola Pustaka',
                ),
            ],
          ),
          if (canManage)
            Padding(
              padding: const EdgeInsets.fromLTRB(12, 6, 12, 2),
              child: TabBar(
                controller: _tabs,
                labelColor: kGreen,
                unselectedLabelColor: kMuted,
                indicatorColor: kGold,
                labelStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800),
                unselectedLabelStyle: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700),
                tabs: const [
                  Tab(icon: Icon(Icons.menu_book_rounded, size: 18), text: 'Katalog'),
                  Tab(icon: Icon(Icons.library_add_rounded, size: 18), text: 'Kelola Pustaka'),
                ],
              ),
            ),
          Expanded(
            child: canManage
                ? TabBarView(
                    controller: _tabs,
                    children: [_buildCatalog(), const _PustakaManageScreen()],
                  )
                : _buildCatalog(),
          ),
        ],
      ),
    );
  }
}

/// Detail buku + progres baca.
class PustakaBookScreen extends StatefulWidget {
  const PustakaBookScreen({super.key, required this.bookId});

  final int bookId;

  @override
  State<PustakaBookScreen> createState() => _PustakaBookScreenState();
}

class _PustakaBookScreenState extends State<PustakaBookScreen> {
  final _banner = BannerCollapseController();
  final _reviewCtrl = TextEditingController();
  PustakaBook? _book;
  List<PustakaReview> _reviews = const [];
  bool _loading = true;
  String? _error;
  late double _percent;
  bool _saving = false;
  bool _checkingOut = false;
  bool _submittingReview = false;
  int _myRating = 5;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _banner.dispose();
    _reviewCtrl.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final api = context.read<ApiClient>();
      final book = await api.fetchPustakaBook(widget.bookId);
      if (!mounted) return;
      if (book == null) {
        setState(() {
          _loading = false;
          _error = 'Buku tidak ditemukan atau tidak tersedia untuk akun ini.';
        });
        return;
      }
      final reviews = book.reviews.isNotEmpty
          ? book.reviews
          : await api.fetchPustakaReviews(widget.bookId);
      if (!mounted) return;
      setState(() {
        _book = book;
        _reviews = reviews;
        _percent = book.percent.clamp(0.0, 100.0);
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = friendlyError(e);
      });
    }
  }

  Future<void> _openFile(String format) async {
    final api = context.read<ApiClient>();
    final book = _book;
    final canDownload = book?.canDownload == true;
    final uri = Uri.parse(canDownload
        ? api.pustakaDownloadUrl(widget.bookId, format: format)
        : api.pustakaFileUrl(widget.bookId, format: format));
    try {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Berkas tidak bisa dibuka di perangkat ini.')),
      );
    }
  }

  Future<void> _openReader() async {
    final book = _book;
    if (book == null) return;
    await Navigator.of(context).push<void>(
      MaterialPageRoute(
        builder: (_) => PustakaReaderScreen(book: book),
      ),
    );
    if (mounted) _load();
  }

  Future<void> _checkout() async {
    setState(() => _checkingOut = true);
    final res = await context.read<ApiClient>().checkoutPustakaBook(widget.bookId);
    if (!mounted) return;
    setState(() => _checkingOut = false);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(res.ok ? 'Checkout Rp0 berhasil. Entitlement aktif.' : (res.error ?? 'Checkout gagal.'))),
    );
    if (res.ok) _load();
  }

  Future<void> _submitReview() async {
    setState(() => _submittingReview = true);
    final res = await context.read<ApiClient>().submitPustakaReview(
      widget.bookId,
      rating: _myRating,
      feedback: _reviewCtrl.text.trim(),
    );
    if (!mounted) return;
    setState(() => _submittingReview = false);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(res.ok ? 'Ulasan terkirim.' : (res.error ?? 'Gagal mengirim ulasan.'))),
    );
    if (res.ok) {
      _reviewCtrl.clear();
      _load();
    }
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    final error = await context.read<ApiClient>().savePustakaProgress(
          widget.bookId,
          percent: _percent,
          page: _book?.page ?? 0,
        );
    if (!mounted) return;
    setState(() => _saving = false);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(error ?? 'Progres baca tersimpan.')),
    );
  }

  Future<void> _openLibraryLink(String rawUrl) async {
    final uri = Uri.tryParse(rawUrl.trim());
    if (uri == null) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Tautan perpustakaan tidak valid.')),
      );
      return;
    }
    try {
      final ok = await launchUrl(uri, mode: LaunchMode.externalApplication);
      if (!ok && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Tidak bisa membuka tautan perpustakaan.')),
        );
      }
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Tidak bisa membuka tautan perpustakaan.')),
      );
    }
  }

  Color _libraryTypeColor(String type) {
    switch (type) {
      case 'digital':
        return const Color(0xFF1F6FEB);
      case 'physical':
        return const Color(0xFF8B5A2B);
      case 'catalog':
      default:
        return kGreen;
    }
  }

  IconData _libraryTypeIcon(String type) {
    switch (type) {
      case 'digital':
        return Icons.phone_android_rounded;
      case 'physical':
        return Icons.account_balance_rounded;
      case 'catalog':
      default:
        return Icons.travel_explore_rounded;
    }
  }

  Widget _sectionTitle(String text) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: Text(text, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w800, color: kInk)),
  );

  @override
  Widget build(BuildContext context) {
    final book = _book;
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Detail Buku',
            onBack: () => Navigator.of(context).maybePop(),
          ),
          Expanded(
            child: Scaffold(
              backgroundColor: kCream,
              body: _loading
                  ? const Center(child: CircularProgressIndicator(color: kGreen))
                  : _error != null || book == null
                      ? Center(
                          child: Padding(
                            padding: const EdgeInsets.all(24),
                            child: Column(mainAxisSize: MainAxisSize.min, children: [
                              const Icon(Icons.menu_book_rounded, size: 40, color: kMuted),
                              const SizedBox(height: 10),
                              Text(_error ?? 'Buku tidak tersedia.',
                                  textAlign: TextAlign.center,
                                  style: const TextStyle(fontSize: 12, color: kMuted)),
                              const SizedBox(height: 10),
                              OutlinedButton(onPressed: _load, child: const Text('Coba lagi')),
                            ]),
                          ),
                        )
                      : RefreshIndicator(
                          onRefresh: _load,
                          color: kGreen,
                          child: ListView(
                            padding: const EdgeInsets.fromLTRB(16, 14, 16, 40),
                            children: [
                              Text(book.title,
                                  style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: kInk, height: 1.25)),
                              const SizedBox(height: 4),
                              Text([book.author, book.publisher, book.year > 0 ? '${book.year}' : '']
                                  .where((s) => s.isNotEmpty)
                                  .join(' · '),
                                  style: const TextStyle(fontSize: 12.5, color: kMuted)),
                              const SizedBox(height: 8),
                              Wrap(spacing: 6, runSpacing: 6, children: [
                                if (book.category.isNotEmpty)
                                  Chip(label: Text(book.category, style: const TextStyle(fontSize: 10))),
                                Chip(label: Text(book.isPublic ? 'Publik' : 'Anggota', style: const TextStyle(fontSize: 10))),
                                Chip(label: Text(book.hasEpub ? 'EPUB' : 'PDF', style: const TextStyle(fontSize: 10))),
                                if (book.languageLabel.isNotEmpty)
                                  Chip(label: Text(book.languageLabel, style: const TextStyle(fontSize: 10))),
                                if (book.ratingCount > 0)
                                  Chip(avatar: const Icon(Icons.star_rounded, size: 14, color: kGold), label: Text('${book.ratingAvg.toStringAsFixed(1)} (${book.ratingCount})', style: const TextStyle(fontSize: 10))),
                              ]),
                              const SizedBox(height: 14),
                              if (book.canRead && (book.hasPdf || book.hasEpub)) ...[
                                FilledButton.icon(
                                  onPressed: _openReader,
                                  icon: const Icon(Icons.menu_book_rounded, size: 18),
                                  label: Text(_percent > 0 ? 'Lanjutkan Membaca' : 'Baca Sekarang'),
                                  style: FilledButton.styleFrom(backgroundColor: kGreen, foregroundColor: Colors.white, padding: const EdgeInsets.symmetric(vertical: 14)),
                                ),
                                const SizedBox(height: 8),
                                Row(children: [
                                  if (book.canDownload)
                                    Expanded(child: OutlinedButton.icon(onPressed: () => _openFile(book.hasEpub ? 'epub' : 'pdf'), icon: const Icon(Icons.download_rounded, size: 18), label: const Text('Unduh')))
                                  else if (book.isDigitalAsset)
                                    Expanded(child: OutlinedButton.icon(onPressed: _checkingOut ? null : _checkout, icon: _checkingOut ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.shopping_bag_rounded, size: 18), label: Text(book.price <= 0 ? 'Dapatkan Buku (Rp0)' : 'Checkout'))),
                                  const SizedBox(width: 8),
                                  Expanded(child: OutlinedButton.icon(onPressed: () => _openFile(book.hasEpub ? 'epub' : 'pdf'), icon: const Icon(Icons.open_in_new_rounded, size: 18), label: const Text('Buka File'))),
                                ]),
                              ] else
                                Container(
                                  padding: const EdgeInsets.all(12),
                                  decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE5DCC8))),
                                  child: const Text('Buku ini belum tersedia untuk akun Anda. Masuk atau minta akses koloni.', style: TextStyle(fontSize: 12, color: kMuted)),
                                ),
                              if (book.hasEntitlement) ...[
                                const SizedBox(height: 10),
                                Container(
                                  padding: const EdgeInsets.all(12),
                                  decoration: BoxDecoration(color: const Color(0xFFEDF7ED), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFBFE0C4))),
                                  child: Text('Entitlement aktif${book.entitlement?.receiptNumber.isNotEmpty == true ? ' · Struk ${book.entitlement!.receiptNumber}' : ''}', style: const TextStyle(fontSize: 12, color: Color(0xFF1F5A2A), fontWeight: FontWeight.w700)),
                                ),
                              ],
                              const SizedBox(height: 20),
                              _sectionTitle('Deskripsi'),
                              Container(
                                width: double.infinity,
                                padding: const EdgeInsets.all(14),
                                decoration: BoxDecoration(
                                  color: Colors.white,
                                  borderRadius: BorderRadius.circular(14),
                                  border: Border.all(color: const Color(0xFFE8DCC0)),
                                ),
                                child: Text(
                                  book.descriptionFull.isNotEmpty ? book.descriptionFull : 'Belum ada deskripsi.',
                                  style: const TextStyle(fontSize: 13.5, height: 1.6, color: kInk),
                                ),
                              ),
                              const SizedBox(height: 20),
                              _sectionTitle('Informasi Buku'),
                              Container(
                                width: double.infinity,
                                padding: const EdgeInsets.all(14),
                                decoration: BoxDecoration(
                                  color: Colors.white,
                                  borderRadius: BorderRadius.circular(14),
                                  border: Border.all(color: const Color(0xFFE8DCC0)),
                                ),
                                child: Column(
                                  children: [
                                    _infoRow('Penulis', book.author),
                                    _infoRow('Penerbit', book.publisher),
                                    _infoRow('Tahun', book.year > 0 ? '${book.year}' : ''),
                                    _infoRow('ISBN', book.isbn),
                                    _infoRow('Bahasa', book.languageLabel.isNotEmpty ? book.languageLabel : book.language),
                                    _infoRow('Akses', book.isPublic ? 'Publik' : 'Anggota koloni'),
                                    _infoRow('Sumber', book.source),
                                    _infoRow('Lisensi', book.license),
                                  ],
                                ),
                              ),
                              const SizedBox(height: 20),
                              _sectionTitle('Ketersediaan di Perpustakaan'),
                              Container(
                                width: double.infinity,
                                padding: const EdgeInsets.all(14),
                                decoration: BoxDecoration(
                                  color: Colors.white,
                                  borderRadius: BorderRadius.circular(14),
                                  border: Border.all(color: const Color(0xFFE8DCC0)),
                                ),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    const Text(
                                      'Tautan pencarian/katalog untuk mengecek ketersediaan buku ini. Ketersediaan fisik/digital dapat berbeda di tiap perpustakaan.',
                                      style: TextStyle(fontSize: 11.5, color: kMuted, height: 1.45),
                                    ),
                                    if (book.libraryNotes.isNotEmpty) ...[
                                      const SizedBox(height: 10),
                                      Container(
                                        width: double.infinity,
                                        padding: const EdgeInsets.all(10),
                                        decoration: BoxDecoration(
                                          color: const Color(0xFFFFF8E8),
                                          borderRadius: BorderRadius.circular(10),
                                          border: Border.all(color: const Color(0xFFE8DCC0)),
                                        ),
                                        child: Text(book.libraryNotes, style: const TextStyle(fontSize: 12, color: kInk, height: 1.45)),
                                      ),
                                    ],
                                    const SizedBox(height: 12),
                                    if (book.libraryLinks.isEmpty)
                                      const Text('Belum ada tautan perpustakaan untuk buku ini.', style: TextStyle(fontSize: 12, color: kMuted))
                                    else
                                      ...book.libraryLinks.map((link) => Padding(
                                            padding: const EdgeInsets.only(bottom: 8),
                                            child: InkWell(
                                              borderRadius: BorderRadius.circular(12),
                                              onTap: () => _openLibraryLink(link.url),
                                              child: Container(
                                                padding: const EdgeInsets.all(12),
                                                decoration: BoxDecoration(
                                                  color: kCream.withValues(alpha: 0.45),
                                                  borderRadius: BorderRadius.circular(12),
                                                  border: Border.all(color: const Color(0xFFE8DCC0)),
                                                ),
                                                child: Row(
                                                  crossAxisAlignment: CrossAxisAlignment.start,
                                                  children: [
                                                    Container(
                                                      width: 34,
                                                      height: 34,
                                                      decoration: BoxDecoration(
                                                        color: _libraryTypeColor(link.type).withValues(alpha: 0.12),
                                                        borderRadius: BorderRadius.circular(10),
                                                      ),
                                                      child: Icon(_libraryTypeIcon(link.type), size: 18, color: _libraryTypeColor(link.type)),
                                                    ),
                                                    const SizedBox(width: 10),
                                                    Expanded(
                                                      child: Column(
                                                        crossAxisAlignment: CrossAxisAlignment.start,
                                                        children: [
                                                          Row(
                                                            children: [
                                                              Expanded(
                                                                child: Text(link.name, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w800, color: kInk)),
                                                              ),
                                                              Container(
                                                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                                                decoration: BoxDecoration(
                                                                  color: _libraryTypeColor(link.type).withValues(alpha: 0.12),
                                                                  borderRadius: BorderRadius.circular(999),
                                                                ),
                                                                child: Text(link.typeLabel, style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: _libraryTypeColor(link.type))),
                                                              ),
                                                            ],
                                                          ),
                                                          if (link.description.isNotEmpty) ...[
                                                            const SizedBox(height: 2),
                                                            Text(link.description, style: const TextStyle(fontSize: 11.5, color: kMuted, height: 1.35)),
                                                          ],
                                                          const SizedBox(height: 6),
                                                          const Row(
                                                            children: [
                                                              Icon(Icons.open_in_new_rounded, size: 14, color: kGreen),
                                                              SizedBox(width: 4),
                                                              Text('Cek ketersediaan', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, color: kGreen)),
                                                            ],
                                                          ),
                                                        ],
                                                      ),
                                                    ),
                                                  ],
                                                ),
                                              ),
                                            ),
                                          )),
                                  ],
                                ),
                              ),
                              const SizedBox(height: 20),
                              _sectionTitle('Progres Baca'),
                              Text('${_percent.round()}%', style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700)),
                              Slider(value: _percent, min: 0, max: 100, divisions: 20, label: '${_percent.round()}%', activeColor: kGreen, onChanged: (v) => setState(() => _percent = v)),
                              FilledButton.icon(onPressed: _saving ? null : _save, icon: _saving ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.save_rounded, size: 18), label: const Text('Simpan progres')),
                              const SizedBox(height: 24),
                              _sectionTitle('Ulasan & Komentar'),
                              if (_reviews.isEmpty)
                                const Text('Belum ada ulasan. Jadilah yang pertama.', style: TextStyle(fontSize: 12, color: kMuted))
                              else
                                ..._reviews.map((r) => Container(
                                  margin: const EdgeInsets.only(bottom: 8),
                                  padding: const EdgeInsets.all(12),
                                  decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE8DCC0))),
                                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                                    Row(children: [
                                      ...List.generate(5, (i) => Icon(i < r.rating ? Icons.star_rounded : Icons.star_border_rounded, size: 16, color: kGold)),
                                      const SizedBox(width: 8),
                                      Expanded(child: Text(r.author.isNotEmpty ? r.author : 'Anggota', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700))),
                                    ]),
                                    if (r.feedback.isNotEmpty) ...[const SizedBox(height: 4), Text(r.feedback, style: const TextStyle(fontSize: 12.5, height: 1.45))],
                                  ]),
                                )),
                              const SizedBox(height: 10),
                              Container(
                                padding: const EdgeInsets.all(12),
                                decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE8DCC0))),
                                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                                  const Text('Tulis ulasan', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700)),
                                  const SizedBox(height: 6),
                                  Row(children: List.generate(5, (i) => IconButton(onPressed: () => setState(() => _myRating = i + 1), icon: Icon(i < _myRating ? Icons.star_rounded : Icons.star_border_rounded, color: kGold)))),
                                  TextField(controller: _reviewCtrl, maxLines: 3, decoration: const InputDecoration(hintText: 'Bagikan pendapat Anda...', border: OutlineInputBorder())),
                                  const SizedBox(height: 8),
                                  FilledButton(onPressed: _submittingReview ? null : _submitReview, child: _submittingReview ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Text('Kirim Ulasan')),
                                ]),
                              ),
                              if (book.discussion != null) ...[
                                const SizedBox(height: 24),
                                _sectionTitle('Diskusi Komunitas'),
                                Container(
                                  padding: const EdgeInsets.all(12),
                                  decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE8DCC0))),
                                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                                    Text(book.discussion!.available ? 'Diskusi tersedia untuk buku ini.' : 'Diskusi komunitas belum tersedia.', style: const TextStyle(fontSize: 12.5)),
                                    if (book.discussion!.url.isNotEmpty) ...[
                                      const SizedBox(height: 8),
                                      OutlinedButton.icon(onPressed: () => launchUrl(Uri.parse(book.discussion!.url.startsWith('http') ? book.discussion!.url : '${context.read<ApiClient>().baseUrl}${book.discussion!.url}'), mode: LaunchMode.externalApplication), icon: const Icon(Icons.forum_rounded, size: 18), label: const Text('Buka Diskusi')),
                                    ],
                                  ]),
                                ),
                              ],
                            ],
                          ),
                        ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _infoRow(String label, String value) {
    if (value.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        SizedBox(width: 90, child: Text(label, style: const TextStyle(fontSize: 12, color: kMuted, fontWeight: FontWeight.w700))),
        Expanded(child: Text(value, style: const TextStyle(fontSize: 12.5, color: kInk))),
      ]),
    );
  }
}

// ============================================================ kelola pustaka

class _PustakaManageScreen extends StatefulWidget {
  const _PustakaManageScreen();

  @override
  State<_PustakaManageScreen> createState() => _PustakaManageScreenState();
}

class _PustakaManageScreenState extends State<_PustakaManageScreen> with SingleTickerProviderStateMixin {
  final _search = TextEditingController();
  late final TabController _tabs = TabController(length: 2, vsync: this);
  List<PustakaCategory> _categories = const [];
  List<PustakaBook> _books = const [];
  int? _categoryFilter;
  bool _loadingCategories = true;
  bool _loadingBooks = true;
  String? _categoryError;
  String? _bookError;

  @override
  void initState() {
    super.initState();
    _loadCategories();
    _loadBooks();
  }

  @override
  void dispose() {
    _search.dispose();
    _tabs.dispose();
    super.dispose();
  }

  void _snack(String message, {bool ok = false}) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message, style: TextStyle(color: ok ? kGreen : kInk, fontWeight: FontWeight.w700))),
    );
  }

  Future<void> _loadCategories() async {
    setState(() {
      _loadingCategories = true;
      _categoryError = null;
    });
    try {
      final rows = await context.read<ApiClient>().fetchPustakaCategories(includeInactive: true);
      if (!mounted) return;
      setState(() {
        _categories = rows;
        _loadingCategories = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _categoryError = friendlyError(e);
        _loadingCategories = false;
      });
    }
  }

  Future<void> _loadBooks() async {
    setState(() {
      _loadingBooks = true;
      _bookError = null;
    });
    try {
      final page = await context.read<ApiClient>().fetchPustakaBooks(
            q: _search.text.trim(),
            categoryId: _categoryFilter,
            limit: 100,
            includeUnpublished: true,
          );
      if (!mounted) return;
      setState(() {
        _books = page.books;
        _loadingBooks = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _bookError = friendlyError(e);
        _loadingBooks = false;
      });
    }
  }

  Future<void> _refresh() async {
    await Future.wait([_loadCategories(), _loadBooks()]);
  }

  Future<bool> _confirm(String title, String message) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(title),
        content: Text(message),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(false), child: const Text('Batal')),
          FilledButton(onPressed: () => Navigator.of(ctx).pop(true), child: const Text('Ya, lanjutkan')),
        ],
      ),
    );
    return ok == true;
  }

  Future<({int? id, String name})?> _showCategoryForm({PustakaCategory? category}) async {
    final api = context.read<ApiClient>();
    final saved = await showDialog<({int? id, String name})?>(
      context: context,
      builder: (_) => _CategoryFormDialog(
        category: category,
        onSave: (name, sequence, active) async {
          if (category == null) {
            return api.createPustakaCategory(
              name: name,
              sequence: sequence,
              active: active ?? true,
            );
          }
          final error = await api.updatePustakaCategory(
            category.id,
            name: name,
            sequence: sequence,
            active: active,
          );
          return (ok: error == null, error: error, id: category.id);
        },
      ),
    );
    if (saved != null && mounted) {
      _snack('Kategori tersimpan.', ok: true);
      await _refresh();
    }
    return saved;
  }

  Future<void> _deleteCategory(PustakaCategory category) async {
    final api = context.read<ApiClient>();
    if (!await _confirm('Hapus kategori?', 'Kategori "${category.name}" akan dihapus. Buku di dalamnya tidak ikut terhapus.')) return;
    String? error;
    try {
      error = await api.deletePustakaCategory(category.id);
    } catch (e) {
      error = friendlyError(e);
    }
    if (!mounted) return;
    _snack(error ?? 'Kategori dihapus.', ok: error == null);
    if (error == null) await _loadCategories();
  }

  Future<void> _showBookForm({PustakaBook? book}) async {
    final api = context.read<ApiClient>();
    final saved = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      backgroundColor: kCream,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
      builder: (_) => _BookFormSheet(api: api, book: book, categories: _categories),
    );
    if (saved == true && mounted) {
      _snack('Buku tersimpan.', ok: true);
      await _refresh();
    }
  }

  Future<void> _deleteBook(PustakaBook book) async {
    final api = context.read<ApiClient>();
    if (!await _confirm('Hapus buku?', '"${book.title}" akan dihapus beserta berkasnya.')) return;
    String? error;
    try {
      error = await api.deletePustakaBook(book.id);
    } catch (e) {
      error = friendlyError(e);
    }
    if (!mounted) return;
    _snack(error ?? 'Buku dihapus.', ok: error == null);
    if (error == null) await _loadBooks();
  }

  Future<void> _publishBook(PustakaBook book, {required bool published}) async {
    final api = context.read<ApiClient>();
    final label = published ? 'Terbitkan buku ini?' : 'Tarik buku ini dari terbitan?';
    if (!await _confirm(label, published
        ? '"${book.title}" akan tampil di katalog pustaka.'
        : '"${book.title}" akan menjadi draf dan tidak tampil di katalog.')) {
      return;
    }
    String? error;
    try {
      error = await api.publishPustakaBook(book.id, published: published);
    } catch (e) {
      error = friendlyError(e);
    }
    if (!mounted) return;
    _snack(error ?? (published ? 'Buku diterbitkan.' : 'Buku ditarik dari terbitan.'), ok: error == null);
    if (error == null) await _loadBooks();
  }

  Widget _buildCategories() {
    if (_loadingCategories) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_categoryError != null) {
      return Center(child: Padding(padding: const EdgeInsets.all(24), child: Column(mainAxisSize: MainAxisSize.min, children: [
        const Icon(Icons.wifi_off_rounded, size: 36, color: kMuted),
        const SizedBox(height: 8),
        Text(_categoryError!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted)),
        const SizedBox(height: 8),
        OutlinedButton(onPressed: _loadCategories, child: const Text('Coba lagi')),
      ])));
    }
    if (_categories.isEmpty) {
      return const EmptyState(icon: '🏷️', title: 'Belum ada kategori', description: 'Tambahkan kategori pertama untuk mengelompokkan buku.');
    }
    return RefreshIndicator(
      onRefresh: _loadCategories,
      color: kGreen,
      child: ListView.separated(
        padding: const EdgeInsets.fromLTRB(12, 8, 12, 30),
        itemCount: _categories.length,
        separatorBuilder: (_, __) => const SizedBox(height: 8),
        itemBuilder: (context, i) {
          final cat = _categories[i];
          return Card(
            child: ListTile(
              leading: CircleAvatar(backgroundColor: kGreen.withValues(alpha: 0.1), child: const Icon(Icons.category_rounded, color: kGreen, size: 19)),
              title: Text(cat.name, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13)),
              subtitle: Text('Urutan ${cat.sequence} · ${cat.active ? 'Aktif' : 'Nonaktif'} · ID ${cat.id}',
                  style: const TextStyle(fontSize: 10.5, color: kMuted)),
              onTap: () => _showCategoryForm(category: cat),
              trailing: PopupMenuButton<String>(
                onSelected: (value) {
                  if (value == 'edit') _showCategoryForm(category: cat);
                  if (value == 'delete') _deleteCategory(cat);
                },
                itemBuilder: (_) => const [
                  PopupMenuItem(value: 'edit', child: Text('Ubah')),
                  PopupMenuItem(value: 'delete', child: Text('Hapus')),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildBooks() {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 8, 12, 2),
          child: TextField(
            controller: _search,
            textInputAction: TextInputAction.search,
            onSubmitted: (_) => _loadBooks(),
            decoration: InputDecoration(
              hintText: 'Cari judul/penulis (termasuk draf)…',
              prefixIcon: const Icon(Icons.search_rounded, size: 18),
              suffixIcon: IconButton(
                icon: const Icon(Icons.arrow_circle_right_rounded),
                tooltip: 'Cari',
                onPressed: _loadBooks,
              ),
              isDense: true,
            ),
          ),
        ),
        SizedBox(
          height: 38,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 12),
            itemCount: _categories.length + 1,
            separatorBuilder: (_, __) => const SizedBox(width: 6),
            itemBuilder: (context, i) {
              final id = i == 0 ? null : _categories[i - 1].id;
              final label = i == 0 ? 'Semua' : _categories[i - 1].name;
              return FilterChip(
                label: Text(label, style: TextStyle(fontSize: 10.5, color: _categoryFilter == id ? Colors.white : kInk)),
                selected: _categoryFilter == id,
                backgroundColor: kCream,
                selectedColor: kGreen,
                onSelected: (_) {
                  setState(() => _categoryFilter = id);
                  _loadBooks();
                },
              );
            },
          ),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 4),
          child: Align(
            alignment: Alignment.centerLeft,
            child: Text('${_books.length} buku · termasuk yang belum diterbitkan',
                style: const TextStyle(fontSize: 10.5, color: kMuted)),
          ),
        ),
        Expanded(
          child: _loadingBooks
              ? const Center(child: CircularProgressIndicator(color: kGreen))
              : _bookError != null
                  ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Column(mainAxisSize: MainAxisSize.min, children: [
                      const Icon(Icons.wifi_off_rounded, size: 36, color: kMuted),
                      const SizedBox(height: 8),
                      Text(_bookError!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted)),
                      const SizedBox(height: 8),
                      OutlinedButton(onPressed: _loadBooks, child: const Text('Coba lagi')),
                    ])))
                  : _books.isEmpty
                      ? const EmptyState(icon: '📚', title: 'Belum ada buku', description: 'Tambahkan buku melalui tombol Tambah Buku.')
                      : RefreshIndicator(
                          onRefresh: _loadBooks,
                          color: kGreen,
                          child: ListView.separated(
                            padding: const EdgeInsets.fromLTRB(12, 4, 12, 30),
                            itemCount: _books.length,
                            separatorBuilder: (_, __) => const SizedBox(height: 8),
                            itemBuilder: (context, i) {
                              final book = _books[i];
                              return Card(
                                child: ListTile(
                                  leading: CircleAvatar(
                                    backgroundColor: kGreen.withValues(alpha: 0.1),
                                    child: const Icon(Icons.menu_book_rounded, color: kGreen, size: 19),
                                  ),
                                  title: Text(book.title, maxLines: 2, overflow: TextOverflow.ellipsis,
                                      style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5)),
                                  subtitle: Text(
                                    [
                                      book.author,
                                      book.category,
                                      book.published ? 'Terbit' : 'Draf',
                                      book.isPublic ? 'Publik' : 'Anggota',
                                      if (book.hasPdf) 'PDF',
                                      if (book.hasEpub) 'EPUB',
                                    ].where((s) => s.isNotEmpty).join(' · '),
                                    maxLines: 2,
                                    overflow: TextOverflow.ellipsis,
                                    style: const TextStyle(fontSize: 10.5, color: kMuted),
                                  ),
                                  onTap: () => _showBookForm(book: book),
                                  trailing: PopupMenuButton<String>(
                                    onSelected: (value) {
                                      if (value == 'edit') _showBookForm(book: book);
                                      if (value == 'publish') _publishBook(book, published: true);
                                      if (value == 'unpublish') _publishBook(book, published: false);
                                      if (value == 'delete') _deleteBook(book);
                                    },
                                    itemBuilder: (_) => const [
                                      PopupMenuItem(value: 'edit', child: Text('Ubah metadata')),
                                      PopupMenuItem(value: 'publish', child: Text('Terbitkan')),
                                      PopupMenuItem(value: 'unpublish', child: Text('Tarik dari terbitan')),
                                      PopupMenuItem(value: 'delete', child: Text('Hapus')),
                                    ],
                                  ),
                                ),
                              );
                            },
                          ),
                        ),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(14, 8, 10, 4),
          child: Row(
            children: [
              const Expanded(
                child: Text('KELOLA PUSTAKA', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w900, letterSpacing: 1.4, color: kMuted)),
              ),
              IconButton(
                icon: const Icon(Icons.refresh_rounded, size: 19),
                tooltip: 'Muat ulang',
                onPressed: _refresh,
              ),
              FilledButton.icon(
                onPressed: () => _showBookForm(),
                icon: const Icon(Icons.add_rounded, size: 17),
                label: const Text('Tambah Buku', style: TextStyle(fontSize: 11.5)),
              ),
            ],
          ),
        ),
        TabBar(
          controller: _tabs,
          labelColor: kGreen,
          unselectedLabelColor: kMuted,
          indicatorColor: kGold,
          labelStyle: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800),
          tabs: const [
            Tab(icon: Icon(Icons.category_rounded, size: 17), text: 'Kategori'),
            Tab(icon: Icon(Icons.menu_book_rounded, size: 17), text: 'Buku'),
          ],
        ),
        Expanded(child: TabBarView(controller: _tabs, children: [_buildCategories(), _buildBooks()])),
      ],
    );
  }
}

class _CategoryFormDialog extends StatefulWidget {
  const _CategoryFormDialog({required this.onSave, this.category});

  final PustakaCategory? category;
  final Future<({bool ok, String? error, int? id})> Function(
    String name,
    int sequence,
    bool? active,
  )
  onSave;

  @override
  State<_CategoryFormDialog> createState() => _CategoryFormDialogState();
}

class _CategoryFormDialogState extends State<_CategoryFormDialog> {
  late final TextEditingController _name = TextEditingController(text: widget.category?.name ?? '');
  late final TextEditingController _sequence = TextEditingController(
      text: widget.category != null && widget.category!.sequence > 0 ? '${widget.category!.sequence}' : '10');
  late bool _active = widget.category?.active ?? true;
  bool _activeTouched = true;
  bool _saving = false;
  String? _error;

  @override
  void dispose() {
    _name.dispose();
    _sequence.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final name = _name.text.trim();
    if (name.isEmpty) {
      setState(() => _error = 'Nama kategori wajib diisi.');
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    ({bool ok, String? error, int? id}) result = (
      ok: false,
      error: null,
      id: null,
    );
    try {
      result = await widget.onSave(name, int.tryParse(_sequence.text.trim()) ?? 10, _activeTouched ? _active : null);
    } catch (e) {
      result = (ok: false, error: friendlyError(e), id: null);
    }
    if (!mounted) return;
    setState(() => _saving = false);
    if (!result.ok) {
      setState(() => _error = result.error ?? 'Gagal menyimpan kategori.');
      return;
    }
    Navigator.of(context).pop((id: result.id, name: name));
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(widget.category == null ? 'Tambah Kategori' : 'Ubah Kategori'),
      content: SingleChildScrollView(
        child: SizedBox(
          width: 340,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              TextField(controller: _name, autofocus: true, decoration: const InputDecoration(labelText: 'Nama kategori', isDense: true)),
              const SizedBox(height: 10),
              TextField(controller: _sequence, keyboardType: TextInputType.number,
                  decoration: const InputDecoration(labelText: 'Urutan', helperText: 'Makin kecil makin awal', isDense: true)),
              const SizedBox(height: 4),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                dense: true,
                title: const Text('Aktif', style: TextStyle(fontSize: 12)),
                value: _active,
                onChanged: (v) => setState(() {
                  _active = v;
                  _activeTouched = true;
                }),
              ),
              if (_error != null) ...[
                const SizedBox(height: 8),
                Text(_error!, style: const TextStyle(fontSize: 11, color: Colors.redAccent)),
              ],
            ],
          ),
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.of(context).pop(false), child: const Text('Batal')),
        FilledButton(onPressed: _saving ? null : _save, child: const Text('Simpan')),
      ],
    );
  }
}

class _BookFormSheet extends StatefulWidget {
  const _BookFormSheet({required this.api, required this.categories, this.book});

  final ApiClient api;
  final PustakaBook? book;
  final List<PustakaCategory> categories;

  @override
  State<_BookFormSheet> createState() => _BookFormSheetState();
}

class _BookFormSheetState extends State<_BookFormSheet> {
  late final TextEditingController _title = TextEditingController(text: widget.book?.title ?? '');
  late final TextEditingController _author = TextEditingController(text: widget.book?.author ?? '');
  late final TextEditingController _publisher = TextEditingController(text: widget.book?.publisher ?? '');
  late final TextEditingController _year = TextEditingController(text: widget.book != null && widget.book!.year > 0 ? '${widget.book!.year}' : '');
  late final TextEditingController _isbn = TextEditingController(text: widget.book?.isbn ?? '');
  late String _language = widget.book?.language ?? 'id';
  late String _koloniCode = widget.book?.koloniCode ?? '';
  late final TextEditingController _description = TextEditingController(text: widget.book?.descriptionFull ?? '');
  late final TextEditingController _pages = TextEditingController(text: widget.book != null && widget.book!.pageCount > 0 ? '${widget.book!.pageCount}' : '');
  late final TextEditingController _pdfName = TextEditingController();
  late final TextEditingController _epubName = TextEditingController();
  late List<PustakaCategory> _categories = List.of(widget.categories);
  List<ColonyOption> _colonies = const [];
  int? _categoryId;
  String _access = 'member';
  late bool _published = widget.book?.published ?? false;
  bool _publishedTouched = true;
  String? _coverBase64;
  String? _pdfBase64;
  String? _epubBase64;
  String? _error;
  bool _saving = false;

  static const _languages = <String, String>{
    'id': 'Indonesia',
    'ar': 'Arab',
    'en': 'Inggris',
    'jv': 'Jawa',
    'su': 'Sunda',
  };

  @override
  void initState() {
    super.initState();
    _categoryId = widget.book?.categoryId;
    final access = widget.book?.access ?? '';
    _access = access == 'public' || access == 'member'
        ? access
        : (widget.book?.isPublic == true ? 'public' : 'member');
    _loadColonies();
  }

  @override
  void dispose() {
    for (final c in [_title, _author, _publisher, _year, _isbn, _description, _pages, _pdfName, _epubName]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _loadColonies() async {
    try {
      final page = await widget.api.fetchColonies(limit: 200);
      if (!mounted) return;
      setState(() => _colonies = page.colonies);
    } catch (_) {
      // Koloni terpilih tetap tersedia sebagai opsi tunggal.
    }
  }

  Future<String?> _createKoloni() async {
    final code = await Navigator.of(context).push<String>(
      MaterialPageRoute(
        builder: (_) => const CreateKoloniScreen(selectionMode: true),
      ),
    );
    if (code == null || !mounted) return code;
    setState(() {
      _koloniCode = code;
      _colonies = [
        ..._colonies.where((c) => c.koloniCode != code),
        ColonyOption(id: 0, name: code, koloniCode: code),
      ];
    });
    return code;
  }

  Future<int?> _createCategory() async {
    final created = await showDialog<({int? id, String name})?>(
      context: context,
      builder: (_) => _CategoryFormDialog(
        onSave: (name, sequence, active) => widget.api.createPustakaCategory(
          name: name,
          sequence: sequence,
          active: active ?? true,
        ),
      ),
    );
    final id = created?.id;
    if (id == null || !mounted) return id;
    setState(() {
      _categories = [
        ..._categories.where((c) => c.id != id),
        PustakaCategory(id: id, name: created!.name, sequence: 10, active: true),
      ];
      _categoryId = id;
    });
    return id;
  }

  Widget _field(String label, TextEditingController controller, {TextInputType? type, int maxLines = 1, String? hint}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: TextField(
        controller: controller,
        keyboardType: type,
        maxLines: maxLines,
        decoration: InputDecoration(labelText: label, hintText: hint, isDense: true),
      ),
    );
  }

  Future<void> _pick(String kind) async {
    if (!kIsWeb) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Unggah berkas hanya tersedia di versi web (browser).')),
        );
      }
      return;
    }
    final accept = kind == 'cover' ? '.png,.jpg,.jpeg,.webp' : kind == 'pdf' ? '.pdf' : '.epub';
    final picked = await _pickWebFile(accept);
    if (!mounted || picked == null) return;
    setState(() {
      if (kind == 'cover') {
        _coverBase64 = picked.base64;
      } else if (kind == 'pdf') {
        _pdfBase64 = picked.base64;
        _pdfName.text = picked.name;
      } else {
        _epubBase64 = picked.base64;
        _epubName.text = picked.name;
      }
    });
  }

  Widget _fileRow({required String label, required String? selected, required VoidCallback onPick}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Row(
        children: [
          Expanded(
            child: Text(
              selected == null ? '$label: belum dipilih' : '$label: $selected',
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(fontSize: 11, color: selected == null ? kMuted : kInk, fontWeight: FontWeight.w600),
            ),
          ),
          OutlinedButton.icon(
            onPressed: onPick,
            icon: const Icon(Icons.attach_file_rounded, size: 15),
            label: const Text('Pilih', style: TextStyle(fontSize: 11)),
          ),
        ],
      ),
    );
  }

  Future<void> _save() async {
    final title = _title.text.trim();
    if (title.isEmpty) {
      setState(() => _error = 'Judul wajib diisi.');
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    final author = _author.text.trim();
    final publisher = _publisher.text.trim();
    final isbn = _isbn.text.trim();
    final language = _language.trim().isEmpty ? 'id' : _language.trim();
    final koloni = _koloniCode.trim();
    final description = _description.text.trim();
    final year = int.tryParse(_year.text.trim());
    final pages = int.tryParse(_pages.text.trim()) ?? 0;
    final pdfFileName = _pdfName.text.trim();
    final epubFileName = _epubName.text.trim();
    String? error;
    try {
      if (widget.book == null) {
        error = await widget.api.createPustakaBook(
          title: title,
          author: author.isEmpty ? null : author,
          publisher: publisher.isEmpty ? null : publisher,
          year: year,
          isbn: isbn.isEmpty ? null : isbn,
          language: language.isEmpty ? 'id' : language,
          categoryId: _categoryId,
          koloniCode: koloni.isEmpty ? null : koloni,
          access: _access,
          description: description.isEmpty ? null : description,
          pageCount: pages,
          coverBase64: _coverBase64,
          pdfBase64: _pdfBase64,
          pdfFileName: _pdfBase64 == null ? null : (pdfFileName.isEmpty ? null : pdfFileName),
          epubBase64: _epubBase64,
          epubFileName: _epubBase64 == null ? null : (epubFileName.isEmpty ? null : epubFileName),
          published: _published,
        );
      } else {
        error = await widget.api.updatePustakaBook(
          widget.book!.id,
          title: title,
          author: author.isEmpty ? null : author,
          publisher: publisher.isEmpty ? null : publisher,
          year: year,
          isbn: isbn.isEmpty ? null : isbn,
          language: language.isEmpty ? null : language,
          categoryId: _categoryId,
          koloniCode: koloni.isEmpty ? null : koloni,
          access: _access,
          description: description.isEmpty ? null : description,
          pageCount: pages,
          coverBase64: _coverBase64,
          pdfBase64: _pdfBase64,
          pdfFileName: _pdfBase64 == null ? null : (pdfFileName.isEmpty ? null : pdfFileName),
          epubBase64: _epubBase64,
          epubFileName: _epubBase64 == null ? null : (epubFileName.isEmpty ? null : epubFileName),
          published: _publishedTouched ? _published : null,
        );
      }
    } catch (e) {
      error = friendlyError(e);
    }
    if (!mounted) return;
    setState(() => _saving = false);
    if (error != null) {
      setState(() => _error = error);
      return;
    }
    Navigator.of(context).pop(true);
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.fromLTRB(18, 14, 18, MediaQuery.of(context).viewInsets.bottom + 18),
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                const Icon(Icons.menu_book_rounded, size: 20, color: kGreen),
                const SizedBox(width: 8),
                Expanded(child: Text(widget.book == null ? 'Tambah Buku' : 'Ubah Buku',
                    style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: kInk))),
                IconButton(onPressed: () => Navigator.of(context).pop(false), icon: const Icon(Icons.close_rounded)),
              ],
            ),
            const SizedBox(height: 8),
            _field('Judul *', _title),
            _field('Penulis', _author),
            _field('Penerbit', _publisher),
            Row(
              children: [
                Expanded(child: _field('Tahun', _year, type: TextInputType.number)),
                const SizedBox(width: 10),
                Expanded(child: _field('Jumlah halaman', _pages, type: TextInputType.number)),
              ],
            ),
            _field('ISBN', _isbn),
            SelectionField<String>(
              label: 'Bahasa',
              value: _language,
              emptyLabel: null,
              options: [
                for (final entry in _languages.entries)
                  SelectionOption<String>(
                    value: entry.key,
                    label: entry.value,
                    subtitle: entry.key,
                  ),
              ],
              currentLabel: _languages[_language] ?? _language,
              onChanged: (value) => setState(() => _language = value ?? 'id'),
            ),
            SelectionField<String>(
              label: 'Koloni (kosong = global)',
              value: _koloniCode.isEmpty ? null : _koloniCode,
              options: [
                for (final colony in _colonies)
                  SelectionOption<String>(
                    value: colony.koloniCode,
                    label: colony.name.isEmpty
                        ? colony.koloniCode
                        : '${colony.name} · ${colony.koloniCode}',
                  ),
              ],
              currentLabel: _koloniCode,
              createLabel: '+ Buat koloni baru',
              onChanged: (value) => setState(() => _koloniCode = value ?? ''),
              onCreate: _createKoloni,
            ),
            SelectionField<int>(
              label: 'Kategori',
              value: _categoryId,
              options: [
                for (final category in _categories)
                  SelectionOption<int>(
                    value: category.id,
                    label: category.name,
                  ),
              ],
              currentLabel: _categoryId == null
                  ? null
                  : 'Kategori #$_categoryId',
              createLabel: '+ Buat kategori baru',
              onChanged: (value) => setState(() => _categoryId = value),
              onCreate: _createCategory,
            ),
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: DropdownButtonFormField<String>(
                initialValue: _access,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Akses', isDense: true),
                items: const [
                  DropdownMenuItem(value: 'member', child: Text('Anggota koloni')),
                  DropdownMenuItem(value: 'public', child: Text('Publik')),
                ],
                onChanged: (v) => setState(() => _access = v ?? 'member'),
              ),
            ),
            _field('Deskripsi', _description, maxLines: 3, hint: 'Ringkasan singkat buku'),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              dense: true,
              title: Text(widget.book == null ? 'Terbitkan langsung' : 'Ubah status terbit',
                  style: const TextStyle(fontSize: 12)),
              value: _published,
              onChanged: (v) => setState(() {
                _published = v;
                _publishedTouched = true;
              }),
            ),
            const Divider(height: 18),
            const Text('BERKAS (opsional, web only)',
                style: TextStyle(fontSize: 10, fontWeight: FontWeight.w900, color: kMuted, letterSpacing: 1.1)),
            const SizedBox(height: 6),
            _fileRow(label: 'Cover', selected: _coverBase64 == null ? null : 'dipilih', onPick: () => _pick('cover')),
            _fileRow(label: 'PDF', selected: _pdfBase64 == null ? null : _pdfName.text, onPick: () => _pick('pdf')),
            _fileRow(label: 'EPUB', selected: _epubBase64 == null ? null : _epubName.text, onPick: () => _pick('epub')),
            if (!kIsWeb)
              const Padding(
                padding: EdgeInsets.only(bottom: 8),
                child: Text('Pemilihan berkas hanya tersedia di aplikasi web.', style: TextStyle(fontSize: 10.5, color: kMuted)),
              ),
            if (_error != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Text(_error!, style: const TextStyle(fontSize: 11, color: Colors.redAccent)),
              ),
            const SizedBox(height: 4),
            FilledButton.icon(
              onPressed: _saving ? null : _save,
              icon: _saving
                  ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.save_rounded, size: 17),
              label: const Text('Simpan buku'),
            ),
          ],
        ),
      ),
    );
  }
}

class PustakaMyLibraryScreen extends StatefulWidget {
  const PustakaMyLibraryScreen({super.key});
  @override
  State<PustakaMyLibraryScreen> createState() => _PustakaMyLibraryScreenState();
}

class _PustakaMyLibraryScreenState extends State<PustakaMyLibraryScreen> {
  final _banner = BannerCollapseController();
  bool _loading = true;
  String? _error;
  List<PustakaBook> _books = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() { _loading = true; _error = null; });
    try {
      final books = await context.read<ApiClient>().fetchPustakaMyLibrary();
      if (!mounted) return;
      setState(() { _books = books; _loading = false; });
    } catch (e) {
      if (!mounted) return;
      setState(() { _error = friendlyError(e); _loading = false; });
    }
  }

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: kCream,
      child: Column(children: [
        AppHeroBanner(controller: _banner, pageTitle: 'Pustaka Saya', onBack: () => Navigator.of(context).maybePop()),
        Expanded(
          child: Scaffold(
            backgroundColor: kCream,
            body: _loading
                ? const Center(child: CircularProgressIndicator(color: kGreen))
                : _error != null
                    ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Text(_error!, style: const TextStyle(color: kMuted))))
                    : _books.isEmpty
                        ? const Center(child: Padding(padding: EdgeInsets.all(24), child: Text('Belum ada buku di Pustaka Saya. Checkout Rp0 atau dapatkan buku untuk mulai membaca.', textAlign: TextAlign.center, style: TextStyle(color: kMuted))))
                        : RefreshIndicator(
                            onRefresh: _load,
                            color: kGreen,
                            child: ListView.separated(
                              padding: const EdgeInsets.all(16),
                              itemCount: _books.length,
                              separatorBuilder: (_, __) => const SizedBox(height: 8),
                              itemBuilder: (context, i) {
                                final b = _books[i];
                                return ListTile(
                                  tileColor: Colors.white,
                                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12), side: const BorderSide(color: Color(0xFFE8DCC0))),
                                  title: Text(b.title, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
                                  subtitle: Text([b.author, b.hasEntitlement ? 'Entitlement aktif' : ''].where((s) => s.isNotEmpty).join(' · '), style: const TextStyle(fontSize: 11, color: kMuted)),
                                  trailing: const Icon(Icons.chevron_right_rounded),
                                  onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => PustakaBookScreen(bookId: b.id))).then((_) => _load()),
                                );
                              },
                            ),
                          ),
          ),
        ),
      ]),
    );
  }
}
