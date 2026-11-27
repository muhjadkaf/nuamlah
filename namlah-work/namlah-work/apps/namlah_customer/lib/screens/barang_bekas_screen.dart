import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:namlah_shared/namlah_shared.dart' show CatalogProduct, ProductSubmission, rupiah;
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../cart_actions.dart';
import '../theme.dart';
import '../widgets/data_image.dart';
import 'detail_produk_screen.dart';

/// Barang Bekas — belanja barang layak pakai dari sesama semut & mengajukan
/// barang sendiri. Pengajuan masuk antrean Ratu Semut sebelum diterbitkan.
///
/// Bahasa visual sengaja mengikuti tema LokalMart: hitam pekat, kartu #131316,
/// aksen gold, tipografi Inter/Space Grotesk — sama seperti seluruh APK customer.
class BarangBekasScreen extends StatefulWidget {
  const BarangBekasScreen({super.key});

  @override
  State<BarangBekasScreen> createState() => _BarangBekasScreenState();
}

class _BarangBekasScreenState extends State<BarangBekasScreen> with SingleTickerProviderStateMixin {
  late final TabController _tab;

  final _name = TextEditingController();
  final _price = TextEditingController();
  final _category = TextEditingController();
  final _notes = TextEditingController();
  final _search = TextEditingController();

  String _condition = 'Baik';
  String? _image;
  bool _gratis = false;
  bool _submitting = false;
  String? _categoryFilter;

  List<CatalogProduct> _items = const [];
  bool _loading = true;
  String? _error;

  List<ProductSubmission> _mine = const [];
  bool _loadingMine = true;
  String? _errorMine;

  static const _conditions = ['Baik', 'Cukup', 'Rusak Ringan'];
  static const _suggested = ['Elektronik', 'Furnitur', 'Pakaian', 'Olahraga', 'Buku', 'Lainnya'];

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 3, vsync: this);
    _loadItems();
    _loadMine();
  }

  @override
  void dispose() {
    _tab.dispose();
    _name.dispose();
    _price.dispose();
    _category.dispose();
    _notes.dispose();
    _search.dispose();
    super.dispose();
  }

  Future<void> _loadItems() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final api = context.read<ApiClient>();
      final items = await api.fetchUsedGoods();
      if (!mounted) return;
      setState(() {
        _items = items;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.toString().replaceFirst('Exception: ', '');
        _loading = false;
      });
    }
  }

  Future<void> _loadMine() async {
    setState(() {
      _loadingMine = true;
      _errorMine = null;
    });
    try {
      final api = context.read<ApiClient>();
      final mine = await api.fetchMyUsedGoods();
      if (!mounted) return;
      setState(() {
        _mine = mine;
        _loadingMine = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _errorMine = e.toString().replaceFirst('Exception: ', '');
        _loadingMine = false;
      });
    }
  }

  Future<void> _pickPhoto() async {
    try {
      final file = await ImagePicker().pickImage(source: ImageSource.gallery, maxWidth: 1024, maxHeight: 1024, imageQuality: 70);
      if (file == null) return;
      final bytes = await file.readAsBytes();
      if (bytes.lengthInBytes > 400 * 1024) {
        _snack('Foto terlalu besar — pilih di bawah 400 KB.');
        return;
      }
      final ext = file.name.toLowerCase().endsWith('.png') ? 'png' : 'jpeg';
      if (!mounted) return;
      setState(() => _image = 'data:image/$ext;base64,${base64Encode(bytes)}');
    } catch (_) {
      _snack('Gagal membaca foto. Coba lagi.');
    }
  }

  Future<void> _submit() async {
    final name = _name.text.trim();
    if (name.length < 2) {
      _snack('Nama barang minimal 2 karakter.');
      return;
    }
    final price = _gratis ? 0.0 : double.tryParse(_price.text.replaceAll(RegExp(r'[^0-9]'), ''));
    if (price == null || price < 0) {
      _snack('Isi harga dengan angka, atau aktifkan "Gratis".');
      return;
    }
    setState(() => _submitting = true);
    final api = context.read<ApiClient>();
    final result = await api.submitUsedGoods(
      name: name,
      price: price,
      condition: _condition,
      category: _category.text.trim(),
      notes: _notes.text.trim(),
      image: _image,
    );
    if (!mounted) return;
    setState(() => _submitting = false);
    if (!result.ok) {
      _snack(result.error ?? 'Gagal mengajukan barang.');
      return;
    }
    _name.clear();
    _price.clear();
    _category.clear();
    _notes.clear();
    setState(() {
      _image = null;
      _gratis = false;
      _condition = 'Baik';
      _tab.index = 2;
    });
    _snack('Terkirim ke antrean Ratu${result.id != null ? ' (#${result.id})' : ''}.');
    await Future.wait([_loadMine(), _loadItems()]);
  }

  void _snack(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _add(CatalogProduct p) async {
    if (p.odooId <= 0) return;
    final api = context.read<ApiClient>();
    await addCatalogProductToCart(api, p);
    _snack('"${p.name}" masuk keranjang.');
  }

  List<CatalogProduct> get _filtered {
    var out = _items;
    final q = _search.text.trim().toLowerCase();
    if (q.isNotEmpty) out = out.where((p) => '${p.name} ${p.category} ${p.storeName}'.toLowerCase().contains(q)).toList();
    if (_categoryFilter != null) out = out.where((p) => p.category == _categoryFilter).toList();
    return out;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      body: SafeArea(
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 10),
              child: Row(
                children: [
                  Material(
                    color: kSurface2,
                    shape: const CircleBorder(),
                    child: IconButton(
                      onPressed: () => Navigator.of(context).maybePop(),
                      icon: const Icon(Icons.arrow_back_rounded, size: 19, color: kInk),
                    ),
                  ),
                  const SizedBox(width: 12),
                  const Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('BARANG BEKAS · LOKALMART', style: TextStyle(fontSize: 9, fontWeight: FontWeight.w800, letterSpacing: 1.3, color: kGold)),
                        Text('Sirkulasi Barang Bekas', style: TextStyle(fontFamily: kFontDisplay, fontSize: 17, fontWeight: FontWeight.w800, color: kInk)),
                        Text('Barang layak pakai antar anggota koloni', style: TextStyle(fontSize: 10, color: kMuted)),
                      ],
                    ),
                  ),
                  Material(
                    color: kCard,
                    shape: const CircleBorder(),
                    child: IconButton(
                      onPressed: () {
                        if (_tab.index == 0) _loadItems();
                        if (_tab.index == 2) _loadMine();
                      },
                      tooltip: 'Muat ulang',
                      icon: const Icon(Icons.refresh_rounded, size: 18, color: kMuted),
                      constraints: const BoxConstraints(minWidth: 34, minHeight: 34),
                      padding: EdgeInsets.zero,
                    ),
                  ),
                  const SizedBox(width: 6),
                  GestureDetector(
                    onTap: () => setState(() => _tab.index = 1),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                      decoration: const BoxDecoration(color: kGold, borderRadius: BorderRadius.all(Radius.circular(999))),
                      child: const Text('+ Pasang Iklan', style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, color: kBg)),
                    ),
                  ),
                ],
              ),
            ),
            TabBar(
              controller: _tab,
              indicatorColor: kGold,
              indicatorWeight: 3,
              labelColor: kInk,
              unselectedLabelColor: kMuted,
              labelStyle: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 12),
              unselectedLabelStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12),
              tabs: const [Tab(text: 'Jelajahi'), Tab(text: 'Jual Barang'), Tab(text: 'Pengajuan Saya')],
            ),
            const Divider(height: 1, color: kLine),
            Expanded(
              child: TabBarView(
                controller: _tab,
                children: [_browse(), _form(), _mineTab()],
              ),
            ),
          ],
        ),
      ),
    );
  }

  // ───────────────────────── Jelajahi ─────────────────────────

  Widget _browse() {
    final categories = <String>{for (final p in _items) if (p.category.isNotEmpty) p.category}.toList()..sort();
    final shown = _filtered;
    return RefreshIndicator(
      color: kGold,
      onRefresh: _loadItems,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 28),
        children: [
          TextField(
            controller: _search,
            onChanged: (_) => setState(() {}),
            style: const TextStyle(color: kInk, fontSize: 13),
            decoration: const InputDecoration(
              hintText: 'Cari barang bekas…',
              prefixIcon: Icon(Icons.search_rounded, color: kMuted, size: 20),
              filled: true,
              fillColor: kSurface2,
            ),
          ),
          if (categories.isNotEmpty) ...[
            const SizedBox(height: 12),
            SizedBox(
              height: 34,
              child: ListView(
                scrollDirection: Axis.horizontal,
                children: [
                  _chip('Semua', _categoryFilter == null, () => setState(() => _categoryFilter = null)),
                  for (final c in categories) _chip(c, _categoryFilter == c, () => setState(() => _categoryFilter = c)),
                ],
              ),
            ),
          ],
          const SizedBox(height: 14),
          if (_loading)
            const Padding(padding: EdgeInsets.symmetric(vertical: 60), child: Center(child: CircularProgressIndicator(color: kGold)))
          else if (_error != null)
            _empty(Icons.cloud_off_rounded, _error!, 'Muat ulang', _loadItems)
          else if (shown.isEmpty)
            _empty(Icons.inventory_2_outlined, 'Belum ada barang bekas di kategori ini.', 'Jual barang pertama', () async {
              setState(() => _tab.index = 1);
            })
          else
            GridView.builder(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(crossAxisCount: 2, childAspectRatio: 0.66, mainAxisSpacing: 10, crossAxisSpacing: 10),
              itemCount: shown.length,
              itemBuilder: (context, index) => _itemCard(shown[index]),
            ),
        ],
      ),
    );
  }

  Widget _chip(String label, bool active, VoidCallback onTap) => Padding(
        padding: const EdgeInsets.only(right: 8),
        child: Material(
          color: active ? Colors.white : kSurface2,
          borderRadius: BorderRadius.circular(999),
          child: InkWell(
            onTap: onTap,
            borderRadius: BorderRadius.circular(999),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 8),
              child: Text(label, style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: active ? kBg : kMuted)),
            ),
          ),
        ),
      );

  Widget _itemCard(CatalogProduct p) => Material(
        color: kSurface,
        borderRadius: BorderRadius.circular(18),
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => DetailProdukScreen(product: p))),
          child: Padding(
            padding: const EdgeInsets.all(8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Stack(
                  children: [
                    ClipRRect(
                      borderRadius: BorderRadius.circular(12),
                      child: SizedBox(height: 116, width: double.infinity, child: DataImage(image: p.image, expand: true, radius: 12)),
                    ),
                    if (p.price <= 0)
                      Positioned(
                        left: 6,
                        top: 6,
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                          decoration: BoxDecoration(color: kGold, borderRadius: BorderRadius.circular(999)),
                          child: const Text('GRATIS', style: TextStyle(fontSize: 8.5, fontWeight: FontWeight.w900, color: kBg)),
                        ),
                      ),
                    Positioned(
                      right: 6,
                      top: 6,
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                        decoration: BoxDecoration(color: Colors.black.withValues(alpha: 0.75), borderRadius: BorderRadius.circular(6), border: Border.all(color: kEmerald.withValues(alpha: 0.3))),
                        child: const Text('LAYAK PAKAI', style: TextStyle(fontSize: 8, fontWeight: FontWeight.w800, color: kEmerald)),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Text(p.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, height: 1.25, color: kInk)),
                const SizedBox(height: 2),
                Text(p.category.isNotEmpty ? p.category : 'Barang Bekas', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 9.5, color: kMuted)),
                const Spacer(),
                Row(
                  crossAxisAlignment: CrossAxisAlignment.center,
                  children: [
                    Expanded(
                      child: Text(
                        p.price > 0 ? rupiah(p.price) : 'Gratis',
                        style: const TextStyle(fontFamily: kFontDisplay, fontSize: 13, fontWeight: FontWeight.w800, color: kGold),
                      ),
                    ),
                    if (p.odooId > 0)
                      GestureDetector(
                        onTap: () => _add(p),
                        child: const CircleAvatar(radius: 14, backgroundColor: Colors.white, child: Icon(Icons.add_rounded, size: 17, color: kBg)),
                      ),
                  ],
                ),
              ],
            ),
          ),
        ),
      );

  Widget _empty(IconData icon, String message, String action, Future<void> Function() onAction) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 64),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 42, color: kFaint),
            const SizedBox(height: 12),
            Text(message, textAlign: TextAlign.center, style: const TextStyle(color: kMuted, fontSize: 12.5, height: 1.4)),
            const SizedBox(height: 14),
            FilledButton(onPressed: onAction, style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: Text(action)),
          ],
        ),
      );

  // ───────────────────────── Jual ─────────────────────────

  Widget _form() => ListView(
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 32),
        children: [
          Material(
            color: kSurface,
            borderRadius: BorderRadius.circular(18),
            child: InkWell(
              onTap: _pickPhoto,
              borderRadius: BorderRadius.circular(18),
              child: Container(
                height: 148,
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(18),
                  border: Border.all(color: kLine, width: 1.5),
                  color: kSurface2,
                ),
                alignment: Alignment.center,
                clipBehavior: Clip.antiAlias,
                child: _image == null
                    ? const Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(Icons.add_photo_alternate_rounded, size: 36, color: kGold),
                          SizedBox(height: 8),
                          Text('Tambah foto barang', style: TextStyle(color: kInk, fontWeight: FontWeight.w800, fontSize: 13)),
                          SizedBox(height: 3),
                          Text('Maks. 400 KB · JPEG/PNG', style: TextStyle(color: kMuted, fontSize: 10.5)),
                        ],
                      )
                    : Stack(
                        fit: StackFit.expand,
                        children: [
                          DataImage(image: _image, expand: true, radius: 18),
                          const Positioned(
                            right: 8,
                            bottom: 8,
                            child: DecoratedBox(
                              decoration: BoxDecoration(color: Colors.black87, borderRadius: BorderRadius.all(Radius.circular(999))),
                              child: Padding(padding: EdgeInsets.symmetric(horizontal: 10, vertical: 5), child: Text('Ganti foto', style: TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.w800))),
                            ),
                          ),
                        ],
                      ),
              ),
            ),
          ),
          const SizedBox(height: 16),
          _label('NAMA BARANG'),
          TextField(controller: _name, style: const TextStyle(color: kInk), decoration: const InputDecoration(hintText: 'Contoh: Sepeda lipat 20 inch')),
          const SizedBox(height: 14),
          _label('KONDISI'),
          Wrap(
            spacing: 8,
            children: [
              for (final c in _conditions)
                _chip(c, _condition == c, () => setState(() => _condition = c)),
            ],
          ),
          const SizedBox(height: 14),
          _label('HARGA'),
          TextField(
            controller: _price,
            enabled: !_gratis,
            keyboardType: TextInputType.number,
            style: const TextStyle(color: kInk),
            decoration: const InputDecoration(hintText: 'Contoh: 150000', prefixText: 'Rp ', prefixStyle: TextStyle(color: kGold, fontWeight: FontWeight.w800)),
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            value: _gratis,
            onChanged: (v) => setState(() => _gratis = v),
            activeThumbColor: kGold,
            title: const Text('Gratis / donasi', style: TextStyle(color: kInk, fontWeight: FontWeight.w700, fontSize: 12.5)),
            subtitle: const Text('Centang kalau barang tidak dijual', style: TextStyle(color: kMuted, fontSize: 10.5)),
          ),
          const SizedBox(height: 6),
          _label('KATEGORI'),
          TextField(controller: _category, style: const TextStyle(color: kInk), decoration: const InputDecoration(hintText: 'Contoh: Elektronik')),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [for (final c in _suggested) _chip(c, _category.text == c, () => setState(() => _category.text = c))],
          ),
          const SizedBox(height: 14),
          _label('CATATAN (OPSIONAL)'),
          TextField(controller: _notes, maxLines: 3, style: const TextStyle(color: kInk), decoration: const InputDecoration(hintText: 'Cacat kecil, kelengkapan, lokasi ambil…')),
          const SizedBox(height: 16),
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(14), border: Border.all(color: kLine)),
            child: const Row(
              children: [
                Icon(Icons.verified_user_outlined, size: 20, color: kGold),
                SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Pengajuan akan diperiksa Ratu Semut sebelum tampil di katalog. Barang yang lolos bisa dibeli atau di-gratis oleh semut lain.',
                    style: TextStyle(color: kMuted, fontSize: 10.5, height: 1.4),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),
          SizedBox(
            height: 50,
            child: FilledButton(
              onPressed: _submitting ? null : _submit,
              style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg, shape: const StadiumBorder()),
              child: _submitting
                  ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2.4, color: kBg))
                  : const Text('Ajukan Barang Bekas', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 14)),
            ),
          ),
        ],
      );

  Widget _label(String text) => Padding(
        padding: const EdgeInsets.only(bottom: 7),
        child: Text(text, style: const TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
      );

  // ───────────────────────── Pengajuan Saya ─────────────────────────

  Widget _mineTab() {
    if (_loadingMine) {
      return const Center(child: CircularProgressIndicator(color: kGold));
    }
    if (_errorMine != null) {
      return SingleChildScrollView(child: _empty(Icons.cloud_off_rounded, _errorMine!, 'Coba lagi', _loadMine));
    }
    if (_mine.isEmpty) {
      return SingleChildScrollView(
        child: _empty(Icons.description_outlined, 'Belum ada pengajuan barang bekas.', 'Jual barang pertama', () async {
          setState(() => _tab.index = 1);
        }),
      );
    }
    return RefreshIndicator(
      color: kGold,
      onRefresh: _loadMine,
      child: ListView.builder(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 28),
        itemCount: _mine.length,
        itemBuilder: (context, index) {
          final s = _mine[index];
          final color = _statusColor(s.status);
          return Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: Padding(
              padding: const EdgeInsets.all(10),
              child: Row(
                children: [
                  ClipRRect(borderRadius: BorderRadius.circular(10), child: SizedBox(width: 54, height: 54, child: DataImage(image: s.image, expand: true, radius: 10))),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(s.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: kInk, fontWeight: FontWeight.w800, fontSize: 12.5)),
                        const SizedBox(height: 3),
                        Text(s.price > 0 ? rupiah(s.price) : 'Gratis', style: const TextStyle(color: kGold, fontWeight: FontWeight.w800, fontSize: 11.5)),
                        if (s.rejectionReason.isNotEmpty)
                          Padding(
                            padding: const EdgeInsets.only(top: 3),
                            child: Text(s.rejectionReason, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: Color(0xFFF87171), fontSize: 9.5)),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
                    decoration: BoxDecoration(color: color.withValues(alpha: 0.16), borderRadius: BorderRadius.circular(999)),
                    child: Text(_statusLabel(s.status), style: TextStyle(color: color, fontSize: 9.5, fontWeight: FontWeight.w900)),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  static Color _statusColor(String status) => switch (status) {
        'published' => const Color(0xFF34D399),
        'rejected' => const Color(0xFFF87171),
        _ => kGold,
      };

  static String _statusLabel(String status) => switch (status) {
        'published' => 'TERBIT',
        'rejected' => 'DITOLAK',
        _ => 'MENUNGGU',
      };
}
