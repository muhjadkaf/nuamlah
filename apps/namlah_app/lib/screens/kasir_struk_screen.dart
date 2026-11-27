import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:namlah_shared/namlah_shared.dart' show ReceiptSnapshot, rupiah;
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import '../services/file_saver.dart';
import '../services/print_page.dart';
import '../theme.dart';

/// Layar struk kasir — setara dengan halaman `/namlah/kasir/struk/<id>` di
/// portal Odoo: ringkasan transaksi + kirim struk ke WhatsApp pembeli.
///
/// "Kirim foto struk" menangkap widget struk via [RepaintBoundary] menjadi
/// PNG, lalu membagikannya lewat share sheet (WhatsApp, dsb.). Bila share
/// dengan file tidak tersedia, fallback: unduh PNG + buka wa.me dengan teks
/// struk (perilaku yang sama dengan portal Odoo).
class KasirStrukScreen extends StatefulWidget {
  const KasirStrukScreen({super.key, required this.receipt});

  final ReceiptSnapshot receipt;

  @override
  State<KasirStrukScreen> createState() => _KasirStrukScreenState();
}

class _KasirStrukScreenState extends State<KasirStrukScreen> {
  final _boundaryKey = GlobalKey();
  bool _busy = false;

  ReceiptSnapshot get _r => widget.receipt;

  String get _orderLabel => _r.saleOrderId != null ? 'SO #${_r.saleOrderId}' : 'Transaksi Kasir';

  String get _filename {
    final stamp = _r.date.millisecondsSinceEpoch;
    final id = _r.saleOrderId?.toString() ?? '$stamp';
    return 'struk-kasir-$id.png';
  }

  String get _waText {
    final r = _r;
    return [
      '*STRUK KASIR - Namlah Lokalmart*',
      'Agen: ${r.agentName}${r.semutId.isNotEmpty ? ' (${r.semutId})' : ''}',
      'No: $_orderLabel',
      'Pembeli: ${r.buyerName.isNotEmpty ? r.buyerName : 'Umum'}',
      '',
      for (final line in r.lines)
        '${line.qty} x ${line.name} = ${rupiah(line.lineTotal)}',
      '',
      '*TOTAL: ${rupiah(r.total)}*',
      'Pembayaran: ${r.paymentMethod}',
      if (r.note.trim().isNotEmpty) r.note.trim(),
    ].join('\n');
  }

  String get _waPhone {
    var digits = _r.buyerPhone.replaceAll(RegExp(r'[^0-9]'), '');
    if (digits.startsWith('0062')) digits = digits.substring(2);
    if (digits.startsWith('0')) digits = '62${digits.substring(1)}';
    if (digits.startsWith('8')) digits = '62$digits';
    return digits;
  }

  Future<Uint8List?> _capturePng() async {
    try {
      await WidgetsBinding.instance.endOfFrame;
      final boundary = _boundaryKey.currentContext?.findRenderObject() as RenderRepaintBoundary?;
      if (boundary == null) return null;
      final image = await boundary.toImage(pixelRatio: 3);
      final data = await image.toByteData(format: ui.ImageByteFormat.png);
      return data?.buffer.asUint8List();
    } catch (_) {
      return null;
    }
  }

  Future<void> _shareViaWhatsApp() async {
    if (_busy) return;
    setState(() => _busy = true);
    final messenger = ScaffoldMessenger.of(context);
    try {
      final bytes = await _capturePng();
      final phone = _waPhone;
      final waUri = Uri.parse(
        phone.isNotEmpty
            ? 'https://wa.me/$phone?text=${Uri.encodeComponent(_waText)}'
            : 'https://wa.me/?text=${Uri.encodeComponent(_waText)}',
      );
      if (kIsWeb) {
        // Browser tidak bisa melampirkan file ke WhatsApp secara langsung:
        // unduh foto struk, lalu buka wa.me dengan teks struk.
        if (bytes != null) await saveBytes(bytes, _filename);
        final launched = await launchUrl(waUri, mode: LaunchMode.externalApplication);
        if (!mounted) return;
        messenger.showSnackBar(SnackBar(
          content: Text(launched
              ? 'Foto struk tersimpan di unduhan — buka WhatsApp dan lampirkan fotonya.'
              : 'WhatsApp tidak bisa dibuka. Foto struk sudah terunduh.'),
        ));
        return;
      }
      if (bytes != null) {
        try {
          await SharePlus.instance.share(
            ShareParams(
              files: [XFile.fromData(bytes, mimeType: 'image/png', name: _filename)],
              text: _waText,
              title: 'Struk $_orderLabel',
              subject: 'Struk $_orderLabel',
            ),
          );
          return;
        } catch (_) {
          // Share sheet gagal — fallback: simpan PNG lalu buka wa.me dengan teks.
          await saveBytes(bytes, _filename);
        }
      }
      final launched = await launchUrl(waUri, mode: LaunchMode.externalApplication);
      if (!launched && mounted) {
        messenger.showSnackBar(const SnackBar(content: Text('WhatsApp tidak bisa dibuka. Pastikan aplikasi terpasang.')));
      } else if (mounted && bytes != null) {
        messenger.showSnackBar(const SnackBar(content: Text('Foto struk tersimpan — lampirkan di chat WhatsApp.')));
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _savePng() async {
    if (_busy) return;
    setState(() => _busy = true);
    final messenger = ScaffoldMessenger.of(context);
    try {
      final bytes = await _capturePng();
      if (bytes == null) {
        messenger.showSnackBar(const SnackBar(content: Text('Gagal membuat foto struk.')));
        return;
      }
      final saved = await saveBytes(bytes, _filename);
      messenger.showSnackBar(SnackBar(content: Text('Foto struk tersimpan: $saved')));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _print() {
    final ok = printPage();
    if (!ok) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Cetak hanya tersedia di aplikasi web.')));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(title: const Text('Struk Belanja')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 14, 16, 24),
          children: [
            Center(
              child: RepaintBoundary(
                key: _boundaryKey,
                child: _StrukCard(receipt: _r, orderLabel: _orderLabel),
              ),
            ),
            const SizedBox(height: 18),
            FilledButton.icon(
              onPressed: _busy ? null : _shareViaWhatsApp,
              style: FilledButton.styleFrom(backgroundColor: kGreen, padding: const EdgeInsets.symmetric(vertical: 14)),
              icon: _busy
                  ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : const Icon(Icons.send_rounded),
              label: Text(
                _waPhone.isNotEmpty ? 'Kirim foto struk via WhatsApp (${_r.buyerPhone})' : 'Kirim foto struk via WhatsApp',
                style: const TextStyle(fontWeight: FontWeight.w800),
              ),
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _busy ? null : _savePng,
                    style: OutlinedButton.styleFrom(foregroundColor: kInk, side: const BorderSide(color: kInk, width: 1.4), padding: const EdgeInsets.symmetric(vertical: 12)),
                    icon: const Icon(Icons.image_outlined, size: 19),
                    label: const Text('Simpan foto (PNG)'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _busy ? null : _print,
                    style: OutlinedButton.styleFrom(foregroundColor: kInk, side: const BorderSide(color: kInk, width: 1.4), padding: const EdgeInsets.symmetric(vertical: 12)),
                    icon: const Icon(Icons.print_outlined, size: 19),
                    label: const Text('Cetak'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            TextButton.icon(
              onPressed: () => Navigator.of(context).pop(),
              icon: const Icon(Icons.add_rounded),
              label: const Text('Transaksi baru'),
            ),
          ],
        ),
      ),
    );
  }
}

class _StrukCard extends StatelessWidget {
  const _StrukCard({required this.receipt, required this.orderLabel});

  final ReceiptSnapshot receipt;
  final String orderLabel;

  static const _divider = '----------------------------------------';

  @override
  Widget build(BuildContext context) {
    final r = receipt;
    final dateLabel = '${r.date.day.toString().padLeft(2, '0')}/${r.date.month.toString().padLeft(2, '0')}/${r.date.year} '
        '${r.date.hour.toString().padLeft(2, '0')}:${r.date.minute.toString().padLeft(2, '0')}';
    final baseStyle = const TextStyle(fontSize: 11, color: kInk, height: 1.45);
    return Container(
      width: 340,
      padding: const EdgeInsets.fromLTRB(18, 18, 18, 16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(6),
        border: Border.all(color: const Color(0xFFE4E8DE)),
        boxShadow: const [BoxShadow(color: Color(0x1A142018), blurRadius: 14, offset: Offset(0, 6))],
      ),
      child: DefaultTextStyle(
        style: baseStyle,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('NAMLAH LOKALMART', textAlign: TextAlign.center, style: TextStyle(fontSize: 17, fontWeight: FontWeight.w900, letterSpacing: 2.4, color: kDeep)),
            const SizedBox(height: 2),
            Text('Struk Kasir${r.koloniCode.isNotEmpty ? ' — ${r.koloniCode}' : ''}', textAlign: TextAlign.center, style: const TextStyle(fontSize: 10, color: kMuted)),
            const SizedBox(height: 8),
            Text('$orderLabel · $dateLabel', style: const TextStyle(fontSize: 10, color: kMuted)),
            Text('Agen: ${r.agentName}${r.semutId.isNotEmpty ? ' (${r.semutId})' : ''}', style: const TextStyle(fontSize: 10, color: kMuted)),
            const SizedBox(height: 6),
            const Text(_divider, maxLines: 1, overflow: TextOverflow.clip, style: TextStyle(color: kMuted, fontSize: 10)),
            const SizedBox(height: 6),
            for (final line in r.lines) ...[
              Text(line.name, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 11.5, color: kInk)),
              Padding(
                padding: const EdgeInsets.only(left: 8, bottom: 6),
                child: Row(
                  children: [
                    Expanded(child: Text('${line.qty} x ${rupiah(line.sellPrice)}', style: baseStyle)),
                    Text(rupiah(line.lineTotal), style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 11.5)),
                  ],
                ),
              ),
            ],
            const Text(_divider, maxLines: 1, overflow: TextOverflow.clip, style: TextStyle(color: kMuted, fontSize: 10)),
            const SizedBox(height: 6),
            Row(
              children: [
                const Expanded(child: Text('TOTAL', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13, color: kDeep))),
                Text(rupiah(r.total), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: kDeep)),
              ],
            ),
            const SizedBox(height: 4),
            _row('Pembayaran', r.paymentMethod),
            _row('Pembeli', r.buyerName.isNotEmpty ? r.buyerName : 'Umum'),
            if (r.buyerPhone.isNotEmpty) _row('WhatsApp', r.buyerPhone),
            if (r.buyerAddress.isNotEmpty) _row('Alamat', r.buyerAddress),
            if (r.note.trim().isNotEmpty) ...[
              const SizedBox(height: 6),
              Text(r.note.trim(), style: const TextStyle(fontSize: 10, color: kMuted, fontStyle: FontStyle.italic)),
            ],
            if (r.totalMargin > 0) ...[
              const SizedBox(height: 6),
              Text('Margin agen: +${rupiah(r.totalMargin)}', style: const TextStyle(fontSize: 9.5, color: kGreen, fontWeight: FontWeight.w700)),
            ],
            const SizedBox(height: 10),
            const Text('Terima kasih sudah berbelanja di Koloni 🐜', textAlign: TextAlign.center, style: TextStyle(fontSize: 10, color: kMuted)),
          ],
        ),
      ),
    );
  }

  Widget _row(String label, String value) => Padding(
        padding: const EdgeInsets.only(top: 2),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(width: 84, child: Text(label, style: const TextStyle(fontSize: 10, color: kMuted))),
            Expanded(child: Text(value, style: const TextStyle(fontSize: 10.5, color: kInk, fontWeight: FontWeight.w600))),
          ],
        ),
      );
}
