import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';

/// Buat Koloni Baru — pengajuan menunggu validasi admin Namlah
/// (`POST /api/koloni/create`, ADR-002 D5).
class CreateKoloniScreen extends StatefulWidget {
  /// Dipakai dropdown koloni: setelah berhasil, pop dengan `koloniCode` agar
  /// langsung terpilih di form asal (tanpa mengganti sesi login).
  final bool selectionMode;

  const CreateKoloniScreen({super.key, this.selectionMode = false});

  @override
  State<CreateKoloniScreen> createState() => _CreateKoloniScreenState();
}

class _CreateKoloniScreenState extends State<CreateKoloniScreen> {
  final _banner = BannerCollapseController();
  final _formKey = GlobalKey<FormState>();
  final _founder = TextEditingController();
  final _phone = TextEditingController();
  final _koloni = TextEditingController();
  final _kecamatan = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _banner.dispose();
    _founder.dispose();
    _phone.dispose();
    _koloni.dispose();
    _kecamatan.dispose();
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final result = await api.createKoloni(
      founderName: _founder.text.trim(),
      founderPhone: _phone.text.trim(),
      koloniName: _koloni.text.trim(),
      kecamatan: _kecamatan.text.trim(),
      password: _password.text,
      founderEmail: _email.text.trim().isEmpty ? null : _email.text.trim(),
    );
    if (!mounted) return;
    if (!result.ok) {
      setState(() {
        _error = result.error ?? 'Pengajuan koloni gagal.';
        _busy = false;
      });
      return;
    }

    final code = (result.koloniCode ?? '').trim();
    final status = (result.status ?? '').trim().toLowerCase();
    final pending = result.approvalRequired || status == 'pending';
    final message = pending
        ? (result.message?.trim().isNotEmpty ?? false
            ? result.message!.trim()
            : 'Pengajuan koloni ${_koloni.text.trim()} berhasil. Admin Namlah akan memvalidasi; akses Ratu aktif setelah persetujuan.')
        : 'Pengajuan koloni ${_koloni.text.trim()} berhasil.';

    if (widget.selectionMode) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
        Navigator.of(context).pop(code.isEmpty ? null : code);
      }
      return;
    }

    // Tidak ada auto-login: membership masih pending dan group founder = member.
    setState(() => _busy = false);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
    await Navigator.of(context).maybePop();
  }

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Buat Koloni Baru',
            onBack: () => Navigator.of(context).maybePop(),
          ),
          Expanded(
            child: Scaffold(
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 18, 16, 24),
        children: [
          const Text('Buat koloni baru', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900, color: kDeep)),
          const Text('Langkah 1 dari 1 · menunggu validasi admin Namlah. Akses Ratu aktif setelah persetujuan.', style: TextStyle(fontSize: 11, color: kMuted)),
          const SizedBox(height: 16),
          Form(
            key: _formKey,
            child: Column(
              children: [
                TextFormField(
                  controller: _founder,
                  decoration: const InputDecoration(labelText: 'Nama founder (calon Ratu)'),
                  validator: (v) => (v == null || v.trim().length < 2) ? 'Isi nama founder.' : null,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _phone,
                  keyboardType: TextInputType.phone,
                  decoration: const InputDecoration(labelText: 'Nomor WhatsApp founder'),
                  validator: (v) => (v ?? '').replaceAll(RegExp(r'\D'), '').length < 8 ? 'Nomor WA tidak valid.' : null,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _koloni,
                  decoration: const InputDecoration(labelText: 'Nama koloni'),
                  validator: (v) => (v == null || v.trim().length < 3) ? 'Nama koloni minimal 3 karakter.' : null,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _kecamatan,
                  decoration: const InputDecoration(labelText: 'Kecamatan / wilayah'),
                  validator: (v) => (v == null || v.trim().length < 3) ? 'Isi kecamatan.' : null,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _email,
                  keyboardType: TextInputType.emailAddress,
                  decoration: const InputDecoration(labelText: 'Email founder (opsional)'),
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _password,
                  obscureText: true,
                  decoration: const InputDecoration(labelText: 'Password Portal Odoo (minimal 8)'),
                  validator: (v) => ((v ?? '').length < 8) ? 'Password minimal 8 karakter.' : null,
                ),
              ],
            ),
          ),
          if (_error != null) ...[
            const SizedBox(height: 12),
            Text(_error!, style: const TextStyle(color: Color(0xFFB3372A), fontWeight: FontWeight.w700)),
          ],
          const SizedBox(height: 18),
          FilledButton.icon(
            onPressed: _busy ? null : _submit,
            style: FilledButton.styleFrom(backgroundColor: kGreen, minimumSize: const Size.fromHeight(50)),
            icon: _busy ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2.2, color: Colors.white)) : const Icon(Icons.flag_outlined),
            label: Text(_busy ? 'Mengajukan…' : 'Ajukan Koloni →', style: const TextStyle(fontWeight: FontWeight.w800)),
          ),
        ],
      ),
            ),
          ),
        ],
      ),
    );
  }
}
