part of '../namlah_api.dart';

mixin NamlahApiDiscussTransport on NamlahApiContract {
  // ── Komunitas Odoo Discuss (namlah_discuss /api/discuss/*) ─────────────

  /// Daftar channel Discuss untuk actor (ber-unread, last message, canPost).
  Future<List<DiscussChannel>> fetchDiscussChannels() async {
    final res = await dio.get<dynamic>('/api/discuss/channels');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat channel.'}');
    return (data['channels'] as List? ?? const []).whereType<Map>().map((e) => DiscussChannel.fromJson(Map<String, dynamic>.from(e))).toList();
  }

  /// Halaman pesan channel (id lebih kecil dari [before] untuk memuat yang lama).
  Future<({List<DiscussMessage> messages, bool hasMore})> fetchDiscussMessages({required int channelId, int? before, int limit = 40}) async {
    final res = await dio.get<dynamic>(
      '/api/discuss/channel/$channelId/messages',
      queryParameters: {if (before != null) 'before': before, 'limit': limit},
    );
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat pesan.'}');
    final messages = (data['messages'] as List? ?? const []).whereType<Map>().map((e) => DiscussMessage.fromJson(Map<String, dynamic>.from(e))).toList();
    return (messages: messages, hasMore: data['hasMore'] == true);
  }

  /// Kirim pesan ke channel. Mengembalikan messageId atau null bila gagal.
  Future<void> postDiscussMessage({required int channelId, required String body, int? parentId}) async {
    final res = await dio.post<dynamic>(
      '/api/discuss/channel/$channelId/message',
      data: {'body': body, if (parentId != null) 'parentId': parentId},
    );
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal mengirim pesan.'}');
  }

  /// Tandai seluruh pesan channel sebagai terbaca.
  Future<void> markDiscussChannelSeen(int channelId) async {
    try {
      await dio.post<dynamic>('/api/discuss/channel/$channelId/seen');
    } catch (e) {
      debugPrint('ApiClient: markDiscussChannelSeen gagal: $e');
    }
  }

  /// Access token LiveKit untuk bergabung ke room call.
  /// Room = `namlah-discuss-<channelId>`, `namlah-trip-<taskId>` (cek peserta di server),
  /// atau `room` bebas (`namlah-*`).
  /// Backend: `POST /api/livekit/token`. Identitas dari sesi server.
  Future<({String url, String token, String room, String identity})> fetchLivekitToken({
    int? channelId,
    int? taskId,
    String? room,
  }) async {
    final body = <String, dynamic>{
      if (channelId != null) 'channelId': channelId,
      if (taskId != null) 'taskId': taskId,
      if (room != null && room.trim().isNotEmpty) 'room': room.trim(),
    };
    if (body.isEmpty) {
      throw Exception('fetchLivekitToken: isi salah satu channelId, taskId, atau room.');
    }
    final res = await dio.post<dynamic>('/api/livekit/token', data: body);
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Token LiveKit ditolak.'}');
    final url = '${data['url'] ?? ''}'.trim();
    final token = '${data['token'] ?? ''}'.trim();
    if (url.isEmpty || token.isEmpty) {
      throw Exception('Token LiveKit tidak lengkap dari server.');
    }
    return (
      url: url,
      token: token,
      room: '${data['room'] ?? ''}',
      identity: '${data['identity'] ?? ''}',
    );
  }

  /// Tautan panggilan tamu (tanpa akun Namlah).
  /// Backend: `POST /api/livekit/invite` (namlah_api ≥ 20.0.20.0.0).
  /// Isi tepat salah satu: [channelId] (channel/channel DM), [partnerId]
  /// (get-or-create DM 1:1), atau [room] (`namlah-<slug>`).
  Future<({String inviteUrl, String room, String? expiresAt})> fetchGuestCallLink({
    int? channelId,
    int? partnerId,
    String? room,
  }) async {
    final body = <String, dynamic>{
      if (channelId != null) 'channelId': channelId,
      if (partnerId != null) 'partnerId': partnerId,
      if (room != null && room.trim().isNotEmpty) 'room': room.trim(),
    };
    if (body.length != 1) {
      throw Exception('fetchGuestCallLink: isi tepat salah satu channelId, partnerId, atau room.');
    }
    final res = await dio.post<dynamic>('/api/livekit/invite', data: body);
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal membuat tautan tamu.'}');
    final inviteUrl = '${data['inviteUrl'] ?? ''}'.trim();
    if (inviteUrl.isEmpty) {
      throw Exception('Tautan tamu tidak lengkap dari server.');
    }
    return (
      inviteUrl: inviteUrl,
      room: '${data['room'] ?? ''}',
      expiresAt: data['expiresAt'] as String?,
    );
  }

  String _cartKeyFor(int? customerId) =>
      customerId == null || customerId <= 0 ? NamlahApi._cartKey : '${NamlahApi._cartKey}_$customerId';

  Future<List<CartItem>> loadCart() => loadCartFor(null);

  Future<List<CartItem>> loadCartFor(int? customerId) async {
    final prefs = await SharedPreferences.getInstance();
    final key = _cartKeyFor(customerId);
    final raw = prefs.getString(key);
    if (raw == null || raw.isEmpty) return const [];
    try {
      final list = json.decode(raw) as List<dynamic>;
      return list.whereType<Map>().map((e) => CartItem.fromJson(Map<String, dynamic>.from(e))).toList();
    } catch (e) {
      debugPrint('ApiClient: keranjang gagal dibaca (${raw.length} char): $e');
      // Simpan salinan cadangan agar tidak hilang permanen.
      await prefs.setString('${key}_bak', raw);
      return const [];
    }
  }

  Future<void> saveCart(List<CartItem> items) => saveCartFor(items, null);

  Future<void> saveCartFor(List<CartItem> items, int? customerId) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_cartKeyFor(customerId), json.encode(items.map((e) => e.toJson()).toList()));
  }

  /// Ojek/kurir koloni: profil saya (kalau akun pengemudi) — `GET /api/transport/profile`.
  Future<TransportProfile?> fetchTransportProfile() async {
    final res = await dio.get<dynamic>('/api/transport/profile');
    final data = jsonMap(res);
    if (data['profile'] is! Map) return null;
    return TransportProfile.fromJson(Map<String, dynamic>.from(data['profile'] as Map));
  }

  /// Simpan kendaraan & telepon pengemudi — `POST /api/transport/profile`.
  Future<String?> saveTransportProfile({String? vehicleType, String? vehiclePlate, String? vehicleColor, String? phone}) async {
    try {
      final res = await dio.post<dynamic>('/api/transport/profile', data: {
        if (vehicleType != null) 'vehicleType': vehicleType.trim(),
        if (vehiclePlate != null) 'vehiclePlate': vehiclePlate.trim(),
        if (vehicleColor != null) 'vehicleColor': vehicleColor.trim(),
        if (phone != null) 'phone': phone.trim(),
      });
      final data = jsonMap(res);
      return data['ok'] == true ? null : '${data['error'] ?? 'Gagal menyimpan profil.'}';
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal menyimpan profil pengemudi.');
    }
  }

  /// Tampil/sembunyi di peta koloni + kirim posisi — `POST /api/transport/gps`.
  /// Aktif: butuh koordinat valid (lat/lng) dari GPS perangkat.
  Future<String?> toggleTransportGps({required bool active, double? latitude, double? longitude}) async {
    try {
      final res = await dio.post<dynamic>('/api/transport/gps', data: {
        'active': active,
        if (latitude != null && longitude != null) 'latitude': latitude, 'longitude': longitude,
      });
      final data = jsonMap(res);
      return data['ok'] == true ? null : '${data['error'] ?? 'Gagal mengubah status.'}';
    } on DioException catch (e) {
      return errorMessage(e, 'Gagal mengubah status pengemudi.');
    }
  }

  /// Pengemudi online di koloni saya — `GET /api/transport/online?role=...`.
  /// Cari alamat/POI via Nominatim (OpenStreetMap) — free, tanpa API key.
  Future<List<OjekPlace>> searchOjekPlace(String query) async {
    final q = query.trim();
    if (q.length < 3) return const [];
    try {
      final res = await dio.get<dynamic>(
        'https://nominatim.openstreetmap.org/search',
        queryParameters: {'format': 'jsonv2', 'q': q, 'limit': 8, 'accept-language': 'id'},
        options: Options(headers: {'User-Agent': 'Namlah/1.0 (namlah.lokal.or.id)'}),
      );
      final list = (res.data as List? ?? const []).whereType<Map>().toList();
      return list.map((e) => OjekPlace.fromJson(Map<String, dynamic>.from(e))).toList();
    } catch (_) {
      return const [];
    }
  }

  /// Hitung rute antar dua titik via OSRM public (OpenStreetMap-compatible).
  /// Mengembalikan jarak (m), durasi (s), dan polyline titik-titik rute.
  Future<OjekRoute> computeOjekRoute(LatLng origin, LatLng destination) async {
    try {
      final res = await dio.get<dynamic>(
        'https://router.project-osrm.org/route/v1/driving/${origin.longitude},${origin.latitude};${destination.longitude},${destination.latitude}',
        queryParameters: {'overview': 'full', 'geometries': 'geojson', 'steps': 'false'},
        options: Options(headers: {'User-Agent': 'Namlah/1.0 (namlah.lokal.or.id)'}),
      );
      final data = jsonMap(res);
      return OjekRoute.fromJson(data);
    } catch (_) {
      // Fallback: garis lurus + estimasi kecepatan 22 km/jam.
      final d = const Distance().as(LengthUnit.Meter, origin, destination).toInt();
      return OjekRoute(distanceMeters: d, durationSeconds: (d / (22 * 1000) * 3600).round(), geometry: [origin, destination]);
    }
  }

  /// Booking ojek/kurir. Rute OSRM dikirim ke Odoo supaya bisa dipantau.
  Future<BookTripResult> bookTrip({
    required String pickup,
    required String dropoff,
    required double fare,
    String notes = '',
    int driverPartnerId = 0,
    double? originLat,
    double? originLng,
    double? destLat,
    double? destLng,
    int distanceMeters = 0,
    int durationSeconds = 0,
    String paymentMethod = 'cod',
    List<List<double>> routePoints = const [],
    String jobKind = 'ojek',
  }) async {
    try {
      final res = await dio.post<dynamic>('/api/transport/book', data: {
        'pickup': pickup.trim(),
        'dropoff': dropoff.trim(),
        'fare': fare,
        'notes': notes.trim(),
        'jobKind': jobKind,
        if (driverPartnerId > 0) 'driverPartnerId': driverPartnerId,
        if (originLat != null) 'originLat': originLat,
        if (originLng != null) 'originLng': originLng,
        if (destLat != null) 'destLat': destLat,
        if (destLng != null) 'destLng': destLng,
        'distanceMeters': distanceMeters,
        'durationSeconds': durationSeconds,
        'paymentMethod': paymentMethod,
        'routePoints': routePoints.map((p) => [p[0], p[1]]).toList(),
      });
      final data = jsonMap(res);
      if (data['ok'] != true) {
        return BookTripResult(error: (data['error'] as String?) ?? 'Gagal memesan trip.');
      }
      return BookTripResult.fromJson(data);
    } on DioException catch (e) {
      return BookTripResult(error: errorMessage(e, 'Gagal memesan trip.'));
    }
  }

  /// Riwayat trip saya (dua arah) — `GET /api/transport/history`.
  Future<List<TripHistory>> fetchTripHistory() async {
    final res = await dio.get<dynamic>('/api/transport/history');
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Gagal memuat riwayat trip.'}');
    return (data['jobs'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => TripHistory.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }

  /// Buat tautan trip bertoken yang bisa disalin/dibagikan (default 7 hari).
  /// Server yang menandatangani token — klien tidak pernah membuat secret.
  Future<({String? url, String? error, int? expiresAt})> shareTrip(int taskId, {int ttlSeconds = 604800}) async {
    try {
      final res = await dio.post<dynamic>('/api/transport/share', data: {
        'taskId': taskId,
        'expiresIn': ttlSeconds,
      });
      final data = jsonMap(res);
      if (data['ok'] == true) {
        return (
          url: '${data['url'] ?? ''}',
          error: null,
          expiresAt: int.tryParse('${data['expiresAt'] ?? ''}'),
        );
      }
      return (url: null, error: '${data['error'] ?? 'Gagal membuat tautan trip.'}', expiresAt: null);
    } catch (e) {
      return (url: null, error: errorMessage(e, 'Gagal membuat tautan trip.'), expiresAt: null);
    }
  }

  /// Ambil struk asli perjalanan dari tautan WhatsApp/deep-link.
  Future<TripReceipt> fetchTripReceipt(int taskId, {String token = ''}) async {
    final res = await dio.get<dynamic>('/api/transport/share/resolve', queryParameters: {
      'trip': taskId,
      if (token.trim().isNotEmpty) 't': token.trim(),
    });
    final data = jsonMap(res);
    if (data['ok'] != true) {
      throw Exception('${data['error'] ?? 'Struk trip tidak bisa dibuka.'}');
    }
    final raw = data['receipt'];
    if (raw is! Map) throw Exception('Struk trip tidak tersedia.');
    return TripReceipt.fromJson(Map<String, dynamic>.from(raw));
  }

  /// Buka detail trip dari tautan/notifikasi. Token kosong = akses internal lewat sesi.
  Future<TripHistory?> resolveTripShare({required int taskId, String token = ''}) async {
    final res = await dio.get<dynamic>('/api/transport/share/resolve', queryParameters: {
      'trip': taskId,
      if (token.trim().isNotEmpty) 't': token.trim(),
    });
    final data = jsonMap(res);
    if (data['ok'] != true) {
      throw Exception('${data['error'] ?? 'Tautan trip tidak bisa dibuka.'}');
    }
    final raw = data['receipt'] ?? data['trip'];
    if (raw is! Map) return null;
    final payload = Map<String, dynamic>.from(raw);
    payload.putIfAbsent('id', () => payload['taskId'] ?? taskId);
    payload.putIfAbsent('myRole', () => 'customer');
    return TripHistory.fromJson(payload);
  }

  /// Snapshot peta task realtime — server yang memfilter task sesuai role actor.
  /// Filter opsional: [kind] (`ojek_lokal`, `kurir`, `jastip`), [stage]
  /// (`waiting`, `enroute`, `done`), [taskId] untuk mengambil satu task.
  Future<TaskMapSnapshot> fetchTaskMap({String? kind, String? template, String? stage, int? taskId, bool activeOnly = false}) async {
    final params = <String, dynamic>{
      if (kind != null && kind.isNotEmpty) 'kind': kind,
      if (template != null && template.isNotEmpty) 'template': template,
      if (stage != null && stage.isNotEmpty) 'stage': stage,
      if (taskId != null && taskId > 0) 'taskId': taskId,
      if (activeOnly) 'activeOnly': 'true',
    };
    final res = await dio.get<dynamic>('/api/transport/map', queryParameters: params);
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Peta task tidak bisa dimuat.'}');
    return TaskMapSnapshot.fromJson(data);
  }

  /// Beri bintang 1-5 setelah trip selesai. `role`: 'customer' (pemesan nilai ojek) | 'driver' (ojek nilai penumpang).
  Future<String?> rateTrip({required int taskId, required int score, required String role}) async {
    try {
      final res = await dio.post<dynamic>('/api/transport/rate', data: {'taskId': taskId, 'score': score, 'role': role});
      final data = jsonMap(res);
      if (data['ok'] == true) return null;
      return '${data['error'] ?? 'Gagal menyimpan rating.'}';
    } catch (e) {
      return errorMessage(e, 'Gagal menyimpan rating.');
    }
  }

  Future<List<OnlineDriver>> fetchOnlineTransport({String role = 'ojek'}) async {
    final res = await dio.get<dynamic>('/api/transport/online', queryParameters: {'role': role});
    final data = jsonMap(res);
    if (data['ok'] != true) throw Exception('${data['error'] ?? 'Pengemudi tidak bisa dimuat.'}');
    return (data['drivers'] as List? ?? const [])
        .whereType<Map>()
        .map((e) => OnlineDriver.fromJson(Map<String, dynamic>.from(e)))
        .toList();
  }
}
