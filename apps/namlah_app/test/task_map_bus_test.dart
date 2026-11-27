import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:namlah/services/task_map_bus.dart';

class _StubAdapter implements HttpClientAdapter {
  _StubAdapter(this.responses);

  final List<Map<String, dynamic>> responses;
  final List<Map<String, dynamic>> requests = <Map<String, dynamic>>[];

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    final data = options.data;
    requests.add(data is Map ? Map<String, dynamic>.from(data) : <String, dynamic>{});
    final index = requests.length - 1;
    final body = responses[index < responses.length ? index : responses.length - 1];
    return ResponseBody.fromString(
      jsonEncode(body),
      200,
      headers: {'content-type': ['application/json']},
    );
  }

  @override
  void close({bool force = false}) {}
}

void main() {
  test('TaskMapBus mengirim JSON-RPC dengan is_first_poll & last, lalu memancarkan update', () async {
    final adapter = _StubAdapter([
      {
        'jsonrpc': '2.0',
        'id': 1,
        'result': {
          'channels': ['broadcast'],
          'notifications': [
            {
              'id': 43,
              'message': {
                'type': 'namlah.task_update',
                'payload': {'taskId': 812, 'revision': 1732100000, 'stage': 'enroute', 'ts': 1732100000},
              },
            },
            {
              'id': 44,
              'message': {'type': 'namlah.other_event', 'payload': {}},
            },
          ],
        },
      },
      {
        'jsonrpc': '2.0',
        'id': 2,
        'result': {'channels': ['broadcast'], 'notifications': const []},
      },
    ]);
    final dio = Dio(BaseOptions(baseUrl: 'http://localhost'))..httpClientAdapter = adapter;
    final bus = TaskMapBus(dio);

    final updateFuture = bus.updates.first.timeout(const Duration(seconds: 3));
    bus.start(last: 42, pollInterval: const Duration(milliseconds: 10));

    final update = await updateFuture;
    expect(update.taskId, 812);
    expect(update.stage, 'enroute');
    expect(update.revision, 1732100000);

    await Future<void>.delayed(const Duration(milliseconds: 60));
    await bus.dispose();

    expect(adapter.requests, isNotEmpty);
    final first = adapter.requests.first;
    expect(first['jsonrpc'], '2.0');
    expect(first['method'], 'call');
    final params = Map<String, dynamic>.from(first['params'] as Map);
    expect(params['is_first_poll'], isTrue);
    expect(params['last'], 42);
    expect(params['channels'], isEmpty);

    if (adapter.requests.length > 1) {
      final second = Map<String, dynamic>.from(adapter.requests[1]['params'] as Map);
      expect(second['is_first_poll'], isFalse);
      expect(second['last'], 44);
    }
  });
}
