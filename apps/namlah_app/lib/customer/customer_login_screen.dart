import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'customer_auth_store.dart';
import 'customer_pin_pad.dart';
import 'customer_shell.dart';

/// Masuk akun LokalMart yang sudah ada (mis. HP baru / setelah unlink).
/// Verifikasi HP + PIN ke server (same-origin), lalu rebind ke keystore.
class CustomerLoginScreen extends StatefulWidget {
  const CustomerLoginScreen({super.key});

  @override
  State<CustomerLoginScreen> createState() => _CustomerLoginScreenState();
}

class _CustomerLoginScreenState extends State<CustomerLoginScreen> {
  final _store = const CustomerAuthStore();
  final _phone = TextEditingController();
  int _pinLength = 6;
  String _pin = '';
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _phone.dispose();
    super.dispose();
  }

  void _onKey(String digit) {
    if (_busy) return;
    if (_pin.length >= _pinLength) return;
    setState(() {
      _pin += digit;
      _error = null;
    });
    if (_pin.length == _pinLength) _submit();
  }

  void _onBackspace() {
    if (_pin.isEmpty) return;
    setState(() => _pin = _pin.substring(0, _pin.length - 1));
  }

  Future<void> _submit() async {
    final digits = _phone.text.trim().replaceAll(RegExp(r'\D'), '');
    if (digits.length < 8) {
      setState(() => _error = 'Nomor minimal 8 digit.');
      setState(() => _pin = '');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    final api = context.read<ApiClient>();
    final error = await api.loginPin(digits, _pin);
    if (!mounted) return;
    if (error != null) {
      setState(() {
        _busy = false;
        _error = error;
        _pin = '';
      });
      return;
    }
    // Login sukses → bind HP+PIN ke keystore (PIN disimpan sebagai hash).
    final identity = api.identity;
    final semutId = identity?.semutId;
    final name = (identity?.name?.trim().isNotEmpty ?? false) ? identity!.name!.trim() : 'Pelanggan ${digits.substring(digits.length - 4)}';
    await _store.bind(identifier: digits, name: name, pin: _pin, semutId: semutId, koloniCode: identity?.koloniCode ?? 'lokalmart', pinLength: _pinLength);
    if (!mounted) return;
    Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const CustomerShell()), (route) => false);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      body: SafeArea(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const SizedBox(height: 12),
            Row(
              children: [
                IconButton(onPressed: () => Navigator.of(context).pop(), icon: const Icon(Icons.arrow_back_ios_new_rounded, color: kDeep)),
                const Text('Masuk Akun', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w900, color: kDeep)),
              ],
            ),
            const Padding(padding: EdgeInsets.symmetric(horizontal: 22), child: Text('Nomor HP & PIN yang terdaftar — bukan password.', style: TextStyle(fontSize: 11, color: kMuted, height: 1.4))),
            const SizedBox(height: 14),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 22),
              child: TextField(
                controller: _phone,
                keyboardType: TextInputType.phone,
                textInputAction: TextInputAction.next,
                onChanged: (_) => setState(() => _error = null),
                decoration: const InputDecoration(labelText: 'Nomor WhatsApp', hintText: '08xx-xxxx-xxxx', prefixIcon: Icon(Icons.phone_rounded)),
              ),
            ),
            const SizedBox(height: 10),
            Padding(padding: const EdgeInsets.symmetric(horizontal: 22), child: Text('PANJANG PIN', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.3, color: kMuted))),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 22),
              child: Row(
                children: [
                  for (final length in const [4, 6])
                    Expanded(
                      child: Padding(
                        padding: EdgeInsets.only(right: length == 4 ? 8 : 0),
                        child: OutlinedButton(
                          onPressed: () => setState(() {
                            _pinLength = length;
                            _pin = '';
                          }),
                          style: OutlinedButton.styleFrom(backgroundColor: _pinLength == length ? kGold : Colors.white, side: const BorderSide(color: kInk, width: 1.6), minimumSize: const Size.fromHeight(44)),
                          child: Text('$length digit', style: const TextStyle(fontWeight: FontWeight.w800, color: kDeep)),
                        ),
                      ),
                    ),
                ],
              ),
            ),
            const Spacer(),
            Text('PIN', textAlign: TextAlign.center, style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.3, color: kMuted)),
            const SizedBox(height: 6),
            Row(mainAxisAlignment: MainAxisAlignment.center, children: [
              for (var i = 0; i < _pinLength; i++)
                Container(
                  margin: const EdgeInsets.symmetric(horizontal: 8),
                  width: 13,
                  height: 13,
                  decoration: BoxDecoration(color: i < _pin.length ? kDeep : const Color(0xFFE3E8DE), border: Border.all(color: kInk, width: 1.2), shape: BoxShape.circle),
                ),
            ]),
            if (_error != null) ...[
              const SizedBox(height: 10),
              Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: Color(0xFFB3372A), fontWeight: FontWeight.w800)),
            ],
            const SizedBox(height: 8),
            AbsorbPointer(absorbing: _busy, child: CustomerPinPad(length: _pinLength, onKey: _onKey, onBackspace: _onBackspace)),
            const SizedBox(height: 16),
          ],
        ),
      ),
    );
  }
}
