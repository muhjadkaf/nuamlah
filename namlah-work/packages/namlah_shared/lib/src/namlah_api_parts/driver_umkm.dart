part of '../namlah_api.dart';

mixin NamlahApiDriverUmkm on NamlahApiContract {
  /// Opsi partner toko/UMKM — `GET /api/umkm/partners`.
  Future<
    List<({int partnerId, String name, String semutId, String koloniCode})>
  >
  fetchUmkmPartners({String? koloniCode, String? q}) async {
    try {
      final res = await dio.get<dynamic>(
        '/api/umkm/partners',
        queryParameters: {
          if (koloniCode != null && koloniCode.trim().isNotEmpty)
            'koloniCode': koloniCode.trim(),
          if (q != null && q.trim().isNotEmpty) 'q': q.trim(),
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        throw Exception('${data['error'] ?? 'Gagal memuat partner toko.'}');
      return (data['partners'] as List? ?? const [])
          .whereType<Map>()
          .map((e) {
            final row = Map<String, dynamic>.from(e);
            return (
              partnerId: (row['partnerId'] as num?)?.toInt() ?? 0,
              name: (row['name'] ?? '').toString(),
              semutId: (row['semutId'] ?? '').toString(),
              koloniCode: (row['koloniCode'] ?? '').toString(),
            );
          })
          .where((row) => row.partnerId > 0)
          .toList();
    } on DioException catch (e) {
      throw Exception(errorMessage(e, 'Gagal memuat partner toko.'));
    }
  }

  /// Pekerjaan + ringkasan dalam SATU request (server mengirim keduanya).
  Future<({List<DriverJob> jobs, DriverSummary summary})>
  fetchDriverJobsAndSummary() async {
    final res = await dio.get<dynamic>('/api/driver/jobs');
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal memuat pekerjaan.'}');
    final jobs = (data['jobs'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => DriverJob.fromJson(Map<String, dynamic>.from(e)))
        .toList();
    final summary = DriverSummary.fromJson(
      data['summary'] as Map<String, dynamic>?,
    );
    return (jobs: jobs, summary: summary);
  }

  /// Ambil order yang masih Menunggu. Mengembalikan pesan error atau null.
  /// [fare] opsional — ojek boleh isi harga sendiri (menimpa rekomendasi).
  Future<String?> acceptJob(int taskId, {double? fare}) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/driver/jobs/$taskId/accept',
        data: {if (fare != null) 'fare': fare},
      );
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Gagal memproses.'}';
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal mengambil order.');
    }
  }

  Future<String?> completeJob(int taskId, {String? note}) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/driver/jobs/$taskId/complete',
        data: {if (note != null && note.isNotEmpty) 'note': note},
      );
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Gagal memproses.'}';
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal menyelesaikan order.');
    }
  }

  /// Aktifkan / nonaktifkan layanan angkutan milik pengemudi.
  Future<String?> setAngkutanService({
    required String semutId,
    required String koloniCode,
    required String pin,
    required String routeCode,
    required bool active,
    double? latitude,
    double? longitude,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/transport/service',
        data: {
          'semutId': semutId,
          'portalLogin': identity?.login,
          'pin': pin,
          'koloniCode': koloniCode,
          'routeCode': routeCode,
          'active': active,
          'latitude': ?latitude,
          'longitude': ?longitude,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Gagal memproses.'}';
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal mengaktifkan layanan.');
    }
  }

  Future<OwnStore?> fetchStore({bool force = false, int? partnerId}) async {
    if (store != null && !force && partnerId == null) return store;
    final res = await dio.get<dynamic>(
      '/api/umkm/store',
      queryParameters: {if (partnerId != null) 'partnerId': partnerId},
    );
    final data = jsonMap(res);
    if (data['ok'] != true)
      throw Exception('${data['error'] ?? 'Gagal memuat profil toko.'}');
    final storeJson = data['store'];
    if (storeJson is! Map) return null;
    store = OwnStore.fromJson(Map<String, dynamic>.from(storeJson));
    _notifyChanged();
    return store;
  }

  Future<String?> updateStore({
    String? name,
    String? phone,
    String? street,
    String? openHours,
    String? storeDescription,
    String? imageBase64,
    int? partnerId,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/umkm/store',
        data: {
          if (name != null) 'name': name,
          if (phone != null) 'phone': phone,
          if (street != null) 'street': street,
          if (openHours != null) 'openHours': openHours,
          if (storeDescription != null) 'storeDescription': storeDescription,
          if (imageBase64 != null) 'imageBase64': imageBase64,
          if (partnerId != null) 'partnerId': partnerId,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menyimpan toko.'}';
      await fetchStore(force: true, partnerId: partnerId);
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal menyimpan perubahan toko.');
    }
  }

  /// Daftarkan UMKM baru ke koloni (Ratu/admin koloni ini).
  Future<({bool ok, String? error, int? partnerId, String? semutId})>
  createUmkmStore({
    required String businessName,
    required String phone,
    required String koloniCode,
    String street = '',
    String openHours = '',
    String storeDescription = '',
    String semutId = '',
    double latitude = 0,
    double longitude = 0,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/umkm/store/create',
        data: {
          'businessName': businessName.trim(),
          'phone': phone.trim(),
          'koloniCode': koloniCode.trim().toLowerCase(),
          if (street.trim().isNotEmpty) 'street': street.trim(),
          if (openHours.trim().isNotEmpty) 'openHours': openHours.trim(),
          if (storeDescription.trim().isNotEmpty)
            'storeDescription': storeDescription.trim(),
          if (semutId.trim().isNotEmpty) 'semutId': semutId.trim(),
          if (latitude != 0) 'latitude': latitude,
          if (longitude != 0) 'longitude': longitude,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] == true) {
        return (
          ok: true,
          error: null,
          partnerId: (data['partnerId'] as num?)?.toInt(),
          semutId: data['semutId'] as String?,
        );
      }
      return (
        ok: false,
        error: (data['error'] ?? 'Gagal mendaftarkan toko.').toString(),
        partnerId: null,
        semutId: null,
      );
    } on DioException catch (e) {
      return (
        ok: false,
        error: errorMessage(e, 'Gagal mendaftarkan toko.'),
        partnerId: null,
        semutId: null,
      );
    }
  }

  Future<String?> updateStoreLocation(
    double latitude,
    double longitude, {
    int? partnerId,
  }) async {
    try {
      final res = await dio.post<dynamic>(
        '/api/umkm/store/location',
        data: {
          'latitude': latitude,
          'longitude': longitude,
          if (partnerId != null) 'partnerId': partnerId,
        },
      );
      final data = jsonMap(res);
      if (data['ok'] != true)
        return '${data['error'] ?? 'Gagal menyimpan lokasi.'}';
      await fetchStore(force: true, partnerId: partnerId);
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal menyimpan lokasi toko.');
    }
  }
}
