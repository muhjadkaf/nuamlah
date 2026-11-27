import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Satu akun LokalMart yang tersimpan di perangkat ini.
class SavedAccount {
  const SavedAccount({
    required this.identifier,
    required this.name,
    required this.secret,
    required this.secretType,
    this.semutId,
    this.roleCode,
    this.koloniCode,
    this.savedAt = 0,
  });

  /// Email, nomor HP/WA, atau ID LokalMart — apa pun yang dipakai saat login.
  final String identifier;
  final String name;

  /// Password portal atau PIN 6-digit (tersimpan terenkripsi di keystore).
  final String secret;

  /// 'password' | 'pin'
  final String secretType;
  final String? semutId;
  final String? roleCode;
  final String? koloniCode;
  final int savedAt;

  String get maskedIdentifier {
    final value = identifier.trim();
    if (value.contains('@')) {
      final parts = value.split('@');
      final local = parts.first;
      final keep = local.length <= 3 ? 1 : 3;
      final visible = local.substring(0, keep);
      return '$visible${'*' * (local.length - keep)}@${parts.length > 1 ? parts.last : ''}';
    }
    final digits = value.replaceAll(RegExp(r'\D'), '');
    if (digits.length >= 4) return '•••• ${digits.substring(digits.length - 4)}';
    return value;
  }

  factory SavedAccount.fromJson(Map<String, dynamic> json) => SavedAccount(
        identifier: '${json['identifier'] ?? ''}',
        name: '${json['name'] ?? json['identifier'] ?? ''}',
        secret: '${json['secret'] ?? ''}',
        secretType: '${json['secretType'] ?? 'password'}',
        semutId: json['semutId'] as String?,
        roleCode: json['roleCode'] as String?,
        koloniCode: json['koloniCode'] as String?,
        savedAt: (json['savedAt'] as num?)?.toInt() ?? 0,
      );

  Map<String, dynamic> toJson() => {
        'identifier': identifier,
        'name': name,
        'secret': secret,
        'secretType': secretType,
        'semutId': semutId,
        'roleCode': roleCode,
        'koloniCode': koloniCode,
        'savedAt': savedAt,
      };

  SavedAccount copyWith({
    String? name,
    String? semutId,
    String? roleCode,
    String? koloniCode,
    String? secret,
    String? secretType,
  }) =>
      SavedAccount(
        identifier: identifier,
        name: name ?? this.name,
        secret: secret ?? this.secret,
        secretType: secretType ?? this.secretType,
        semutId: semutId ?? this.semutId,
        roleCode: roleCode ?? this.roleCode,
        koloniCode: koloniCode ?? this.koloniCode,
        savedAt: DateTime.now().millisecondsSinceEpoch,
      );
}

/// Menyimpan daftar akun yang pernah login di perangkat ini (terenkripsi).
class SavedAccountsService {
  const SavedAccountsService();

  static const _key = 'lokalmart_saved_accounts_v1';
  static const _storage = FlutterSecureStorage();

  Future<List<SavedAccount>> load() async {
    try {
      final raw = await _storage.read(key: _key);
      if (raw == null || raw.isEmpty) return const [];
      final decoded = json.decode(raw);
      if (decoded is! List) return const [];
      final accounts = decoded.whereType<Map>().map((e) => SavedAccount.fromJson(Map<String, dynamic>.from(e))).where((a) => a.identifier.isNotEmpty).toList();
      accounts.sort((a, b) => b.savedAt.compareTo(a.savedAt));
      return accounts;
    } catch (_) {
      return const [];
    }
  }

  Future<void> upsert(SavedAccount account) async {
    final list = await load();
    final normalized = account.identifier.trim().toLowerCase();
    final next = [
      account.copyWith(),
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

  Future<void> clear() async {
    await _storage.delete(key: _key);
  }
}
