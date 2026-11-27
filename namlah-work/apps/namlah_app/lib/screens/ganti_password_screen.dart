import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../saved_accounts.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';

/// Ganti password akun (login portal Odoo).
class GantiPasswordScreen extends StatefulWidget {
  const GantiPasswordScreen({super.key});

  @override
  State<GantiPasswordScreen> createState() => _GantiPasswordScreenState();
}

class _GantiPasswordScreenState extends State<GantiPasswordScreen> {
  final _banner = BannerCollapseController();
  final _formKey = GlobalKey<FormState>();
  final _current = TextEditingController();
  final _baru = TextEditingController();
  final _konfirmasi = TextEditingController();
  bool _obscureCurrent = true;
  bool _obscureBaru = true;
  bool _obscureKonfirmasi = true;
  bool _saving = false;
  String? _error;

  @override
  void dispose() {
    _banner.dispose();
    _current.dispose();
    _baru.dispose();
    _konfirmasi.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() {
      _saving = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final error = await api.changePassword(currentPassword: _current.text, newPassword: _baru.text);
    if (!mounted) return;
    if (error == null) {
      // Jaga akun tersimpan tetap valid setelah password diganti.
      // Ganti password mengubah password di Odoo — sinkronkan ke Keystore.
      final currentLogin = context.read<ApiClient>().identity?.login?.trim();
      if (currentLogin != null && currentLogin.isNotEmpty) {
        await const SavedAccountsService().updatePasswordFor(currentLogin, _baru.text);
      }
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Password berhasil diganti.')));
      Navigator.of(context).pop();
      return;
    }
    setState(() {
      _saving = false;
      _error = error;
    });
  }

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Ganti Password',
            onBack: () => Navigator.of(context).maybePop(),
          ),
          Expanded(
            child: Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(18, 20, 18, 28),
          child: Form(
            key: _formKey,
            child: Card(
              child: Padding(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Text('Masukkan password saat ini, lalu pilih password baru (minimal 8 karakter).', style: TextStyle(color: kMuted, fontSize: 12.5, height: 1.45)),
                    const SizedBox(height: 16),
                    TextFormField(
                      controller: _current,
                      obscureText: _obscureCurrent,
                      textInputAction: TextInputAction.next,
                      decoration: InputDecoration(
                        labelText: 'Password saat ini',
                        prefixIcon: const Icon(Icons.lock_outline_rounded, color: kGreen),
                        suffixIcon: IconButton(
                          icon: Icon(_obscureCurrent ? Icons.visibility_off_outlined : Icons.visibility_outlined, color: kMuted),
                          onPressed: () => setState(() => _obscureCurrent = !_obscureCurrent),
                        ),
                      ),
                      validator: (value) => (value ?? '').isEmpty ? 'Isi password saat ini.' : null,
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _baru,
                      obscureText: _obscureBaru,
                      textInputAction: TextInputAction.next,
                      decoration: InputDecoration(
                        labelText: 'Password baru',
                        prefixIcon: const Icon(Icons.lock_rounded, color: kGreen),
                        suffixIcon: IconButton(
                          icon: Icon(_obscureBaru ? Icons.visibility_off_outlined : Icons.visibility_outlined, color: kMuted),
                          onPressed: () => setState(() => _obscureBaru = !_obscureBaru),
                        ),
                      ),
                      validator: (value) {
                        final text = value ?? '';
                        if (text.length < 8) return 'Password baru minimal 8 karakter.';
                        if (text == _current.text) return 'Password baru harus berbeda dari yang lama.';
                        return null;
                      },
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _konfirmasi,
                      obscureText: _obscureKonfirmasi,
                      textInputAction: TextInputAction.done,
                      onFieldSubmitted: (_) => _save(),
                      decoration: InputDecoration(
                        labelText: 'Konfirmasi password baru',
                        prefixIcon: const Icon(Icons.lock_reset_rounded, color: kGreen),
                        suffixIcon: IconButton(
                          icon: Icon(_obscureKonfirmasi ? Icons.visibility_off_outlined : Icons.visibility_outlined, color: kMuted),
                          onPressed: () => setState(() => _obscureKonfirmasi = !_obscureKonfirmasi),
                        ),
                      ),
                      validator: (value) => (value ?? '') != _baru.text ? 'Konfirmasi password berbeda.' : null,
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 12),
                      Container(
                        padding: const EdgeInsets.all(10),
                        decoration: BoxDecoration(color: const Color(0x14B3372A), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0x55B3372A))),
                        child: Text(_error!, style: const TextStyle(color: Color(0xFFB3372A), fontSize: 12.5, fontWeight: FontWeight.w700)),
                      ),
                    ],
                    const SizedBox(height: 16),
                    ElevatedButton(
                      onPressed: _saving ? null : _save,
                      child: _saving
                          ? const SizedBox(height: 18, width: 18, child: CircularProgressIndicator(strokeWidth: 2.2, color: Colors.white))
                          : const Text('SIMPAN PASSWORD'),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
            ),
          ),
        ],
      ),
    );
  }
}
