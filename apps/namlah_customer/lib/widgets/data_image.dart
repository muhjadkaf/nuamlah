import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';

import '../theme.dart';

/// Dekode gambar data URI (image_128 dari Odoo). Bisa berukuran tetap atau mengisi ruang.
class DataImage extends StatelessWidget {
  final String? image;
  final double size;
  final double radius;
  final bool expand;

  const DataImage({super.key, required this.image, this.size = 64, this.radius = 14, this.expand = false});

  @override
  Widget build(BuildContext context) {
    final bytes = _decode(image);
    if (expand) {
      return ClipRRect(
        borderRadius: BorderRadius.circular(radius),
        child: bytes == null
            ? Container(color: kSurface2, alignment: Alignment.center, child: Icon(Icons.shopping_bag_outlined, size: 30, color: kFaint))
            : SizedBox.expand(child: Image.memory(bytes, fit: BoxFit.cover, gaplessPlayback: true)),
      );
    }
    if (bytes == null) {
      return Container(
        width: size,
        height: size,
        decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(radius)),
        alignment: Alignment.center,
        child: Icon(Icons.shopping_bag_outlined, size: size * 0.42, color: kFaint),
      );
    }
    return ClipRRect(
      borderRadius: BorderRadius.circular(radius),
      child: Image.memory(bytes, width: size, height: size, fit: BoxFit.cover, gaplessPlayback: true),
    );
  }
}

Uint8List? _decode(String? uri) {
  if (uri == null || !uri.startsWith('data:image/')) return null;
  final comma = uri.indexOf(',');
  if (comma <= 0) return null;
  try {
    return base64Decode(uri.substring(comma + 1));
  } catch (_) {
    return null;
  }
}
