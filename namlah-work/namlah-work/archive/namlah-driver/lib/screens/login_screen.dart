import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'driver_shell.dart';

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
        title: const Text('Lupa password?'),
        content: const Text('Akun portal Anda dibuat oleh Ratu / penanggung jawab koloni. Hubungi mereka untuk mengatur ulang password — atau untuk pembuatan akun baru.'),
        actions: [TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Mengerti'))],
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
      Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const DriverShell()));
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
      backgroundColor: kDeep,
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
                  const Text(
                    'Namlah Driver',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: kCream, fontSize: 32, fontWeight: FontWeight.w900, letterSpacing: 0.4, height: 1.05),
                  ),
                  const Text(
                    'Ojek & Kurir Koloni — satu akun untuk seluruh ekosistem koloni',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: Color(0xFFB9CDC0), fontSize: 12.5, fontWeight: FontWeight.w600),
                  ),
                  const SizedBox(height: 26),
                  Container(
                    padding: const EdgeInsets.all(18),
                    decoration: BoxDecoration(color: kCream, borderRadius: BorderRadius.circular(20)),
                    child: Form(
                      key: _formKey,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          const Text('Masuk dengan Portal Odoo', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: kDeep)),
                          const SizedBox(height: 4),
                          const Text('Gunakan akun pengemudi yang terdaftar di koloni Anda.', style: TextStyle(fontSize: 11.5, color: kMuted)),
                          const SizedBox(height: 14),
                          TextFormField(
                            controller: _loginController,
                            keyboardType: TextInputType.emailAddress,
                            autocorrect: false,
                            enableSuggestions: false,
                            decoration: const InputDecoration(labelText: 'Email / login Portal Odoo', prefixIcon: Icon(Icons.alternate_email_rounded)),
                            validator: (value) => (value == null || value.trim().isEmpty) ? 'Isi login portal Anda.' : null,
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
                            validator: (value) => (value == null || value.isEmpty) ? 'Isi password portal Anda.' : null,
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
                            style: FilledButton.styleFrom(backgroundColor: kGreen, padding: const EdgeInsets.symmetric(vertical: 15)),
                            child: _busy
                                ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2.4, color: Colors.white))
                                : const Text('Masuk sebagai Pengemudi', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, letterSpacing: 0.2)),
                          ),
                          const SizedBox(height: 4),
                          TextButton.icon(
                            onPressed: _showForgotHelp,
                            icon: const Icon(Icons.help_outline_rounded, size: 16, color: kMuted),
                            label: const Text('Lupa password?', style: TextStyle(color: kMuted, fontWeight: FontWeight.w600)),
                          ),
                          const SizedBox(height: 12),
                          const Text(
                            'Sistem of record: Namlah Superapp & Odoo · PT LokalMart',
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
