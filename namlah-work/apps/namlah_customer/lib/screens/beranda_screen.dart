import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../cart_actions.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/data_image.dart';
import '../widgets/namlah_mark.dart';
import 'barang_bekas_screen.dart';
import 'detail_produk_screen.dart';
import 'katalog_screen.dart';
import 'pilih_koloni_screen.dart';
import 'promo_screen.dart';

class BerandaScreen extends StatefulWidget {
  const BerandaScreen({super.key});

  @override
  State<BerandaScreen> createState() => _BerandaScreenState();
}

class _BerandaScreenState extends State<BerandaScreen> {
  static const _categories = ['Semua', 'Promo', 'Segar Lokal', 'Sembako', 'Olahan Warga'];
  static const _pageSize = 12;

  final _search = TextEditingController();
  List<CatalogProduct> _products = const [];
  List<CartItem> _cart = const [];
  String _category = 'Semua';
  String _query = '';
  int _page = 1;
  bool _promoClaimed = false;
  bool _loading = true;
  String? _error;

  List<CatalogProduct> get _displayed => _filtered.take(_page * _pageSize).toList();
  bool get _hasMore => _filtered.length > _displayed.length;

  @override
  void initState() {
    super.initState();
    _load();
    _loadCart();
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  Future<void> _load({bool force = false}) async {
    final api = context.read<ApiClient>();
    try {
      final products = await api.fetchCatalog(forceRefresh: force);
      if (!mounted) return;
      setState(() {
        _products = products;
        _loading = false;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  Future<void> _detectCity() async {
    final api = context.read<ApiClient>();
    await api.detectCity();
    await api.fetchCatalog(forceRefresh: true);
    if (!mounted) return;
    setState(() {});
  }

  Future<void> _loadCart() async {
    final api = context.read<ApiClient>();
    final cart = await api.loadCart();
    if (!mounted) return;
    setState(() => _cart = cart);
  }

  List<CatalogProduct> get _filtered {
    final q = _query.toLowerCase().trim();
    return _products.where((p) {
      final cat = _categoryOf(p);
      final matchCat = _category == 'Semua' || cat == _category;
      final haystack = '${p.name} ${p.storeName} ${p.category} ${p.categoryPath}'.toLowerCase();
      return matchCat && (q.isEmpty || haystack.contains(q));
    }).toList();
  }

  static String _categoryOf(CatalogProduct p) {
    final hay = '${p.name} ${p.category} ${p.categoryPath} ${p.storeName}'.toLowerCase();
    if (hay.contains('promo') || hay.contains('diskon') || hay.contains('hemat')) return 'Promo';
    if (hay.contains('sayur') || hay.contains('buah') || hay.contains('segar') || hay.contains('panen') || hay.contains('telur')) return 'Segar Lokal';
    if (hay.contains('beras') || hay.contains('minyak') || hay.contains('gula') || hay.contains('sembako') || hay.contains('tepung')) return 'Sembako';
    if (hay.contains('tempe') || hay.contains('tahu') || hay.contains('sambal') || hay.contains('olahan') || hay.contains('kopi')) return 'Olahan Warga';
    return 'Olahan Warga';
  }

  static String _tagOf(CatalogProduct p) {
    final hay = '${p.name} ${p.category} ${p.storeName}'.toLowerCase();
    if (hay.contains('sayur') || hay.contains('panen')) return 'Panen Hari Ini';
    if (hay.contains('promo') || hay.contains('hemat')) return 'Hemat 20%';
    if (hay.contains('beras') || hay.contains('minyak')) return '0% Tengkulak';
    if (hay.contains('tempe') || hay.contains('tahu')) return 'Produksi Pagi';
    return 'Kurasi Warga';
  }

  int _qtyOf(CatalogProduct p) => _cart.where((e) => e.odooId == p.odooId).fold<int>(0, (s, e) => s + e.qty);

  Future<void> _setQty(CatalogProduct p, int delta) async {
    final api = context.read<ApiClient>();
    final next = List<CartItem>.from(_cart);
    final idx = next.indexWhere((e) => e.odooId == p.odooId);
    if (idx < 0) {
      if (delta <= 0) return;
      next.add(CartItem(
        odooId: p.odooId,
        name: p.name,
        price: p.price,
        image: p.image,
        storeName: p.storeName,
        uom: p.uom,
        availableCities: p.availableCities,
        qty: delta,
      ));
    } else {
      final qty = next[idx].qty + delta;
      if (qty <= 0) {
        next.removeAt(idx);
      } else {
        next[idx].qty = qty;
      }
    }
    await api.saveCart(next);
    await _loadCart();
  }

  Future<void> _add(CatalogProduct p) async {
    final api = context.read<ApiClient>();
    try {
      await addCatalogProductToCart(api, p);
      await _loadCart();
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('"${p.name}" masuk keranjang'), duration: const Duration(milliseconds: 900)));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Gagal menambah ke keranjang — coba lagi')));
    }
  }

  @override
  Widget build(BuildContext context) {
    final products = _displayed;
    return RefreshIndicator(
      color: kGold,
      onRefresh: () => _load(force: true),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 110),
        children: [
          _ColonyCard(
            label: context.watch<ApiClient>().shoppingLabel,
            onTap: () => showKoloniPicker(context).then((_) => setState(() {})),
            onDetect: _detectCity,
          ),
          const SizedBox(height: 14),
          _SearchField(controller: _search, query: _query, onChanged: (v) => setState(() {
            _query = v;
            _page = 1;
          }), onClear: () {
            _search.clear();
            setState(() {
              _query = '';
              _page = 1;
            });
          }),
          const SizedBox(height: 14),
          _PromoCard(
            claimed: _promoClaimed,
            onClaim: () {
              setState(() => _promoClaimed = !_promoClaimed);
              ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(_promoClaimed ? 'Promo akhir minggu diklaim — voucher Rp 5.000 aktif' : 'Klaim promo dilepas'), duration: const Duration(milliseconds: 1400)));
            },
            onOpen: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const PromoScreen())).then((_) => _loadCart()),
          ),
          const SizedBox(height: 14),
          _BekasSpotlight(onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const BarangBekasScreen())).then((_) => _loadCart())),
          const SizedBox(height: 16),
          SizedBox(
            height: 34,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: _categories.length,
              separatorBuilder: (_, _) => const SizedBox(width: 8),
              itemBuilder: (context, i) {
                final cat = _categories[i];
                final active = cat == _category;
                return Material(
                  color: active ? Colors.white : kCard,
                  borderRadius: BorderRadius.circular(999),
                  child: InkWell(
                    onTap: () => setState(() {
                      _category = cat;
                      _page = 1;
                    }),
                    borderRadius: BorderRadius.circular(999),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(999),
                        border: active ? null : Border.all(color: kLine),
                      ),
                      child: Text(cat, style: TextStyle(fontSize: 11.5, fontWeight: active ? FontWeight.w800 : FontWeight.w600, color: active ? kBg : kMuted)),
                    ),
                  ),
                );
              },
            ),
          ),
          const SizedBox(height: 14),
          Row(
            children: [
              const Expanded(child: Text('Katalog LokalMart', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 17, letterSpacing: -0.3, color: kInk))),
              Text('${_loading ? '…' : products.length} produk', style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: kMuted)),
              const SizedBox(width: 2),
              Material(
                color: kCard,
                shape: const CircleBorder(),
                child: IconButton(
                  onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const KatalogScreen())).then((_) => _loadCart()),
                  tooltip: 'Lihat semua produk',
                  icon: const Icon(Icons.arrow_forward_rounded, size: 16, color: kGold),
                  constraints: const BoxConstraints(minWidth: 30, minHeight: 30),
                  padding: EdgeInsets.zero,
                ),
              ),
              const SizedBox(width: 2),
              Material(
                color: kCard,
                shape: const CircleBorder(),
                child: IconButton(
                  onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const KatalogScreen())).then((_) => _loadCart()),
                  tooltip: 'Lihat semua produk',
                  icon: const Icon(Icons.arrow_forward_rounded, size: 16, color: kGold),
                  constraints: const BoxConstraints(minWidth: 30, minHeight: 30),
                  padding: EdgeInsets.zero,
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          if (_loading)
            const Padding(padding: EdgeInsets.only(top: 40), child: Center(child: CircularProgressIndicator(color: kGold)))
          else if (_error != null)
            Padding(padding: const EdgeInsets.only(top: 12, bottom: 30), child: Center(child: Text(_error!, style: const TextStyle(color: kMuted))))
          else if (products.isEmpty)
            Container(
              padding: const EdgeInsets.symmetric(vertical: 36),
              alignment: Alignment.center,
              decoration: BoxDecoration(color: kCard, borderRadius: BorderRadius.circular(18), border: Border.all(color: kLine)),
              child: const Text('Produk tidak ditemukan di koloni ini.', style: TextStyle(fontSize: 12, color: kMuted)),
            )
          else
            Column(
              children: [
                GridView.builder(
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  padding: EdgeInsets.zero,
                  gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                    crossAxisCount: 2,
                    childAspectRatio: 0.68,
                    mainAxisSpacing: 12,
                    crossAxisSpacing: 12,
                  ),
                  itemCount: products.length,
                  itemBuilder: (context, index) {
                    final p = products[index];
                    return _ProductCard(
                      product: p,
                      qty: _qtyOf(p),
                      tag: _tagOf(p),
                      onAdd: () => _add(p),
                      onQty: (d) => _setQty(p, d),
                      onOpen: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => DetailProdukScreen(product: p))).then((_) => _loadCart()),
                    );
                  },
                ),
                if (_hasMore)
                  Padding(
                    padding: const EdgeInsets.only(top: 8, bottom: 6),
                    child: TextButton.icon(
                      onPressed: () => setState(() => _page++),
                      icon: const Icon(Icons.keyboard_double_arrow_down_rounded, size: 16, color: kGold),
                      label: const Text('Muat lebih', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kGold)),
                    ),
                  ),
              ],
            ),
        ],
      ),
    );
  }
}

class _ColonyCard extends StatelessWidget {
  final String label;
  final VoidCallback onTap;
  final VoidCallback onDetect;

  const _ColonyCard({required this.label, required this.onTap, required this.onDetect});

  @override
  Widget build(BuildContext context) {
    return Material(
      color: kCard,
      borderRadius: BorderRadius.circular(20),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(20),
        child: Container(
          padding: const EdgeInsets.all(13),
          decoration: BoxDecoration(borderRadius: BorderRadius.circular(20), border: Border.all(color: kLine)),
          child: Row(
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(color: const Color(0xFF11261B), borderRadius: BorderRadius.circular(13), border: Border.all(color: kEmerald.withValues(alpha: 0.35))),
                alignment: Alignment.center,
                child: const NamlahMark(size: 24, darkInk: true),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('BELANJA DI', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 1.1, color: kMuted)),
                    const SizedBox(height: 3),
                    Row(
                      children: [
                        Flexible(
                          child: Text(label, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontFamily: kFontDisplay, fontSize: 13.5, fontWeight: FontWeight.w800, color: kInk)),
                        ),
                        const SizedBox(width: 3),
                        const Icon(Icons.keyboard_arrow_down_rounded, size: 16, color: kMuted),
                      ],
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
                    decoration: BoxDecoration(color: kEmerald.withValues(alpha: 0.15), borderRadius: BorderRadius.circular(999)),
                    child: const Text('12 mnt', style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, color: kEmerald)),
                  ),
                  const SizedBox(height: 3),
                  const Text('14 kurir siaga', style: TextStyle(fontSize: 9.5, color: kMuted)),
                  const SizedBox(height: 3),
                  GestureDetector(
                    onTap: onDetect,
                    child: const Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.my_location_rounded, size: 12, color: kGold),
                        SizedBox(width: 3),
                        Text('Deteksi GPS', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w700, color: kGold)),
                      ],
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _SearchField extends StatelessWidget {
  final TextEditingController controller;
  final String query;
  final ValueChanged<String> onChanged;
  final VoidCallback onClear;

  const _SearchField({required this.controller, required this.query, required this.onChanged, required this.onClear});

  @override
  Widget build(BuildContext context) {
    return TextField(
      controller: controller,
      onChanged: onChanged,
      style: const TextStyle(color: kInk, fontSize: 13),
      decoration: InputDecoration(
        hintText: 'Cari produk di LokalMart...',
        hintStyle: const TextStyle(color: kMuted, fontSize: 13),
        filled: true,
        fillColor: kCard,
        prefixIcon: const Icon(Icons.search_rounded, size: 19, color: kMuted),
        suffixIcon: query.isEmpty
            ? null
            : IconButton(
                onPressed: onClear,
                icon: const Icon(Icons.close_rounded, size: 16, color: kMuted),
                tooltip: 'Hapus pencarian',
              ),
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(18), borderSide: const BorderSide(color: kLine)),
        enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(18), borderSide: const BorderSide(color: kLine)),
        focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(18), borderSide: BorderSide(color: kGold.withValues(alpha: 0.6))),
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 13),
      ),
    );
  }
}

class _PromoCard extends StatelessWidget {
  final bool claimed;
  final VoidCallback onClaim;
  final VoidCallback onOpen;

  const _PromoCard({required this.claimed, required this.onClaim, required this.onOpen});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onOpen,
      child: Stack(
        children: [
          Container(
            constraints: const BoxConstraints(minHeight: 148),
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(22),
              gradient: const LinearGradient(colors: [Color(0xFF1D2023), Color(0xFF16181A), Color(0xFF111315)], begin: Alignment.topLeft, end: Alignment.bottomRight),
              border: Border.all(color: kLine),
            ),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('PROMO AKHIR MINGGU', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, letterSpacing: 1.4, color: kMuted)),
                      const SizedBox(height: 6),
                      const Text('s/d 40% OFF', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 30, color: kInk, height: 1)),
                      const SizedBox(height: 14),
                      GestureDetector(
                        onTap: onClaim,
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                          decoration: BoxDecoration(color: claimed ? kEmerald.withValues(alpha: 0.18) : Colors.white, borderRadius: BorderRadius.circular(999)),
                          child: Text(
                            claimed ? '✓ Promo Terklaim' : 'Klaim Promo',
                            style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: claimed ? kEmerald : kBg),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                Opacity(
                  opacity: 0.8,
                  child: NamlahMark(size: 62),
                ),
              ],
            ),
          ),
          Positioned(
            right: -18,
            top: -18,
            child: Container(
              width: 110,
              height: 110,
              decoration: BoxDecoration(shape: BoxShape.circle, boxShadow: [BoxShadow(color: kEmerald.withValues(alpha: 0.12), blurRadius: 40, spreadRadius: 12)]),
            ),
          ),
        ],
      ),
    );
  }
}

class _BekasSpotlight extends StatelessWidget {
  final VoidCallback onTap;

  const _BekasSpotlight({required this.onTap});

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(20),
        child: Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(20),
            gradient: LinearGradient(colors: [kGold.withValues(alpha: 0.12), kCard], begin: Alignment.centerLeft, end: Alignment.centerRight),
            border: Border.all(color: kGold.withValues(alpha: 0.35)),
          ),
          child: Row(
            children: [
              Container(
                width: 44,
                height: 44,
                decoration: const BoxDecoration(color: kGold, borderRadius: BorderRadius.all(Radius.circular(14))),
                alignment: Alignment.center,
                child: const Icon(Icons.recycling_rounded, color: kBg, size: 23),
              ),
              const SizedBox(width: 14),
              const Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('BARANG BEKAS', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, letterSpacing: 1, color: kGold)),
                    SizedBox(height: 3),
                    Text('Jual atau cari barang layak pakai', style: TextStyle(fontFamily: kFontDisplay, fontSize: 13.5, fontWeight: FontWeight.w800, color: kInk)),
                  ],
                ),
              ),
              const Icon(Icons.arrow_forward_ios_rounded, color: kGold, size: 16),
            ],
          ),
        ),
      ),
    );
  }
}

class _ProductCard extends StatelessWidget {
  final CatalogProduct product;
  final int qty;
  final String tag;
  final VoidCallback onAdd;
  final ValueChanged<int> onQty;
  final VoidCallback onOpen;

  const _ProductCard({
    required this.product,
    required this.qty,
    required this.tag,
    required this.onAdd,
    required this.onQty,
    required this.onOpen,
  });

  @override
  Widget build(BuildContext context) {
    return Material(
      color: kCard,
      borderRadius: BorderRadius.circular(20),
      child: InkWell(
        onTap: onOpen,
        borderRadius: BorderRadius.circular(20),
        child: Container(
          padding: const EdgeInsets.all(10),
          decoration: BoxDecoration(borderRadius: BorderRadius.circular(20), border: Border.all(color: kLine)),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Stack(
                children: [
                  SizedBox(height: 96, child: ClipRRect(borderRadius: BorderRadius.circular(14), child: DataImage(image: product.image, expand: true, radius: 14))),
                  Positioned(
                    left: 7,
                    top: 7,
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                      decoration: BoxDecoration(color: Colors.black.withValues(alpha: 0.75), borderRadius: BorderRadius.circular(6), border: Border.all(color: kEmerald.withValues(alpha: 0.3))),
                      child: Text(tag, style: const TextStyle(fontSize: 8.5, fontWeight: FontWeight.w800, color: kEmerald)),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 9),
              Text(product.storeName.isEmpty ? 'Produsen koloni' : product.storeName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 9.5, color: kMuted)),
              const SizedBox(height: 3),
              Text(product.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w800, height: 1.25, color: kInk)),
              const Spacer(),
              const SizedBox(height: 8),
              Container(height: 1, color: Colors.white.withValues(alpha: 0.05)),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: Text(
                      product.formattedPrice.isNotEmpty ? product.formattedPrice : 'Rp ${product.price.round()}',
                      style: const TextStyle(fontFamily: kFontDisplay, fontSize: 13, fontWeight: FontWeight.w800, color: kGold),
                    ),
                  ),
                  if (qty == 0)
                    GestureDetector(
                      onTap: onAdd,
                      child: Container(
                        width: 28,
                        height: 28,
                        decoration: const BoxDecoration(color: Colors.white, borderRadius: BorderRadius.all(Radius.circular(8))),
                        alignment: Alignment.center,
                        child: const Icon(Icons.add_rounded, size: 18, color: kBg),
                      ),
                    )
                  else
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 3),
                      decoration: BoxDecoration(color: kSurface, borderRadius: BorderRadius.circular(8), border: Border.all(color: const Color(0x33FFFFFF))),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          _StepperButton(icon: Icons.remove_rounded, onTap: () => onQty(-1)),
                          SizedBox(width: 20, child: Text('$qty', textAlign: TextAlign.center, style: const TextStyle(fontFamily: kFontDisplay, fontSize: 11, fontWeight: FontWeight.w800, color: kGold))),
                          _StepperButton(icon: Icons.add_rounded, onTap: () => onQty(1)),
                        ],
                      ),
                    ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _StepperButton extends StatelessWidget {
  final IconData icon;
  final VoidCallback onTap;

  const _StepperButton({required this.icon, required this.onTap});

  @override
  Widget build(BuildContext context) => GestureDetector(
        onTap: onTap,
        child: Icon(icon, size: 14, color: kInk),
      );
}
