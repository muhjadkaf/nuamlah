import 'dart:convert';
import 'dart:io';

import 'package:cookie_jar/cookie_jar.dart';
import 'package:dio/dio.dart';
import 'package:dio_cookie_manager/dio_cookie_manager.dart';
import 'package:flutter/foundation.dart';
import 'package:path_provider/path_provider.dart';

import 'session_identity.dart';

/// Base HTTP client untuk semua app Namlah/LokalMart.
///
/// Berisi bagian yang dulunya di-fork-copy di tiap app:
/// dio + PersistentCookieJar, `jsonMap`, `errorMessage`, `init`,
/// `clearLocalSessionData`, `checkSession`, `login`, `logout`.
///
/// Subclass menambahkan endpoint spesifik app (mis. /api/umkm/*, /api/driver/*)
/// dan menyimpan state app-spesifik di field sendiri.
abstract class NamlahApiClientBase extends ChangeNotifier {
  NamlahApiClientBase({
    required this.baseUrl,
    Duration connectTimeout = const Duration(seconds: 15),
    Duration receiveTimeout = const Duration(seconds: 90),
  }) : dio = Dio(
          BaseOptions(
            baseUrl: baseUrl,
            headers: const {'Accept': 'application/json'},
            connectTimeout: connectTimeout,
            receiveTimeout: receiveTimeout,
          ),
        );

  final String baseUrl;
  late final Dio dio;
  PersistCookieJar? _jar;

  SessionIdentity? identity;
  String? lastError;

  Future<void> init() async {
    CookieJar jar;
    if (kIsWeb) {
      jar = CookieJar();
    } else {
      try {
        final support = await getApplicationSupportDirectory();
        final dir = Directory('${support.path}${Platform.pathSeparator}cookies');
        await dir.create(recursive: true);
        final persistent = PersistCookieJar(storage: FileStorage(dir.path), ignoreExpires: false);
        _jar = persistent;
        jar = persistent;
      } catch (e) {
        debugPrint('ApiClient: cookie store gagal, sesi tidak tersimpan persistent: $e');
        jar = CookieJar();
      }
    }
    dio.interceptors.add(CookieManager(jar));
  }

  /// Daftar cookie sesi yang tersimpan untuk [url] — dipakai untuk menyuntik
  /// sesi ke WebView/iframe (mis. embed Discuss di app). Hanya cookie httpOnly
  /// untuk host yang sama; kosong di web (browser mengelola cookie sendiri).
  Future<List<Cookie>> cookiesFor(String url) async {
    final jar = _jar;
    if (jar == null) return const [];
    try {
      return await jar.loadForRequest(Uri.parse(url));
    } catch (e) {
      debugPrint('ApiClient: gagal memuat cookie: $e');
      return const [];
    }
  }

  Future<void> clearLocalSessionData() async {
    try {
      await _jar?.deleteAll();
    } catch (e) {
      debugPrint('ApiClient: gagal menghapus cookie: $e');
    }
    identity = null;
    await onClearLocalSession();
    notifyListeners();
  }

  /// Hook: dipanggil sebelum notifyListeners() saat sesi lokal dibersihkan.
  /// Subclass menaruh pembersihan state spesifik app di sini (mis. `store = null`).
  Future<void> onClearLocalSession() async {}

  Map<String, dynamic> jsonMap(Response response) {
    final data = response.data;
    if (data is Map<String, dynamic>) return data;
    if (data is Map) return Map<String, dynamic>.from(data);
    if (data is String && data.isNotEmpty) {
      try {
        final decoded = json.decode(data);
        if (decoded is Map) return Map<String, dynamic>.from(decoded);
      } catch (e) {
        debugPrint('ApiClient: body bukan JSON valid (${data.length} char): ${data.substring(0, data.length > 120 ? 120 : data.length)}');
      }
    }
    return <String, dynamic>{};
  }

  String errorMessage(Object error, [String fallback = 'Terjadi gangguan jaringan.']) {
    if (error is DioException) {
      final data = error.response?.data;
      if (data is Map && data['error'] is String) return data['error'] as String;
      if (data is List<int>) {
        try {
          final decoded = json.decode(utf8.decode(data));
          if (decoded is Map && decoded['error'] is String) return decoded['error'] as String;
        } catch (e) {
          debugPrint('ApiClient: body error tidak bisa didekode: $e');
        }
      }
      if (error.type == DioExceptionType.connectionTimeout || error.type == DioExceptionType.receiveTimeout) {
        return 'Koneksi lambat/timeout — coba lagi saat sinyal membaik.';
      }
    }
    final text = error.toString();
    return text.length > 180 ? fallback : text.replaceFirst('Exception: ', '');
  }

  Future<bool> checkSession() async {
    try {
      lastError = null;
      final res = await dio.get<dynamic>('/api/auth/session');
      final data = jsonMap(res);
      if (data['authenticated'] != true) {
        identity = const SessionIdentity.unauthenticated();
        notifyListeners();
        return false;
      }
      String? semutId;
      String? koloniCode;
      String? roleCode;
      int? partnerId;
      int? uid;
      String? name;
      String? login;
      bool verified = false;
      List<String> roleCodes = const [];
      List<({String roleCode, String koloniCode})> memberships = const [];
      bool centralAccess = false;
      bool hasActiveMembership = false;
      try {
        final idRes = await dio.get<dynamic>('/api/auth/identity');
        final idData = jsonMap(idRes);
        if (idData['ok'] == true) {
          semutId = idData['semutId'] as String?;
          koloniCode = idData['koloniCode'] as String?;
          roleCode = idData['roleCode'] as String?;
          partnerId = (idData['partnerId'] as num?)?.toInt();
          uid = (idData['uid'] as num?)?.toInt();
          name = idData['name'] as String?;
          login = idData['login'] as String?;
          verified = true;
          roleCodes = (idData['roleCodes'] as List? ?? const [])
              .map((e) => '$e')
              .toList();
          memberships = (idData['memberships'] as List? ?? const [])
              .whereType<Map>()
              .map((e) {
                final m = Map<String, dynamic>.from(e);
                return (
                  roleCode: '${m['roleCode'] ?? ''}',
                  koloniCode: '${m['koloniCode'] ?? ''}',
                );
              })
              .where((m) => m.roleCode.isNotEmpty)
              .toList();
          centralAccess = idData['centralAccess'] == true;
          hasActiveMembership = idData['hasActiveMembership'] == true ||
              memberships.isNotEmpty ||
              (semutId?.trim().isNotEmpty ?? false);
        }
      } catch (e) {
        // Odoo tidak terjangkau — sesi cookie masih valid; catat penyebabnya.
        debugPrint('ApiClient: identity gagal dimuat: $e');
      }
      identity = SessionIdentity(
        authenticated: true,
        name: name,
        login: login,
        uid: uid,
        verified: verified,
        semutId: semutId,
        koloniCode: koloniCode,
        roleCode: roleCode,
        partnerId: partnerId,
        roleCodes: roleCodes,
        memberships: memberships,
        centralAccess: centralAccess,
        hasActiveMembership: hasActiveMembership,
      );
      notifyListeners();
      return true;
    } catch (e) {
      lastError = errorMessage(e, 'Sesi tidak bisa diverifikasi.');
      notifyListeners();
      return false;
    }
  }

  Future<String?> login(String loginValue, String password) async {
    try {
      final res = await dio.post<dynamic>('/api/auth/login', data: {'login': loginValue, 'password': password});
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Login gagal.'}';
      await checkSession();
      return null;
    } catch (e) {
      return errorMessage(e, 'Login gagal karena gangguan koneksi.');
    }
  }

  /// Login auto-deteksi: 6 digit angka → coba jalur PIN dulu, lalu jatuh ke password;
  /// non-6-digit → langsung jalur password. Identifier boleh Semut-ID, HP, ref, atau email.
  Future<String?> loginAuto(String identifier, String secret) async {
    final isSixDigit = RegExp(r'^\d{6}$').hasMatch(secret);
    if (isSixDigit) {
      try {
        final res = await dio.post<dynamic>('/api/auth/login', data: {'login': identifier, 'pin': secret});
        final data = jsonMap(res);
        if (data['ok'] == true) {
          await checkSession();
          return null;
        }
      } catch (e) {
        // Lanjut coba password — bisa jadi 6 digit itu memang password.
        debugPrint('ApiClient: login PIN gagal, coba jalur password: $e');
      }
    }
    return login(identifier, secret);
  }

  /// Logout. Mengembalikan true bila sesi server juga ditutup.
  Future<bool> logout() async {
    var serverOk = true;
    try {
      await dio.post<dynamic>('/api/auth/logout');
    } catch (e) {
      serverOk = false;
      debugPrint('ApiClient: logout server gagal - sesi server mungkin masih aktif: $e');
    }
    await clearLocalSessionData();
    return serverOk;
  }
}
