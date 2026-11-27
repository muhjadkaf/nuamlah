part of '../namlah_api.dart';

/// Katalog transportasi & kereta Fase 1 (read-only, butuh sesi actor).
/// Semua method mengikuti pola `jsonMap(res)` + `ok`/`error` dari
/// `discuss_keranjang_transport.dart`; gagal ⇒ `throw Exception`.
mixin NamlahApiTransportCatalog on NamlahApiContract {
  /// Daftar rute tanpa polyline — `GET /api/transport/routes`.
  /// [mode]: `all` | `angkot` | `akdp` | `rail`.
  Future<List<TransportRoute>> fetchTransportRoutes({String mode = 'all', String? q}) async {
    final res = await dio.get<dynamic>(
      '/api/transport/routes',
      queryParameters: {
        'mode': mode,
        if (q != null && q.trim().isNotEmpty) 'q': q.trim(),
      },
    );
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat rute transportasi.'}');
    return _catalogRows<TransportRoute>(data['routes'], TransportRoute.fromJson);
  }

  /// Detail satu rute beserta polyline dan atribusi — `GET /api/transport/routes/<id>`.
  Future<TransportRouteDetail> fetchTransportRoute(int id) async {
    final res = await dio.get<dynamic>('/api/transport/routes/$id');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat detail rute.'}');
    return TransportRouteDetail.fromJson(data);
  }

  /// Daftar stasiun kereta — `GET /api/rail/stations`.
  Future<List<RailStation>> fetchRailStations({String? q, int limit = 100}) async {
    final res = await dio.get<dynamic>(
      '/api/rail/stations',
      queryParameters: {
        if (q != null && q.trim().isNotEmpty) 'q': q.trim(),
        'limit': limit,
      },
    );
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat stasiun kereta.'}');
    return _catalogRows<RailStation>(data['stations'], RailStation.fromJson);
  }

  /// Cari kombinasi perjalanan — `GET /api/rail/journeys/search`.
  Future<RailJourneyResult> searchRailJourneys({
    required String from,
    required String to,
    int startMs = 0,
    int maxTransfers = 2,
    int maxResults = 16,
  }) async {
    final res = await dio.get<dynamic>(
      '/api/rail/journeys/search',
      queryParameters: {
        'from': from,
        'to': to,
        'startMs': startMs,
        'maxTransfers': maxTransfers,
        'maxResults': maxResults,
      },
    );
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal mencari perjalanan kereta.'}');
    return RailJourneyResult.fromJson(data);
  }

  /// Daftar sumber data & lisensi untuk footer atribusi — `GET /api/transport/reference/sources`.
  Future<List<TransportAttribution>> fetchTransportSources() async {
    final res = await dio.get<dynamic>('/api/transport/reference/sources');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat atribusi sumber data.'}');
    return _catalogRows<TransportAttribution>(data['sources'], TransportAttribution.fromJson);
  }
}

/// Konversi daftar JSON yang mungkin berisi elemen bukan Map.
List<T> _catalogRows<T>(Object? raw, T Function(Object? json) parse) =>
    (raw is List ? raw : const [])
        .whereType<Map>()
        .map((e) => parse(Map<String, dynamic>.from(e)))
        .toList();
