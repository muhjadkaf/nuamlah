import 'package:flutter/foundation.dart';
import 'package:namlah_shared/namlah_shared.dart' show SnapshotStore;

import '../api_client.dart';

/// Sinkronisasi snapshot katalog LokalMart di background.
///
/// Dipicu setelah sesi valid / app dibuka. Refresh hanya bila snapshot lokal
/// belum ada atau sudah lebih dari 24 jam. Saat offline, gagal diam-diam dan
/// katalog memakai fallback dari [SnapshotStore].
bool _syncStarted = false;

Future<void> trySnapshotSync(ApiClient api) async {
  if (_syncStarted) return;
  _syncStarted = true;
  try {
    final store = SnapshotStore();
    final at = await store.generatedAt();
    if (at != null && DateTime.now().toUtc().difference(at) < const Duration(hours: 24)) {
      debugPrint('Lokalmart snapshot: masih segar (<24 jam), skip sync');
      return;
    }
    debugPrint('Lokalmart snapshot: menarik data terbaru…');
    final snapshot = await api.fetchCatalogSnapshot();
    if (snapshot != null) {
      await store.replaceAll(snapshot);
      debugPrint('Lokalmart snapshot: ${snapshot.products.length} produk tersinkron');
    } else {
      debugPrint('Lokalmart snapshot: gagal menarik (kemungkinan offline)');
    }
  } catch (e) {
    debugPrint('Lokalmart snapshot gagal: $e');
  }
}
