import 'dart:async';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api_client.dart';
import '../models.dart';
import '../services/pustaka_epub_cache.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';
import '../widgets/pustaka_reader_frame.dart';

/// Reader EPUB native in-app, offline-capable.
/// - Web: iframe asset lokal + postMessage.
/// - Android/iOS/desktop: WebView asset lokal + JS channel.
/// EPUB diunduh lewat Dio (cookie sesi ikut), lalu di-cache lokal.
class PustakaReaderScreen extends StatefulWidget {
  const PustakaReaderScreen({super.key, required this.book});

  final PustakaBook book;

  @override
  State<PustakaReaderScreen> createState() => _PustakaReaderScreenState();
}

class _PustakaReaderScreenState extends State<PustakaReaderScreen> {
  final _banner = BannerCollapseController();
  final _cache = const PustakaEpubCache();
  late final ApiClient _api = context.read<ApiClient>();
  int _frameKey = 0;
  bool _loading = true;
  bool _downloading = false;
  String? _error;
  Uint8List? _bytes;
  bool _fromCache = false;

  double _lastPercent = 0;
  double _savedPercent = -1;
  int _lastPage = 0;
  Timer? _saveDebounce;
  bool _saving = false;

  PustakaBook get book => widget.book;

  @override
  void initState() {
    super.initState();
    _lastPercent = book.percent.clamp(0.0, 100.0);
    _savedPercent = _lastPercent;
    _lastPage = book.page;
    _load();
  }

  @override
  void dispose() {
    _saveDebounce?.cancel();
    _saveProgress(force: true);
    _banner.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _downloading = false;
      _error = null;
      _bytes = null;
      _fromCache = false;
    });
    if (!book.hasEpub) {
      setState(() {
        _loading = false;
        _error = 'Buku ini belum memiliki file EPUB untuk dibaca di aplikasi.';
      });
      return;
    }
    if (!book.canRead && !book.canDownload) {
      setState(() {
        _loading = false;
        _error = 'Anda belum memiliki akses baca untuk buku ini. Silakan checkout/dapatkan entitlement terlebih dahulu.';
      });
      return;
    }

    try {
      final cached = await _cache.read(book.id);
      if (!mounted) return;
      if (cached != null && cached.isNotEmpty) {
        setState(() {
          _bytes = cached;
          _fromCache = true;
          _loading = true; // wait for frame onReady
          _downloading = false;
        });
        _readyFallback();
        return;
      }
    } catch (_) {}

    await _download();
  }

  Future<void> _download() async {
    setState(() {
      _loading = true;
      _downloading = true;
      _error = null;
    });
    try {
      final canDownload = book.canDownload;
      final canRead = book.canRead || book.isPublic;
      if (!canDownload && !canRead) {
        setState(() {
          _loading = false;
          _downloading = false;
          _error = 'Akses unduh/baca tidak tersedia. Pastikan entitlement buku aktif.';
        });
        return;
      }
      // Requirement: download via API/download URL with session cookies.
      // Use download endpoint when entitled; fall back to file endpoint for readable books.
      final url = canDownload
          ? _api.pustakaDownloadUrl(book.id, format: 'epub')
          : _api.pustakaFileUrl(book.id, format: 'epub');
      final res = await _api.dio.get<List<int>>(
        url,
        options: Options(
          responseType: ResponseType.bytes,
          headers: const {'Accept': 'application/epub+zip,application/octet-stream,*/*'},
        ),
      );
      final data = res.data;
      final bytes = data is Uint8List ? data : Uint8List.fromList(data ?? const []);
      if (bytes.isEmpty) throw Exception('File EPUB kosong.');
      try {
        await _cache.write(book.id, bytes);
      } catch (_) {}
      if (!mounted) return;
      setState(() {
        _bytes = bytes;
        _fromCache = false;
        _loading = true; // wait for frame onReady
        _downloading = false;
      });
      _readyFallback();
    } on DioException catch (e) {
      if (!mounted) return;
      final status = e.response?.statusCode;
      String msg;
      if (status == 401) {
        msg = 'Sesi berakhir. Silakan login ulang.';
      } else if (status == 403) {
        msg = 'Akses EPUB ditolak. Buku ini memerlukan entitlement/checkout yang valid.';
      } else if (status == 404) {
        msg = 'File EPUB tidak ditemukan di server.';
      } else {
        msg = e.message ?? 'Gagal mengunduh EPUB.';
      }
      setState(() {
        _loading = false;
        _downloading = false;
        _error = msg;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _downloading = false;
        _error = 'Gagal memuat EPUB: $e';
      });
    }
  }

  void _onLocation(double percent, String cfi, String label, int page) {
    _lastPercent = percent.clamp(0.0, 100.0);
    if (page > 0) _lastPage = page;
    _saveDebounce?.cancel();
    _saveDebounce = Timer(const Duration(seconds: 3), () => _saveProgress());
    if ((_lastPercent - _savedPercent).abs() >= 5) {
      _saveProgress();
    }
  }

  Future<void> _saveProgress({bool force = false}) async {
    if (_saving) return;
    final percent = _lastPercent.clamp(0.0, 100.0);
    if (!force && (percent - _savedPercent).abs() < 1) return;
    if (force && (percent - _savedPercent).abs() < 0.5 && _savedPercent >= 0) return;
    _saving = true;
    try {
      await _api.savePustakaProgress(
        book.id,
        percent: percent,
        page: _lastPage,
      );
      _savedPercent = percent;
    } catch (_) {
      // Best-effort sync; will retry on next movement/close.
    } finally {
      _saving = false;
    }
  }

  void _readyFallback() {
    Future<void>.delayed(const Duration(seconds: 10), () {
      if (mounted && _loading && _error == null && _bytes != null) {
        setState(() => _loading = false);
      }
    });
  }

  void _reload() {
    _saveProgress(force: true);
    setState(() {
      _frameKey++;
      _error = null;
    });
    if (_bytes == null) {
      _load();
    } else {
      setState(() {}); // rebuild frame with same bytes
    }
  }

  Future<void> _openExternal() async {
    final url = book.canDownload
        ? _api.pustakaDownloadUrl(book.id, format: 'epub')
        : _api.pustakaFileUrl(book.id, format: 'epub');
    final uri = Uri.parse(url);
    try {
      final ok = await launchUrl(uri, mode: LaunchMode.externalApplication);
      if (!ok && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Tidak bisa membuka file eksternal.')),
        );
      }
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Tidak bisa membuka file eksternal.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: true,
      onPopInvokedWithResult: (didPop, _) {
        if (didPop) _saveProgress(force: true);
      },
      child: ColoredBox(
        color: kCream,
        child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: book.title.isNotEmpty ? book.title : 'Baca Buku',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              if (_fromCache)
                const Padding(
                  padding: EdgeInsets.only(right: 6),
                  child: Icon(Icons.offline_pin_rounded, color: Color(0xFF1B7F5A), size: 20),
                ),
              HeroIconButton(icon: Icons.refresh_rounded, onTap: _reload, tooltip: 'Muat ulang'),
              HeroIconButton(icon: Icons.open_in_new_rounded, onTap: _openExternal, tooltip: 'Buka eksternal'),
            ],
          ),
          Expanded(
            child: Scaffold(
              backgroundColor: kCream,
              body: Stack(
                children: [
                  if (_bytes != null)
                    Positioned.fill(
                      child: PustakaReaderFrame(
                        key: ValueKey(_frameKey),
                        epubBytes: _bytes!,
                        initialPercent: _lastPercent,
                        onReady: () {
                          if (!mounted) return;
                          setState(() => _loading = false);
                        },
                        onLocation: _onLocation,
                        onError: (msg) {
                          if (!mounted) return;
                          setState(() {
                            _loading = false;
                            _error = msg;
                          });
                        },
                      ),
                    ),
                  if (_loading && _error == null)
                    Positioned.fill(
                      child: ColoredBox(
                        color: kCream,
                        child: Center(
                          child: Padding(
                            padding: const EdgeInsets.all(24),
                            child: Column(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                const CircularProgressIndicator(color: kGreen),
                                const SizedBox(height: 16),
                                Text(
                                  _downloading ? 'Mengunduh EPUB…' : 'Membuka buku…',
                                  style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w700, color: kInk),
                                ),
                                const SizedBox(height: 6),
                                Text(
                                  _downloading
                                      ? 'File akan disimpan untuk dibaca offline.'
                                      : 'Menyiapkan pembaca EPUB.',
                                  textAlign: TextAlign.center,
                                  style: const TextStyle(fontSize: 12.5, color: kMuted),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                    ),
                  if (_error != null)
                    Positioned.fill(
                      child: ColoredBox(
                        color: kCream,
                        child: Center(
                          child: Padding(
                            padding: const EdgeInsets.all(24),
                            child: ConstrainedBox(
                              constraints: const BoxConstraints(maxWidth: 420),
                              child: Column(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  const Icon(Icons.menu_book_rounded, size: 44, color: kMuted),
                                  const SizedBox(height: 12),
                                  const Text(
                                    'Reader tidak bisa dimuat',
                                    textAlign: TextAlign.center,
                                    style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: kInk),
                                  ),
                                  const SizedBox(height: 8),
                                  Text(
                                    _error!,
                                    textAlign: TextAlign.center,
                                    style: const TextStyle(fontSize: 12.5, color: kMuted, height: 1.45),
                                  ),
                                  const SizedBox(height: 18),
                                  Wrap(
                                    spacing: 10,
                                    runSpacing: 10,
                                    alignment: WrapAlignment.center,
                                    children: [
                                      FilledButton.icon(
                                        onPressed: _load,
                                        icon: const Icon(Icons.refresh_rounded, size: 18),
                                        label: const Text('Coba lagi'),
                                      ),
                                      OutlinedButton.icon(
                                        onPressed: _openExternal,
                                        icon: const Icon(Icons.open_in_new_rounded, size: 18),
                                        label: const Text('Buka eksternal'),
                                      ),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                      ),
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
