import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'tambah_produk_screen.dart';

class ProdukScreen extends StatefulWidget {
  const ProdukScreen({super.key});

  @override
  State<ProdukScreen> createState() => _ProdukScreenState();
}

class _ProdukScreenState extends State<ProdukScreen> {
  List<StoreProduct> _products = const [];
  bool _loading = true;
  String? _error;
  int? _togglingId;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    try {
      final products = await api.fetchProducts();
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

  Future<void> _toggleSell(StoreProduct product) async {
    if (_togglingId != null) return;
    setState(() => _togglingId = product.submissionId);
    final api = context.read<ApiClient>();
    final error = await api.toggleSell(product.submissionId);
    if (!mounted) return;
    if (error != null) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(error)));
      setState(() => _togglingId = null);
      return;
    }
    await _load();
    setState(() => _togglingId = null);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.transparent,
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const TambahProdukScreen())).then((_) => _load()),
        backgroundColor: kAccent,
        foregroundColor: kBg,
        icon: const Icon(Icons.add_rounded),
        label: const Text('Tambah', style: TextStyle(fontWeight: FontWeight.w800)),
      ),
      body: RefreshIndicator(
        color: kAccent,
        onRefresh: _load,
        child: _loading
            ? const Center(child: CircularProgressIndicator(color: kAccent))
            : _error != null
                ? ListView(children: [
                    const SizedBox(height: 90),
                    const Icon(Icons.cloud_off_rounded, size: 46, color: kFaint),
                    const SizedBox(height: 10),
                    Padding(padding: const EdgeInsets.symmetric(horizontal: 40), child: Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted))),
                    const SizedBox(height: 16),
                    Center(child: FilledButton.icon(onPressed: _load, icon: const Icon(Icons.refresh_rounded), label: const Text('Muat ulang'))),
                  ])
                : _products.isEmpty
                    ? ListView(children: const [
                        SizedBox(height: 90),
                        Icon(Icons.inventory_2_outlined, size: 46, color: kFaint),
                        SizedBox(height: 10),
                        Padding(padding: EdgeInsets.symmetric(horizontal: 40), child: Text('Belum ada produk. Tekan tombol Tambah.', textAlign: TextAlign.center, style: TextStyle(color: kMuted))),
                      ])
                    : ListView.builder(
                        padding: const EdgeInsets.fromLTRB(14, 12, 14, 90),
                        itemCount: _products.length,
                        itemBuilder: (context, index) {
                          final p = _products[index];
                          final toggling = _togglingId == p.submissionId;
                          return Card(
                            margin: const EdgeInsets.only(bottom: 10),
                            child: Padding(
                              padding: const EdgeInsets.all(10),
                              child: Row(
                                children: [
                                  DataImage(image: p.image, size: 64, radius: 12),
                                  const SizedBox(width: 10),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Text(p.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12.5, height: 1.25, color: kInk)),
                                        const SizedBox(height: 3),
                                        Text('${rupiah(p.price)} · ${p.uom}', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 12, color: kAccent)),
                                        if (p.status != 'published') ...[
                                          const SizedBox(height: 4),
                                          Align(
                                            alignment: Alignment.centerLeft,
                                            child: Container(
                                              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                              decoration: BoxDecoration(
                                                color: p.status == 'rejected' ? const Color(0xFFFDE8E8) : const Color(0xFFFEF3C7),
                                                borderRadius: BorderRadius.circular(6),
                                              ),
                                              child: Text(
                                                p.status == 'rejected' ? 'DITOLAK' : 'MENUNGGU RATU',
                                                style: TextStyle(fontSize: 8, fontWeight: FontWeight.w800, letterSpacing: 0.6, color: p.status == 'rejected' ? const Color(0xFFB91C1C) : const Color(0xFFB45309)),
                                              ),
                                            ),
                                          ),
                                        ],
                                      ],
                                    ),
                                  ),
                                  Column(
                                    children: [
                                      SizedBox(
                                        height: 34,
                                        child: toggling
                                            ? const Padding(padding: EdgeInsets.symmetric(horizontal: 8), child: CircularProgressIndicator(strokeWidth: 2, color: kAccent))
                                            : Switch(
                                                value: p.sellOnLokalmart,
                                                activeThumbColor: kAccent,
                                                onChanged: (_) => _toggleSell(p),
                                              ),
                                      ),
                                      Text(p.sellOnLokalmart ? 'DIJUAL' : 'PETA', style: const TextStyle(fontSize: 8.5, fontWeight: FontWeight.w800, letterSpacing: 0.8, color: kMuted)),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          );
                        },
                      ),
      ),
    );
  }
}
