import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../services/qr_exporter.dart';
import '../theme.dart';

/// Form tambah/edit QR Namlah — dipakai layar Manajemen QR (Admin Institute).
class QrFormScreen extends StatefulWidget {
  const QrFormScreen({super.key, this.existing});

  /// Item QR dari API (Map) untuk mode edit; null = mode tambah.
  final Map<String, dynamic>? existing;

  @override
  State<QrFormScreen> createState() => _QrFormScreenState();
}

class _QrFormScreenState extends State<QrFormScreen> {
  final _name = TextEditingController();
  final _title = TextEditingController();
  final _body = TextEditingController();
  final _ctaLabel = TextEditingController();
  final _ctaUrl = TextEditingController();
  final _productQuery = TextEditingController();

  Timer? _debounce;
  Timer? _previewDebounce;
  Future<Uint8List?>? _previewFuture;

  String _kind = 'product';
  String _status = 'active';
  int? _categoryId;
  int? _productId;
  String? _productName;
  Uint8List? _imageBytes;
  bool _imageCleared = false;

  bool _saving = false;
  bool _productSearching = false;
  List<CatalogProduct> _productHits = const [];

  List<Map<String, dynamic>> _categories = const [];
  bool _loadingCategories = true;

  bool get _isEdit => widget.existing != null;

  @override
  void initState() {
    super.initState();
    final e = widget.existing;
    if (e != null) {
      _name.text = (e['name'] as String?) ?? '';
      _title.text = (e['title'] as String?) ?? '';
      _body.text = (e['body'] as String?) ?? '';
      _ctaLabel.text = (e['ctaLabel'] as String?) ?? '';
      _ctaUrl.text = (e['ctaUrl'] as String?) ?? '';
      _kind = (e['kind'] as String?) ?? 'product';
      _status = (e['status'] as String?) ?? 'active';
      _categoryId = (e['categoryId'] as num?)?.toInt();
      final pid = (e['productId'] as num?)?.toInt() ?? 0;
      _productId = pid > 0 ? pid : null;
      _productName = (e['productName'] as String?)?.trim().isNotEmpty == true ? e['productName'] as String : null;
    }
    _name.addListener(_schedulePreview);
    _title.addListener(_schedulePreview);
    _loadCategories();
    _schedulePreview();
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _previewDebounce?.cancel();
    _name.dispose();
    _title.dispose();
    _body.dispose();
    _ctaLabel.dispose();
    _ctaUrl.dispose();
    _productQuery.dispose();
    super.dispose();
  }

  Future<void> _loadCategories() async {
    try {
      final items = await context.read<ApiClient>().fetchQrCategories();
      if (mounted) setState(() => _categories = items);
    } catch (_) {
      if (mounted) setState(() => _categories = const []);
    } finally {
      if (mounted) setState(() => _loadingCategories = false);
    }
  }

  String _effectiveLabel() {
    final t = _title.text.trim();
    if (t.isNotEmpty) return t;
    final p = (_productName ?? '').trim();
    if (p.isNotEmpty) return p;
    final n = _name.text.trim();
    return n.isNotEmpty ? n : 'NAMLAH';
  }

  void _schedulePreview() {
    _previewDebounce?.cancel();
    _previewDebounce = Timer(const Duration(milliseconds: 320), () {
      if (!mounted) return;
      final code = (widget.existing?['code'] as String?) ?? 'kodeunik';
      final data = (widget.existing?['url'] as String?) ?? 'https://namlah.lokal.or.id/q/$code';
      setState(() {
        _previewFuture = renderQrCardPng(QrCardSpec(data: data, label: _effectiveLabel(), code: code));
      });
    });
  }

  // -------------------------------------------- product search (opsional)
  void _onProductQueryChanged(String value) {
    _debounce?.cancel();
    final q = value.trim();
    if (q.length < 2) {
      setState(() => _productHits = const []);
      return;
    }
    _debounce = Timer(const Duration(milliseconds: 380), () async {
      setState(() => _productSearching = true);
      try {
        final page = await context.read<ApiClient>().fetchCatalogPage(query: q, limit: 6);
        if (mounted) setState(() => _productHits = page.products);
      } catch (_) {
        if (mounted) setState(() => _productHits = const []);
      } finally {
        if (mounted) setState(() => _productSearching = false);
      }
    });
  }

  // ----------------------------------------------------------------- image
  Future<void> _pickImage() async {
    final picker = ImagePicker();
    final picked = await picker.pickImage(source: ImageSource.gallery, maxWidth: 1024, maxHeight: 1024, imageQuality: 82);
    if (picked == null) return;
    final bytes = await picked.readAsBytes();
    if (!mounted) return;
    setState(() {
      _imageBytes = bytes;
      _imageCleared = false;
    });
  }

  void _clearImage() {
    setState(() {
      _imageBytes = null;
      _imageCleared = true;
    });
  }

  // ------------------------------------------------------------------ save
  Future<void> _save() async {
    final name = _name.text.trim();
    if (name.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Nama QR wajib diisi.')));
      return;
    }
    final ctaUrl = _ctaUrl.text.trim();
    if (ctaUrl.isNotEmpty && !ctaUrl.startsWith('http://') && !ctaUrl.startsWith('https://')) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('URL tombol harus diawali http:// atau https://')));
      return;
    }
    setState(() => _saving = true);
    final api = context.read<ApiClient>();

    final body = <String, dynamic>{
      'name': name,
      'kind': _kind,
      'status': _status,
      'categoryId': _categoryId ?? 0,
      'title': _title.text.trim(),
      'body': _body.text.trim(),
      'ctaLabel': _ctaLabel.text.trim(),
      'ctaUrl': ctaUrl,
      'productId': _productId ?? 0,
    };
    if (_imageBytes != null) {
      body['image'] = 'data:image/jpeg;base64,${base64Encode(_imageBytes!)}';
    } else if (_imageCleared) {
      body['image'] = '';
    }

    try {
      if (_isEdit) {
        await api.updateQrCode((widget.existing!['id'] as num).toInt(), body);
      } else {
        await api.createQrCode(body);
      }
      if (!mounted) return;
      Navigator.of(context).pop(true);
    } catch (e) {
      if (!mounted) return;
      setState(() => _saving = false);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))));
    }
  }

  // ---------------------------------------------------------------- widgets
  @override
  Widget build(BuildContext context) {
    final saving = _saving;
    return Scaffold(
      backgroundColor: kCream,
      appBar: AppBar(
        backgroundColor: kDeep,
        foregroundColor: kCream,
        title: Text(_isEdit ? 'Edit QR' : 'Tambah QR', style: const TextStyle(fontWeight: FontWeight.w900)),
        actions: [
          if (saving)
            const Padding(padding: EdgeInsets.all(16), child: SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: kCream))),
        ],
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
          child: SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              onPressed: saving ? null : _save,
              style: FilledButton.styleFrom(backgroundColor: kDeep, foregroundColor: kCream, padding: const EdgeInsets.symmetric(vertical: 14), shape: const StadiumBorder()),
              icon: const Icon(Icons.save_rounded),
              label: Text(_isEdit ? 'Simpan Perubahan' : 'Buat QR', style: const TextStyle(fontWeight: FontWeight.w900, letterSpacing: .4)),
            ),
          ),
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // ------------------------------------------------ preview QR
          Center(
            child: Container(
              width: 240,
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(24),
                boxShadow: const [BoxShadow(color: Color(0x330C2F21), blurRadius: 22, offset: Offset(0, 10))],
              ),
              clipBehavior: Clip.antiAlias,
              child: FutureBuilder<Uint8List?>(
                future: _previewFuture,
                builder: (context, snap) {
                  final bytes = snap.data;
                  return AspectRatio(
                    aspectRatio: kQrCardAspect,
                    child: bytes == null
                        ? Container(color: Colors.white, alignment: Alignment.center, child: const SizedBox(width: 26, height: 26, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen)))
                        : Image.memory(bytes, fit: BoxFit.cover, gaplessPlayback: true),
                  );
                },
              ),
            ),
          ),
          const SizedBox(height: 6),
          const Center(child: Text('Pratinjau kartu QR (sesuai hasil export)', style: TextStyle(fontSize: 10, color: kMuted, fontWeight: FontWeight.w700))),
          const SizedBox(height: 18),

          _sectionLabel('DATA QR'),
          _field('Nama / label default', _name, hint: 'mis. Kopi Selasih 250g', required: true),
          const SizedBox(height: 12),
          const Text('Jenis', style: TextStyle(fontWeight: FontWeight.w800, color: kInk)),
          const SizedBox(height: 6),
          _kindSelector(),
          const SizedBox(height: 12),
          _categoryPicker(),
          const SizedBox(height: 12),
          _statusSwitch(),

          if (_kind == 'product') ...[
            const SizedBox(height: 18),
            _sectionLabel('TAUTAN PRODUK (OPSIONAL)'),
            _productPicker(),
          ],

          const SizedBox(height: 18),
          _sectionLabel('KONTEN LANDING'),
          _field('Judul di bawah QR & landing', _title, hint: 'Kosongkan = nama produk / nama aktivitas'),
          const SizedBox(height: 12),
          _field('Deskripsi', _body, hint: 'Ceritakan singkat produk/aktivitas ini…', maxLines: 4),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(child: _field('Teks tombol', _ctaLabel, hint: 'mis. Lihat Produk')),
              const SizedBox(width: 10),
              Expanded(flex: 2, child: _field('URL tombol', _ctaUrl, hint: 'https://…', keyboard: TextInputType.url)),
            ],
          ),

          const SizedBox(height: 18),
          _sectionLabel('GAMBAR LANDING (OPSIONAL)'),
          _imagePicker(),
          const SizedBox(height: 24),
        ],
      ),
    );
  }

  Widget _sectionLabel(String label) => Padding(
        padding: const EdgeInsets.only(bottom: 8),
        child: Row(
          children: [
            Container(width: 22, height: 3, decoration: BoxDecoration(color: kGold, borderRadius: BorderRadius.circular(3))),
            const SizedBox(width: 8),
            Text(label, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 11, color: kMuted, letterSpacing: 1.2)),
          ],
        ),
      );

  Widget _field(String label, TextEditingController controller, {String? hint, bool required = false, int maxLines = 1, TextInputType keyboard = TextInputType.text}) {
    return TextField(
      controller: controller,
      maxLines: maxLines,
      keyboardType: keyboard,
      decoration: InputDecoration(
        labelText: required ? '$label *' : label,
        hintText: hint,
        hintStyle: const TextStyle(color: Color(0xFF9AA796)),
        border: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(14))),
      ),
    );
  }

  Widget _kindSelector() {
    const kinds = [('product', 'Produk', Icons.shopping_bag_rounded), ('activity', 'Aktivitas', Icons.flag_rounded), ('custom', 'Kustom', Icons.interests_rounded)];
    return Wrap(
      spacing: 8,
      runSpacing: 8,
      children: [
        for (final (value, label, icon) in kinds)
          ChoiceChip(
            selected: _kind == value,
            avatar: Icon(icon, size: 16),
            label: Text(label),
            onSelected: (_) => setState(() {
              _kind = value;
              _schedulePreview();
            }),
          ),
      ],
    );
  }

  Widget _categoryPicker() {
    final items = [
      const DropdownMenuItem<int?>(value: null, child: Text('Tanpa kategori')),
      for (final c in _categories) DropdownMenuItem<int?>(value: (c['id'] as num).toInt(), child: Text(c['name'] as String)),
    ];
    return Row(
      children: [
        Expanded(
          child: _loadingCategories
              ? const LinearProgressIndicator(color: kGreen)
              : DropdownButtonFormField<int?>(
                  initialValue: _categoryId,
                  decoration: const InputDecoration(labelText: 'Kategori'),
                  items: items,
                  onChanged: (v) => setState(() => _categoryId = v),
                ),
        ),
        const SizedBox(width: 8),
        IconButton.filledTonal(
          tooltip: 'Tambah kategori baru',
          onPressed: _quickAddCategory,
          icon: const Icon(Icons.add_rounded),
        ),
      ],
    );
  }

  Future<void> _quickAddCategory() async {
    final controller = TextEditingController();
    final created = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Kategori Baru'),
        content: TextField(controller: controller, autofocus: true, decoration: const InputDecoration(labelText: 'Nama kategori', hintText: 'mis. Stiker Produk, Promo, Aktivitas')),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Batal')),
          FilledButton(
            onPressed: () async {
              final name = controller.text.trim();
              if (name.isEmpty) return;
              try {
                final item = await ctx.read<ApiClient>().createQrCategory({'name': name});
                if (ctx.mounted) Navigator.of(ctx).pop(item);
              } catch (e) {
                if (ctx.mounted) {
                  ScaffoldMessenger.of(ctx).showSnackBar(SnackBar(content: Text('$e'.replaceAll('Exception: ', ''))));
                }
              }
            },
            child: const Text('Buat'),
          ),
        ],
      ),
    );
    if (created != null && mounted) {
      setState(() {
        _categories = [..._categories, created];
        _categoryId = (created['id'] as num).toInt();
      });
    }
  }

  Widget _statusSwitch() {
    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: const Color(0xFFE4E8DE)),
      ),
      child: SwitchListTile(
        value: _status == 'active',
        onChanged: (v) => setState(() => _status = v ? 'active' : 'draft'),
        activeThumbColor: kGreen,
        title: const Text('QR aktif', style: TextStyle(fontWeight: FontWeight.w800, color: kInk)),
        subtitle: Text(_status == 'active' ? 'Landing /q/<kode> bisa dibuka publik' : 'Landing menampilkan halaman "belum aktif"', style: const TextStyle(fontSize: 11)),
        secondary: Icon(_status == 'active' ? Icons.public_rounded : Icons.visibility_off_rounded, color: kDeep),
      ),
    );
  }

  Widget _productPicker() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        TextField(
          controller: _productQuery,
          onChanged: _onProductQueryChanged,
          decoration: InputDecoration(
            labelText: 'Cari produk (nama / kode)',
            prefixIcon: const Icon(Icons.search_rounded),
            suffixIcon: _productSearching ? const Padding(padding: EdgeInsets.all(12), child: SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))) : null,
          ),
        ),
        if (_productId != null)
          Padding(
            padding: const EdgeInsets.only(top: 8),
            child: InputChip(
              avatar: const Icon(Icons.shopping_bag_rounded, size: 16),
              label: Text(_productName ?? 'Produk #$_productId', style: const TextStyle(fontWeight: FontWeight.w800)),
              onDeleted: () => setState(() {
                _productId = null;
                _productName = null;
              }),
            ),
          ),
        if (_productHits.isNotEmpty)
          Container(
            margin: const EdgeInsets.only(top: 8),
            decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(14), border: Border.all(color: const Color(0xFFE4E8DE))),
            constraints: const BoxConstraints(maxHeight: 220),
            child: ListView.separated(
              shrinkWrap: true,
              padding: EdgeInsets.zero,
              itemCount: _productHits.length,
              separatorBuilder: (_, __) => const Divider(height: 1),
              itemBuilder: (context, i) {
                final p = _productHits[i];
                return ListTile(
                  dense: true,
                  leading: const Icon(Icons.inventory_2_outlined, size: 20, color: kDeep),
                  title: Text(p.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
                  subtitle: Text(p.formattedPrice, style: const TextStyle(fontSize: 11, color: kMuted)),
                  onTap: () => setState(() {
                    _productId = p.odooId;
                    _productName = p.name;
                    _productHits = const [];
                    _productQuery.clear();
                    if (_title.text.trim().isEmpty) _title.text = p.name;
                    _schedulePreview();
                  }),
                );
              },
            ),
          ),
        const Padding(
          padding: EdgeInsets.only(top: 6),
          child: Text('Opsional. Jika diisi, landing menampilkan harga & foto produk ini secara otomatis.', style: TextStyle(fontSize: 10.5, color: kMuted)),
        ),
      ],
    );
  }

  Widget _imagePicker() {
    final hasExistingImage = widget.existing != null && widget.existing!['hasImage'] == true && !_imageCleared && _imageBytes == null;
    final showPreview = _imageBytes != null || hasExistingImage;
    return Row(
      children: [
        if (showPreview)
          Stack(
            children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(14),
                child: _imageBytes != null ? Image.memory(_imageBytes!, width: 84, height: 84, fit: BoxFit.cover) : Container(width: 84, height: 84, color: const Color(0xFFEAF1EA), alignment: Alignment.center, child: const Icon(Icons.image_rounded, color: kDeep)),
              ),
              Positioned(
                top: -6,
                right: -6,
                child: IconButton(
                  icon: const Icon(Icons.cancel_rounded, color: Colors.redAccent, size: 22),
                  onPressed: _clearImage,
                  tooltip: 'Hapus gambar',
                ),
              ),
            ],
          ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              OutlinedButton.icon(
                onPressed: _pickImage,
                icon: const Icon(Icons.photo_library_outlined),
                label: const Text('Pilih dari galeri'),
                style: OutlinedButton.styleFrom(shape: const StadiumBorder()),
              ),
              const SizedBox(height: 6),
              const Text('Kosongkan = pakai foto produk (bila tertaut), atau tanpa gambar.', style: TextStyle(fontSize: 10.5, color: kMuted)),
            ],
          ),
        ),
      ],
    );
  }
}
