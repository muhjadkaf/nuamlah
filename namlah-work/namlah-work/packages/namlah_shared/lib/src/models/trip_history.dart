/// Satu entri riwayat perjalanan ojek/kurir (hasil `/api/transport/history`).
///
/// `myRole`: 'customer' bila semut ini yang memesan, 'driver' bila
/// semut ini yang ditugaskan sebagai pengemudi.
class TripHistory {
  const TripHistory({
    required this.id,
    required this.name,
    required this.myRole,
    required this.pickup,
    required this.dropoff,
    this.pickupLat,
    this.pickupLng,
    this.dropoffLat,
    this.dropoffLng,
    this.fare = 0,
    this.distanceMeters = 0,
    this.durationSeconds = 0,
    this.paymentMethod = 'cod',
    this.jobKind = '',
    this.templateCode = '',
    this.saleOrderId,
    this.saleOrderName = '',
    this.invoiceId,
    this.invoiceName = '',
    this.canViewReceipt = false,
    this.stage = 'waiting',
    this.stageName = 'Menunggu',
    this.counterpart = '',
    this.createdAt,
    this.customerRating = 0,
    this.driverRating = 0,
    this.canRate = false,
  });

  final int id;
  final String name;
  final String myRole; // customer | driver
  final String pickup;
  final String dropoff;
  final double? pickupLat;
  final double? pickupLng;
  final double? dropoffLat;
  final double? dropoffLng;
  final int fare;
  final int distanceMeters;
  final int durationSeconds;
  final String paymentMethod; // cod | ewallet
  final String jobKind;
  final String templateCode;
  final int? saleOrderId;
  final String saleOrderName;
  final int? invoiceId;
  final String invoiceName;
  final bool canViewReceipt;
  final String stage; // waiting | enroute | done
  final String stageName;
  final String counterpart; // nama driver (customer) / nama pemesan (driver)
  final String? createdAt; // "YYYY-MM-DD HH:MM:SS"
  final int customerRating; // bintang dari customer ke ojek (0 = belum)
  final int driverRating; // bintang dari ojek ke penumpang (0 = belum)
  final bool canRate;

  bool get hasCoords => pickupLat != null && pickupLng != null && dropoffLat != null && dropoffLng != null;

  factory TripHistory.fromJson(Map<String, dynamic> json) => TripHistory(
        id: (json['id'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        myRole: '${json['myRole'] ?? 'driver'}',
        pickup: '${json['pickup'] ?? ''}',
        dropoff: '${json['dropoff'] ?? ''}',
        pickupLat: (json['pickupLat'] as num?)?.toDouble(),
        pickupLng: (json['pickupLng'] as num?)?.toDouble(),
        dropoffLat: (json['dropoffLat'] as num?)?.toDouble(),
        dropoffLng: (json['dropoffLng'] as num?)?.toDouble(),
        fare: (json['fare'] as num?)?.toInt() ?? 0,
        distanceMeters: (json['distanceMeters'] as num?)?.toInt() ?? 0,
        durationSeconds: (json['durationSeconds'] as num?)?.toInt() ?? 0,
        paymentMethod: '${json['paymentMethod'] ?? 'cod'}',
        jobKind: '${json['jobKind'] ?? ''}',
        templateCode: '${json['templateCode'] ?? ''}',
        saleOrderId: (json['saleOrderId'] as num?)?.toInt(),
        saleOrderName: '${json['saleOrderName'] ?? ''}',
        invoiceId: (json['invoiceId'] as num?)?.toInt(),
        invoiceName: '${json['invoiceName'] ?? ''}',
        canViewReceipt: json['canViewReceipt'] == true,
        stage: '${json['stage'] ?? 'waiting'}',
        stageName: '${json['stageName'] ?? 'Menunggu'}',
        counterpart: '${json['counterpart'] ?? ''}',
        createdAt: json['createdAt'] as String?,
        customerRating: (json['customerRating'] as num?)?.toInt() ?? 0,
        driverRating: (json['driverRating'] as num?)?.toInt() ?? 0,
        canRate: json['canRate'] == true,
      );
}
