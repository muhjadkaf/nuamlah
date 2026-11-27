import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/namlah_mark.dart';
import 'barang_bekas_screen.dart';
import 'beranda_screen.dart';
import 'akun_screen.dart';
import 'katalog_screen.dart';
import 'keranjang_screen.dart';
import 'peta_screen.dart';
import 'pesanan_screen.dart';

class CustomerShell extends StatefulWidget {
  const CustomerShell({super.key});

  @override
  State<CustomerShell> createState() => _CustomerShellState();
}

class _CustomerShellState extends State<CustomerShell> {
  int _index = 0;
  bool _syncing = false;
  late Future<List<CartItem>> _cartFuture;

  static const _titles = ['LokalMart', 'Peta', 'Bekas', 'Jastip', 'Pesanan', 'Akun'];
  static const _icons = [
    Icons.home_rounded,
    Icons.map_rounded,
    Icons.recycling_rounded,
    Icons.local_shipping_rounded,
    Icons.receipt_long_rounded,
    Icons.person_rounded,
  ];

  @override
  void initState() {
    super.initState();
    _cartFuture = context.read<ApiClient>().loadCart();
  }

  void _refreshCart() {
    if (!mounted) return;
    setState(() => _cartFuture = context.read<ApiClient>().loadCart());
  }

  Future<void> _openCart() async {
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => const KeranjangScreen()));
    _refreshCart();
  }

  Future<void> _syncNow(ApiClient api) async {
    if (_syncing) return;
    setState(() => _syncing = true);
    final sent = await api.syncOfflineOrders();
    if (!mounted) return;
    setState(() => _syncing = false);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Text(sent > 0 ? '$sent pesanan terkirim ke server.' : 'Belum bisa mengirim — periksa jaringan Anda.'),
    ));
  }

  @override
  Widget build(BuildContext context) {
    final api = context.read<ApiClient>();
    return Scaffold(
      appBar: AppBar(
        toolbarHeight: 66,
        titleSpacing: 12,
        title: Row(
          children: [
            const NamlahMark(size: 34),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: const [
                  Text('LokalMart', style: TextStyle(fontFamily: kFontDisplay, fontSize: 17, fontWeight: FontWeight.w800, letterSpacing: -0.4, color: kInk, height: 1.1)),
                  SizedBox(height: 4),
                  Row(
                    children: [
                      _LiveDot(),
                      SizedBox(width: 5),
                      Flexible(
                        child: Text(
                          'NAMLAH NETWORK • 0% POTONGAN',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(fontSize: 8.5, fontWeight: FontWeight.w800, letterSpacing: 0.5, color: kGold),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 14),
            child: FutureBuilder<List<CartItem>>(
              future: _cartFuture,
              builder: (context, snapshot) {
                final count = (snapshot.data ?? const <CartItem>[]).fold<int>(0, (s, i) => s + i.qty);
                return Material(
                  color: kCard,
                  borderRadius: BorderRadius.circular(999),
                  child: InkWell(
                    onTap: _openCart,
                    borderRadius: BorderRadius.circular(999),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                      decoration: BoxDecoration(borderRadius: BorderRadius.circular(999), border: Border.all(color: const Color(0x1AFFFFFF))),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const Icon(Icons.shopping_bag_outlined, size: 16, color: kInk),
                          const SizedBox(width: 7),
                          Text('$count', style: const TextStyle(fontFamily: kFontDisplay, fontSize: 12, fontWeight: FontWeight.w800, color: kGold)),
                        ],
                      ),
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
      body: Stack(
        children: [
          Column(
            children: [
              AnimatedBuilder(
                animation: api,
                builder: (context, _) {
                  final st = api.storeStatus;
                  if (st.isOpen) return const SizedBox.shrink();
                  return Material(
                    color: const Color(0xFF991B1B),
                    child: Padding(
                      padding: const EdgeInsets.fromLTRB(14, 7, 14, 7),
                      child: Row(
                        children: [
                          const Icon(Icons.storefront_outlined, size: 17, color: Colors.white),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              'Toko sedang tutup — ${st.reason}. Pesanan tetap bisa dibuat & terkirim otomatis saat toko buka.',
                              style: const TextStyle(color: Colors.white, fontSize: 10.5, fontWeight: FontWeight.w800, height: 1.3),
                            ),
                          ),
                        ],
                      ),
                    ),
                  );
                },
              ),
              AnimatedBuilder(
                animation: api.offline,
                builder: (context, _) {
                  final pending = api.offline.pendingCount;
                  if (pending == 0) return const SizedBox.shrink();
                  return Material(
                    color: const Color(0xFFF59E0B),
                    child: InkWell(
                      onTap: _syncing ? null : () => _syncNow(api),
                      child: Padding(
                        padding: const EdgeInsets.fromLTRB(14, 6, 14, 6),
                        child: Row(
                          children: [
                            if (_syncing)
                              const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.black))
                            else
                              const Icon(Icons.cloud_upload_outlined, size: 17, color: Colors.black),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                _syncing ? 'Mengirim pesanan menunggu…' : '$pending pesanan menunggu terkirim — ketuk untuk kirim sekarang',
                                style: const TextStyle(color: Colors.black, fontSize: 10.5, fontWeight: FontWeight.w800, height: 1.2),
                              ),
                            ),
                            if (!_syncing) const Icon(Icons.arrow_forward_rounded, size: 16, color: Colors.black),
                          ],
                        ),
                      ),
                    ),
                  );
                },
              ),
              Expanded(
                child: IndexedStack(
                  index: _index,
                  children: const [
                    BerandaScreen(),
                    PetaScreen(),
                    BarangBekasScreen(),
                    KatalogScreen(jastip: true),
                    PesananScreen(),
                    AkunScreen(),
                  ],
                ),
              ),
            ],
          ),
          Positioned(
            left: 16,
            right: 16,
            bottom: 10,
            child: FutureBuilder<List<CartItem>>(
              future: _cartFuture,
              builder: (context, snapshot) {
                final cart = snapshot.data ?? const <CartItem>[];
                final qty = cart.fold<int>(0, (s, i) => s + i.qty);
                final total = cart.fold<double>(0, (s, i) => s + i.effectiveSellPrice * i.qty);
                if (qty == 0) return const SizedBox.shrink();
                return Material(
                  elevation: 12,
                  borderRadius: BorderRadius.circular(20),
                  child: InkWell(
                    onTap: _openCart,
                    borderRadius: BorderRadius.circular(20),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
                      decoration: const BoxDecoration(color: Colors.white, borderRadius: BorderRadius.all(Radius.circular(20))),
                      child: Row(
                        children: [
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                            decoration: const BoxDecoration(color: kBg, borderRadius: BorderRadius.all(Radius.circular(8))),
                            child: Text('$qty', style: const TextStyle(fontFamily: kFontDisplay, fontSize: 12, fontWeight: FontWeight.w800, color: kGold)),
                          ),
                          const SizedBox(width: 12),
                          const Expanded(child: Text('Lihat Keranjang', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w800, color: kBg))),
                          Text(
                            'Rp ${_rupiah(total)}',
                            style: const TextStyle(fontFamily: kFontDisplay, fontSize: 13, fontWeight: FontWeight.w800, color: kBg),
                          ),
                          const SizedBox(width: 6),
                          const Icon(Icons.arrow_forward_rounded, size: 16, color: kBg),
                        ],
                      ),
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
      bottomNavigationBar: _buildNav(),
    );
  }

  String _rupiah(double v) {
    final s = v.round().toString();
    final buf = StringBuffer();
    for (var i = 0; i < s.length; i++) {
      if (i > 0 && (s.length - i) % 3 == 0) buf.write('.');
      buf.write(s[i]);
    }
    return buf.toString();
  }

  Widget _buildNav() {
    final bottom = MediaQuery.viewPaddingOf(context).bottom;
    return Container(
      decoration: const BoxDecoration(
        color: Color(0xF5131316),
        border: Border(top: BorderSide(color: kLine)),
      ),
      padding: EdgeInsets.only(bottom: bottom),
      child: SizedBox(
        height: 66,
        child: Row(
          children: [
            for (var i = 0; i < _titles.length; i++)
              Expanded(
                child: _NavItem(
                  icon: _icons[i],
                  label: _titles[i],
                  selected: i == _index,
                  showDot: i == 4,
                  onTap: () {
                    setState(() => _index = i);
                    if (i == 0) _refreshCart();
                  },
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _LiveDot extends StatelessWidget {
  const _LiveDot();

  @override
  Widget build(BuildContext context) => Container(
        width: 6,
        height: 6,
        decoration: const BoxDecoration(color: kEmerald, shape: BoxShape.circle),
      );
}

class _NavItem extends StatelessWidget {
  final IconData icon;
  final String label;
  final bool selected;
  final bool showDot;
  final VoidCallback onTap;

  const _NavItem({
    required this.icon,
    required this.label,
    required this.selected,
    required this.showDot,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 5),
            decoration: BoxDecoration(color: selected ? Colors.white.withValues(alpha: 0.15) : Colors.transparent, borderRadius: BorderRadius.circular(999)),
            child: Icon(icon, size: 18, color: selected ? kInk : kMuted),
          ),
          const SizedBox(height: 3),
          Stack(
            clipBehavior: Clip.none,
            children: [
              Text(
                label,
                style: TextStyle(fontSize: 9.5, fontWeight: selected ? FontWeight.w800 : FontWeight.w600, color: selected ? kInk : kMuted),
              ),
              if (showDot)
                Positioned(
                  right: -6,
                  top: -1,
                  child: Container(width: 5, height: 5, decoration: const BoxDecoration(color: kEmerald, shape: BoxShape.circle)),
                ),
            ],
          ),
        ],
      ),
    );
  }
}
