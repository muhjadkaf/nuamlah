import 'dart:async';
import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';

/// Sinyal perubahan task dari Odoo Bus. Sengaja TIDAK membawa koordinat/nama/
/// tarif — klien wajib refetch `/api/transport/map` yang sudah difilter server.
class TaskMapBusUpdate {
  const TaskMapBusUpdate({
    required this.taskId,
    required this.revision,
    required this.stage,
    required this.ts,
  });

  final int taskId;
  final int revision;
  final String stage;
  final int ts;

  factory TaskMapBusUpdate.fromJson(Map<String, dynamic> json) => TaskMapBusUpdate(
        taskId: (json['taskId'] as num?)?.toInt() ?? 0,
        revision: (json['revision'] as num?)?.toInt() ?? 0,
        stage: '${json['stage'] ?? ''}',
        ts: (json['ts'] as num?)?.toInt() ?? 0,
      );

  @override
  String toString() => 'TaskMapBusUpdate(taskId: $taskId, stage: $stage, rev: $revision)';
}

/// Status koneksi bus — dipakai UI untuk menampilkan indikator Live/reconnect.
enum TaskMapBusStatus { idle, connected, reconnecting, sessionExpired, stopped }

/// Klien Odoo 20 Bus via `/websocket/peek_notifications` (JSON-RPC).
///
/// Ini tetap Odoo Bus (channel `res.users` dari sesi, bukan endpoint task),
/// dengan jeda singkat antar `peek` — jauh lebih responsif daripada polling
/// data task lama. Poll pertama wajib `is_first_poll:true`; bila sesi habis,
/// Odoo mengembalikan SessionExpiredException dan klien berhenti sampai login ulang.
class TaskMapBus {
  TaskMapBus(this._dio);

  final Dio _dio;

  final StreamController<TaskMapBusUpdate> _updates = StreamController<TaskMapBusUpdate>.broadcast();
  final StreamController<TaskMapBusStatus> _status = StreamController<TaskMapBusStatus>.broadcast();

  Stream<TaskMapBusUpdate> get updates => _updates.stream;
  Stream<TaskMapBusStatus> get status => _status.stream;

  bool _running = false;
  bool _wasDisconnected = false;
  bool _firstPoll = true;
  int _id = 0;
  int _last = 0;
  Duration _pollInterval = const Duration(seconds: 2);
  Duration _backoff = const Duration(seconds: 2);

  /// Mulai langganan. [last] sebaiknya `snapshot.busLastId` dari fetch awal.
  void start({int last = 0, Duration? pollInterval}) {
    if (_running) return;
    _running = true;
    _firstPoll = true;
    _last = last > 0 ? last : 0;
    _backoff = const Duration(seconds: 2);
    if (pollInterval != null) _pollInterval = pollInterval;
    _status.add(TaskMapBusStatus.connected);
    unawaited(_loop());
  }

  void stop() {
    if (!_running) return;
    _running = false;
    _status.add(TaskMapBusStatus.stopped);
  }

  Future<void> dispose() async {
    stop();
    await _updates.close();
    await _status.close();
  }

  Future<void> _loop() async {
    while (_running) {
      try {
        final received = await _peek();
        if (!_running) return;
        _backoff = const Duration(seconds: 2);
        if (_wasDisconnected) {
          _wasDisconnected = false;
          _status.add(TaskMapBusStatus.connected);
        }
        for (final update in received) {
          if (update.taskId > 0) _updates.add(update);
        }
        await _wait(_pollInterval);
      } on _SessionExpired {
        if (!_running) return;
        _status.add(TaskMapBusStatus.sessionExpired);
        _running = false;
      } catch (e) {
        if (!_running) return;
        debugPrint('TaskMapBus: peek gagal: $e');
        _wasDisconnected = true;
        _status.add(TaskMapBusStatus.reconnecting);
        await _wait(_backoff);
        _backoff = Duration(seconds: (_backoff.inSeconds * 2).clamp(2, 30));
      }
    }
  }

  Future<List<TaskMapBusUpdate>> _peek() async {
    final id = ++_id;
    final isFirst = _firstPoll;
    _firstPoll = false;
    final res = await _dio.post<dynamic>(
      '/websocket/peek_notifications',
      data: {
        'jsonrpc': '2.0',
        'method': 'call',
        'id': id,
        'params': {
          // Server otomatis menambah partner + res.users + group dari session.uid.
          'channels': <String>[],
          'last': _last,
          'is_first_poll': isFirst,
        },
      },
      options: Options(
        headers: const {'Content-Type': 'application/json'},
        // `peek` mengembalikan seketika; beri ruang untuk jaringan lambat.
        receiveTimeout: const Duration(seconds: 30),
        sendTimeout: const Duration(seconds: 15),
      ),
    );

    final body = _asMap(res.data);
    final error = body['error'];
    if (error != null) {
      final message = _errorMessage(error);
      if (_isSessionExpired(message)) throw _SessionExpired(message);
      throw Exception(message);
    }

    final result = _asMap(body['result']);
    final notifications = result['notifications'];
    final updates = <TaskMapBusUpdate>[];
    if (notifications is List) {
      for (final raw in notifications) {
        final notif = _asMap(raw);
        final notifId = (notif['id'] as num?)?.toInt() ?? 0;
        if (notifId > _last) _last = notifId;
        final message = _asMap(notif['message']);
        if (message['type'] != 'namlah.task_update') continue;
        final payload = _asMap(message['payload']);
        final update = TaskMapBusUpdate.fromJson(payload);
        if (update.taskId > 0) updates.add(update);
      }
    }
    return updates;
  }

  Future<void> _wait(Duration duration) async {
    final completer = Completer<void>();
    final timer = Timer(duration, () {
      if (!completer.isCompleted) completer.complete();
    });
    await completer.future;
    timer.cancel();
  }

  static Map<String, dynamic> _asMap(Object? value) {
    if (value is Map<String, dynamic>) return value;
    if (value is Map) return Map<String, dynamic>.from(value);
    if (value is String && value.isNotEmpty) {
      try {
        final decoded = json.decode(value);
        if (decoded is Map) return Map<String, dynamic>.from(decoded);
      } catch (_) {}
    }
    return <String, dynamic>{};
  }

  static String _errorMessage(Object error) {
    final map = _asMap(error);
    final data = _asMap(map['data']);
    final message = map['message'] ?? data['message'] ?? map['name'] ?? data['name'] ?? error;
    return '$message';
  }

  static bool _isSessionExpired(String message) {
    final lower = message.toLowerCase();
    return lower.contains('sessionexpired') ||
        lower.contains('session expired') ||
        lower.contains('session telah berakhir') ||
        lower.contains('sesi');
  }
}

class _SessionExpired implements Exception {
  const _SessionExpired(this.message);
  final String message;

  @override
  String toString() => message;
}
