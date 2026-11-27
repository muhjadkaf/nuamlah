/// Diekstrak dari app LokalMart/Namlah (sumber asli: models.dart app terkait).
export 'package:namlah_shared/namlah_shared.dart' show SessionIdentity;

class StoreStats {
  final int total;
  final int forSale;
  final int mapOnly;

  const StoreStats({this.total = 0, this.forSale = 0, this.mapOnly = 0});

  factory StoreStats.fromJson(Map<String, dynamic>? json) => StoreStats(
        total: (json?['total'] as num?)?.toInt() ?? 0,
        forSale: (json?['forSale'] as num?)?.toInt() ?? 0,
        mapOnly: (json?['mapOnly'] as num?)?.toInt() ?? 0,
      );
}

class OwnStore {
  final int partnerId;
  final String koloniCode;
  final String name;
  final String phone;
  final String street;
  final String openHours;
  final String storeDescription;
  final double? latitude;
  final double? longitude;
  final String locationSource;
  final String locationUpdatedAt;
  final String? image;
  final StoreStats stats;

  const OwnStore({
    required this.partnerId,
    required this.koloniCode,
    required this.name,
    required this.phone,
    required this.street,
    required this.openHours,
    required this.storeDescription,
    this.latitude,
    this.longitude,
    required this.locationSource,
    required this.locationUpdatedAt,
    this.image,
    this.stats = const StoreStats(),
  });

  factory OwnStore.fromJson(Map<String, dynamic> json) => OwnStore(
        partnerId: (json['partnerId'] as num?)?.toInt() ?? 0,
        koloniCode: '${json['koloniCode'] ?? ''}',
        name: '${json['name'] ?? 'Toko Saya'}',
        phone: '${json['phone'] ?? ''}',
        street: '${json['street'] ?? ''}',
        openHours: '${json['openHours'] ?? ''}',
        storeDescription: '${json['storeDescription'] ?? ''}',
        latitude: json['latitude'] is num ? (json['latitude'] as num).toDouble() : null,
        longitude: json['longitude'] is num ? (json['longitude'] as num).toDouble() : null,
        locationSource: '${json['locationSource'] ?? ''}',
        locationUpdatedAt: '${json['locationUpdatedAt'] ?? ''}',
        image: json['image'] is String ? json['image'] as String : null,
        stats: StoreStats.fromJson(json['stats'] as Map<String, dynamic>?),
      );

  OwnStore copyWith({
    String? name,
    String? phone,
    String? street,
    String? openHours,
    String? storeDescription,
    double? latitude,
    double? longitude,
    String? locationSource,
    String? locationUpdatedAt,
    String? image,
    StoreStats? stats,
  }) =>
      OwnStore(
        partnerId: partnerId,
        koloniCode: koloniCode,
        name: name ?? this.name,
        phone: phone ?? this.phone,
        street: street ?? this.street,
        openHours: openHours ?? this.openHours,
        storeDescription: storeDescription ?? this.storeDescription,
        latitude: latitude ?? this.latitude,
        longitude: longitude ?? this.longitude,
        locationSource: locationSource ?? this.locationSource,
        locationUpdatedAt: locationUpdatedAt ?? this.locationUpdatedAt,
        image: image ?? this.image,
        stats: stats ?? this.stats,
      );

  bool get hasLocation => latitude != null && longitude != null;
}

class KurasiItem {
  final int submissionId;
  final int? taskId;
  final String name;
  final String sku;
  final double price;
  final String uom;
  final String kind;
  final String category;
  final String notes;
  final String submittedBy;
  final String koloniCode;
  final String createdAt;
  final String? image;

  const KurasiItem({
    required this.submissionId,
    required this.taskId,
    required this.name,
    required this.sku,
    required this.price,
    required this.uom,
    required this.kind,
    required this.category,
    required this.notes,
    required this.submittedBy,
    required this.koloniCode,
    required this.createdAt,
    this.image,
  });

  factory KurasiItem.fromJson(Map<String, dynamic> json) => KurasiItem(
        submissionId: (json['submissionId'] as num?)?.toInt() ?? 0,
        taskId: (json['taskId'] as num?)?.toInt(),
        name: '${json['name'] ?? 'Produk'}',
        sku: '${json['sku'] ?? ''}',
        price: (json['price'] as num?)?.toDouble() ?? 0,
        uom: '${json['uom'] ?? 'PCS'}',
        kind: '${json['kind'] ?? 'koloni'}',
        category: '${json['category'] ?? ''}',
        notes: '${json['notes'] ?? ''}',
        submittedBy: '${json['submittedBy'] ?? ''}',
        koloniCode: '${json['koloniCode'] ?? ''}',
        createdAt: '${json['createdAt'] ?? ''}',
        image: json['image'] is String ? json['image'] as String : null,
      );
}

class StoreProduct {
  final int submissionId;
  final int? productId;
  final String name;
  final String sku;
  final double price;
  final String uom;
  final String status;
  final bool sellOnLokalmart;
  final String? image;

  const StoreProduct({
    required this.submissionId,
    required this.productId,
    required this.name,
    required this.sku,
    required this.price,
    required this.uom,
    required this.status,
    required this.sellOnLokalmart,
    this.image,
  });

  factory StoreProduct.fromJson(Map<String, dynamic> json) => StoreProduct(
        submissionId: (json['submissionId'] as num?)?.toInt() ?? 0,
        productId: (json['productId'] as num?)?.toInt(),
        name: '${json['name'] ?? 'Produk'}',
        sku: '${json['sku'] ?? ''}',
        price: (json['price'] as num?)?.toDouble() ?? 0,
        uom: '${json['uom'] ?? 'PCS'}',
        status: '${json['status'] ?? 'published'}',
        sellOnLokalmart: json['sellOnLokalmart'] != false,
        image: json['image'] is String ? json['image'] as String : null,
      );
}
