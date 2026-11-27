/// Ojek/kurir koloni — profil pengemudi & daftar pengemudi online.
/// Selaras dengan `/api/transport/profile` dan `/api/transport/online`.
class TransportProfile {
  const TransportProfile({
    required this.partnerId,
    required this.semutId,
    required this.name,
    required this.phone,
    required this.roleCode,
    required this.koloniCode,
    required this.transportActive,
    required this.transportRoute,
    required this.latitude,
    required this.longitude,
    required this.vehicleType,
    required this.vehiclePlate,
    required this.vehicleColor,
    required this.image,
    required this.locationUpdatedAt,
  });

  final int partnerId;
  final String semutId;
  final String name;
  final String phone;
  final String roleCode;
  final String koloniCode;
  final bool transportActive;
  final String transportRoute;
  final double latitude;
  final double longitude;
  final String vehicleType;
  final String vehiclePlate;
  final String vehicleColor;
  final String? image;
  final String? locationUpdatedAt;

  factory TransportProfile.fromJson(Map<String, dynamic> json) => TransportProfile(
        partnerId: (json['partnerId'] as num?)?.toInt() ?? 0,
        semutId: '${json['semutId'] ?? ''}',
        name: '${json['name'] ?? ''}',
        phone: '${json['phone'] ?? json['mobile'] ?? ''}',
        roleCode: '${json['roleCode'] ?? ''}',
        koloniCode: '${json['koloniCode'] ?? ''}',
        transportActive: json['transportActive'] == true,
        transportRoute: '${json['transportRoute'] ?? ''}',
        latitude: (json['latitude'] as num?)?.toDouble() ?? 0,
        longitude: (json['longitude'] as num?)?.toDouble() ?? 0,
        vehicleType: '${json['vehicleType'] ?? ''}',
        vehiclePlate: '${json['vehiclePlate'] ?? ''}',
        vehicleColor: '${json['vehicleColor'] ?? ''}',
        image: json['image'] is String ? json['image'] as String : null,
        locationUpdatedAt: json['locationUpdatedAt'] as String?,
      );
}

/// Pengemudi online di koloni (hasil `/api/transport/online`).
class OnlineDriver {
  const OnlineDriver({
    required this.partnerId,
    required this.semutId,
    required this.name,
    required this.phone,
    required this.roleCode,
    required this.koloniCode,
    required this.latitude,
    required this.longitude,
    required this.vehicleType,
    required this.vehiclePlate,
    required this.vehicleColor,
    required this.image,
    required this.locationUpdatedAt,
    this.customerRatingAvg,
    this.customerRatingCount = 0,
    this.driverRatingAvg,
    this.driverRatingCount = 0,
  });

  final int partnerId;
  final String semutId;
  final String name;
  final String phone;
  final String roleCode;
  final String koloniCode;
  final double latitude;
  final double longitude;
  final String vehicleType;
  final String vehiclePlate;
  final String vehicleColor;
  final String? image;
  final String? locationUpdatedAt;
  final double? customerRatingAvg;
  final int customerRatingCount;
  final double? driverRatingAvg;
  final int driverRatingCount;

  factory OnlineDriver.fromJson(Map<String, dynamic> json) => OnlineDriver(
        partnerId: (json['partnerId'] as num?)?.toInt() ?? 0,
        semutId: '${json['semutId'] ?? ''}',
        name: '${json['name'] ?? ''}',
        phone: '${json['phone'] ?? json['mobile'] ?? ''}',
        roleCode: '${json['roleCode'] ?? ''}',
        koloniCode: '${json['koloniCode'] ?? ''}',
        latitude: (json['latitude'] as num?)?.toDouble() ?? 0,
        longitude: (json['longitude'] as num?)?.toDouble() ?? 0,
        vehicleType: '${json['vehicleType'] ?? ''}',
        vehiclePlate: '${json['vehiclePlate'] ?? ''}',
        vehicleColor: '${json['vehicleColor'] ?? ''}',
        image: json['image'] is String ? json['image'] as String : null,
        locationUpdatedAt: json['locationUpdatedAt'] as String?,
        customerRatingAvg: (json['customerRatingAvg'] as num?)?.toDouble(),
        customerRatingCount: (json['customerRatingCount'] as num?)?.toInt() ?? 0,
        driverRatingAvg: (json['driverRatingAvg'] as num?)?.toDouble(),
        driverRatingCount: (json['driverRatingCount'] as num?)?.toInt() ?? 0,
      );

  String get vehicleLabel => [vehicleColor, vehicleType, vehiclePlate].where((s) => s.trim().isNotEmpty).join(' · ');
}
