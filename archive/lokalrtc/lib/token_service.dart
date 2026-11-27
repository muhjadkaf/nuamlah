/// Penerbit access token LiveKit.
///
/// Urutan mode (layar utama / `--dart-define`):
///   1. [JoinMode.token]    — token jadi ditempel manual / `LK_TOKEN`
///   2. [JoinMode.endpoint] — POST ke token endpoint (kompatibel `/api/livekit/token` Odoo)
///   3. [JoinMode.dev]      — DEV LOKAL: mint dengan devkey/secret PUBLIK LiveKit
///                            (default `livekit-server --dev`)
library;

import 'dart:convert';

import 'package:dart_jsonwebtoken/dart_jsonwebtoken.dart';
import 'package:http/http.dart' as http;

import 'config.dart';

class JoinCredentials {
  const JoinCredentials({required this.url, required this.token, required this.room});
  final String url;
  final String token;
  final String room;
}

class CredentialException implements Exception {
  const CredentialException(this.message);
  final String message;
  @override
  String toString() => message;
}

/// Room slug dinormalisasi: lowercase, awalan `namlah-`.
String normalizeRoom(String raw) {
  var s = raw.trim().toLowerCase().replaceAll(RegExp(r'[^a-z0-9-]'), '-');
  s = s.replaceAll(RegExp(r'-+'), '-').replaceAll(RegExp(r'^-|-$'), '');
  if (s.isEmpty) return '';
  return s.startsWith('namlah-') ? s : 'namlah-$s';
}

String _identity() {
  final rand = DateTime.now().microsecondsSinceEpoch.toRadixString(16);
  return 'web-$rand';
}

/// 1) Token jadi — URL wajib diisi (form / LK_URL).
Future<JoinCredentials> fromPrebakedToken({
  required String url,
  required String token,
  required String room,
}) async {
  if (token.trim().isEmpty) {
    throw const CredentialException('Token kosong — tempel token atau isi LK_TOKEN.');
  }
  if (url.trim().isEmpty) {
    throw const CredentialException('URL LiveKit kosong — isi wss://… (mis. wss://rtc.lokal.or.id).');
  }
  return JoinCredentials(url: url.trim(), token: token.trim(), room: room);
}

/// 2) Token endpoint — POST {room, identity, name}; balas {token, url?}.
///    Kompatibel dengan `POST /api/livekit/token` namlah_api (field url/token ada).
Future<JoinCredentials> fromEndpoint({
  required String endpoint,
  required String fallbackUrl,
  required String room,
  required String identity,
  required String name,
}) async {
  http.Response resp;
  try {
    resp = await http
        .post(
          Uri.parse(endpoint.trim()),
          headers: {'Content-Type': 'application/json', 'Accept': 'application/json'},
          body: jsonEncode({'room': room, 'identity': identity, 'name': name}),
        )
        .timeout(const Duration(seconds: 10));
  } catch (e) {
    throw CredentialException('Gagal menghubungi token endpoint: $e');
  }
  Map<String, dynamic> body;
  try {
    body = jsonDecode(resp.body) as Map<String, dynamic>;
  } catch (_) {
    throw CredentialException('Token endpoint membalas bukan JSON (HTTP ${resp.statusCode}).');
  }
  if (resp.statusCode != 200 || body['token'] is! String) {
    final err = (body['error'] ?? 'HTTP ${resp.statusCode}').toString();
    throw CredentialException('Token endpoint menolak: $err');
  }
  final url = ((body['url'] as String?) ?? '').trim();
  final eff = url.isNotEmpty ? url : fallbackUrl.trim();
  if (eff.isEmpty) {
    throw const CredentialException('Endpoint tidak mengirim URL dan LK_URL kosong.');
  }
  return JoinCredentials(url: eff, token: body['token'] as String, room: room);
}

/// 3) DEV LOKAL — JANGAN untuk produksi.
///    devkey/secret PUBLIK default `livekit-server --dev` (dokumentasi resmi LiveKit).
const _devApiKey = 'devkey';
const _devApiSecret = 'secret';

Future<JoinCredentials> fromDevKeys({required String url, required String room, required String name}) async {
  final now = DateTime.now().millisecondsSinceEpoch ~/ 1000;
  final jwt = JWT(
    {
      'iss': _devApiKey,
      'sub': _identity(),
      'nbf': now,
      'exp': now + 3600,
      'name': name.isEmpty ? 'Pengguna Web' : name,
      'video': {
        'room': room,
        'roomJoin': true,
        'roomCreate': true,
        'canPublish': true,
        'canSubscribe': true,
        'canPublishData': true,
      },
    },
    header: {'alg': 'HS256', 'typ': 'JWT'},
  );
  final token = jwt.sign(SecretKey(_devApiSecret));
  final eff = url.trim().isNotEmpty ? url.trim() : 'ws://localhost:7880';
  return JoinCredentials(url: eff, token: token, room: room);
}


