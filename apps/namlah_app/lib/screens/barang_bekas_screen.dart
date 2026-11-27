import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';
import '../widgets/empty_state.dart';
import '../widgets/friendly_error.dart';
import '../widgets/product_image.dart';

/// Barang Bekas — semut bisa menjual, menggratiskan, atau meminjamkan barang bekas yang masih
/// layak pakai (dengan jaminan/biaya & batas waktu), lalu Ratu memvalidasi sebelum terbit.
class BarangBekasScreen extends StatefulWidget {
  const BarangBekasScreen({super.key});

  @override
  State<BarangBekasScreen> createState() => _BarangBekasScreenState();
}

class _BarangBekasScreenState extends State<BarangBekasScreen> with SingleTickerProviderStateMixin {
  late final TabController _tab;
  final _banner = BannerCollapseController();

  // --- form
  final _name = TextEditingController();
  final _price = TextEditingController();
  final _deposit = TextEditingController(text: '0');
  final _category = TextEditingController();
  final _notes = TextEditingController();
  String _condition = 'Baik';
  String? _imageDataUri;
  String _tawaran = 'jual'; // jual | gratis | pinjam
  DateTime? _dueDate;
  bool _submitting = false;

  // --- katalog bekas
  List<NamlahProduct> _bekas = const [];
  bool _loadingBekas = true;
  String? _bekasError;

  // --- riwayat submission saya
  List<ProductSubmission> _mine = const [];
  bool _loadingMine = true;
  String? _mineError;

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 3, vsync: this);
    _loadMine();
    _loadBekas();
  }

  @override
  void dispose() {
    _banner.dispose();
    _tab.dispose();
    _name.dispose();
    _price.dispose();
    _deposit.dispose();
    _category.dispose();
    _notes.dispose();
    super.dispose();
  }

  Future<void> _loadMine() async {
    setState(() {
      _loadingMine = true;
      _mineError = null;
    });
    try {
      final mine = await context.read<ApiClient>().fetchMySubmissions();
      if (!mounted) return;
      setState(() {
        _mine = mine.where((s) => s.kind == 'usedgoods').toList();
        _loadingMine = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _mine = const [];
        _loadingMine = false;
        _mineError = friendlyError(e);
      });
    }
  }

  Future<void> _loadBekas() async {
    setState(() {
      _loadingBekas = true;
      _bekasError = null;
    });
    try {
      final api = context.read<ApiClient>();
      final all = await api.fetchCatalog();
      if (!mounted) return;
      setState(() {
        _bekas = all.where((p) => p.kind == 'usedgoods').toList();
        _loadingBekas = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _bekas = const [];
        _loadingBekas = false;
        _bekasError = friendlyError(e);
      });
    }
  }

  Future<void> _pickPhoto() async {
    try {
      final picker = ImagePicker();
      final file = await picker.pickImage(source: ImageSource.gallery, maxWidth: 1024, maxHeight: 1024, imageQuality: 70);
      if (file == null) return;
      final bytes = await file.readAsBytes();
      if (bytes.lengthInBytes > 400 * 1024) {
        if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Foto terlalu besar — pilih foto lain (maks. 400 KB).')));
        return;
      }
      setState(() => _imageDataUri = 'data:image/jpeg;base64,${base64Encode(bytes)}');
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Gagal memilih foto — coba lagi.')));
    }
  }

  String get _dueDateLabel => _dueDate == null
      ? 'Otomatis (ikut lama pinjam default koloni)'
      : '${_dueDate!.year.toString().padLeft(4, '0')}-${_dueDate!.month.toString().padLeft(2, '0')}-${_dueDate!.day.toString().padLeft(2, '0')}';

  Future<void> _pickDueDate() async {
    final now = DateTime.now();
    final picked = await showDatePicker(
      context: context,
      initialDate: _dueDate ?? now.add(const Duration(days: 7)),
      firstDate: now,
      lastDate: now.add(const Duration(days: 365)),
      helpText: 'Pilih batas waktu kembali',
    );
    if (picked != null && mounted) setState(() => _dueDate = picked);
  }

  Future<void> _submit() async {
    final name = _name.text.trim();
    if (name.length < 2) {
      _snack('Nama barang minimal 2 karakter.');
      return;
    }
    double price = 0;
    if (_tawaran == 'jual') {
      price = double.tryParse(_price.text.trim().replaceAll(RegExp(r'[^0-9]'), '')) ?? -1;
      if (price < 0) {
        _snack('Harga wajib angka ≥ 0.');
        return;
      }
    }
    double deposit = 0;
    if (_tawaran == 'pinjam') {
      deposit = double.tryParse(_deposit.text.trim().replaceAll(RegExp(r'[^0-9]'), '')) ?? -1;
      if (deposit < 0) {
        _snack('Jaminan/biaya pinjam wajib angka ≥ 0. Isi 0 untuk tanpa biaya.');
        return;
      }
    }
    setState(() => _submitting = true);
    final result = await context.read<ApiClient>().submitUsedGoods(
          name: name,
          price: price,
          tawaran: _tawaran,
          deposit: deposit,
          dueDate: _tawaran == 'pinjam' && _dueDate != null ? _dueDateLabel : null,
          condition: _condition,
          category: _category.text.trim(),
          notes: _notes.text.trim(),
          image: _imageDataUri,
        );
    if (!mounted) return;
    setState(() => _submitting = false);
    if (result.ok) {
      _snack('Terkirim ke antrean Ratu${result.id != null ? ' (#${result.id})' : ''}. Menunggu validasi sebelum diterbitkan.');
      _name.clear();
      _price.clear();
      _deposit.text = '0';
      _category.clear();
      _notes.clear();
      _imageDataUri = null;
      _tawaran = 'jual';
      _dueDate = null;
      setState(() => _tab.index = 2);
      await _loadMine();
    } else {
      _snack(result.error ?? 'Gagal mengajukan. Coba lagi.');
    }
  }

  void _snack(String message) => ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));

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
                pageTitle: 'Barang Bekas',
                onBack: () => Navigator.of(context).maybePop(),
                trailing: [
                  HeroIconButton(
                    icon: Icons.refresh_rounded,
                    onTap: () async {
                      if (_tab.index == 0) {
                        await _loadBekas();
                      } else if (_tab.index == 2) {
                        await _loadMine();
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
                    tabs: const [Tab(text: 'Bekas'), Tab(text: 'Jual / Gratis / Pinjam'), Tab(text: 'Saya')],
                  ),
                ),
              ),
              Expanded(
                child: TabBarView(
                  controller: _tab,
                  children: [_buildBekas(), _buildForm(), _buildMine()],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildForm() {
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 30),
      children: [
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(color: const Color(0xFFFFF6DC), borderRadius: BorderRadius.circular(14), border: Border.all(color: const Color(0xFFE8D9A0))),
          child: const Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(Icons.info_outline_rounded, size: 16, color: Color(0xFFB58B2A)),
              SizedBox(width: 8),
              Expanded(child: Text('Pilih koin barang: Dijual (harga > 0), Gratis (diberikan), atau Dipinjamkan (wajib kembali). Untuk pinjam, isi jaminan/biaya (0 = tanpa biaya) dan batas waktu kembalinya. Ratu memvalidasi sebelum barang muncul di katalog.', style: TextStyle(fontSize: 11, color: Color(0xFF6B5B1E), height: 1.4))),
            ],
          ),
        ),
        const SizedBox(height: 14),
        Center(
          child: InkWell(
            onTap: _pickPhoto,
            borderRadius: BorderRadius.circular(18),
            child: Container(
              width: 180,
              height: 180,
              alignment: Alignment.center,
              decoration: BoxDecoration(
                color: kCream,
                borderRadius: BorderRadius.circular(18),
                border: Border.all(color: kInk, width: 1.6),
              ),
              child: _imageDataUri != null
                  ? ClipRRect(
                      borderRadius: BorderRadius.circular(16),
                      child: Image.memory(base64Decode(_imageDataUri!.split(',').last), width: 176, height: 176, fit: BoxFit.cover),
                    )
                  : Column(
                      mainAxisSize: MainAxisSize.min,
                      children: const [
                        Icon(Icons.add_a_photo_rounded, size: 36, color: kMuted),
                        SizedBox(height: 6),
                        Text('Tambah foto barang', style: TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
                      ],
                    ),
            ),
          ),
        ),
        const SizedBox(height: 14),
        TextField(
          controller: _name,
          decoration: const InputDecoration(labelText: 'Nama barang *', hintText: 'mis. Sepeda lipat bekas'),
          textInputAction: TextInputAction.next,
        ),
        const SizedBox(height: 10),
        TextField(
          controller: _category,
          decoration: const InputDecoration(labelText: 'Kategori', hintText: 'mis. Elektronik / Rumah Tangga / Fashion'),
          textInputAction: TextInputAction.next,
        ),
        const SizedBox(height: 10),
        // Kondisi dropdown
        DropdownButtonFormField<String>(
          initialValue: _condition,
          decoration: const InputDecoration(labelText: 'Kondisi'),
          items: const [
            DropdownMenuItem(value: 'Seperti Baru', child: Text('Seperti Baru')),
            DropdownMenuItem(value: 'Baik', child: Text('Baik')),
            DropdownMenuItem(value: 'Agak Butuh Perbaikan', child: Text('Agak Butuh Perbaikan')),
            DropdownMenuItem(value: 'Rusak', child: Text('Rusak / tidak bisa dipakai')),
          ],
          onChanged: (v) => setState(() => _condition = v ?? 'Baik'),
        ),
        const SizedBox(height: 10),
        // Koin barang bekas: jual / gratis / pinjam
        DropdownButtonFormField<String>(
          initialValue: _tawaran,
          decoration: const InputDecoration(labelText: 'Tawaran barang *'),
          items: const [
            DropdownMenuItem(value: 'jual', child: Text('Dijual')),
            DropdownMenuItem(value: 'gratis', child: Text('Diberikan Gratis')),
            DropdownMenuItem(value: 'pinjam', child: Text('Dipinjamkan (wajib kembali)')),
          ],
          onChanged: (v) => setState(() => _tawaran = v ?? 'jual'),
        ),
        if (_tawaran == 'jual') ...[
          const SizedBox(height: 10),
          TextField(
            controller: _price,
            decoration: const InputDecoration(labelText: 'Harga jual (Rp) *', prefixText: 'Rp '),
            keyboardType: TextInputType.number,
            textInputAction: TextInputAction.next,
          ),
        ],
        if (_tawaran == 'pinjam') ...[
          const SizedBox(height: 10),
          TextField(
            controller: _deposit,
            decoration: const InputDecoration(
              labelText: 'Jaminan / biaya pinjam (Rp)',
              prefixText: 'Rp ',
              helperText: 'Isi 0 untuk pinjam tanpa biaya. Jaminan dikembalikan saat barang kembali.',
            ),
            keyboardType: TextInputType.number,
            textInputAction: TextInputAction.next,
          ),
          const SizedBox(height: 10),
          InkWell(
            onTap: _pickDueDate,
            borderRadius: BorderRadius.circular(14),
            child: InputDecorator(
              decoration: const InputDecoration(
                labelText: 'Batas waktu kembali',
                helperText: 'Kosongkan untuk memakai lama pinjam default koloni.',
              ),
              child: Row(
                children: [
                  const Icon(Icons.calendar_today_rounded, size: 18, color: kMuted),
                  const SizedBox(width: 8),
                  Expanded(child: Text(_dueDateLabel, style: const TextStyle(fontSize: 12.5, color: kInk))),
                  if (_dueDate != null)
                    IconButton(
                      icon: const Icon(Icons.close_rounded, size: 18),
                      tooltip: 'Hapus tanggal',
                      onPressed: () => setState(() => _dueDate = null),
                    ),
                ],
              ),
            ),
          ),
        ],
        const SizedBox(height: 10),
        TextField(
          controller: _notes,
          decoration: const InputDecoration(labelText: 'Deskripsi / catatan', hintText: 'kondisi, panjang/lebar, alasan jual/gratis, dsb.', alignLabelWithHint: true),
          maxLines: 3,
        ),
        const SizedBox(height: 16),
        FilledButton.icon(
          onPressed: _submitting ? null : _submit,
          style: FilledButton.styleFrom(backgroundColor: kGreen, padding: const EdgeInsets.symmetric(vertical: 14)),
          icon: _submitting
              ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
              : const Icon(Icons.send_rounded, size: 18),
          label: Text("Kirim untuk Divalidasi (${_tawaran == 'gratis' ? 'Gratis' : _tawaran == 'pinjam' ? 'Dipinjamkan' : 'Dijual'})", style: const TextStyle(fontWeight: FontWeight.w800)),
        ),
      ],
    );
  }

  Widget _buildMine() {
    if (_loadingMine) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_mineError != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            const Icon(Icons.wifi_off_rounded, size: 40, color: kMuted),
            const SizedBox(height: 10),
            Text(_mineError!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted)),
            const SizedBox(height: 10),
            OutlinedButton(onPressed: _loadMine, child: const Text('Coba lagi')),
          ]),
        ),
      );
    }
    if (_mine.isEmpty) {
      return const Padding(
        padding: EdgeInsets.only(top: 40),
        child: EmptyState(icon: '📦', title: 'Belum ada barang diajukan', description: 'Barang bekas yang Anda jual, gratis, atau pinjamkan akan tampil di sini setelah dikirim.'),
      );
    }
    return RefreshIndicator(
      onRefresh: _loadMine,
      color: kGreen,
      child: ListView.separated(
        padding: const EdgeInsets.fromLTRB(12, 12, 12, 24),
        itemCount: _mine.length,
        separatorBuilder: (_, __) => const SizedBox(height: 8),
        itemBuilder: (context, i) {
          final s = _mine[i];
          final (label, color) = switch (s.status) {
            'pending' => ('Menunggu Validasi', const Color(0xFFB58B2A)),
            'approved' || 'published' => ('Terbit', kGreen),
            'rejected' => ('Ditolak', const Color(0xFFB3372A)),
            _ => (s.status, kMuted),
          };
          final tawaran = switch (s.tawaran) {
            'gratis' => 'GRATIS',
            'pinjam' => 'DIPINJAMKAN',
            _ => 'DIJUAL',
          };
          final biaya = s.tawaran == 'pinjam'
              ? (s.pinjamDeposit > 0 ? 'Jaminan ${rupiah(s.pinjamDeposit)}' : 'Tanpa biaya')
              : (s.tawaran == 'gratis' ? 'GRATIS' : rupiah(s.price));
          final batasWaktu = s.pinjamDueDate != null && s.pinjamDueDate!.isNotEmpty
              ? ' · kembali ${s.pinjamDueDate}'
              : '';
          return Card(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Row(
                children: [
                  Container(
                    width: 64,
                    height: 64,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE4E8DE))),
                    child: s.image != null && s.image!.isNotEmpty
                        ? ClipRRect(
                            borderRadius: BorderRadius.circular(10),
                            child: Image.memory(base64Decode(s.image!.split(',').last), width: 64, height: 64, fit: BoxFit.cover),
                          )
                        : const Icon(Icons.inventory_2_rounded, size: 30, color: kMuted),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(s.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, color: kInk, height: 1.3)),
                        if (s.storeName.isNotEmpty) Text(s.storeName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10.5, color: kMuted)),
                        const SizedBox(height: 2),
                        Text('$tawaran · $biaya$batasWaktu · ${timeAgo(s.createdAt)}', style: const TextStyle(fontSize: 10.5, color: kMuted, fontWeight: FontWeight.w700)),
                        if (s.status == 'rejected' && s.rejectionReason.isNotEmpty)
                          Text('Alasan ditolak: ${s.rejectionReason}', maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, color: Color(0xFFB3372A))),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                    decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(999)),
                    child: Text(label, style: const TextStyle(color: Colors.white, fontSize: 9.5, fontWeight: FontWeight.w800)),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildBekas() {
    if (_loadingBekas) return const Center(child: CircularProgressIndicator(color: kGreen));
    if (_bekasError != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            const Icon(Icons.wifi_off_rounded, size: 40, color: kMuted),
            const SizedBox(height: 10),
            Text(_bekasError!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 12, color: kMuted)),
            const SizedBox(height: 10),
            OutlinedButton(onPressed: _loadBekas, child: const Text('Coba lagi')),
          ]),
        ),
      );
    }
    if (_bekas.isEmpty) {
      return const Padding(
        padding: EdgeInsets.only(top: 40),
        child: EmptyState(icon: '📦', title: 'Belum ada barang bekas', description: 'Barang bekas yang sudah divalidasi Ratu akan tampil di sini.'),
      );
    }
    return RefreshIndicator(
      onRefresh: _loadBekas,
      color: kGreen,
      child: GridView.builder(
        padding: const EdgeInsets.fromLTRB(12, 12, 12, 24),
        gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(crossAxisCount: 2, crossAxisSpacing: 10, mainAxisSpacing: 10, childAspectRatio: 0.95),
        itemCount: _bekas.length,
        itemBuilder: (context, i) {
          final p = _bekas[i];
          return Card(
            clipBehavior: Clip.antiAlias,
            child: InkWell(
              onTap: () => _showBekasDetail(context, p),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  ProductImage(image: p.image, height: 88, width: double.infinity),
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.fromLTRB(9, 8, 9, 8),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(p.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, height: 1.25, color: kInk)),
                          const SizedBox(height: 2),
                          Text(p.storeName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, color: kMuted)),
                          const Spacer(),
                          Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                decoration: const BoxDecoration(color: kGold, borderRadius: BorderRadius.all(Radius.circular(7))),
                                child: Text('BEKAS', style: const TextStyle(fontSize: 8, fontWeight: FontWeight.w900, color: kDeep, letterSpacing: 0.6)),
                              ),
                              const SizedBox(width: 4),
                              if (p.price == 0)
                                const Text('GRATIS', style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w900, color: Color(0xFFB58B2A)))
                              else
                                Text(rupiah(p.price), style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w900, color: kGreen)),
                            ],
                          ),
                        ],
                      ),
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

  void _showBekasDetail(BuildContext context, NamlahProduct p) {
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: kCream,
      showDragHandle: true,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(22))),
      builder: (context) => SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(18, 12, 18, 18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ProductImage(image: p.image, height: 180, width: double.infinity, borderRadius: BorderRadius.circular(16)),
              const SizedBox(height: 14),
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: const BoxDecoration(color: kGold, borderRadius: BorderRadius.all(Radius.circular(7))),
                    child: const Text('BARANG BEKAS', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w900, color: kDeep, letterSpacing: 0.7)),
                  ),
                  const SizedBox(width: 8),
                  if (p.price == 0)
                    const Text('GRATIS', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900, color: Color(0xFFB58B2A)))
                  else
                    Text(rupiah(p.price), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w900, color: kGreen)),
                ],
              ),
              const SizedBox(height: 10),
              Text(p.name, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: kDeep)),
              const SizedBox(height: 4),
              Text('Toko: ${p.storeName}', style: const TextStyle(fontSize: 12, color: kMuted)),
              if (p.category.isNotEmpty) Text('Kategori: ${p.category}', style: const TextStyle(fontSize: 12, color: kMuted)),
              const SizedBox(height: 10),
              const Text('Barang bekas dijual/diberikan oleh semut, bukan toko. Kondisi sesuai foto & deskripsi.', style: TextStyle(fontSize: 10, color: kMuted, height: 1.5)),
            ],
          ),
        ),
      ),
    );
  }
}
