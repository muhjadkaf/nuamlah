import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:namlah_shared/namlah_shared.dart' show TripReceipt, rupiah;
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import '../services/file_saver.dart';
import '../services/print_page.dart';
import '../theme.dart';

/// Struk perjalanan ojek/kurir — data asli dari `project.task` + SO/invoice.
///
/// Sama seperti struk agen: foto struk bisa dibagikan via WhatsApp, dengan
/// fallback wa.me + tautan struk bertanda tangan dari server.
class TripReceiptScreen extends StatefulWidget {
  const TripReceiptScreen({super.key, required this.receipt});

  final TripReceipt receipt;

  @override
  State<TripReceiptScreen> createState() => _TripReceiptScreenState();
}

class _TripReceiptScreenState extends State<TripReceiptScreen> {
  final _boundaryKey = GlobalKey();
  bool _busy = false;

  TripReceipt get _r => widget.receipt;

  String get _filename => 'struk-trip-${_r.taskId}.png';

  String get _waText {
    final r = _r;
    return [
      '*STRUK PERJALANAN NAMLAH*',
      'No. Trip : #${r.taskId}',
      if (r.saleOrderName.isNotEmpty) 'SO       : ${r.saleOrderName}',
      if (r.invoiceName.isNotEmpty) 'Invoice  : ${r.invoiceName} (${r.invoiceState})',
      'Layanan  : ${r.serviceLabel}',
      'Rute     : ${r.pickup} → ${r.dropoff}',
      'Jarak    : ${(r.distanceMeters / 1000).toStringAsFixed(1).replaceAll('.', ',')} km · ±${r.durationSeconds ~/ 60} menit',
      'Tarif    : ${rupiah(r.fare)}',
      'Bayar    : ${r.paymentLabel}',
      if (r.driver.name.isNotEmpty)
        'Driver   : ${r.driver.name}${r.driver.vehicleLabel.isNotEmpty ? ' (${r.driver.vehicleLabel})' : ''}',
      if (r.departedAt.isNotEmpty) 'Berangkat: ${r.departedAt}',
      if (r.arrivedAt.isNotEmpty) 'Tiba     : ${r.arrivedAt}',
      if (r.shareUrl.isNotEmpty) 'Buka struk & pantau: ${r.shareUrl}',
      'Terima kasih sudah menggunakan Namlah.',
    ].join('\n');
  }

  String get _waPhone {
    var digits = _r.customer.phone.replaceAll(RegExp(r'[^0-9]'), '');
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
        if (bytes != null) await saveBytes(bytes, _filename);
        final launched = await launchUrl(waUri, mode: LaunchMode.externalApplication);
        if (!mounted) return;
        messenger.showSnackBar(SnackBar(
          content: Text(launched
              ? 'Foto struk tersimpan — lampirkan di WhatsApp.'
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
              title: 'Struk Trip #${_r.taskId}',
              subject: 'Struk Trip #${_r.taskId}',
            ),
          );
          return;
        } catch (_) {
          await saveBytes(bytes, _filename);
        }
      }
      final launched = await launchUrl(waUri, mode: LaunchMode.externalApplication);
      if (!launched && mounted) {
        messenger.showSnackBar(const SnackBar(content: Text('WhatsApp tidak bisa dibuka. Pastikan aplikasi terpasang.')));
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _savePng() async {
    if (_busy) return;
    setState(() => _busy = true);
    try {
      final bytes = await _capturePng();
      if (bytes == null) {
        if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Gagal membuat foto struk.')));
        return;
      }
      final saved = await saveBytes(bytes, _filename);
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Foto struk tersimpan: $saved')));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _print() {
    if (!printPage()) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Cetak hanya tersedia di aplikasi web.')));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(title: Text('Struk ${_r.serviceLabel}')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 14, 16, 24),
          children: [
            Center(
              child: RepaintBoundary(
                key: _boundaryKey,
                child: _TripStrukCard(receipt: _r),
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
                _waPhone.isNotEmpty ? 'Kirim struk via WhatsApp (${_r.customer.phone})' : 'Kirim struk via WhatsApp',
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
                    label: const Text('Simpan foto'),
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
            if (_r.shareUrl.isNotEmpty) ...[
              const SizedBox(height: 10),
              OutlinedButton.icon(
                onPressed: () => launchUrl(Uri.parse(_r.shareUrl), mode: LaunchMode.externalApplication),
                style: OutlinedButton.styleFrom(foregroundColor: kDeep, side: const BorderSide(color: kDeep, width: 1.4), padding: const EdgeInsets.symmetric(vertical: 12)),
                icon: const Icon(Icons.open_in_new_rounded, size: 19),
                label: const Text('Buka peta & monitoring trip'),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _TripStrukCard extends StatelessWidget {
  const _TripStrukCard({required this.receipt});

  final TripReceipt receipt;

  static const _divider = '----------------------------------------';

  @override
  Widget build(BuildContext context) {
    final r = receipt;
    final style = const TextStyle(fontSize: 11, color: kInk, height: 1.45);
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
        style: style,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('NAMLAH LOKALMART', textAlign: TextAlign.center, style: TextStyle(fontSize: 17, fontWeight: FontWeight.w900, letterSpacing: 2.4, color: kDeep)),
            const SizedBox(height: 2),
            Text('Struk ${r.serviceLabel}${r.koloniCode.isNotEmpty ? ' — ${r.koloniCode}' : ''}',
                textAlign: TextAlign.center, style: const TextStyle(fontSize: 10, color: kMuted)),
            const SizedBox(height: 8),
            Text('Trip #${r.taskId} · ${r.createdAt}', style: const TextStyle(fontSize: 10, color: kMuted)),
            if (r.saleOrderName.isNotEmpty) _row('Sales order', r.saleOrderName),
            if (r.invoiceName.isNotEmpty) _row('Invoice', '${r.invoiceName} (${r.invoiceState})'),
            const SizedBox(height: 6),
            const Text(_divider, maxLines: 1, overflow: TextOverflow.clip, style: TextStyle(color: kMuted, fontSize: 10)),
            const SizedBox(height: 6),
            _row('Jemput', r.pickup),
            _row('Tujuan', r.dropoff),
            _row('Jarak', '${(r.distanceMeters / 1000).toStringAsFixed(1).replaceAll('.', ',')} km'),
            _row('Durasi', '±${r.durationSeconds ~/ 60} menit'),
            if (r.departedAt.isNotEmpty) _row('Berangkat', r.departedAt),
            if (r.arrivedAt.isNotEmpty) _row('Tiba', r.arrivedAt),
            if (r.driver.name.isNotEmpty) _row('Driver', r.driver.name),
            if (r.driver.vehicleLabel.isNotEmpty) _row('Kendaraan', r.driver.vehicleLabel),
            const SizedBox(height: 6),
            const Text(_divider, maxLines: 1, overflow: TextOverflow.clip, style: TextStyle(color: kMuted, fontSize: 10)),
            const SizedBox(height: 6),
            Row(
              children: [
                const Expanded(child: Text('TOTAL', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13, color: kDeep))),
                Text(rupiah(r.fare), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: kDeep)),
              ],
            ),
            const SizedBox(height: 4),
            _row('Pembayaran', r.paymentLabel),
            if (r.customer.name.isNotEmpty) _row('Pelanggan', r.customer.name),
            if (r.customer.phone.isNotEmpty) _row('WhatsApp', r.customer.phone),
            const SizedBox(height: 10),
            const Text('Terima kasih sudah menggunakan Namlah 🐜', textAlign: TextAlign.center, style: TextStyle(fontSize: 10, color: kMuted)),
          ],
        ),
      ),
    );
  }

  Widget _row(String label, String value) => Padding(
        padding: const EdgeInsets.only(top: 3),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(width: 84, child: Text(label, style: const TextStyle(fontSize: 10, color: kMuted))),
            Expanded(child: Text(value, style: const TextStyle(fontSize: 10.5, color: kInk, fontWeight: FontWeight.w600))),
          ],
        ),
      );
}
