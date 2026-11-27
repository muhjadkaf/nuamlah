import 'dart:typed_data';

import 'package:flutter/material.dart';

class PustakaReaderFrame extends StatelessWidget {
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
  Widget build(BuildContext context) {
    return const Center(child: Text('Reader tidak didukung di platform ini.'));
  }
}
