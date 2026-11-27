import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';

/// Buat tautan trip bertanda tangan dari server, lalu salin ke clipboard.
/// Token dibuat server — aplikasi tidak menyimpan secret apa pun.
Future<void> copyTripLink(BuildContext context, int taskId) async {
  final api = context.read<ApiClient>();
  final result = await api.shareTrip(taskId);
  if (!context.mounted) return;
  final url = result.url;
  if (result.error != null || url == null || url.isEmpty) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(result.error ?? 'Tautan trip tidak tersedia.')),
    );
    return;
  }
  await Clipboard.setData(ClipboardData(text: url));
  if (!context.mounted) return;
  ScaffoldMessenger.of(context).showSnackBar(
    const SnackBar(
      content: Text('Tautan trip disalin — berikan hanya ke yang berhak membukanya.'),
    ),
  );
}
