import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:mobile_scanner/mobile_scanner.dart';
import 'package:permission_handler/permission_handler.dart';

import '../theme.dart';

/// Hasil pindai dipanggil persis seperti terbaca dari kamera/manual input.
/// Tidak ada uppercase/normalisasi di sini — resolver backend yang menentukan
/// apakah hasil itu kode identitas, URL `/q/...`, barcode, atau serial trace.
typedef QrDetectCallback = void Function(String raw);

/// Buka pemindai QR sebagai bottom sheet dan kembalikan teks hasil scan.
/// Null berarti pengguna membatalkan (tanpa hasil).
Future<String?> showQrScannerSheet(
  BuildContext context, {
  String title = 'Pindai QR Namlah',
}) {
  return showModalBottomSheet<String>(
    context: context,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    builder: (sheetContext) => QrScannerSheet(
      title: title,
      onDetect: (raw) => Navigator.of(sheetContext).pop(raw),
    ),
  );
}

/// Pemindai bersama untuk seluruh alur QR (beranda, manajemen, tracing, akun).
///
/// Fitur: izin kamera, debounce, flash, ganti kamera, input manual, dan
/// penanganan error kamera. Satu implementasi dipakai ulang agar perilaku
/// scan konsisten di semua peran (termasuk surveyor).
class QrScannerSheet extends StatefulWidget {
  const QrScannerSheet({
    super.key,
    required this.onDetect,
    this.title = 'Pindai QR Namlah',
    this.hint = 'Arahkan kamera ke QR / barcode / kartu anggota',
  });

  final QrDetectCallback onDetect;
  final String title;
  final String hint;

  @override
  State<QrScannerSheet> createState() => _QrScannerSheetState();
}

class _QrScannerSheetState extends State<QrScannerSheet> {
  late final MobileScannerController _controller;
  final _manual = TextEditingController();

  bool _starting = true;
  bool _handled = false;
  bool _permissionDenied = false;
  String? _error;
  DateTime? _lastAt;
  String? _lastRaw;

  static const _debounce = Duration(milliseconds: 900);

  @override
  void initState() {
    super.initState();
    _controller = MobileScannerController(
      autoStart: false,
      detectionSpeed: DetectionSpeed.noDuplicates,
    );
    _start();
  }

  @override
  void dispose() {
    _manual.dispose();
    _controller.dispose();
    super.dispose();
  }

  Future<void> _start() async {
    if (!mounted) return;
    setState(() {
      _starting = true;
      _permissionDenied = false;
      _error = null;
      _handled = false;
      _lastAt = null;
      _lastRaw = null;
    });
    try {
      final status = await Permission.camera.request();
      if (!mounted) return;
      if (!status.isGranted) {
        setState(() {
          _starting = false;
          _permissionDenied = true;
        });
        return;
      }
      await _controller.start();
      if (!mounted) return;
      setState(() => _starting = false);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _starting = false;
        _error = '$e'.replaceAll('Exception: ', '');
      });
    }
  }

  void _onDetect(BarcodeCapture capture) {
    if (_handled) return;
    for (final barcode in capture.barcodes) {
      final raw = barcode.rawValue?.trim();
      if (raw == null || raw.isEmpty) continue;
      _finish(raw);
      return;
    }
  }

  /// Debounce: beberapa frame berturut-turut sering membaca QR yang sama.
  Future<void> _finish(String raw) async {
    final value = raw.trim();
    if (_handled || value.isEmpty) return;
    final now = DateTime.now();
    final last = _lastAt;
    if (last != null && _lastRaw == value && now.difference(last) < _debounce) {
      return;
    }
    _lastAt = now;
    _lastRaw = value;
    _handled = true;
    HapticFeedback.mediumImpact();
    try {
      await _controller.stop();
    } catch (_) {
      // Scanner mungkin sudah berhenti karena error kamera — tetap lanjut.
    }
    if (!mounted) return;
    widget.onDetect(value);
  }

  void _onDetectError(Object error, StackTrace stack) {
    if (!mounted) return;
    setState(() => _error = '$error'.replaceAll('Exception: ', ''));
  }

  Future<void> _toggleTorch() async {
    try {
      await _controller.toggleTorch();
    } catch (e) {
      if (mounted) setState(() => _error = 'Flash tidak tersedia: $e');
    }
  }

  Future<void> _switchCamera() async {
    try {
      await _controller.switchCamera();
    } catch (e) {
      if (mounted) setState(() => _error = 'Kamera tidak bisa diganti: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    final height = MediaQuery.sizeOf(context).height * 0.78;
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: SizedBox(
        height: height,
        child: Container(
          decoration: const BoxDecoration(
            color: Color(0xFF07110C),
            borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
          ),
          clipBehavior: Clip.antiAlias,
          child: Column(
            children: [
              Center(
                child: Container(
                  margin: const EdgeInsets.only(top: 10),
                  width: 44,
                  height: 5,
                  decoration: BoxDecoration(color: Colors.white24, borderRadius: BorderRadius.circular(3)),
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 10, 10, 8),
                child: Row(
                  children: [
                    const Icon(Icons.qr_code_scanner_rounded, color: kGold, size: 20),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        widget.title,
                        style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 15),
                      ),
                    ),
                    IconButton(
                      tooltip: 'Flash',
                      icon: const Icon(Icons.flash_on_rounded, color: Colors.white),
                      onPressed: _permissionDenied || _error != null ? null : _toggleTorch,
                    ),
                    IconButton(
                      tooltip: 'Ganti kamera',
                      icon: const Icon(Icons.cameraswitch_rounded, color: Colors.white),
                      onPressed: _permissionDenied || _error != null ? null : _switchCamera,
                    ),
                    IconButton(
                      tooltip: 'Tutup',
                      icon: const Icon(Icons.close_rounded, color: Colors.white),
                      onPressed: () => Navigator.of(context).pop(),
                    ),
                  ],
                ),
              ),
              Expanded(
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    if (_permissionDenied)
                      _MessageState(
                        icon: Icons.no_photography_rounded,
                        title: 'Izin kamera ditolak',
                        message: 'Aktifkan kamera di pengaturan aplikasi untuk memindai QR.',
                        onRetry: _start,
                        onSettings: () async {
                          await openAppSettings();
                          if (mounted) _start();
                        },
                      )
                    else if (_error != null)
                      _MessageState(
                        icon: Icons.error_outline_rounded,
                        title: 'Kamera tidak dapat dibuka',
                        message: _error!,
                        onRetry: _start,
                      )
                    else ...[
                      MobileScanner(
                        controller: _controller,
                        onDetect: _onDetect,
                        onDetectError: _onDetectError,
                        errorBuilder: (context, error) => _MessageState(
                          icon: Icons.error_outline_rounded,
                          title: 'Kamera error',
                          message: error.errorCode.message,
                          onRetry: _start,
                        ),
                      ),
                      Center(
                        child: IgnorePointer(
                          child: Container(
                            width: 260,
                            height: 174,
                            decoration: BoxDecoration(
                              border: Border.all(color: kGold, width: 2.4),
                              borderRadius: BorderRadius.circular(20),
                              boxShadow: const [BoxShadow(color: Color(0x66F0B848), blurRadius: 16)],
                            ),
                          ),
                        ),
                      ),
                      Positioned(
                        top: 8,
                        left: 0,
                        right: 0,
                        child: Center(
                          child: Container(
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                            decoration: BoxDecoration(color: Colors.black54, borderRadius: BorderRadius.circular(999)),
                            child: Text(
                              _starting ? 'MENYIAPKAN KAMERA…' : widget.hint.toUpperCase(),
                              style: const TextStyle(color: kGold, fontSize: 9.5, fontWeight: FontWeight.w900, letterSpacing: 1),
                            ),
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
              Container(
                padding: const EdgeInsets.fromLTRB(14, 10, 14, 14),
                color: const Color(0xFF0B1A12),
                child: SafeArea(
                  top: false,
                  child: Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: _manual,
                          style: const TextStyle(color: Colors.white, fontFamily: 'monospace'),
                          decoration: InputDecoration(
                            hintText: 'Atau ketik kode / URL / barcode',
                            hintStyle: const TextStyle(color: Colors.white54),
                            filled: true,
                            fillColor: Colors.white10,
                            border: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: BorderSide.none),
                            contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
                          ),
                          onSubmitted: _finish,
                        ),
                      ),
                      const SizedBox(width: 8),
                      FilledButton.icon(
                        onPressed: () => _finish(_manual.text),
                        style: FilledButton.styleFrom(backgroundColor: kGold, foregroundColor: kDeep, shape: const StadiumBorder()),
                        icon: const Icon(Icons.check_rounded, size: 18),
                        label: const Text('Pakai', style: TextStyle(fontWeight: FontWeight.w900)),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _MessageState extends StatelessWidget {
  const _MessageState({
    required this.icon,
    required this.title,
    required this.message,
    required this.onRetry,
    this.onSettings,
  });

  final IconData icon;
  final String title;
  final String message;
  final VoidCallback onRetry;
  final Future<void> Function()? onSettings;

  @override
  Widget build(BuildContext context) {
    return Container(
      color: const Color(0xFF07110C),
      alignment: Alignment.center,
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 44, color: Colors.white54),
          const SizedBox(height: 10),
          Text(title, textAlign: TextAlign.center, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 15)),
          const SizedBox(height: 6),
          Text(message, textAlign: TextAlign.center, style: const TextStyle(color: Colors.white70, fontSize: 11.5, height: 1.4)),
          const SizedBox(height: 14),
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              OutlinedButton.icon(
                onPressed: onRetry,
                style: OutlinedButton.styleFrom(foregroundColor: Colors.white, side: const BorderSide(color: Colors.white30), shape: const StadiumBorder()),
                icon: const Icon(Icons.refresh_rounded, size: 16),
                label: const Text('Coba lagi'),
              ),
              if (onSettings != null) ...[
                const SizedBox(width: 8),
                OutlinedButton.icon(
                  onPressed: onSettings,
                  style: OutlinedButton.styleFrom(foregroundColor: Colors.white, side: const BorderSide(color: Colors.white30), shape: const StadiumBorder()),
                  icon: const Icon(Icons.settings_rounded, size: 16),
                  label: const Text('Pengaturan'),
                ),
              ],
            ],
          ),
        ],
      ),
    );
  }
}
