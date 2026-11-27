import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:geolocator/geolocator.dart';

import 'package:namlah_shared/namlah_shared.dart';

/// Klien HTTP LokalMart — seluruh endpoint & logika API ada di paket
/// `namlah_shared`. Subclass ini hanya mengisi konfigurasi app + akses
/// Geolocator (tidak bisa masuk paket karena butuh izin lokasi app).
class ApiClient extends NamlahApi {
  ApiClient()
      : super(
          baseUrl: const String.fromEnvironment('LOKALMART_API_BASE', defaultValue: 'https://namlah.lokal.or.id'),
          connectTimeout: const Duration(seconds: 30),
        );

  @override
  Future<List<CityKoloni>> loadBundledCities() async {
    try {
      final raw = await rootBundle.loadString('assets/koloni-cities.json');
      final data = json.decode(raw);
      if (data is Map && data['ok'] == true) {
        final list = (data['cities'] as List? ?? const [])
            .whereType<Map>()
            .map((e) => CityKoloni.fromJson(Map<String, dynamic>.from(e)))
            .toList();
        return list;
      }
    } catch (_) {}
    return const [];
  }

  /// Dapat lokasi perangkat (best-effort; null jika tidak diizinkan / layanan mati).
  Future<({double lat, double lng})?> getPosition({bool requestPermission = true}) async {
    try {
      if (!await Geolocator.isLocationServiceEnabled()) return null;
      var permission = await Geolocator.checkPermission().timeout(const Duration(seconds: 3));
      if (permission == LocationPermission.denied && requestPermission) {
        permission = await Geolocator.requestPermission().timeout(const Duration(seconds: 5));
      }
      if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) return null;
      final pos = await Geolocator.getCurrentPosition(
        locationSettings: AndroidSettings(
          accuracy: LocationAccuracy.low,
          timeLimit: const Duration(seconds: 6),
        ),
      ).timeout(const Duration(seconds: 8));
      return (lat: pos.latitude, lng: pos.longitude);
    } catch (_) {
      return null;
    }
  }

  // ───────────────────────── Barang Bekas ─────────────────────────

  /// Katalog barang bekas yang sudah diterbitkan (`x_kind = usedgoods`).
  /// Endpoint membaca `kind` dari query string, jadi bisa dipakai langsung.
  Future<List<CatalogProduct>> fetchUsedGoods({int limit = 60}) async {
    final res = await dio.get<dynamic>('/api/catalog/products?kind=usedgoods&limit=$limit');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat barang bekas.'}');
    return (data['products'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => CatalogProduct.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  /// Ajukan barang bekas ke antrean validasi Ratu Semut.
  /// Foto dikirim sebagai data-URI JPEG/PNG (maks. 400 KB dari sisi UI).
  Future<({bool ok, String? error, int? id})> submitUsedGoods({
    required String name,
    required double price,
    required String condition,
    String category = '',
    String notes = '',
    String? image,
  }) async {
    try {
      final body = <String, dynamic>{
        'kind': 'usedgoods',
        'name': name.trim(),
        'price': price,
        'uom': 'Unit',
        'category': category.trim(),
        'notes': [
          if (condition.trim().isNotEmpty) 'Kondisi: ${condition.trim()}',
          notes.trim(),
        ].where((e) => e.isNotEmpty).join('\n'),
        if (image != null && image.isNotEmpty) 'image': image,
      };
      final res = await dio.post<dynamic>('/api/products/submissions', data: body);
      final data = jsonMap(res);
      if (data['ok'] != true) {
        return (ok: false, error: '${data['error'] ?? 'Gagal mengajukan barang.'}', id: null);
      }
      final id = (data['id'] as num?)?.toInt() ?? (data['submissionId'] as num?)?.toInt();
      return (ok: true, error: null, id: id);
    } catch (e) {
      final msg = e.toString().replaceFirst('Exception: ', '').replaceFirst('DioException', 'Koneksi bermasalah');
      return (ok: false, error: msg.length > 140 ? '${msg.substring(0, 140)}…' : msg, id: null);
    }
  }

  /// Pengajuan barang bekas milik akun ini (scope = mine).
  Future<List<ProductSubmission>> fetchMyUsedGoods() async {
    final res = await dio.get<dynamic>('/api/products/submissions?scope=mine');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat pengajuan.'}');
    return (data['submissions'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => ProductSubmission.fromJson(Map<String, dynamic>.from(e)))
        .where((s) => s.kind == 'usedgoods')
        .toList();
  }

  /// Deteksi lokasi perangkat → koloni kota terdekat (mis. Jember → LokalMart Jember).
  Future<CityKoloni?> detectCity({bool requestPermission = true}) async {
    try {
      if (!await Geolocator.isLocationServiceEnabled()) return activeCity;
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied && requestPermission) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) return activeCity;
      final pos = await Geolocator.getCurrentPosition(locationSettings: AndroidSettings(accuracy: LocationAccuracy.medium));
      final cities = await fetchCityKolonis();
      if (cities.isEmpty) return activeCity;
      CityKoloni? nearest;
      var best = double.infinity;
      for (final city in cities) {
        final distance = city.distanceKm(pos.latitude, pos.longitude);
        if (distance < best) {
          best = distance;
          nearest = city;
        }
      }
      if (nearest != null && nearest.code != activeCity?.code) {
        await selectCity(nearest);
      } else if (nearest != null) {
        activeCity = nearest;
      }
      return activeCity;
    } catch (_) {
      return activeCity;
    }
  }
}
