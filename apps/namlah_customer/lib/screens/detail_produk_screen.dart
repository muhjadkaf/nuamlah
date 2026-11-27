import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../cart_actions.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/data_image.dart';
import 'keranjang_screen.dart';
import 'package:namlah_shared/namlah_shared.dart' show rupiah;

class DetailProdukScreen extends StatefulWidget {
  final CatalogProduct product;

  const DetailProdukScreen({super.key, required this.product});

  @override
  State<DetailProdukScreen> createState() => _DetailProdukScreenState();
}

class _DetailProdukScreenState extends State<DetailProdukScreen> {
  int _qty = 1;
  bool _compareLoading = true;
  String? _compareError;
  List<CompareRow> _compareRows = const [];

  @override
  void initState() {
    super.initState();
    _loadCompare();
  }

  Future<void> _loadCompare() async {
    final api = context.read<ApiClient>();
    try {
      final result = await api.fetchCompare(widget.product.odooId);
      if (!mounted) return;
      setState(() {
        _compareRows = result.matches;
        _compareLoading = false;
        _compareError = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _compareLoading = false;
        _compareError = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.product;
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(
        title: Text(p.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontFamily: kFontDisplay, color: kInk)),
        actions: [
          IconButton(
            tooltip: 'Tambah ke keranjang',
            onPressed: () async {
              final api = context.read<ApiClient>();
              final qty = _qty;
              try {
                for (var i = 0; i < qty; i++) {
                  await addCatalogProductToCart(api, p);
                }
              } catch (_) {
                if (!context.mounted) return;
                ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Gagal menambah ke keranjang — coba lagi.')));
                return;
              }
              if (!context.mounted) return;
              setState(() => _qty = 1);
              Navigator.of(context).push(MaterialPageRoute(builder: (_) => const KeranjangScreen()));
            },
            icon: const Icon(Icons.shopping_cart_rounded, color: kInk),
          ),
        ],
      ),
      body: ListView(
        children: [
          AspectRatio(
            aspectRatio: 1.25,
            child: Container(
              color: kSurface2,
              child: DataImage(image: p.image, expand: true, radius: 0),
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(p.storeName.isNotEmpty ? p.storeName : 'PT LokalKaryaBakti', style: const TextStyle(color: kMuted, fontSize: 11, fontWeight: FontWeight.w600)),
                const SizedBox(height: 2),
                Text(p.name, style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 22, height: 1.25, color: kInk)),
                const SizedBox(height: 2),
                Text('${p.code} · ${p.uom}', style: const TextStyle(color: kFaint, fontSize: 11.5)),
                const SizedBox(height: 14),
                Row(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Text(p.formattedPrice.isNotEmpty ? p.formattedPrice : rupiah(p.price), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 26, color: kInk)),
                    const SizedBox(width: 10),
                    const Padding(
                      padding: EdgeInsets.only(bottom: 5),
                      child: Text('Termasuk pajak', style: TextStyle(fontSize: 10.5, color: kFaint)),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                if (p.availableCities.isNotEmpty) ...[
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(color: const Color(0x14F2B90C), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0x44F2B90C))),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Row(
                          children: [
                            Icon(Icons.location_on_rounded, size: 14, color: kGold),
                            SizedBox(width: 6),
                            Text('TERSEDIA DI', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 1.4, color: kGold)),
                          ],
                        ),
                        const SizedBox(height: 6),
                        Text(p.availableCities.join(', '), style: const TextStyle(color: kInk, fontSize: 12, fontWeight: FontWeight.w600, height: 1.5)),
                        const SizedBox(height: 4),
                        const Text('Alamat kirim di luar kota-kota ini tidak dapat dilayani lewat Jastip. Hubungi CS via menu Akun.', style: TextStyle(color: kFaint, fontSize: 10, height: 1.35)),
                      ],
                    ),
                  ),
                  const SizedBox(height: 12),
                ],
                Row(
                  children: [
                    Expanded(
                      child: Text('Ketersediaan', style: const TextStyle(color: kMuted, fontSize: 13)),
                    ),
                    Text(p.stock != null ? '${p.stock} tersedia' : 'Tersedia', style: const TextStyle(color: kInk, fontWeight: FontWeight.w700, fontSize: 13)),
                  ],
                ),
                const SizedBox(height: 14),
                _CompareSection(
                  basePrice: p.price,
                  loading: _compareLoading,
                  error: _compareError,
                  rows: _compareRows,
                ),
                const Divider(height: 22),
                const Text('JUMLAH', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
                const SizedBox(height: 10),
                Row(
                  children: [
                    _StepButton(icon: Icons.remove_rounded, onTap: () {
                      if (_qty > 1) setState(() => _qty -= 1);
                    }),
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 20),
                      child: Text('$_qty', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 22, color: kInk)),
                    ),
                    _StepButton(icon: Icons.add_rounded, onTap: () => setState(() => _qty += 1)),
                  ],
                ),
                const SizedBox(height: 18),
                FilledButton.icon(
                  onPressed: () async {
                    final api = context.read<ApiClient>();
                    for (var i = 0; i < _qty; i++) {
                      if (!context.mounted) return;
                      await addCatalogProductToCart(api, p);
                    }
                    if (!context.mounted) return;
                    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$_qty × "${p.name}" masuk keranjang'), duration: const Duration(milliseconds: 900)));
                    setState(() => _qty = 1);
                  },
                  style: FilledButton.styleFrom(
                    backgroundColor: Colors.white,
                    foregroundColor: kBg,
                    minimumSize: const Size.fromHeight(52),
                    shape: const StadiumBorder(),
                  ),
                  icon: const Icon(Icons.shopping_cart_rounded),
                  label: const Text('Tambah ke Keranjang', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Panel "Harga di Toko Lain" — nama toko disamarkan (Toko Sejahtera/Harapan/Makmur).
class _CompareSection extends StatelessWidget {
  final double basePrice;
  final bool loading;
  final String? error;
  final List<CompareRow> rows;

  const _CompareSection({required this.basePrice, required this.loading, required this.error, required this.rows});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            const Icon(Icons.compare_arrows_rounded, size: 16, color: kMuted),
            const SizedBox(width: 6),
            const Expanded(child: Text('HARGA DI TOKO LAIN', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted))),
            Tooltip(
              message: 'Nama toko disamarkan untuk perbandingan edukatif.',
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(6)),
                child: const Text('SAMARAN', style: TextStyle(fontSize: 8, fontWeight: FontWeight.w800, letterSpacing: 0.8, color: kMuted)),
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        if (loading)
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 10),
            child: Center(child: SizedBox(height: 18, width: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white70))),
          )
        else if (error != null)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: Text(error!, style: const TextStyle(color: kMuted, fontSize: 11)),
          )
        else if (rows.isEmpty)
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 8),
            child: Text('Produk ini belum tersedia di toko pembanding.', style: TextStyle(color: kMuted, fontSize: 11)),
          )
        else
          ...rows.take(4).map((row) => _CompareRowTile(basePrice: basePrice, row: row)),
      ],
    );
  }
}

class _CompareRowTile extends StatelessWidget {
  final double basePrice;
  final CompareRow row;

  const _CompareRowTile({required this.basePrice, required this.row});

  Color get _dot => switch (row.storeKind) {
        'amigoo' => kGold,
        'alfagift' => const Color(0xFF2DE0A6),
        'klikindomaret' => const Color(0xFF5EC4FF),
        'mitramart' => const Color(0xFF22C55E),
        _ => Colors.white,
      };

  @override
  Widget build(BuildContext context) {
    final diff = row.price - basePrice;
    final cheaper = diff < 0;
    final same = diff.abs() < 1;
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(color: kSurface, borderRadius: BorderRadius.circular(14), border: Border.all(color: kLine)),
      child: Row(
        children: [
          Container(
            width: 30,
            height: 30,
            decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(9)),
            alignment: Alignment.center,
            child: Icon(Icons.storefront_rounded, size: 16, color: _dot),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(row.storeName, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: kInk)),
                Text(row.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, color: kMuted)),
              ],
            ),
          ),
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(rupiah(row.price), style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 12.5, color: kInk)),
              if (!same)
                Text(
                  cheaper ? 'HEMAT ${rupiah(-diff)}' : 'LEBIH MAHAL ${rupiah(diff)}',
                  style: TextStyle(fontSize: 8.5, fontWeight: FontWeight.w800, letterSpacing: 0.4, color: cheaper ? kGold : kMuted),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _StepButton extends StatelessWidget {
  final IconData icon;
  final VoidCallback onTap;

  const _StepButton({required this.icon, required this.onTap});

  @override
  Widget build(BuildContext context) => SizedBox(
        width: 40,
        height: 40,
        child: Material(
          color: kSurface2,
          borderRadius: BorderRadius.circular(12),
          child: InkWell(borderRadius: BorderRadius.circular(12), onTap: onTap, child: Icon(icon, color: kInk)),
        ),
      );
}
