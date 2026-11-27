import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Penyimpanan kredensial login (username + password) di secure storage
/// perangkat — dipakai fitur "Ingat saya" di layar login.
///
/// Android: tersimpan di Keystore-backed storage. Tidak pernah ditulis ke
/// penyimpanan biasa/log. Hapus dengan [CredentialStore.clear].
class CredentialStore {
  static const _storage = FlutterSecureStorage();
  static const _kLogin = 'remembered_login';
  static const _kPassword = 'remembered_password';

  /// Kredensial tersimpan, atau null bila tidak ada / gagal dibaca.
  static Future<({String login, String password})?> load() async {
    try {
      final login = await _storage.read(key: _kLogin);
      final password = await _storage.read(key: _kPassword);
      if (login == null || login.isEmpty || password == null || password.isEmpty) return null;
      return (login: login, password: password);
    } catch (_) {
      return null;
    }
  }

  static Future<void> save({required String login, required String password}) async {
    try {
      await _storage.write(key: _kLogin, value: login);
      await _storage.write(key: _kPassword, value: password);
    } catch (_) {
      /* gagal simpan — biarkan saja, login tetap jalan */
    }
  }

  /// Perbarui password tersimpan (mis. setelah ganti password) tanpa mengubah login.
  static Future<void> updatePassword(String newPassword) async {
    try {
      final login = await _storage.read(key: _kLogin);
      if (login == null || login.isEmpty) return; // tidak diingat — jangan buat entri baru
      await _storage.write(key: _kPassword, value: newPassword);
    } catch (_) {
      /* abaikan */
    }
  }

  static Future<bool> exists() async {
    try {
      final login = await _storage.read(key: _kLogin);
      return login != null && login.isNotEmpty;
    } catch (_) {
      return false;
    }
  }

  static Future<void> clear() async {
    try {
      await _storage.delete(key: _kLogin);
      await _storage.delete(key: _kPassword);
    } catch (_) {
      /* abaikan */
    }
  }
}
