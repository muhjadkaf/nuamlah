part of '../namlah_api.dart';

mixin NamlahApiKatalogBelanja on NamlahApiContract {
  /// Tree kategori katalog (expandable, root → anak dengan jumlah produk).
  Future<List<CategoryNode>> fetchCategoryTree({String? query, String? scope}) async {
    final params = <String>[...(scope == 'jastip' ? const ['scope=jastip'] : _catalogScopeParams)];
    final res = await dio.get<dynamic>('/api/catalog/categories?${params.join('&')}');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat tree kategori.'}');
    final tree = (data['tree'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => CategoryNode.fromJson(Map<String, dynamic>.from(e)))
        .toList();
    return tree;
  }

  /// Halaman katalog Jastip (jasa titip Mega Koloni) — paginasi server-side.
  /// Produk jastip TIDAK termasuk katalog LokalMart (koloni).
  Future<CatalogPage> fetchJastipPage({int offset = 0, int limit = 24, String? q, String? categoryPath}) async {
    return fetchCatalogPage(offset: offset, limit: limit, categoryPath: categoryPath, scope: 'jastip', query: q);
  }

  Future<List<CatalogProduct>> fetchCatalog({String? query, bool forceRefresh = false}) async {
    final q = (query ?? '').trim();
    // Pencarian selalu ke server (tidak pakai cache).
    if (q.isNotEmpty) {
      final res = await dio.get<dynamic>('/api/catalog/products?$_catalogScopeParams&q=${Uri.encodeComponent(q)}');
      final data = jsonMap(res);
      if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat katalog.'}');
      return (data['products'] as List? ?? const []).whereType<Map>().map((e) => CatalogProduct.fromJson(Map<String, dynamic>.from(e))).toList();
    }
    // Tanpa forceRefresh: pakai cache (tidak refresh tiap buka katalog).
    final page = await fetchCatalogPage(offset: 0, limit: 48, forceRefresh: forceRefresh);
    return page.products;
  }

  /// Titik toko di peta. `koloni` = kode kota belanja aktif (mis. koloni_kota_jember) —
  /// hanya toko yang terdaftar di koloni itu yang tampil.
  Future<List<MapPoint>> fetchMapPoints({String? koloni}) async {
    final query = koloni != null && koloni.trim().isNotEmpty ? '?koloni=${Uri.encodeComponent(koloni.trim())}' : '';
    final res = await dio.get<dynamic>('/api/umkm/map-points$query');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat titik toko.'}');
    return (data['points'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => MapPoint.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  Future<List<CustomerOrder>> fetchMyOrders() async {
    final res = await dio.get<dynamic>('/api/orders/mine');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat pesanan.'}');
    return (data['orders'] as List? ?? const []).whereType<Map>().map((e) => CustomerOrder.fromJson(Map<String, dynamic>.from(e))).toList();
  }

  Future<CustomerSummary> fetchMySummary() async {
    final res = await dio.get<dynamic>('/api/orders/mine');
    final data = jsonMap(res);
    return CustomerSummary.fromJson(data['summary'] as Map<String, dynamic>?);
  }

  Future<List<Map<String, dynamic>>> fetchSocialContacts() async {
    try {
      final res = await dio.get<dynamic>('/api/cs/contacts');
      final data = jsonMap(res);
      if (data['ok'] != true) return const [];
      return (data['contacts'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => Map<String, dynamic>.from(e))
          .toList();
    } catch (_) {
      return const [];
    }
  }

  /// Mengambil pesan; melempar exception bila gagal agar UI bisa menampilkan error.
  Future<List<Map<String, dynamic>>> fetchSocialMessages(int withPartnerId) async {
    final res = await dio.get<dynamic>('/api/social/messages?with=$withPartnerId');
    final data = jsonMap(res);
    if (data['ok'] != true) {
      throw Exception('${data['error'] ?? 'Gagal memuat percakapan.'}');
    }
    return (data['messages'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
  }

  Future<bool> sendSocialMessage(int withPartnerId, String body) async {
    try {
      final res = await dio.post<dynamic>('/api/social/messages', data: {'with': withPartnerId, 'body': body});
      final data = jsonMap(res);
      return data['ok'] == true;
    } catch (_) {
      return false;
    }
  }

  /// Bandingkan harga produk yang sama antar toko (nama toko disamarkan).
  Future<CompareResult> fetchCompare(int odooId) async {
    final res = await dio.get<dynamic>('/api/compare/product/$odooId');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat perbandingan harga.'}');
    return CompareResult.fromJson(data);
  }

  /// Buat sale.order di Odoo via endpoint checkout LokalMart.
  /// Mengembalikan (id, name) bila sukses, atau pesan error.
  Future<({int id, String name})?> checkout({
    required List<CartItem> items,
    required bool delivery,
    String? shipName,
    String? shipPhone,
    String? shipAddress,
    String note = '',
    String paymentMethod = 'Tunai',
  }) async {
    try {
      final res = await dio.post<dynamic>('/api/checkout', data: {
        'items': items.map((e) => {'productId': e.odooId, 'qty': e.qty}).toList(),
        'fulfillment': delivery ? 'deliver' : 'pickup',
        if (shipName != null && shipName.trim().isNotEmpty) 'shipName': shipName.trim(),
        if (shipPhone != null && shipPhone.trim().isNotEmpty) 'shipPhone': shipPhone.trim(),
        if (shipAddress != null && shipAddress.trim().isNotEmpty) 'shipAddress': shipAddress.trim(),
        'note': note.trim().isEmpty ? 'Pembayaran: $paymentMethod' : 'Pembayaran: $paymentMethod · ${note.trim()}',
      });
      final data = jsonMap(res);
      if (data['ok'] != true) throw Exception('${data['error'] ?? 'Checkout gagal.'}');
      return (id: (data['saleOrderId'] as num?)?.toInt() ?? 0, name: '${data['saleOrderName'] ?? 'Pesanan'}');
    } catch (e) {
      if (e is DioException && e.response?.data is Map && (e.response?.data as Map)['error'] is String) {
        throw Exception((e.response?.data as Map)['error']);
      }
      throw Exception(errorMessage(e, 'Checkout gagal.'));
    }
  }
}
