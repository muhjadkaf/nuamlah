/// Wrapper Dio untuk gateway Scent Live Console v1.
///
/// Semua request konsol menjalar ke prefix same-origin
/// `/scent/console/v1/` dengan `Dio(baseUrl: '')`; tidak ada host theater
/// yang dipanggil langsung dari Flutter. Method `legacy*` hanya dipakai alur
/// reward/draft Alkaff lama yang belum punya endpoint gateway.

library;

import 'package:dio/dio.dart';

import 'contracts.dart';

class ScentConsoleException implements Exception {
  const ScentConsoleException(
    this.code,
    this.message, {
    this.target,
    this.supported,
  });

  final String code;
  final String message;
  final String? target;
  final bool? supported;

  factory ScentConsoleException.fromDio(DioException error) {
    final data = error.response?.data;
    if (data is Map) {
      final detail = data['error'];
      if (detail is Map) {
        return ScentConsoleException(
          '${detail['code'] ?? 'UPSTREAM_ERROR'}',
          '${detail['message'] ?? error.message ?? 'Gateway gagal merespons'}',
          target: data['target'] == null ? null : '${data['target']}',
        );
      }
      if (detail != null) {
        return ScentConsoleException(
          'UPSTREAM_ERROR',
          '$detail',
          target: data['target'] == null ? null : '${data['target']}',
        );
      }
    }
    return ScentConsoleException(
      'UPSTREAM_ERROR',
      error.message ?? 'Gateway /scent/console/v1 tidak dapat dijangkau.',
    );
  }

  @override
  String toString() => '[$code] $message';
}

class ScentConsoleApi {
  ScentConsoleApi({Dio? dio})
      : _dio = dio ??
            Dio(BaseOptions(
              baseUrl: '',
              connectTimeout: const Duration(seconds: 10),
              receiveTimeout: const Duration(seconds: 15),
            ));

  static const String prefix = scentGatewayPrefix;

  final Dio _dio;

  void close() => _dio.close();

  Future<Map<String, dynamic>> _get(
    String path, {
    Map<String, dynamic>? queryParameters,
    Map<String, String>? headers,
  }) async {
    try {
      final response = await _dio.get(
        path,
        queryParameters: queryParameters,
        options: Options(headers: headers),
      );
      return _decode(response.data);
    } on DioException catch (error) {
      throw ScentConsoleException.fromDio(error);
    }
  }

  Future<Map<String, dynamic>> _post(
    String path, {
    Map<String, dynamic>? queryParameters,
    Object? data,
    Map<String, String>? headers,
  }) async {
    try {
      final response = await _dio.post(
        path,
        queryParameters: queryParameters,
        data: data,
        options: Options(
          contentType: Headers.jsonContentType,
          headers: headers,
        ),
      );
      return _decode(response.data);
    } on DioException catch (error) {
      throw ScentConsoleException.fromDio(error);
    }
  }

  Map<String, dynamic> _decode(Object? data) {
    if (data is! Map) {
      throw const ScentConsoleException(
        'INVALID_BODY',
        'Respons gateway bukan JSON object.',
      );
    }
    final payload = Map<String, dynamic>.from(data);
    if (payload['ok'] == false) {
      final detail = payload['error'];
      if (detail is Map) {
        throw ScentConsoleException(
          '${detail['code'] ?? 'UPSTREAM_ERROR'}',
          '${detail['message'] ?? 'Permintaan ditolak gateway.'}',
          target: payload['target'] == null ? null : '${payload['target']}',
        );
      }
      throw ScentConsoleException(
        'UPSTREAM_ERROR',
        detail == null ? 'Permintaan ditolak gateway.' : '$detail',
        target: payload['target'] == null ? null : '${payload['target']}',
      );
    }
    return payload;
  }

  /// `GET /targets`
  Future<List<ScentTarget>> fetchTargets() async {
    final payload = await _get('$prefix/targets');
    final targets = parseScentTargets(payload);
    return targets.isEmpty ? fallbackScentTargets : targets;
  }

  /// `GET /capabilities?target=`
  Future<ScentCapabilities> fetchCapabilities(String target) async {
    final payload = await _get(
      '$prefix/capabilities',
      queryParameters: {'target': _target(target)},
    );
    return ScentCapabilities.fromJson(payload);
  }

  /// `GET /control?target=&channel=&since=&limit=`
  Future<Map<String, dynamic>> fetchControl({
    required String target,
    required String channel,
    int? since,
    int? limit,
  }) {
    return _get(
      '$prefix/control',
      queryParameters: <String, dynamic>{
        'target': _target(target),
        'channel': _channel(channel),
        if (since != null) 'since': since,
        if (limit != null) 'limit': limit,
      },
    );
  }

  /// `POST /control?target=&channel=` (body universal bus).
  Future<Map<String, dynamic>> sendControl({
    required String target,
    required String channel,
    required String command,
    Map<String, dynamic> payload = const <String, dynamic>{},
    String source = scentConsoleSource,
  }) {
    return _post(
      '$prefix/control',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
      },
      data: {
        'source': source,
        'command': command,
        'payload': payload,
      },
    );
  }

  /// `POST /control/batch?target=&channel=` — maksimal 20 command.
  Future<Map<String, dynamic>> sendBatch({
    required String target,
    required String channel,
    required List<Map<String, dynamic>> commands,
    String source = scentConsoleSource,
  }) {
    return _post(
      '$prefix/control/batch',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
      },
      data: scentBatchBody(
        channel: channel,
        commands: commands,
        source: source,
      ),
    );
  }

  /// `GET /state?target=&channel=` — selalu dinormalisasi helper kontrak.
  Future<ScentStateSnapshot> fetchState({
    required String target,
    required String channel,
  }) async {
    final payload = await _get(
      '$prefix/state',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
      },
    );
    return ScentStateSnapshot.fromJson(payload);
  }

  /// `POST /state?target=&channel=` (gateway yang menerjemahkan flat/nested).
  Future<Map<String, dynamic>> postState({
    required String target,
    required String channel,
    required Map<String, dynamic> state,
  }) {
    return _post(
      '$prefix/state',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
      },
      data: {'state': state},
    );
  }

  /// `GET /gift-queue?target=&channel=` — `supported:false` untuk ALKAFF.
  Future<Map<String, dynamic>> fetchGiftQueue({
    required String target,
    required String channel,
  }) {
    return _get(
      '$prefix/gift-queue',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
      },
    );
  }

  Future<Map<String, dynamic>> addGiftQueue({
    required String target,
    required String channel,
    required Map<String, dynamic> body,
  }) {
    return _post(
      '$prefix/gift-queue',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
      },
      data: body,
    );
  }

  Future<Map<String, dynamic>> serveGift({
    required String target,
    required String channel,
    required Object id,
  }) {
    return _post(
      '$prefix/gift-queue/serve',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
      },
      data: {'id': id},
    );
  }

  /// `GET /live-events?target=&channel=&since=`
  Future<Map<String, dynamic>> fetchLiveEvents({
    required String target,
    required String channel,
    int since = 0,
    int? limit,
  }) {
    return _get(
      '$prefix/live-events',
      queryParameters: <String, dynamic>{
        'target': _target(target),
        'channel': _channel(channel),
        'since': since,
        if (limit != null) 'limit': limit,
      },
    );
  }

  Future<Map<String, dynamic>> fetchHealth(String target) {
    return _get('$prefix/health', queryParameters: {'target': _target(target)});
  }

  /// `GET /quote/<id>?target=`
  Future<Map<String, dynamic>> fetchQuote(
    String id, {
    required String target,
  }) {
    return _get(
      '$prefix/quote/${Uri.encodeComponent(id)}',
      queryParameters: {'target': _target(target)},
    );
  }

  /// `POST /quote?target=`
  Future<Map<String, dynamic>> createQuote({
    required String target,
    required Map<String, dynamic> body,
  }) {
    return _post(
      '$prefix/quote',
      queryParameters: {'target': _target(target)},
      data: body,
    );
  }

  /// `GET /catalog?target=&keyword=&limit=`
  Future<Map<String, dynamic>> fetchCatalog({
    required String target,
    required String keyword,
    int limit = 3,
  }) {
    return _get(
      '$prefix/catalog',
      queryParameters: {
        'target': _target(target),
        'keyword': keyword,
        'limit': limit,
      },
    );
  }

  /// `GET /presets` — fallback ke preset bawaan bila gateway belum menyediakan.
  Future<List<ScentPreset>> fetchPresets() async {
    final payload = await _get('$prefix/presets');
    return parseScentPresets(payload);
  }

  /// `POST /presets/<id>/apply?target=&channel=` (gateway menjalankan batch).
  Future<Map<String, dynamic>> applyPreset({
    required String target,
    required String channel,
    required String presetId,
  }) {
    return _post(
      '$prefix/presets/${Uri.encodeComponent(presetId)}/apply',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
      },
    );
  }

  /// `GET /theater-url?target=&channel=&orientation=&quality=`
  Future<String> fetchTheaterUrl({
    required String target,
    required String channel,
    String orientation = 'vertical',
    String quality = 'auto',
    String? fallback,
  }) async {
    final payload = await _get(
      '$prefix/theater-url',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
        'orientation': orientation,
        'quality': quality,
      },
    );
    final raw = payload['url'] ?? payload['theaterUrl'] ?? payload['theater_url'];
    final rawText = raw == null ? '' : '$raw';
    return normalizeTheaterUrl(
      rawText,
      channel: channel,
      orientation: orientation,
      quality: quality,
      fallback: fallback ??
          (target == 'alkaff' ? defaultAlkaffTheaterUrl : defaultLokalTheaterUrl),
    );
  }

  /// `GET /live/status?target=&channel=`
  Future<ScentLiveStatus> fetchLiveStatus({
    required String target,
    required String channel,
  }) async {
    final payload = await _get(
      '$prefix/live/status',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
      },
    );
    return ScentLiveStatus.fromJson(payload);
  }

  /// `POST /live/start?target=&channel=` — `signApiKey` diteruskan ke server
  /// tetapi tidak disimpan di state dan tidak disertakan di exception.
  Future<ScentLiveStatus> startLive({
    required String target,
    required String channel,
    required String username,
    String? signApiKey,
  }) async {
    final body = <String, dynamic>{
      'username': username.trim(),
      if (signApiKey != null && signApiKey.trim().isNotEmpty)
        'signApiKey': signApiKey.trim(),
    };
    try {
      final payload = await _post(
        '$prefix/live/start',
        queryParameters: {
          'target': _target(target),
          'channel': _channel(channel),
        },
        data: body,
      );
      return ScentLiveStatus.fromJson(payload);
    } on ScentConsoleException {
      rethrow;
    } on DioException catch (error) {
      throw ScentConsoleException.fromDio(_sanitizeLiveError(error));
    }
  }

  /// `POST /live/stop?target=&channel=`
  Future<ScentLiveStatus> stopLive({
    required String target,
    required String channel,
  }) async {
    final payload = await _post(
      '$prefix/live/stop',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
      },
      data: const <String, dynamic>{},
    );
    return ScentLiveStatus.fromJson(payload);
  }

  /// `GET /coin-drive/state?target=&channel=` — `supported:false` adalah data.
  Future<CoinDriveState> fetchCoinDrive({
    required String target,
    required String channel,
  }) async {
    final payload = await _get(
      '$prefix/coin-drive/state',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
      },
    );
    return CoinDriveState.fromJson(payload);
  }

  /// `POST /coin-drive/prompt?target=&channel=` — cooldown mengembalikan
  /// `allowed:false`, bukan exception.
  Future<Map<String, dynamic>> requestCoinPrompt({
    required String target,
    required String channel,
    String? username,
    String? kind,
  }) {
    return _post(
      '$prefix/coin-drive/prompt',
      queryParameters: {
        'target': _target(target),
        'channel': _channel(channel),
      },
      data: <String, dynamic>{
        if (username != null && username.trim().isNotEmpty)
          'username': username.trim(),
        if (kind != null && kind.trim().isNotEmpty) 'kind': kind.trim(),
      },
    );
  }

  DioException _sanitizeLiveError(DioException error) {
    final request = error.requestOptions;
    final data = request.data;
    if (data is Map && data.containsKey('signApiKey')) {
      final sanitized = Map<String, dynamic>.from(data)..remove('signApiKey');
      request.data = sanitized;
    }
    return error;
  }

  // Alur reward/QR/custom-draft Alkaff masih memakai endpoint lama pada host
  // yang sama. Dibungkus di sini supaya seluruh request tetap terpusat.
  Future<dynamic> legacyGet(
    String path, {
    Map<String, dynamic>? queryParameters,
    Map<String, String>? headers,
  }) async {
    try {
      final response = await _dio.get(
        path,
        queryParameters: queryParameters,
        options: Options(headers: headers),
      );
      return response.data;
    } on DioException catch (error) {
      throw ScentConsoleException.fromDio(error);
    }
  }

  Future<dynamic> legacyPost(
    String path, {
    Object? data,
    Map<String, String>? headers,
  }) async {
    try {
      final response = await _dio.post(
        path,
        data: data,
        options: Options(
          contentType: Headers.jsonContentType,
          headers: headers,
        ),
      );
      return response.data;
    } on DioException catch (error) {
      throw ScentConsoleException.fromDio(error);
    }
  }

  /// Bus Alkaff lama untuk command di luar allowlist gateway
  /// (presenter/speak/robot/reward/customDraft/…), tetap same-origin.
  Future<dynamic> legacyControl({
    required String channel,
    required String command,
    Map<String, dynamic> payload = const <String, dynamic>{},
    String source = alkaffLegacySource,
  }) {
    return legacyPost(
      '/alkaff/control',
      data: {
        'source': source,
        'channel': channel,
        'command': command,
        'payload': payload,
      },
    );
  }

  String _target(String target) {
    final value = target.trim().toLowerCase();
    return value.isEmpty ? 'lokal' : value;
  }

  String _channel(String channel) {
    final value = channel.trim();
    return value.isEmpty ? 'live' : value;
  }
}
