import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'chat_cs_screen.dart';
import 'package:namlah_shared/namlah_shared.dart';

class CheckoutScreen extends StatefulWidget {
  final double total;

  const CheckoutScreen({super.key, required this.total});

  @override
  State<CheckoutScreen> createState() => _CheckoutScreenState();
}

class _CheckoutScreenState extends State<CheckoutScreen> {
  bool _delivery = true;
  bool _busy = false;
  String? _error;
  final _formKey = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _phone = TextEditingController();
  final _address = TextEditingController();
  final _note = TextEditingController();
  String _payment = 'Tunai';

  static const _payments = ['Tunai', 'QRIS', 'Transfer', 'Kartu'];

  @override
  void initState() {
    super.initState();
    final identity = context.read<ApiClient>().identity;
    _name.text = identity?.name ?? '';
    _address.text = '';
    _phone.text = '';
  }

  @override
  void dispose() {
    _name.dispose();
    _phone.dispose();
    _address.dispose();
    _note.dispose();
    super.dispose();
  }

  static List<CityKoloni>? _citiesCache;

  Future<List<CityKoloni>> _knownCities() async {
    if (_citiesCache != null) return _citiesCache!;
    _citiesCache = await context.read<ApiClient>().fetchCityKolonis();
    return _citiesCache!;
  }

  static String _norm(String value) {
    var v = value.toLowerCase().trim();
    v = v.replaceAll('\u0301', '').replaceAll('\u0300', '').replaceAll('\u0302', '').replaceAll('\u0308', '').replaceAll('\u0309', '').replaceAll('\u030a', '').replaceAll('\u0303', '').replaceAll('\u0327', '').replaceAll('\u0304', '');
    return v
        .replaceAll(RegExp(r'^(kota|kabupaten|administrasi|admin)\s+'), '')
        .replaceAll(RegExp(r'[^a-z0-9]+'), '');
  }

  /// Deteksi kota dari teks alamat (pencarian nama kota terpanjang yang muncul).
  static String? _detectCityName(String address, List<CityKoloni> cities) {
    final norm = _norm(address);
    if (norm.isEmpty) return null;
    var bestLen = 0;
    String? best;
    for (final city in cities) {
      if (city.city.length < 4) continue;
      final n = _norm(city.city);
      if (n.length >= 4 && norm.contains(n) && n.length > bestLen) {
        best = city.city;
        bestLen = n.length;
      }
    }
    return best;
  }

  static bool _citiesMatch(String a, String b) => _norm(a) == _norm(b);

  Future<void> _showJastipBlocked(CartItem item, String? addressCity) async {
    final available = item.availableCities.join(', ');
    final note = addressCity == null
        ? 'Alamat pengantaran Anda tidak terdeteksi kotanya. Produk jastip "${item.name}" hanya tersedia di: $available.'
        : 'Produk jastip "${item.name}" tidak tersedia untuk alamat $addressCity. Tersedia di: $available. Silakan pesan via Chat CS.';
    final openChat = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Tidak tersedia di kota Anda', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: Text(note, style: const TextStyle(color: kMuted, fontSize: 12, height: 1.45)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Batal', style: TextStyle(color: kMuted))),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg),
            child: const Text('Chat CS'),
          ),
        ],
      ),
    );
    if (openChat == true && mounted) {
      Navigator.of(context).push(MaterialPageRoute(builder: (_) => ChatCsScreen(note: note)));
    }
  }

  Future<void> _submit() async {
    if (_busy) return;
    if (!(_formKey.currentState?.validate() ?? false)) {
      setState(() => _error = 'Periksa isian formulir di atas.');
      return;
    }
    final api = context.read<ApiClient>();
    final items = await api.loadCart();
    if (items.isEmpty) {
      setState(() => _error = 'Keranjang kosong.');
      return;
    }
    final name = _name.text.trim();
    if (_delivery && _address.text.trim().isEmpty) {
      return; // sudah divalidasi Form
    }
    // Pre-cek jastip (cerminan validasi server) — agar bisa langsung arahkan ke Chat CS.
    if (_delivery) {
      final cities = await _knownCities();
      final address = _address.text.trim();
      final addressCity = _detectCityName(address, cities);
      if (addressCity != null) {
        for (final item in items.where((i) => i.availableCities.isNotEmpty)) {
          final ok = item.availableCities.any((c) => _citiesMatch(c, addressCity));
          if (!ok) {
            await _showJastipBlocked(item, addressCity);
            return;
          }
        }
      }
    }
    // Mode offline ATAU toko tutup: antre pesanan lokal, kirim saat jaringan/toko buka.
    final online = await api.isOnline();
    final storeClosed = !api.isStoreOpen;
    if (!online || storeClosed) {
      setState(() {
        _busy = true;
        _error = null;
      });
      await api.enqueueOrder(
        items: items,
        delivery: _delivery,
        shipName: name,
        shipPhone: _phone.text,
        shipAddress: _address.text,
        note: _note.text,
        paymentMethod: _payment,
        total: widget.total,
      );
      await api.clearCart();
      if (!mounted) return;
      await showDialog<void>(
        context: context,
        builder: (ctx) => AlertDialog(
          backgroundColor: kSurface2,
          title: Row(children: [Icon(storeClosed ? Icons.storefront_outlined : Icons.cloud_off_rounded, color: Colors.white, size: 24), const SizedBox(width: 10), Text(storeClosed ? 'Toko sedang tutup' : 'Tersimpan offline', style: const TextStyle(color: kInk, fontWeight: FontWeight.w800))]),
          content: Text(storeClosed
              ? '${api.storeStatus.reason}. Pesanan Anda disimpan di perangkat — akan dikirim otomatis saat toko buka dan HP tersambung internet. Anda bisa memeriksanya di tab Pesanan.'
              : 'Pesanan Anda disimpan di perangkat — akan terkirim otomatis saat HP tersambung internet. Anda bisa memeriksanya di tab Pesanan.', style: const TextStyle(color: kMuted, fontSize: 12, height: 1.4)),
          actions: [FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg),
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Mengerti'),
          )],
        ),
      );
      if (!mounted) return;
      Navigator.of(context).popUntil((route) => route.isFirst);
      return;
    }

    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final result = await api.checkout(
        items: items,
        delivery: _delivery,
        shipName: name,
        shipPhone: _phone.text,
        shipAddress: _address.text,
        note: _note.text,
        paymentMethod: _payment,
      );
      if (!mounted) return;
      await api.clearCart();
      // Sekalian kirim pesanan tertunda yang mungkin masih di antrian.
      unawaited(api.syncOfflineOrders());
      if (!mounted) return;
      await showDialog<void>(
        context: context,
        builder: (ctx) => AlertDialog(
          backgroundColor: kSurface2,
          title: const Row(children: [Icon(Icons.check_circle_rounded, color: Colors.white, size: 26), SizedBox(width: 10), Text('Pesanan tersimpan', style: TextStyle(color: kInk, fontWeight: FontWeight.w800))]),
          content: Text(result?.name ?? 'Pesanan tercatat di Odoo.', style: const TextStyle(color: kMuted)),
          actions: [FilledButton(style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), onPressed: () => Navigator.pop(ctx), child: const Text('OK'))],
        ),
      );
      if (mounted) Navigator.of(context).popUntil((route) => route.isFirst);
    } catch (e) {
      if (!mounted) return;
      final text = e.toString().replaceFirst('Exception: ', '');
      // Error 422 dari server: produk jastip tidak tersedia di kota alamat → tawarkan Chat CS.
      if (text.toLowerCase().contains('tidak tersedia untuk alamat')) {
        setState(() {
          _busy = false;
          _error = text;
        });
        final item = items.firstWhere(
          (i) => text.contains(i.name),
          orElse: () => items.firstWhere((i) => i.availableCities.isNotEmpty, orElse: () => items.first),
        );
        await _showJastipBlocked(item, null);
        return;
      }
      setState(() {
        _busy = false;
        _error = text;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Checkout', style: TextStyle(fontFamily: kFontDisplay, color: kInk))),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 24),
        children: [
          Card(
            child: Column(
              children: [
                ListTile(
                  title: const Text('Cara menerima', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13, color: kInk)),
                  subtitle: const Text('Ambil di toko atau diantar kurir', style: TextStyle(fontSize: 11, color: kMuted)),
                ),
                Row(
                  children: [
                    Expanded(
                      child: _DeliveryChip(
                        label: 'Ambil di Toko',
                        subtitle: 'Gratis biaya',
                        selected: !_delivery,
                        onTap: () => setState(() => _delivery = false),
                        icon: Icons.storefront_rounded,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: _DeliveryChip(
                        label: 'Antar ke Alamat',
                        subtitle: 'Diantar kurir',
                        selected: _delivery,
                        onTap: () => setState(() => _delivery = true),
                        icon: Icons.local_shipping_rounded,
                      ),
                    ),
                    const SizedBox(width: 10),
                  ],
                ),
                const SizedBox(height: 10),
                Padding(
                  padding: const EdgeInsets.fromLTRB(14, 0, 14, 14),
                  child: Form(
                    key: _formKey,
                    autovalidateMode: AutovalidateMode.onUserInteraction,
                    child: Column(
                      children: [
                        TextFormField(controller: _name, textInputAction: TextInputAction.next, decoration: const InputDecoration(labelText: 'Nama penerima *', prefixIcon: Icon(Icons.person_outline_rounded, color: kMuted)), validator: (v) => (v ?? '').trim().length < 2 ? 'Nama penerima wajib diisi (min. 2 karakter)' : null),
                        const SizedBox(height: 10),
                        if (_delivery) ...[
                          TextFormField(controller: _phone, keyboardType: TextInputType.phone, textInputAction: TextInputAction.next, decoration: const InputDecoration(labelText: 'No. HP / WA *', prefixIcon: Icon(Icons.phone_outlined, color: kMuted)), validator: (v) { final t = (v ?? '').trim().replaceAll(RegExp(r'[^0-9+]'), ''); if (t.length < 8) return 'No. HP/WA wajib diisi (min. 8 digit)'; if (!RegExp(r'^(\+62|62|0)8[0-9]{6,13}$').hasMatch(t)) return 'Format no. HP/WA tidak valid (contoh: 0812xxxxxxx)'; return null; }),
                          const SizedBox(height: 10),
                          TextFormField(controller: _address, maxLines: 2, textInputAction: TextInputAction.done, decoration: const InputDecoration(labelText: 'Alamat pengantaran *', prefixIcon: Icon(Icons.place_outlined, color: kMuted)), validator: (v) => _delivery && (v ?? '').trim().isEmpty ? 'Alamat pengantaran wajib diisi. Kosongkan bila ambil di toko.' : null),
                        ],
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text('METODE BAYAR', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    children: [
                      for (final method in _payments) _PaymentChip(label: method, selected: _payment == method, onTap: () => setState(() => _payment = method)),
                    ],
                  ),
                  const SizedBox(height: 10),
                  TextField(controller: _note, decoration: const InputDecoration(labelText: 'Catatan (opsional)', prefixIcon: Icon(Icons.notes_rounded, color: kMuted))),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                children: [
                  Row(children: [const Expanded(child: Text('Total', style: TextStyle(color: kMuted, fontSize: 13))), Text(_payment, style: const TextStyle(color: kInk, fontWeight: FontWeight.w700))]),
                  const Divider(height: 18),
                  Row(children: [
                    const Expanded(child: Text('BAYAR', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, color: kInk))),
                    Text(rupiah(widget.total), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 22, color: kInk)),
                  ]),
                ],
              ),
            ),
          ),
          if (_error != null) ...[
            const SizedBox(height: 10),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(color: const Color(0x1FFB6F5B), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0x40FB6F5B))),
              child: Text(_error!, style: const TextStyle(color: Color(0xFFFFB4A6), fontSize: 12, fontWeight: FontWeight.w600)),
            ),
          ],
          const SizedBox(height: 14),
          FilledButton(
            onPressed: _busy ? null : _submit,
            style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg, padding: const EdgeInsets.symmetric(vertical: 16)),
            child: _busy
                ? const SizedBox(height: 22, width: 22, child: CircularProgressIndicator(strokeWidth: 2.4, color: Colors.black))
                : Text('BAYAR ${rupiah(widget.total)}', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 16, letterSpacing: 0.6)),
          ),
        ],
      ),
    );
  }
}

class _DeliveryChip extends StatelessWidget {
  final String label;
  final String subtitle;
  final bool selected;
  final VoidCallback onTap;
  final IconData icon;

  const _DeliveryChip({required this.label, required this.subtitle, required this.selected, required this.onTap, required this.icon});

  @override
  Widget build(BuildContext context) => Material(
        color: selected ? Colors.white : kSurface2,
        borderRadius: BorderRadius.circular(16),
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              children: [
                Icon(icon, size: 28, color: selected ? kBg : kInk),
                const SizedBox(height: 6),
                Text(label, style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13, color: selected ? kBg : kInk)),
                Text(subtitle, style: TextStyle(fontSize: 10, color: selected ? kBg : kMuted)),
              ],
            ),
          ),
        ),
      );
}

class _PaymentChip extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;

  const _PaymentChip({required this.label, required this.selected, required this.onTap});

  @override
  Widget build(BuildContext context) => Material(
        color: selected ? Colors.white : kSurface2,
        borderRadius: BorderRadius.circular(999),
        child: InkWell(
          borderRadius: BorderRadius.circular(999),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 9),
            child: Text(label, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: selected ? kBg : kInk)),
          ),
        ),
      );
}
