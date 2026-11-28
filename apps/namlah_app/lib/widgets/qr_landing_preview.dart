import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:webview_flutter/webview_flutter.dart';

import '../theme.dart';

/// Buka pratinjau landing `/q/<kode>` di WebView (dipakai form & sheet scan).
Future<void> showQrLandingPreview(
  BuildContext context, {
  required String url,
  String? title,
}) {
  return Navigator.of(context).push<void>(
    MaterialPageRoute<void>(
      builder: (_) => QrLandingPreview(url: url, title: title),
    ),
  );
}

class QrLandingPreview extends StatefulWidget {
  const QrLandingPreview({super.key, required this.url, this.title});

  final String url;
  final String? title;

  @override
  State<QrLandingPreview> createState() => _QrLandingPreviewState();
}

class _QrLandingPreviewState extends State<QrLandingPreview> {
  late final WebViewController _controller;
  bool _loading = true;
  String? _error;
  late final Uri? _uri;

  @override
  void initState() {
    super.initState();
    final parsed = Uri.tryParse(widget.url.trim());
    _uri = parsed != null && (parsed.scheme == 'http' || parsed.scheme == 'https') ? parsed : null;
    if (_uri == null) {
      _loading = false;
      _error = 'URL landing belum tersedia. Simpan QR terlebih dahulu, lalu buka pratinjau.';
    }
    _controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setBackgroundColor(Colors.white)
      ..setNavigationDelegate(
        NavigationDelegate(
          onPageFinished: (_) {
            if (mounted) setState(() => _loading = false);
          },
          onWebResourceError: (error) {
            if (mounted) {
              setState(() {
                _loading = false;
                _error = error.description.isNotEmpty ? error.description : 'Halaman gagal dimuat.';
              });
            }
          },
          onNavigationRequest: (request) {
            final uri = Uri.tryParse(request.url);
            if (uri != null && (uri.scheme == 'http' || uri.scheme == 'https')) {
              return NavigationDecision.navigate;
            }
            return NavigationDecision.prevent;
          },
        ),
      );
    final uri = _uri;
    if (uri != null) _controller.loadRequest(uri);
  }

  Future<void> _openExternal() async {
    final uri = _uri;
    if (uri == null) return;
    try {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    } catch (_) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Browser tidak dapat dibuka.')));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(
        backgroundColor: kDeep,
        foregroundColor: kCream,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(widget.title ?? 'Pratinjau Landing', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15)),
            Text(widget.url, maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(fontSize: 10, color: kCream.withValues(alpha: 0.6))),
          ],
        ),
        actions: [
          IconButton(tooltip: 'Muat ulang', icon: const Icon(Icons.refresh_rounded), onPressed: _uri == null ? null : () => _controller.reload()),
          IconButton(tooltip: 'Buka di browser', icon: const Icon(Icons.open_in_new_rounded), onPressed: _openExternal),
        ],
      ),
      body: Stack(
        children: [
          if (_error == null && !kIsWeb)
            WebViewWidget(controller: _controller)
          else
            Center(
              child: Padding(
                padding: const EdgeInsets.all(28),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(kIsWeb && _error == null ? Icons.web_rounded : Icons.cloud_off_rounded, size: 46, color: kMuted),
                    const SizedBox(height: 10),
                    Text(
                      kIsWeb && _error == null ? 'WebView tidak tersedia di browser. Buka landing lewat tombol di bawah.' : (_error ?? 'Halaman tidak tersedia.'),
                      textAlign: TextAlign.center,
                      style: const TextStyle(color: kMuted, fontWeight: FontWeight.w700),
                    ),
                    if (_uri != null) ...[
                      const SizedBox(height: 14),
                      FilledButton.icon(onPressed: _openExternal, icon: const Icon(Icons.open_in_new_rounded), label: const Text('Buka di browser')),
                    ],
                  ],
                ),
              ),
            ),
          if (_loading && _error == null && !kIsWeb)
            const Positioned(top: 0, left: 0, right: 0, child: LinearProgressIndicator(color: kGold, minHeight: 3)),
        ],
      ),
    );
  }
}
