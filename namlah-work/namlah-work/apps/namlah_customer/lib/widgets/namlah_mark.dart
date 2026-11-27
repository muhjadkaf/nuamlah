import 'package:flutter/material.dart';

import '../theme.dart';

/// Ikon "keranjang semut" 3 segmen yang dipakai di splash, header, dan kartu anggota.
class NamlahMark extends StatelessWidget {
  final double size;
  final bool darkInk;

  const NamlahMark({super.key, this.size = 40, this.darkInk = false});

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: size,
      height: size,
      child: CustomPaint(painter: _NamlahMarkPainter(darkInk: darkInk)),
    );
  }
}

class _NamlahMarkPainter extends CustomPainter {
  final bool darkInk;

  const _NamlahMarkPainter({required this.darkInk});

  @override
  void paint(Canvas canvas, Size size) {
    final s = size.width;
    final scale = s / 40;
    final stroke = darkInk ? kBg : Colors.white;

    final bg = Paint()
      ..color = darkInk ? kGold : kCard
      ..style = PaintingStyle.fill;
    canvas.drawRRect(
      RRect.fromRectAndRadius(Offset.zero & Size(s, s), Radius.circular(11 * scale)),
      bg,
    );

    final border = Paint()
      ..color = darkInk ? kBg.withValues(alpha: 0.18) : Colors.white.withValues(alpha: 0.14)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5 * scale;
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Offset(0.8 * scale, 0.8 * scale) & Size(s - 1.6 * scale, s - 1.6 * scale),
        Radius.circular(10.5 * scale),
      ),
      border,
    );

    final gold = Paint()..color = darkInk ? kBg : kGold;
    final emerald = Paint()..color = darkInk ? kEmerald : kEmerald;

    // Handle tas.
    final handle = Paint()
      ..color = gold.color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.1 * scale
      ..strokeCap = StrokeCap.round;
    canvas.drawPath(
      Path()
        ..moveTo(15 * scale, 14 * scale)
        ..lineTo(15 * scale, 12 * scale)
        ..arcTo(Offset(15 * scale, 7 * scale) & Size(10 * scale, 10 * scale), 3.14159, 3.14159, false)
        ..lineTo(25 * scale, 14 * scale),
      handle,
    );

    // Badan tas.
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Offset(10 * scale, 14 * scale) & Size(20 * scale, 17 * scale),
        Radius.circular(5 * scale),
      ),
      Paint()
        ..color = darkInk ? kGold : kSurface
        ..style = PaintingStyle.fill,
    );
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Offset(10 * scale, 14 * scale) & Size(20 * scale, 17 * scale),
        Radius.circular(5 * scale),
      ),
      Paint()
        ..color = darkInk ? kBg.withValues(alpha: 0.55) : stroke.withValues(alpha: 0.75)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.6 * scale,
    );

    // DNA Namlah: 3 segmen.
    canvas.drawCircle(Offset(15.5 * scale, 22.5 * scale), 2.2 * scale, gold);
    canvas.drawCircle(Offset(20 * scale, 22.5 * scale), 1.6 * scale, emerald);
    canvas.drawCircle(Offset(24.2 * scale, 22.5 * scale), 1.9 * scale, gold);
  }

  @override
  bool shouldRepaint(covariant _NamlahMarkPainter oldDelegate) => oldDelegate.darkInk != darkInk;
}
