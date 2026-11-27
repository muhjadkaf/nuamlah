import 'package:flutter/material.dart';

import 'discuss_cookie.dart';

/// Fallback embed untuk platform yang tidak didukung.
class DiscussFrame extends StatelessWidget {
  const DiscussFrame({super.key, required this.url, this.cookies = const []});

  final String url;
  final List<DiscussCookie> cookies;

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: Padding(
        padding: EdgeInsets.all(24),
        child: Text('Komunitas hanya tersedia di aplikasi Android dan web.'),
      ),
    );
  }
}
