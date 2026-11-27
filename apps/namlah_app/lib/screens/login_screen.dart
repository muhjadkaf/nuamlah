import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../saved_accounts.dart';
import '../theme.dart';
import 'home_shell.dart';
import 'onboarding_screen.dart';

class LoginScreen extends StatefulWidget {
  /// Branding & tujuan setelah login — default = aplikasi Namlah.
  /// Aplikasi pelanggan LokalMart mengisi parameter ini (lihat `main_customer.dart`).
  final String appName;
  final String tagline;
  final String signInLabel;
  final Widget Function()? onSuccess;

  /// Tampilkan tautan "Belum punya akun? Daftar" (default true). App internal mematikan ini.
  final bool showSignup;

  /// Identifier boleh Semut-ID/HP/ref/email; secret 6 digit → coba PIN, lalu password.
  final bool loginAutoDetect;

  const LoginScreen({
    super.key,
    this.appName = 'Namlah',
    this.tagline = 'Superapp koperasi koloni — katalog, komunitas & aktivitas',
    this.signInLabel = 'Masuk ke Namlah',
    this.onSuccess,
    this.showSignup = true,
    this.loginAutoDetect = false,
  });

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _loginController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _obscure = true;
  bool _busy = false;
  bool _remember = true;
  String? _error;
  List<SavedAccount> _saved = const [];

  @override
  void initState() {
    super.initState();
    _loadSavedAccounts();
  }

  /// Muat daftar akun tersimpan (termasuk migrasi kredensial "Ingat saya" lama).
  Future<void> _loadSavedAccounts() async {
    final accounts = await const SavedAccountsService().load();
    if (!mounted) return;
    setState(() => _saved = accounts);
  }

  @override
  void dispose() {
    _loginController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _persistAccount(String identifier, String password) async {
    final identity = context.read<ApiClient>().identity;
    if (_remember) {
      await const SavedAccountsService().upsert(SavedAccount(
        identifier: identifier.trim(),
        name: identity?.name ?? identifier.trim(),
        password: password,
        semutId: identity?.semutId,
        roleCode: identity?.roleCode,
        koloniCode: identity?.koloniCode,
      ));
    } else {
      // Centang dilepas → lupakan akun ini dari perangkat.
      await const SavedAccountsService().remove(identifier.trim());
    }
  }

  Future<String?> _attemptLogin(String identifier, String secret) {
    final api = context.read<ApiClient>();
    return widget.loginAutoDetect ? api.loginAuto(identifier, secret) : api.login(identifier, secret);
  }

  Future<void> _submit() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    final identifier = _loginController.text.trim();
    final secret = _passwordController.text;
    final error = await _attemptLogin(identifier, secret);
    if (error == null) {
      await _persistAccount(identifier, secret);
    }
    if (!mounted) return;
    if (error == null) {
      Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => widget.onSuccess?.call() ?? const HomeShell()));
    } else {
      setState(() {
        _error = error;
        _busy = false;
      });
    }
  }

  /// Login instan dari kartu akun tersimpan (password sudah di Keystore).
  Future<void> _quickLogin(SavedAccount account) async {
    setState(() {
      _busy = true;
      _error = null;
      _loginController.text = account.identifier;
      _passwordController.text = account.password;
      _remember = true;
    });
    final error = await _attemptLogin(account.identifier, account.password);
    if (error == null) {
      await _persistAccount(account.identifier, account.password);
    }
    if (!mounted) return;
    if (error == null) {
      Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => widget.onSuccess?.call() ?? const HomeShell()));
    } else {
      setState(() {
        _error = error;
        _busy = false;
      });
    }
  }

  Future<void> _removeSaved(SavedAccount account) async {
    await const SavedAccountsService().remove(account.identifier);
    await _loadSavedAccounts();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 32, 24, 24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const SizedBox(height: 4),
                  Center(
                    child: Container(
                      width: 84,
                      height: 84,
                      decoration: BoxDecoration(
                        color: kCream,
                        borderRadius: BorderRadius.circular(18),
                        border: Border.all(color: kInk, width: 2.2),
                        boxShadow: const [BoxShadow(color: Color(0x1F000000), offset: Offset(3, 3), blurRadius: 0)],
                      ),
                      alignment: Alignment.center,
                      child: const Icon(Icons.bug_report_rounded, size: 46, color: kInk),
                    ),
                  ),
                  const SizedBox(height: 14),
                  Text.rich(
                    const TextSpan(
                      children: [
                        TextSpan(text: 'Namlah ', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 28, color: kInk)),
                        TextSpan(text: 'Sarang Semut', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 28, color: kGreen)),
                      ],
                    ),
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 4),
                  Text(widget.tagline, textAlign: TextAlign.center, style: const TextStyle(color: kMuted, fontSize: 12, fontWeight: FontWeight.w600)),
                  if (_saved.isNotEmpty) ...[
                    const SizedBox(height: 16),
                    const Text('AKUN TERSIMPAN', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.4, color: kMuted)),
                    const SizedBox(height: 8),
                    SizedBox(
                      height: 108,
                      child: ListView.separated(
                        scrollDirection: Axis.horizontal,
                        itemCount: _saved.length,
                        separatorBuilder: (_, __) => const SizedBox(width: 10),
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
                  const SizedBox(height: 26),
                  Container(
                    padding: const EdgeInsets.all(18),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(20),
                      border: Border.all(color: kInk, width: 1.8),
                      boxShadow: const [BoxShadow(color: Color(0x1F000000), offset: Offset(3, 3), blurRadius: 0)],
                    ),
                    child: Form(
                      key: _formKey,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          const Text('Masuk dengan Portal Odoo', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: kDeep)),
                          const SizedBox(height: 4),
                          const Text('Satu akun untuk seluruh ekosistem koloni.', style: TextStyle(fontSize: 11.5, color: kMuted)),
                          const SizedBox(height: 14),
                          TextFormField(
                            controller: _loginController,
                            keyboardType: widget.loginAutoDetect ? TextInputType.text : TextInputType.emailAddress,
                            autocorrect: false,
                            enableSuggestions: false,
                            decoration: InputDecoration(
                              labelText: widget.loginAutoDetect ? 'Semut-ID / HP / Email' : 'Email / login Portal Odoo',
                              prefixIcon: const Icon(Icons.alternate_email_rounded),
                            ),
                            validator: (value) => (value == null || value.trim().isEmpty) ? 'Isi identifier Anda.' : null,
                          ),
                          const SizedBox(height: 12),
                          TextFormField(
                            controller: _passwordController,
                            obscureText: _obscure,
                            textInputAction: TextInputAction.done,
                            onFieldSubmitted: (_) => _submit(),
                            decoration: InputDecoration(
                              labelText: widget.loginAutoDetect ? 'PIN / Password' : 'Password',
                              prefixIcon: const Icon(Icons.lock_outline_rounded),
                              suffixIcon: IconButton(
                                icon: Icon(_obscure ? Icons.visibility_off_outlined : Icons.visibility_outlined),
                                onPressed: () => setState(() => _obscure = !_obscure),
                              ),
                            ),
                            validator: (value) => (value == null || value.isEmpty) ? 'Isi password portal Anda.' : null,
                          ),
                          const SizedBox(height: 4),
                          GestureDetector(
                            behavior: HitTestBehavior.opaque,
                            onTap: () => setState(() => _remember = !_remember),
                            child: Row(
                              children: [
                                SizedBox(
                                  width: 40,
                                  height: 40,
                                  child: Checkbox(
                                    value: _remember,
                                    activeColor: kGold,
                                    onChanged: (value) => setState(() => _remember = value ?? false),
                                  ),
                                ),
                                const Expanded(
                                  child: Text(
                                    'Ingat saya di perangkat ini',
                                    style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700, color: kDeep),
                                  ),
                                ),
                              ],
                            ),
                          ),
                          if (_error != null) ...[
                            const SizedBox(height: 12),
                            Container(
                              padding: const EdgeInsets.all(10),
                              decoration: BoxDecoration(color: const Color(0xFFFBE9E4), borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE8B7AB))),
                              child: Text(_error!, style: const TextStyle(color: Color(0xFFB3372A), fontSize: 12, fontWeight: FontWeight.w600)),
                            ),
                          ],
                          const SizedBox(height: 16),
                          FilledButton(
                            onPressed: _busy ? null : _submit,
                            style: FilledButton.styleFrom(backgroundColor: kGold, foregroundColor: kInk, side: const BorderSide(color: kInk, width: 1.8), padding: const EdgeInsets.symmetric(vertical: 15)),
                            child: _busy
                                ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2.4, color: kInk))
                                : Text(widget.signInLabel, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15, letterSpacing: 0.2, color: kInk)),
                          ),
                          if (widget.showSignup) ...[
                            const SizedBox(height: 10),
                            Center(
                              child: TextButton(
                                onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const DaftarScreen())),
                                child: const Text('Belum punya akun? Daftar →', style: TextStyle(fontWeight: FontWeight.w800, color: kDeep, fontSize: 12)),
                              ),
                            ),
                          ],
                          const Text(
                            'Sistem of record: Odoo · PT LokalMart',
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

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(16),
      child: Container(
        width: 152,
        padding: const EdgeInsets.fromLTRB(9, 6, 9, 6),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: kInk, width: 1.6),
          boxShadow: const [BoxShadow(color: Color(0x1A000000), offset: Offset(2, 2), blurRadius: 0)],
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Stack(
              children: [
                CircleAvatar(
                  radius: 19,
                  backgroundColor: kGold,
                  child: Text(account.initials, style: const TextStyle(color: kInk, fontWeight: FontWeight.w900, fontSize: 12)),
                ),
                Positioned(
                  right: -7,
                  top: -7,
                  child: InkWell(
                    onTap: onRemove,
                    borderRadius: BorderRadius.circular(999),
                    child: Container(
                      width: 19,
                      height: 19,
                      decoration: const BoxDecoration(color: kInk, shape: BoxShape.circle),
                      child: const Icon(Icons.close_rounded, size: 12, color: kCream),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 5),
            Text(
              account.name,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              textAlign: TextAlign.center,
              style: const TextStyle(color: kDeep, fontSize: 10.5, fontWeight: FontWeight.w800),
            ),
            Text(
              account.semutId?.isNotEmpty == true ? account.semutId! : account.maskedIdentifier,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              textAlign: TextAlign.center,
              style: const TextStyle(color: kMuted, fontSize: 9, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 2),
            const Text(
              'PASSWORD TERSIMPAN',
              style: TextStyle(color: kDeep, fontSize: 7, fontWeight: FontWeight.w900, letterSpacing: 0.7),
            ),
          ],
        ),
      ),
    );
  }
}
