import 'dart:math';

import 'package:namlah_shared/namlah_shared.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api_client.dart';
import '../cart.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';

class CheckoutScreen extends StatefulWidget {
  const CheckoutScreen({super.key});

  @override
  State<CheckoutScreen> createState() => _CheckoutScreenState();
}

class _CheckoutScreenState extends State<CheckoutScreen> {
  final _banner = BannerCollapseController();
  final _receiverName = TextEditingController();
  final _receiverPhone = TextEditingController();
  final _receiverAddress = TextEditingController();
  final _note = TextEditingController();
  final _guestName = TextEditingController();
  final _guestPhone = TextEditingController();
  final _guestAddress = TextEditingController();

  String _fulfillment = 'deliver';
  String _paymentMethod = 'cod';
  late final String _clientRef = _generateRef();
  bool _busy = false;
  String? _error;

  String _generateRef() {
    final rand = Random().nextInt(0xFFFFFF).toRadixString(16).padLeft(6, '0');
    return 'flutter.${DateTime.now().millisecondsSinceEpoch.toRadixString(36)}.$rand';
  }

  @override
  void initState() {
    super.initState();
    final identity = context.read<ApiClient>().identity;
    _receiverName.text = identity?.name ?? '';
  }

  @override
  void dispose() {
    _banner.dispose();
    _receiverName.dispose();
    _receiverPhone.dispose();
    _receiverAddress.dispose();
    _note.dispose();
    _guestName.dispose();
    _guestPhone.dispose();
    _guestAddress.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final cart = context.read<CartStore>();
    if (cart.items.isEmpty) return;
    if (_fulfillment == 'deliver' && _receiverAddress.text.trim().length < 6) {
      setState(() => _error = 'Alamat pengiriman wajib diisi untuk pengiriman kurir.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    try {
      final result = await api.checkoutGuest(
        items: cart.checkoutItems(),
        fulfillment: _fulfillment,
        shipName: _receiverName.text.trim(),
        shipPhone: _receiverPhone.text.trim(),
        shipAddress: _receiverAddress.text.trim(),
        note: _note.text,
        clientRef: _clientRef,
        guestName: _guestName.text.trim().isEmpty ? null : _guestName.text,
        guestPhone: _guestPhone.text.trim().isEmpty ? null : _guestPhone.text,
        guestAddress: _guestAddress.text.trim().isEmpty ? null : _guestAddress.text,
        paymentMethod: _paymentMethod,
      );
      if (!mounted) return;
      if (result['ok'] == true) {
        if (!mounted) return;
        await cart.clear();
        if (!mounted) return;
        final soName = '${result['saleOrderName'] ?? result['saleOrderId'] ?? '-'}';
        final invoices = (result['invoices'] as List?) ?? const [];
        final invoiceLabel = invoices.isNotEmpty && invoices.first is Map ? '${invoices.first['name'] ?? 'INV'}' : null;
        final payment = (result['payment'] as Map?) ?? const {};
        final redirectUrl = payment['redirectUrl'] as String?;
        final paymentError = payment['error'] as String?;
        final priceKind = '${result['priceKind'] ?? ''}';
        String paymentLine = 'Pembayaran COD / transfer saat kurir mengantar.';
        if (_paymentMethod == 'qris' || _paymentMethod == 'xendit') {
          paymentLine = 'Selesaikan pembayaran lewat halaman Xendit (QRIS/e-wallet/VA).';
        }
        if (paymentError != null && paymentError.isNotEmpty) {
          paymentLine = 'Order terkonfirmasi, tapi pembayaran online gagal: $paymentError';
        }

        if (redirectUrl != null && redirectUrl.isNotEmpty) {
          final uri = Uri.tryParse(redirectUrl);
          if (uri != null) {
            await launchUrl(uri, mode: LaunchMode.externalApplication);
          }
        }
        if (!mounted) return;

        await showDialog<void>(
          context: context,
          builder: (context) => AlertDialog(
            icon: const Icon(Icons.check_circle_rounded, size: 44, color: kGreen),
            title: const Text('Pesanan tercatat!'),
            content: Text('Sale Order $soName terkonfirmasi dan tersimpan di Odoo.${invoiceLabel != null ? '\nInvoice: $invoiceLabel.' : ''}${priceKind.isNotEmpty ? '\nHarga: $priceKind.' : ''}\n\n$paymentLine'),
            actions: [FilledButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Siap!'))],
          ),
        );
        if (!mounted) return;
        Navigator.of(context).popUntil((route) => route.isFirst);
      } else {
        setState(() {
          _error = '${result['error'] ?? 'Checkout gagal.'}';
          _busy = false;
        });
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Koneksi gagal — pesanan TIDAK terkirim ganda (clientRef tersimpan). Coba lagi saat sinyal membaik.';
        _busy = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final cart = context.watch<CartStore>();

    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Checkout',
            onBack: () => Navigator.of(context).maybePop(),
          ),
          Expanded(
            child: Scaffold(
      body: ListView(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 28),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Column(
                children: [
                  for (final item in cart.items)
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 3),
                      child: Row(
                        children: [
                          SizedBox(width: 34, child: Text('${item.qty}×', style: const TextStyle(fontWeight: FontWeight.w800, color: kMuted))),
                          Expanded(child: Text(item.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12.5))),
                          Text(rupiah(item.price * item.qty), style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700)),
                        ],
                      ),
                    ),
                  const Divider(height: 18),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text('Total', style: TextStyle(fontWeight: FontWeight.w900)),
                      Text(rupiah(cart.total), style: const TextStyle(fontWeight: FontWeight.w900, color: kGreen, fontSize: 15)),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          const Text('Cara menerima pesanan', style: TextStyle(fontWeight: FontWeight.w800, color: kDeep)),
          const SizedBox(height: 8),
          SegmentedButton<String>(
            segments: const [
              ButtonSegment(value: 'deliver', icon: Icon(Icons.local_shipping_outlined), label: Text('Kurir antar')),
              ButtonSegment(value: 'pickup', icon: Icon(Icons.storefront_outlined), label: Text('Ambil di tempat')),
            ],
            selected: {_fulfillment},
            onSelectionChanged: (selection) => setState(() => _fulfillment = selection.first),
          ),
          const SizedBox(height: 14),
          const Text('Cara bayar', style: TextStyle(fontWeight: FontWeight.w800, color: kDeep)),
          const SizedBox(height: 8),
          SegmentedButton<String>(
            segments: const [
              ButtonSegment(value: 'cod', icon: Icon(Icons.payments_outlined), label: Text('COD / Tunai')),
              ButtonSegment(value: 'qris', icon: Icon(Icons.qr_code_2_rounded), label: Text('QRIS · Xendit')),
            ],
            selected: {_paymentMethod},
            onSelectionChanged: (selection) => setState(() => _paymentMethod = selection.first),
          ),
          const SizedBox(height: 14),
          TextField(controller: _receiverName, decoration: const InputDecoration(labelText: 'Nama penerima', prefixIcon: Icon(Icons.badge_outlined))),
          const SizedBox(height: 10),
          TextField(controller: _receiverPhone, keyboardType: TextInputType.phone, decoration: const InputDecoration(labelText: 'No. HP / WA', prefixIcon: Icon(Icons.phone_outlined))),
          const SizedBox(height: 10),
          if (_fulfillment == 'deliver') ...[
            TextField(
              controller: _receiverAddress,
              maxLines: 2,
              decoration: const InputDecoration(labelText: 'Alamat pengiriman lengkap', prefixIcon: Icon(Icons.place_outlined), alignLabelWithHint: true),
            ),
            const SizedBox(height: 10),
          ],
          TextField(controller: _note, maxLines: 2, decoration: const InputDecoration(labelText: 'Catatan untuk kurir/koloni (opsional)', prefixIcon: Icon(Icons.notes_outlined), alignLabelWithHint: true)),
          const SizedBox(height: 12),
          ExpansionTile(
            tilePadding: EdgeInsets.zero,
            title: const Text('Untuk pelanggan lain (khusus Kasir/Ratu — opsional)', style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700)),
            children: [
              TextField(controller: _guestName, decoration: const InputDecoration(labelText: 'Nama pelanggan')),
              const SizedBox(height: 10),
              TextField(controller: _guestPhone, keyboardType: TextInputType.phone, decoration: const InputDecoration(labelText: 'No. HP pelanggan')),
              const SizedBox(height: 10),
              TextField(controller: _guestAddress, decoration: const InputDecoration(labelText: 'Alamat pelanggan')),
            ],
          ),
          if (_error != null) ...[
            const SizedBox(height: 8),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(color: const Color(0xFFFBE9E4), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE8B7AB))),
              child: Text(_error!, style: const TextStyle(color: Color(0xFFB3372A), fontWeight: FontWeight.w600, fontSize: 12)),
            ),
          ],
          const SizedBox(height: 18),
          FilledButton.icon(
            onPressed: _busy ? null : _submit,
            style: FilledButton.styleFrom(backgroundColor: kGreen, minimumSize: const Size.fromHeight(52)),
            icon: _busy
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2.2, color: Colors.white))
                : const Icon(Icons.verified_rounded),
            label: Text(_busy ? 'Mengirim pesanan…' : 'Konfirmasi Pesanan', style: const TextStyle(fontWeight: FontWeight.w800)),
          ),
          const SizedBox(height: 8),
        ],
      ),
            ),
          ),
        ],
      ),
    );
  }
}
