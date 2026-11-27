import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../home_shell_scope.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';
import '../widgets/product_image.dart';

/// Edit Profil — mirror Figma `Akun · Edit Profil` + kontrak `GET/PATCH /api/account/profile`.
class EditProfilScreen extends StatefulWidget {
  const EditProfilScreen({super.key});

  @override
  State<EditProfilScreen> createState() => _EditProfilScreenState();
}

class _EditProfilScreenState extends State<EditProfilScreen> {
  final _name = TextEditingController();
  final _sapaan = TextEditingController();
  final _phone = TextEditingController();
  final _email = TextEditingController();
  final _banner = BannerCollapseController();
  bool _loading = true;
  bool _saving = false;
  bool _loadFailed = false;
  String? _error;
  String? _imageDataUri;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _banner.dispose();
    _name.dispose();
    _sapaan.dispose();
    _phone.dispose();
    _email.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final api = context.read<ApiClient>();
    final profile = await api.fetchProfile();
    if (!mounted) return;
    setState(() {
      _loading = false;
      _loadFailed = profile == null;
      if (profile != null) {
        _name.text = profile.displayName;
        _sapaan.text = profile.namaSapaan;
        _phone.text = profile.phone;
        _imageDataUri = profile.image;
        _error = null;
      } else {
        _error = 'Profil gagal dimuat — periksa jaringan Anda, lalu coba lagi.';
      }
      _email.text = api.identity?.login ?? '';
    });
  }

  Future<void> _pickPhoto() async {
    try {
      final picker = ImagePicker();
      final file = await picker.pickImage(
        source: ImageSource.gallery,
        maxWidth: 1024,
        maxHeight: 1024,
        imageQuality: 70,
      );
      if (file == null) return;
      final bytes = await file.readAsBytes();
      if (bytes.lengthInBytes > 400 * 1024) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text(
                'Foto terlalu besar — pilih foto lain (maks. 400 KB).',
              ),
            ),
          );
        }
        return;
      }
      setState(
        () => _imageDataUri = 'data:image/jpeg;base64,${base64Encode(bytes)}',
      );
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Gagal memilih foto — coba lagi.')),
      );
    }
  }

  Future<void> _save() async {
    if (_loadFailed) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Profil belum termuat — muat ulang dulu sebelum menyimpan.',
          ),
        ),
      );
      return;
    }
    if (_name.text.trim().length < 2) {
      setState(() => _error = 'Nama lengkap minimal 2 karakter.');
      return;
    }
    final api = context.read<ApiClient>();
    setState(() {
      _saving = true;
      _error = null;
    });
    final result = await api.updateProfile(
      displayName: _name.text.trim(),
      namaSapaan: _sapaan.text.trim(),
      phone: _phone.text.trim(),
      image: _imageDataUri,
    );
    if (!mounted) return;
    if (result.ok) {
      await api.checkSession();
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Perubahan tersimpan.')));
      Navigator.of(context).pop();
    } else {
      setState(() {
        _error = result.error ?? 'Perubahan gagal disimpan.';
        _saving = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final identity = api.identity;
    final imageBytes = decodeDataUri(_imageDataUri);

    return Scaffold(
      backgroundColor: kCream,
      body: NotificationListener<ScrollNotification>(
        onNotification: _banner.handleScroll,
        child: Column(
          children: [
            AppHeroBanner(
              controller: _banner,
              pageTitle: 'Edit Profil',
              onBack: () => Navigator.of(context).maybePop(),
              trailing: [
                HeroIconButton(
                  icon: Icons.person_rounded,
                  onTap: () {
                    try {
                      HomeShellScope.of(context).onOpenAkun();
                    } catch (_) {}
                    Navigator.of(context).pop();
                  },
                  tooltip: 'Akun',
                ),
              ],
            ),
            Expanded(
              child: _loading
                  ? const Center(
                      child: CircularProgressIndicator(color: kGreen),
                    )
                  : _loadFailed
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(28),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Icon(
                              Icons.cloud_off_rounded,
                              size: 40,
                              color: kMuted,
                            ),
                            const SizedBox(height: 14),
                            Text(
                              _error ?? 'Profil gagal dimuat.',
                              textAlign: TextAlign.center,
                              style: const TextStyle(
                                color: kMuted,
                                fontSize: 13,
                                height: 1.4,
                              ),
                            ),
                            const SizedBox(height: 16),
                            FilledButton.icon(
                              onPressed: () {
                                setState(() => _loading = true);
                                _load();
                              },
                              icon: const Icon(Icons.refresh_rounded),
                              label: const Text('Coba lagi'),
                            ),
                          ],
                        ),
                      ),
                    )
                  : ListView(
                      padding: const EdgeInsets.fromLTRB(16, 18, 16, 24),
                      children: [
                        Row(
                          children: [
                            CircleAvatar(
                              radius: 43,
                              backgroundColor: kGreen,
                              child: imageBytes != null
                                  ? ClipOval(
                                      child: Image.memory(
                                        imageBytes,
                                        width: 86,
                                        height: 86,
                                        fit: BoxFit.cover,
                                        gaplessPlayback: true,
                                      ),
                                    )
                                  : Text(
                                      initialsOf(
                                        _name.text.isNotEmpty
                                            ? _name.text
                                            : (identity?.name ?? 'S'),
                                      ),
                                      style: const TextStyle(
                                        color: Colors.white,
                                        fontWeight: FontWeight.w900,
                                        fontSize: 30,
                                      ),
                                    ),
                            ),
                            const SizedBox(width: 14),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    identity?.name ?? 'Semut Koloni',
                                    style: const TextStyle(
                                      fontSize: 17,
                                      fontWeight: FontWeight.w900,
                                      color: kDeep,
                                    ),
                                  ),
                                  Text(
                                    identity?.semutId ?? '',
                                    style: const TextStyle(
                                      fontSize: 11,
                                      fontWeight: FontWeight.w700,
                                      color: kMuted,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        SizedBox(
                          height: 38,
                          child: OutlinedButton.icon(
                            onPressed: _pickPhoto,
                            icon: const Icon(
                              Icons.camera_alt_outlined,
                              size: 16,
                            ),
                            label: const Text(
                              'Ganti Foto',
                              style: TextStyle(fontWeight: FontWeight.w800),
                            ),
                            style: OutlinedButton.styleFrom(
                              foregroundColor: kDeep,
                              backgroundColor: kGold,
                              side: BorderSide.none,
                              shape: const StadiumBorder(),
                            ),
                          ),
                        ),
                        const SizedBox(height: 18),
                        const Text(
                          'Nama lengkap',
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            color: kMuted,
                          ),
                        ),
                        TextField(
                          controller: _name,
                          decoration: const InputDecoration(
                            hintText: 'Nama lengkap',
                          ),
                        ),
                        const SizedBox(height: 14),
                        const Text(
                          'Nama sapaan',
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            color: kMuted,
                          ),
                        ),
                        TextField(
                          controller: _sapaan,
                          decoration: const InputDecoration(
                            hintText: 'Kamu ingin dipanggil apa?',
                          ),
                        ),
                        const SizedBox(height: 14),
                        const Text(
                          'Email',
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            color: kMuted,
                          ),
                        ),
                        TextField(
                          controller: _email,
                          enabled: false,
                          decoration: const InputDecoration(
                            hintText: 'Email',
                            filled: true,
                            suffixIcon: Icon(Icons.lock_outline, size: 15),
                          ),
                        ),
                        const SizedBox(height: 14),
                        const Text(
                          'Nomor HP / WhatsApp',
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w700,
                            color: kMuted,
                          ),
                        ),
                        TextField(
                          controller: _phone,
                          keyboardType: TextInputType.phone,
                          decoration: const InputDecoration(hintText: '+62…'),
                        ),
                        if (_error != null) ...[
                          const SizedBox(height: 10),
                          Text(
                            _error!,
                            style: const TextStyle(
                              color: Color(0xFFB3372A),
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                        ],
                        const SizedBox(height: 18),
                        FilledButton.icon(
                          onPressed: _saving ? null : _save,
                          style: FilledButton.styleFrom(
                            backgroundColor: kGreen,
                            minimumSize: const Size.fromHeight(50),
                          ),
                          icon: _saving
                              ? const SizedBox(
                                  width: 18,
                                  height: 18,
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2.2,
                                    color: Colors.white,
                                  ),
                                )
                              : const Icon(Icons.check_circle_outline_rounded),
                          label: const Text(
                            'Simpan Perubahan',
                            style: TextStyle(fontWeight: FontWeight.w800),
                          ),
                        ),
                        const SizedBox(height: 30),
                        const Text(
                          'Data disimpan di Odoo melalui Namlah Superapp.',
                          textAlign: TextAlign.center,
                          style: TextStyle(fontSize: 11, color: kMuted),
                        ),
                      ],
                    ),
            ),
          ],
        ),
      ),
    );
  }
}
