import 'package:flutter/material.dart';

import '../theme.dart';
import 'customer_auth_store.dart';
import 'customer_login_screen.dart';
import 'customer_pin_pad.dart';
import 'customer_register_screen.dart';
import 'customer_shell.dart';

/// Layar buka (bukan login): masuk dengan PIN lokal 4/6 digit.
/// Tidak butuh server sama sekali — offline pun terbuka.
class CustomerUnlockScreen extends StatefulWidget {
  const CustomerUnlockScreen({super.key});

  @override
  State<CustomerUnlockScreen> createState() => _CustomerUnlockScreenState();
}

class _CustomerUnlockScreenState extends State<CustomerUnlockScreen> {
  final _store = const CustomerAuthStore();

  CustomerAccount? _account;
  bool _loading = true;
  String _pin = '';
  bool _busy = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final account = await _store.load();
    if (!mounted) return;
    setState(() {
      _account = account;
      _loading = false;
      _pin = '';
      _busy = false;
      _error = null;
    });
  }

  void _onKey(String digit) {
    if (_busy) return;
    if (_pin.length >= (_account?.pinLength ?? 6)) return;
    setState(() {
      _pin += digit;
      _error = null;
    });
    if (_pin.length == (_account?.pinLength ?? 6)) _submit();
  }

  void _onBackspace() {
    if (_pin.isEmpty) return;
    setState(() => _pin = _pin.substring(0, _pin.length - 1));
  }

  Future<void> _unlinkAndReset() async {
    await _store.unbind();
    if (!mounted) return;
    final messenger = ScaffoldMessenger.of(context);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      Navigator.of(context).pop(); // tutup dialog
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!mounted) return;
        Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const _MissingAccountScreen()), (route) => false);
        messenger.showSnackBar(const SnackBar(content: Text('Akun dilepas dari HP ini.')));
      });
    });
  }

  Future<void> _submit() async {
    setState(() => _busy = true);
    final ok = await _store.verify(_pin);
    if (!mounted) return;
    if (!ok) {
      setState(() {
        _error = 'PIN salah.';
        _busy = false;
        _pin = '';
      });
      return;
    }
    Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const CustomerShell()), (route) => false);
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Scaffold(backgroundColor: kCream, body: Center(child: CircularProgressIndicator(color: kGreen)));
    }
    final account = _account;
    if (account == null) {
      // Binding terhapus/belum ada — arahkan ke registrasi.
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!mounted) return;
        Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const _MissingAccountScreen()));
      });
      return const Scaffold(backgroundColor: kCream, body: Center(child: CircularProgressIndicator(color: kGreen)));
    }
    final length = account.pinLength;
    return Scaffold(
      backgroundColor: kCream,
      body: SafeArea(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const SizedBox(height: 28),
            const Center(child: Image(image: AssetImage('assets/brand/lokalmart_stack.png'), width: 92, height: 100)),
            const SizedBox(height: 18),
            const Text('Masuk PIN Anda', textAlign: TextAlign.center, style: TextStyle(fontSize: 21, fontWeight: FontWeight.w900, color: kDeep)),
            const SizedBox(height: 4),
            Text(account.name, textAlign: TextAlign.center, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w800, color: kDeep)),
            const SizedBox(height: 2),
            Text('${account.identifier} · ${account.koloniCode}', textAlign: TextAlign.center, style: const TextStyle(fontSize: 10, color: kMuted)),
            const SizedBox(height: 22),
            // dots
            Row(mainAxisAlignment: MainAxisAlignment.center, children: [
              for (var i = 0; i < length; i++)
                Container(
                  margin: const EdgeInsets.symmetric(horizontal: 8),
                  width: 13,
                  height: 13,
                  decoration: BoxDecoration(color: i < _pin.length ? kDeep : const Color(0xFFE3E8DE), border: Border.all(color: kInk, width: 1.2), shape: BoxShape.circle),
                ),
            ]),
            if (_error != null) ...[
              const SizedBox(height: 12),
              Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: Color(0xFFB3372A), fontWeight: FontWeight.w800)),
            ],
            const Spacer(),
            AbsorbPointer(absorbing: _busy, child: CustomerPinPad(length: length, onKey: _onKey, onBackspace: _onBackspace)),
            const SizedBox(height: 14),
            TextButton(
              onPressed: _busy
                  ? null
                  : () => showDialog<void>(
                        context: context,
                        builder: (ctx) => AlertDialog(
                          title: const Text('Perangkat ini tertaut ke LokalMart'),
                          content: const Text('Akun di perangkat ini akan dilepas dan semua data lokal (keranjang, cache, dan PIN) akan dihapus. Anda bisa daftar lagi di perangkat ini atau masuk di HP asli Anda.'),
                          actions: [
                            TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Batal')),
                            FilledButton(onPressed: () => _unlinkAndReset(), child: const Text('Unlink & Daftar Ulang')),
                          ],
                        ),
                      ),
              child: const Text('Bukan HP saya — lepas tautan akun', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: kMuted)),
            ),
            const SizedBox(height: 10),
          ],
        ),
      ),
    );
  }
}

class _MissingAccountScreen extends StatelessWidget {
  const _MissingAccountScreen();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      body: SafeArea(
        child: Center(
          child: Padding(
            padding: const EdgeInsets.all(32),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.person_off_rounded, size: 46, color: kMuted),
                const SizedBox(height: 12),
                const Text('Belum ada akun di perangkat ini', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: kDeep)),
                const SizedBox(height: 6),
                const Text('Silakan daftar atau masuk dengan HP + PIN Anda.', style: TextStyle(fontSize: 11, color: kMuted), textAlign: TextAlign.center),
                const SizedBox(height: 18),
                FilledButton.icon(
                  onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CustomerRegisterScreen())),
                  style: FilledButton.styleFrom(backgroundColor: kGold, foregroundColor: kDeep),
                  icon: const Icon(Icons.person_add_alt_1_rounded),
                  label: const Text('Daftar LokalMart', style: TextStyle(fontWeight: FontWeight.w800)),
                ),
                const SizedBox(height: 4),
                TextButton(
                  onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CustomerLoginScreen())),
                  child: const Text('Sudah punya akun? Masuk', style: TextStyle(fontWeight: FontWeight.w800, color: kDeep)),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
