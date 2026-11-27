import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'receipt_screen.dart';

class CartScreen extends StatefulWidget {
  const CartScreen({super.key});

  @override
  State<CartScreen> createState() => _CartScreenState();
}

class _CartScreenState extends State<CartScreen> {
  List<CartItem> _items = const [];
  bool _busy = false;
  DateTime? _lastLowPriceWarn;
  String? _error;
  final _customer = TextEditingController(text: 'Umum');
  final _phone = TextEditingController();
  final _address = TextEditingController();
  final _note = TextEditingController();
  String _payment = 'Tunai';

  /// Pembeli tersimpan yang dipilih (null = isi manual / Umum).
  Buyer? _selectedBuyer;
  bool _savingBuyer = false;

  final Map<int, TextEditingController> _sellControllers = {};
  Timer? _priceDebounce;

  static const _payments = ['Tunai', 'QRIS', 'Transfer', 'Kartu'];

  double get _total => _items.fold(0, (sum, item) => sum + item.lineTotal);
  double get _margin => _items.fold(0, (sum, item) => sum + item.margin * item.qty);
  int get _count => _items.fold(0, (sum, item) => sum + item.qty);

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _priceDebounce?.cancel();
    _customer.dispose();
    _phone.dispose();
    _address.dispose();
    _note.dispose();
    for (final controller in _sellControllers.values) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    final items = await api.loadCart();
    if (!mounted) return;
    _syncControllers(items);
    setState(() => _items = items);
  }

  void _syncControllers(List<CartItem> items) {
    final alive = items.map((e) => e.odooId).toSet();
    for (final key in _sellControllers.keys.where((k) => !alive.contains(k)).toList()) {
      _sellControllers.remove(key)?.dispose();
    }
    for (final item in items) {
      final text = _formatPriceInput(item.effectiveSellPrice);
      final existing = _sellControllers[item.odooId];
      if (existing == null) {
        _sellControllers[item.odooId] = TextEditingController(text: text);
      } else if (existing.text != text && !existing.selection.isValid) {
        existing.text = text;
      }
    }
  }

  String _formatPriceInput(num value) => value.toStringAsFixed(0);

  Future<void> _save(List<CartItem> items) async {
    final api = context.read<ApiClient>();
    final next = items.where((e) => e.qty > 0).toList();
    try {
      await api.saveCart(next);
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Gagal menyimpan keranjang — muat ulang data.')));
      await _load();
      return;
    }
    if (!mounted) return;
    setState(() => _items = next);
  }

  Future<void> _setQty(CartItem item, int qty) async {
    final next = List<CartItem>.from(_items);
    final index = next.indexWhere((e) => e.odooId == item.odooId);
    if (index < 0) return;
    if (qty <= 0) {
      next.removeAt(index);
    } else {
      next[index].qty = qty;
    }
    _syncControllers(next);
    await _save(next);
  }

  void _applySellPrice(CartItem item, String raw) {
    final digits = raw.replaceAll(RegExp(r'[^0-9]'), '');
    if (digits.isEmpty) {
      // Dikosongkan = kembali ke harga katalog.
      setState(() => item.sellPrice = null);
      _priceDebounce?.cancel();
      _priceDebounce = Timer(const Duration(milliseconds: 350), () {
        _save(List<CartItem>.from(_items));
      });
      return;
    }
    final parsed = double.tryParse(digits);
    if (parsed == null) return;
    if (parsed <= 0) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Harga jual minimal Rp 1 — dikosongkan kembali ke harga katalog.')));
      setState(() => item.sellPrice = null);
      return;
    }
    if (parsed < item.price && (_lastLowPriceWarn == null || DateTime.now().difference(_lastLowPriceWarn!).inSeconds > 3)) {
      _lastLowPriceWarn = DateTime.now();
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Harga jual di bawah harga katalog (${_formatPriceInput(item.price)}) — margin negatif.'), duration: const Duration(seconds: 2)));
    }
    setState(() {
      item.sellPrice = parsed;
    });
    _priceDebounce?.cancel();
    _priceDebounce = Timer(const Duration(milliseconds: 350), () {
      _save(List<CartItem>.from(_items));
    });
  }

  Future<void> _clear() async {
    final count = _items.length;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Kosongkan keranjang?', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: Text(count == 1 ? '1 item di keranjang akan dihapus.' : '$count item di keranjang akan dihapus.', style: const TextStyle(color: kMuted)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Batal', style: TextStyle(color: kMuted))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: const Text('Hapus semua')),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    try {
      await context.read<ApiClient>().clearCart();
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Gagal mengosongkan keranjang — coba lagi.')));
      return;
    }
    if (!mounted) return;
    _syncControllers(const []);
    setState(() => _items = const []);
  }

  Future<void> _openBuyerPicker() async {
    final api = context.read<ApiClient>();
    final picked = await showModalBottomSheet<Buyer>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => _BuyerPickerSheet(api: api),
    );
    if (!mounted || picked == null) return;
    setState(() {
      _selectedBuyer = picked;
      _customer.text = picked.name;
      _phone.text = picked.phone;
      _address.text = picked.address;
    });
  }

  void _clearBuyerSelection() {
    setState(() {
      _selectedBuyer = null;
      _customer.clear();
      _phone.clear();
      _address.clear();
    });
  }

  Future<void> _saveCurrentAsBuyer() async {
    final name = _customer.text.trim();
    if (name.isEmpty || name.toLowerCase() == 'umum') {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Isi nama pembeli dulu (dan bukan "Umum").')));
      return;
    }
    final api = context.read<ApiClient>();
    setState(() => _savingBuyer = true);
    try {
      final buyer = await api.createBuyer(name: name, phone: _phone.text.trim(), address: _address.text.trim());
      if (!mounted) return;
      setState(() {
        _selectedBuyer = buyer;
        _savingBuyer = false;
      });
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Pembeli "${buyer.name}" tersimpan di akun agen Anda.')));
    } catch (e) {
      if (!mounted) return;
      setState(() => _savingBuyer = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString().replaceFirst('Exception: ', ''))));
    }
  }

  Future<void> _checkout() async {
    if (_busy || _items.isEmpty) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final identity = api.identity;
    final snapshotItems = List<CartItem>.from(_items);
    final result = await api.createCashierOrder(
      deliveryCustomerName: _selectedBuyer?.name ?? _customer.text.trim(),
      deliveryPhone: _selectedBuyer?.phone ?? _phone.text,
      deliveryAddress: _selectedBuyer?.address ?? _address.text,
      note: _note.text,
      amount: _total,
      paymentMethod: _payment,
      lines: snapshotItems,
      buyerId: _selectedBuyer?.id,
    );
    if (!mounted) return;
    if (result.error != null) {
      setState(() {
        _busy = false;
        _error = result.error;
      });
      return;
    }
    // QRIS dinamis: buat invoice SEBELUM menampilkan struk agar QR ikut dalam
    // gambar struk. Gagal (mis. APIKEY belum di-set) tidak menggagalkan transaksi.
    QrisSnapshot? qris;
    String? qrisError;
    if (_payment == 'QRIS') {
      final ref = result.saleOrderId != null ? 'SO-${result.saleOrderId}' : 'TRX-${DateTime.now().millisecondsSinceEpoch}';
      final qrisResult = await api.createQrisInvoice(amount: _total.round(), reference: ref);
      qris = qrisResult.data;
      qrisError = qrisResult.error;
    }
    if (!mounted) return;
    final receipt = ReceiptSnapshot(
      agentName: identity?.name ?? identity?.login ?? 'Agen LokalMart',
      semutId: identity?.semutId ?? '',
      koloniCode: identity?.koloniCode ?? '',
      date: DateTime.now(),
      saleOrderId: result.saleOrderId,
      lines: snapshotItems
          .map((item) => ReceiptLine(name: item.name, basePrice: item.price, sellPrice: item.effectiveSellPrice, qty: item.qty))
          .toList(),
      paymentMethod: _payment,
      note: _note.text.trim(),
      buyerName: (_selectedBuyer?.name ?? _customer.text).trim(),
      buyerPhone: (_selectedBuyer?.phone ?? _phone.text).trim(),
      buyerAddress: (_selectedBuyer?.address ?? _address.text).trim(),
      qris: qris,
      qrisError: qrisError,
    );
    // Bersihkan keranjang hanya setelah struk siap. Kegagalan clearCart TIDAK
    // menggagalkan transaksi — selalu arahkan ke struk.
    try {
      await api.clearCart();
    } catch (e) {
      debugPrint('CartScreen: clearCart gagal: $e');
    }
    if (!mounted) return;
    _syncControllers(const []);
    setState(() => _busy = false);
    Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => ReceiptScreen(snapshot: receipt)));
  }

  @override
  Widget build(BuildContext context) {
    if (_items.isEmpty) {
      return Scaffold(
        appBar: AppBar(title: const Text('Keranjang', style: TextStyle(fontFamily: kFontDisplay, color: kInk))),
        body: const Center(child: Column(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.shopping_cart_outlined, size: 52, color: kFaint), SizedBox(height: 12), Text('Keranjang kosong.', style: TextStyle(color: kMuted))])),
      );
    }
    return Scaffold(
      appBar: AppBar(
        title: const Text('Keranjang', style: TextStyle(fontFamily: kFontDisplay, color: kInk)),
        actions: [TextButton(onPressed: _clear, child: const Text('Bersihkan', style: TextStyle(color: kMuted, fontWeight: FontWeight.w700)))],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 24),
        children: [
          // Items
          for (final item in _items) ...[
            Card(
              child: Padding(
                padding: const EdgeInsets.all(10),
                child: Column(
                  children: [
                    Row(
                      children: [
                        DataImage(image: item.image, size: 62, radius: 12),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(item.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12.5, color: kInk)),
                              const SizedBox(height: 2),
                              Text(item.storeName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, color: kMuted)),
                              const SizedBox(height: 4),
                              Text('Katalog ${rupiah(item.price)}', style: const TextStyle(fontSize: 10.5, color: kFaint, decoration: TextDecoration.lineThrough, decorationColor: kFaint)),
                            ],
                          ),
                        ),
                        Column(
                          children: [
                            _QtyButton(icon: Icons.remove_rounded, onTap: () => _setQty(item, item.qty - 1)),
                            Padding(
                              padding: const EdgeInsets.symmetric(vertical: 2),
                              child: Text('${item.qty}', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 15, color: kInk)),
                            ),
                            _QtyButton(icon: Icons.add_rounded, onTap: () => _setQty(item, item.qty + 1)),
                          ],
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    // Harga jual agen per produk
                    Row(
                      children: [
                        const Expanded(
                          child: Text('HARGA JUAL AGEN', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 1.1, color: kMuted)),
                        ),
                        SizedBox(
                          width: 150,
                          child: TextField(
                            controller: _sellControllers[item.odooId],
                            keyboardType: TextInputType.number,
                            textAlign: TextAlign.right,
                            onChanged: (value) => _applySellPrice(item, value),
                            decoration: InputDecoration(
                              prefixText: 'Rp ',
                              isDense: true,
                              contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                              suffixIcon: item.sellPrice != null
                                  ? IconButton(
                                      tooltip: 'Ikuti harga katalog (${rupiah(item.price)})',
                                      icon: const Icon(Icons.restart_alt_rounded, size: 17, color: kMuted),
                                      onPressed: () {
                                        _sellControllers[item.odooId]?.clear();
                                        _applySellPrice(item, '');
                                      },
                                    )
                                  : null,
                            ),
                            style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 13, color: kInk),
                          ),
                        ),
                      ],
                    ),
                    if (item.hasMarkup)
                      Padding(
                        padding: const EdgeInsets.only(top: 4),
                        child: Align(
                          alignment: Alignment.centerRight,
                          child: Text(
                            '+${rupiah(item.margin)} per item · subtotal ${rupiah(item.lineTotal)}',
                            style: const TextStyle(fontSize: 10, color: Color(0xFF7FE0A8), fontWeight: FontWeight.w700),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 8),
          ],
          // Totals
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                children: [
                  Row(children: [const Expanded(child: Text('Subtotal (harga agen)', style: TextStyle(color: kMuted))), Text(rupiah(_total), style: const TextStyle(fontWeight: FontWeight.w700, color: kInk))]),
                  if (_margin > 0) ...[
                    const SizedBox(height: 6),
                    Row(children: [const Expanded(child: Text('Keuntungan agen', style: TextStyle(color: kMuted))), Text('+${rupiah(_margin)}', style: const TextStyle(fontWeight: FontWeight.w700, color: Color(0xFF7FE0A8)))]),
                  ],
                  const SizedBox(height: 6),
                  Row(children: [const Expanded(child: Text('Total item', style: TextStyle(color: kMuted))), Text('$_count', style: const TextStyle(fontWeight: FontWeight.w700, color: kInk))]),
                  const Divider(height: 18),
                  Row(children: [
                    const Expanded(child: Text('TOTAL', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 14, color: kInk))),
                    Text(rupiah(_total), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 20, color: kInk)),
                  ]),
                ],
              ),
            ),
          ),
          const SizedBox(height: 10),
          // Pembeli
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    children: [
                      const Expanded(child: Text('PEMBELI', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.1, color: kMuted))),
                      TextButton.icon(
                        onPressed: _openBuyerPicker,
                        icon: const Icon(Icons.people_alt_outlined, size: 16),
                        label: Text(_selectedBuyer == null ? 'Pilih pembeli tersimpan' : 'Ganti'),
                        style: TextButton.styleFrom(foregroundColor: kInk, padding: const EdgeInsets.symmetric(horizontal: 8)),
                      ),
                    ],
                  ),
                  if (_selectedBuyer != null) ...[
                    const SizedBox(height: 4),
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(14), border: Border.all(color: kLine)),
                      child: Row(
                        children: [
                          CircleAvatar(
                            backgroundColor: kSurface3,
                            child: Text(_initials(_selectedBuyer!.name), style: const TextStyle(color: kInk, fontWeight: FontWeight.w800)),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(_selectedBuyer!.name, style: const TextStyle(color: kInk, fontWeight: FontWeight.w800)),
                                if (_selectedBuyer!.phone.isNotEmpty) Text(_selectedBuyer!.phone, style: const TextStyle(color: kMuted, fontSize: 11.5)),
                                if (_selectedBuyer!.address.isNotEmpty) Text(_selectedBuyer!.address, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(color: kMuted, fontSize: 11.5)),
                              ],
                            ),
                          ),
                          IconButton(
                            onPressed: _clearBuyerSelection,
                            icon: const Icon(Icons.close_rounded, color: kMuted),
                            tooltip: 'Lepas pembeli',
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 4),
                    const Text('Kontak ini tersimpan di akun agen Anda dan terisi otomatis saat repeat order.', style: TextStyle(fontSize: 10, color: kFaint)),
                  ] else ...[
                    const SizedBox(height: 8),
                    TextField(controller: _customer, decoration: const InputDecoration(labelText: 'Nama penerima', hintText: 'Umum (walk-in)', prefixIcon: Icon(Icons.person_outline_rounded, color: kMuted))),
                    const SizedBox(height: 8),
                    TextField(controller: _phone, keyboardType: TextInputType.phone, decoration: const InputDecoration(labelText: 'No. HP / WA (untuk kirim struk)', prefixIcon: Icon(Icons.phone_outlined, color: kMuted))),
                    const SizedBox(height: 8),
                    TextField(controller: _address, decoration: const InputDecoration(labelText: 'Antar ke alamat (opsional)', hintText: 'Kosongkan bila ambil di toko', prefixIcon: Icon(Icons.place_outlined, color: kMuted))),
                    const SizedBox(height: 8),
                    Align(
                      alignment: Alignment.centerLeft,
                      child: OutlinedButton.icon(
                        onPressed: _savingBuyer ? null : _saveCurrentAsBuyer,
                        icon: _savingBuyer
                            ? const SizedBox(height: 14, width: 14, child: CircularProgressIndicator(strokeWidth: 2))
                            : const Icon(Icons.bookmark_add_outlined, size: 17),
                        label: const Text('Simpan sebagai pembeli saya', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12)),
                        style: OutlinedButton.styleFrom(foregroundColor: kInk, side: const BorderSide(color: kLine)),
                      ),
                    ),
                  ],
                  const SizedBox(height: 10),
                  const Text('METODE BAYAR', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.1, color: kMuted)),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    children: [
                      for (final method in _payments) _PaymentChip(label: method, selected: _payment == method, onTap: () => setState(() => _payment = method)),
                    ],
                  ),
                  const SizedBox(height: 8),
                  TextField(controller: _note, decoration: const InputDecoration(labelText: 'Catatan (opsional)', prefixIcon: Icon(Icons.notes_rounded, color: kMuted))),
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
          const SizedBox(height: 12),
          FilledButton(
            onPressed: _busy ? null : _checkout,
            style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg, padding: const EdgeInsets.symmetric(vertical: 16)),
            child: _busy
                ? const SizedBox(height: 22, width: 22, child: CircularProgressIndicator(strokeWidth: 2.4, color: Colors.black))
                : Text('BAYAR ${rupiah(_total)}', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 16, letterSpacing: 0.6)),
          ),
        ],
      ),
    );
  }

  static String _initials(String name) {
    final parts = name.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
    if (parts.isEmpty) return '?';
    if (parts.length == 1) return parts.first.substring(0, 1).toUpperCase();
    return (parts.first.substring(0, 1) + parts[1].substring(0, 1)).toUpperCase();
  }
}

/// Bottom sheet pemilih pembeli tersimpan milik agen ini.
class _BuyerPickerSheet extends StatefulWidget {
  final ApiClient api;

  const _BuyerPickerSheet({required this.api});

  @override
  State<_BuyerPickerSheet> createState() => _BuyerPickerSheetState();
}

class _BuyerPickerSheetState extends State<_BuyerPickerSheet> {
  final _search = TextEditingController();
  List<Buyer> _buyers = const [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _search.addListener(() => setState(() {}));
    _load();
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final buyers = await widget.api.fetchBuyers();
      if (!mounted) return;
      setState(() {
        _buyers = buyers;
        _loading = false;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.toString().replaceFirst('Exception: ', '');
        _loading = false;
      });
    }
  }

  List<Buyer> get _visible {
    final q = _search.text.trim().toLowerCase();
    if (q.isEmpty) return _buyers;
    return _buyers.where((b) => '${b.name} ${b.phone} ${b.address}'.toLowerCase().contains(q)).toList();
  }

  @override
  Widget build(BuildContext context) {
    final visible = _visible;
    return SafeArea(
      child: Padding(
        padding: EdgeInsets.only(left: 16, right: 16, top: 14, bottom: MediaQuery.of(context).viewInsets.bottom + 16),
        child: SizedBox(
          height: MediaQuery.of(context).size.height * 0.7,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  const Expanded(child: Text('Pilih Pembeli', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 17, color: kInk))),
                  IconButton(onPressed: () => Navigator.pop(context), icon: const Icon(Icons.close_rounded, color: kMuted)),
                ],
              ),
              TextField(
                controller: _search,
                autofocus: true,
                decoration: const InputDecoration(hintText: 'Cari nama / HP / alamat…', prefixIcon: Icon(Icons.search_rounded, color: kMuted), isDense: true),
              ),
              const SizedBox(height: 10),
              Expanded(child: _buildList(visible)),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildList(List<Buyer> visible) {
    if (_loading) return const Center(child: CircularProgressIndicator(color: Colors.white));
    if (_error != null) {
      return Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const SizedBox(height: 24),
          Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted)),
          const SizedBox(height: 12),
          FilledButton(onPressed: _load, style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: const Text('Muat ulang')),
        ],
      );
    }
    if (visible.isEmpty) {
      return Center(
        child: Text(
          _search.text.trim().isEmpty ? 'Belum ada pembeli tersimpan.\nIsi data pembeli lalu tekan "Simpan sebagai pembeli saya".' : 'Tidak ada pembeli cocok.',
          textAlign: TextAlign.center,
          style: const TextStyle(color: kMuted),
        ),
      );
    }
    return ListView.separated(
      itemCount: visible.length,
      separatorBuilder: (_, _) => const SizedBox(height: 6),
      itemBuilder: (context, index) {
        final buyer = visible[index];
        return ListTile(
          tileColor: kSurface2,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          leading: CircleAvatar(
            backgroundColor: kSurface3,
            child: Text(buyer.name.trim().isEmpty ? '?' : buyer.name.trim().substring(0, 1).toUpperCase(), style: const TextStyle(color: kInk, fontWeight: FontWeight.w800)),
          ),
          title: Text(buyer.name, style: const TextStyle(color: kInk, fontWeight: FontWeight.w800)),
          subtitle: Text(
            [if (buyer.phone.isNotEmpty) buyer.phone, if (buyer.address.isNotEmpty) buyer.address].join(' · '),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(color: kMuted, fontSize: 11.5),
          ),
          onTap: () => Navigator.pop(context, buyer),
        );
      },
    );
  }
}

class _QtyButton extends StatelessWidget {
  final IconData icon;
  final VoidCallback onTap;

  const _QtyButton({required this.icon, required this.onTap});

  @override
  Widget build(BuildContext context) => SizedBox(
        width: 26,
        height: 26,
        child: Material(
          color: kSurface2,
          borderRadius: BorderRadius.circular(8),
          child: InkWell(borderRadius: BorderRadius.circular(8), onTap: onTap, child: Icon(icon, size: 16, color: kInk)),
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
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
            child: Text(label, style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: selected ? kBg : kInk)),
          ),
        ),
      );
}
