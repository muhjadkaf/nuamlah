// dart:html dipakai dengan sengaja: window.print() untuk Flutter web.
// ignore: avoid_web_libraries_in_flutter, deprecated_member_use
import 'dart:html' as html;

/// Cetak halaman saat ini lewat dialog print browser (Flutter web).
bool printPage() {
  html.window.print();
  return true;
}
