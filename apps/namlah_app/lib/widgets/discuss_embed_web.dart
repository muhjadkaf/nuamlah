// ignore: deprecated_member_use, avoid_web_libraries_in_flutter — sengaja dart:html untuk HtmlElementView; migrasi ke package:web menyusul.
import 'dart:html' as html;
import 'dart:ui_web' as ui_web;

import 'package:flutter/material.dart';

import 'discuss_cookie.dart';

/// Embed Discuss lewat iframe (same-origin → cookie sesi ikut otomatis).
/// `allow` membuka izin kamera/mikrofon/fullscreen — wajib agar voice/video call
/// Discuss bisa berjalan di dalam iframe.
class DiscussFrame extends StatefulWidget {
  const DiscussFrame({super.key, required this.url, this.cookies = const []});

  final String url;
  final List<DiscussCookie> cookies;

  @override
  State<DiscussFrame> createState() => _DiscussFrameState();
}

class _DiscussFrameState extends State<DiscussFrame> {
  static int _seq = 0;
  late final String _viewType = 'namlah-discuss-iframe-${_seq++}';

  @override
  void initState() {
    super.initState();
    final iframe = html.IFrameElement()
      ..src = widget.url
      ..style.border = '0'
      ..style.width = '100%'
      ..style.height = '100%'
      ..allow = 'camera; microphone; fullscreen; display-capture; geolocation; autoplay; clipboard-write; web-share';
    ui_web.platformViewRegistry.registerViewFactory(_viewType, (int viewId) => iframe);
  }

  @override
  Widget build(BuildContext context) => HtmlElementView(viewType: _viewType);
}
