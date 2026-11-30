// ignore: avoid_web_libraries_in_flutter
import 'dart:html' as html;
import 'dart:ui_web' as ui_web;

import 'package:flutter/material.dart';

class ScentConsoleFrame extends StatefulWidget {
  const ScentConsoleFrame({super.key, required this.url});

  final String url;

  @override
  State<ScentConsoleFrame> createState() => _ScentConsoleFrameState();
}

class _ScentConsoleFrameState extends State<ScentConsoleFrame> {
  static int _seq = 0;
  late final String _viewType = 'namlah-scent-console-${_seq++}';

  @override
  void initState() {
    super.initState();
    final iframe = html.IFrameElement()
      ..src = widget.url
      ..style.border = '0'
      ..style.width = '100%'
      ..style.height = '100%'
      ..allow = 'clipboard-write; fullscreen';
    ui_web.platformViewRegistry.registerViewFactory(_viewType, (int viewId) => iframe);
  }

  @override
  Widget build(BuildContext context) => HtmlElementView(viewType: _viewType);
}
