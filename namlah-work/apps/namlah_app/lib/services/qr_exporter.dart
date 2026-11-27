// ignore_for_file: avoid_print
/// Renderer & export QR Namlah — satu sumber desain kartu untuk preview,
/// lembar PNG, dan PDF cetak. Dipakai oleh `qr_manager_screen.dart`.
library;

import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;
import 'package:qr_flutter/qr_flutter.dart';

// ---------------------------------------------------------------- tema
const kQrCardBg = Color(0xFFFFFDF7); // kCream
const kQrDeep = Color(0xFF0C2F21); // kDeep
const kQrGreen = Color(0xFF1F7A4D); // kGreen
const kQrGold = Color(0xFFF0B848); // kGold
const kQrMuted = Color(0xFF6B7A6D);

const kQrAssetLogo = 'assets/qr/namlah_qr_logo.png';
const kQrCardAspect = 4 / 5; // lebar / tinggi
const kQrCardWidth = 800.0;

/// Satu kartu siap render. [label] = teks di bawah QR.
@immutable
class QrCardSpec {
  const QrCardSpec({required this.data, required this.label, this.code = '', this.showUrl = true, this.footerText});
  final String data;
  final String label;
  final String code;
  final bool showUrl;

  /// Teks footer kecil di bawah label (default: namlah.lokal.or.id/q/<code>).
  final String? footerText;
}

// ------------------------------------------------------------- logo cache
ui.Image? _logoCache;

Future<ui.Image?> _loadLogo() async {
  if (_logoCache != null) return _logoCache;
  try {
    final data = await rootBundle.load(kQrAssetLogo);
    final codec = await ui.instantiateImageCodec(data.buffer.asUint8List());
    final frame = await codec.getNextFrame();
    _logoCache = frame.image;
    return _logoCache;
  } catch (e) {
    debugPrint('qr_exporter: gagal memuat logo $kQrAssetLogo: $e');
    return null;
  }
}

// ---------------------------------------------------------------- painter
/// Tabel harga rentang teks judul agar muat 2 baris di kartu.
const _titleSizes = [60.0, 54.0, 48.0, 43.0, 38.0, 34.0];

TextPainter _titlePainter(String text, double width, double fontSize) {
  return TextPainter(
    text: TextSpan(
      text: text,
      style: TextStyle(
        color: kQrDeep,
        fontSize: fontSize,
        fontWeight: FontWeight.w900,
        height: 1.12,
        letterSpacing: 0.2,
      ),
    ),
    textDirection: TextDirection.ltr,
    textAlign: TextAlign.center,
    maxLines: 2,
    ellipsis: '…',
  )..layout(maxWidth: width);
}

void _paintCard(Canvas canvas, Size size, QrCardSpec spec, {ui.Image? logo}) {
  final scale = size.width / kQrCardWidth;
  canvas.save();
  canvas.scale(scale);
  final w = kQrCardWidth;
  final h = kQrCardWidth / kQrCardAspect; // 1000

  // Kartu: latar krem + bingkai emas + sudut membulat.
  final card = RRect.fromRectAndRadius(Rect.fromLTWH(0, 0, w, h), const Radius.circular(58));
  canvas.drawRRect(card, Paint()..color = kQrCardBg);
  canvas.drawRRect(card.deflate(6), Paint()
    ..style = PaintingStyle.stroke
    ..strokeWidth = 12
    ..color = kQrGold);

  // Wordmark NAMLAH
  final wm = TextPainter(
    text: const TextSpan(
      text: 'N A M L A H',
      style: TextStyle(color: kQrDeep, fontSize: 46, fontWeight: FontWeight.w900, letterSpacing: 10),
    ),
    textDirection: TextDirection.ltr,
  )..layout();
  wm.paint(canvas, Offset((w - wm.width) / 2, 44));

  // Garis emas di bawah wordmark
  canvas.drawRRect(
    RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(w / 2, 112), width: 210, height: 8), const Radius.circular(4)),
    Paint()..color = kQrGold,
  );

  // Kotak putih berisi QR (kontras penuh untuk scanner)
  final box = RRect.fromRectAndRadius(Rect.fromLTWH(70, 138, w - 140, 552), const Radius.circular(40));
  canvas.drawRRect(box, Paint()..color = Colors.white);
  canvas.drawRRect(box, Paint()
    ..style = PaintingStyle.stroke
    ..strokeWidth = 6
    ..color = const Color(0xFFE4E8DE));

  final qrSize = 470.0;
  final qrRect = Rect.fromLTWH((w - qrSize) / 2, 138 + (552 - qrSize) / 2, qrSize, qrSize);
  final logoSize = qrSize * 0.26;
  final painter = QrPainter(
    data: spec.data,
    version: QrVersions.auto,
    gapless: true,
    errorCorrectionLevel: QrErrorCorrectLevel.H, // wajib utk logo di tengah
    embeddedImage: logo,
    embeddedImageStyle: logo == null ? null : QrEmbeddedImageStyle(size: Size(logoSize, logoSize)),
    eyeStyle: const QrEyeStyle(eyeShape: QrEyeShape.circle, color: kQrDeep),
    dataModuleStyle: const QrDataModuleStyle(dataModuleShape: QrDataModuleShape.circle, color: kQrDeep),
  );
  canvas.save();
  canvas.translate(qrRect.left, qrRect.top);
  painter.paint(canvas, Size(qrSize, qrSize));
  canvas.restore();

  // Label di bawah QR — auto-shrink agar muat 2 baris
  final labelWidth = w - 96;
  final label = (spec.label.trim().isEmpty ? 'NAMLAH' : spec.label.trim()).toUpperCase();
  double fontSize = _titleSizes.first;
  TextPainter tp = _titlePainter(label, labelWidth, fontSize);
  for (final sizeCandidate in _titleSizes) {
    tp = _titlePainter(label, labelWidth, sizeCandidate);
    if (!tp.didExceedMaxLines) {
      fontSize = sizeCandidate;
      break;
    }
  }
  final baseY = 724.0;
  tp.paint(canvas, Offset((w - tp.width) / 2, baseY));

  // URL kecil (opsional)
  final footer = spec.footerText ?? (spec.code.isNotEmpty ? 'namlah.lokal.or.id/q/${spec.code}' : '');
  if (spec.showUrl && footer.isNotEmpty) {
    final url = TextPainter(
      text: TextSpan(
        text: footer,
        style: const TextStyle(
          color: kQrMuted,
          fontSize: 21,
          fontWeight: FontWeight.w700,
          fontFamily: 'monospace',
          letterSpacing: 0.5,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();
    url.paint(canvas, Offset((w - url.width) / 2, math.min(950, baseY + tp.height + 14)));
  }

  canvas.restore();
}

Future<Uint8List> renderQrCardPng(QrCardSpec spec, {int pixelWidth = 800}) async {
  final logo = await _loadLogo();
  final recorder = ui.PictureRecorder();
  final size = Size(pixelWidth.toDouble(), pixelWidth / kQrCardAspect);
  final canvas = Canvas(recorder);
  _paintCard(canvas, size, spec, logo: logo);
  final picture = recorder.endRecording();
  final image = await picture.toImage(size.width.round(), size.height.round());
  final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
  image.dispose();
  picture.dispose();
  if (bytes == null) throw StateError('Gagal menyandi PNG kartu QR.');
  return bytes.buffer.asUint8List();
}

/// Lembar PNG (contact sheet) berisi banyak kartu — cocok untuk arsip/dikirim
/// ke percetakan non-PDF. Kolom: 1-2 kartu → 1-2 kolom; >2 → 3 kolom.
Future<Uint8List> renderQrSheetPng(List<QrCardSpec> specs) async {
  assert(specs.isNotEmpty);
  final logo = await _loadLogo();
  const cardW = kQrCardWidth;
  const cardH = kQrCardWidth / kQrCardAspect;
  const gap = 28.0;
  const margin = 36.0;
  final n = specs.length;
  final cols = n <= 2 ? n : 3;
  final rows = (n / cols).ceil();

  final sheetW = margin * 2 + cols * cardW + (cols - 1) * gap;
  final sheetH = margin * 2 + rows * cardH + (rows - 1) * gap;

  final recorder = ui.PictureRecorder();
  final canvas = Canvas(recorder);
  canvas.drawRect(Rect.fromLTWH(0, 0, sheetW, sheetH), Paint()..color = const Color(0xFFF4F1E8));
  for (var i = 0; i < n; i++) {
    final row = i ~/ cols;
    final col = i % cols;
    final dx = margin + col * (cardW + gap);
    final dy = margin + row * (cardH + gap);
    canvas.save();
    canvas.translate(dx, dy);
    _paintCard(canvas, const Size(cardW, cardH), specs[i], logo: logo);
    canvas.restore();
  }
  final picture = recorder.endRecording();
  final image = await picture.toImage(sheetW.round(), sheetH.round());
  final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
  image.dispose();
  picture.dispose();
  if (bytes == null) throw StateError('Gagal menyandi PNG lembar QR.');
  return bytes.buffer.asUint8List();
}

/// PDF A4 siap cetak — 3×4 = 12 stiker per halaman, dengan garis potong tipis.
Future<Uint8List> buildQrSheetPdf(List<QrCardSpec> specs) async {
  assert(specs.isNotEmpty);
  final pngs = <Uint8List>[];
  for (final spec in specs) {
    pngs.add(await renderQrCardPng(spec));
  }

  final doc = pw.Document(title: 'QR Namlah', creator: 'Namlah Sarang Semut');
  const cols = 3;
  const rows = 4;
  const perPage = cols * rows;

  for (var start = 0; start < pngs.length; start += perPage) {
    final pagePngs = pngs.sublist(start, math.min(start + perPage, pngs.length));
    doc.addPage(
      pw.Page(
        pageFormat: PdfPageFormat.a4,
        orientation: pw.PageOrientation.portrait,
        margin: const pw.EdgeInsets.all(20),
        build: (context) {
          return pw.GridView(
            crossAxisCount: cols,
            childAspectRatio: kQrCardAspect,
            mainAxisSpacing: 2,
            crossAxisSpacing: 2,
            children: [
              for (final bytes in pagePngs)
                pw.Container(
                  decoration: pw.BoxDecoration(
                    border: pw.Border.all(color: PdfColors.grey400, width: 0.5, style: pw.BorderStyle.dashed),
                    borderRadius: pw.BorderRadius.circular(8),
                  ),
                  padding: const pw.EdgeInsets.all(2),
                  child: pw.FittedBox(
                    fit: pw.BoxFit.contain,
                    child: pw.Image(pw.MemoryImage(bytes)),
                  ),
                ),
            ],
          );
        },
      ),
    );
  }
  return doc.save();
}

String timestampSlug([DateTime? now]) {
  final d = now ?? DateTime.now();
  String two(int v) => v.toString().padLeft(2, '0');
  return '${d.year}${two(d.month)}${two(d.day)}-${two(d.hour)}${two(d.minute)}';
}
