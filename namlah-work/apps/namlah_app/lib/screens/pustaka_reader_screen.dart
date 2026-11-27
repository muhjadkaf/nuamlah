import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../theme.dart';
import '../widgets/hero_banner.dart';
import '../widgets/pustaka_reader_frame.dart';

/// Layar baca in-app untuk Pustaka.
///
/// Memuat reader web Odoo (`/pustaka/baca/<id>`) di dalam aplikasi:
/// - Web: iframe HtmlElementView.
/// - Android/iOS/desktop: webview_flutter.
/// Fallback buka eksternal tetap tersedia dari layar ini.
class PustakaReaderScreen extends StatefulWidget {
  const PustakaReaderScreen({
    super.key,
    required this.bookId,
    required this.title,
    required this.baseUrl,
  });

  final int bookId;
  final String title;
  final String baseUrl;

  @override
  State<PustakaReaderScreen> createState() => _PustakaReaderScreenState();
}

class _PustakaReaderScreenState extends State<PustakaReaderScreen> {
  final _banner = BannerCollapseController();
  int _frameKey = 0;
  bool _loading = true;
  String? _error;

  String get _readerUrl {
    final base = widget.baseUrl.replaceAll(RegExp(r'/+$'), '');
    return '$base/pustaka/baca/${widget.bookId}';
  }

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }

  void _reload() {
    setState(() {
      _frameKey++;
      _loading = true;
      _error = null;
    });
  }

  Future<void> _openExternal() async {
    final uri = Uri.parse(_readerUrl);
    try {
      final ok = await launchUrl(uri, mode: LaunchMode.externalApplication);
      if (!ok && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Tidak bisa membuka reader eksternal.')),
        );
      }
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Tidak bisa membuka reader eksternal.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: widget.title.isNotEmpty ? widget.title : 'Baca Buku',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(
                icon: Icons.refresh_rounded,
                onTap: _reload,
                tooltip: 'Muat ulang',
              ),
              HeroIconButton(
                icon: Icons.open_in_new_rounded,
                onTap: _openExternal,
                tooltip: 'Buka di browser',
              ),
            ],
          ),
          Expanded(
            child: Scaffold(
              backgroundColor: kCream,
              body: Stack(
                children: [
                  Positioned.fill(
                    child: PustakaReaderFrame(
                      key: ValueKey(_frameKey),
                      url: _readerUrl,
                      onLoadFinished: () {
                        if (!mounted) return;
                        setState(() {
                          _loading = false;
                          _error = null;
                        });
                      },
                      onLoadError: (message) {
                        if (!mounted) return;
                        setState(() {
                          _loading = false;
                          _error = message;
                        });
                      },
                    ),
                  ),
                  if (_loading && _error == null)
                    const Positioned(
                      left: 0,
                      right: 0,
                      top: 0,
                      child: LinearProgressIndicator(
                        minHeight: 2,
                        backgroundColor: Color(0x00000000),
                        color: kGold,
                      ),
                    ),
                  if (_loading && _error == null)
                    const IgnorePointer(
                      child: Center(
                        child: CircularProgressIndicator(color: kGreen),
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
                                        onPressed: _reload,
                                        icon: const Icon(Icons.refresh_rounded, size: 18),
                                        label: const Text('Coba lagi'),
                                      ),
                                      OutlinedButton.icon(
                                        onPressed: _openExternal,
                                        icon: const Icon(Icons.open_in_new_rounded, size: 18),
                                        label: const Text('Buka di browser'),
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
    );
  }
}
