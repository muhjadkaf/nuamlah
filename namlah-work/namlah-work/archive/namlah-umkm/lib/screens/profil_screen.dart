import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';

class ProfilScreen extends StatefulWidget {
  const ProfilScreen({super.key});

  @override
  State<ProfilScreen> createState() => _ProfilScreenState();
}

class _ProfilScreenState extends State<ProfilScreen> {
  final _name = TextEditingController();
  final _phone = TextEditingController();
  final _street = TextEditingController();
  final _hours = TextEditingController();
  final _description = TextEditingController();
  String? _photoBase64;
  bool _loading = true;
  bool _saving = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _name.dispose();
    _phone.dispose();
    _street.dispose();
    _hours.dispose();
    _description.dispose();
    super.dispose();
  }

  Uint8List? _decodeDataUri(String? uri) {
    if (uri == null) return null;
    final idx = uri.indexOf('base64,');
    if (idx < 0) return null;
    try {
      return base64Decode(uri.substring(idx + 7));
    } catch (e) {
      debugPrint('ProfilScreen: data URI gagal didekode: $e');
      return null;
    }
  }

  Future<bool> _load() async {
    final api = context.read<ApiClient>();
    try {
      final store = await api.fetchStore(force: true);
      if (!mounted) return false;
      _name.text = store?.name ?? '';
      _phone.text = store?.phone ?? '';
      _street.text = store?.street ?? '';
      _hours.text = store?.openHours ?? '';
      _description.text = store?.storeDescription ?? '';
      setState(() {
        _loading = false;
        _error = null;
      });
      return true;
    } catch (e) {
      if (!mounted) return false;
      setState(() {
        _loading = false;
        _error = e.toString().replaceFirst('Exception: ', '');
      });
      return false;
    }
  }

  Future<void> _pickPhoto(ImageSource source) async {
    try {
      final picker = ImagePicker();
      final file = await picker.pickImage(source: source, maxWidth: 1280, imageQuality: 82);
      if (file == null) return;
      final bytes = await file.readAsBytes();
      debugPrint('ProfilScreen: foto dipilih ${bytes.lengthInBytes} bytes');
      if (!mounted) return;
      setState(() => _photoBase64 = 'data:image/jpeg;base64,${base64Encode(bytes)}');
    } catch (e) {
      debugPrint('ProfilScreen: gagal memilih foto: $e');
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Gagal memilih foto — coba lagi.')));
    }
  }

  Future<void> _choosePhotoSource() async {
    final source = await showModalBottomSheet<ImageSource>(
      context: context,
      backgroundColor: kSurface2,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(18))),
      builder: (ctx) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Padding(padding: EdgeInsets.only(top: 14), child: Text('Ganti foto toko', style: TextStyle(fontWeight: FontWeight.w800, color: kInk))),
            ListTile(leading: const Icon(Icons.camera_alt_outlined, color: kMuted), title: const Text('Kamera'), onTap: () => Navigator.pop(ctx, ImageSource.camera)),
            ListTile(leading: const Icon(Icons.photo_library_outlined, color: kMuted), title: const Text('Galeri'), onTap: () => Navigator.pop(ctx, ImageSource.gallery)),
            const SizedBox(height: 8),
          ],
        ),
      ),
    );
    if (source != null) await _pickPhoto(source);
  }

  Future<void> _save() async {
    if (_saving) return;
    setState(() {
      _saving = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final error = await api.updateStore(
      name: _name.text.trim(),
      phone: _phone.text.trim(),
      street: _street.text.trim(),
      openHours: _hours.text.trim(),
      storeDescription: _description.text.trim(),
      imageBase64: _photoBase64,
    );
    if (!mounted) return;
    setState(() => _saving = false);
    if (error == null) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Profil toko tersimpan.'), duration: Duration(seconds: 2)));
      final ok = await _load();
      // Baru buang foto yang di-upload setelah reload berhasil — jangan sampai hilang diam-diam.
      if (mounted && ok) setState(() => _photoBase64 = null);
      if (mounted && !ok) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Tersimpan, tapi gagal memuat ulang — foto lama mungkin masih tampil.')));
    } else {
      setState(() => _error = error);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator(color: kAccent));
    if (_error != null && _name.text.isEmpty) {
      return Center(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          const Icon(Icons.cloud_off_rounded, size: 46, color: kFaint),
          const SizedBox(height: 10),
          Padding(padding: const EdgeInsets.symmetric(horizontal: 36), child: Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted))),
          const SizedBox(height: 12),
          FilledButton(onPressed: _load, style: FilledButton.styleFrom(backgroundColor: kAccent, foregroundColor: kBg), child: const Text('Muat ulang')),
        ]),
      );
    }

    final storeImage = _photoBase64 != null ? _decodeDataUri(_photoBase64) : _decodeDataUri(context.read<ApiClient>().store?.image);

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 30),
      children: [
        Center(
          child: GestureDetector(
            onTap: _choosePhotoSource,
            child: Stack(
              alignment: Alignment.bottomRight,
              children: [
                CircleAvatar(
                  radius: 52,
                  backgroundColor: kSurface2,
                  backgroundImage: storeImage != null ? MemoryImage(storeImage) : null,
                  child: storeImage == null ? const Icon(Icons.storefront_rounded, size: 44, color: kFaint) : null,
                ),
                Container(
                  width: 36,
                  height: 36,
                  decoration: BoxDecoration(color: kAccent, shape: BoxShape.circle, border: Border.all(color: kBg, width: 3)),
                  child: const Icon(Icons.camera_alt_rounded, size: 18, color: kBg),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 6),
        Center(
          child: TextButton.icon(
            onPressed: _choosePhotoSource,
            icon: const Icon(Icons.photo_library_outlined, size: 18, color: kMuted),
            label: const Text('Ganti foto toko', style: TextStyle(color: kMuted, fontWeight: FontWeight.w600)),
          ),
        ),
        const SizedBox(height: 8),
        const Text('NAMA TOKO', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
        const SizedBox(height: 6),
        TextField(controller: _name, decoration: const InputDecoration(labelText: 'Nama toko Anda', prefixIcon: Icon(Icons.storefront_outlined, color: kMuted))),
        const SizedBox(height: 12),
        const Text('NOMOR TELEPON', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
        const SizedBox(height: 6),
        TextField(controller: _phone, keyboardType: TextInputType.phone, decoration: const InputDecoration(labelText: '08xxxxxxxxxx', prefixIcon: Icon(Icons.phone_outlined, color: kMuted))),
        const SizedBox(height: 12),
        const Text('ALAMAT', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
        const SizedBox(height: 6),
        TextField(controller: _street, maxLines: 2, decoration: const InputDecoration(labelText: 'Alamat lengkap toko', prefixIcon: Icon(Icons.place_outlined, color: kMuted))),
        const SizedBox(height: 12),
        const Text('JAM BUKA', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
        const SizedBox(height: 6),
        TextField(controller: _hours, decoration: const InputDecoration(labelText: 'Contoh: Setiap hari 08.00–21.00', prefixIcon: Icon(Icons.schedule_outlined, color: kMuted))),
        const SizedBox(height: 12),
        const Text('DESKRIPSI TOKO', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
        const SizedBox(height: 6),
        TextField(controller: _description, maxLines: 4, decoration: const InputDecoration(labelText: 'Ceritakan sedikit tentang toko Anda', prefixIcon: Icon(Icons.notes_rounded, color: kMuted))),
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
              : const Text('SIMPAN PROFIL', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, letterSpacing: 1.5)),
        ),
      ],
    );
  }
}
