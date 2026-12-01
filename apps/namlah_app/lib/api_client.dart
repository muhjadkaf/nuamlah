import 'package:namlah_shared/namlah_shared.dart';

/// Klien HTTP Namlah — seluruh endpoint & logika API ada di paket `namlah_shared`.
/// Subclass ini hanya mengisi konfigurasi app (baseUrl + timeout).
///
/// Default host: `https://namlah.lokal.or.id` (proxy Vercel dihentikan 14 Nov 2026
/// — lihat `Docs/API-BASE-URL.md`). Override per build dengan
/// `--dart-define=NAMLAH_API_BASE=<url>`.
class ApiClient extends NamlahApi {
  ApiClient({String? baseUrl})
      : super(
          baseUrl: baseUrl ?? const String.fromEnvironment('NAMLAH_API_BASE', defaultValue: 'https://namlah.lokal.or.id'),
          connectTimeout: const Duration(seconds: 12),
          receiveTimeout: const Duration(seconds: 45),
        );
}

/// Klien HTTP untuk aplikasi pelanggan LokalMart (customer portal).
/// Host sama, override terpisah via `--dart-define=LOKALMART_API_BASE=<url>`.
class CustomerApiClient extends ApiClient {
  CustomerApiClient()
      : super(
          baseUrl: const String.fromEnvironment('LOKALMART_API_BASE', defaultValue: 'https://namlah.lokal.or.id'),
        );
}

extension TheaterCatalogApi on ApiClient {
  /// Produk real Odoo untuk alur penjualan Live Console/theater.
  /// Menggunakan session Dio yang sama (namlah_shared/NamlahApi).
  Future<List<Map<String, dynamic>>> fetchTheaterOdooProducts({
    int limit = 40,
    String category = 'parfum',
  }) async {
    final res = await dio.post<dynamic>('/web/dataset/call_kw/product.template/search_read', data: {
      'jsonrpc': '2.0',
      'method': 'call',
      'params': {
        'model': 'product.template',
        'method': 'search_read',
        'args': [
          [
            ['sale_ok', '=', true],
            '|',
            ['categ_id.name', 'ilike', category],
            ['categ_id.name', 'ilike', 'cologne'],
          ]
        ],
        'kwargs': {
          'fields': ['id', 'name', 'list_price', 'default_code', 'categ_id', 'description_sale', 'image_128'],
          'limit': limit,
          'order': 'list_price asc',
        },
      },
      'id': DateTime.now().millisecondsSinceEpoch,
    });
    final data = res.data is Map ? Map<String, dynamic>.from(res.data as Map) : <String, dynamic>{};
    final result = data['result'];
    if (result is List) {
      return result.whereType<Map>().map((e) => Map<String, dynamic>.from(e)).toList();
    }
    return const [];
  }
}
