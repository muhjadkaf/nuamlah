import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:intl/intl.dart';
import 'package:path_provider/path_provider.dart';
import 'package:provider/provider.dart';
import 'package:qr_flutter/qr_flutter.dart';
import 'package:share_plus/share_plus.dart';

import '../api_client.dart';
import '../receipt.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart';

class ReceiptScreen extends StatefulWidget {
  final ReceiptSnapshot snapshot;

  const ReceiptScreen({super.key, required this.snapshot});

  @override
  State<ReceiptScreen> createState() => _ReceiptScreenState();
}

class _ReceiptScreenState extends State<ReceiptScreen> {
  bool _busyPdf = false;
  final GlobalKey _receiptKey = GlobalKey();

  late QrisSnapshot? _qris = widget.snapshot.qris;
  late String? _qrisError = widget.snapshot.qrisError;
  bool _qrisBusy = false;
  bool _qrisChecking = false;
  String? _qrisPaidInfo;

  ReceiptSnapshot get s => widget.snapshot;

  /// Snapshot efektif (membawa QRIS terbaru hasil retry) untuk dibagikan.
  ReceiptSnapshot get _effective => ReceiptSnapshot(
        agentName: s.agentName,
        semutId: s.semutId,
        koloniCode: s.koloniCode,
        date: s.date,
        saleOrderId: s.saleOrderId,
        lines: s.lines,
        paymentMethod: s.paymentMethod,
        note: s.note,
        buyerName: s.buyerName,
        buyerPhone: s.buyerPhone,
        buyerAddress: s.buyerAddress,
        qris: _qris,
      );

  Future<void> _createQris() async {
    if (_qrisBusy) return;
    final api = context.read<ApiClient>();
    setState(() => _qrisBusy = true);
    final ref = s.saleOrderId != null ? 'SO-${s.saleOrderId}' : 'TRX-${DateTime.now().millisecondsSinceEpoch}';
    final result = await api.createQrisInvoice(amount: s.total.round(), reference: ref);
    if (!mounted) return;
    setState(() {
      _qrisBusy = false;
      if (result.ok) {
        _qris = result.data;
        _qrisError = null;
      } else {
        _qrisError = result.error ?? 'Gagal membuat QRIS.';
      }
    });
  }

  Future<void> _checkQris() async {
    final qris = _qris;
    if (qris == null || _qrisChecking) return;
    final api = context.read<ApiClient>();
    setState(() => _qrisChecking = true);
    final date = qris.requestDate.length >= 10 ? qris.requestDate.substring(0, 10) : '';
    final result = await api.checkQrisStatus(invoiceId: qris.invoiceId, amount: qris.amountRupiah, date: date);
    if (!mounted) return;
    setState(() {
      _qrisChecking = false;
      if (result.error != null) {
        _qrisPaidInfo = result.error;
      } else if (result.paid) {
        _qrisPaidInfo = 'LUNAS via ${result.methodBy} — ${result.customerName}';
      } else {
        _qrisPaidInfo = 'Belum ada pembayaran masuk untuk QRIS ini.';
      }
    });
  }

  Future<void> _shareWhatsApp() async {
    try {
      await shareReceiptWhatsApp(_effective);
    } catch (e) {
      _showError(e);
    }
  }

  Future<void> _shareText() async {
    try {
      await shareReceiptText(_effective);
    } catch (e) {
      _showError(e);
    }
  }

  Future<void> _shareImage() async {
    if (_busyPdf) return;
    setState(() => _busyPdf = true);
    try {
      final boundary = _receiptKey.currentContext?.findRenderObject();
      if (boundary is! RenderRepaintBoundary) throw Exception('Struk belum siap dirender.');
      final image = await boundary.toImage(pixelRatio: 3.0);
      final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
      final bytes = byteData?.buffer.asUint8List();
      if (bytes == null) throw Exception('Gagal membuat PNG struk.');
      final dir = await getTemporaryDirectory();
      final ref = s.saleOrderId != null ? 'SO-${s.saleOrderId}' : DateTime.now().millisecondsSinceEpoch.toString();
      final file = File('${dir.path}/struk-$ref.png');
      await file.writeAsBytes(bytes, flush: true);
      await Share.shareXFiles(
        [XFile(file.path, mimeType: 'image/png')],
        text: 'Struk Belanja Agen LokalMart — $ref',
        subject: 'Struk Belanja $ref',
      );
    } catch (e) {
      _showError(e);
    } finally {
      if (mounted) setState(() => _busyPdf = false);
    }
  }

  void _showError(Object error) {
    if (!mounted) return;
    final message = error.toString().replaceFirst('Exception: ', '');
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    final dateFmt = DateFormat('dd MMM yyyy, HH:mm');
    return Scaffold(
      appBar: AppBar(
        title: const Text('Struk Belanja', style: TextStyle(fontFamily: kFontDisplay, color: kInk)),
        automaticallyImplyLeading: false,
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).popUntil((route) => route.isFirst),
            child: const Text('Selesai', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 28),
        children: [
          // Struk (dibungkus RepaintBoundary agar bisa dibagikan sebagai gambar)
          RepaintBoundary(
            key: _receiptKey,
            child: Card(
            color: const Color(0xFFF7F5EF),
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
            child: Padding(
              padding: const EdgeInsets.fromLTRB(18, 18, 18, 16),
              child: DefaultTextStyle(
                style: const TextStyle(color: Color(0xFF1C1C1E), fontFamily: 'Courier', fontSize: 12, height: 1.35),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Text(
                      'AGEN LOKALMART',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontFamily: kFontDisplay, fontSize: 18, fontWeight: FontWeight.w800, letterSpacing: 1.6, color: Color(0xFF1C1C1E)),
                    ),
                    Text(
                      'Struk Belanja${s.saleOrderId != null ? ' · SO-${s.saleOrderId}' : ''}',
                      textAlign: TextAlign.center,
                      style: const TextStyle(fontSize: 10, letterSpacing: 1.2, fontWeight: FontWeight.w700, color: Color(0xFF6B6B70)),
                    ),
                    const SizedBox(height: 10),
                    _dashedLine(),
                    const SizedBox(height: 10),
                    _kv('Agen', s.agentName),
                    if (s.semutId.isNotEmpty) _kv('ID', s.semutId),
                    if (s.koloniCode.isNotEmpty) _kv('Koloni', s.koloniCode),
                    _kv('Tanggal', dateFmt.format(s.date)),
                    _kv('Pembeli', s.buyerName.isEmpty ? 'Umum' : s.buyerName),
                    if (s.buyerPhone.trim().isNotEmpty) _kv('HP', s.buyerPhone.trim()),
                    if (s.buyerAddress.trim().isNotEmpty) _kv('Alamat', s.buyerAddress.trim()),
                    const SizedBox(height: 10),
                    _dashedLine(),
                    const SizedBox(height: 8),
                    for (final line in s.lines) ...[
                      Text(line.name, style: const TextStyle(fontWeight: FontWeight.w800)),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text('${line.qty} x ${rupiah(line.sellPrice)}'),
                          Text(rupiah(line.lineTotal), style: const TextStyle(fontWeight: FontWeight.w800)),
                        ],
                      ),
                      const SizedBox(height: 6),
                    ],
                    _dashedLine(),
                    const SizedBox(height: 8),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text('TOTAL (${s.itemCount} item)', style: const TextStyle(fontFamily: kFontDisplay, fontSize: 14, fontWeight: FontWeight.w800)),
                        Text(rupiah(s.total), style: const TextStyle(fontFamily: kFontDisplay, fontSize: 16, fontWeight: FontWeight.w800)),
                      ],
                    ),
                    const SizedBox(height: 4),
                    _kv('Pembayaran', s.paymentMethod),
                    if (s.note.trim().isNotEmpty) _kv('Catatan', s.note.trim()),
                    if (s.paymentMethod == 'QRIS') ...[
                      const SizedBox(height: 10),
                      _dashedLine(),
                      const SizedBox(height: 6),
                      const Text(
                        'SCAN QRIS UNTUK BAYAR',
                        textAlign: TextAlign.center,
                        style: TextStyle(fontSize: 9, letterSpacing: 1.5, fontWeight: FontWeight.w800, color: Color(0xFF6B6B70)),
                      ),
                      const SizedBox(height: 6),
                      if (_qris != null) ...[
                        Center(
                          child: Container(
                            padding: const EdgeInsets.all(8),
                            decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12)),
                            child: QrImageView(data: _qris!.content, size: 170, backgroundColor: Colors.white),
                          ),
                        ),
                        const SizedBox(height: 6),
                        Text(
                          rupiah(_qris!.amountRupiah.toDouble()),
                          textAlign: TextAlign.center,
                          style: const TextStyle(fontFamily: kFontDisplay, fontSize: 15, fontWeight: FontWeight.w800, color: Color(0xFF1C1C1E)),
                        ),
                        Text(
                          'INV ${_qris!.invoiceId}${_qris!.reference.isNotEmpty ? ' · ${_qris!.reference}' : ''}',
                          textAlign: TextAlign.center,
                          style: const TextStyle(fontSize: 9, color: Color(0xFF6B6B70)),
                        ),
                        if (_qris!.nmid.isNotEmpty)
                          Text(
                            'NMID ${_qris!.nmid}',
                            textAlign: TextAlign.center,
                            style: const TextStyle(fontSize: 9, color: Color(0xFF6B6B70)),
                          ),
                        const SizedBox(height: 2),
                        Text(
                          'Berlaku 30 menit sejak ${_qris!.requestDate.isEmpty ? 'QR dibuat' : _qris!.requestDate} WIB',
                          textAlign: TextAlign.center,
                          style: const TextStyle(fontSize: 9, fontWeight: FontWeight.w700, color: Color(0xFFB3541E)),
                        ),
                      ] else
                        const Padding(
                          padding: EdgeInsets.symmetric(vertical: 10),
                          child: Text(
                            'QRIS belum tersedia.\nGunakan tombol BUAT QRIS di bawah struk.',
                            textAlign: TextAlign.center,
                            style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: Color(0xFFB3541E), height: 1.4),
                          ),
                        ),
                    ],
                    const SizedBox(height: 10),
                    _dashedLine(),
                    const SizedBox(height: 8),
                    const Text(
                      'Terima kasih sudah berbelanja!',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontWeight: FontWeight.w700, color: Color(0xFF6B6B70)),
                    ),
                  ],
                ),
              ),
            ),
          ),
          ),
          const SizedBox(height: 14),
          FilledButton.icon(
            onPressed: _shareWhatsApp,
            icon: const Icon(Icons.chat_rounded),
            label: const Text('KIRIM KE WHATSAPP PEMBELI', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, letterSpacing: 0.4)),
            style: FilledButton.styleFrom(
              backgroundColor: const Color(0xFF25D366),
              foregroundColor: const Color(0xFF0B3B21),
              padding: const EdgeInsets.symmetric(vertical: 15),
            ),
          ),
          const SizedBox(height: 8),
          OutlinedButton.icon(
            onPressed: _shareImage,
            icon: _busyPdf
                ? const SizedBox(height: 18, width: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kInk))
                : const Icon(Icons.image_rounded),
            label: const Text('BAGIKAN STRUK GAMBAR', style: TextStyle(fontWeight: FontWeight.w800)),
            style: OutlinedButton.styleFrom(
              foregroundColor: kInk,
              side: const BorderSide(color: kLine),
              padding: const EdgeInsets.symmetric(vertical: 13),
            ),
          ),
          if (s.paymentMethod == 'QRIS') ...[
            const SizedBox(height: 8),
            OutlinedButton.icon(
              onPressed: _qrisChecking || _qrisBusy ? null : (_qris != null ? _checkQris : _createQris),
              icon: _qrisChecking || _qrisBusy
                  ? const SizedBox(height: 16, width: 16, child: CircularProgressIndicator(strokeWidth: 2, color: kInk))
                  : Icon(_qris != null ? Icons.fact_check_rounded : Icons.qr_code_2_rounded),
              label: Text(
                _qris != null ? 'CEK STATUS PEMBAYARAN' : 'BUAT QRIS',
                style: const TextStyle(fontWeight: FontWeight.w800),
              ),
              style: OutlinedButton.styleFrom(
                foregroundColor: kInk,
                side: const BorderSide(color: kLine),
                padding: const EdgeInsets.symmetric(vertical: 12),
              ),
            ),
            if ((_qrisError ?? '').isNotEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),
                child: Text(_qrisError!, textAlign: TextAlign.center, style: const TextStyle(color: Color(0xFFFF6B6B), fontSize: 11, fontWeight: FontWeight.w700)),
              ),
            if ((_qrisPaidInfo ?? '').isNotEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 2),
                child: Text(
                  _qrisPaidInfo!,
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    color: _qrisPaidInfo!.startsWith('LUNAS') ? const Color(0xFF7FE0A8) : kMuted,
                    fontSize: 11,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
          ],
          const SizedBox(height: 8),
          TextButton.icon(
            onPressed: _shareText,
            icon: const Icon(Icons.share_rounded, size: 18, color: kMuted),
            label: const Text('Bagikan teks struk', style: TextStyle(color: kMuted, fontWeight: FontWeight.w700)),
          ),
        ],
      ),
    );
  }

  Widget _kv(String label, String value) => Padding(
        padding: const EdgeInsets.only(bottom: 2),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(width: 78, child: Text(label.toUpperCase(), style: const TextStyle(fontSize: 9, letterSpacing: 0.8, fontWeight: FontWeight.w800, color: Color(0xFF8A8A8F)))),
            Expanded(child: Text(value)),
          ],
        ),
      );

  Widget _dashedLine() => const Text(
        '- - - - - - - - - - - - - - - - - - - - -',
        textAlign: TextAlign.center,
        style: TextStyle(color: Color(0xFFC9C7BE), letterSpacing: 1.5),
      );
}
