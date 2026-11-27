/// Peta task realtime — hasil `/api/transport/map`.
///
/// Server yang menentukan task mana yang boleh dilihat actor; model ini hanya
/// membaca payload yang sudah difilter (lihat Docs/DESAIN-PETA-TASK-REALTIME).
class TaskMapPoint {
  const TaskMapPoint({required this.label, this.lat, this.lng});

  final String label;
  final double? lat;
  final double? lng;

  bool get hasCoords => lat != null && lng != null;

  factory TaskMapPoint.fromJson(Map<String, dynamic> json) => TaskMapPoint(
        label: '${json['label'] ?? ''}',
        lat: (json['lat'] as num?)?.toDouble(),
        lng: (json['lng'] as num?)?.toDouble(),
      );
}

/// Posisi pengemudi untuk task yang sedang berjalan (hanya bila segar).
class TaskMapDriver {
  const TaskMapDriver({
    required this.partnerId,
    required this.name,
    required this.semutId,
    this.lat,
    this.lng,
    this.locationUpdatedAt,
    this.stale = false,
  });

  final int partnerId;
  final String name;
  final String semutId;
  final double? lat;
  final double? lng;
  final String? locationUpdatedAt;
  final bool stale;

  bool get hasCoords => lat != null && lng != null;

  factory TaskMapDriver.fromJson(Map<String, dynamic> json) => TaskMapDriver(
        partnerId: (json['partnerId'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        semutId: '${json['semutId'] ?? ''}',
        lat: (json['lat'] as num?)?.toDouble(),
        lng: (json['lng'] as num?)?.toDouble(),
        locationUpdatedAt: json['locationUpdatedAt'] as String?,
        stale: json['stale'] == true,
      );
}

/// Satu task yang tampil di peta.
class TaskMapTask {
  const TaskMapTask({
    required this.taskId,
    required this.name,
    required this.kind,
    required this.stage,
    required this.stageName,
    required this.pickup,
    required this.dropoff,
    required this.fare,
    required this.paymentMethod,
    required this.distanceMeters,
    required this.durationSeconds,
    this.templateCode = '',
    this.etaSeconds = 0,
    this.routePoints = const [],
    this.saleOrderId,
    this.invoiceId,
    this.paymentStatus = 'unpaid',
    this.departedAt,
    this.arrivedAt,
    required this.counterpart,
    required this.myRole,
    required this.revision,
    this.driver,
    this.canAccept = false,
    this.canComplete = false,
    this.canRate = false,
  });

  final int taskId;
  final String name;
  final String kind;
  final String stage; // waiting | enroute | done
  final String stageName;
  final TaskMapPoint pickup;
  final TaskMapPoint dropoff;
  final int fare;
  final String paymentMethod;
  final int distanceMeters;
  final int durationSeconds;
  final String templateCode;
  final int etaSeconds;
  final List<List<double>> routePoints;
  final int? saleOrderId;
  final int? invoiceId;
  final String paymentStatus;
  final String? departedAt;
  final String? arrivedAt;
  final String counterpart;
  final String myRole; // customer | driver | admin | viewer
  final int revision;
  final TaskMapDriver? driver;
  final bool canAccept;
  final bool canComplete;
  final bool canRate;

  bool get hasCoords => pickup.hasCoords || dropoff.hasCoords;
  bool get hasLiveDriver => driver != null && driver!.hasCoords && !driver!.stale;

  factory TaskMapTask.fromJson(Map<String, dynamic> json) {
    final pickupJson = json['pickup'];
    final dropoffJson = json['dropoff'];
    final driverJson = json['driver'];
    return TaskMapTask(
      taskId: (json['taskId'] as num?)?.toInt() ?? 0,
      name: '${json['name'] ?? ''}',
      kind: '${json['kind'] ?? ''}',
      stage: '${json['stage'] ?? 'waiting'}',
      stageName: '${json['stageName'] ?? 'Menunggu'}',
      pickup: pickupJson is Map ? TaskMapPoint.fromJson(Map<String, dynamic>.from(pickupJson)) : const TaskMapPoint(label: ''),
      dropoff: dropoffJson is Map ? TaskMapPoint.fromJson(Map<String, dynamic>.from(dropoffJson)) : const TaskMapPoint(label: ''),
      fare: (json['fare'] as num?)?.toInt() ?? 0,
      paymentMethod: '${json['paymentMethod'] ?? 'cod'}',
      distanceMeters: (json['distanceMeters'] as num?)?.toInt() ?? 0,
      durationSeconds: (json['durationSeconds'] as num?)?.toInt() ?? 0,
      templateCode: '${json['templateCode'] ?? ''}',
      etaSeconds: (json['etaSeconds'] as num?)?.toInt() ?? 0,
      routePoints: (json['routePoints'] as List? ?? const [])
          .whereType<List>()
          .map((p) => p.whereType<num>().map((v) => v.toDouble()).toList())
          .where((p) => p.length >= 2)
          .toList(),
      saleOrderId: (json['saleOrderId'] as num?)?.toInt(),
      invoiceId: (json['invoiceId'] as num?)?.toInt(),
      paymentStatus: '${json['paymentStatus'] ?? 'unpaid'}',
      departedAt: json['departedAt'] as String?,
      arrivedAt: json['arrivedAt'] as String?,
      counterpart: '${json['counterpart'] ?? ''}',
      myRole: '${json['myRole'] ?? 'viewer'}',
      revision: (json['revision'] as num?)?.toInt() ?? 0,
      driver: driverJson is Map ? TaskMapDriver.fromJson(Map<String, dynamic>.from(driverJson)) : null,
      canAccept: json['canAccept'] == true,
      canComplete: json['canComplete'] == true,
      canRate: json['canRate'] == true,
    );
  }
}

/// Snapshot lengkap dari endpoint peta; [rev] dipakai untuk mengabaikan event
/// bus yang sudah terlalu lama (client selalu refetch ke server).
class TaskMapSnapshot {
  const TaskMapSnapshot({
    required this.role,
    required this.koloniCode,
    required this.rev,
    required this.busLastId,
    required this.tasks,
  });

  final String role;
  final String koloniCode;
  final int rev;

  /// Id notifikasi bus terakhir saat snapshot diambil. Dipakai klien sebagai
  /// titik awal `last` agar tidak ada backlog maupun celah antara fetch & subscribe.
  final int busLastId;
  final List<TaskMapTask> tasks;

  factory TaskMapSnapshot.fromJson(Map<String, dynamic> json) => TaskMapSnapshot(
        role: '${json['role'] ?? ''}',
        koloniCode: '${json['koloniCode'] ?? ''}',
        rev: (json['rev'] as num?)?.toInt() ?? 0,
        busLastId: (json['busLastId'] as num?)?.toInt() ?? 0,
        tasks: (json['tasks'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => TaskMapTask.fromJson(Map<String, dynamic>.from(e)))
            .toList(),
      );
}
