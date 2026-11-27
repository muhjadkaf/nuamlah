import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../widgets/hero_banner.dart';

/// Layar scan barcode dengan UX meniru Lokalmart Admin SuperApp (studio repo):
/// video fullscreen + reticle frame + garis scan bergerak, panel hasil di bawah
/// (HASIL BARCODE + tombol + log lapangan bergaya mono).
class BarcodeScanScreen extends StatefulWidget {
  const BarcodeScanScreen({super.key});

  @override
  State<BarcodeScanScreen> createState() => _BarcodeScanScreenState();
}

class _BarcodeScanScreenState extends State<BarcodeScanScreen>
    with SingleTickerProviderStateMixin {
  late final MobileScannerController _scanner;
  late final AnimationController _line;
  final TextEditingController _result = TextEditingController();
  final List<String> _log = ['Belum ada scan.'];
  final ScrollController _logScroll = ScrollController();
  final _banner = BannerCollapseController();
  bool _scanning = false;
  bool _found = false;

  @override
  void initState() {
    super.initState();
    _scanner = MobileScannerController(
      detectionSpeed: DetectionSpeed.noDuplicates,
    );
    _line = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1800),
    )..repeat();
    _startScanner();
  }

  @override
  void dispose() {
    _banner.dispose();
    _scanner.dispose();
    _line.dispose();
    _result.dispose();
    _logScroll.dispose();
    super.dispose();
  }

  Future<void> _startScanner() async {
    try {
      await _scanner.start();
      if (!mounted) return;
      setState(() => _scanning = true);
    } catch (e) {
      _addLog('Kamera gagal: $e');
    }
  }

  Future<void> _stopScanner() async {
    try {
      await _scanner.stop();
      if (!mounted) return;
      setState(() => _scanning = false);
    } catch (e) {
      _addLog('Stop gagal: $e');
    }
  }

  void _addLog(String message) {
    final now = DateTime.now();
    setState(() {
      _log.add(
        '[${now.hour.toString().padLeft(2, '0')}:${now.minute.toString().padLeft(2, '0')}:${now.second.toString().padLeft(2, '0')}] $message',
      );
    });
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_logScroll.hasClients) {
        _logScroll.jumpTo(_logScroll.position.maxScrollExtent);
      }
    });
  }

  Future<void> _onDetect(BarcodeCapture capture) async {
    if (_found) return;
    for (final b in capture.barcodes) {
      final code = b.rawValue?.trim();
      if (code == null || code.isEmpty) continue;
      setState(() {
        _result.text = code;
        _found = true;
      });
      HapticFeedback.mediumImpact();
      _addLog('Scan: $code');
      await _stopScanner();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Barcode terbaca: $code'),
          duration: const Duration(seconds: 2),
        ),
      );
      return;
    }
  }

  void _manualMode() => Navigator.of(context).pop(null);

  void _finish() {
    final code = _result.text.trim();
    Navigator.of(context).pop(code.isEmpty ? null : code);
  }

  @override
  Widget build(BuildContext context) {
    final frameHeight = 190.0;
    final frameWidth = 280.0;
    return Scaffold(
      backgroundColor: const Color(0xFF050914),
      body: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Scan Barcode',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(
                icon: Icons.flash_on_rounded,
                onTap: () => _scanner.toggleTorch(),
                tooltip: 'Flash',
              ),
              HeroIconButton(
                icon: Icons.cameraswitch_rounded,
                onTap: () => _scanner.switchCamera(),
                tooltip: 'Ganti kamera',
              ),
            ],
          ),
          // --- Video + reticle + scanline
          Expanded(
            flex: 3,
            child: LayoutBuilder(
              builder: (context, constraints) {
                final w = constraints.maxWidth;
                final h = constraints.maxHeight;
                final frame = Rect.fromCenter(
                  center: Offset(w / 2, h / 2),
                  width: frameWidth,
                  height: frameHeight,
                );
                return Stack(
                  fit: StackFit.expand,
                  children: [
                    if (_scanning)
                      MobileScanner(controller: _scanner, onDetect: _onDetect)
                    else
                      Container(
                        color: const Color(0xFF050A13),
                        alignment: Alignment.center,
                        child: const Icon(
                          Icons.camera_alt_rounded,
                          size: 48,
                          color: Colors.white24,
                        ),
                      ),
                    // Dim di luar area reticle (4 sisi)
                    Positioned(
                      left: 0,
                      right: 0,
                      top: 0,
                      height: frame.top,
                      child: Container(
                        color: Colors.black.withValues(alpha: 0.62),
                      ),
                    ),
                    Positioned(
                      left: 0,
                      right: 0,
                      bottom: 0,
                      top: frame.bottom,
                      child: Container(
                        color: Colors.black.withValues(alpha: 0.62),
                      ),
                    ),
                    Positioned(
                      left: 0,
                      width: frame.left,
                      top: frame.top,
                      height: frame.height,
                      child: Container(
                        color: Colors.black.withValues(alpha: 0.62),
                      ),
                    ),
                    Positioned(
                      right: 0,
                      width: w - frame.right,
                      top: frame.top,
                      height: frame.height,
                      child: Container(
                        color: Colors.black.withValues(alpha: 0.62),
                      ),
                    ),
                    // Reticle frame
                    Positioned(
                      left: frame.left,
                      top: frame.top,
                      width: frame.width,
                      height: frame.height,
                      child: Container(
                        decoration: BoxDecoration(
                          border: Border.all(
                            color: const Color(0xFF56E4FF),
                            width: 2.6,
                          ),
                          borderRadius: BorderRadius.circular(22),
                        ),
                      ),
                    ),
                    // Garis scan bergerak
                    AnimatedBuilder(
                      animation: _line,
                      builder: (context, child) => Positioned(
                        left: frame.left + 14,
                        top:
                            frame.top +
                            (_line.value * (frame.height - 3)).clamp(
                              0,
                              frame.height - 3,
                            ),
                        width: frame.width - 28,
                        child: Container(
                          height: 3,
                          decoration: BoxDecoration(
                            gradient: const LinearGradient(
                              colors: [
                                Colors.transparent,
                                Color(0xFF56E4FF),
                                Color(0xFF56E4FF),
                                Colors.transparent,
                              ],
                            ),
                            boxShadow: [
                              BoxShadow(
                                color: const Color(
                                  0xFF56E4FF,
                                ).withValues(alpha: 0.8),
                                blurRadius: 12,
                                spreadRadius: 0.5,
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                    // Badge
                    Positioned(
                      top: frame.top + 8,
                      left: 0,
                      right: 0,
                      child: Center(
                        child: Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 10,
                            vertical: 3,
                          ),
                          decoration: BoxDecoration(
                            color: Colors.black.withValues(alpha: 0.55),
                            borderRadius: BorderRadius.circular(999),
                          ),
                          child: const Text(
                            'ARAHKAN KE BARCODE',
                            style: TextStyle(
                              color: Color(0xFF56E4FF),
                              fontSize: 10,
                              fontWeight: FontWeight.w800,
                              letterSpacing: 2,
                            ),
                          ),
                        ),
                      ),
                    ),
                  ],
                );
              },
            ),
          ),
          // --- Panel bawah (Hingga ~40%)
          Expanded(
            flex: 2,
            child: Container(
              padding: const EdgeInsets.fromLTRB(14, 12, 14, 14),
              decoration: const BoxDecoration(
                color: Color(0xFF08101E),
                border: Border(top: BorderSide(color: Color(0xFF263854))),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text(
                    'HASIL BARCODE',
                    style: TextStyle(
                      color: Color(0xFF9FB1CE),
                      fontSize: 10,
                      fontWeight: FontWeight.w800,
                      letterSpacing: 1.6,
                    ),
                  ),
                  const SizedBox(height: 6),
                  TextField(
                    controller: _result,
                    readOnly: true,
                    style: const TextStyle(
                      color: Color(0xFFF4F8FF),
                      fontWeight: FontWeight.w800,
                      fontSize: 17,
                      fontFamily: 'monospace',
                    ),
                    decoration: InputDecoration(
                      hintText: 'Scan atau ketik barcode',
                      hintStyle: const TextStyle(
                        color: Color(0xFF5B6E93),
                        fontWeight: FontWeight.w500,
                      ),
                      filled: true,
                      fillColor: const Color(0xFF091222),
                      suffixIcon: _result.text.isNotEmpty
                          ? IconButton(
                              icon: const Icon(
                                Icons.close_rounded,
                                color: Color(0xFF9FB1CE),
                              ),
                              onPressed: () => setState(() {
                                _result.clear();
                                _found = false;
                                _startScanner();
                              }),
                            )
                          : null,
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(15),
                        borderSide: const BorderSide(color: Color(0xFF263854)),
                      ),
                      enabledBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(15),
                        borderSide: const BorderSide(color: Color(0xFF263854)),
                      ),
                      focusedBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(15),
                        borderSide: const BorderSide(
                          color: Color(0xFF56E4FF),
                          width: 1.6,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      Expanded(
                        child: FilledButton(
                          onPressed: _found
                              ? _finish
                              : (_scanning ? null : _startScanner),
                          style: FilledButton.styleFrom(
                            backgroundColor: const Color(0xFF56E4FF),
                            foregroundColor: const Color(0xFF06111E),
                            padding: const EdgeInsets.symmetric(vertical: 12),
                          ),
                          child: Text(
                            _found
                                ? 'Lanjut → Foto Produk'
                                : (_scanning
                                      ? 'Kamera aktif…'
                                      : 'Mulai Kamera'),
                            style: const TextStyle(fontWeight: FontWeight.w900),
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      IconButton(
                        tooltip: 'Stop',
                        style: IconButton.styleFrom(
                          backgroundColor: const Color(0xFF1A2947),
                          foregroundColor: const Color(0xFFF4F8FF),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(14),
                          ),
                        ),
                        onPressed: _scanning ? _stopScanner : null,
                        icon: const Icon(Icons.stop_rounded),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'LOG LAPANGAN',
                    style: TextStyle(
                      color: Color(0xFF9FB1CE),
                      fontSize: 10,
                      fontWeight: FontWeight.w800,
                      letterSpacing: 1.6,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Expanded(
                    child: Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        color: const Color(0xFF050A13),
                        border: Border.all(color: const Color(0xFF263854)),
                        borderRadius: BorderRadius.circular(15),
                      ),
                      child: ListView.builder(
                        controller: _logScroll,
                        itemCount: _log.length,
                        itemBuilder: (context, i) => Text(
                          _log[i],
                          style: const TextStyle(
                            color: Color(0xFF39DC86),
                            fontFamily: 'monospace',
                            fontSize: 10.5,
                            height: 1.35,
                          ),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: 6),
                  TextButton(
                    onPressed: _manualMode,
                    child: const Text(
                      'Tidak ada barcode? Ketik manual',
                      style: TextStyle(
                        color: Color(0xFF9FB1CE),
                        fontSize: 11,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
