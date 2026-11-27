import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api_client.dart';
import '../theme.dart';
import 'login_screen.dart';

/// Pendaftaran akun LokalMart: jadi member di koloni yang dipilih.
/// Setelah sukses, PIN 6 digit dikirim via Telegram; login memakai nomor
/// telepon + PIN (password portal tidak dipakai).
class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _phoneController = TextEditingController();
  bool _busy = false;
  bool _agreed = false;
  String? _error;

  List<({String code, String name})> _kolonis = const [];
  String? _koloniCode;
  bool _loadingKolonis = true;

  @override
  void initState() {
    super.initState();
    _loadKolonis();
  }

  Future<void> _loadKolonis() async {
    final api = context.read<ApiClient>();
    final kolonis = await api.fetchJoinableKolonis();
    if (!mounted) return;
    setState(() {
      _kolonis = kolonis;
      _koloniCode = kolonis.isEmpty ? null : kolonis.first.code;
      _loadingKolonis = false;
    });
  }

  @override
  void dispose() {
    _nameController.dispose();
    _phoneController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    if (!_agreed) {
      setState(() => _error = 'Centang persetujuan dulu ya.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final error = await api.register(
      displayName: _nameController.text,
      phone: _phoneController.text,
      koloniCode: _koloniCode ?? '',
    );
    if (!mounted) return;
    if (error != null) {
      setState(() {
        _error = error;
        _busy = false;
      });
      return;
    }
    // Sukses → beri tahu customer cara menerima PIN (Telegram), lalu arahkan
    // ke layar login (login = nomor telepon, password = PIN 6 digit).
    final registered = api.lastRegistered;
    await _showActivationAndGoLogin(registered?.portalLogin ?? '', pinChannel: registered?.pinChannel ?? 'pending', telegramLinkUrl: registered?.telegramLinkUrl ?? '');
  }

  Future<void> _showActivationAndGoLogin(String portalLogin, {required String pinChannel, required String telegramLinkUrl}) async {
    if (!mounted) return;
    final phone = _phoneController.text.trim();
    final login = portalLogin.isNotEmpty ? portalLogin : phone;

    final Widget pinBlock;
    if (pinChannel == 'telegram') {
      pinBlock = Row(
        children: [
          const Icon(Icons.telegram, color: Color(0xFF29A9EA), size: 22),
          const SizedBox(width: 8),
          const Expanded(
            child: Text('PIN 6 digit sudah dikirim lewat Telegram (LokalMart Bot).', style: TextStyle(color: kInk, fontSize: 12.5, fontWeight: FontWeight.w700)),
          ),
        ],
      );
    } else if (pinChannel == 'pending' && telegramLinkUrl.isNotEmpty) {
      pinBlock = Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(Icons.telegram, color: Color(0xFF29A9EA), size: 22),
              const SizedBox(width: 8),
              const Expanded(
                child: Text('Langkah terakhir: terima PIN di Telegram', style: TextStyle(color: kInk, fontSize: 12.5, fontWeight: FontWeight.w700)),
              ),
            ],
          ),
          const SizedBox(height: 8),
          const Text('Tekan tombol di bawah → bot LokalMart terbuka → tekan START. PIN 6 digit langsung terkirim ke chat Anda.', style: TextStyle(color: kMuted, fontSize: 11.5, height: 1.4)),
          const SizedBox(height: 10),
          SizedBox(
            width: double.infinity,
            child: FilledButton.icon(
              onPressed: () => _openTelegram(telegramLinkUrl),
              icon: const Icon(Icons.send_rounded, size: 16),
              label: const Text('Buka Telegram & START'),
              style: FilledButton.styleFrom(backgroundColor: const Color(0xFF29A9EA), foregroundColor: Colors.white),
            ),
          ),
        ],
      );
    } else {
      pinBlock = const Text('Akun dibuat. Kode reset PIN dikirim lewat email (bila diisi saat daftar) — buka /namlah/pin/reset. Atau hubungkan Telegram dari /namlah/telegram/link lalu ketik /pin.', style: TextStyle(color: kMuted, fontSize: 11.5, height: 1.4));
    }

    await showDialog<void>(
      context: context,
      barrierDismissible: false,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Akun LokalMart aktif', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            pinBlock,
            const SizedBox(height: 12),
            _CredentialRow(label: 'Login (No. WhatsApp)', value: login),
            const SizedBox(height: 12),
            const Text('Login memakai nomor telepon Anda dan PIN 6 digit dari Telegram. Lupa PIN? Ketik /pin di bot LokalMart kapan pun.', style: TextStyle(color: kMuted, fontSize: 11.5, height: 1.4)),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Clipboard.setData(ClipboardData(text: login)),
            child: const Text('Salin login', style: TextStyle(color: kMuted)),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(ctx),
            style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg),
            child: const Text('Masuk sekarang'),
          ),
        ],
      ),
    );
    if (!mounted) return;
    Navigator.of(context).pushAndRemoveUntil(
      MaterialPageRoute(builder: (_) => LoginScreen(initialLogin: login)),
      (route) => false,
    );
  }

  Future<void> _openTelegram(String url) async {
    final messenger = ScaffoldMessenger.of(context);
    var opened = false;
    try {
      final uri = Uri.parse(url);
      opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    } catch (_) {
      opened = false;
    }
    if (opened || !mounted) return;
    await Clipboard.setData(ClipboardData(text: url));
    if (!mounted) return;
    messenger.showSnackBar(const SnackBar(content: Text('Tidak bisa membuka Telegram — tautan disalin ke clipboard. Tempel di browser.')));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      appBar: AppBar(
        backgroundColor: kBg,
        foregroundColor: kInk,
        elevation: 0,
        title: const Text('Buat Akun LokalMart', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w700, fontSize: 17)),
      ),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Form(
                key: _formKey,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Text(
                      'Daftar gratis, langsung bisa belanja produk lokal resmi. Setelah daftar, PIN 6 digit dikirim via Telegram — login memakai nomor telepon Anda.',
                      style: TextStyle(color: kMuted, fontSize: 12, height: 1.4),
                    ),
                    const SizedBox(height: 16),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(18),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            TextFormField(
                              controller: _nameController,
                              textCapitalization: TextCapitalization.words,
                              decoration: const InputDecoration(labelText: 'Nama lengkap', prefixIcon: Icon(Icons.person_outline_rounded)),
                              validator: (value) {
                                final text = (value ?? '').trim();
                                if (text.length < 2) return 'Isi nama lengkap Anda.';
                                return null;
                              },
                            ),
                            const SizedBox(height: 12),
                            TextFormField(
                              controller: _phoneController,
                              keyboardType: TextInputType.phone,
                              decoration: const InputDecoration(labelText: 'Nomor WhatsApp', prefixIcon: Icon(Icons.phone_android_rounded)),
                              validator: (value) {
                                final digits = (value ?? '').replaceAll(RegExp(r'\D'), '');
                                if (digits.length < 8) return 'Nomor WhatsApp minimal 8 digit.';
                                return null;
                              },
                            ),
                            const SizedBox(height: 12),
                            _loadingKolonis
                                ? InputDecorator(
                                    decoration: const InputDecoration(labelText: 'Koloni', prefixIcon: Icon(Icons.groups_outlined), hintText: 'Memuat daftar koloni…'),
                                    child: const SizedBox(height: 22),
                                  )
                                : DropdownButtonFormField<String>(
                                    initialValue: _koloniCode,
                                    isExpanded: true,
                                    items: [
                                      for (final koloni in _kolonis)
                                        DropdownMenuItem<String>(value: koloni.code, child: Text(koloni.name, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13))),
                                    ],
                                    onChanged: (value) => setState(() => _koloniCode = value),
                                    decoration: const InputDecoration(labelText: 'Koloni', prefixIcon: Icon(Icons.groups_outlined)),
                                    validator: (value) => value == null ? 'Pilih koloni.' : null,
                                  ),
                            const SizedBox(height: 12),
                            Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                SizedBox(
                                  width: 24,
                                  height: 24,
                                  child: Checkbox(
                                    value: _agreed,
                                    activeColor: Colors.white,
                                    checkColor: kBg,
                                    side: const BorderSide(color: kMuted),
                                    onChanged: (value) => setState(() => _agreed = value ?? false),
                                  ),
                                ),
                                const SizedBox(width: 10),
                                const Expanded(
                                  child: Text(
                                    'Saya setuju data saya dipakai untuk keperluan koloni LokalMart dan pembelian di aplikasi ini.',
                                    style: TextStyle(color: kMuted, fontSize: 11.5, height: 1.4),
                                  ),
                                ),
                              ],
                            ),
                            if (_error != null) ...[
                              const SizedBox(height: 12),
                              Container(
                                padding: const EdgeInsets.all(10),
                                decoration: BoxDecoration(color: const Color(0x1FFB6F5B), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0x40FB6F5B))),
                                child: Text(_error!, style: const TextStyle(color: Color(0xFFFFB4A6), fontSize: 12, fontWeight: FontWeight.w600)),
                              ),
                            ],
                            const SizedBox(height: 16),
                            FilledButton(
                              onPressed: _busy || _loadingKolonis ? null : _submit,
                              style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg, padding: const EdgeInsets.symmetric(vertical: 15)),
                              child: _busy
                                  ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2.4, color: Colors.black))
                                  : const Text('DAFTAR', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 15, letterSpacing: 1.4)),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _CredentialRow extends StatelessWidget {
  final String label;
  final String value;

  const _CredentialRow({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(color: kSurface3, borderRadius: BorderRadius.circular(10), border: Border.all(color: kLine)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: const TextStyle(color: kMuted, fontSize: 10, fontWeight: FontWeight.w700, letterSpacing: 0.6)),
          const SizedBox(height: 2),
          SelectableText(value, style: const TextStyle(color: kInk, fontSize: 12.5, fontWeight: FontWeight.w700)),
        ],
      ),
    );
  }
}
