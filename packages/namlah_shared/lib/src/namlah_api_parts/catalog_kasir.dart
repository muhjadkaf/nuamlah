part of '../namlah_api.dart';

mixin NamlahApiCatalogKasir on NamlahApiContract {
  Future<List<StoreProduct>> fetchProducts() async {
    final res = await dio.get<dynamic>('/api/umkm/products');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat produk.'}');
    return (data['products'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => StoreProduct.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  Future<String?> toggleSell(int submissionId) async {
    try {
      final res = await dio.post<dynamic>('/api/umkm/products/$submissionId/sell-toggle');
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Gagal mengubah status produk.'}';
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal mengubah status produk.');
    }
  }

  Future<List<KurasiItem>> fetchKurasiQueue() async {
    final res = await dio.get<dynamic>('/api/kurasi/queue');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat antrean kurasi.'}');
    return (data['items'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => KurasiItem.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  Future<String?> approveKurasi(int submissionId) async {
    try {
      final res = await dio.post<dynamic>('/api/kurasi/$submissionId/approve');
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Gagal menerbitkan produk.'}';
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal menerbitkan produk.');
    }
  }

  Future<String?> rejectKurasi(int submissionId, String reason) async {
    try {
      final res = await dio.post<dynamic>('/api/kurasi/$submissionId/reject', data: {'reason': reason});
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Gagal menolak usulan.'}';
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal menolak usulan.');
    }
  }

  Future<String?> createProduct({
    required String name,
    required double price,
    required String uom,
    required String category,
    required bool sellOnLokalmart,
    String? imageBase64,
  }) async {
    try {
      final res = await dio.post<dynamic>('/api/umkm/products', data: {
        'name': name,
        'price': price,
        'uom': uom,
        'category': category,
        'sellOnLokalmart': sellOnLokalmart,
        if (imageBase64 != null) 'imageBase64': imageBase64,
      });
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Gagal menyimpan produk.'}';
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal menambahkan produk.');
    }
  }

  Future<List<CashierOrder>> fetchCashierOrders() async {
    final res = await dio.get<dynamic>('/api/cashier/orders');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat riwayat.'}');
    return (data['orders'] as List? ?? const []).whereType<Map>().map((e) => CashierOrder.fromJson(Map<String, dynamic>.from(e))).toList();
  }

  /// Riwayat + ringkasan dalam SATU request (server mengembalikan keduanya).
  Future<({List<CashierOrder> orders, CashierSummary summary})> fetchCashierOrdersWithSummary({int? buyerId}) async {
    final res = await dio.get<dynamic>('/api/cashier/orders', queryParameters: {
      if (buyerId != null && buyerId > 0) 'buyerId': buyerId,
    });
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat riwayat.'}');
    final orders = (data['orders'] as List? ?? const []).whereType<Map>().map((e) => CashierOrder.fromJson(Map<String, dynamic>.from(e))).toList();
    final summary = CashierSummary.fromJson(data['summary'] as Map<String, dynamic>?);
    return (orders: orders, summary: summary);
  }

  /// Detail transaksi kasir — dipakai untuk membuka ulang struk dari Riwayat.
  Future<CashierOrderDetail?> fetchCashierOrderDetail(int orderId) async {
    try {
      final res = await dio.get<dynamic>('/api/cashier/orders/$orderId');
      final data = jsonMap(res);
      final raw = data['order'];
      if (data['ok'] != true || raw is! Map) return null;
      return CashierOrderDetail.fromJson(Map<String, dynamic>.from(raw));
    } catch (_) {
      return null;
    }
  }

  /// Buat transaksi kasir (sale.order) di Odoo lewat superapp.
  /// Mengembalikan [CheckoutResult] berisi error (bila gagal) dan saleOrderId.
  Future<CheckoutResult> createCashierOrder({
    required String deliveryCustomerName,
    required double amount,
    String? deliveryPhone,
    String? deliveryAddress,
    String? note,
    String paymentMethod = 'Tunai',
    List<CartItem> lines = const [],
    int? buyerId,
  }) async {
    try {
      final res = await dio.post<dynamic>('/api/cashier/orders', data: {
        'deliveryCustomerName': deliveryCustomerName.trim().isEmpty ? 'Umum' : deliveryCustomerName.trim(),
        'amount': amount,
        if (deliveryPhone != null && deliveryPhone.trim().isNotEmpty) 'deliveryPhone': deliveryPhone.trim(),
        if (deliveryAddress != null && deliveryAddress.trim().isNotEmpty) 'deliveryAddress': deliveryAddress.trim(),
        'note': 'Pembayaran: $paymentMethod${note != null && note.trim().isNotEmpty ? ' Â· ${note.trim()}' : ''}',
        if (lines.isNotEmpty)
          'lines': lines
              .map((line) => {
                    'odooId': line.odooId,
                    'name': line.name,
                    'qty': line.qty,
                    'priceUnit': line.effectiveSellPrice,
                  })
              .toList(),
        if (buyerId != null && buyerId > 0) 'buyerId': buyerId,
      });
      final data = jsonMap(res);
      final saleOrderId = (data['saleOrderId'] as num?)?.toInt();
      if (data['ok'] != true) return CheckoutResult(error: '${data['error'] ?? 'Transaksi gagal.'}', saleOrderId: saleOrderId);
      final bridge = data['bridge'];
      if (bridge is Map && bridge['ok'] == true) return CheckoutResult(saleOrderId: saleOrderId);
      if (bridge is Map && bridge['message'] is String) return CheckoutResult(error: bridge['message'] as String, saleOrderId: saleOrderId);
      if (data['error'] is String) return CheckoutResult(error: data['error'] as String, saleOrderId: saleOrderId);
      return CheckoutResult(saleOrderId: saleOrderId);
    } catch (e) {
      return CheckoutResult(error: errorMessage(e, 'Gagal membuat transaksi.'));
    }
  }

  // â”€â”€ QRIS InterActive (dinamis, berlaku 30 menit) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

  /// Buat invoice QRIS dinamis. Server memegang APIKEY; aplikasi tidak pernah melihat keynya.
  Future<QrisCreateResult> createQrisInvoice({required int amount, required String reference}) async {
    try {
      final res = await dio.post<dynamic>('/api/qris/create-invoice', data: {'amount': amount, 'reference': reference});
      final data = jsonMap(res);
      final q = data['qris'];
      if (data['ok'] == true && q is Map) {
        final content = '${q['content'] ?? ''}';
        final invoiceId = '${q['invoiceId'] ?? ''}';
        if (content.isEmpty || invoiceId.isEmpty) {
          return const QrisCreateResult(error: 'Respons QRIS tidak lengkap.');
        }
        return QrisCreateResult(
          data: QrisSnapshot(
            content: content,
            invoiceId: invoiceId,
            nmid: '${q['nmid'] ?? ''}',
            requestDate: '${q['requestDate'] ?? ''}',
            expiresAt: '${q['expiresAt'] ?? ''}',
            amountRupiah: (q['amount'] as num?)?.toInt() ?? amount,
            reference: reference,
          ),
        );
      }
      return QrisCreateResult(error: '${data['error'] ?? 'Gagal membuat QRIS.'}');
    } catch (e) {
      return QrisCreateResult(error: errorMessage(e, 'Gagal membuat QRIS.'));
    }
  }

  /// Cek status pembayaran. Panggil hanya atas aksi pengguna â€” jangan poll beruntun.
  Future<QrisStatusResult> checkQrisStatus({required String invoiceId, required int amount, String date = ''}) async {
    try {
      final res = await dio.post<dynamic>('/api/qris/check-status', data: {
        'invoiceId': invoiceId,
        'amount': amount,
        'date': date,
      });
      final data = jsonMap(res);
      if (data['ok'] != true) {
        return QrisStatusResult(error: '${data['error'] ?? 'Gagal mengecek status QRIS.'}');
      }
      return QrisStatusResult(
        paid: data['paid'] == true,
        methodBy: '${data['methodBy'] ?? ''}',
        customerName: '${data['customerName'] ?? ''}',
      );
    } catch (e) {
      return QrisStatusResult(error: errorMessage(e, 'Gagal mengecek status QRIS.'));
    }
  }

  // â”€â”€ Pembeli tersimpan (scoped ke akun agen) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

  Future<List<Buyer>> fetchBuyers() async {
    final res = await dio.get<dynamic>('/api/buyers');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat daftar pembeli.'}');
    return (data['buyers'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => Buyer.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  Future<Buyer> createBuyer({required String name, String? phone, String? address}) async {
    final res = await dio.post<dynamic>('/api/buyers', data: {
      'name': name.trim(),
      if (phone != null && phone.trim().isNotEmpty) 'phone': phone.trim(),
      if (address != null && address.trim().isNotEmpty) 'address': address.trim(),
    });
    final data = jsonMap(res);
    if (data['ok'] != true || data['buyer'] is! Map) {
      throw Exception('${data['error'] ?? 'Gagal menyimpan pembeli.'}');
    }
    return Buyer.fromJson(Map<String, dynamic>.from(data['buyer'] as Map));
  }

  Future<Buyer> updateBuyer(int id, {String? name, String? phone, String? address}) async {
    final res = await dio.put<dynamic>('/api/buyers/$id', data: {
      if (name != null) 'name': name.trim(),
      if (phone != null) 'phone': phone.trim(),
      if (address != null) 'address': address.trim(),
    });
    final data = jsonMap(res);
    if (data['ok'] != true || data['buyer'] is! Map) {
      throw Exception('${data['error'] ?? 'Gagal mengubah pembeli.'}');
    }
    return Buyer.fromJson(Map<String, dynamic>.from(data['buyer'] as Map));
  }

  Future<void> deleteBuyer(int id) async {
    final res = await dio.delete<dynamic>('/api/buyers/$id');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal menghapus pembeli.'}');
  }

  // ── Kontak kasir (pembeli sendiri + kontak koloni) ───────────────────────

  /// Daftar kontak yang bisa diakses user internal kasir: pembeli yang dibuat
  /// akun ini ATAU kontak di bawah partner koloninya. [query] memfilter nama,
  /// telepon, atau alamat di server.
  Future<List<KasirContact>> fetchCashierContacts({String query = ''}) async {
    final res = await dio.get<dynamic>('/api/cashier/contacts', queryParameters: {
      if (query.trim().isNotEmpty) 'q': query.trim(),
    });
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat daftar kontak.'}');
    return (data['contacts'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => KasirContact.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  Future<KasirContact> createCashierContact({
    required String name,
    String? phone,
    String? address,
    double? latitude,
    double? longitude,
  }) async {
    final hasCoords = latitude != null && longitude != null;
    final res = await dio.post<dynamic>('/api/cashier/contacts', data: {
      'name': name.trim(),
      if (phone != null && phone.trim().isNotEmpty) 'phone': phone.trim(),
      if (address != null && address.trim().isNotEmpty) 'address': address.trim(),
      if (hasCoords) 'latitude': latitude,
      if (hasCoords) 'longitude': longitude,
    });
    final data = jsonMap(res);
    if (data['ok'] != true || data['contact'] is! Map) {
      throw Exception('${data['error'] ?? 'Gagal menyimpan kontak.'}');
    }
    return KasirContact.fromJson(Map<String, dynamic>.from(data['contact'] as Map));
  }

  Future<KasirContact> updateCashierContact(
    int id, {
    String? name,
    String? phone,
    String? address,
    double? latitude,
    double? longitude,
  }) async {
    final hasCoords = latitude != null && longitude != null;
    final res = await dio.put<dynamic>('/api/cashier/contacts/$id', data: {
      if (name != null) 'name': name.trim(),
      if (phone != null) 'phone': phone.trim(),
      if (address != null) 'address': address.trim(),
      if (hasCoords) 'latitude': latitude,
      if (hasCoords) 'longitude': longitude,
    });
    final data = jsonMap(res);
    if (data['ok'] != true || data['contact'] is! Map) {
      throw Exception('${data['error'] ?? 'Gagal mengubah kontak.'}');
    }
    return KasirContact.fromJson(Map<String, dynamic>.from(data['contact'] as Map));
  }
}
