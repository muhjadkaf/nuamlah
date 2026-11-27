import 'dart:math';

import 'package:flutter/material.dart';
import 'package:qr_flutter/qr_flutter.dart';

import 'package:namlah_shared/namlah_shared.dart';

import '../services/qr_exporter.dart' show kQrAssetLogo, kQrDeep;
import '../theme.dart';

/// Kartu anggota fisik Namlah — ukuran ID-1 (ISO/IEC 7810):
/// 85,60 × 53,98 mm, sama seperti kartu kredit / ATM bank.
const double kIdentityCardAspect = 85.60 / 53.98;

/// Representasi kartu fisik Namlah di menu Akun.
///
/// Ini bukan kartu digital interaktif: tidak ada salin, sembunyikan saldo,
/// atau muat ulang di dalam kartu. QR yang tampil adalah QR permanen yang
/// tercetak pada kartu fisik anggota.
class IdentityCardView extends StatelessWidget {
  const IdentityCardView({
    super.key,
    required this.card,
    required this.baseUrl,
  });

  final IdentityCardInfo card;
  final String baseUrl;

  String get _qrData {
    final url = card.url.trim();
    if (url.isEmpty) return baseUrl;
    if (url.startsWith('http://') || url.startsWith('https://')) return url;
    final root = baseUrl.replaceAll(RegExp(r'/+$'), '');
    return '$root${url.startsWith('/') ? '' : '/'}$url';
  }

  String get _initials {
    final parts = card.displayName.trim().split(RegExp(r'\s+')).where((p) => p.isNotEmpty).toList();
    if (parts.isEmpty) return 'SM';
    if (parts.length == 1) return parts.first.substring(0, min(2, parts.first.length)).toUpperCase();
    return '${parts.first[0]}${parts[1][0]}'.toUpperCase();
  }

  @override
  Widget build(BuildContext context) {
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 460),
        child: AspectRatio(
          aspectRatio: kIdentityCardAspect,
          child: Container(
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(18),
              border: Border.all(color: kGold, width: 1.6),
              gradient: const LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [Color(0xFF0A2B1D), Color(0xFF0C2F21), Color(0xFF155B3B)],
              ),
              boxShadow: const [
                BoxShadow(color: Color(0x55400000), blurRadius: 24, offset: Offset(0, 10)),
                BoxShadow(color: Color(0x1AF0B848), blurRadius: 6, spreadRadius: 0.5),
              ],
            ),
            clipBehavior: Clip.antiAlias,
            child: Stack(
              children: [
                const Positioned.fill(child: CustomPaint(painter: _CardPatternPainter())),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 13),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Row(
                        children: [
                          Container(
                            width: 25,
                            height: 25,
                            padding: const EdgeInsets.all(2),
                            decoration: const BoxDecoration(
                              color: Color(0xFFFFFDF7),
                              shape: BoxShape.circle,
                            ),
                            child: Image.asset(kQrAssetLogo, fit: BoxFit.contain),
                          ),
                          const SizedBox(width: 8),
                          RichText(
                            text: const TextSpan(
                              children: [
                                TextSpan(
                                    text: 'NAM',
                                    style: TextStyle(
                                        color: kGold, fontSize: 12, fontWeight: FontWeight.w900, letterSpacing: 2.2)),
                                TextSpan(
                                    text: 'LAH',
                                    style: TextStyle(
                                        color: Color(0xFFFFFDF7),
                                        fontSize: 12,
                                        fontWeight: FontWeight.w900,
                                        letterSpacing: 2.2)),
                              ],
                            ),
                          ),
                          const Spacer(),
                          const Column(
                            crossAxisAlignment: CrossAxisAlignment.end,
                            children: [
                              Text('ANGGOTA',
                                  style: TextStyle(
                                      color: kGold, fontSize: 7.5, fontWeight: FontWeight.w900, letterSpacing: 1.4)),
                              Text('TERVERIFIKASI',
                                  style: TextStyle(
                                      color: Color(0xFFFFFDF7),
                                      fontSize: 6.5,
                                      fontWeight: FontWeight.w800,
                                      letterSpacing: 1)),
                            ],
                          ),
                        ],
                      ),
                      const Spacer(),
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.center,
                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Row(
                                  children: [
                                    Container(
                                      width: 36,
                                      height: 36,
                                      decoration: BoxDecoration(
                                        shape: BoxShape.circle,
                                        color: const Color(0xFF0A2B1D),
                                        border: Border.all(color: kGold, width: 1.4),
                                      ),
                                      alignment: Alignment.center,
                                      child: Text(_initials,
                                          style: const TextStyle(
                                              color: kGold, fontWeight: FontWeight.w900, fontSize: 12)),
                                    ),
                                    const SizedBox(width: 9),
                                    Expanded(
                                      child: Column(
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        mainAxisSize: MainAxisSize.min,
                                        children: [
                                          Text(
                                            card.displayName.isEmpty ? 'Semut Koloni' : card.displayName,
                                            maxLines: 1,
                                            overflow: TextOverflow.ellipsis,
                                            style: const TextStyle(
                                                color: Color(0xFFFFFDF7), fontSize: 14, fontWeight: FontWeight.w900),
                                          ),
                                          const SizedBox(height: 1),
                                          Text(
                                            card.roleLabel.toUpperCase(),
                                            maxLines: 1,
                                            overflow: TextOverflow.ellipsis,
                                            style: const TextStyle(
                                                color: kGold, fontSize: 8, fontWeight: FontWeight.w800, letterSpacing: 0.7),
                                          ),
                                          Text(
                                            card.statusLabel.toUpperCase(),
                                            maxLines: 1,
                                            overflow: TextOverflow.ellipsis,
                                            style: TextStyle(
                                                color: card.memberActive
                                                    ? const Color(0xFFBFE8C8)
                                                    : const Color(0xFFFFB4A8),
                                                fontSize: 7,
                                                fontWeight: FontWeight.w700),
                                          ),
                                        ],
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 8),
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
                                  decoration: BoxDecoration(
                                    color: const Color(0x14FFFFFF),
                                    borderRadius: BorderRadius.circular(8),
                                    border: Border.all(color: const Color(0x66F0B848)),
                                  ),
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      const Text('NOMOR SEMUT',
                                          style: TextStyle(
                                              color: kGold, fontSize: 6.5, fontWeight: FontWeight.w900, letterSpacing: 1.2)),
                                      const SizedBox(height: 1),
                                      Text(
                                        card.visibleSemutId.isEmpty ? '—' : card.visibleSemutId,
                                        maxLines: 1,
                                        overflow: TextOverflow.ellipsis,
                                        style: const TextStyle(
                                            color: Color(0xFFFFFDF7),
                                            fontFamily: 'monospace',
                                            fontSize: 11.5,
                                            fontWeight: FontWeight.w800,
                                            letterSpacing: 0.4),
                                      ),
                                    ],
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(width: 12),
                          Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Container(
                                width: 88,
                                height: 88,
                                padding: const EdgeInsets.all(5),
                                decoration: BoxDecoration(
                                  color: Colors.white,
                                  borderRadius: BorderRadius.circular(9),
                                  border: Border.all(color: kGold, width: 1.2),
                                ),
                                child: QrImageView(
                                  data: _qrData,
                                  backgroundColor: Colors.white,
                                  errorCorrectionLevel: QrErrorCorrectLevel.H,
                                  eyeStyle: const QrEyeStyle(eyeShape: QrEyeShape.circle, color: kQrDeep),
                                  dataModuleStyle:
                                      const QrDataModuleStyle(dataModuleShape: QrDataModuleShape.circle, color: kQrDeep),
                                  embeddedImage: const AssetImage(kQrAssetLogo),
                                  embeddedImageStyle: const QrEmbeddedImageStyle(size: Size(14, 14)),
                                ),
                              ),
                              const SizedBox(height: 4),
                              const Text('QR VERIFIKASI',
                                  style: TextStyle(
                                      color: kGold, fontSize: 6, fontWeight: FontWeight.w800, letterSpacing: 0.8)),
                            ],
                          ),
                        ],
                      ),
                      const Spacer(),
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.end,
                        children: [
                          Expanded(
                            child: Wrap(
                              spacing: 16,
                              runSpacing: 4,
                              children: [
                                _meta('KOLONI', card.koloniCode.isEmpty ? '—' : card.koloniCode),
                                _meta('NO. SERI', card.code),
                                _meta('FORMAT', 'ID-1 · 85,6 × 54 MM'),
                              ],
                            ),
                          ),
                          const Column(
                            crossAxisAlignment: CrossAxisAlignment.end,
                            children: [
                              Text('DITERBITKAN OLEH',
                                  style: TextStyle(
                                      color: kGold, fontSize: 5.8, fontWeight: FontWeight.w800, letterSpacing: 0.8)),
                              Text('PT LOKAL KARYA BAKTI',
                                  style: TextStyle(
                                      color: Color(0xFFFFFDF7), fontSize: 6.8, fontWeight: FontWeight.w800)),
                            ],
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _meta(String label, String value) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(label,
              style: const TextStyle(
                  color: kGold, fontSize: 6, fontWeight: FontWeight.w900, letterSpacing: 0.9)),
          const SizedBox(height: 1),
          ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 120),
            child: Text(value,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                    color: Color(0xFFFFFDF7), fontSize: 8, fontWeight: FontWeight.w800)),
          ),
        ],
      );
}

/// Motif guilloché halus seperti pada kartu fisik cetak.
class _CardPatternPainter extends CustomPainter {
  const _CardPatternPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final foil = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 0.7
      ..color = const Color(0x1EF0B848);
    for (double r = 24; r < size.width; r += 15) {
      canvas.drawCircle(Offset(size.width * 0.84, size.height * 0.48), r, foil);
    }
    final sheen = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 0.8
      ..color = const Color(0x10FFFFFF);
    for (double x = -size.height; x < size.width; x += 18) {
      canvas.drawLine(Offset(x, 0), Offset(x + size.height, size.height), sheen);
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
