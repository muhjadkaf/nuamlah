import 'package:latlong2/latlong.dart';

/// Titik/geo hasil pencarian alamat (Nominatim).
class OjekPlace {
  final String displayName;
  final double lat;
  final double lng;
  final String? countryCode;

  const OjekPlace({required this.displayName, required this.lat, required this.lng, this.countryCode});

  factory OjekPlace.fromJson(Map<String, dynamic> json) => OjekPlace(
        displayName: '${json['display_name'] ?? ''}',
        lat: (json['lat'] as num?)?.toDouble() ?? 0,
        lng: (json['lon'] as num?)?.toDouble() ?? 0,
        countryCode: json['country_code'] as String?,
      );

  LatLng get latLng => LatLng(lat, lng);
}

/// Hasil rute jalan dari service routing (OSRM public).
class OjekRoute {
  final int distanceMeters;
  final int durationSeconds;
  final List<LatLng> geometry;

  const OjekRoute({this.distanceMeters = 0, this.durationSeconds = 0, this.geometry = const []});

  double get distanceKm => distanceMeters / 1000.0;
  int get durationMinutes => (durationSeconds / 60).ceil();

  factory OjekRoute.fromJson(Map<String, dynamic> json) {
    final routes = (json['routes'] as List? ?? const []).whereType<Map>().toList();
    if (routes.isEmpty) return const OjekRoute();
    final route = Map<String, dynamic>.from(routes.first);
    final geom = (route['geometry'] as Map?) ?? const {};
    final coords = (geom['coordinates'] as List? ?? const []).whereType<List>().toList();
    final points = coords.map((c) {
      if (c.length >= 2) return LatLng((c[1] as num).toDouble(), (c[0] as num).toDouble());
      return const LatLng(0, 0);
    }).toList();
    return OjekRoute(
      distanceMeters: (route['distance'] as num?)?.toInt() ?? 0,
      durationSeconds: (route['duration'] as num?)?.toInt() ?? 0,
      geometry: points,
    );
  }

  /// Rekomendasi ongkos jastip/ojek: base Rp 4.000 + Rp 2.500 per km (0.5 km seterusnya dibulatkan ke atas).
  int recommendedFare() {
    final km = (distanceKm - 0).ceil();
    if (km <= 3) return 10000;
    return 4000 + km * 2500;
  }
}
