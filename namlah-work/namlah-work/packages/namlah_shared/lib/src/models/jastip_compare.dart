/// Bandingkan harga Jastip — `GET /api/jastip/public` (Odoo).
/// Satu grup = produk yang sama dari beberapa toko (supplier) dengan rentang harga.
class JastipCompareSupplier {
  final int submissionId;
  final int? odooId;
  final String storeName;
  final double price;
  final String uom;
  final String sku;
  final String since;

  const JastipCompareSupplier({
    required this.submissionId,
    this.odooId,
    this.storeName = '',
    this.price = 0,
    this.uom = 'Unit',
    this.sku = '',
    this.since = '',
  });

  factory JastipCompareSupplier.fromJson(Map<String, dynamic> json) => JastipCompareSupplier(
        submissionId: (json['submissionId'] as num?)?.toInt() ?? 0,
        odooId: (json['odooId'] as num?)?.toInt(),
        storeName: '${json['storeName'] ?? ''}',
        price: (json['price'] as num?)?.toDouble() ?? 0,
        uom: '${json['uom'] ?? 'Unit'}',
        sku: '${json['sku'] ?? ''}',
        since: '${json['since'] ?? ''}',
      );
}

class JastipCompareGroup {
  final String key;
  final String name;
  final int count;
  final double minPrice;
  final double maxPrice;
  final double avgPrice;
  final List<JastipCompareSupplier> suppliers;

  const JastipCompareGroup({
    required this.key,
    required this.name,
    required this.count,
    required this.minPrice,
    required this.maxPrice,
    required this.avgPrice,
    required this.suppliers,
  });

  factory JastipCompareGroup.fromJson(Map<String, dynamic> json) => JastipCompareGroup(
        key: '${json['key'] ?? ''}',
        name: '${json['name'] ?? ''}',
        count: (json['count'] as num?)?.toInt() ?? 0,
        minPrice: (json['minPrice'] as num?)?.toDouble() ?? 0,
        maxPrice: (json['maxPrice'] as num?)?.toDouble() ?? 0,
        avgPrice: (json['avgPrice'] as num?)?.toDouble() ?? 0,
        suppliers: (json['suppliers'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => JastipCompareSupplier.fromJson(Map<String, dynamic>.from(e)))
            .toList(),
      );
}

class JastipComparePage {
  final List<JastipCompareGroup> groups;
  final int total;
  final int offset;
  final int limit;

  const JastipComparePage({required this.groups, required this.total, required this.offset, required this.limit});

  factory JastipComparePage.fromJson(Map<String, dynamic> json) => JastipComparePage(
        groups: (json['groups'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => JastipCompareGroup.fromJson(Map<String, dynamic>.from(e)))
            .toList(),
        total: (json['total'] as num?)?.toInt() ?? 0,
        offset: (json['offset'] as num?)?.toInt() ?? 0,
        limit: (json['limit'] as num?)?.toInt() ?? 0,
      );
}
