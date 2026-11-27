part of '../namlah_api.dart';

mixin NamlahApiAuthPin on NamlahApiContract {
  Future<String?> loginPin(String identifier, String pin) async {
    try {
      final res = await dio.post<dynamic>('/api/auth/login', data: {'identifier': identifier.trim(), 'pin': pin.trim()});
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Login dengan PIN gagal.'}';
      await checkSession();
      return null;
    } catch (e) {
      return errorMessage(e, 'Login PIN gagal karena gangguan koneksi.');
    }
  }

  /// Set / ganti PIN 6-digit. Verifikasi dengan PIN lama bila tersedia,
  /// atau dengan password portal (untuk akun lama yang punya password).
  Future<String?> changePin({String? currentPassword, String? currentPin, required String pin}) async {
    try {
      final res = await dio.post<dynamic>('/api/auth/pin', data: {
        'currentPassword': currentPassword,
        'currentPin': currentPin,
        'pin': pin,
      });
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Gagal menyimpan PIN.'}';
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal menyimpan PIN karena gangguan koneksi.');
    }
  }

  /// Apakah akun yang sedang sesi sudah punya PIN.
  /// Mengembalikan `null` bila status tidak bisa dimuat (jaringan/server) —
  /// pembeda antara "belum ada PIN" dan "gagal memeriksa".
  Future<bool?> fetchPinStatus() async {
    try {
      final res = await dio.get<dynamic>('/api/auth/pin');
      final data = jsonMap(res);
      return data['enabled'] == true;
    } catch (_) {
      return null;
    }
  }

  /// Hapus PIN. Verifikasi dengan PIN lama (bila ada) atau password portal.
  Future<String?> deletePin({String? currentPassword, String? currentPin}) async {
    try {
      final res = await dio.delete<dynamic>('/api/auth/pin', data: {'currentPassword': currentPassword, 'currentPin': currentPin});
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Gagal menghapus PIN.'}';
      await checkSession();
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal menghapus PIN karena gangguan koneksi.');
    }
  }

  /// Atur / ganti nama sapaan (panggilan) — string kosong = hapus.
  Future<String?> setNamaSapaan(String value) async {
    try {
      final trimmed = value.trim();
      final res = trimmed.isEmpty
          ? await dio.delete<dynamic>('/api/auth/sapaan')
          : await dio.post<dynamic>('/api/auth/sapaan', data: {'namaSapaan': trimmed});
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Gagal menyimpan nama sapaan.'}';
      await checkSession();
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal menyimpan nama sapaan karena gangguan koneksi.');
    }
  }

  /// Foto profil partner LokalMart (base64) — untuk kartu member.
  Future<Uint8List?> fetchAvatarBytes() async {
    try {
      final res = await dio.get<dynamic>('/api/auth/avatar');
      final data = jsonMap(res);
      if (data['ok'] != true || data['image'] is! String) return null;
      return base64Decode(data['image'] as String);
    } catch (_) {
      return null;
    }
  }


  /// Daftar akun LokalMart (jadi member di koloni pilihan; dibuat sebagai
  /// portal user di Odoo). Mengembalikan pesan error, atau null bila sukses.
  /// Login portal = nomor telepon; PIN 6 digit dikirim via Telegram
  /// (atau lewat tautan t.me saat menekan /start di bot).
  Future<String?> register({
    required String displayName,
    required String phone,
    required String koloniCode,
  }) async {
    try {
      final res = await dio.post<dynamic>('/api/semut/register', data: {
        'displayName': displayName.trim(),
        'phone': phone.trim(),
        'koloniCode': koloniCode,
      });
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Pendaftaran gagal. Coba lagi.'}';
      lastRegistered = (
        semutId: '${data['semutId'] ?? ''}',
        portalLogin: '${data['portalLogin'] ?? ''}',
        pinChannel: '${data['pinChannel'] ?? 'pending'}',
        telegramLinkUrl: '${data['telegramLinkUrl'] ?? ''}',
      );
      return null;
    } catch (e) {
      return errorMessage(e, 'Pendaftaran gagal karena gangguan koneksi.');
    }
  }

  /// Ganti password akun (verifikasi password lama di server).
  /// Mengembalikan pesan error, atau null bila sukses.
  Future<String?> changePassword({required String currentPassword, required String newPassword}) async {
    try {
      final res = await dio.post<dynamic>('/api/auth/change-password', data: {
        'currentPassword': currentPassword,
        'newPassword': newPassword,
      });
      final data = jsonMap(res);
      if (data['ok'] != true) return '${data['error'] ?? 'Gagal mengganti password.'}';
      return null;
    } catch (e) {
      return errorMessage(e, 'Gagal mengganti password karena gangguan koneksi.');
    }
  }
}
