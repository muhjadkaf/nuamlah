import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'agen_shell.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _loginController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _obscure = true;
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _loginController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _showForgotHelp() async {
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Lupa password?', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: const Text('Akun kasir Anda dibuat oleh penanggung jawab / Ratu koloni. Hubungi mereka untuk mengatur ulang password.', style: TextStyle(color: kMuted, fontSize: 12.5, height: 1.4)),
        actions: [FilledButton(onPressed: () => Navigator.pop(ctx), style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: const Text('Mengerti'))],
      ),
    );
  }

  Future<void> _submit() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final error = await api.login(_loginController.text.trim(), _passwordController.text);
    if (!mounted) return;
    if (error == null) {
      Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const AgenShell()));
    } else {
      setState(() {
        _error = error;
        _busy = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kBg,
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 28, 24, 24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const SizedBox(height: 4),
                  Center(child: Image.asset('assets/icon/icon.png', width: 92, height: 92)),
                  const SizedBox(height: 14),
                  const Text(
                    'AGEN',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontFamily: kFontDisplay, color: kInk, fontSize: 30, fontWeight: FontWeight.w800, letterSpacing: 6, height: 1.0),
                  ),
                  const Text(
                    'LokalMart — kasir agen resmi',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: kMuted, fontSize: 12.5, fontWeight: FontWeight.w500, letterSpacing: 0.2),
                  ),
                  const SizedBox(height: 28),
                  Container(
                    padding: const EdgeInsets.all(18),
                    decoration: BoxDecoration(color: kSurface, borderRadius: BorderRadius.circular(22), border: Border.all(color: kLine)),
                    child: Form(
                      key: _formKey,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          const Text('Masuk sebagai Kasir', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 17, color: kInk)),
                          const SizedBox(height: 4),
                          const Text('Gunakan akun agen yang terdaftar di jaringan LokalMart.', style: TextStyle(fontSize: 11.5, color: kMuted)),
                          const SizedBox(height: 16),
                          TextFormField(
                            controller: _loginController,
                            keyboardType: TextInputType.emailAddress,
                            autocorrect: false,
                            enableSuggestions: false,
                            decoration: const InputDecoration(labelText: 'Email / login', prefixIcon: Icon(Icons.alternate_email_rounded)),
                            validator: (value) => (value == null || value.trim().isEmpty) ? 'Isi login Anda.' : null,
                          ),
                          const SizedBox(height: 12),
                          TextFormField(
                            controller: _passwordController,
                            obscureText: _obscure,
                            textInputAction: TextInputAction.done,
                            onFieldSubmitted: (_) => _submit(),
                            decoration: InputDecoration(
                              labelText: 'Password',
                              prefixIcon: const Icon(Icons.lock_outline_rounded),
                              suffixIcon: IconButton(
                                icon: Icon(_obscure ? Icons.visibility_off_outlined : Icons.visibility_outlined),
                                onPressed: () => setState(() => _obscure = !_obscure),
                              ),
                            ),
                            validator: (value) => (value == null || value.isEmpty) ? 'Isi password Anda.' : null,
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
                            onPressed: _busy ? null : _submit,
                            style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg, padding: const EdgeInsets.symmetric(vertical: 15)),
                            child: _busy
                                ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2.4, color: Colors.black))
                                : const Text('Masuk Kasir', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 15, letterSpacing: 0.4)),
                          ),
                          const SizedBox(height: 12),
                          TextButton.icon(
                            onPressed: _showForgotHelp,
                            icon: const Icon(Icons.help_outline_rounded, size: 16, color: kMuted),
                            label: const Text('Lupa password?', style: TextStyle(color: kMuted, fontWeight: FontWeight.w600)),
                          ),
                          const SizedBox(height: 4),
                          const Text(
                            'LokalMart · PT LokalMart',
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
