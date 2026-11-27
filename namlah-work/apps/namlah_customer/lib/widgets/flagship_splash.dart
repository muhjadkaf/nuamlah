import 'dart:async';

import 'package:flutter/material.dart';

import '../theme.dart';
import 'namlah_mark.dart';

/// Splash flagship dengan progress bar, auto-dismiss, dan akses cepat masuk koloni.
class FlagshipSplash extends StatefulWidget {
  final Widget child;

  const FlagshipSplash({super.key, required this.child});

  @override
  State<FlagshipSplash> createState() => _FlagshipSplashState();
}

class _FlagshipSplashState extends State<FlagshipSplash> with SingleTickerProviderStateMixin {
  late final AnimationController _progress = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1800),
  );
  late final Animation<double> _curve = CurvedAnimation(parent: _progress, curve: Curves.easeOutCubic);
  Timer? _autoDismiss;
  bool _dismissed = false;
  bool _removed = false;

  @override
  void initState() {
    super.initState();
    _progress.forward();
    _autoDismiss = Timer(const Duration(milliseconds: 2200), dismiss);
  }

  void dismiss() {
    if (!mounted || _dismissed) return;
    setState(() => _dismissed = true);
  }

  @override
  void dispose() {
    _autoDismiss?.cancel();
    _progress.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_removed) return widget.child;
    return Stack(
      children: [
        widget.child,
        IgnorePointer(
          ignoring: _dismissed,
          child: AnimatedOpacity(
            opacity: _dismissed ? 0 : 1,
            duration: const Duration(milliseconds: 450),
            onEnd: () {
              if (_dismissed && mounted) setState(() => _removed = true);
            },
            child: Container(
              color: kBg,
              child: SafeArea(
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 32),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text(
                        'PT LOKAL KARYA BAKTI',
                        style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, letterSpacing: 2.4, color: Color(0x66FFFFFF)),
                      ),
                      GestureDetector(
                        onTap: dismiss,
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Container(
                              padding: const EdgeInsets.all(14),
                              decoration: BoxDecoration(
                                shape: BoxShape.circle,
                                boxShadow: [BoxShadow(color: kGold.withValues(alpha: 0.16), blurRadius: 34, spreadRadius: 8)],
                              ),
                              child: const NamlahMark(size: 96),
                            ),
                            const SizedBox(height: 22),
                            const Text('LokalMart', style: TextStyle(fontFamily: kFontDisplay, fontSize: 28, fontWeight: FontWeight.w800, letterSpacing: -0.8, color: kInk)),
                            const SizedBox(height: 6),
                            const Text('Belanja Produk Koloni • Powered by Namlah', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w500, color: kMuted)),
                            const SizedBox(height: 26),
                            ClipRRect(
                              borderRadius: BorderRadius.circular(999),
                              child: Container(
                                width: 176,
                                height: 4,
                                color: Colors.white.withValues(alpha: 0.1),
                                child: AnimatedBuilder(
                                  animation: _curve,
                                  builder: (context, _) => Align(
                                    alignment: Alignment.centerLeft,
                                    widthFactor: (0.2 + 0.8 * _curve.value).clamp(0.0, 1.0),
                                    child: Container(height: 4, color: kGold),
                                  ),
                                ),
                              ),
                            ),
                            const SizedBox(height: 26),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 26, vertical: 12),
                              decoration: const BoxDecoration(color: Colors.white, borderRadius: BorderRadius.all(Radius.circular(999))),
                              child: const Text('Masuk ke Koloni →', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: kBg)),
                            ),
                          ],
                        ),
                      ),
                      const Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          _PulseDot(),
                          SizedBox(width: 8),
                          Text('0% Potongan Tengkulak • Ekonomi Warga', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: kEmerald)),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}

class _PulseDot extends StatefulWidget {
  const _PulseDot();

  @override
  State<_PulseDot> createState() => _PulseDotState();
}

class _PulseDotState extends State<_PulseDot> with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(vsync: this, duration: const Duration(milliseconds: 1200))..repeat();

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
        animation: _c,
        builder: (context, _) => Container(
          width: 8,
          height: 8,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: kEmerald.withValues(alpha: 1 - _c.value),
            boxShadow: [BoxShadow(color: kEmerald.withValues(alpha: (1 - _c.value) * 0.6), blurRadius: 10 * _c.value)],
          ),
        ),
      );
}
