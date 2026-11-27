import 'dart:convert';
import 'dart:math';

import 'package:crypto/crypto.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Binding perangkat: HP + identitas semut tersimpan aman di keystore;
/// password/PIN tidak pernah disimpan — hanya hash PIN + salt perangkat.
class CustomerAccount {
  const CustomerAccount({
    required this.identifier,
    required this.name,
    required this.pinHash,
    required this.salt,
    this.semutId,
    this.koloniCode = 'lokalmart',
    this.pinLength = 6,
    this.savedAt = 0,
  });

  /// HP ternormalisasi (628xx…) yang dipakai saat login portal.
  final String identifier;
  final String name;

  /// SHA-256(pin + salt) — tidak bisa dibalik menjadi PIN.
  final String pinHash;
  final String salt;

  final String? semutId;
  final String koloniCode;
  final int pinLength;
  final int savedAt;

  factory CustomerAccount.fromJson(Map<String, dynamic> json) => CustomerAccount(
        identifier: '${json['identifier'] ?? ''}',
        name: '${json['name'] ?? json['identifier'] ?? ''}',
        pinHash: '${json['pinHash'] ?? ''}',
        salt: '${json['salt'] ?? ''}',
        semutId: json['semutId'] as String?,
        koloniCode: '${json['koloniCode'] ?? 'lokalmart'}',
        pinLength: (json['pinLength'] as num?)?.toInt() ?? 6,
        savedAt: (json['savedAt'] as num?)?.toInt() ?? 0,
      );

  Map<String, dynamic> toJson() => {
        'identifier': identifier,
        'name': name,
        'pinHash': pinHash,
        'salt': salt,
        'semutId': semutId,
        'koloniCode': koloniCode,
        'pinLength': pinLength,
        'savedAt': savedAt,
      };
}

/// PIN tidak pernah meninggalkan perangkat kecuali dikirim ke /api/auth/pin
/// saat mengganti PIN (untuk sinkronisasi dengan gerbang server).
class CustomerAuthStore {
  const CustomerAuthStore();

  static const _key = 'lokalmart_account_v1';
  static const _storage = FlutterSecureStorage();

  static String hashPin(String pin, String salt) => sha256.convert(utf8.encode('$pin.$salt')).toString();

  static String randomSalt(int length) {
    final random = Random.secure();
    const alphabet = 'abcdefghijklmnopqrstuvwxyz0123456789';
    return List.generate(length, (_) => alphabet[random.nextInt(alphabet.length)]).join();
  }

  /// Simpan / ganti binding HP + PIN di perangkat ini.
  Future<CustomerAccount> bind({
    required String identifier,
    required String name,
    required String pin,
    String? semutId,
    String koloniCode = 'lokalmart',
    int? pinLength,
  }) async {
    final salt = randomSalt(24);
    final account = CustomerAccount(
      identifier: identifier.trim(),
      name: name.trim(),
      pinHash: hashPin(pin, salt),
      salt: salt,
      semutId: semutId,
      koloniCode: koloniCode,
      pinLength: pinLength ?? pin.length,
      savedAt: DateTime.now().millisecondsSinceEpoch,
    );
    await _storage.write(key: _key, value: jsonEncode(account.toJson()));
    return account;
  }

  /// Baca binding saat ini (null bila belum ada / rusak / terhapus).
  Future<CustomerAccount?> load() async {
    try {
      final raw = await _storage.read(key: _key);
      if (raw == null || raw.isEmpty) return null;
      final decoded = jsonDecode(raw);
      if (decoded is! Map) return null;
      return CustomerAccount.fromJson(Map<String, dynamic>.from(decoded));
    } catch (_) {
      return null;
    }
  }

  Future<bool> verify(String pin) async {
    final account = await load();
    if (account == null) return false;
    if (account.pinHash.isEmpty || account.salt.isEmpty) return false;
    return hashPin(pin, account.salt) == account.pinHash;
  }

  /// Aktualisasi PIN (tanpa ganti HP): lokal saham lama → hash baru.
  Future<CustomerAccount?> changePin({required String oldPin, required String newPin}) async {
    final account = await load();
    if (account == null) return null;
    if (hashPin(oldPin, account.salt) != account.pinHash) return null;
    return bind(
      identifier: account.identifier,
      name: account.name,
      pin: newPin,
      semutId: account.semutId,
      koloniCode: account.koloniCode,
      pinLength: newPin.length,
    );
  }

  /// Hapus binding (mis. "Bukan HP saya — ganti akun").
  Future<void> unbind() => _storage.delete(key: _key);
}
