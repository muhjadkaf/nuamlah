import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

/// Embed reader Pustaka lewat WebView (Android/iOS/desktop).
class PustakaReaderFrame extends StatefulWidget {
  const PustakaReaderFrame({
    super.key,
    required this.url,
    this.onLoadFinished,
    this.onLoadError,
  });

  final String url;
  final VoidCallback? onLoadFinished;
  final ValueChanged<String>? onLoadError;

  @override
  State<PustakaReaderFrame> createState() => _PustakaReaderFrameState();
}

class _PustakaReaderFrameState extends State<PustakaReaderFrame> {
  late final WebViewController _controller;

  @override
  void initState() {
    super.initState();
    _controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setBackgroundColor(const Color(0x00000000))
      ..setNavigationDelegate(NavigationDelegate(
        onPageFinished: (_) => widget.onLoadFinished?.call(),
        onWebResourceError: (error) {
          if (error.isForMainFrame != false) {
            widget.onLoadError?.call(error.description);
          }
        },
      ))
      ..loadRequest(Uri.parse(widget.url));
  }

  @override
  Widget build(BuildContext context) => WebViewWidget(controller: _controller);
}
