part of '../namlah_api.dart';

mixin NamlahApiCheckoutWallet on NamlahApiContract {
  Future<Map<String, dynamic>> checkoutGuest({
    required List<Map<String, dynamic>> items,
    required String fulfillment,
    required String shipName,
    required String shipPhone,
    required String shipAddress,
    String? note,
    required String clientRef,
    String? guestName,
    String? guestPhone,
    String? guestAddress,
    String paymentMethod = 'cod',
  }) async {
    final res = await dio.post<dynamic>('/api/checkout', data: {
      'items': items,
      'fulfillment': fulfillment,
      'shipName': shipName,
      'shipPhone': shipPhone,
      'shipAddress': shipAddress,
      if (note != null && note.trim().isNotEmpty) 'note': note.trim(),
      'clientRef': clientRef,
      'paymentMethod': paymentMethod,
      if (guestName != null && guestName.trim().isNotEmpty) 'newCustomerName': guestName.trim(),
      if (guestPhone != null && guestPhone.trim().isNotEmpty) 'newCustomerPhone': guestPhone.trim(),
      if (guestAddress != null && guestAddress.trim().isNotEmpty) 'newCustomerAddress': guestAddress.trim(),
    });
    return jsonMap(res);
  }

  // -------------------------------------------------------------------------
  // Kartu identitas digital Semut (/api/identity/*)
  // -------------------------------------------------------------------------

  /// Kartu identitas milik sesi aktif — `GET /api/identity/card`.
  /// Data penuh (biodata + saldo) hanya dikembalikan backend untuk pemilik.
  Future<IdentityCardInfo> fetchIdentityCard() async {
    final res = await dio.get<dynamic>('/api/identity/card');
    final data = jsonMap(res);
    final card = data['card'];
    return IdentityCardInfo.fromJson(
        card is Map ? Map<String, dynamic>.from(card) : <String, dynamic>{});
  }

  /// Verifikasi kartu orang lain — `GET /api/identity/scan/<kode>`.
  /// Tier akses ditentukan backend; jangan mengasumsikan field tersedia.
  Future<IdentityCardInfo> scanIdentityCard(String code) async {
    final res = await dio.get<dynamic>(
        '/api/identity/scan/${Uri.encodeComponent(code.trim().toLowerCase())}');
    final data = jsonMap(res);
    final card = data['card'];
    return IdentityCardInfo.fromJson(
        card is Map ? Map<String, dynamic>.from(card) : <String, dynamic>{});
  }

  // -------------------------------------------------------------------------
  // E-Wallet pribadi (modul loyalty Odoo, program_type=ewallet)
  // -------------------------------------------------------------------------

  /// Saldo + info kartu eWallet saya - `GET /api/wallet` (kartu dibuat otomatis bila belum ada).
  Future<WalletInfo> fetchWallet() async {
    final res = await dio.get<dynamic>('/api/wallet');
    final data = jsonMap(res);
    final wallet = data['wallet'];
    return WalletInfo.fromJson({
      ...?(wallet is Map ? Map<String, dynamic>.from(wallet) : null),
      'canApprove': data['canApprove'] == true,
    });
  }

  /// Mutasi saldo - `GET /api/wallet/history`.
  Future<List<WalletHistoryItem>> fetchWalletHistory({int limit = 50}) async {
    final res = await dio.get<dynamic>('/api/wallet/history', queryParameters: {'limit': limit});
    final data = jsonMap(res);
    return (data['history'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => WalletHistoryItem.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  /// Ajukan top-up - `POST /api/wallet/topup`. Menunggu persetujuan kasir/agen/Ratu/admin.
  Future<({bool ok, String? error, TopupRequest? topup})> requestTopup({required double amount, String? note}) async {
    try {
      final res = await dio.post<dynamic>('/api/wallet/topup', data: {
        'amount': amount,
        if (note != null && note.trim().isNotEmpty) 'note': note.trim(),
      });
      final data = jsonMap(res);
      if (data['ok'] == true) {
        return (ok: true, error: null, topup: TopupRequest.fromJson(Map<String, dynamic>.from(data['topup'] as Map)));
      }
      return (ok: false, error: '${data['error'] ?? 'Top-up gagal.'}', topup: null);
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Top-up gagal karena gangguan koneksi.'), topup: null);
    }
  }

  /// Daftar permintaan top-up - scope `mine` (permintaan saya) atau `queue`
  /// (antrean persetujuan koloni; role kasir/agen/ratu/admin).
  Future<List<TopupRequest>> fetchTopups({String scope = 'mine'}) async {
    final res = await dio.get<dynamic>('/api/wallet/topups', queryParameters: {'scope': scope});
    final data = jsonMap(res);
    return (data['items'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => TopupRequest.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  Future<({bool ok, String? error})> approveTopup(int id) async {
    try {
      final res = await dio.post<dynamic>('/api/wallet/topups/$id/approve');
      final data = jsonMap(res);
      return (ok: data['ok'] == true, error: data['ok'] == true ? null : '${data['error'] ?? 'Gagal menyetujui.'}');
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Gagal menyetujui top-up.'));
    }
  }

  Future<({bool ok, String? error})> rejectTopup(int id, {String? reason}) async {
    try {
      final res = await dio.post<dynamic>('/api/wallet/topups/$id/reject', data: {
        if (reason != null && reason.trim().isNotEmpty) 'reason': reason.trim(),
      });
      final data = jsonMap(res);
      return (ok: data['ok'] == true, error: data['ok'] == true ? null : '${data['error'] ?? 'Gagal menolak.'}');
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Gagal menolak top-up.'));
    }
  }
}
