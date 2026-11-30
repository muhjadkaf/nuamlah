import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

class ScentConsoleFrame extends StatefulWidget {
  const ScentConsoleFrame({super.key, required this.url});

  final String url;

  @override
  State<ScentConsoleFrame> createState() => _ScentConsoleFrameState();
}

class _ScentConsoleFrameState extends State<ScentConsoleFrame> {
  late final WebViewController _controller;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setNavigationDelegate(NavigationDelegate(
        onPageFinished: (_) { if (mounted) setState(() => _loading = false); },
      ))
      ..loadRequest(Uri.parse(widget.url));
  }

  @override
  Widget build(BuildContext context) {
    return Stack(children: [
      WebViewWidget(controller: _controller),
      if (_loading) const LinearProgressIndicator(minHeight: 2),
    ]);
  }
}
