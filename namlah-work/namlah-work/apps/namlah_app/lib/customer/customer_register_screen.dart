import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'customer_auth_store.dart';
import 'customer_shell.dart';

/// Registrasi pelanggan LokalMart — cukup nomor WhatsApp + PIN (4 atau 6 digit).
/// Nama dibuat otomatis ("Pelanggan xxxx"); koloni = koloni virtual "LokalMart";
/// role = member. Tidak butuh email / Telegram / semut-id.
class CustomerRegisterScreen extends StatefulWidget {
  const CustomerRegisterScreen({super.key});

  @override
  State<CustomerRegisterScreen> createState() => _CustomerRegisterScreenState();
}

class _CustomerRegisterScreenState extends State<CustomerRegisterScreen> {
  final _formKey = GlobalKey<FormState>();
  final _phone = TextEditingController();
  final _pin = TextEditingController();
  int _pinLength = 6; // 6 digit default, pengguna bisa pilih 4
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _phone.dispose();
    _pin.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final result = await api.registerSemut(
      displayName: '', // backend auto "Pelanggan xxxx"
      phone: _phone.text.trim(),
      pin: _pin.text.trim(),
      koloniCode: 'lokalmart',
    );
    if (!mounted) return;
    if (!result.ok) {
      setState(() {
        _busy = false;
        _error = result.error ?? 'Registrasi gagal.';
      });
      return;
    }
    // Auto-login — customer langsung masuk ke shell bila PIN valid.
    await api.loginPin(_phone.text.trim(), _pin.text.trim());
    if (!mounted) return;
    // Bind HP+PIN ke keystore (PIN disimpan hash saja).
    final identity = api.identity;
    final semutId = identity?.semutId ?? result.semutId;
    final name = (identity?.name?.trim().isNotEmpty ?? false) ? identity!.name!.trim() : 'Pelanggan ${_phone.text.trim().replaceAll(RegExp(r'\D'), '').substring(8)}';
    await const CustomerAuthStore().bind(identifier: _phone.text.trim().replaceAll(RegExp(r'\D'), ''), name: name, pin: _pin.text.trim(), semutId: semutId, koloniCode: identity?.koloniCode ?? 'lokalmart', pinLength: _pinLength);
    if (!mounted) return;
    Navigator.of(context).pushAndRemoveUntil(
      MaterialPageRoute(builder: (_) => const CustomerShell()),
      (route) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(24, 12, 24, 24),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    IconButton(onPressed: () => Navigator.of(context).pop(), icon: const Icon(Icons.arrow_back_ios_new_rounded, size: 22, color: kDeep)),
                    const Text('Daftar LokalMart', style: TextStyle(fontSize: 19, fontWeight: FontWeight.w900, color: kDeep)),
                  ],
                ),
                const SizedBox(height: 8),
                const Text('Cukup nomor WhatsApp + PIN — tanpa nama, tanpa email.\nNama otomatis: "Pelanggan xxxx". Koloni: LokalMart (koloni virtual, member).',
                    style: TextStyle(fontSize: 12, color: kMuted, height: 1.45)),
                const SizedBox(height: 20),
                TextFormField(
                  controller: _phone,
                  keyboardType: TextInputType.phone,
                  textInputAction: TextInputAction.next,
                  decoration: const InputDecoration(labelText: 'Nomor WhatsApp', hintText: '08xx-xxxx-xxxx', prefixIcon: Icon(Icons.phone_rounded)),
                  validator: (value) {
                    final digits = (value ?? '').replaceAll(RegExp(r'\D'), '');
                    if (digits.length < 8) return 'Nomor terlalu pendek';
                    return null;
                  },
                ),
                const SizedBox(height: 14),
                const Text('PANJANG PIN', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.3, color: kMuted)),
                const SizedBox(height: 6),
                Row(
                  children: [
                    for (final length in const [4, 6])
                      Expanded(
                        child: Padding(
                          padding: EdgeInsets.only(right: length == 4 ? 8 : 0),
                          child: OutlinedButton(
                            onPressed: () => setState(() {
                              _pinLength = length;
                              _pin.clear();
                            }),
                            style: OutlinedButton.styleFrom(
                              backgroundColor: _pinLength == length ? kGold : Colors.white,
                              side: const BorderSide(color: kInk, width: 1.6),
                              foregroundColor: kDeep,
                              minimumSize: const Size.fromHeight(46),
                            ),
                            child: Text('$length digit', style: const TextStyle(fontWeight: FontWeight.w800)),
                          ),
                        ),
                      ),
                  ],
                ),
                const SizedBox(height: 14),
                TextFormField(
                  controller: _pin,
                  keyboardType: TextInputType.number,
                  obscureText: true,
                  textInputAction: TextInputAction.done,
                  maxLength: _pinLength,
                  decoration: InputDecoration(labelText: 'PIN $_pinLength digit', hintText: '••••••', prefixIcon: const Icon(Icons.lock_rounded), counterText: ''),
                  onFieldSubmitted: (_) => _submit(),
                  validator: (value) {
                    final digits = (value ?? '').replaceAll(RegExp(r'\D'), '');
                    if (digits.length != _pinLength) return 'PIN harus $_pinLength digit';
                    return null;
                  },
                ),
                if (_error != null) ...[
                  const SizedBox(height: 10),
                  Text(_error!, style: const TextStyle(fontSize: 11.5, color: kDeep, fontWeight: FontWeight.w700, height: 1.4)),
                ],
                const SizedBox(height: 6),
                FilledButton(
                  onPressed: _busy ? null : _submit,
                  style: FilledButton.styleFrom(backgroundColor: kGold, foregroundColor: kDeep, minimumSize: const Size.fromHeight(52)),
                  child: _busy ? const SizedBox(height: 22, width: 22, child: CircularProgressIndicator(strokeWidth: 2.4, color: kDeep)) : const Text('Daftar & Masuk', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 15)),
                ),
                const SizedBox(height: 10),
                const Text('Dengan mendaftar, Anda menyetujui syarat & ketentuan LokalMart. Nomor Anda dipakai hanya untuk login.', style: TextStyle(fontSize: 9, color: kMuted, height: 1.4), textAlign: TextAlign.center),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
