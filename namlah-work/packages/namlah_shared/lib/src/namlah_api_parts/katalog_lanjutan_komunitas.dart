part of '../namlah_api.dart';

mixin NamlahApiKatalogLanjutan on NamlahApiContract {
  /// Bandingkan harga Jastip — produk sama dari berbagai toko supplier.
  Future<JastipComparePage> fetchJastipCompare({
    String? q,
    int limit = 60,
    int offset = 0,
  }) async {
    final params = <String, dynamic>{'limit': '$limit', 'offset': '$offset'};
    if (q != null && q.trim().isNotEmpty) params['q'] = q.trim();
    final res = await dio.get<dynamic>(
      '/api/jastip/public',
      queryParameters: params,
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal memuat pembandingan harga.'}');
    return JastipComparePage.fromJson(data);
  }

  /// Promo / program beranda LokalMart (Odoo `lokalmart.promo`).
  /// Aman tanpa login; mengembalikan daftar kosong bila gagal.
  Future<List<LokalMartPromo>> fetchPromos({int limit = 8}) async {
    try {
      final res = await dio.get<dynamic>(
        '/api/customer/promo',
        queryParameters: {'limit': '$limit'},
      );
      final data = jsonMap(res);
      if (data['ok'] != true) return const [];
      return (data['promos'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => LokalMartPromo.fromJson(Map<String, dynamic>.from(e)))
          .toList(growable: false);
    } catch (e) {
      debugPrint('fetchPromos gagal: $e');
      return const [];
    }
  }

  /// Tarik snapshot katalog LokalMart (gzip JSON) — `/api/catalog/snapshot`.
  /// `since` (unix detik) untuk delta; `null`/0 = full snapshot.
  Future<CatalogSnapshot?> fetchCatalogSnapshot({int? since}) async {
    try {
      final params = <String, dynamic>{};
      if (since != null && since > 0) params['since'] = '$since';
      final res = await dio.get<List<int>>(
        '/api/catalog/snapshot',
        queryParameters: params,
        options: Options(
          responseType: ResponseType.bytes,
          receiveTimeout: const Duration(minutes: 3),
        ),
      );
      if (res.statusCode != 200 || res.data == null) return null;
      var bytes = res.data!;
      if (bytes.length >= 2 && bytes[0] == 0x1F && bytes[1] == 0x8B) {
        bytes = GZipDecoder().decodeBytes(bytes);
      }
      final decoded = jsonDecode(utf8.decode(bytes)) as Map<String, dynamic>;
      return CatalogSnapshot.fromJson(decoded);
    } catch (e) {
      debugPrint('fetchCatalogSnapshot gagal: $e');
      return null;
    }
  }

  Future<CatalogPage> fetchCatalogPage({
    int offset = 0,
    int limit = 24,
    String? category,
    String? categoryPath,
    bool forceRefresh = false,
    String? scope,
    String? query,
    String? kind,
  }) async {
    final cat = (category ?? '').trim();
    final path = (categoryPath ?? '').trim();
    final qTrim = (query ?? '').trim();
    final kindTrim = (kind ?? '').trim().toLowerCase();
    final useCache =
        offset == 0 &&
        cat.isEmpty &&
        path.isEmpty &&
        scope == null &&
        qTrim.isEmpty &&
        kindTrim.isEmpty;
    if (useCache && !forceRefresh) {
      final cached = await loadCatalogCache();
      if (cached != null) return cached;
    }
    final scopeParams = scope == 'jastip'
        ? const ['scope=jastip']
        : _catalogScopeParams;
    final params = <String>[...scopeParams, 'offset=$offset', 'limit=$limit'];
    if (cat.isNotEmpty) params.add('category=${Uri.encodeComponent(cat)}');
    if (path.isNotEmpty)
      params.add('categoryPath=${Uri.encodeComponent(path)}');
    if (qTrim.isNotEmpty) params.add('q=${Uri.encodeComponent(qTrim)}');
    if (kindTrim.isNotEmpty)
      params.add('kind=${Uri.encodeComponent(kindTrim)}');
    try {
      final res = await dio.get<dynamic>(
        '/api/catalog/products?${params.join('&')}',
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        throw Exception('${data['error'] ?? 'Gagal memuat katalog.'}');
      final page = CatalogPage.fromJson(data);
      if (useCache) await _saveCatalogCache(page);
      return page;
    } on DioException catch (_) {
      // Jaringan putus: coba snapshot lokal (offline-first) sebelum menyerah.
      return NamlahApi._catalogOfflineFallback(
        kind: kindTrim,
        query: qTrim,
        categoryPath: path.isNotEmpty ? path : null,
        category: cat.isNotEmpty ? cat : null,
        scope: scope,
        offset: offset,
        limit: limit,
      );
    }
  }

  /// Fallback katalog offline: ambil dari `SnapshotStore` (isi snapshot 04.00).
  Future<List<PartnerPin>> fetchPins(String koloniCode) async {
    final res = await dio.get<dynamic>(
      '/api/partners/locations',
      queryParameters: {if (koloniCode.isNotEmpty) 'koloniCode': koloniCode},
    );
    final data = jsonMap(res);
    final pins = (data['pins'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => PartnerPin.fromJson(Map<String, dynamic>.from(e)))
        .toList();
    return pins;
  }

  Future<List<ForumPost>> fetchPosts({
    String? koloniCode,
    int? forumId,
    int? parentId,
  }) async {
    final res = await dio.get<dynamic>(
      '/api/forum/posts',
      queryParameters: {
        if (koloniCode != null && koloniCode.isNotEmpty)
          'koloniCode': koloniCode,
        if (forumId != null) 'forumId': forumId,
        if (parentId != null) 'parentId': parentId,
      },
    );
    final data = jsonMap(res);
    final posts = (data['posts'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => ForumPost.fromJson(Map<String, dynamic>.from(e)))
        .toList();
    return posts;
  }

  Future<List<ForumSpace>> fetchForumSpaces() async {
    try {
      final res = await dio.get<dynamic>('/api/forum/spaces');
      final data = jsonMap(res);
      final raw = data['spaces'] ?? data['forums'] ?? data['result'];
      if (raw is List) {
        return raw
            .whereType<Map>()
            .map((e) => ForumSpace.fromJson(Map<String, dynamic>.from(e)))
            .where((e) => e.name.isNotEmpty)
            .toList();
      }
      return const [];
    } catch (e) {
      debugPrint('ApiClient: ruang forum gagal dimuat: $e');
      return const [];
    }
  }

  Future<({bool ok, String? error})> createPost({
    required String body,
    String? title,
    required String koloniCode,
    required String semutId,
    int? forumId,
    int? parentId,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/forum/posts',
        data: {
          'body': body,
          'title': title,
          'koloniCode': koloniCode,
          'semutId': semutId,
          if (forumId != null) 'forumId': forumId,
          if (parentId != null) 'parentId': parentId,
        },
      );
      final data = jsonMap(res);
      return (ok: data['ok'] == true, error: data['error'] as String?);
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Kabar gagal dikirim.'));
    }
  }

  Future<List<BlogPostSummary>> fetchArticles() async {
    final res = await dio.get<dynamic>('/api/blog/posts');
    final data = jsonMap(res);
    final posts = (data['posts'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => BlogPostSummary.fromJson(Map<String, dynamic>.from(e)))
        .toList();
    return posts;
  }

  /// Detail lengkap artikel Odoo — `GET /api/blog/posts?id=N`.
  Future<BlogPostDetail?> fetchArticle(int id) async {
    try {
      final res = await dio.get<dynamic>(
        '/api/blog/posts',
        queryParameters: {'id': id},
      );
      final data = jsonMap(res);
      final raw = data['post'];
      if (data['ok'] != true || raw is! Map) return null;
      return BlogPostDetail.fromJson(Map<String, dynamic>.from(raw));
    } catch (_) {
      return null;
    }
  }

  Future<List<SocialContact>> fetchContacts(String koloniCode) async {
    final res = await dio.get<dynamic>(
      '/api/social/contacts',
      queryParameters: {if (koloniCode.isNotEmpty) 'koloniCode': koloniCode},
    );
    final data = jsonMap(res);
    final contacts = (data['contacts'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => SocialContact.fromJson(Map<String, dynamic>.from(e)))
        .toList();
    return contacts;
  }

  Future<List<ChatMessage>> fetchMessages({
    required String koloniCode,
    required int partnerId,
  }) async {
    final res = await dio.get<dynamic>(
      '/api/social/messages',
      queryParameters: {
        'with': partnerId,
        if (koloniCode.isNotEmpty) 'koloniCode': koloniCode,
      },
    );
    final data = jsonMap(res);
    final messages = (data['messages'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => ChatMessage.fromJson(Map<String, dynamic>.from(e)))
        .toList();
    return messages;
  }

  Future<({bool ok, String? error, int? id})> sendMessage({
    required String koloniCode,
    required int partnerId,
    required String body,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/social/messages',
        data: {'with': partnerId, 'body': body, 'koloniCode': koloniCode},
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

  Future<List<KanbanPhase>> fetchKanban(String koloniCode) async {
    final res = await dio.get<dynamic>(
      '/api/koloni/kanban',
      queryParameters: {'koloniCode': koloniCode},
    );
    final data = jsonMap(res);
    final phases = (data['phases'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => KanbanPhase.fromJson(Map<String, dynamic>.from(e)))
        .toList();
    return phases;
  }

  /// Opsi tahap — `GET /api/tasks/stages`.
  Future<List<({int id, String stageCode, String name})>> fetchTaskStages({
    String? koloniCode,
    int? projectId,
  }) async {
    try {
      final res = await dio.get<dynamic>(
        '/api/tasks/stages',
        queryParameters: {
          if (koloniCode != null && koloniCode.trim().isNotEmpty)
            'koloniCode': koloniCode.trim(),
          if (projectId != null) 'projectId': projectId,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        throw Exception('${data['error'] ?? 'Gagal memuat tahap.'}');
      return (data['stages'] as List? ?? const [])
          .whereType<Map>()
          .map((e) {
            final row = Map<String, dynamic>.from(e);
            return (
              id: (row['id'] as num?)?.toInt() ?? 0,
              stageCode: (row['stageCode'] ?? row['name'] ?? '').toString(),
              name: (row['name'] ?? '').toString(),
            );
          })
          .where((row) => row.stageCode.isNotEmpty)
          .toList();
    } on DioException catch (e) {
      throw Exception(errorMessage(e, 'Gagal memuat tahap aktivitas.'));
    }
  }

  /// Buat tugas baru — `POST /api/tasks`.
  Future<({bool ok, String? error, int? id})> createTask({
    required String title,
    String? koloniCode,
    int? projectId,
    int? assigneePartnerId,
    String? stageCode,
    String? dueDate,
    String? description,
    String kind = 'umum',
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/tasks',
        data: {
          'title': title,
          'kind': kind,
          if (koloniCode != null) 'koloniCode': koloniCode,
          if (projectId != null) 'projectId': projectId,
          if (assigneePartnerId != null) 'assigneePartnerId': assigneePartnerId,
          if (stageCode != null) 'stageCode': stageCode,
          if (dueDate != null) 'dueDate': dueDate,
          if (description != null) 'description': description,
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
        error: errorMessage(e, 'Tugas gagal dibuat.'),
        id: null,
      );
    }
  }

  /// Perbarui tugas — `PATCH /api/tasks/<taskId>`.
  Future<String?> updateTask(
    int taskId, {
    String? title,
    int? assigneePartnerId,
    String? stageCode,
    String? dueDate,
    String? description,
    String? priority,
    bool? active,
  }) async {
    try {
      final res = await dio.patch<dynamic>(
        '/api/tasks/$taskId',
        data: {
          if (title != null) 'title': title,
          if (assigneePartnerId != null) 'assigneePartnerId': assigneePartnerId,
          if (stageCode != null) 'stageCode': stageCode,
          if (dueDate != null) 'dueDate': dueDate,
          if (description != null) 'description': description,
          if (priority != null) 'priority': priority,
          if (active != null) 'active': active,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal memperbarui tugas.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal memperbarui tugas.');
    }
  }

  /// Hapus tugas — `POST /api/tasks/<taskId>/delete`.
  Future<String?> deleteTask(int taskId) async {
    try {
      final res = await dio.post<dynamic>('/api/tasks/$taskId/delete');
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menghapus tugas.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menghapus tugas.');
    }
  }

  /// Update tahap/status task Nyata via `PATCH /api/tasks/<taskId>/status`.
  /// Mengembalikan null bila berhasil; sebaliknya string error yang siap tampil.
  Future<String?> setTaskStage({
    required int taskId,
    required String stageCode,
  }) async {
    try {
      final res = await dio.patch<dynamic>(
        '/api/tasks/$taskId/status',
        data: {'stageCode': stageCode},
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal update tahap.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal update tahap.');
    }
  }

  /// Milestone eLearning koloni — `GET /api/activity/koloni` (key `elearning`).
  Future<List<ElearningEvent>> fetchElearningMilestones(
    String koloniCode,
  ) async {
    try {
      final res = await dio.get<dynamic>(
        '/api/activity/koloni',
        queryParameters: {'koloniCode': koloniCode},
      );
      final data = jsonMap(res);
      final list = (data['elearning'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => ElearningEvent.fromJson(Map<String, dynamic>.from(e)))
          .toList();
      return list;
    } catch (e) {
      debugPrint('ApiClient: milestone elearning gagal dimuat: $e');
      return const [];
    }
  }
}
