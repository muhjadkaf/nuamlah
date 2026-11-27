import 'package:flutter/material.dart';

import '../models.dart';
import '../theme.dart';

/// Gambar Odoo: bisa `data:image/...;base64,...` atau URL http(s).
class ProductImage extends StatelessWidget {
  final String? image;
  final double? width;
  final double? height;
  final BorderRadius borderRadius;

  const ProductImage({super.key, required this.image, this.width, this.height, this.borderRadius = BorderRadius.zero});

  @override
  Widget build(BuildContext context) {
    final bytes = decodeDataUri(image);
    Widget child;
    if (bytes != null) {
      child = Image.memory(bytes, fit: BoxFit.cover, gaplessPlayback: true);
    } else if (isNetworkImage(image)) {
      child = Image.network(image!, fit: BoxFit.cover, errorBuilder: (_, __, ___) => const _Placeholder());
    } else {
      child = const _Placeholder();
    }
    return ClipRRect(
      borderRadius: borderRadius,
      child: SizedBox(width: width, height: height, child: child),
    );
  }
}

class _Placeholder extends StatelessWidget {
  const _Placeholder();

  @override
  Widget build(BuildContext context) {
    return Container(
      color: const Color(0xFFEAF1EA),
      alignment: Alignment.center,
      child: const Icon(Icons.storefront_rounded, color: kGreen, size: 34),
    );
  }
}

String initialsOf(String name) {
  final parts = name.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
  if (parts.isEmpty) return '?';
  if (parts.length == 1) return parts.first.substring(0, parts.first.length >= 2 ? 2 : 1).toUpperCase();
  return (parts.first[0] + parts.last[0]).toUpperCase();
}
