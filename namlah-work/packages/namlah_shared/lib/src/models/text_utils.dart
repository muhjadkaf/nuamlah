import 'dart:convert';
import 'package:flutter/foundation.dart';

/// Hapus tag HTML sederhana + decode entity umum (Odoo menulis body sebagai HTML).
String stripHtml(dynamic value) {
  var text = '${value ?? ''}';
  if (text.isEmpty) return '';
  text = text.replaceAll(RegExp(r'<br\s*/?>', caseSensitive: false), '\n');
  text = text.replaceAll(RegExp(r'</(p|div|li|tr|h[1-6])>', caseSensitive: false), '\n');
  text = text.replaceAll(RegExp(r'<[^>]*>'), '');
  text = text
      .replaceAll('&nbsp;', ' ')
      .replaceAll('&amp;', '&')
      .replaceAll('&lt;', '<')
      .replaceAll('&gt;', '>')
      .replaceAll('&quot;', '"')
      .replaceAll('&#39;', "'");
  text = text.replaceAll(RegExp(r'\n\s*\n+'), '\n').trim();
  return text;
}

String cleanText(dynamic value) {
  final text = '${value ?? ''}'.trim();
  return (text == 'false' || text == 'null') ? '' : text;
}

Uint8List? decodeDataUri(String? value) {
  if (value == null) return null;
  final comma = value.indexOf(',');
  if (!value.startsWith('data:image') || comma == -1) return null;
  try {
    return base64Decode(value.substring(comma + 1));
  } catch (_) {
    return null;
  }
}
