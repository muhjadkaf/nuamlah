import 'dart:async';
import 'dart:convert';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'models/offline_order.dart';

/// Persist + notifier untuk service antrian pesanan offline.
/// ApiClient yang bertanggung jawab mengirim ke server dan menghapus dari antrian.
class OfflineSync extends ChangeNotifier {
  static const _key = 'offline_queue_v1';

  List<QueuedOrder> _queue = const [];

  List<QueuedOrder> get queue => List.unmodifiable(_queue);
  int get pendingCount => _queue.length;
  int get pendingTotalQty => _queue.fold(0, (sum, order) => sum + order.totalQty);

  Future<void> init() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString(_key);
      if (raw == null || raw.isEmpty) return;
      final decoded = json.decode(raw) as List? ?? const [];
      _queue = decoded.whereType<Map>().map((e) => QueuedOrder.fromJson(Map<String, dynamic>.from(e))).toList();
      _sort();
      notifyListeners();
    } catch (e) {
      // Jangan diam-diam menghilangkan antrian pesanan yang belum terkirim.
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString(_key);
      if (raw != null && raw.isNotEmpty) {
        await prefs.setString('${_key}_bak', raw);
      }
      debugPrint('OfflineSync: antrian gagal dimuat: $e');
      _queue = const [];
    }
  }

  Future<void> _persist() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_key, json.encode(_queue.map((order) => order.toJson()).toList()));
  }

  void _sort() {
    _queue = [..._queue]..sort((a, b) => b.createdAt.compareTo(a.createdAt));
  }

  Future<void> enqueue(QueuedOrder order) async {
    _queue = [..._queue, order];
    _sort();
    await _persist();
    notifyListeners();
  }

  Future<void> remove(String id) async {
    _queue = _queue.where((order) => order.id != id).toList();
    await _persist();
    notifyListeners();
  }

  /// Ganti antrian sekaligus (dipakai setelah sinkronisasi berhasil).
  Future<void> replaceAll(List<QueuedOrder> next) async {
    _queue = [...next];
    _sort();
    await _persist();
    notifyListeners();
  }

  static StreamSubscription<List<ConnectivityResult>> listenConnectivity(
    void Function(bool online) onChanged,
  ) {
    return Connectivity().onConnectivityChanged.listen((results) {
      onChanged(results.any((r) => r != ConnectivityResult.none));
    });
  }

  /// Cek ketersediaan jaringan — seringkali null (mis. HP dalam pesawat) namun
  /// gunakan ping HTTP (lihat ApiClient.isOnline()) untuk pengecekan nyata.
  static Future<bool> networkReachable() async {
    try {
      final results = await Connectivity().checkConnectivity().timeout(const Duration(seconds: 2));
      return results.any((r) => r != ConnectivityResult.none);
    } catch (_) {
      return false;
    }
  }
}
