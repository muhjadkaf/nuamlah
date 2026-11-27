import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../saved_accounts.dart';
import 'pilih_koloni_screen.dart';
import '../theme.dart';
import 'customer_shell.dart';
import 'register_screen.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, this.initialLogin});

  /// Prefill formulir login (mis. setelah pendaftaran — nomor telepon sudah diketahui).
  final String? initialLogin;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  static const _savedAccounts = SavedAccountsService();

  final _formKey = GlobalKey<FormState>();
  final _loginController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _obscure = true;
  bool _busy = false;
  bool _usePin = false;
  String? _error;
  List<SavedAccount> _saved = const [];

  @override
  void initState() {
    super.initState();
    if (widget.initialLogin != null && widget.initialLogin!.isNotEmpty) {
      _loginController.text = widget.initialLogin!;
      _usePin = true;
    }
    _detectCity();
    _loadSavedAccounts();
  }

  /// Deteksi lokasi perangkat (halaman awal) → menentukan LokalMart mana yang dipakai.
  Future<void> _detectCity() async {
    final api = context.read<ApiClient>();
    await api.loadSavedCity();
    if (!mounted) return;
    setState(() {});
    await api.detectCity();
    if (!mounted) return;
    setState(() {});
  }

  Future<void> _loadSavedAccounts() async {
    final accounts = await _savedAccounts.load();
    if (!mounted) return;
    setState(() => _saved = accounts);
  }

  @override
  void dispose() {
    _loginController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _persistAccount(String identifier, String secret, String secretType) async {
    final identity = context.read<ApiClient>().identity;
    await _savedAccounts.upsert(SavedAccount(
      identifier: identifier.trim(),
      name: identity?.name ?? identifier.trim(),
      secret: secret,
      secretType: secretType,
      semutId: identity?.semutId,
      roleCode: identity?.roleCode,
      koloniCode: identity?.koloniCode,
      savedAt: DateTime.now().millisecondsSinceEpoch,
    ));
  }

  Future<void> _goHome() async {
    if (!mounted) return;
    Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const CustomerShell()));
  }

  Future<void> _showForgotHelp() async {
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Lupa password / PIN?', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: const Text('Jika lupa password, hubungi layanan pelanggan LokalMart. Untuk PIN 6 digit, masuk memakai password portal lalu ubah PIN dari halaman Akun → PIN 6-digit.', style: TextStyle(color: kMuted, fontSize: 12.5, height: 1.4)),
        actions: [FilledButton(onPressed: () => Navigator.pop(ctx), style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: const Text('Mengerti'))],
      ),
    );
  }

  Future<void> _submit() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    final identifier = _loginController.text.trim();
    final secret = _passwordController.text;
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final error = _usePin ? await api.loginPin(identifier, secret) : await api.login(identifier, secret);
    if (!mounted) return;
    if (error == null) {
      await _persistAccount(identifier, secret, _usePin ? 'pin' : 'password');
      await _goHome();
    } else {
      setState(() {
        _error = error;
        _busy = false;
      });
    }
  }

  Future<void> _quickLogin(SavedAccount account) async {
    setState(() {
      _busy = true;
      _error = null;
      _loginController.text = account.identifier;
      _passwordController.text = account.secret;
      _usePin = account.secretType == 'pin';
    });
    final api = context.read<ApiClient>();
    final error = account.secretType == 'pin'
        ? await api.loginPin(account.identifier, account.secret)
        : await api.login(account.identifier, account.secret);
    if (!mounted) return;
    if (error == null) {
      await _persistAccount(account.identifier, account.secret, account.secretType);
      await _goHome();
    } else {
      setState(() {
        _error = error;
        _busy = false;
      });
    }
  }

  Future<void> _removeSaved(SavedAccount account) async {
    await _savedAccounts.remove(account.identifier);
    await _loadSavedAccounts();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 24, 24, 24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const SizedBox(height: 6),
                  Center(child: Image.asset('assets/icon/icon.png', width: 80, height: 80)),
                  const SizedBox(height: 12),
                  const Text(
                    'LokalMart',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontFamily: kFontDisplay, color: kInk, fontSize: 28, fontWeight: FontWeight.w700, letterSpacing: 0.5, height: 1.0),
                  ),
                  const Text(
                    'Produk lokal resmi PT LokalKaryaBakti.',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: kMuted, fontSize: 12.5, fontWeight: FontWeight.w500),
                  ),
                  const SizedBox(height: 10),
                  // Pill lokasi: ketuk = pilih koloni (bukan deteksi ulang)
                  Container(
                    decoration: BoxDecoration(color: kSurface, borderRadius: BorderRadius.circular(999), border: Border.all(color: kLine)),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        InkWell(
                          onTap: () => showKoloniPicker(context),
                          borderRadius: const BorderRadius.horizontal(left: Radius.circular(999)),
                          child: Padding(
                            padding: const EdgeInsets.fromLTRB(14, 9, 4, 9),
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                const Icon(Icons.location_on_rounded, size: 16, color: kGold),
                                const SizedBox(width: 7),
                                Flexible(
                                  child: Text(
                                    context.watch<ApiClient>().shoppingLabel,
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: const TextStyle(color: kInk, fontSize: 12, fontWeight: FontWeight.w700),
                                  ),
                                ),
                                const SizedBox(width: 6),
                                const Icon(Icons.swap_vert_rounded, size: 13, color: kMuted),
                              ],
                            ),
                          ),
                        ),
                        IconButton(
                          onPressed: _detectCity,
                          tooltip: 'Refresh GPS',
                          icon: const Icon(Icons.refresh_rounded, size: 16, color: kMuted),
                          visualDensity: VisualDensity.compact,
                        ),
                      ],
                    ),
                  ),
                  if (_saved.isNotEmpty) ...[
                    const SizedBox(height: 16),
                    const Padding(
                      padding: EdgeInsets.symmetric(horizontal: 2),
                      child: Text('AKUN TERSIMPAN', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
                    ),
                    const SizedBox(height: 8),
                    SizedBox(
                      height: 104,
                      child: ListView.separated(
                        scrollDirection: Axis.horizontal,
                        itemCount: _saved.length,
                        separatorBuilder: (_, _) => const SizedBox(width: 10),
                        itemBuilder: (context, index) {
                          final account = _saved[index];
                          return _SavedAccountTile(
                            account: account,
                            onTap: _busy ? null : () => _quickLogin(account),
                            onRemove: () => _removeSaved(account),
                          );
                        },
                      ),
                    ),
                  ],
                  const SizedBox(height: 16),
                  Container(
                    padding: const EdgeInsets.all(18),
                    decoration: BoxDecoration(color: kSurface, borderRadius: BorderRadius.circular(22), border: Border.all(color: kLine)),
                    child: Form(
                      key: _formKey,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          const Text('Masuk LokalMart', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w700, fontSize: 17, color: kInk)),
                          const SizedBox(height: 4),
                          const Text('Gunakan email, No. HP/WA, atau ID LokalMart + password (atau PIN 6-digit).', style: TextStyle(fontSize: 11.5, color: kMuted)),
                          const SizedBox(height: 16),
                          TextFormField(
                            controller: _loginController,
                            keyboardType: TextInputType.text,
                            autocorrect: false,
                            enableSuggestions: false,
                            decoration: const InputDecoration(labelText: 'Email / No. HP / ID LokalMart', prefixIcon: Icon(Icons.badge_outlined)),
                            validator: (value) => (value == null || value.trim().isEmpty) ? 'Isi identitas akun Anda.' : null,
                          ),
                          const SizedBox(height: 12),
                          TextFormField(
                            controller: _passwordController,
                            obscureText: _obscure,
                            style: TextStyle(
                              color: kInk,
                              fontFamily: _usePin ? kFontDisplay : null,
                              fontSize: _usePin ? 14 : 15,
                              letterSpacing: _usePin ? 2 : 0,
                            ),
                            cursorColor: kGold,
                            maxLength: _usePin ? 6 : null,
                            keyboardType: _usePin ? TextInputType.number : TextInputType.visiblePassword,
                            textInputAction: TextInputAction.done,
                            onFieldSubmitted: (_) => _submit(),
                            decoration: InputDecoration(
                              labelText: _usePin ? 'PIN 6 digit' : 'Password',
                              prefixIcon: Icon(_usePin ? Icons.pin_outlined : Icons.lock_outline_rounded),
                              counterText: '',
                              suffixIcon: IconButton(
                                icon: Icon(_obscure ? Icons.visibility_off_outlined : Icons.visibility_outlined),
                                onPressed: () => setState(() => _obscure = !_obscure),
                              ),
                            ),
                            validator: (value) {
                              if (value == null || value.isEmpty) return _usePin ? 'Isi PIN Anda.' : 'Isi password Anda.';
                              if (_usePin && !RegExp(r'^\d{6}$').hasMatch(value)) return 'PIN harus 6 digit angka.';
                              return null;
                            },
                          ),
                          const SizedBox(height: 6),
                          Row(
                            children: [
                              Icon(_usePin ? Icons.pin_rounded : Icons.password_rounded, size: 18, color: kMuted),
                              const SizedBox(width: 8),
                              const Text('Pakai PIN 6 angka', style: TextStyle(color: kInk, fontSize: 12.5, fontWeight: FontWeight.w700)),
                              const Spacer(),
                              Switch(
                                value: _usePin,
                                activeThumbColor: kGold,
                                onChanged: (value) => setState(() => _usePin = value),
                              ),
                            ],
                          ),
                          if (_error != null) ...[
                            const SizedBox(height: 8),
                            Container(
                              padding: const EdgeInsets.all(10),
                              decoration: BoxDecoration(color: const Color(0x1FFB6F5B), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0x40FB6F5B))),
                              child: Text(_error!, style: const TextStyle(color: Color(0xFFFFB4A6), fontSize: 12, fontWeight: FontWeight.w600)),
                            ),
                          ],
                          const SizedBox(height: 14),
                          FilledButton(
                            onPressed: _busy ? null : _submit,
                            style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg, padding: const EdgeInsets.symmetric(vertical: 15)),
                            child: _busy
                                ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2.4, color: Colors.black))
                                : const Text('MASUK', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 15, letterSpacing: 1.4)),
                          ),
                          const SizedBox(height: 12),
                          Row(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              const Text('Belum punya akun?', style: TextStyle(color: kMuted, fontSize: 12)),
                              TextButton(
                                onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const RegisterScreen())),
                                child: const Text('Daftar sekarang', style: TextStyle(color: Colors.white, fontWeight: FontWeight.w800, fontSize: 12.5)),
                              ),
                            ],
                          ),
                          const SizedBox(height: 4),
                          TextButton.icon(
                            onPressed: _showForgotHelp,
                            icon: const Icon(Icons.help_outline_rounded, size: 16, color: kMuted),
                            label: const Text('Lupa password / PIN?', style: TextStyle(color: kMuted, fontWeight: FontWeight.w600)),
                          ),
                          const SizedBox(height: 8),
                          const Text(
                            'LokalMart · PT LokalKaryaBakti',
                            textAlign: TextAlign.center,
                            style: TextStyle(fontSize: 10.5, color: kMuted),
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
    );
  }
}

class _SavedAccountTile extends StatelessWidget {
  const _SavedAccountTile({
    required this.account,
    required this.onTap,
    required this.onRemove,
  });

  final SavedAccount account;
  final VoidCallback? onTap;
  final VoidCallback onRemove;

  static String _initials(String name) {
    final parts = name.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
    if (parts.isEmpty) return 'L';
    if (parts.length == 1) return parts.first.substring(0, 1).toUpperCase();
    return (parts.first.substring(0, 1) + parts[1].substring(0, 1)).toUpperCase();
  }

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(16),
      child: Container(
        width: 150,
        padding: const EdgeInsets.fromLTRB(8, 6, 8, 5),
        decoration: BoxDecoration(
          color: kSurface,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: kLine),
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Stack(
              children: [
                CircleAvatar(
                  radius: 19,
                  backgroundColor: kSurface2,
                  child: Text(
                    _initials(account.name),
                    style: const TextStyle(
                      fontFamily: kFontDisplay,
                      color: kInk,
                      fontWeight: FontWeight.w800,
                      fontSize: 12,
                    ),
                  ),
                ),
                Positioned(
                  right: -6,
                  top: -6,
                  child: InkWell(
                    onTap: onRemove,
                    borderRadius: BorderRadius.circular(999),
                    child: Container(
                      width: 18,
                      height: 18,
                      decoration: const BoxDecoration(
                        color: kSurface3,
                        shape: BoxShape.circle,
                      ),
                      child: const Icon(
                        Icons.close_rounded,
                        size: 12,
                        color: kMuted,
                      ),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              account.name,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                color: kInk,
                fontSize: 10.5,
                fontWeight: FontWeight.w800,
              ),
            ),
            Text(
              account.semutId?.isNotEmpty == true ? account.semutId! : account.maskedIdentifier,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(color: kMuted, fontSize: 9.5, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 2),
            Text(
              account.secretType == 'pin' ? 'PIN tersimpan' : 'Password tersimpan',
              style: const TextStyle(color: kGold, fontSize: 7.5, fontWeight: FontWeight.w800, letterSpacing: 0.6),
            ),
          ],
        ),
      ),
    );
  }
}
