import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:namlah_shared/namlah_shared.dart' show TripHistory, TripReceipt;
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../screens/trip_receipt_screen.dart';
import '../screens/trip_route_screen.dart';

/// Niat membuka trip dari URL `?trip=<id>&t=<token>`.
class TripLinkIntent {
  const TripLinkIntent({required this.taskId, required this.token});

  final int taskId;
  final String token;
}

/// Deep link trip untuk web (Opera/Chrome).
///
/// Token dari server memuat HMAC + kedaluwarsa sehingga tautan struk WhatsApp
/// bisa dibuka langsung. Tanpa token, endpoint masih memakai sesi internal.
class TripLink {
  static TripLinkIntent? pending;
  static TripHistory? resolved;
  static TripReceipt? receiptResolved;

  /// Dipanggil sebelum `runApp` supaya URL awal tidak hilang.
  static void captureFromWeb() {
    if (!kIsWeb) return;
    final query = Uri.base.queryParameters;
    final id = int.tryParse(query['trip'] ?? '');
    if (id == null || id <= 0) return;
    pending = TripLinkIntent(taskId: id, token: query['t'] ?? '');
  }

  /// Coba selesaikan lebih awal. Gagal karena jaringan → pending disimpan.
  static Future<void> resolve(ApiClient api) async {
    final intent = pending;
    if (intent == null || resolved != null || receiptResolved != null) return;
    if (intent.token.isNotEmpty) {
      try {
        receiptResolved = await api.fetchTripReceipt(intent.taskId, token: intent.token);
        return;
      } catch (_) {
        // fallback ke resolusi biasa (mis. token kedaluwarsa)
      }
    }
    try {
      resolved = await api.resolveTripShare(
        taskId: intent.taskId,
        token: intent.token,
      );
    } catch (_) {
      // retry setelah HomeShell mounts
    }
  }

  /// Dipanggil dari HomeShell. Membuka struk/peta sesuai jenis tautan.
  static Future<void> openPendingIfAny(BuildContext context) async {
    final api = context.read<ApiClient>();
    final intent = pending;
    if (receiptResolved == null && resolved == null && intent != null) {
      if (intent.token.isNotEmpty) {
        try {
          receiptResolved = await api.fetchTripReceipt(
                intent.taskId,
                token: intent.token,
              );
        } catch (_) {
          // biarkan pending — pengguna bisa membuka ulang tautan
        }
      }
      if (receiptResolved == null) {
        try {
          resolved = await api.resolveTripShare(
                taskId: intent.taskId,
                token: intent.token,
              );
        } catch (_) {
          // biarkan pending
        }
      }
    }
    if (!context.mounted) return;
    final receipt = receiptResolved;
    if (receipt != null) {
      receiptResolved = null;
      pending = null;
      await Navigator.of(context).push<void>(
        MaterialPageRoute(builder: (_) => TripReceiptScreen(receipt: receipt)),
      );
      return;
    }
    final trip = resolved;
    if (trip == null) return;
    resolved = null;
    pending = null;
    await Navigator.of(context).push<void>(
      MaterialPageRoute(builder: (_) => TripRouteScreen.fromHistory(trip)),
    );
  }
}
