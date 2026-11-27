part of '../namlah_api.dart';

mixin NamlahApiFase1Parity on NamlahApiContract {
  // -------------------------------------------------------------------------
  // Fase 1 parity (mirror docs/FIGMA_PARITY_SPEC.md)
  // -------------------------------------------------------------------------

  /// Profil anggota — `GET /api/account/profile`.
  Future<Profile?> fetchProfile() async {
    try {
      final res = await dio.get<dynamic>('/api/account/profile');
      final data = jsonMap(res);
      if (data['ok'] != true || data['profile'] is! Map) return null;
      return Profile.fromJson(
        Map<String, dynamic>.from(data['profile'] as Map),
      );
    } catch (_) {
      return null;
    }
  }

  /// Update profil — `PATCH /api/account/profile`.
  Future<({bool ok, String? error})> updateProfile({
    String? displayName,
    String? namaSapaan,
    String? phone,
    String? image,
  }) async {
    try {
      final res = await dio.patch<dynamic>(
        '/api/account/profile',
        data: {
          if (displayName != null) 'displayName': displayName,
          if (namaSapaan != null) 'namaSapaan': namaSapaan,
          if (phone != null) 'phone': phone,
          if (image != null) 'image': image,
        },
      );
      final data = jsonMap(res);
      return (ok: data['ok'] == true, error: data['error'] as String?);
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Perubahan gagal disimpan.'));
    }
  }

  /// Counter unread — `GET /api/social/unread` dengan `since` per kanal.
  /// Melempar exception bila gagal agar UI bisa membedakan "0 baru" dari "gagal memuat".
  Future<UnreadCounts> fetchUnread({
    String? chatSince,
    String? forumSince,
    String? articleSince,
  }) async {
    final res = await dio.get<dynamic>(
      '/api/social/unread',
      queryParameters: {
        if (chatSince != null) 'chat': chatSince,
        if (forumSince != null) 'forum': forumSince,
        if (articleSince != null) 'article': articleSince,
      },
    );
    final data = jsonMap(res);
    if (data['ok'] != true) {
      throw Exception('${data['error'] ?? 'Gagal memuat notifikasi.'}');
    }
    return UnreadCounts.fromJson(data);
  }

  /// Timestamp terakhir dibaca per kanal (client-local, sesuai spec).
  Future<Map<String, String>> lastReadTimes() async {
    final prefs = await SharedPreferences.getInstance();
    return {
      'chat': prefs.getString('lastRead_chat') ?? '',
      'forum': prefs.getString('lastRead_forum') ?? '',
      'article': prefs.getString('lastRead_article') ?? '',
      'beranda': prefs.getString('lastRead_beranda') ?? '',
    };
  }

  /// "Tandai semua dibaca" — simpan timestamp sekarang per kanal + beranda.
  Future<void> markAllRead() async {
    final prefs = await SharedPreferences.getInstance();
    final now = DateTime.now().toUtc().toIso8601String();
    await prefs.setString('lastRead_chat', now);
    await prefs.setString('lastRead_forum', now);
    await prefs.setString('lastRead_article', now);
    await prefs.setString('lastRead_beranda', now);
  }

  /// Agregat notifikasi beranda (lonceng) — satu panggilan, semua kategori, role-aware.
  Future<BerandaNotifications> fetchBerandaNotifications({
    String? since,
    String? chat,
    String? forum,
    String? article,
  }) async {
    final params = <String, dynamic>{
      if (since != null && since.trim().isNotEmpty) 'since': since.trim(),
      if (chat != null && chat.trim().isNotEmpty) 'chat': chat.trim(),
      if (forum != null && forum.trim().isNotEmpty) 'forum': forum.trim(),
      if (article != null && article.trim().isNotEmpty)
        'article': article.trim(),
    };
    final res = await dio.get<dynamic>(
      '/api/beranda/notifications',
      queryParameters: params,
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Notifikasi gagal dimuat.');
    return BerandaNotifications.fromJson(data);
  }

  /// Pendaftaran semut — `POST /api/semut/register`.
  /// Registrasi pelanggan (member) — HP + PIN (4/6) opsional, tanpa nama (auto "Pelanggan xxxx").
  /// `password` & `displayName` opsional demi backward-compat dengan Daftar Semut (password wajib di sana).
  Future<({bool ok, String? error, String? portalLogin, String? semutId})>
  registerSemut({
    required String displayName,
    required String phone,
    String password = '',
    String? pin,
    String koloniCode = 'koloni_kaliwates',
  }) async {
    try {
      final payload = <String, dynamic>{
        'displayName': displayName,
        'phone': phone,
        'koloniCode': koloniCode,
      };
      if (password.isNotEmpty) payload['password'] = password;
      if (pin != null && pin.isNotEmpty) payload['pin'] = pin;
      final res = await dio.post<dynamic>('/api/semut/register', data: payload);
      final data = jsonMap(res);
      return (
        ok: data['ok'] == true,
        error: data['error'] as String?,
        portalLogin: data['portalLogin'] as String?,
        semutId: data['semutId'] as String?,
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Registrasi gagal.'),
        portalLogin: null,
        semutId: null,
      );
    }
  }

  /// Daftar koloni yang bisa dipilih saat pendaftaran — `GET /api/koloni/joinable` (publik).
  /// Fallback ke daftar statis bila endpoint tidak terjangkau.
  Future<List<({String code, String name})>> fetchJoinableKolonis() async {
    try {
      final res = await dio.get<dynamic>('/api/koloni/joinable');
      final data = jsonMap(res);
      final mapped = (data['kolonis'] as List? ?? const [])
          .whereType<Map>()
          .map(
            (e) => (
              code: '${e['code'] ?? ''}'.trim(),
              name: '${e['name'] ?? ''}'.trim(),
            ),
          )
          .where((e) => e.code.isNotEmpty)
          .toList();
      if (mapped.isNotEmpty) return mapped;
    } catch (_) {
      /* fallback di bawah */
    }
    return const [
      (code: 'mega_lokalkaryabakti', name: 'PT LokalKaryaBakti (Mega Koloni)'),
      (code: 'koloni_kaliwates', name: 'Koloni Kecamatan Kaliwates'),
      (code: 'koloni_mabi', name: 'MABI'),
      (code: 'koloni_pandu_jember', name: 'Pandu Jember'),
      (code: 'koloni_sumbersari', name: 'Koloni Kecamatan Sumbersari'),
    ];
  }

  /// Pengajuan role — `POST /api/roles/apply` (identitas dari sesi).
  Future<({bool ok, String? error})> applyRole({
    required String semutId,
    required String roleCode,
    required String koloniCode,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/roles/apply',
        data: {
          'roleCode': roleCode,
          'semutId': semutId,
          'koloniCode': koloniCode,
        },
      );
      final data = jsonMap(res);
      return (ok: data['ok'] == true, error: data['error'] as String?);
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Pengajuan role gagal.'));
    }
  }

  /// Pengajuan role saya — `GET /api/roles` (task Odoo + cache lokal).
  Future<
    ({List<Map<String, dynamic>> tasks, List<Map<String, dynamic>> memory})
  >
  fetchMyRoleRequests() async {
    final res = await dio.get<dynamic>('/api/roles');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Status pengajuan tidak dapat dimuat.');
    return (
      tasks: (data['tasks'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => Map<String, dynamic>.from(e))
          .toList(),
      memory: (data['memory'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => Map<String, dynamic>.from(e))
          .toList(),
    );
  }

  /// Antrean role koloni (Ratu) — `GET /api/roles?scope=queue`.
  Future<
    ({List<Map<String, dynamic>> tasks, List<Map<String, dynamic>> memory})
  >
  fetchRoleQueue() async {
    final res = await dio.get<dynamic>(
      '/api/roles',
      queryParameters: {'scope': 'queue'},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Antrean role tidak dapat dimuat.');
    return (
      tasks: (data['tasks'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => Map<String, dynamic>.from(e))
          .toList(),
      memory: (data['memory'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => Map<String, dynamic>.from(e))
          .toList(),
    );
  }

  /// Putuskan request Map — `POST /api/roles/:id/approve {action}`.
  Future<({bool ok, String? error})> decideRoleRequest(
    String requestId,
    String action,
  ) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/roles/$requestId/approve',
        data: {'action': action},
      );
      final data = jsonMap(res);
      return (ok: data['ok'] == true, error: data['error'] as String?);
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Keputusan gagal.'));
    }
  }

  /// Putuskan task Odoo — `POST /api/roles/task/:taskId/decide`.
  Future<({bool ok, String? error})> decideRoleTask(
    int taskId,
    String action, {
    String? reason,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/roles/task/$taskId/decide',
        data: {'action': action, if (reason != null) 'reason': reason},
      );
      final data = jsonMap(res);
      return (ok: data['ok'] == true, error: data['error'] as String?);
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Keputusan gagal.'));
    }
  }

  /// Ganti role aktif — `POST /api/auth/identity` (hanya role ber-membership).
  Future<({bool ok, String? error})> switchRole(String roleCode) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/auth/identity',
        data: {'roleCode': roleCode},
      );
      final data = jsonMap(res);
      if (data['ok'] == true) await checkSession();
      return (ok: data['ok'] == true, error: data['error'] as String?);
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Gagal mengganti role.'));
    }
  }

  /// Daftar koloni yang bisa digabungi — `GET /api/colonies`.
  /// Daftar koloni yang bisa digabungi - `GET /api/colonies` (search + paginasi).
  Future<ColonyPage> fetchColonies({
    String query = '',
    int offset = 0,
    int limit = 50,
  }) async {
    final params = <String>['limit=$limit', 'offset=$offset'];
    if (query.trim().isNotEmpty)
      params.add('q=${Uri.encodeComponent(query.trim())}');
    final res = await dio.get<dynamic>('/api/colonies?${params.join('&')}');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Daftar koloni tidak dapat dimuat.');
    return ColonyPage(
      colonies: (data['colonies'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => ColonyOption.fromJson(Map<String, dynamic>.from(e)))
          .toList(),
      total: (data['total'] as num?)?.toInt() ?? 0,
      offset: (data['offset'] as num?)?.toInt() ?? 0,
      hasMore: data['hasMore'] == true,
    );
  }

  /// Koloni detail — Ratu/admin (`GET /api/koloni/members`).
  Future<KoloniDetail> fetchKoloniMembers(String koloniCode) async {
    final res = await dio.get<dynamic>(
      '/api/koloni/members',
      queryParameters: {'koloni': koloniCode.trim()},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Anggota koloni tidak dapat dimuat.');
    return KoloniDetail.fromJson(data);
  }

  /// Gabung / pindah koloni — butuh approval Ratu koloni tujuan.
  /// Backend membuat task `koloni-join-request`; `pending` = menunggu persetujuan.
  Future<
    ({bool ok, String? error, bool pending, Map<String, dynamic>? request})
  >
  joinKoloni(String koloniCode) async {
    try {
      final res = await dio.post<dynamic>('/api/colonies/$koloniCode/join');
      final data = jsonMap(res);
      if (data['ok'] == true) await checkSession();
      return (
        ok: data['ok'] == true,
        error: data['error'] as String?,
        pending: data['pending'] == true,
        request: (data['request'] as Map?)?.cast<String, dynamic>(),
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Gagal mengajukan pindah koloni.'),
        pending: false,
        request: null,
      );
    }
  }

  /// Stats ringkas admin (ratu/admin only): semut, validasi, order, tugas, koloni.
  Future<
    ({
      int semutTerdaftar,
      int menungguValidasi,
      int orderHariIni,
      double orderNilaiHariIni,
      int tugasSaya,
      int koloniTerdaftar,
    })
  >
  fetchAdminStats() async {
    final res = await dio.get<dynamic>('/api/admin/stats');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Stats admin gagal dimuat.');
    int pickInt(String k) => ((data[k] as num?)?.toInt() ?? 0);
    return (
      semutTerdaftar: pickInt('semutTerdaftar'),
      menungguValidasi: pickInt('menungguValidasi'),
      orderHariIni: pickInt('orderHariIni'),
      orderNilaiHariIni: (data['orderNilaiHariIni'] as num?)?.toDouble() ?? 0.0,
      tugasSaya: pickInt('tugasSaya'),
      koloniTerdaftar: pickInt('koloniTerdaftar'),
    );
  }

  /// Detail kartu KPI beranda (pop-up). Sesi wajib; role-aware.
  /// Ratu/Admin → agregat global; Semut → agregat koloni sendiri / miliknya.
  Future<
    ({int value, String? valueSub, List<({String label, String value})> rows})
  >
  fetchKpiDetail({required String kind}) async {
    final res = await dio.get<dynamic>(
      '/api/kpi/detail',
      queryParameters: {'kind': kind},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Detail KPI gagal dimuat.');
    final rows = (data['rows'] as List? ?? const [])
        .whereType<Map>()
        .map(
          (e) => (label: '${e['label'] ?? ''}', value: '${e['value'] ?? ''}'),
        )
        .toList(growable: false);
    return (
      value: (data['value'] as num?)?.toInt() ?? 0,
      valueSub: data['valueSub'] is String ? data['valueSub'] as String : null,
      rows: rows,
    );
  }

  /// Log WhatsApp terakhir (admin Institute / ratu).
  Future<List<Map<String, dynamic>>> fetchWhatsappLogs({
    int limit = 50,
    String? koloniCode,
  }) async {
    final params = <String, dynamic>{'limit': limit};
    if (koloniCode != null && koloniCode.trim().isNotEmpty)
      params['koloniCode'] = koloniCode.trim();
    final res = await dio.get<dynamic>(
      '/api/whatsapp/logs',
      queryParameters: params,
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Log WhatsApp gagal dimuat.');
    return (data['logs'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
  }

  /// Coba ulang log WhatsApp — `POST /api/whatsapp/logs/<id>/retry`.
  Future<String?> retryWhatsappLog(int id, {String? note}) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/whatsapp/logs/$id/retry',
        data: {if (note != null) 'note': note},
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal mencoba ulang log.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal mencoba ulang pengiriman WhatsApp.');
    }
  }

  /// Perbarui log WhatsApp — `PATCH /api/whatsapp/logs/<id>`.
  Future<String?> updateWhatsappLog(
    int id, {
    String? status,
    String? note,
  }) async {
    try {
      final res = await dio.patch<dynamic>(
        '/api/whatsapp/logs/$id',
        data: {
          if (status != null) 'status': status,
          if (note != null) 'note': note,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menyimpan log.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menyimpan log WhatsApp.');
    }
  }

  /// Hapus log WhatsApp — `DELETE /api/whatsapp/logs/<id>`.
  Future<String?> deleteWhatsappLog(int id) async {
    try {
      final res = await dio.delete<dynamic>('/api/whatsapp/logs/$id');
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menghapus log.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menghapus log WhatsApp.');
    }
  }

  /// Kirim pesan WhatsApp — `POST /api/whatsapp/send`.
  Future<({bool ok, String? error, int? id})> sendWhatsappMessage({
    required String phone,
    required String message,
    String? koloniCode,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/whatsapp/send',
        data: {
          'phone': phone,
          'message': message,
          if (koloniCode != null) 'koloniCode': koloniCode,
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
        error: errorMessage(e, 'Pesan WhatsApp gagal dikirim.'),
        id: null,
      );
    }
  }

  /// Permintaan bergabung koloni (milik user / antrean Ratu). scope: mine|queue.
  Future<List<Map<String, dynamic>>> fetchColonyJoinRequests({
    String scope = 'mine',
  }) async {
    final res = await dio.get<dynamic>(
      '/api/colonies/requests',
      queryParameters: {'scope': scope},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception(data['error'] ?? 'Gagal memuat pengajuan.');
    return (data['tasks'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
  }

  /// Ratu/admin koloni target memutuskan: action = approve | reject.
  Future<({bool ok, String? error})> decideColonyJoinRequest(
    int taskId,
    String action, {
    String? reason,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/colonies/requests/$taskId/${action == 'reject' ? 'reject' : 'approve'}',
        data: {
          if (reason != null && reason.trim().isNotEmpty)
            'reason': reason.trim(),
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return (ok: false, error: data['error'] as String?);
      return (ok: true, error: null);
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Keputusan gagal.'));
    }
  }
}
