import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart';

class TambahProdukScreen extends StatefulWidget {
  const TambahProdukScreen({super.key});

  @override
  State<TambahProdukScreen> createState() => _TambahProdukScreenState();
}

class _TambahProdukScreenState extends State<TambahProdukScreen> {
  final _formKey = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _price = TextEditingController();
  String? _photoBase64;
  String _uom = 'PCS';
  String _category = 'Makanan & Minuman';
  bool _sellOnLokalmart = true;
  bool _saving = false;
  String? _error;

  static const _uoms = ['PCS', 'PACK', 'DUS', 'KG', 'GRAM', 'LITER', 'ML', 'BOTOL', 'KALENG'];
  static const _categories = [
    'Makanan & Minuman',
    'Elektronik & Alat Rumah Tangga',
    'Rumah & Dekorasi',
    'Kesehatan & Kecantikan',
    'Pakaian & Mode',
    'Jasa & Layanan',
    'Lainnya',
  ];

  @override
  void dispose() {
    _name.dispose();
    _price.dispose();
    super.dispose();
  }

  Future<void> _pickPhoto(ImageSource source) async {
    try {
      final picker = ImagePicker();
      final file = await picker.pickImage(source: source, maxWidth: 1280, imageQuality: 82);
      if (file == null) return;
      final bytes = await file.readAsBytes();
      if (!mounted) return;
      setState(() => _photoBase64 = 'data:image/jpeg;base64,${base64Encode(bytes)}');
    } catch (e) {
      debugPrint('TambahProdukScreen: gagal memilih foto: $e');
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Gagal memilih foto — coba lagi.')));
    }
  }

  double _parsePrice(String raw) {
    final digits = raw.replaceAll(RegExp(r'[^0-9]'), '');
    return digits.isEmpty ? 0 : double.parse(digits);
  }

  Future<void> _save() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() {
      _saving = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final error = await api.createProduct(
      name: _name.text.trim(),
      price: _parsePrice(_price.text),
      uom: _uom,
      category: _category,
      sellOnLokalmart: _sellOnLokalmart,
      imageBase64: _photoBase64,
    );
    if (!mounted) return;
    setState(() => _saving = false);
    if (error == null) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Produk tersimpan.'), duration: Duration(seconds: 2)));
      Navigator.of(context).pop();
    } else {
      setState(() => _error = error);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Tambah Produk', style: TextStyle(fontFamily: kFontDisplay, color: kInk))),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 14, 16, 24),
        children: [
          Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text('FOTO PRODUK', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
                const SizedBox(height: 8),
                Row(
                  children: [
                    DataImage(image: _photoBase64, size: 92, radius: 16, expand: false),
                    const SizedBox(width: 10),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        FilledButton.tonalIcon(
                          onPressed: () => _pickPhoto(ImageSource.camera),
                          icon: const Icon(Icons.camera_alt_outlined, size: 18),
                          label: const Text('Kamera'),
                        ),
                        const SizedBox(height: 6),
                        FilledButton.tonalIcon(
                          onPressed: () => _pickPhoto(ImageSource.gallery),
                          icon: const Icon(Icons.photo_library_outlined, size: 18),
                          label: const Text('Galeri'),
                        ),
                      ],
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                TextFormField(
                  controller: _name,
                  decoration: const InputDecoration(labelText: 'Nama produk', prefixIcon: Icon(Icons.inventory_2_outlined, color: kMuted)),
                  validator: (value) => (value == null || value.trim().length < 3) ? 'Nama minimal 3 karakter.' : null,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _price,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(labelText: 'Harga (Rp)', prefixIcon: Icon(Icons.sell_outlined, color: kMuted), hintText: 'Contoh: 25000'),
                  validator: (value) => (value == null || _parsePrice(value) <= 0) ? 'Isi harga yang valid.' : null,
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        initialValue: _uom,
                        decoration: const InputDecoration(labelText: 'Satuan', prefixIcon: Icon(Icons.straighten_outlined, color: kMuted)),
                        items: [for (final uom in _uoms) DropdownMenuItem(value: uom, child: Text(uom))],
                        onChanged: (value) => setState(() => _uom = value ?? 'PCS'),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        initialValue: _category,
                        decoration: const InputDecoration(labelText: 'Kategori', prefixIcon: Icon(Icons.category_outlined, color: kMuted)),
                        items: [for (final cat in _categories) DropdownMenuItem(value: cat, child: Text(cat, overflow: TextOverflow.ellipsis))],
                        onChanged: (value) => setState(() => _category = value ?? 'Lainnya'),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                const Text('TAMPILAN', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
                const SizedBox(height: 8),
                Card(
                  child: Column(
                    children: [
                      SwitchListTile(
                        value: _sellOnLokalmart,
                        activeThumbColor: kAccent,
                        onChanged: (value) => setState(() => _sellOnLokalmart = value),
                        title: const Text('Dijual di LokalMart', style: TextStyle(fontWeight: FontWeight.w800, color: kInk)),
                        subtitle: const Text('Produk muncul di aplikasi LokalMart & Kasir untuk dibeli.', style: TextStyle(fontSize: 11, color: kMuted)),
                      ),
                      const Divider(height: 1, indent: 56),
                      SwitchListTile(
                        value: !_sellOnLokalmart,
                        activeThumbColor: kGold,
                        onChanged: (value) => setState(() => _sellOnLokalmart = !value),
                        title: const Text('Hanya Data di Peta', style: TextStyle(fontWeight: FontWeight.w800, color: kInk)),
                        subtitle: const Text('Produk tampil di peta toko tapi tidak bisa dibeli.', style: TextStyle(fontSize: 11, color: kMuted)),
                      ),
                    ],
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
                const SizedBox(height: 16),
                FilledButton(
                  onPressed: _saving ? null : _save,
                  style: FilledButton.styleFrom(backgroundColor: kAccent, foregroundColor: kBg, padding: const EdgeInsets.symmetric(vertical: 15)),
                  child: _saving
                      ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2.4, color: Colors.black))
                      : const Text('SIMPAN PRODUK', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, letterSpacing: 1.5)),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
