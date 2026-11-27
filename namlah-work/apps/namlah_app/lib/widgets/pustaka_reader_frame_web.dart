// ignore: deprecated_member_use, avoid_web_libraries_in_flutter
import 'dart:async';
import 'dart:convert';
import 'dart:html' as html;
import 'dart:typed_data';
import 'dart:ui_web' as ui_web;

import 'package:flutter/material.dart';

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
  static int _seq = 0;
  late final String _viewType = 'namlah-pustaka-reader-${_seq++}';
  html.IFrameElement? _iframe;
  StreamSubscription<html.MessageEvent>? _sub;
  bool _sent = false;

  @override
  void initState() {
    super.initState();
    final src = ui_web.assetManager.getAssetUrl('assets/pustaka/reader.html');
    final iframe = html.IFrameElement()
      ..src = src
      ..style.border = '0'
      ..style.width = '100%'
      ..style.height = '100%'
      ..allow = 'fullscreen; clipboard-write';
    _iframe = iframe;
    ui_web.platformViewRegistry.registerViewFactory(_viewType, (int viewId) => iframe);

    _sub = html.window.onMessage.listen((event) {
      final data = event.data;
      Map<String, dynamic>? msg;
      if (data is String) {
        try {
          final decoded = jsonDecode(data);
          if (decoded is Map) msg = Map<String, dynamic>.from(decoded);
        } catch (_) {}
      } else if (data is Map) {
        msg = Map<String, dynamic>.from(data);
      }
      if (msg == null) return;
      _handle(msg);
    });
  }

  void _handle(Map<String, dynamic> msg) {
    final type = '${msg['type'] ?? ''}';
    if (type == 'ready') {
      _sendBook();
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

  void _sendBook() {
    if (_sent) return;
    final win = _iframe?.contentWindow;
    if (win == null) return;
    _sent = true;
    final b64 = base64Encode(widget.epubBytes);
    final payload = jsonEncode({
      'type': 'loadBase64',
      'data': b64,
      'initialPercent': widget.initialPercent,
      if (widget.initialCfi != null && widget.initialCfi!.isNotEmpty) 'cfi': widget.initialCfi,
    });
    win.postMessage(payload, '*');
  }

  @override
  void dispose() {
    _sub?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => HtmlElementView(viewType: _viewType);
}
