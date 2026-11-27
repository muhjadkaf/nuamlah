import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:namlah_shared/namlah_shared.dart';

import '../api_client.dart';
import '../cart.dart';
import '../home_shell_scope.dart';
import '../theme.dart';
import '../widgets/product_image.dart';
import 'lokalmart_theme.dart';
import '../screens/barang_bekas_screen.dart';
import '../screens/map_screen.dart';
import '../screens/cart_screen.dart';
import 'jastip_compare_screen.dart';

/// Beranda LokalMart — penjelasan singkat aplikasi + keunggulan, program,
/// promo dinamis (Odoo CMS `lokalmart.promo`), dan rekomendasi produk.
///
/// Offline-first: jika snapshot lokal tersedia, isi katalog ambil dari
/// SnapshotStore; bila kosong, fallback ke API online.
class CustomerHomeScreen extends StatefulWidget {
  const CustomerHomeScreen({super.key});

  @override
  State<CustomerHomeScreen> createState() => _CustomerHomeScreenState();
}

class _CustomerHomeScreenState extends State<CustomerHomeScreen> {
  List<LokalMartPromo> _promos = const [];
  List<CatalogProduct> _jastip = const [];
  List<CatalogProduct> _bekas = const [];
  List<CatalogProduct> _catalog = const [];
  bool _loadingJastip = true;
  bool _loadingBekas = true;

  @override
  void initState() {
    super.initState();
    _loadPromos();
    _loadJastip();
    _loadBekas();
    _loadCatalog();
  }

  Future<void> _loadPromos() async {
    final api = context.read<ApiClient>();
    final promos = await api.fetchPromos();
    if (!mounted) return;
    setState(() => _promos = promos);
  }

  Future<void> _loadJastip() async {
    setState(() => _loadingJastip = true);
    final api = context.read<ApiClient>();
    final store = SnapshotStore();
    final local = await store.read(kind: 'jastip', limit: 10);
    if (local.isNotEmpty) {
      if (!mounted) return;
      setState(() {
        _jastip = local;
        _loadingJastip = false;
      });
      return;
    }
    try {
      final page = await api.fetchCatalogPage(scope: 'jastip', limit: 10);
      if (!mounted) return;
      setState(() {
        _jastip = page.products;
        _loadingJastip = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _loadingJastip = false);
    }
  }

  Future<void> _loadBekas() async {
    setState(() => _loadingBekas = true);
    final api = context.read<ApiClient>();
    final store = SnapshotStore();
    final local = await store.read(kind: 'usedgoods', limit: 10);
    if (local.isNotEmpty) {
      if (!mounted) return;
      setState(() {
        _bekas = local;
        _loadingBekas = false;
      });
      return;
    }
    try {
      final page = await api.fetchCatalogPage(kind: 'usedgoods', limit: 10);
      if (!mounted) return;
      setState(() {
        _bekas = page.products;
        _loadingBekas = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _loadingBekas = false);
    }
  }

  /// Katalog ringkas untuk beranda gaya APK customer: snapshot lokal dulu,
  /// lalu segar dari server bila tersedia (offline-first).
  Future<void> _loadCatalog() async {
    final api = context.read<ApiClient>();
    final store = SnapshotStore();
    final local = await store.read(limit: 6);
    if (local.isNotEmpty && mounted) setState(() => _catalog = local);
    try {
      final page = await api.fetchCatalogPage(limit: 6, forceRefresh: true);
      if (!mounted || page.products.isEmpty) return;
      setState(() => _catalog = page.products);
    } catch (_) {
      // Biarkan snapshot lokal yang tampil saat offline.
    }
  }

  Future<void> _add(CatalogProduct p) async {
    if (p.odooId <= 0) return;
    await context.read<CartStore>().add(odooId: p.odooId, name: p.name, price: p.price, image: p.image);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('"${p.name}" masuk keranjang'), duration: const Duration(milliseconds: 900)));
  }

  void _openCta(String url) {
    final scope = HomeShellScope.of(context);
    final u = url.trim().toLowerCase();
    void push(Widget page) => Navigator.of(context).push(MaterialPageRoute(builder: (_) => page));
    switch (u) {
      case 'jastip':
        push(const JastipCompareScreen());
        break;
      case 'barang_bekas':
        push(const BarangBekasScreen());
        break;
      case 'peta':
        push(const MapScreen());
        break;
      case 'katalog':
        scope.onSelectTab(1);
        break;
      default:
        if (u.startsWith('http')) {
          // biarkan — gunakan url_launcher pada skenario nyata (belum ada di scope)
        } else {
          scope.onSelectTab(0);
        }
    }
  }

  Widget _cartButton(CartStore cart) => Material(
        color: cRoundBg,
        shape: const CircleBorder(),
        child: InkWell(
          customBorder: const CircleBorder(),
          onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CartScreen())),
          child: SizedBox(
            width: 34,
            height: 34,
            child: Stack(
              alignment: Alignment.center,
              children: [
                Icon(Icons.shopping_cart_rounded, size: 18, color: cRoundFg),
                if (cart.count > 0)
                  Positioned(
                    right: 1,
                    top: 1,
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 1),
                      decoration: const BoxDecoration(color: kGold, borderRadius: BorderRadius.all(Radius.circular(999))),
                      child: Text('${cart.count}', style: const TextStyle(fontSize: 8, fontWeight: FontWeight.w900, color: kDeep)),
                    ),
                  ),
              ],
            ),
          ),
        ),
      );

  @override
  Widget build(BuildContext context) {
    final cart = context.watch<CartStore>();
    final scope = HomeShellScope.of(context);
    final koloni = context.watch<ApiClient>().identity?.koloniCode;
    return ColoredBox(
      color: cBg,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(14, 10, 14, 30),
        children: [
          if (kDark) ...[
            // Header gaya Namlah Customer APK: lokasi + keranjang + search pill.
            Row(
              children: [
                Material(
                  color: cSurface2,
                  shape: const CircleBorder(),
                  child: IconButton(
                    onPressed: () => scope.onSelectTab(3),
                    tooltip: 'Akun',
                    icon: const Icon(Icons.person_rounded, size: 18, color: kInk),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('BELANJA DI', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
                      Text(
                        koloni?.isNotEmpty == true ? 'Koloni $koloni' : 'LokalMart',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 13, color: kInk),
                      ),
                    ],
                  ),
                ),
                _cartButton(cart),
              ],
            ),
            const SizedBox(height: 12),
            Material(
              color: cSurface2,
              borderRadius: BorderRadius.circular(999),
              child: InkWell(
                borderRadius: BorderRadius.circular(999),
                onTap: () => scope.onSelectTab(1),
                child: const Padding(
                  padding: EdgeInsets.symmetric(horizontal: 16, vertical: 13),
                  child: Row(
                    children: [
                      Icon(Icons.search_rounded, size: 20, color: kMuted),
                      SizedBox(width: 12),
                      Text('Cari produk di LokalMart…', style: TextStyle(color: kMuted)),
                      Spacer(),
                      Icon(Icons.arrow_forward_rounded, size: 18, color: kMuted),
                    ],
                  ),
                ),
              ),
            ),
          ] else ...[
            const SizedBox(height: 2),
            Row(
              children: [
                Image.asset('assets/brand/lokalmart_stack.png', width: 40, height: 40, fit: BoxFit.contain),
                const SizedBox(width: 10),
                const Expanded(
                  child: Text('LokalMart — Belanja Produk Koloni', maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(fontWeight: FontWeight.w900, fontSize: 13.5, color: kDeep)),
                ),
                _cartButton(cart),
              ],
            ),
            const SizedBox(height: 10),
            const Text('Halo, Semut! 👋', style: TextStyle(fontSize: 21, fontWeight: FontWeight.w900, color: kDeep)),
            const Text('Produk koloni, Jastip & barang bekas — semua di satu tempat, langsung dari UMKM setempat.', style: TextStyle(fontSize: 11.5, color: kMuted, height: 1.35)),
          ],
          const SizedBox(height: 14),
          _HeroCarousel(promos: _promos, onCta: _openCta),
          if (kDark) ...[
            const SizedBox(height: 14),
            _QuickActions(onCta: _openCta),
            const SizedBox(height: 18),
            Row(
              children: [
                const Expanded(child: Text('Katalog LokalMart', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 17, color: kInk))),
                TextButton(onPressed: () => scope.onSelectTab(1), child: const Text('Lihat semua', style: TextStyle(color: kMuted, fontWeight: FontWeight.w700))),
              ],
            ),
            const SizedBox(height: 6),
            _HomeGrid(products: _catalog, onAdd: _add, onOpenCatalog: () => scope.onSelectTab(1)),
          ],
          const SizedBox(height: 16),
          const Text('KEUNGGULAN', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, letterSpacing: 1.5, color: kMuted)),
          const SizedBox(height: 6),
          const _AdvantagesRow(),
          const SizedBox(height: 16),
          const Text('PENAWARAN', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, letterSpacing: 1.5, color: kMuted)),
          const SizedBox(height: 6),
          _ProgramGrid(onCta: _openCta),
          const SizedBox(height: 16),
          const Text('JASTIP TERLARIS', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, letterSpacing: 1.5, color: kMuted)),
          const SizedBox(height: 6),
          _ProductRail(loading: _loadingJastip, products: _jastip, emptyLabel: 'Jastip belum tersedia.'),
          const SizedBox(height: 16),
          const Text('BIKIN KOSONG KOSONG? TIDAK — BARANG BEKAS!', style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
          const SizedBox(height: 6),
          _ProductRail(loading: _loadingBekas, products: _bekas, emptyLabel: 'Belum ada barang bekas.'),
          const SizedBox(height: 22),
          const Divider(height: 1),
          const SizedBox(height: 10),
          const Text('LokalMart — PT Lokal Karya Bakti\nJember, Indonesia • mart.lokal.or.id', textAlign: TextAlign.center, style: TextStyle(fontSize: 10, color: kMuted, height: 1.4)),
          const SizedBox(height: 2),
        ],
      ),
    );
  }
}

/// Deretan aksi cepat — diambil dari Namlah Customer APK (Promo, Voucher,
/// Poin Saya, Toko Terlaris). Hanya dipakai di build gelap.
class _QuickActions extends StatelessWidget {
  const _QuickActions({required this.onCta});

  final void Function(String cta) onCta;

  @override
  Widget build(BuildContext context) {
    const items = [
      (Icons.local_offer_rounded, 'Promo', 'promo'),
      (Icons.confirmation_number_rounded, 'Voucher', 'promo'),
      (Icons.star_rounded, 'Poin Saya', 'promo'),
      (Icons.storefront_rounded, 'Toko Terlaris', 'katalog'),
    ];
    return Row(
      children: [
        for (final item in items)
          Expanded(
            child: Material(
              color: Colors.transparent,
              child: InkWell(
                borderRadius: BorderRadius.circular(12),
                onTap: () => onCta(item.$3),
                child: Column(
                  children: [
                    Container(
                      width: 46,
                      height: 46,
                      decoration: BoxDecoration(color: cSurface2, borderRadius: BorderRadius.circular(13), border: Border.all(color: cLine)),
                      alignment: Alignment.center,
                      child: Icon(item.$1, size: 20, color: kInk),
                    ),
                    const SizedBox(height: 6),
                    Text(item.$2, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w700, color: kMuted)),
                  ],
                ),
              ),
            ),
          ),
      ],
    );
  }
}

/// Grid produk katalog beranda: kartu gelap + tombol "+" putih, seperti APK lama.
class _HomeGrid extends StatelessWidget {
  const _HomeGrid({required this.products, required this.onAdd, required this.onOpenCatalog});

  final List<CatalogProduct> products;
  final ValueChanged<CatalogProduct> onAdd;
  final VoidCallback onOpenCatalog;

  @override
  Widget build(BuildContext context) {
    if (products.isEmpty) {
      return Container(
        height: 88,
        decoration: BoxDecoration(color: cSurface, borderRadius: BorderRadius.circular(18), border: Border.all(color: cLine)),
        alignment: Alignment.center,
        child: const Text('Menyiapkan katalog lokal…', style: TextStyle(color: kMuted, fontSize: 11)),
      );
    }
    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      padding: EdgeInsets.zero,
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(crossAxisCount: 2, childAspectRatio: 0.62, mainAxisSpacing: 10, crossAxisSpacing: 10),
      itemCount: products.take(6).length,
      itemBuilder: (context, index) {
        final p = products[index];
        return Material(
          color: cSurface,
          borderRadius: BorderRadius.circular(18),
          child: InkWell(
            borderRadius: BorderRadius.circular(18),
            onTap: onOpenCatalog,
            child: Padding(
              padding: const EdgeInsets.all(8),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Expanded(child: ProductImage(image: p.image, width: double.infinity, height: double.infinity, borderRadius: BorderRadius.circular(12))),
                  const SizedBox(height: 8),
                  Text(p.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, height: 1.25, color: kInk)),
                  const SizedBox(height: 4),
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Expanded(child: Text(p.formattedPrice.isNotEmpty ? p.formattedPrice : rupiah(p.price), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 12.5, color: kInk))),
                      if (p.odooId > 0)
                        GestureDetector(
                          onTap: () => onAdd(p),
                          child: Container(
                            width: 28,
                            height: 28,
                            decoration: const BoxDecoration(color: cRoundBg, shape: BoxShape.circle),
                            alignment: Alignment.center,
                            child: const Icon(Icons.add_rounded, size: 17, color: cRoundFg),
                          ),
                        ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}

class _HeroCarousel extends StatelessWidget {
  const _HeroCarousel({required this.promos, required this.onCta});

  final List<LokalMartPromo> promos;
  final void Function(String ctaUrl) onCta;

  @override
  Widget build(BuildContext context) {
    if (promos.isEmpty) return _FallbackHero(onCta: onCta);
    return SizedBox(
      height: 156,
      child: PageView.builder(
        itemCount: promos.length,
        controller: PageController(viewportFraction: 0.94),
        itemBuilder: (context, index) {
          final promo = promos[index];
          return Padding(
            padding: const EdgeInsets.only(right: 8),
            child: DecoratedBox(
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: kDark ? kLine : kInk, width: kDark ? 1 : 2.0),
                gradient: kDark
                    ? const LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight, colors: [Color(0xFF1B1B1F), Color(0xFF131316)])
                    : const LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight, colors: [kDeep, Color(0xFF1F6F43)]),
                boxShadow: const [BoxShadow(color: Color(0x1F000000), offset: Offset(3, 3), blurRadius: 0)],
              ),
              child: ClipRRect(
                borderRadius: BorderRadius.circular(18),
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    if (promo.image != null)
                      Image.network(promo.image!, fit: BoxFit.cover, errorBuilder: (_, __, ___) => const SizedBox.shrink(), loadingBuilder: (_, child, p) => (p == null || p.cumulativeBytesLoaded >= (p.expectedTotalBytes ?? 0)) ? child : child),
                    const Align(alignment: Alignment.centerLeft, child: Padding(padding: EdgeInsets.all(14), child: SizedBox(width: 210, child: SizedBox()))),
                    DecoratedBox(decoration: BoxDecoration(gradient: LinearGradient(begin: Alignment.centerLeft, end: Alignment.centerRight, colors: kDark ? [const Color(0xE6000A0B), const Color(0x000A0A0B)] : [const Color(0xF20C2F21), const Color(0x000C2F21)]))),
                    Padding(
                      padding: const EdgeInsets.all(14),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Text(promo.title, style: TextStyle(color: kDark ? kInk : kCream, fontSize: 17, fontWeight: FontWeight.w900, height: 1.15), maxLines: 2, overflow: TextOverflow.ellipsis),
                          if (promo.subtitle.isNotEmpty) ...[
                            const SizedBox(height: 3),
                            Text(promo.subtitle, style: const TextStyle(color: Color(0xD3FFFDF7), fontSize: 10.5, height: 1.3), maxLines: 2, overflow: TextOverflow.ellipsis),
                          ],
                          const SizedBox(height: 8),
                          if (promo.ctaUrl.isNotEmpty || promo.ctaLabel.isNotEmpty)
                            Material(
                              color: cRoundBg,
                              borderRadius: BorderRadius.circular(999),
                              child: InkWell(
                                onTap: () => onCta(promo.ctaUrl),
                                borderRadius: BorderRadius.circular(999),
                                child: Padding(
                                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                                  child: Text(promo.ctaLabel.isEmpty ? 'Selengkapnya' : promo.ctaLabel, style: const TextStyle(color: cRoundFg, fontSize: 10.5, fontWeight: FontWeight.w900)),
                                ),
                              ),
                            ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}

class _FallbackHero extends StatelessWidget {
  const _FallbackHero({required this.onCta});

  final void Function(String ctaUrl) onCta;
  final List<_FallbackSlide> _slides = const [
    _FallbackSlide('Jastip se-Indonesia', 'Harga dari toko resmi, transparan — bandingkan antar toko', 'jastip', Icons.local_shipping_rounded),
    _FallbackSlide('Barang bekas GRATIS', 'Kebutuhan rumah, dijual atau gratis — tanpa biaya listing', 'barang_bekas', Icons.recycling_rounded),
    _FallbackSlide('COD antar / ambil', 'Bayar di rumah, antar Langsung dari toko koloni', 'katalog', Icons.delivery_dining_rounded),
  ];

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: 156,
      child: PageView.builder(
        itemCount: _slides.length,
        controller: PageController(viewportFraction: 0.94),
        itemBuilder: (context, index) {
          final slide = _slides[index];
          return Padding(
            padding: const EdgeInsets.only(right: 8),
            child: DecoratedBox(
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: kDark ? kLine : kInk, width: kDark ? 1 : 2.0),
                gradient: kDark
                    ? const LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight, colors: [Color(0xFF1B1B1F), Color(0xFF131316)])
                    : const LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight, colors: [kDeep, Color(0xFF1F6F43)]),
                boxShadow: const [BoxShadow(color: Color(0x1F000000), offset: Offset(3, 3), blurRadius: 0)],
              ),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(slide.icon, size: 28, color: kGold),
                    const SizedBox(height: 6),
                    Text(slide.title, style: TextStyle(color: kDark ? kInk : kCream, fontSize: 16, fontWeight: FontWeight.w900)),
                    const SizedBox(height: 3),
                    Text(slide.subtitle, style: const TextStyle(color: Color(0xD3FFFDF7), fontSize: 10.5, height: 1.3)),
                    const SizedBox(height: 8),
                    Material(
                      color: cRoundBg,
                      borderRadius: BorderRadius.circular(999),
                      child: InkWell(
                        onTap: () => onCta(slide.cta),
                        borderRadius: BorderRadius.circular(999),
                        child: const Padding(
                          padding: EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                          child: Text('Jelajah →', style: TextStyle(color: cRoundFg, fontSize: 10.5, fontWeight: FontWeight.w900)),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}

class _FallbackSlide {
  const _FallbackSlide(this.title, this.subtitle, this.cta, this.icon);
  final String title, subtitle, cta;
  final IconData icon;
}

class _AdvantagesRow extends StatelessWidget {
  const _AdvantagesRow();

  @override
  Widget build(BuildContext context) {
    const items = [
      (Icons.verified_rounded, 'Produk\nKoloni Asli'),
      (Icons.payments_rounded, 'COD\nAntar / Ambil'),
      (Icons.store_rounded, 'Harga\nGrosir'),
      (Icons.handshake_rounded, 'Untung\nKe Koloni'),
    ];
    return Row(
      children: [
        for (final item in items)
          Expanded(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Container(
                  width: 38,
                  height: 38,
                  decoration: BoxDecoration(color: cRoundBg, border: Border.all(color: kDark ? cLine : kInk, width: kDark ? 1 : 1.6), borderRadius: BorderRadius.circular(11)),
                  child: Icon(item.$1, size: 19, color: cRoundFg),
                ),
                const SizedBox(height: 4),
                Text(item.$2, textAlign: TextAlign.center, style: const TextStyle(fontSize: 9, fontWeight: FontWeight.w800, color: kInk, height: 1.15)),
              ],
            ),
          ),
      ],
    );
  }
}

class _ProgramGrid extends StatelessWidget {
  const _ProgramGrid({required this.onCta});

  final void Function(String cta) onCta;

  @override
  Widget build(BuildContext context) {
    const tiles = [
      (Icons.local_shipping_rounded, 'Jastip', 'Toko luar, 1 klik'),
      (Icons.recycling_rounded, 'Barang Bekas', 'Jual atau gratis'),
      (Icons.storefront_rounded, 'Katalog Koloni', 'Semua produk koloni'),
      (Icons.map_rounded, 'Peta Warga', 'UMKM & ojek dekat Anda'),
    ];
    const ctas = ['jastip', 'barang_bekas', 'katalog', 'peta'];
    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(crossAxisCount: 2, mainAxisSpacing: 8, crossAxisSpacing: 8, childAspectRatio: 2.1),
      itemCount: tiles.length,
      itemBuilder: (context, index) {
        final t = tiles[index];
        return Material(
          color: cSurface,
          borderRadius: BorderRadius.circular(18),
          child: InkWell(
            onTap: () => onCta(ctas[index]),
            borderRadius: BorderRadius.circular(18),
            splashColor: kGold.withValues(alpha: 0.25),
            child: Padding(
              padding: const EdgeInsets.all(10),
              child: Row(
                children: [
                  Container(width: 38, height: 38, decoration: BoxDecoration(color: kGold, borderRadius: BorderRadius.circular(10)), child: Icon(t.$1, size: 20, color: kDeep)),
                  const SizedBox(width: 9),
                  Expanded(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(t.$2, style: const TextStyle(color: kInk, fontSize: 12.5, fontWeight: FontWeight.w900), maxLines: 1, overflow: TextOverflow.ellipsis),
                        Text(t.$3, style: const TextStyle(color: kMuted, fontSize: 9, height: 1.15), maxLines: 2, overflow: TextOverflow.ellipsis),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}

class _ProductRail extends StatelessWidget {
  const _ProductRail({required this.loading, required this.products, required this.emptyLabel});

  final bool loading;
  final List<CatalogProduct> products;
  final String emptyLabel;

  @override
  Widget build(BuildContext context) {
    if (loading) {
      return SizedBox(
        height: 138,
        child: ListView.separated(
          scrollDirection: Axis.horizontal,
          itemCount: 4,
          separatorBuilder: (_, __) => const SizedBox(width: 10),
          itemBuilder: (_, __) => Container(width: 110, height: 138, decoration: BoxDecoration(color: cSurface, borderRadius: BorderRadius.circular(18), border: Border.all(color: cLine))),
        ),
      );
    }
    if (products.isEmpty) {
      return Container(
        height: 60,
        decoration: BoxDecoration(color: cSurface, borderRadius: BorderRadius.circular(18), border: Border.all(color: cLine)),
        alignment: Alignment.center,
        child: Text(emptyLabel, style: const TextStyle(fontSize: 11.5, color: kMuted, fontWeight: FontWeight.w700)),
      );
    }
    return SizedBox(
      height: 150,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        itemCount: products.length,
        separatorBuilder: (_, __) => const SizedBox(width: 10),
        itemBuilder: (context, index) {
          final p = products[index];
          return Container(
            width: 118,
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(color: cSurface, borderRadius: BorderRadius.circular(18), border: Border.all(color: cLine)),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(child: ProductImage(image: p.image, width: double.infinity, height: double.infinity, borderRadius: BorderRadius.circular(10))),
                const SizedBox(height: 6),
                Text(p.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, color: kInk, height: 1.15)),
                const SizedBox(height: 2),
                Text(p.formattedPrice.isNotEmpty ? p.formattedPrice : rupiah(p.price), style: const TextStyle(fontFamily: kFontDisplay, fontSize: 11, fontWeight: FontWeight.w900, color: kInk)),
              ],
            ),
          );
        },
      ),
    );
  }
}
