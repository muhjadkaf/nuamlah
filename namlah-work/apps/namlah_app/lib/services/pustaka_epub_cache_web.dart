import 'dart:typed_data';

/// Web cache: in-memory per session.
/// Persistent browser storage (IndexedDB/CacheStorage) can be added later;
/// this keeps EPUB bytes available for repeat opens within the same session.
class PustakaEpubCache {
  const PustakaEpubCache();

  static final Map<int, Uint8List> _mem = <int, Uint8List>{};

  Future<Uint8List?> read(int bookId) async => _mem[bookId];

  Future<void> write(int bookId, Uint8List bytes) async {
    _mem[bookId] = bytes;
  }

  Future<String?> path(int bookId) async => null;

  Future<void> remove(int bookId) async {
    _mem.remove(bookId);
  }
}
