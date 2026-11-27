/// Diekstrak dari app LokalMart/Namlah (sumber asli: models.dart app terkait).
export 'package:namlah_shared/namlah_shared.dart' show SessionIdentity;

/// Pekerjaan pengemudi dari /api/driver/jobs.
class DriverJob {
  final int id;
  final String name;
  final String kind;
  final int fare;
  final String pickup;
  final String dropoff;
  final double? pickupLat;
  final double? pickupLng;
  final double? dropoffLat;
  final double? dropoffLng;
  final int distanceMeters;
  final int durationSeconds;
  final String paymentMethod;
  final String passenger;
  final String stage; // waiting | enroute | done
  final String stageName;
  final bool assignedToMe;
  final List<String> assignedNames;

  const DriverJob({
    required this.id,
    required this.name,
    required this.kind,
    required this.fare,
    required this.pickup,
    required this.dropoff,
    this.pickupLat,
    this.pickupLng,
    this.dropoffLat,
    this.dropoffLng,
    this.distanceMeters = 0,
    this.durationSeconds = 0,
    this.paymentMethod = 'cod',
    required this.passenger,
    required this.stage,
    required this.stageName,
    required this.assignedToMe,
    required this.assignedNames,
  });

  factory DriverJob.fromJson(Map<String, dynamic> json) => DriverJob(
        id: (json['id'] as num?)?.toInt() ?? 0,
        name: '${json['name'] ?? ''}',
        kind: '${json['kind'] ?? 'kurir'}',
        fare: (json['fare'] as num?)?.toInt() ?? 0,
        pickup: '${json['pickup'] ?? ''}',
        dropoff: '${json['dropoff'] ?? ''}',
        pickupLat: (json['pickupLat'] as num?)?.toDouble(),
        pickupLng: (json['pickupLng'] as num?)?.toDouble(),
        dropoffLat: (json['dropoffLat'] as num?)?.toDouble(),
        dropoffLng: (json['dropoffLng'] as num?)?.toDouble(),
        distanceMeters: (json['distanceMeters'] as num?)?.toInt() ?? 0,
        durationSeconds: (json['durationSeconds'] as num?)?.toInt() ?? 0,
        paymentMethod: '${json['paymentMethod'] ?? 'cod'}',
        passenger: '${json['passenger'] ?? ''}',
        stage: '${json['stage'] ?? 'waiting'}',
        stageName: '${json['stageName'] ?? 'Menunggu'}',
        assignedToMe: json['assignedToMe'] == true,
        assignedNames: (json['assignedNames'] as List? ?? const []).map((e) => '$e').toList(),
      );
}

class DriverSummary {
  final int waiting;
  final int enroute;
  final int done;
  final int fareToday;

  const DriverSummary({this.waiting = 0, this.enroute = 0, this.done = 0, this.fareToday = 0});

  factory DriverSummary.fromJson(Map<String, dynamic>? json) {
    if (json == null) return const DriverSummary();
    return DriverSummary(
      waiting: (json['waiting'] as num?)?.toInt() ?? 0,
      enroute: (json['enroute'] as num?)?.toInt() ?? 0,
      done: (json['done'] as num?)?.toInt() ?? 0,
      fareToday: (json['fareToday'] as num?)?.toInt() ?? 0,
    );
  }
}
