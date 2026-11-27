import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

import '../theme.dart';
import 'discuss_cookie.dart';

/// Embed Discuss (OWL) di dalam aplikasi lewat WebView.
/// Cookie sesi Portal Odoo disuntikkan ke cookie store WebView agar Discuss terbuka
/// dengan sesi yang sama — termasuk voice/video call (izin mic/kamera diberikan).
class DiscussFrame extends StatefulWidget {
  const DiscussFrame({super.key, required this.url, this.cookies = const []});

  final String url;
  final List<DiscussCookie> cookies;

  @override
  State<DiscussFrame> createState() => _DiscussFrameState();
}

class _DiscussFrameState extends State<DiscussFrame> {
  late final WebViewController _controller;
  int _progress = 0;
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setNavigationDelegate(NavigationDelegate(
        onProgress: (value) => setState(() {
          _progress = value;
          _loading = value < 100;
        }),
        onWebResourceError: (error) {
          // Hanya error pada frame utama yang dianggap fatal — subresource gagal diabaikan.
          if (error.isForMainFrame != false) {
            if (!mounted) return;
            setState(() => _error = error.description);
          }
        },
        onPageFinished: (_) => setState(() {
          _loading = false;
          _progress = 100;
          _error = null;
        }),
      ));
    _boot();
  }

  Future<void> _boot() async {
    if (widget.cookies.isNotEmpty) {
      final host = Uri.parse(widget.url).host;
      final manager = WebViewCookieManager();
      for (final cookie in widget.cookies) {
        try {
          await manager.setCookie(WebViewCookie(name: cookie.name, value: cookie.value, domain: host));
        } catch (_) {
          /* cookie gagal disuntik — Discuss tetap bisa dibuka (login manual bila perlu) */
        }
      }
    }
    await _controller.loadRequest(Uri.parse(widget.url));
  }

  @override
  Widget build(BuildContext context) {
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.forum_outlined, size: 48, color: kMuted),
              const SizedBox(height: 12),
              Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted)),
              const SizedBox(height: 16),
              FilledButton.icon(
                onPressed: () {
                  setState(() {
                    _error = null;
                    _loading = true;
                    _progress = 0;
                  });
                  _boot();
                },
                icon: const Icon(Icons.refresh_rounded),
                label: const Text('Coba lagi'),
              ),
            ],
          ),
        ),
      );
    }
    return Stack(
      children: [
        WebViewWidget(controller: _controller),
        if (_loading)
          LinearProgressIndicator(
            value: _progress > 0 ? _progress / 100.0 : null,
            minHeight: 2,
            backgroundColor: const Color(0x00000000),
            color: kGold,
          ),
      ],
    );
  }
}
