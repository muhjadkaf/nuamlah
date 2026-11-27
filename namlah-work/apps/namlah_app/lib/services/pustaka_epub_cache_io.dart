import 'dart:io';
import 'dart:typed_data';

import 'package:path_provider/path_provider.dart';

class PustakaEpubCache {
  const PustakaEpubCache();

  Future<Directory> _dir() async {
    final base = await getApplicationSupportDirectory();
    final dir = Directory('${base.path}${Platform.pathSeparator}pustaka_epub');
    if (!await dir.exists()) await dir.create(recursive: true);
    return dir;
  }

  Future<File> _file(int bookId) async {
    final dir = await _dir();
    return File('${dir.path}${Platform.pathSeparator}book_$bookId.epub');
  }

  Future<Uint8List?> read(int bookId) async {
    try {
      final f = await _file(bookId);
      if (!await f.exists()) return null;
      return await f.readAsBytes();
    } catch (_) {
      return null;
    }
  }

  Future<void> write(int bookId, Uint8List bytes) async {
    final f = await _file(bookId);
    await f.writeAsBytes(bytes, flush: true);
  }

  Future<String?> path(int bookId) async {
    try {
      final f = await _file(bookId);
      return await f.exists() ? f.path : null;
    } catch (_) {
      return null;
    }
  }

  Future<void> remove(int bookId) async {
    try {
      final f = await _file(bookId);
      if (await f.exists()) await f.delete();
    } catch (_) {}
  }
}
