import 'dart:typed_data';

class PustakaEpubCache {
  const PustakaEpubCache();

  Future<Uint8List?> read(int bookId) async => null;
  Future<void> write(int bookId, Uint8List bytes) async {}
  Future<String?> path(int bookId) async => null;
  Future<void> remove(int bookId) async {}
}
