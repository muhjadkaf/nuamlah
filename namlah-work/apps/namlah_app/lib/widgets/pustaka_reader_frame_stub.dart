import 'package:flutter/material.dart';

/// Fallback embed untuk platform yang tidak didukung.
class PustakaReaderFrame extends StatelessWidget {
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
  Widget build(BuildContext context) {
    return const Center(
      child: Padding(
        padding: EdgeInsets.all(24),
        child: Text('Reader Pustaka tidak tersedia di platform ini.'),
      ),
    );
  }
}
