part of '../namlah_api.dart';

/// Pustaka (`/api/pustaka/*`) + CCTV Kios (`/api/iot/*`).
/// Session/cookie Odoo dikirim otomatis oleh Dio; identitas tidak pernah
/// dikirim lewat query/body.
mixin NamlahApiPustakaIot on NamlahApiContract {
  Future<IotSitePage> fetchIotSites({
    String q = '',
    int limit = 50,
    int offset = 0,
  }) async {
    final res = await dio.get<dynamic>(
      '/api/iot/sites',
      queryParameters: {
        if (q.trim().isNotEmpty) 'q': q.trim(),
        'limit': limit,
        'offset': offset,
      },
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal memuat kios CCTV.'}');
    return IotSitePage.fromJson(data);
  }

  Future<IotCameraPage> fetchIotCameras(int siteId, {int limit = 100}) async {
    final res = await dio.get<dynamic>(
      '/api/iot/sites/$siteId/cameras',
      queryParameters: {'limit': limit},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal memuat kamera.'}');
    return IotCameraPage.fromJson(data);
  }

  /// URL snapshot relatif terhadap baseUrl (dipakai Image.network; cookie
  /// dikirim browser karena masih satu origin dengan web app).
  String iotSnapshotUrl(int cameraId) =>
      '$baseUrl/api/iot/cameras/$cameraId/snapshot';

  /// Buat situs/kios CCTV — `POST /api/iot/sites`.
  Future<({bool ok, String? error, int? id})> createIotSite({
    required String name,
    String? koloniCode,
    String? address,
    String? note,
    int sequence = 10,
    bool active = true,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/iot/sites',
        data: {
          'name': name,
          'sequence': sequence,
          'active': active,
          if (koloniCode != null) 'koloniCode': koloniCode,
          if (address != null) 'address': address,
          if (note != null) 'note': note,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return (
          ok: false,
          error: '${data['error'] ?? 'Gagal membuat kios CCTV.'}',
          id: null,
        );
      return (
        ok: true,
        error: null,
        id: (data['id'] as num?)?.toInt(),
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Gagal membuat kios CCTV.'),
        id: null,
      );
    }
  }

  /// Perbarui situs/kios CCTV — `PATCH /api/iot/sites/<id>`.
  Future<String?> updateIotSite(
    int id, {
    String? name,
    String? koloniCode,
    String? address,
    String? note,
    int? sequence,
    bool? active,
  }) async {
    try {
      final res = await dio.patch<dynamic>(
        '/api/iot/sites/$id',
        data: {
          if (name != null) 'name': name,
          if (koloniCode != null) 'koloniCode': koloniCode,
          if (address != null) 'address': address,
          if (note != null) 'note': note,
          if (sequence != null) 'sequence': sequence,
          if (active != null) 'active': active,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menyimpan kios CCTV.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menyimpan kios CCTV.');
    }
  }

  /// Hapus situs/kios CCTV — `DELETE /api/iot/sites/<id>`.
  Future<String?> deleteIotSite(int id) async {
    try {
      final res = await dio.delete<dynamic>('/api/iot/sites/$id');
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menghapus kios CCTV.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menghapus kios CCTV.');
    }
  }

  /// Tambah kamera ke kios — `POST /api/iot/cameras`.
  Future<String?> createIotCamera({
    required int siteId,
    required String name,
    required String streamUrl,
    String streamType = 'hls',
    String status = 'offline',
    int sequence = 10,
    String? note,
    String? username,
    String? password,
    String? snapshotBase64,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/iot/cameras',
        data: {
          'siteId': siteId,
          'name': name,
          'streamUrl': streamUrl,
          'streamType': streamType,
          'status': status,
          'sequence': sequence,
          if (note != null) 'note': note,
          if (username != null) 'username': username,
          if (password != null) 'password': password,
          if (snapshotBase64 != null) 'snapshotBase64': snapshotBase64,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menambah kamera.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menambah kamera.');
    }
  }

  /// Perbarui kamera — `PATCH /api/iot/cameras/<id>`.
  Future<String?> updateIotCamera(
    int id, {
    String? name,
    String? streamUrl,
    String? streamType,
    String? status,
    int? sequence,
    String? note,
    String? username,
    String? password,
    String? snapshotBase64,
  }) async {
    try {
      final res = await dio.patch<dynamic>(
        '/api/iot/cameras/$id',
        data: {
          if (name != null) 'name': name,
          if (streamUrl != null) 'streamUrl': streamUrl,
          if (streamType != null) 'streamType': streamType,
          if (status != null) 'status': status,
          if (sequence != null) 'sequence': sequence,
          if (note != null) 'note': note,
          if (username != null) 'username': username,
          if (password != null) 'password': password,
          if (snapshotBase64 != null) 'snapshotBase64': snapshotBase64,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menyimpan kamera.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menyimpan kamera.');
    }
  }

  /// Hapus kamera — `DELETE /api/iot/cameras/<id>`.
  Future<String?> deleteIotCamera(int id) async {
    try {
      final res = await dio.delete<dynamic>('/api/iot/cameras/$id');
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menghapus kamera.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menghapus kamera.');
    }
  }

  /// Set status kamera — `POST /api/iot/cameras/<id>/status`.
  Future<String?> setIotCameraStatus(int id, String status) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/iot/cameras/$id/status',
        data: {'status': status},
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal mengubah status kamera.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal mengubah status kamera.');
    }
  }

  /// Heartbeat kamera — `POST /api/iot/cameras/<id>/heartbeat`.
  Future<String?> iotCameraHeartbeat(int id, {String? snapshotBase64}) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/iot/cameras/$id/heartbeat',
        data: {if (snapshotBase64 != null) 'snapshotBase64': snapshotBase64},
      );
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Heartbeat gagal.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Heartbeat kamera gagal.');
    }
  }

  /// Unggah snapshot kamera — `POST /api/iot/cameras/<id>/snapshot/upload`.
  Future<String?> uploadIotCameraSnapshot(int id, String imageBase64) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/iot/cameras/$id/snapshot/upload',
        data: {'imageBase64': imageBase64},
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal mengunggah snapshot.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal mengunggah snapshot kamera.');
    }
  }

  Future<List<PustakaCategory>> fetchPustakaCategories({
    bool includeInactive = false,
  }) async {
    final res = await dio.get<dynamic>(
      '/api/pustaka/categories',
      queryParameters: {'includeInactive': includeInactive},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal memuat kategori pustaka.'}');
    return (data['categories'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => PustakaCategory.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  Future<PustakaBookPage> fetchPustakaBooks({
    String q = '',
    int? categoryId,
    int limit = 24,
    int offset = 0,
    bool includeUnpublished = false,
  }) async {
    final res = await dio.get<dynamic>(
      '/api/pustaka/books',
      queryParameters: {
        if (q.trim().isNotEmpty) 'q': q.trim(),
        if (categoryId != null && categoryId > 0) 'categoryId': categoryId,
        'limit': limit,
        'offset': offset,
        'includeUnpublished': includeUnpublished,
      },
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal memuat katalog pustaka.'}');
    return PustakaBookPage.fromJson(data);
  }

  Future<PustakaBook?> fetchPustakaBook(int bookId) async {
    try {
      final res = await dio.get<dynamic>('/api/pustaka/books/$bookId');
      final data = jsonMap(res);
      final raw = data['book'];
      if (data['ok'] != true || raw is! Map) return null;
      return PustakaBook.fromJson(Map<String, dynamic>.from(raw));
    } catch (_) {
      return null;
    }
  }

  /// Simpan progres baca. Mengembalikan pesan error, atau null bila berhasil.
  Future<String?> savePustakaProgress(
    int bookId, {
    required double percent,
    int page = 0,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/pustaka/books/$bookId/progress',
        data: {'percent': percent, 'page': page},
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menyimpan progres.'}';
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal menyimpan progres baca.');
    }
  }

  /// URL berkas untuk dibuka di tab/browser (same-origin → cookie sesi ikut).
  String pustakaFileUrl(int bookId, {String format = 'pdf'}) =>
      '$baseUrl/api/pustaka/books/$bookId/file?format=${format.toLowerCase() == 'epub' ? 'epub' : 'pdf'}';

  String pustakaCoverUrl(int bookId) =>
      '$baseUrl/api/pustaka/books/$bookId/cover';

  /// Buat kategori pustaka — `POST /api/pustaka/categories`.
  Future<({bool ok, String? error, int? id})> createPustakaCategory({
    required String name,
    int sequence = 10,
    bool active = true,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/pustaka/categories',
        data: {'name': name, 'sequence': sequence, 'active': active},
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return (
          ok: false,
          error: '${data['error'] ?? 'Gagal membuat kategori.'}',
          id: null,
        );
      return (
        ok: true,
        error: null,
        id: (data['id'] as num?)?.toInt(),
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Gagal membuat kategori pustaka.'),
        id: null,
      );
    }
  }

  /// Perbarui kategori pustaka — `PATCH /api/pustaka/categories/<id>`.
  Future<String?> updatePustakaCategory(
    int id, {
    String? name,
    int? sequence,
    bool? active,
  }) async {
    try {
      final res = await dio.patch<dynamic>(
        '/api/pustaka/categories/$id',
        data: {
          if (name != null) 'name': name,
          if (sequence != null) 'sequence': sequence,
          if (active != null) 'active': active,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menyimpan kategori.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menyimpan kategori pustaka.');
    }
  }

  /// Hapus kategori pustaka — `DELETE /api/pustaka/categories/<id>`.
  Future<String?> deletePustakaCategory(int id) async {
    try {
      final res = await dio.delete<dynamic>('/api/pustaka/categories/$id');
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menghapus kategori.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menghapus kategori pustaka.');
    }
  }

  /// Tambah buku pustaka — `POST /api/pustaka/books`.
  Future<String?> createPustakaBook({
    required String title,
    String? author,
    String? publisher,
    int? year,
    String? isbn,
    String language = 'id',
    int? categoryId,
    String? koloniCode,
    String access = 'member',
    String? description,
    int pageCount = 0,
    String? coverBase64,
    String? pdfBase64,
    String? pdfFileName,
    String? epubBase64,
    String? epubFileName,
    bool published = false,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/pustaka/books',
        data: {
          'title': title,
          'language': language,
          'access': access,
          'pageCount': pageCount,
          'published': published,
          if (author != null) 'author': author,
          if (publisher != null) 'publisher': publisher,
          if (year != null) 'year': year,
          if (isbn != null) 'isbn': isbn,
          if (categoryId != null) 'categoryId': categoryId,
          if (koloniCode != null) 'koloniCode': koloniCode,
          if (description != null) 'description': description,
          if (coverBase64 != null) 'coverBase64': coverBase64,
          if (pdfBase64 != null) 'pdfBase64': pdfBase64,
          if (pdfFileName != null) 'pdfFileName': pdfFileName,
          if (epubBase64 != null) 'epubBase64': epubBase64,
          if (epubFileName != null) 'epubFileName': epubFileName,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menambah buku.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menambah buku pustaka.');
    }
  }

  /// Perbarui buku pustaka — `PATCH /api/pustaka/books/<id>`.
  Future<String?> updatePustakaBook(
    int id, {
    String? title,
    String? author,
    String? publisher,
    int? year,
    String? isbn,
    String? language,
    int? categoryId,
    String? koloniCode,
    String? access,
    String? description,
    int? pageCount,
    String? coverBase64,
    String? pdfBase64,
    String? pdfFileName,
    String? epubBase64,
    String? epubFileName,
    bool? published,
  }) async {
    try {
      final res = await dio.patch<dynamic>(
        '/api/pustaka/books/$id',
        data: {
          if (title != null) 'title': title,
          if (author != null) 'author': author,
          if (publisher != null) 'publisher': publisher,
          if (year != null) 'year': year,
          if (isbn != null) 'isbn': isbn,
          if (language != null) 'language': language,
          if (categoryId != null) 'categoryId': categoryId,
          if (koloniCode != null) 'koloniCode': koloniCode,
          if (access != null) 'access': access,
          if (description != null) 'description': description,
          if (pageCount != null) 'pageCount': pageCount,
          if (coverBase64 != null) 'coverBase64': coverBase64,
          if (pdfBase64 != null) 'pdfBase64': pdfBase64,
          if (pdfFileName != null) 'pdfFileName': pdfFileName,
          if (epubBase64 != null) 'epubBase64': epubBase64,
          if (epubFileName != null) 'epubFileName': epubFileName,
          if (published != null) 'published': published,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menyimpan buku.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menyimpan buku pustaka.');
    }
  }

  /// Hapus buku pustaka — `DELETE /api/pustaka/books/<id>`.
  Future<String?> deletePustakaBook(int id) async {
    try {
      final res = await dio.delete<dynamic>('/api/pustaka/books/$id');
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menghapus buku.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menghapus buku pustaka.');
    }
  }

  /// Terbitkan / tarik buku — `POST /api/pustaka/books/<id>/publish|unpublish`.
  Future<String?> publishPustakaBook(int id, {required bool published}) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/pustaka/books/$id/${published ? 'publish' : 'unpublish'}',
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal mengubah status terbit buku.'}';
      return null;
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal mengubah status terbit buku.');
    }
  }

  String pustakaDownloadUrl(int bookId, {String format = 'epub'}) =>
      '$baseUrl/api/pustaka/books/$bookId/download?format=${format.toLowerCase() == 'pdf' ? 'pdf' : 'epub'}';

  Future<List<PustakaReview>> fetchPustakaReviews(int bookId,
      {int limit = 20}) async {
    try {
      final res = await dio.get<dynamic>(
        '/api/pustaka/books/$bookId/reviews',
        queryParameters: {'limit': limit},
      );
      final data = jsonMap(res);
      if (data['ok'] != true) return const [];
      return (data['reviews'] as List? ?? const [])
          .whereType<Map>()
          .map((e) => PustakaReview.fromJson(Map<String, dynamic>.from(e)))
          .toList();
    } catch (_) {
      return const [];
    }
  }

  Future<({bool ok, String? error})> submitPustakaReview(
    int bookId, {
    required int rating,
    String feedback = '',
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/pustaka/books/$bookId/reviews',
        data: {'rating': rating, 'feedback': feedback},
      );
      final data = jsonMap(res);
      if (data['ok'] == true) return (ok: true, error: null);
      return (
        ok: false,
        error: '${data['error'] ?? 'Gagal mengirim ulasan.'}'
      );
    } on DioException catch (e) {
      return (ok: false, error: errorMessage(e, 'Gagal mengirim ulasan.'));
    }
  }

  Future<({bool ok, String? error, PustakaEntitlement? entitlement})>
      checkoutPustakaBook(int bookId) async {
    try {
      final res = await dio.post<dynamic>('/api/pustaka/books/$bookId/checkout');
      final data = jsonMap(res);
      if (data['ok'] == true) {
        final raw = data['entitlement'];
        return (
          ok: true,
          error: null,
          entitlement: raw is Map
              ? PustakaEntitlement.fromJson(Map<String, dynamic>.from(raw))
              : null,
        );
      }
      return (
        ok: false,
        error: '${data['error'] ?? 'Gagal checkout buku.'}',
        entitlement: null,
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Gagal checkout buku.'),
        entitlement: null,
      );
    }
  }

  Future<PustakaEntitlement?> fetchPustakaEntitlement(int bookId) async {
    try {
      final res =
          await dio.get<dynamic>('/api/pustaka/books/$bookId/entitlement');
      final data = jsonMap(res);
      if (data['ok'] != true) return null;
      final raw = data['entitlement'];
      if (raw is Map) {
        return PustakaEntitlement.fromJson(Map<String, dynamic>.from(raw));
      }
      return null;
    } catch (_) {
      return null;
    }
  }

  Future<List<PustakaBook>> fetchPustakaMyLibrary(
      {int limit = 50, int offset = 0}) async {
    try {
      final res = await dio.get<dynamic>(
        '/api/pustaka/my',
        queryParameters: {'limit': limit, 'offset': offset},
      );
      final data = jsonMap(res);
      if (data['ok'] != true) return const [];
      final rows = data['books'] ?? data['items'] ?? const [];
      return (rows as List)
          .whereType<Map>()
          .map((e) => PustakaBook.fromJson(Map<String, dynamic>.from(e)))
          .toList();
    } catch (_) {
      return const [];
    }
  }

  Future<({List<PustakaLibraryLink> items, String notes, String query})>
      fetchPustakaBookLibraries(int bookId) async {
    try {
      final res = await dio.get<dynamic>('/api/pustaka/books/$bookId/libraries');
      final data = jsonMap(res);
      if (data['ok'] != true) {
        return (items: const <PustakaLibraryLink>[], notes: '', query: '');
      }
      final raw = data['libraries'] ?? data['libraryLinks'] ?? const [];
      final items = (raw as List)
          .whereType<Map>()
          .map((e) => PustakaLibraryLink.fromJson(Map<String, dynamic>.from(e)))
          .toList();
      return (
        items: items,
        notes: '${data['notes'] ?? ''}',
        query: '${data['query'] ?? ''}',
      );
    } catch (_) {
      return (items: const <PustakaLibraryLink>[], notes: '', query: '');
    }
  }
}
