// ignore: deprecated_member_use, avoid_web_libraries_in_flutter — sengaja dart:html untuk HtmlElementView, konsisten dengan discuss_embed_web.
import 'dart:html' as html;
import 'dart:ui_web' as ui_web;

import 'package:flutter/material.dart';

/// Embed reader Pustaka lewat iframe web.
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
  static int _seq = 0;
  late final String _viewType = 'namlah-pustaka-reader-${_seq++}';

  @override
  void initState() {
    super.initState();
    final iframe = html.IFrameElement()
      ..src = widget.url
      ..style.border = '0'
      ..style.width = '100%'
      ..style.height = '100%'
      ..allow = 'fullscreen; clipboard-write; autoplay';
    iframe.onLoad.listen((_) => widget.onLoadFinished?.call());
    iframe.onError.listen((_) => widget.onLoadError?.call('Gagal memuat reader.'));
    ui_web.platformViewRegistry.registerViewFactory(_viewType, (int viewId) => iframe);
  }

  @override
  Widget build(BuildContext context) => HtmlElementView(viewType: _viewType);
}
