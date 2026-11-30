part of '../namlah_api.dart';

mixin NamlahApiFase2Validasi on NamlahApiContract {
  // -------------------------------------------------------------------------
  // Fase 2: validasi Ratu, jejaring, kurasi Mega, buat koloni
  // -------------------------------------------------------------------------

  /// Opsi anggota koloni — `GET /api/koloni/members/options`.
  Future<List<({int partnerId, String name, String semutId, String role})>>
  fetchKoloniMemberOptions({String? koloniCode, String? q}) async {
    try {
      final res = await dio.get<dynamic>(
        '/api/koloni/members/options',
        queryParameters: {
          if (koloniCode != null && koloniCode.trim().isNotEmpty)
            'koloniCode': koloniCode.trim(),
          if (q != null && q.trim().isNotEmpty) 'q': q.trim(),
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        throw Exception('${data['error'] ?? 'Gagal memuat anggota koloni.'}');
      return (data['options'] as List? ?? const [])
          .whereType<Map>()
          .map((e) {
            final row = Map<String, dynamic>.from(e);
            return (
              partnerId: (row['partnerId'] as num?)?.toInt() ?? 0,
              name: (row['name'] ?? '').toString(),
              semutId: (row['semutId'] ?? '').toString(),
              role: (row['role'] ?? '').toString(),
            );
          })
          .where((row) => row.partnerId > 0)
          .toList();
    } on DioException catch (e) {
      throw Exception(errorMessage(e, 'Gagal memuat anggota koloni.'));
    }
  }

  /// Role resmi — `GET /api/koloni/roles`.
  Future<List<({String code, String label, bool privileged})>>
  fetchKoloniRoles() async {
    try {
      final res = await dio.get<dynamic>('/api/koloni/roles');
      final data = jsonMap(res);
      if (data['ok'] != true)
        throw Exception('${data['error'] ?? 'Gagal memuat daftar role.'}');
      return (data['roles'] as List? ?? const [])
          .whereType<Map>()
          .map((e) {
            final row = Map<String, dynamic>.from(e);
            return (
              code: (row['code'] ?? '').toString(),
              label: (row['label'] ?? row['code'] ?? '').toString(),
              privileged: row['privileged'] == true,
            );
          })
          .where((row) => row.code.isNotEmpty)
          .toList();
    } on DioException catch (e) {
      throw Exception(errorMessage(e, 'Gagal memuat daftar role.'));
    }
  }

  /// Undang anggota koloni — `POST /api/koloni/invite-member`.
  Future<({bool ok, String? error, int? partnerId})> inviteKoloniMember({
    required String koloniCode,
    required String email,
    required String name,
    required String roleCode,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/koloni/invite-member',
        data: {
          'koloniCode': koloniCode,
          'email': email,
          'name': name,
          'roleCode': roleCode,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return (
          ok: false,
          error: (data['error'] ?? 'Undangan gagal dikirim.').toString(),
          partnerId: null,
        );
      final member = data['member'];
      return (
        ok: true,
        error: null,
        partnerId: member is Map
            ? (member['partnerId'] as num?)?.toInt()
            : (data['partnerId'] as num?)?.toInt(),
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Undangan anggota gagal dikirim.'),
        partnerId: null,
      );
    }
  }

  /// Ubah role anggota koloni — `POST /api/koloni/members/<membershipId>/role`.
  Future<({bool ok, String? error})> setKoloniMemberRole(
    int membershipId, {
    required String roleCode,
    String? koloniCode,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/koloni/members/$membershipId/role',
        data: {
          'roleCode': roleCode,
          if (koloniCode != null) 'koloniCode': koloniCode,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return (
          ok: false,
          error: (data['error'] ?? 'Gagal mengubah role.').toString(),
        );
      return (ok: true, error: null);
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Gagal mengubah role anggota.'),
      );
    }
  }

  /// Keluarkan anggota koloni — `POST /api/koloni/members/<membershipId>/remove`.
  Future<({bool ok, String? error})> removeKoloniMember(
    int membershipId, {
    String? koloniCode,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/koloni/members/$membershipId/remove',
        data: {if (koloniCode != null) 'koloniCode': koloniCode},
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return (
          ok: false,
          error: (data['error'] ?? 'Gagal menghapus anggota.').toString(),
        );
      return (ok: true, error: null);
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Gagal menghapus anggota koloni.'),
      );
    }
  }

  /// Submission milik saya (surveyor/UMKM) — `GET /api/products/submissions?scope=mine`.
  Future<List<ProductSubmission>> fetchMySubmissions() async {
    final res = await dio.get<dynamic>(
      '/api/products/submissions',
      queryParameters: {'scope': 'mine'},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Daftar submission tidak dapat dibuka.');
    return (data['submissions'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => ProductSubmission.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  /// Cari produk di database berdasarkan barcode — `GET /api/products/lookup`.
  /// Dipakai Survey: barcode dikenal → nama produk diisi otomatis.
  Future<({bool found, String name, int productId, double price})>
  lookupProduct(String barcode) async {
    final res = await dio.get<dynamic>(
      '/api/products/lookup',
      queryParameters: {'barcode': barcode.trim()},
    );
    final data = jsonMap(res);
    return (
      found: data['found'] == true,
      name: (data['name'] ?? '').toString(),
      productId: (data['productId'] as num?)?.toInt() ?? 0,
      price: (data['price'] as num?)?.toDouble() ?? 0.0,
    );
  }

  /// Ajukan produk hasil survey ke koloni — `POST /api/products/submissions`.
  /// Target UMKM wajib: [storePartnerId] = id partner toko UMKM di koloni.
  Future<({bool ok, String? error, int? id})> submitProductSurvey({
    required String name,
    required double price,
    required int storePartnerId,
    String barcode = '',
    String sku = '',
    String category = '',
    String uom = 'Unit',
    String notes = '',
    String? image,
    String kind = 'survey',
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/products/submissions',
        data: {
          'name': name.trim(),
          'price': price,
          'kind': kind,
          'storePartnerId': storePartnerId,
          if (barcode.trim().isNotEmpty) 'barcode': barcode.trim(),
          if (sku.trim().isNotEmpty) 'sku': sku.trim(),
          if (category.trim().isNotEmpty) 'category': category.trim(),
          'uom': uom.trim().isEmpty ? 'Unit' : uom.trim(),
          if (notes.trim().isNotEmpty) 'notes': notes.trim(),
          if (image != null && image.isNotEmpty) 'image': image,
        },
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
        error: errorMessage(e, 'Submission gagal dikirim.'),
        id: null,
      );
    }
  }

  /// Ajukan produk jastip (harga MR DIY / toko luar) dari survey lapangan.
  /// Ratu memvalidasi lewat alur Validasi Produk; setelah terbit tampil di
  /// scope='jastip' (Katalog Jastip).
  Future<({bool ok, String? error, int? id})> submitJastip({
    required String name,
    required double price,
    String category = '',
    String notes = '',
    String store = 'MR DIY',
    String barcode = '',
    String? image,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/products/submissions',
        data: {
          'name': name.trim(),
          'price': price,
          'kind': 'jastip',
          'category': category.trim(),
          'uom': 'Unit',
          'barcode': barcode.trim(),
          'notes': 'Toko asal: $store. ${notes.trim()}'.trim(),
          if (image != null && image.isNotEmpty) 'image': image,
        },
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
        error: errorMessage(e, 'Submission gagal dikirim.'),
        id: null,
      );
    }
  }

  /// Ajukan barang bekas (jual/gratis/pinjam) ke antrean validasi Ratu.
  /// [tawaran] = jual | gratis | pinjam. Untuk `pinjam`, [deposit] = 0 berarti
  /// tanpa biaya/jaminan, [dueDate] = YYYY-MM-DD (opsional, fallback ke kuota hari).
  Future<({bool ok, String? error, int? id})> submitUsedGoods({
    required String name,
    required double price,
    String tawaran = 'jual',
    double deposit = 0,
    String? dueDate,
    String condition = 'Baik',
    String category = '',
    String notes = '',
    String? image,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/products/submissions',
        data: {
          'name': name.trim(),
          'price': tawaran == 'gratis' ? 0 : price,
          'kind': 'usedgoods',
          'tawaran': tawaran,
          if (tawaran == 'pinjam') 'deposit': deposit,
          if (tawaran == 'pinjam' && dueDate != null && dueDate.isNotEmpty)
            'dueDate': dueDate,
          'category': category.trim(),
          'uom': 'Unit',
          'notes': 'Kondisi: ${condition.trim()}. ${notes.trim()}'.trim(),
          if (image != null && image.isNotEmpty) 'image': image,
        },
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
        error: errorMessage(e, 'Gagal mengajukan barang bekas.'),
        id: null,
      );
    }
  }

  /// Antrean validasi Ratu — `GET /api/products/submissions?scope=queue`.
  Future<List<ProductSubmission>> fetchSubmissionQueue({
    String status = 'pending',
  }) async {
    final res = await dio.get<dynamic>(
      '/api/products/submissions',
      queryParameters: {'scope': 'queue', 'status': status},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Antrean tidak dapat dibuka.');
    return (data['submissions'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => ProductSubmission.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  /// Terbitkan/Tolak submission — `PATCH /api/products/submissions/:id`.
  Future<({bool ok, String? error})> patchSubmission(
    int id,
    String action, {
    String? reason,
    Map<String, dynamic>? edits,
  }) async {
    try {
      final data = <String, dynamic>{
        'action': action,
        if (reason != null) 'reason': reason,
        ...?edits,
      };
      final res = await dio.patch<dynamic>(
        '/api/products/submissions/$id',
        data: data,
      );
      final body = jsonMap(res);
      return (ok: body['ok'] == true, error: body['error'] as String?);
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Validasi gagal.'));
    }
  }

  /// Jejaring koloni — `GET /api/koloni/network`.
  Future<({List<KoloniNetworkNode> network, List<KoloniLinkRow> links})>
  fetchNetwork() async {
    final res = await dio.get<dynamic>('/api/koloni/network');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Jejaring tidak dapat dibuka.');
    return (
      network: (data['network'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => KoloniNetworkNode.fromJson(Map<String, dynamic>.from(e)))
          .toList(),
      links: (data['links'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => KoloniLinkRow.fromJson(Map<String, dynamic>.from(e)))
          .toList(),
    );
  }

  /// Ajukan keterkaitan — `POST /api/koloni/network`.
  Future<({bool ok, String? error})> proposeLink({
    required String toKoloniCode,
    String message = '',
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/koloni/network',
        data: {'to': toKoloniCode, 'message': message},
      );
      final data = jsonMap(res);
      return (ok: data['ok'] == true, error: data['error'] as String?);
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Pengajuan link gagal.'));
    }
  }

  /// Putuskan pengajuan jejaring koloni — `PATCH /api/koloni/network/<linkId>`.
  Future<({bool ok, String? error})> reviewKoloniLink(
    int linkId,
    String action, {
    String? message,
  }) async {
    try {
      final res = await dio.patch<dynamic>(
        '/api/koloni/network/$linkId',
        data: {'action': action, if (message != null) 'reason': message},
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return (
          ok: false,
          error: (data['error'] ?? 'Keputusan gagal.').toString(),
        );
      return (ok: true, error: null);
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Keputusan jejaring gagal.'));
    }
  }

  /// Kandidat kurasi Mega — `GET /api/koloni/mega-picks`.
  Future<List<MegaCandidate>> fetchMegaCandidates() async {
    final res = await dio.get<dynamic>('/api/koloni/mega-picks');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Kurasi Mega tidak tersedia.');
    return (data['candidates'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => MegaCandidate.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  /// Toggle kurasi Mega — `POST /api/koloni/mega-picks`.
  Future<({bool ok, String? error})> toggleMegaPick(
    int submissionId,
    bool active,
  ) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/koloni/mega-picks',
        data: {'submissionId': submissionId, 'active': active},
      );
      final data = jsonMap(res);
      return (ok: data['ok'] == true, error: data['error'] as String?);
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Kurasi gagal.'));
    }
  }

  /// Buat koloni baru — `POST /api/koloni/create` (founder → Ratu otomatis).
  /// ADR-002 D5: `POST /api/koloni/create` mengembalikan status pengajuan.
  /// Tidak ada auto-login/auto-approve; role Ratu aktif setelah validasi admin.
  Future<
    ({
      bool ok,
      String? error,
      String? portalLogin,
      String? semutId,
      String? koloniCode,
      String? status,
      bool approvalRequired,
      int? membershipId,
      int? departmentId,
      String? message,
    })
  >
  createKoloni({
    required String founderName,
    required String founderPhone,
    required String koloniName,
    required String kecamatan,
    required String password,
    String? founderEmail,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/koloni/create',
        data: {
          'founderName': founderName,
          'founderPhone': founderPhone,
          if (founderEmail != null && founderEmail.trim().isNotEmpty)
            'founderEmail': founderEmail.trim(),
          'koloniName': koloniName,
          'kecamatan': kecamatan,
          'password': password,
        },
      );
      final data = jsonMap(res);
      return (
        ok: data['ok'] == true,
        error: data['error'] as String?,
        portalLogin:
            (data['portalLogin'] ?? data['founderLogin'] ?? data['login'])
                as String?,
        semutId: data['semutId'] as String?,
        koloniCode: data['koloniCode'] as String?,
        status: data['status'] as String?,
        approvalRequired: data['approvalRequired'] == true,
        membershipId: (data['membershipId'] as num?)?.toInt(),
        departmentId: (data['departmentId'] as num?)?.toInt(),
        message: data['message'] as String?,
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Pembuatan koloni gagal.'),
        portalLogin: null,
        semutId: null,
        koloniCode: null,
        status: null,
        approvalRequired: false,
        membershipId: null,
        departmentId: null,
        message: null,
      );
    }
  }
}
