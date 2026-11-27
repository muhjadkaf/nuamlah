/// Model untuk endpoint katalog transportasi & kereta Fase 1 (read-only).
///
/// Semua `fromJson` defensif: field opsional boleh null atau bertipe berbeda,
/// dan daftar yang tidak valid dibaca sebagai daftar kosong.

double? _asDouble(Object? value) {
  if (value is num) return value.toDouble();
  if (value == null) return null;
  return double.tryParse('$value');
}

int? _asInt(Object? value) {
  if (value is num) return value.toInt();
  if (value == null) return null;
  return int.tryParse('$value');
}

String _asString(Object? value) => value == null ? '' : '$value';

Map<String, dynamic> _asMap(Object? value) =>
    value is Map ? Map<String, dynamic>.from(value) : <String, dynamic>{};

List<dynamic> _asList(Object? value) => value is List ? value : const [];

/// Sumber data + lisensi untuk atribusi footer / detail rute.
class TransportAttribution {
  const TransportAttribution({
    this.label = '',
    this.license = '',
    this.url = '',
    this.effectiveFrom,
    this.effectiveTo,
  });

  final String label;
  final String license;
  final String url;
  final String? effectiveFrom;
  final String? effectiveTo;

  factory TransportAttribution.fromJson(Object? json) {
    final data = _asMap(json);
    return TransportAttribution(
      label: _asString(data['label']),
      license: _asString(data['license']),
      url: _asString(data['url']),
      effectiveFrom: data['effectiveFrom'] == null ? null : _asString(data['effectiveFrom']),
      effectiveTo: data['effectiveTo'] == null ? null : _asString(data['effectiveTo']),
    );
  }

  Map<String, dynamic> toJson() => {
        'label': label,
        'license': license,
        'url': url,
        if (effectiveFrom != null) 'effectiveFrom': effectiveFrom,
        if (effectiveTo != null) 'effectiveTo': effectiveTo,
      };

  /// Baris ringkas untuk footer, mis. "Wikimedia Commons · ODbL-1.0".
  String get displayLabel => [label, license].where((e) => e.trim().isNotEmpty).join(' · ');
}

/// Ringkasan satu rute dari `GET /api/transport/routes` (tanpa polyline).
class TransportRoute {
  const TransportRoute({
    required this.id,
    this.code = '',
    this.relation = '',
    this.mode = '',
    this.color = '#888888',
    this.distanceKm,
    this.durationMin,
    this.fareEstimate,
    this.source = '',
    this.license = '',
  });

  final int id;
  final String code;
  final String relation;
  final String mode;
  final String color;
  final double? distanceKm;
  final int? durationMin;
  final double? fareEstimate;
  final String source;
  final String license;

  factory TransportRoute.fromJson(Object? json) {
    final data = _asMap(json);
    return TransportRoute(
      id: _asInt(data['id']) ?? 0,
      code: _asString(data['code']),
      relation: _asString(data['relation']),
      mode: _asString(data['mode']),
      color: _asString(data['color']).isEmpty ? '#888888' : _asString(data['color']),
      distanceKm: _asDouble(data['distanceKm']),
      durationMin: _asInt(data['durationMin']),
      fareEstimate: _asDouble(data['fareEstimate']),
      source: _asString(data['source']),
      license: _asString(data['license']),
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'code': code,
        'relation': relation,
        'mode': mode,
        'color': color,
        if (distanceKm != null) 'distanceKm': distanceKm,
        if (durationMin != null) 'durationMin': durationMin,
        if (fareEstimate != null) 'fareEstimate': fareEstimate,
        'source': source,
        'license': license,
      };

  /// true untuk rute antar kota (DAMRI/AKDP) — dipakai filter lama.
  bool get isAkdp => mode.toLowerCase() == 'akdp' || code.toUpperCase().startsWith('DAMRI');
}

/// Detail rute dari `GET /api/transport/routes/<id>` (polyline ada di sini).
class TransportRouteDetail {
  const TransportRouteDetail({
    required this.route,
    this.lines = const [],
    this.attribution,
  });

  final TransportRoute route;
  final List<List<double>> lines;
  final TransportAttribution? attribution;

  factory TransportRouteDetail.fromJson(Object? json) {
    final data = _asMap(json);
    final rawAttribution = data['attribution'];
    final lines = _asList(data['lines'])
        .whereType<List>()
        .map<List<double>>((p) => <double>[
              _asDouble(p.length > 0 ? p[0] : null) ?? 0,
              _asDouble(p.length > 1 ? p[1] : null) ?? 0,
            ])
        .where((p) => p[0] != 0 || p[1] != 0)
        .toList();
    return TransportRouteDetail(
      route: TransportRoute.fromJson(data['route']),
      lines: lines,
      attribution: rawAttribution is Map ? TransportAttribution.fromJson(rawAttribution) : null,
    );
  }

  Map<String, dynamic> toJson() => {
        'route': route.toJson(),
        'lines': lines.map((p) => [p[0], p[1]]).toList(),
        if (attribution != null) 'attribution': attribution!.toJson(),
      };
}

/// Satu stasiun dari `GET /api/rail/stations`.
class RailStation {
  const RailStation({this.code = '', this.name = '', this.lat = 0, this.lng = 0});

  final String code;
  final String name;
  final double lat;
  final double lng;

  factory RailStation.fromJson(Object? json) {
    final data = _asMap(json);
    return RailStation(
      code: _asString(data['code']).toUpperCase(),
      name: _asString(data['name']),
      lat: _asDouble(data['lat']) ?? 0,
      lng: _asDouble(data['lng']) ?? 0,
    );
  }

  Map<String, dynamic> toJson() => {'code': code, 'name': name, 'lat': lat, 'lng': lng};

  String get label => name.isEmpty ? code : '$name ($code)';
}

/// Satu segmen perjalanan kereta (tanpa jarak/tarif per segmen dari server).
class RailJourneyLeg {
  const RailJourneyLeg({
    this.trainCode = '',
    this.trainName = '',
    this.className = '',
    this.fromCode = '',
    this.toCode = '',
    this.departMs = 0,
    this.arriveMs = 0,
    this.dayOffset = 0,
  });

  final String trainCode;
  final String trainName;
  final String className;
  final String fromCode;
  final String toCode;
  final int departMs;
  final int arriveMs;
  final int dayOffset;

  factory RailJourneyLeg.fromJson(Object? json) {
    final data = _asMap(json);
    return RailJourneyLeg(
      trainCode: _asString(data['trainCode']).toUpperCase(),
      trainName: _asString(data['trainName']),
      className: _asString(data['className']),
      fromCode: _asString(data['fromCode']).toUpperCase(),
      toCode: _asString(data['toCode']).toUpperCase(),
      departMs: _asInt(data['departMs']) ?? 0,
      arriveMs: _asInt(data['arriveMs']) ?? 0,
      dayOffset: _asInt(data['dayOffset']) ?? 0,
    );
  }

  Map<String, dynamic> toJson() => {
        'trainCode': trainCode,
        'trainName': trainName,
        'className': className,
        'fromCode': fromCode,
        'toCode': toCode,
        'departMs': departMs,
        'arriveMs': arriveMs,
        'dayOffset': dayOffset,
      };
}

/// Satu kombinasi perjalanan dari `GET /api/rail/journeys/search`.
class RailJourney {
  const RailJourney({
    this.legs = const [],
    this.departMs = 0,
    this.arriveMs = 0,
    this.durationMs = 0,
    this.transfers = 0,
    this.totalFareEstimate,
    this.disclaimer = 'ESTIMASI',
  });

  final List<RailJourneyLeg> legs;
  final int departMs;
  final int arriveMs;
  final int durationMs;
  final int transfers;
  final double? totalFareEstimate;
  final String disclaimer;

  factory RailJourney.fromJson(Object? json) {
    final data = _asMap(json);
    return RailJourney(
      legs: _asList(data['legs'])
          .whereType<Map>()
          .map((e) => RailJourneyLeg.fromJson(Map<String, dynamic>.from(e)))
          .toList(),
      departMs: _asInt(data['departMs']) ?? 0,
      arriveMs: _asInt(data['arriveMs']) ?? 0,
      durationMs: _asInt(data['durationMs']) ?? 0,
      transfers: _asInt(data['transfers']) ?? 0,
      totalFareEstimate: _asDouble(data['totalFareEstimate']),
      disclaimer: _asString(data['disclaimer']).isEmpty ? 'ESTIMASI' : _asString(data['disclaimer']),
    );
  }

  Map<String, dynamic> toJson() => {
        'legs': legs.map((e) => e.toJson()).toList(),
        'departMs': departMs,
        'arriveMs': arriveMs,
        'durationMs': durationMs,
        'transfers': transfers,
        if (totalFareEstimate != null) 'totalFareEstimate': totalFareEstimate,
        'disclaimer': disclaimer,
      };
}

/// Hasil pencarian perjalanan + disclaimer global dari server.
class RailJourneyResult {
  const RailJourneyResult({this.journeys = const [], this.disclaimer = 'ESTIMASI'});

  final List<RailJourney> journeys;
  final String disclaimer;

  factory RailJourneyResult.fromJson(Object? json) {
    final data = _asMap(json);
    return RailJourneyResult(
      journeys: _asList(data['journeys'])
          .whereType<Map>()
          .map((e) => RailJourney.fromJson(Map<String, dynamic>.from(e)))
          .toList(),
      disclaimer: _asString(data['disclaimer']).isEmpty ? 'ESTIMASI' : _asString(data['disclaimer']),
    );
  }

  Map<String, dynamic> toJson() => {
        'journeys': journeys.map((e) => e.toJson()).toList(),
        'disclaimer': disclaimer,
      };
}
