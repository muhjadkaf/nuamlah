part of '../namlah_api.dart';

mixin NamlahApiChatterTrace on NamlahApiContract {
  // ─── Chatter per-record (mail.message) ───────────────────────

  /// Daftar pesan chatter record — `GET /api/messages/<model>/<res_id>`.
  Future<List<ChatterMessage>> fetchChatterMessages({
    required String model,
    required int resId,
  }) async {
    final res = await dio.get<dynamic>('/api/messages/$model/$resId');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Chatter gagal dimuat.'}');
    return (data['messages'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => ChatterMessage.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  /// Kirim pesan ke chatter record — `POST /api/messages/<model>/<res_id>`.
  Future<({bool ok, String? error, int? id})> postChatterMessage({
    required String model,
    required int resId,
    required String body,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/messages/$model/$resId',
        data: {'body': body},
      );
      final data = jsonMap(res);
      return (
        ok: data['ok'] == true,
        error: data['error'] as String?,
        id: (data['id'] as num?)?.toInt(),
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Pesan gagal terkirim.'),
        id: null,
      );
    }
  }

  /// Pindahkan submission terbit antar koloni/kind/kategori — `POST /api/products/move`.
  /// `koloniCode`: 'global' → lepas dari koloni; kode koloni → set; null → tidak diubah.
  /// `kind`: jastip | koloni | usedgoods | survey | umkm; null/kosong → tidak diubah.
  Future<({bool ok, String? error, int moved, int failedCount})> moveProducts({
    required List<int> submissionIds,
    String? koloniCode,
    String? categoryPath,
    String? kind,
  }) async {
    try {
      final data = <String, dynamic>{'ids': submissionIds};
      if (koloniCode != null) data['koloniCode'] = koloniCode;
      if (categoryPath != null && categoryPath.trim().isNotEmpty)
        data['categoryPath'] = categoryPath.trim();
      if (kind != null && kind.trim().isNotEmpty)
        data['kind'] = kind.trim().toLowerCase();
      final res = await dio.post<dynamic>('/api/products/move', data: data);
      final body = jsonMap(res);
      if (body['ok'] != true) {
        return (
          ok: false,
          error: '${body['error'] ?? 'Gagal memindahkan produk.'}',
          moved: 0,
          failedCount: 0,
        );
      }
      return (
        ok: true,
        error: null,
        moved: (body['moved'] as num?)?.toInt() ?? 0,
        failedCount: (body['failed'] as List?)?.length ?? 0,
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Produk gagal dipindahkan.'),
        moved: 0,
        failedCount: 0,
      );
    }
  }

  Future<void> clearCart() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(NamlahApi._cartKey);
  }

  // -------------------------------------------------------------------------
  // Authenticator (TOTP 2FA) khusus Ratu/Admin
  // -------------------------------------------------------------------------

  /// Status 2FA akun saya — `GET /api/admin/authenticator/status` (ratu/admin).
  Future<({bool enabled, String login, bool setupPending})>
  fetchAuthenticatorStatus() async {
    final res = await dio.get<dynamic>('/api/admin/authenticator/status');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(
        '${data['error'] ?? 'Gagal memuat status authenticator.'}',
      );
    return (
      enabled: data['enabled'] == true,
      login: '${data['login'] ?? ''}',
      setupPending: data['setupPending'] == true,
    );
  }

  /// Aktifkan 2FA mode standalone — `POST /api/admin/authenticator/activate`.
  /// Tanpa aplikasi authenticator eksternal; sesi web = faktor kedua.
  Future<({bool ok, String? error})> activateAuthenticator() async {
    try {
      final res = await dio.post<dynamic>('/api/admin/authenticator/activate');
      final data = jsonMap(res);
      if (data['ok'] == true) return (ok: true, error: null);
      return (
        ok: false,
        error: '${data['error'] ?? 'Gagal mengaktifkan 2FA.'}',
      );
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Gagal mengaktifkan 2FA.'));
    }
  }

  /// Kode TOTP aktif milik saya — `GET /api/admin/authenticator/code`.
  /// `secondsRemaining` dihitung server (sisa detik jendela 30 dtk).
  Future<
    ({bool ok, String? error, String code, int period, int secondsRemaining})
  >
  fetchAuthenticatorCode() async {
    try {
      final res = await dio.get<dynamic>('/api/admin/authenticator/code');
      final data = jsonMap(res);
      if (data['ok'] != true) {
        return (
          ok: false,
          error: '${data['error'] ?? 'Gagal memuat kode.'}',
          code: '',
          period: 30,
          secondsRemaining: 0,
        );
      }
      return (
        ok: true,
        error: null,
        code: '${data['code'] ?? ''}',
        period: (data['period'] as num?)?.toInt() ?? 30,
        secondsRemaining: (data['secondsRemaining'] as num?)?.toInt() ?? 0,
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Gagal memuat kode.'),
        code: '',
        period: 30,
        secondsRemaining: 0,
      );
    }
  }

  /// Mulai setup 2FA — `POST /api/admin/authenticator/setup`.
  /// Server membuat secret + QR (belum aktif sampai kode diverifikasi).
  Future<
    ({
      bool ok,
      String? error,
      String secret,
      String otpauthUrl,
      String qrPngBase64,
    })
  >
  setupAuthenticator() async {
    try {
      final res = await dio.post<dynamic>('/api/admin/authenticator/setup');
      final data = jsonMap(res);
      return (
        ok: data['ok'] == true,
        error: data['error'] as String?,
        secret: '${data['secret'] ?? ''}',
        otpauthUrl: '${data['otpauthUrl'] ?? ''}',
        qrPngBase64: '${data['qrPngBase64'] ?? ''}',
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Gagal membuat setup authenticator.'),
        secret: '',
        otpauthUrl: '',
        qrPngBase64: '',
      );
    }
  }

  /// Verifikasi kode & aktifkan 2FA — `POST /api/admin/authenticator/enable`.
  Future<({bool ok, String? error})> enableAuthenticator(String code) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/admin/authenticator/enable',
        data: {'code': code.trim()},
      );
      final data = jsonMap(res);
      if (data['ok'] == true) return (ok: true, error: null);
      return (
        ok: false,
        error: '${data['error'] ?? 'Gagal mengaktifkan 2FA.'}',
      );
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Gagal mengaktifkan 2FA.'));
    }
  }

  /// Nonaktifkan 2FA (kode dari authenticator wajib) — `POST /api/admin/authenticator/disable`.
  Future<({bool ok, String? error})> disableAuthenticator(String code) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/admin/authenticator/disable',
        data: {'code': code.trim()},
      );
      final data = jsonMap(res);
      if (data['ok'] == true) return (ok: true, error: null);
      return (
        ok: false,
        error: '${data['error'] ?? 'Gagal menonaktifkan 2FA.'}',
      );
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Gagal menonaktifkan 2FA.'));
    }
  }
  // ------------------------------------------------------------------
  // QR Namlah — Admin Institute only (`/api/qr*`, backend: namlah_qr)
  // ------------------------------------------------------------------

  /// Daftar QR (Admin Institute). Filter opsional; pencarian `q` mencocokkan nama/kode/judul/deskripsi.
  Future<({List<Map<String, dynamic>> items, int total})> fetchQrCodes({
    String? q,
    int? categoryId,
    String? kind,
    String? status,
    int limit = 500,
    int offset = 0,
  }) async {
    final params = <String, dynamic>{'limit': limit, 'offset': offset};
    if (q != null && q.trim().isNotEmpty) params['q'] = q.trim();
    if (categoryId != null && categoryId > 0) params['category'] = categoryId;
    if (kind != null && kind.isNotEmpty) params['kind'] = kind;
    if (status != null && status.isNotEmpty) params['status'] = status;
    final res = await dio.get<dynamic>('/api/qr', queryParameters: params);
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Daftar QR gagal dimuat.'}');
    final items = (data['items'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
    return (
      items: items,
      total: (data['total'] as num?)?.toInt() ?? items.length,
    );
  }

  /// Buat QR baru. Return item tersimpan; lempar Exception bila gagal.
  Future<Map<String, dynamic>> createQrCode(Map<String, dynamic> body) async {
    final res = await dio.post<dynamic>('/api/qr', data: body);
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal membuat QR.'}');
    return Map<String, dynamic>.from(data['item'] as Map);
  }

  /// Perbarui sebagian field QR (partial update).
  Future<Map<String, dynamic>> updateQrCode(
    int id,
    Map<String, dynamic> body,
  ) async {
    final res = await dio.patch<dynamic>('/api/qr/$id', data: body);
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal menyimpan QR.'}');
    return Map<String, dynamic>.from(data['item'] as Map);
  }

  Future<bool> deleteQrCode(int id) async {
    final res = await dio.delete<dynamic>('/api/qr/$id');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal menghapus QR.'}');
    return true;
  }

  Future<List<Map<String, dynamic>>> fetchQrCategories() async {
    final res = await dio.get<dynamic>('/api/qr/categories');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Kategori QR gagal dimuat.'}');
    return (data['items'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
  }

  Future<Map<String, dynamic>> createQrCategory(
    Map<String, dynamic> body,
  ) async {
    final res = await dio.post<dynamic>('/api/qr/categories', data: body);
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal membuat kategori.'}');
    return Map<String, dynamic>.from(data['item'] as Map);
  }

  Future<Map<String, dynamic>> updateQrCategory(
    int id,
    Map<String, dynamic> body,
  ) async {
    final res = await dio.patch<dynamic>('/api/qr/categories/$id', data: body);
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal menyimpan kategori.'}');
    return Map<String, dynamic>.from(data['item'] as Map);
  }

  Future<bool> deleteQrCategory(int id) async {
    final res = await dio.delete<dynamic>('/api/qr/categories/$id');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal menghapus kategori.'}');
    return true;
  }

  // ------------------------------------------------------------------
  // QR Namlah — resolver / manajemen terpadu (semua peran untuk resolve)
  // ------------------------------------------------------------------

  /// Resolver scan terpadu — `GET /api/qr/resolve?code=<urlEncoded>`.
  ///
  /// Body dikembalikan apa adanya: backend mengirim `ok:false` untuk QR tidak
  /// ditemukan/dicabut. Hanya error HTTP/koneksi yang dilempar (DioException).
  Future<Map<String, dynamic>> resolveQrCode(String raw) async {
    final res = await dio.get<dynamic>(
      '/api/qr/resolve?code=${Uri.encodeComponent(raw.trim())}',
    );
    return jsonMap(res);
  }

  /// Transaksi pemilik QR — `GET /api/qr/<id>/transactions?limit=<limit>`.
  /// Backend membatasi payload ke tier `ops|owner|admin`.
  Future<Map<String, dynamic>> fetchQrTransactions(
    int id, {
    int limit = 5,
  }) async {
    final res = await dio.get<dynamic>(
      '/api/qr/$id/transactions',
      queryParameters: {'limit': limit},
    );
    final data = jsonMap(res);
    if (data['ok'] == false) {
      throw Exception('${data['error'] ?? 'Transaksi QR gagal dimuat.'}');
    }
    final payload = data['data'] is Map
        ? Map<String, dynamic>.from(data['data'] as Map)
        : data;
    final items = (payload['items'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
    return {
      'items': items,
      'total': (payload['total'] as num?)?.toInt() ?? items.length,
    };
  }

  /// Cabut QR secara permanen — `POST /api/qr/<id>/revoke` (admin).
  /// Return `{item: ...}` berisi QR yang sudah dicabut; tidak ada route aktifkan.
  Future<Map<String, dynamic>> revokeQrCode(int id) async {
    try {
      final res = await dio.post<dynamic>('/api/qr/$id/revoke');
      final data = jsonMap(res);
      if (data['ok'] != true) {
        throw Exception('${data['error'] ?? 'Gagal mencabut QR.'}');
      }
      final payload = data['data'] is Map
          ? Map<String, dynamic>.from(data['data'] as Map)
          : data;
      final item = payload['item'];
      return {
        'item': item is Map
            ? Map<String, dynamic>.from(item)
            : <String, dynamic>{},
      };
    } on DioException catch (e) {
      const alreadyRevoked = 'QR ini sudah dicabut permanen.';
      if (e.response?.statusCode == 409) {
        final body = e.response?.data;
        final hasBackendMessage =
            body is Map &&
            body['error'] is String &&
            (body['error'] as String).trim().isNotEmpty;
        // Pesan backend (mis. "sudah dicabut permanen") diprioritaskan;
        // fallback ramah hanya dipakai bila body error tidak ada.
        throw Exception(
          hasBackendMessage ? errorMessage(e, alreadyRevoked) : alreadyRevoked,
        );
      }
      throw Exception(errorMessage(e, 'Gagal mencabut QR.'));
    }
  }

  /// Cari QR identity berdasarkan Semut-ID — `GET /api/qr/identity/lookup?semutId=...`.
  /// Body dikembalikan apa adanya agar UI bisa menangani QR belum terdaftar.
  Future<Map<String, dynamic>> lookupIdentityQr(String semutId) async {
    final res = await dio.get<dynamic>(
      '/api/qr/identity/lookup',
      queryParameters: {'semutId': semutId.trim()},
    );
    return jsonMap(res);
  }

  /// Ekspor seluruh registry QR — `GET /api/qr/export?format=csv|json` (admin).
  /// Backend mengembalikan `{ok:true, filename, mime, content}` utuh.
  Future<Map<String, dynamic>> exportQrRegistry(String format) async {
    final normalized = format.trim().toLowerCase();
    final res = await dio.get<dynamic>(
      '/api/qr/export',
      queryParameters: {'format': normalized.isEmpty ? 'csv' : normalized},
    );
    return jsonMap(res);
  }

  // ------------------------------------------------------------------
  // QR Trace — serial produk (`/api/trace/*`, backend: namlah_qr_trace)
  // ------------------------------------------------------------------

  Future<Map<String, dynamic>> fetchTraceSummary() async {
    final res = await dio.get<dynamic>('/api/trace/summary');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Ringkasan gagal dimuat.'}');
    return Map<String, dynamic>.from(data);
  }

  Future<List<Map<String, dynamic>>> fetchTraceBatches({
    String? q,
    String? status,
    int? factoryId,
    int? productId,
  }) async {
    final params = <String, dynamic>{};
    if (q != null && q.trim().isNotEmpty) params['q'] = q.trim();
    if (status != null && status.isNotEmpty) params['status'] = status;
    if (factoryId != null && factoryId > 0) params['factory_id'] = factoryId;
    if (productId != null && productId > 0) params['product_id'] = productId;
    final res = await dio.get<dynamic>(
      '/api/trace/batches',
      queryParameters: params,
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Daftar batch gagal dimuat.'}');
    return (data['items'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
  }

  Future<Map<String, dynamic>> createTraceBatch(
    Map<String, dynamic> body,
  ) async {
    final res = await dio.post<dynamic>('/api/trace/batches', data: body);
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal membuat batch.'}');
    return Map<String, dynamic>.from(data['item'] as Map);
  }

  Future<Map<String, dynamic>> fetchTraceBatch(int id) async {
    final res = await dio.get<dynamic>('/api/trace/batches/$id');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Detail batch gagal dimuat.'}');
    return Map<String, dynamic>.from(data['item'] as Map);
  }

  Future<Map<String, dynamic>> updateTraceBatch(
    int id,
    Map<String, dynamic> body,
  ) async {
    final res = await dio.patch<dynamic>('/api/trace/batches/$id', data: body);
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Batch gagal disimpan.'}');
    return Map<String, dynamic>.from(data['item'] as Map);
  }

  Future<Map<String, dynamic>> generateTraceSerials(
    int batchId,
    int qty,
  ) async {
    final res = await dio.post<dynamic>(
      '/api/trace/batches/$batchId/generate',
      data: {'qty': qty},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal membuat serial.'}');
    return {
      'generated': data['generated'],
      'sampleSerial': data['sampleSerial'],
      'lastSerial': data['lastSerial'],
      'item': data['item'],
    };
  }

  Future<Map<String, dynamic>> createTraceCarton(List<int> unitIds) async {
    final res = await dio.post<dynamic>(
      '/api/trace/cartons',
      data: {'unitIds': unitIds},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal membuat kardus.'}');
    return Map<String, dynamic>.from(data['item'] as Map);
  }

  Future<Map<String, dynamic>> fetchTraceCarton(int id) async {
    final res = await dio.get<dynamic>('/api/trace/cartons/$id');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Detail kardus gagal dimuat.'}');
    return Map<String, dynamic>.from(data['item'] as Map);
  }

  /// Scan kode (serial unit ATAU kode kardus) — `POST /api/trace/lookup`.
  Future<Map<String, dynamic>> traceLookup(String code) async {
    final res = await dio.post<dynamic>(
      '/api/trace/lookup',
      data: {'code': code.trim()},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Kode tidak ditemukan.'}');
    return Map<String, dynamic>.from(data);
  }

  /// Scan-to-transfer — `POST /api/trace/transfer`.
  Future<Map<String, dynamic>> traceTransfer({
    required String code,
    required String toKind,
    int? toPartnerId,
    int? toCompanyId,
    String? location,
    String? note,
    String? status,
  }) async {
    final res = await dio.post<dynamic>(
      '/api/trace/transfer',
      data: {
        'code': code.trim(),
        'toKind': toKind,
        if (toPartnerId != null) 'toPartnerId': toPartnerId,
        if (toCompanyId != null) 'toCompanyId': toCompanyId,
        if (location != null && location.trim().isNotEmpty)
          'location': location.trim(),
        if (note != null && note.trim().isNotEmpty) 'note': note.trim(),
        if (status != null && status.trim().isNotEmpty) 'status': status.trim(),
      },
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Transfer gagal.'}');
    return Map<String, dynamic>.from(data);
  }

  Future<({List<Map<String, dynamic>> items, int total})> fetchTraceUnits({
    String? q,
    String? status,
    int? batchId,
    int? factoryId,
    int? productId,
    String? ownerKind,
    String? expiry,
    int limit = 100,
    int offset = 0,
  }) async {
    final params = <String, dynamic>{'limit': limit, 'offset': offset};
    if (q != null && q.trim().isNotEmpty) params['q'] = q.trim();
    if (status != null && status.isNotEmpty) params['status'] = status;
    if (batchId != null && batchId > 0) params['batch_id'] = batchId;
    if (factoryId != null && factoryId > 0) params['factory_id'] = factoryId;
    if (productId != null && productId > 0) params['product_id'] = productId;
    if (ownerKind != null && ownerKind.isNotEmpty)
      params['owner_kind'] = ownerKind;
    if (expiry != null && expiry.isNotEmpty) params['expiry'] = expiry;
    final res = await dio.get<dynamic>(
      '/api/trace/units',
      queryParameters: params,
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Daftar serial gagal dimuat.'}');
    final items = (data['items'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
    return (
      items: items,
      total: (data['total'] as num?)?.toInt() ?? items.length,
    );
  }

  Future<Map<String, dynamic>> fetchTraceUnit(String serial) async {
    final res = await dio.get<dynamic>(
      '/api/trace/units/${Uri.encodeComponent(serial.trim().toUpperCase())}',
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Serial tidak ditemukan.'}');
    return Map<String, dynamic>.from(data['item'] as Map);
  }

  Future<Map<String, dynamic>> updateTraceUnit(
    String serial,
    Map<String, dynamic> body,
  ) async {
    final res = await dio.patch<dynamic>(
      '/api/trace/units/${Uri.encodeComponent(serial.trim().toUpperCase())}',
      data: body,
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Serial gagal disimpan.'}');
    return Map<String, dynamic>.from(data['item'] as Map);
  }

  Future<int> traceBulkEdit({
    required Map<String, dynamic> filters,
    required Map<String, dynamic> set,
  }) async {
    final res = await dio.post<dynamic>(
      '/api/trace/units/bulk-edit',
      data: {'filters': filters, 'set': set},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Bulk edit gagal.'}');
    return (data['updated'] as num?)?.toInt() ?? 0;
  }

  Future<List<Map<String, dynamic>>> tracePartners(String q) async {
    final res = await dio.get<dynamic>(
      '/api/trace/partners',
      queryParameters: {'q': q.trim()},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal mencari mitra.'}');
    return (data['items'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
  }

  Future<Map<String, dynamic>> seedTraceDemo({
    String factoryCode = 'KALI',
    int qty = 24,
  }) async {
    final res = await dio.post<dynamic>(
      '/api/trace/seed-demo',
      data: {'factoryCode': factoryCode, 'qty': qty},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Seed demo gagal.'}');
    return Map<String, dynamic>.from(data);
  }
}
