import 'dart:async';
import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

/// Status toko / jam buka-tutup Namlah (dari `/api/store/status`).
///
/// Keputusan toko buka/tutup dibuat oleh Ratu Pusat di Odoo (per koloni +
/// default global Company → "Jam Toko Namlah"). App menyimpan hasil terakhir
/// di SharedPreferences supaya saat HP offline / jam tutup, keputusan tetap
/// tersedia tanpa jaringan.
class StoreStatus {
  const StoreStatus({
    required this.koloni,
    required this.mode,
    required this.isOpen,
    required this.reason,
    required this.note,
    required this.openHour,
    required this.closeHour,
    required this.serverTime,
    required this.fetchedAt,
  });

  final String koloni;
  final String mode; // auto | always_open | always_closed | maintenance
  final bool isOpen;
  final String reason;
  final String note;
  final double openHour;
  final double closeHour;
  final String serverTime;
  final int fetchedAt;

  factory StoreStatus.fromJson(Map<String, dynamic> json, {int? fetchedAt}) {
    return StoreStatus(
      koloni: '${json['koloni'] ?? ''}',
      mode: '${json['mode'] ?? 'auto'}',
      isOpen: json['isOpen'] == true,
      reason: '${json['reason'] ?? ''}',
      note: '${json['note'] ?? ''}',
      openHour: (json['openHour'] as num?)?.toDouble() ?? 6.0,
      closeHour: (json['closeHour'] as num?)?.toDouble() ?? 22.0,
      serverTime: '${json['serverTime'] ?? ''}',
      fetchedAt: fetchedAt ?? DateTime.now().millisecondsSinceEpoch,
    );
  }

  Map<String, dynamic> toJson() => {
        'koloni': koloni,
        'mode': mode,
        'isOpen': isOpen,
        'reason': reason,
        'note': note,
        'openHour': openHour,
        'closeHour': closeHour,
        'serverTime': serverTime,
        'fetchedAt': fetchedAt,
      };

  static const StoreStatus fallback = StoreStatus(
    koloni: '',
    mode: 'auto',
    isOpen: true,
    reason: 'Status toko belum diketahui (pakai default buka)',
    note: '',
    openHour: 6.0,
    closeHour: 22.0,
    serverTime: '',
    fetchedAt: 0,
  );

  static StoreStatus fromCache(Map<String, dynamic> json) => StoreStatus(
        koloni: '${json['koloni'] ?? ''}',
        mode: '${json['mode'] ?? 'auto'}',
        isOpen: json['isOpen'] == true,
        reason: '${json['reason'] ?? ''}',
        note: '${json['note'] ?? ''}',
        openHour: (json['openHour'] as num?)?.toDouble() ?? 6.0,
        closeHour: (json['closeHour'] as num?)?.toDouble() ?? 22.0,
        serverTime: '${json['serverTime'] ?? ''}',
        fetchedAt: (json['fetchedAt'] as num?)?.toInt() ?? 0,
      );
}

/// Cache status toko per koloni (persist).
class StoreStatusCache {
  static const String _prefix = 'store_status_v1_';

  static Future<StoreStatus?> read(String koloni) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString('$_prefix$koloni');
      if (raw == null || raw.isEmpty) return null;
      return StoreStatus.fromCache(json.decode(raw) as Map<String, dynamic>);
    } catch (_) {
      return null;
    }
  }

  static Future<void> write(StoreStatus status) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('$_prefix${status.koloni}', json.encode(status.toJson()));
    } catch (_) {
      // cache best-effort — jangan gagalkan UX
    }
  }
}
