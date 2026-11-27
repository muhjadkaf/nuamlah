/// Diekstrak dari app LokalMart/Namlah (sumber asli: models.dart app terkait).
/// Produk milik titik toko (dari /api/umkm/map-points).
class MapPointProduct {
  final int submissionId;
  final String name;
  final double price;
  final String uom;
  final bool sellOnLokalmart;
  final String? image;

  const MapPointProduct({
    required this.submissionId,
    required this.name,
    required this.price,
    required this.uom,
    required this.sellOnLokalmart,
    this.image,
  });

  factory MapPointProduct.fromJson(Map<String, dynamic> json) => MapPointProduct(
        submissionId: (json['submissionId'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? 'Produk'}',
        price: (json['price'] as num?)?.toDouble() ?? 0,
        uom: '${json['uom'] ?? 'PCS'}',
        sellOnLokalmart: json['sellOnLokalmart'] != false,
        image: json['image'] is String ? json['image'] as String : null,
      );
}

/// Titik toko (koloni/UMKM) dengan koordinat & produknya.
class MapPoint {
  final int partnerId;
  final String koloniCode;
  final String roleKind;
  final String name;
  final String phone;
  final String street;
  final String openHours;
  final String storeDescription;
  final double? latitude;
  final double? longitude;
  final String? image;
  final List<MapPointProduct> products;

  const MapPoint({
    required this.partnerId,
    required this.koloniCode,
    required this.roleKind,
    required this.name,
    required this.phone,
    required this.street,
    required this.openHours,
    required this.storeDescription,
    this.latitude,
    this.longitude,
    this.image,
    this.products = const [],
  });

  factory MapPoint.fromJson(Map<String, dynamic> json) => MapPoint(
        partnerId: (json['partnerId'] as num?)?.toInt() ?? 0,
        koloniCode: '${json['koloniCode'] ?? ''}',
        roleKind: '${json['roleKind'] ?? ''}',
        name: '${json['name'] ?? 'Toko'}',
        phone: '${json['phone'] ?? ''}',
        street: '${json['street'] ?? ''}',
        openHours: '${json['openHours'] ?? ''}',
        storeDescription: '${json['storeDescription'] ?? ''}',
        latitude: json['latitude'] is num ? (json['latitude'] as num).toDouble() : null,
        longitude: json['longitude'] is num ? (json['longitude'] as num).toDouble() : null,
        image: json['image'] is String ? json['image'] as String : null,
        products: (json['products'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => MapPointProduct.fromJson(Map<String, dynamic>.from(e)))
            .toList(),
      );

  bool get hasLocation => latitude != null && longitude != null;
}

bool isNetworkImage(String? value) => value != null && (value.startsWith('http://') || value.startsWith('https://'));

class PartnerPin {
  final int odooId;
  final String name;
  final double latitude;
  final double longitude;
  final String partnerKind;
  final String semutId;
  final String koloniCode;
  final String phone;
  final String? image;
  final String roleCode;
  final String transportRoute;
  final bool transportActive;
  final String vehicleType;
  final String vehiclePlate;
  final String vehicleColor;

  const PartnerPin({
    required this.odooId,
    required this.name,
    required this.latitude,
    required this.longitude,
    required this.partnerKind,
    required this.semutId,
    required this.koloniCode,
    required this.phone,
    required this.image,
    this.roleCode = '',
    this.transportRoute = '',
    this.transportActive = false,
    this.vehicleType = '',
    this.vehiclePlate = '',
    this.vehicleColor = '',
  });

  factory PartnerPin.fromJson(Map<String, dynamic> json) => PartnerPin(
        odooId: json['odooId'] is num ? (json['odooId'] as num).toInt() : 0,
        name: '${json['name'] ?? 'Titik Koloni'}',
        latitude: (json['latitude'] as num?)?.toDouble() ?? 0,
        longitude: (json['longitude'] as num?)?.toDouble() ?? 0,
        partnerKind: '${json['partnerKind'] ?? 'member'}',
        semutId: '${json['semutId'] ?? ''}',
        koloniCode: '${json['koloniCode'] ?? ''}',
        phone: '${json['phone'] ?? ''}',
        image: json['image'] is String && (json['image'] as String).isNotEmpty ? json['image'] as String : null,
        roleCode: '${json['roleCode'] ?? ''}',
        transportRoute: '${json['transportRoute'] ?? ''}',
        transportActive: json['transportActive'] == true,
        vehicleType: '${json['vehicleType'] ?? ''}',
        vehiclePlate: '${json['vehiclePlate'] ?? ''}',
        vehicleColor: '${json['vehicleColor'] ?? ''}',
      );

  bool get isTransport => ['ojek', 'becak', 'taxi', 'angkutan', 'kurir', 'angkot', 'buskota', 'kereta', 'shuttle', 'antarkota'].contains(roleCode.toLowerCase());

  String get vehicleLabel => [vehicleColor, vehicleType, vehiclePlate].where((s) => s.trim().isNotEmpty).join(' · ');
}
