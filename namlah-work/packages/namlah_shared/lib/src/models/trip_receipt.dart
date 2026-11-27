import 'package:latlong2/latlong.dart';

/// Hasil `POST /api/transport/book` — sukses bila [error] kosong.
class BookTripResult {
  const BookTripResult({
    this.error,
    this.taskId,
    this.saleOrderId,
    this.saleOrderName = '',
    this.jobKind = 'ojek_lokal',
    this.templateCode = '',
    this.routePointCount = 0,
  });

  final String? error;
  final int? taskId;
  final int? saleOrderId;
  final String saleOrderName;
  final String jobKind;
  final String templateCode;
  final int routePointCount;

  bool get ok => error == null;

  factory BookTripResult.fromJson(Map<String, dynamic> json) {
    final booked = json['booked'];
    final data = booked is Map ? Map<String, dynamic>.from(booked) : json;
    return BookTripResult(
      taskId: (data['taskId'] as num?)?.toInt(),
      saleOrderId: (data['saleOrderId'] as num?)?.toInt(),
      saleOrderName: '${data['saleOrderName'] ?? ''}',
      jobKind: '${data['jobKind'] ?? 'ojek_lokal'}',
      templateCode: '${data['templateCode'] ?? ''}',
      routePointCount: (data['routePointCount'] as num?)?.toInt() ?? 0,
    );
  }
}

/// Pihak (driver/customer) pada struk perjalanan.
class TripReceiptParty {
  const TripReceiptParty({
    this.partnerId = 0,
    this.name = '',
    this.semutId = '',
    this.phone = '',
    this.vehicleType = '',
    this.vehiclePlate = '',
  });

  final int partnerId;
  final String name;
  final String semutId;
  final String phone;
  final String vehicleType;
  final String vehiclePlate;

  String get vehicleLabel => [vehicleType, vehiclePlate].where((e) => e.trim().isNotEmpty).join(' · ');

  factory TripReceiptParty.fromJson(dynamic json) {
    if (json is! Map) return const TripReceiptParty();
    final data = Map<String, dynamic>.from(json);
    return TripReceiptParty(
      partnerId: (data['partnerId'] as num?)?.toInt() ?? 0,
      name: '${data['name'] ?? ''}',
      semutId: '${data['semutId'] ?? ''}',
      phone: '${data['phone'] ?? ''}',
      vehicleType: '${data['vehicleType'] ?? ''}',
      vehiclePlate: '${data['vehiclePlate'] ?? ''}',
    );
  }
}

/// Struk asli satu perjalanan (dari `/api/transport/share/resolve`).
class TripReceipt {
  const TripReceipt({
    required this.taskId,
    this.name = '',
    this.jobKind = '',
    this.templateCode = '',
    this.koloniCode = '',
    this.saleOrderId,
    this.saleOrderName = '',
    this.invoiceId,
    this.invoiceName = '',
    this.invoiceState = '',
    this.invoiceAmount = 0,
    this.fare = 0,
    this.paymentMethod = 'cod',
    this.paymentLabel = 'COD / Tunai',
    this.paymentStatus = 'unpaid',
    this.pickup = '',
    this.dropoff = '',
    this.pickupLat,
    this.pickupLng,
    this.dropoffLat,
    this.dropoffLng,
    this.distanceMeters = 0,
    this.durationSeconds = 0,
    this.routePoints = const [],
    this.driver = const TripReceiptParty(),
    this.customer = const TripReceiptParty(),
    this.departedAt = '',
    this.arrivedAt = '',
    this.createdAt = '',
    this.shareUrl = '',
  });

  final int taskId;
  final String name;
  final String jobKind;
  final String templateCode;
  final String koloniCode;
  final int? saleOrderId;
  final String saleOrderName;
  final int? invoiceId;
  final String invoiceName;
  final String invoiceState;
  final double invoiceAmount;
  final double fare;
  final String paymentMethod;
  final String paymentLabel;
  final String paymentStatus;
  final String pickup;
  final String dropoff;
  final double? pickupLat;
  final double? pickupLng;
  final double? dropoffLat;
  final double? dropoffLng;
  final int distanceMeters;
  final int durationSeconds;
  final List<List<double>> routePoints;
  final TripReceiptParty driver;
  final TripReceiptParty customer;
  final String departedAt;
  final String arrivedAt;
  final String createdAt;
  final String shareUrl;

  String get orderLabel => invoiceName.isNotEmpty
      ? invoiceName
      : saleOrderName.isNotEmpty ? saleOrderName : 'Trip #$taskId';

  String get serviceLabel => jobKind == 'kurir' || jobKind == 'jastip' ? 'Kurir' : 'Ojek';

  /// Titik rute untuk `PolylineLayer` di `flutter_map`.
  List<LatLng> get polylinePoints => routePoints
      .where((p) => p.length >= 2)
      .map((p) => LatLng(p[0], p[1]))
      .toList();

  factory TripReceipt.fromJson(Map<String, dynamic> json) {
    final rawPoints = json['routePoints'];
    final points = <List<double>>[];
    if (rawPoints is List) {
      for (final item in rawPoints) {
        if (item is List && item.length >= 2) {
          final lat = (item[0] as num?)?.toDouble();
          final lng = (item[1] as num?)?.toDouble();
          if (lat != null && lng != null) points.add([lat, lng]);
        }
      }
    }
    final share = json['share'];
    return TripReceipt(
      taskId: (json['taskId'] as num?)?.toInt() ?? 0,
      name: '${json['name'] ?? ''}',
      jobKind: '${json['jobKind'] ?? ''}',
      templateCode: '${json['templateCode'] ?? ''}',
      koloniCode: '${json['koloniCode'] ?? ''}',
      saleOrderId: (json['saleOrderId'] as num?)?.toInt(),
      saleOrderName: '${json['saleOrderName'] ?? ''}',
      invoiceId: (json['invoiceId'] as num?)?.toInt(),
      invoiceName: '${json['invoiceName'] ?? ''}',
      invoiceState: '${json['invoiceState'] ?? ''}',
      invoiceAmount: (json['invoiceAmount'] as num?)?.toDouble() ?? 0,
      fare: (json['fare'] as num?)?.toDouble() ?? 0,
      paymentMethod: '${json['paymentMethod'] ?? 'cod'}',
      paymentLabel: '${json['paymentLabel'] ?? 'COD / Tunai'}',
      paymentStatus: '${json['paymentStatus'] ?? 'unpaid'}',
      pickup: '${json['pickup'] ?? ''}',
      dropoff: '${json['dropoff'] ?? ''}',
      pickupLat: (json['pickupLat'] as num?)?.toDouble(),
      pickupLng: (json['pickupLng'] as num?)?.toDouble(),
      dropoffLat: (json['dropoffLat'] as num?)?.toDouble(),
      dropoffLng: (json['dropoffLng'] as num?)?.toDouble(),
      distanceMeters: (json['distanceMeters'] as num?)?.toInt() ?? 0,
      durationSeconds: (json['durationSeconds'] as num?)?.toInt() ?? 0,
      routePoints: points,
      driver: TripReceiptParty.fromJson(json['driver']),
      customer: TripReceiptParty.fromJson(json['customer']),
      departedAt: '${json['departedAt'] ?? ''}',
      arrivedAt: '${json['arrivedAt'] ?? ''}',
      createdAt: '${json['createdAt'] ?? ''}',
      shareUrl: share is Map ? '${share['url'] ?? ''}' : '${json['shareUrl'] ?? ''}',
    );
  }
}
