// dart:html dipakai dengan sengaja: dukungan unduhan browser untuk Flutter web.
// Migrasi ke package:web/js_interop bisa menyusul di refactor terpisah.
import 'dart:typed_data';
// ignore: avoid_web_libraries_in_flutter, deprecated_member_use
import 'dart:html' as html;

/// Unduh bytes sebagai file lewat browser (Flutter web).
Future<String> saveBytes(Uint8List bytes, String filename) async {
  final mime = filename.toLowerCase().endsWith('.pdf')
      ? 'application/pdf'
      : filename.toLowerCase().endsWith('.png')
          ? 'image/png'
          : 'application/octet-stream';
  final blob = html.Blob([bytes], mime);
  final url = html.Url.createObjectUrlFromBlob(blob);
  final anchor = html.AnchorElement(href: url)
    ..download = filename
    ..style.display = 'none';
  html.document.body?.append(anchor);
  anchor.click();
  anchor.remove();
  html.Url.revokeObjectUrl(url);
  return filename;
}
