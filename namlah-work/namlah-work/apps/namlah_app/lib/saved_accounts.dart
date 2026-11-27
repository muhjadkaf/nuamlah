import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Satu akun Namlah (portal Odoo) yang tersimpan di perangkat ini.
class SavedAccount {
  const SavedAccount({
    required this.identifier,
    required this.name,
    required this.password,
    this.semutId,
    this.roleCode,
    this.koloniCode,
    this.savedAt = 0,
  });

  /// Email / login portal yang dipakai saat login.
  final String identifier;
  final String name;

  /// Password portal (tersimpan terenkripsi di keystore Android).
  final String password;
  final String? semutId;
  final String? roleCode;
  final String? koloniCode;
  final int savedAt;

  String get initials {
    final parts = name.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
    if (parts.isEmpty) return 'N';
    if (parts.length == 1) return parts.first.substring(0, 1).toUpperCase();
    return (parts.first.substring(0, 1) + parts[1].substring(0, 1)).toUpperCase();
  }

  String get maskedIdentifier {
    final value = identifier.trim();
    if (!value.contains('@')) return value;
    final local = value.split('@').first;
    final keep = local.length <= 3 ? 1 : 3;
    return '${local.substring(0, keep)}${'*' * (local.length - keep)}@${value.split('@').last}';
  }

  factory SavedAccount.fromJson(Map<String, dynamic> json) => SavedAccount(
        identifier: '${json['identifier'] ?? ''}',
        name: '${json['name'] ?? json['identifier'] ?? ''}',
        password: '${json['password'] ?? ''}',
        semutId: json['semutId'] as String?,
        roleCode: json['roleCode'] as String?,
        koloniCode: json['koloniCode'] as String?,
        savedAt: (json['savedAt'] as num?)?.toInt() ?? 0,
      );

  Map<String, dynamic> toJson() => {
        'identifier': identifier,
        'name': name,
        'password': password,
        'semutId': semutId,
        'roleCode': roleCode,
        'koloniCode': koloniCode,
        'savedAt': savedAt,
      };
}

/// Daftar akun yang pernah login di perangkat ini (terenkripsi).
/// Migrasi otomatis dari mode lama "Ingat saya" (single account) saat pertama dipakai.
class SavedAccountsService {
  const SavedAccountsService();

  static const _key = 'namlah_saved_accounts_v1';
  static const _storage = FlutterSecureStorage();

  // Kunci lama (single-account) — dimigrasikan lalu dihapus.
  static const _legacyLogin = 'remembered_login';
  static const _legacyPassword = 'remembered_password';

  Future<List<SavedAccount>> load() async {
    try {
      final raw = await _storage.read(key: _key);
      if (raw == null || raw.isEmpty) {
        return await _migrateLegacy();
      }
      final decoded = json.decode(raw);
      if (decoded is! List) return const [];
      final accounts = decoded.whereType<Map>().map((e) => SavedAccount.fromJson(Map<String, dynamic>.from(e))).where((a) => a.identifier.isNotEmpty).toList()
        ..sort((a, b) => b.savedAt.compareTo(a.savedAt));
      return accounts;
    } catch (_) {
      return const [];
    }
  }

  /// Pindahkan kredensial "Ingat saya" versi lama ke daftar baru (sekali saja).
  Future<List<SavedAccount>> _migrateLegacy() async {
    try {
      final login = await _storage.read(key: _legacyLogin);
      final password = await _storage.read(key: _legacyPassword);
      if (login == null || login.isEmpty || password == null || password.isEmpty) return const [];
      final account = SavedAccount(
        identifier: login.trim(),
        name: login.trim(),
        password: password,
        savedAt: DateTime.now().millisecondsSinceEpoch,
      );
      final migrated = [account];
      await _storage.write(key: _key, value: json.encode(migrated.map((e) => e.toJson()).toList()));
      await _storage.delete(key: _legacyLogin);
      await _storage.delete(key: _legacyPassword);
      return migrated;
    } catch (_) {
      return const [];
    }
  }

  Future<void> upsert(SavedAccount account) async {
    final list = await load();
    final normalized = account.identifier.trim().toLowerCase();
    final next = [
      SavedAccount(
        identifier: account.identifier.trim(),
        name: account.name,
        password: account.password,
        semutId: account.semutId,
        roleCode: account.roleCode,
        koloniCode: account.koloniCode,
        savedAt: DateTime.now().millisecondsSinceEpoch,
      ),
      ...list.where((a) => a.identifier.trim().toLowerCase() != normalized),
    ];
    await _storage.write(key: _key, value: json.encode(next.map((e) => e.toJson()).toList()));
  }

  Future<void> remove(String identifier) async {
    final list = await load();
    final normalized = identifier.trim().toLowerCase();
    final next = list.where((a) => a.identifier.trim().toLowerCase() != normalized).toList();
    await _storage.write(key: _key, value: json.encode(next.map((e) => e.toJson()).toList()));
  }

  /// Perbarui password tersimpan untuk akun dengan login tertentu (mis. setelah ganti password).
  Future<void> updatePasswordFor(String login, String newPassword) async {
    final list = await load();
    final normalized = login.trim().toLowerCase();
    final next = list.map((a) => a.identifier.trim().toLowerCase() == normalized
        ? SavedAccount(
            identifier: a.identifier,
            name: a.name,
            password: newPassword,
            semutId: a.semutId,
            roleCode: a.roleCode,
            koloniCode: a.koloniCode,
            savedAt: a.savedAt,
          )
        : a).toList();
    await _storage.write(key: _key, value: json.encode(next.map((e) => e.toJson()).toList()));
  }

  Future<void> clear() async {
    await _storage.delete(key: _key);
    // Bersihkan juga sisa mode lama agar tidak "hidup lagi".
    try {
      await _storage.delete(key: _legacyLogin);
      await _storage.delete(key: _legacyPassword);
    } catch (_) {}
  }
}
