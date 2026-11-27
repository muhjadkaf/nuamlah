import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

class PustakaReaderFrame extends StatefulWidget {
  const PustakaReaderFrame({
    super.key,
    required this.epubBytes,
    this.initialCfi,
    this.initialPercent = 0,
    this.onReady,
    this.onError,
    this.onLocation,
  });

  final Uint8List epubBytes;
  final String? initialCfi;
  final double initialPercent;
  final VoidCallback? onReady;
  final ValueChanged<String>? onError;
  final void Function(double percent, String cfi, String label, int page)? onLocation;

  @override
  State<PustakaReaderFrame> createState() => _PustakaReaderFrameState();
}

class _PustakaReaderFrameState extends State<PustakaReaderFrame> {
  late final WebViewController _controller;
  bool _sent = false;

  @override
  void initState() {
    super.initState();
    _controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setBackgroundColor(const Color(0xFFF7F3EC))
      ..addJavaScriptChannel('PustakaReader', onMessageReceived: _onMessage)
      ..setNavigationDelegate(NavigationDelegate(
        onPageFinished: (_) => _trySend(),
        onWebResourceError: (error) {
          if (error.isForMainFrame != false) {
            widget.onError?.call(error.description);
          }
        },
      ))
      ..loadFlutterAsset('assets/pustaka/reader.html');
  }

  void _onMessage(JavaScriptMessage message) {
    Map<String, dynamic>? msg;
    try {
      final decoded = jsonDecode(message.message);
      if (decoded is Map) msg = Map<String, dynamic>.from(decoded);
    } catch (_) {}
    if (msg == null) return;
    final type = '${msg['type'] ?? ''}';
    if (type == 'ready') {
      _trySend();
    } else if (type == 'loaded') {
      widget.onReady?.call();
    } else if (type == 'error') {
      widget.onError?.call('${msg['message'] ?? 'Gagal memuat EPUB.'}');
    } else if (type == 'relocated') {
      final percent = (msg['percent'] as num?)?.toDouble() ?? 0;
      final cfi = '${msg['cfi'] ?? ''}';
      final label = '${msg['label'] ?? ''}';
      final page = (msg['page'] as num?)?.toInt() ?? 0;
      widget.onLocation?.call(percent, cfi, label, page);
    }
  }

  Future<void> _trySend() async {
    if (_sent) return;
    _sent = true;
    try {
      final b64 = base64Encode(widget.epubBytes);
      final payload = jsonEncode({
        'type': 'loadBase64',
        'data': b64,
        'initialPercent': widget.initialPercent,
        if (widget.initialCfi != null && widget.initialCfi!.isNotEmpty) 'cfi': widget.initialCfi,
      });
      // Pass as JS string literal - base64/JSON is safe.
      await _controller.runJavaScript(
        'window.PustakaReaderHost && window.PustakaReaderHost.post($payload);',
      );
    } catch (e) {
      _sent = false;
      widget.onError?.call('Gagal mengirim data buku ke reader.');
    }
  }

  @override
  Widget build(BuildContext context) => WebViewWidget(controller: _controller);
}
