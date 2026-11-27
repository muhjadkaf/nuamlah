import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import 'package:namlah_shared/namlah_shared.dart' show CatalogProduct, CartItem, CashierOrder, CashierSummary, KasirContact, ReceiptLine, ReceiptSnapshot, rupiah;

import '../api_client.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import 'kasir_contacts_screen.dart';
import 'kasir_customer_history_screen.dart';
import 'kasir_struk_screen.dart';

/// Kasir — POS koloni untuk kasir/(agen). Cari produk koloni, keranjang,
/// harga jual bisa disesuaikan per baris (harga agen), pembeli bisa dipilih
/// dari daftar pembeli tersimpan atau ditambahkan baru (res.partner di Odoo),
/// bayar (tunai/transfer/COD), struk + kirim foto struk via WhatsApp,
/// riwayat & ringkasan hari ini.
///
/// Menu "Kontak" (banner pelanggan / ikon header) membuka pengelola kontak
/// untuk user internal: pembeli yang dibuat akun ini maupun kontak koloninya.
/// Kontak bisa dicari, ditambah, diedit, lalu "Pakai" sebagai pelanggan aktif.
///
/// Setiap pelanggan punya KERANJANG TERSENDIRI yang tersimpan di perangkat —
/// berpindah pelanggan tidak mencampur item. Riwayat bisa difilter per
/// pelanggan dan setiap transaksi dapat dibuka ulang struknya.
class KasirScreen extends StatefulWidget {
  const KasirScreen({super.key});

  @override
  State<KasirScreen> createState() => _KasirScreenState();
}

class _KasirScreenState extends State<KasirScreen> with SingleTickerProviderStateMixin {
  late final TabController _tab;
  final _search = TextEditingController();
  final _banner = BannerCollapseController();

  List<CatalogProduct> _products = const [];
  bool _loadingProducts = true;
  String? _productsError;

  /// Keranjang milik pelanggan yang sedang aktif. Ditukar utuh saat pindah
  /// pelanggan, dan dipersisten per id kontak (null = pelanggan Umum).
  Map<int, CartItem> _cart = {};
  final Map<int, TextEditingController> _priceControllers = {};
  bool _cartLoading = false;
  bool _submitting = false;

  List<CashierOrder> _orders = const [];
  CashierSummary _summary = const CashierSummary();
  bool _loadingHistory = true;
  String? _historyError;
  int? _openingOrderId;
  bool _historyForCustomer = false;

  /// Pelanggan aktif: nullable berarti transaksi atas nama "Umum".
  KasirContact? _selectedContact;

  int? get _customerId => _selectedContact?.id;

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 2, vsync: this);
    _loadProducts();
    _loadCartForCurrent();
    _loadHistory();
  }

  @override
  void dispose() {
    _banner.dispose();
    _tab.dispose();
    _search.dispose();
    for (final c in _priceControllers.values) {
      c.dispose();
    }
    _priceControllers.clear();
    super.dispose();
  }

  Future<void> _loadProducts({String query = ''}) async {
    setState(() {
      _loadingProducts = true;
      _productsError = null;
    });
    try {
      final products = await context.read<ApiClient>().fetchCatalog(query: query);
      if (!mounted) return;
      setState(() {
        _products = products;
        _loadingProducts = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _products = const [];
        _loadingProducts = false;
        _productsError = friendlyError(e);
      });
    }
  }

  Future<void> _loadHistory() async {
    setState(() {
      _loadingHistory = true;
      _historyError = null;
    });
    try {
      final result = await context.read<ApiClient>().fetchCashierOrdersWithSummary(
            buyerId: _historyForCustomer ? _customerId : null,
          );
      if (!mounted) return;
      setState(() {
        _orders = result.orders;
        _summary = result.summary;
        _loadingHistory = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _orders = const [];
        _loadingHistory = false;
        _historyError = friendlyError(e);
      });
    }
  }

  void _syncPriceControllers() {
    for (final c in _priceControllers.values) {
      c.dispose();
    }
    _priceControllers.clear();
    for (final item in _cart.values) {
      _priceControllers[item.odooId] = TextEditingController(
        text: '${item.effectiveSellPrice.round()}',
      );
    }
  }

  /// Muat keranjang milik pelanggan aktif (tanpa menimpa keranjang lain).
  Future<void> _loadCartForCurrent() async {
    setState(() => _cartLoading = true);
    try {
      final items = await context.read<ApiClient>().loadCartFor(_customerId);
      if (!mounted) return;
      setState(() {
        _cart = {for (final item in items) item.odooId: item};
        _syncPriceControllers();
        _cartLoading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _cartLoading = false);
    }
  }

  /// Simpan keranjang aktif. Salinan dibuat supaya perubahan qty berikutnya
  /// tidak ikut tertulis ke key lama.
  void _persistCart() {
    final items = _cart.values.map((e) => CartItem.fromJson(e.toJson())).toList();
    context.read<ApiClient>().saveCartFor(items, _customerId);
  }

  /// Buka pengelola kontak kasir (pembeli sendiri + kontak koloni).
  /// [addNew] langsung membuka dialog tambah kontak.
  Future<void> _openContacts({bool addNew = false}) async {
    final picked = await Navigator.of(context).push<KasirContact>(
      MaterialPageRoute<KasirContact>(
        builder: (_) => KasirContactsScreen(startWithEditor: addNew),
      ),
    );
    if (picked == null || !mounted) return;
    await _switchCustomer(picked);
  }

  /// Pindah pelanggan = simpan keranjang lama, muat keranjang pelanggan ini,
  /// lalu sesuaikan filter riwayat.
  Future<void> _switchCustomer(KasirContact? contact) async {
    final api = context.read<ApiClient>();
    await api.saveCartFor(
      _cart.values.map((e) => CartItem.fromJson(e.toJson())).toList(),
      _customerId,
    );
    if (!mounted) return;
    setState(() {
      _selectedContact = contact;
      _historyForCustomer = contact != null;
    });
    await _loadCartForCurrent();
    await _loadHistory();
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          'Pelanggan diatur: ${contact?.name ?? 'Umum'} — keranjangnya siap diisi.',
        ),
      ),
    );
  }

  void _openCustomerHistory() {
    final contact = _selectedContact;
    if (contact == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Pilih pelanggan dulu untuk melihat riwayatnya.')),
      );
      return;
    }
    Navigator.of(context).push<void>(
      MaterialPageRoute<void>(
        builder: (_) => KasirCustomerHistoryScreen(contact: contact),
      ),
    );
  }

  /// Buka ulang struk dari Riwayat (parity dengan `/namlah/kasir/struk/<id>`).
  Future<void> _openReceipt(CashierOrder order) async {
    if (_openingOrderId != null) return;
    setState(() => _openingOrderId = order.id);
    try {
      final detail = await context.read<ApiClient>().fetchCashierOrderDetail(order.id);
      if (!mounted) return;
      if (detail == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Detail transaksi tidak ditemukan.')),
        );
        return;
      }
      await Navigator.of(context).push<void>(
        MaterialPageRoute<void>(builder: (_) => KasirStrukScreen(receipt: detail.toReceipt())),
      );
    } finally {
      if (mounted) setState(() => _openingOrderId = null);
    }
  }

  void _addToCart(CatalogProduct p) {
    if (_cartLoading) return;
    setState(() {
      final existing = _cart[p.odooId];
      if (existing != null) {
        existing.qty += 1;
      } else {
        _cart[p.odooId] = CartItem(
          odooId: p.odooId,
          name: p.name,
          price: p.price,
          image: p.image,
          storeName: p.storeName,
          uom: p.uom,
        );
      }
    });
    _persistCart();
  }

  void _changeQty(CartItem item, int delta) {
    setState(() {
      item.qty += delta;
      if (item.qty <= 0) {
        _cart.remove(item.odooId);
        _priceControllers.remove(item.odooId)?.dispose();
      }
    });
    _persistCart();
  }

  void _clearCart() {
    _cart.clear();
    for (final c in _priceControllers.values) {
      c.dispose();
    }
    _priceControllers.clear();
    _persistCart();
  }

  TextEditingController _priceControllerFor(CartItem item) => _priceControllers.putIfAbsent(
        item.odooId,
        () => TextEditingController(text: '${item.effectiveSellPrice.round()}'),
      );

  void _setLinePrice(CartItem item, String raw) {
    final digits = raw.replaceAll(RegExp(r'[^0-9]'), '');
    item.sellPrice = digits.isEmpty ? null : double.tryParse(digits);
    _persistCart();
  }

  /// Ringkasan selisih harga jual vs harga katalog (harga modal).
  Widget _priceDelta(CartItem line) {
    final sell = line.sellPrice ?? line.price;
    final diff = sell - line.price;
    if (diff == 0) {
      return const Text('harga katalog', style: TextStyle(fontSize: 10, color: kMuted));
    }
    if (diff > 0) {
      final pct = line.price > 0 ? (diff / line.price * 100) : 0;
      return Text('margin agen +${rupiah(diff)} (+${pct.toStringAsFixed(0)}%)',
          style: const TextStyle(fontSize: 10, color: kGreen, fontWeight: FontWeight.w800));
    }
    return Text('di bawah katalog −${rupiah(-diff)}',
        style: const TextStyle(fontSize: 10, color: Color(0xFFB45309), fontWeight: FontWeight.w800));
  }

  Widget _priceEditor(CartItem line, VoidCallback refreshSheet) {
    return Padding(
      padding: const EdgeInsets.only(left: 44, bottom: 6),
      child: Row(
        children: [
          Container(
            width: 132,
            decoration: BoxDecoration(
              color: kCream,
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: const Color(0xFFD5DDD2)),
            ),
            padding: const EdgeInsets.symmetric(horizontal: 8),
            child: Row(
              children: [
                const Text('Rp', style: TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
                const SizedBox(width: 4),
                Expanded(
                  child: TextField(
                    controller: _priceControllerFor(line),
                    keyboardType: TextInputType.number,
                    inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                    style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800, color: kInk),
                    decoration: const InputDecoration(
                      isDense: true,
                      border: InputBorder.none,
                      enabledBorder: InputBorder.none,
                      focusedBorder: InputBorder.none,
                      filled: false,
                      contentPadding: EdgeInsets.symmetric(vertical: 7),
                    ),
                    onChanged: (v) {
                      _setLinePrice(line, v);
                      setState(() {});
                      refreshSheet();
                    },
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 8),
          Expanded(child: _priceDelta(line)),
        ],
      ),
    );
  }

  void _openCart() {
    if (_cart.isEmpty) return;
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (sheetContext) => StatefulBuilder(
        builder: (sheetContext, setSheetState) {
          final lines = _cart.values.toList();
          return SafeArea(
          child: Padding(
            padding: EdgeInsets.only(bottom: MediaQuery.of(sheetContext).viewInsets.bottom),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(20, 0, 20, 8),
                  child: Row(
                    children: [
                      const Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text('Keranjang', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 16, color: kInk)),
                            Text('Harga per baris bisa disesuaikan (harga agen)', style: TextStyle(fontSize: 10, color: kMuted)),
                          ],
                        ),
                      ),
                      TextButton.icon(
                        onPressed: () {
                          setState(_clearCart);
                          Navigator.of(sheetContext).pop();
                        },
                        icon: const Icon(Icons.delete_sweep_rounded, size: 18),
                        label: const Text('Kosongkan'),
                      ),
                    ],
                  ),
                ),
                for (final line in lines) ...[
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 2),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            CircleAvatar(backgroundColor: kCream, child: Text('${line.qty}', style: const TextStyle(fontWeight: FontWeight.w900, color: kDeep, fontSize: 13))),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(line.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12.5, color: kInk)),
                                  Text('harga katalog ${rupiah(line.price)}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, color: kMuted)),
                                ],
                              ),
                            ),
                            IconButton(
                              visualDensity: VisualDensity.compact,
                              tooltip: 'Kurangi',
                              onPressed: () {
                                setState(() => _changeQty(line, -1));
                                setSheetState(() {});
                                if (_cart.isEmpty) Navigator.of(sheetContext).pop();
                              },
                              icon: Icon(line.qty == 1 ? Icons.delete_outline_rounded : Icons.remove_rounded),
                            ),
                            Text('${line.qty}', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 14)),
                            IconButton(
                              visualDensity: VisualDensity.compact,
                              tooltip: 'Tambah',
                              onPressed: () {
                                setState(() => _changeQty(line, 1));
                                setSheetState(() {});
                              },
                              icon: const Icon(Icons.add_rounded),
                            ),
                          ],
                        ),
                        Padding(
                          padding: const EdgeInsets.only(top: 2),
                          child: _priceEditor(line, () => setSheetState(() {})),
                        ),
                      ],
                    ),
                  ),
                ],
                Padding(
                  padding: const EdgeInsets.fromLTRB(20, 4, 20, 14),
                  child: Row(
                    children: [
                      const Expanded(child: Text('TOTAL', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13, color: kInk))),
                      Text(rupiah(_total), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: kDeep)),
                    ],
                  ),
                ),
              ],
            ),
          ),
        );
        },
      ),
    );
  }

  double get _total => _cart.values.fold(0, (sum, item) => sum + item.effectiveSellPrice * item.qty);
  int get _itemCount => _cart.values.fold(0, (sum, item) => sum + item.qty);

  Future<void> _checkout() async {
    if (_cart.isEmpty || _cartLoading) return;
    final selected = _selectedContact;
    final customer = TextEditingController(text: selected?.name ?? 'Umum');
    final phone = TextEditingController(text: selected?.phone ?? '');
    final address = TextEditingController(text: selected?.address ?? '');
    final note = TextEditingController();
    var method = 'Tunai';
    final lines = _cart.values.toList();
    final total = _total;
    final api = context.read<ApiClient>();
    final identity = api.identity;
    final isContact = selected != null;

    final choice = await showDialog<String>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) {
          return AlertDialog(
            title: const Text('Bayar'),
            content: SizedBox(
              width: double.maxFinite,
              child: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      children: [
                        const Expanded(child: Text('Item', style: TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700))),
                        Text('${_itemCount}x', style: const TextStyle(fontWeight: FontWeight.w800)),
                      ],
                    ),
                    const Divider(),
                    for (final line in lines)
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 2),
                        child: Row(
                          children: [
                            Expanded(child: Text('${line.qty} × ${line.name}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5))),
                            Text(rupiah(line.effectiveSellPrice * line.qty), style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700)),
                          ],
                        ),
                      ),
                    const Divider(),
                    Row(
                      children: [
                        const Expanded(child: Text('TOTAL', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13))),
                        Text(rupiah(total), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: kDeep)),
                      ],
                    ),
                    const SizedBox(height: 12),
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(12)),
                      child: Row(
                        children: [
                          CircleAvatar(
                            backgroundColor: isContact ? kGreen : kCream,
                            foregroundColor: isContact ? Colors.white : kInk,
                            child: Icon(isContact ? Icons.person_rounded : Icons.person_outline_rounded, size: 18),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(isContact ? 'Pelanggan terpilih' : 'Pelanggan umum',
                                    style: const TextStyle(fontSize: 10, color: kMuted, fontWeight: FontWeight.w700)),
                                Text(selected?.name ?? 'Umum',
                                    style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w900, color: kInk)),
                                if (isContact && selected.phone.isNotEmpty)
                                  Text(selected.phone, style: const TextStyle(fontSize: 10, color: kMuted)),
                              ],
                            ),
                          ),
                          TextButton(
                            onPressed: () => Navigator.of(dialogContext).pop('change'),
                            child: const Text('Ganti'),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: customer,
                      readOnly: isContact,
                      decoration: const InputDecoration(labelText: 'Nama pembeli'),
                      textInputAction: TextInputAction.next,
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: phone,
                      readOnly: isContact,
                      decoration: const InputDecoration(labelText: 'No. WhatsApp', hintText: '0812xxxxxxx'),
                      keyboardType: TextInputType.phone,
                      textInputAction: TextInputAction.next,
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: address,
                      readOnly: isContact,
                      decoration: const InputDecoration(labelText: 'Alamat (opsional)'),
                      textInputAction: TextInputAction.next,
                    ),
                    if (!isContact)
                      const Padding(
                        padding: EdgeInsets.only(top: 6),
                        child: Text('Untuk menyimpan pelanggan baru, tutup dialog ini lalu ketuk "Tambah pelanggan".',
                            style: TextStyle(fontSize: 10, color: kMuted)),
                      ),
                    const SizedBox(height: 10),
                    SegmentedButton<String>(
                      segments: const [
                        ButtonSegment(value: 'Tunai', label: Text('Tunai'), icon: Icon(Icons.payments_rounded, size: 16)),
                        ButtonSegment(value: 'Transfer', label: Text('Transfer'), icon: Icon(Icons.account_balance_rounded, size: 16)),
                        ButtonSegment(value: 'COD', label: Text('COD'), icon: Icon(Icons.local_shipping_rounded, size: 16)),
                      ],
                      selected: {method},
                      onSelectionChanged: (s) => setDialogState(() => method = s.first),
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: note,
                      decoration: const InputDecoration(labelText: 'Catatan (opsional)'),
                      maxLines: 2,
                    ),
                  ],
                ),
              ),
            ),
            actions: [
              TextButton(onPressed: () => Navigator.of(dialogContext).pop('cancel'), child: const Text('Batal')),
              FilledButton(onPressed: () => Navigator.of(dialogContext).pop('pay'), child: const Text('Terbitkan')),
            ],
          );
        },
      ),
    );

    if (choice == 'change') {
      customer.dispose();
      phone.dispose();
      address.dispose();
      note.dispose();
      await _openContacts();
      if (mounted) await _checkout();
      return;
    }
    if (choice != 'pay' || !mounted) {
      customer.dispose();
      phone.dispose();
      address.dispose();
      note.dispose();
      return;
    }

    setState(() => _submitting = true);
    final buyerName = selected?.name ?? (customer.text.trim().isEmpty ? 'Umum' : customer.text.trim());
    final buyerPhone = phone.text.trim();
    final buyerAddress = address.text.trim();
    final noteText = note.text.trim();
    final receiptLines = [
      for (final line in lines)
        ReceiptLine(name: line.name, basePrice: line.price, sellPrice: line.effectiveSellPrice, qty: line.qty),
    ];
    final result = await api.createCashierOrder(
          deliveryCustomerName: buyerName,
          deliveryPhone: buyerPhone.isEmpty ? null : buyerPhone,
          deliveryAddress: buyerAddress.isEmpty ? null : buyerAddress,
          amount: total,
          paymentMethod: method,
          note: noteText.isEmpty ? null : noteText,
          lines: lines,
          buyerId: selected?.id,
        );
    if (!mounted) return;
    setState(() {
      _submitting = false;
      if (result.ok) _clearCart();
    });
    if (result.ok) {
      final receipt = ReceiptSnapshot(
        agentName: identity?.name ?? 'Agen',
        semutId: identity?.semutId ?? '',
        koloniCode: identity?.koloniCode ?? '',
        date: DateTime.now(),
        saleOrderId: result.saleOrderId,
        lines: receiptLines,
        paymentMethod: method,
        note: noteText,
        buyerName: buyerName,
        buyerPhone: buyerPhone,
        buyerAddress: buyerAddress,
      );
      await _loadHistory();
      if (mounted) {
        setState(() => _tab.index = 1);
        await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => KasirStrukScreen(receipt: receipt)));
      }
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(result.error ?? 'Transaksi gagal.')),
      );
    }
    customer.dispose();
    phone.dispose();
    address.dispose();
    note.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      body: NotificationListener<ScrollNotification>(
        onNotification: _banner.handleScroll,
        child: ColoredBox(
          color: kCream,
          child: Column(
            children: [
              AppHeroBanner(
                controller: _banner,
                pageTitle: 'Kasir',
                onBack: () => Navigator.of(context).maybePop(),
                trailing: [
                  HeroIconButton(
                    icon: Icons.contacts_rounded,
                    onTap: _openContacts,
                    tooltip: 'Kontak & pelanggan',
                  ),
                  HeroIconButton(
                    icon: Icons.person_add_alt_1_rounded,
                    onTap: () => _openContacts(addNew: true),
                    tooltip: 'Tambah pelanggan baru',
                  ),
                  HeroIconButton(
                    icon: Icons.refresh_rounded,
                    onTap: () async {
                      if (_tab.index == 0) {
                        await _loadProducts(query: _search.text.trim());
                      } else {
                        await _loadHistory();
                      }
                    },
                    tooltip: 'Muat ulang',
                  ),
                ],
                controls: Padding(
                  padding: const EdgeInsets.fromLTRB(0, 0, 0, 10),
                  child: TabBar(
                    controller: _tab,
                    labelColor: kInk,
                    unselectedLabelColor: kMuted,
                    indicatorColor: kDeep,
                    tabs: const [Tab(text: 'Kasir'), Tab(text: 'Riwayat')],
                  ),
                ),
              ),
              Expanded(
                child: TabBarView(
                  controller: _tab,
                  children: [_buildPos(), _buildHistory()],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildCustomerBanner() {
    final contact = _selectedContact;
    return Container(
      margin: const EdgeInsets.fromLTRB(12, 10, 12, 0),
      padding: const EdgeInsets.fromLTRB(10, 8, 4, 8),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0xFFE4E8DE)),
      ),
      child: Row(
        children: [
          CircleAvatar(
            backgroundColor: contact == null ? kCream : kGreen,
            foregroundColor: contact == null ? kInk : Colors.white,
            child: Icon(
              contact == null ? Icons.person_outline_rounded : Icons.person_rounded,
              size: 19,
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('PELANGGAN AKTIF',
                    style: TextStyle(fontSize: 9.5, color: kMuted, fontWeight: FontWeight.w800, letterSpacing: 0.5)),
                Text(contact?.name ?? 'Umum',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w900, color: kInk)),
                Text(
                  _cartLoading
                      ? 'Memuat keranjang…'
                      : contact == null
                          ? 'Keranjang umum · ketuk produk untuk menambah'
                          : (contact.phone.isNotEmpty
                              ? contact.phone
                              : 'Keranjang tersimpan untuk pelanggan ini'),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 10, color: kMuted),
                ),
              ],
            ),
          ),
          if (contact != null)
            IconButton(
              tooltip: 'Kembali ke Umum',
              visualDensity: VisualDensity.compact,
              onPressed: () => _switchCustomer(null),
              icon: const Icon(Icons.person_off_outlined, size: 19, color: kMuted),
            ),
          IconButton(
            tooltip: 'Pilih / ganti pelanggan',
            visualDensity: VisualDensity.compact,
            onPressed: _openContacts,
            icon: const Icon(Icons.swap_horiz_rounded, size: 20, color: kDeep),
          ),
          IconButton(
            tooltip: 'Lihat riwayat pelanggan',
            visualDensity: VisualDensity.compact,
            onPressed: _openCustomerHistory,
            icon: const Icon(Icons.history_rounded, size: 20, color: kGreen),
          ),
        ],
      ),
    );
  }

  Widget _buildPos() {
    return Column(
      children: [
        _buildCustomerBanner(),
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 8, 12, 0),
          child: TextField(
            controller: _search,
            onChanged: (v) => _loadProducts(query: v.trim()),
            decoration: InputDecoration(
              prefixIcon: const Icon(Icons.search_rounded),
              hintText: 'Cari produk koloni…',
              suffixIcon: _search.text.isNotEmpty
                  ? IconButton(icon: const Icon(Icons.close_rounded), onPressed: () { _search.clear(); _loadProducts(); })
                  : null,
            ),
          ),
        ),
        const SizedBox(height: 8),
        Expanded(
          child: _loadingProducts
              ? const Center(child: CircularProgressIndicator(color: kGreen))
              : _productsError != null
                  ? Center(child: Padding(padding: const EdgeInsets.all(24), child: Text(_productsError!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted))))
                  : _products.isEmpty
                      ? const EmptyState(icon: '🔍', title: 'Produk tidak ditemukan', description: 'Coba kata kunci lain atau periksa katalog koloni.')
                      : ListView.separated(
                          padding: const EdgeInsets.fromLTRB(12, 0, 12, 16),
                          itemCount: _products.length,
                          separatorBuilder: (_, __) => const SizedBox(height: 6),
                          itemBuilder: (context, i) {
                            final p = _products[i];
                            final inCart = _cart[p.odooId];
                            return Material(
                              color: Colors.white,
                              borderRadius: BorderRadius.circular(14),
                              child: InkWell(
                                onTap: () => _addToCart(p),
                                borderRadius: BorderRadius.circular(14),
                                child: Padding(
                                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                                  child: Row(
                                    children: [
                                      Expanded(
                                        child: Column(
                                          crossAxisAlignment: CrossAxisAlignment.start,
                                          children: [
                                            Text(p.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13, color: kInk, height: 1.25)),
                                            if (p.storeName.isNotEmpty) Text(p.storeName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5, color: kMuted)),
                                            Text(p.formattedPrice.isNotEmpty ? p.formattedPrice : rupiah(p.price), style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, color: kDeep)),
                                          ],
                                        ),
                                      ),
                                      if (inCart != null)
                                        Container(
                                          width: 30,
                                          height: 30,
                                          alignment: Alignment.center,
                                          decoration: const BoxDecoration(color: kGreen, shape: BoxShape.circle),
                                          child: Text('${inCart.qty}', style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 13)),
                                        )
                                      else
                                        Container(
                                          width: 34,
                                          height: 34,
                                          alignment: Alignment.center,
                                          decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(10), border: Border.all(color: kInk, width: 1.4)),
                                          child: const Icon(Icons.add_rounded, size: 20, color: kInk),
                                        ),
                                    ],
                                  ),
                                ),
                              ),
                            );
                          },
                        ),
        ),
        _buildPayBar(),
      ],
    );
  }

  Widget _buildPayBar() {
    if (_cart.isEmpty) {
      return Container(
        decoration: const BoxDecoration(color: Colors.white, border: Border(top: BorderSide(color: Color(0xFFE4E8DE)))),
        padding: const EdgeInsets.fromLTRB(16, 10, 16, 12),
        child: const Text('Keranjang kosong — ketuk produk untuk menambah.', textAlign: TextAlign.center, style: TextStyle(color: kMuted, fontSize: 11.5, fontWeight: FontWeight.w600)),
      );
    }
    return Container(
      decoration: const BoxDecoration(color: Colors.white, border: Border(top: BorderSide(color: Color(0xFFE4E8DE)))),
      padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
      child: SafeArea(
        top: false,
        child: Row(
          children: [
            IconButton(
              tooltip: 'Kosongkan',
              onPressed: () => setState(_clearCart),
              icon: const Icon(Icons.delete_outline_rounded, color: kMuted),
            ),
            Expanded(
              child: InkWell(
              onTap: _openCart,
              borderRadius: BorderRadius.circular(12),
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                margin: const EdgeInsets.only(left: 4),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(Icons.shopping_cart_rounded, size: 17, color: kInk),
                    const SizedBox(width: 8),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text('$_itemCount item · ketuk untuk kelola', style: const TextStyle(fontSize: 10.5, color: kMuted, fontWeight: FontWeight.w700)),
                        Text(rupiah(_total), style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w900, color: kDeep)),
                      ],
                    ),
                    const SizedBox(width: 4),
                    const Icon(Icons.keyboard_arrow_up_rounded, size: 18, color: kMuted),
                  ],
                ),
              ),
            ),
            ),
            FilledButton.icon(
              onPressed: _submitting ? null : _checkout,
              style: FilledButton.styleFrom(backgroundColor: kGreen, padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 13)),
              icon: _submitting
                  ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : const Icon(Icons.payments_rounded, size: 18),
              label: const Text('Bayar', style: TextStyle(fontWeight: FontWeight.w800)),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildHistory() {
    if (_loadingHistory) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_historyError != null) {
      return Center(child: Padding(padding: const EdgeInsets.all(24), child: Text(_historyError!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted))));
    }
    return RefreshIndicator(
      onRefresh: _loadHistory,
      color: kGreen,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(12, 12, 12, 30),
        children: [
          Row(
            children: [
              Expanded(child: _SummaryCard(label: 'Hari ini', value: '${_summary.todayCount} trx', sub: rupiah(_summary.todayTotal))),
              const SizedBox(width: 10),
              Expanded(child: _SummaryCard(label: 'Tercatat', value: '${_summary.countListed} trx', sub: rupiah(_summary.totalListed))),
            ],
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            children: [
              FilterChip(
                avatar: const Icon(Icons.groups_outlined, size: 16),
                label: const Text('Semua pelanggan'),
                selected: !_historyForCustomer,
                onSelected: (_) {
                  if (!_historyForCustomer) return;
                  setState(() => _historyForCustomer = false);
                  _loadHistory();
                },
              ),
              if (_selectedContact != null)
                FilterChip(
                  avatar: const Icon(Icons.person_rounded, size: 16),
                  label: Text(_selectedContact!.name),
                  selected: _historyForCustomer,
                  onSelected: (_) {
                    if (_historyForCustomer) return;
                    setState(() => _historyForCustomer = true);
                    _loadHistory();
                  },
                ),
            ],
          ),
          const SizedBox(height: 14),
          if (_orders.isEmpty)
            const Padding(
              padding: EdgeInsets.only(top: 30),
              child: EmptyState(icon: '🧾', title: 'Belum ada transaksi', description: 'Transaksi kasir hari ini akan tampil di sini.'),
            )
          else
            for (final order in _orders.take(30)) ...[
              Card(
                child: InkWell(
                  onTap: _openingOrderId == null ? () => _openReceipt(order) : null,
                  borderRadius: BorderRadius.circular(12),
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Row(
                      children: [
                        Container(
                          width: 42,
                          height: 42,
                          alignment: Alignment.center,
                          decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(12), border: Border.all(color: kInk, width: 1.2)),
                          child: const Icon(Icons.receipt_long_rounded, size: 22, color: kInk),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(order.customerName.isNotEmpty ? order.customerName : 'Umum', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13, color: kInk)),
                              Text('${order.name} · ${order.dateOrder.length >= 10 ? order.dateOrder.substring(0, 10) : order.dateOrder}', style: const TextStyle(fontSize: 10, color: kMuted)),
                              const Text('Ketuk untuk lihat / kirim ulang struk', style: TextStyle(fontSize: 9.5, color: kGreen, fontWeight: FontWeight.w700)),
                            ],
                          ),
                        ),
                        if (_openingOrderId == order.id)
                          const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen))
                        else
                          Text(rupiah(order.amountTotal), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 13, color: kDeep)),
                      ],
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 8),
            ],
        ],
      ),
    );
  }
}

class _SummaryCard extends StatelessWidget {
  const _SummaryCard({required this.label, required this.value, required this.sub});
  final String label;
  final String value;
  final String sub;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(14), border: Border.all(color: kInk, width: 1.4)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: kMuted, letterSpacing: 0.6)),
          const SizedBox(height: 2),
          Text(value, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: kDeep)),
          Text(sub, style: const TextStyle(fontSize: 10.5, color: kMuted, fontWeight: FontWeight.w700)),
        ],
      ),
    );
  }
}
