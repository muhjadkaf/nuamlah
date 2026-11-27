import '../categories.dart';
import '../models/catalog.dart';

/// Snapshot katalog LokalMart untuk offline-first.
///
/// Server mengirim `/api/catalog/snapshot` (gzip JSON): seluruh produk terbit
/// yang `x_sell_on_lokalmart = True` + tree kategori. Bentuk sama dengan
/// produk katalog biasa (`/api/catalog/products`) supaya bisa langsung dipakai
/// kartu produk / kartu Jastip / kartu Barang Bekas.
class CatalogSnapshot {
  final DateTime? generatedAt;
  final int version;
  final int since;
  final List<CatalogProduct> products;
  final List<CategoryNode> categories;

  const CatalogSnapshot({
    required this.generatedAt,
    required this.version,
    required this.since,
    required this.products,
    required this.categories,
  });

  factory CatalogSnapshot.fromJson(Map<String, dynamic> json) {
    final products = (json['products'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => CatalogProduct.fromJson(Map<String, dynamic>.from(e)))
        .toList(growable: false);
    final rawTree = (json['categories'] as Map?)?['tree'] as List?;
    final categories = (rawTree ?? const [])
        .whereType<Map>()
        .map((e) => CategoryNode.fromJson(Map<String, dynamic>.from(e)))
        .toList(growable: false);
    DateTime? generatedAt;
    try {
      final raw = '${json['generatedAt'] ?? ''}'.trim();
      if (raw.isNotEmpty) {
        generatedAt = DateTime.tryParse(raw.endsWith('Z') ? raw.substring(0, raw.length - 1) + '+00:00' : raw);
      }
    } catch (_) {/* biarkan null */}
    return CatalogSnapshot(
      generatedAt: generatedAt,
      version: (json['version'] as num?)?.toInt() ?? 1,
      since: (json['since'] as num?)?.toInt() ?? 0,
      products: products,
      categories: categories,
    );
  }

  static CatalogSnapshot empty() => const CatalogSnapshot(generatedAt: null, version: 0, since: 0, products: [], categories: []);
}
