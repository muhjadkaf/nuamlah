import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'customer_shell.dart';
import 'login_screen.dart';

class AuthGate extends StatefulWidget {
  const AuthGate({super.key});

  @override
  State<AuthGate> createState() => _AuthGateState();
}

class _AuthGateState extends State<AuthGate> {
  bool _checking = true;
  bool _forceLogin = false;

  @override
  void initState() {
    super.initState();
    _check();
  }

  Future<void> _check() async {
    final api = context.read<ApiClient>();
    await api.checkSession();
    if (!mounted) return;
    setState(() => _checking = false);
  }

  @override
  Widget build(BuildContext context) {
    if (_checking) {
      return const Scaffold(backgroundColor: kBg, body: Center(child: CircularProgressIndicator(color: Colors.white)));
    }
    if (_forceLogin) return const LoginScreen();
    final api = context.watch<ApiClient>();
    final authenticated = api.identity?.authenticated == true;
    if (!authenticated && api.lastError != null) {
      // Sesi tidak bisa diverifikasi (bukan berarti belum login) — beri jalan keluar.
      return Scaffold(
        backgroundColor: kBg,
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(28),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.wifi_off_rounded, size: 44, color: kMuted),
                const SizedBox(height: 16),
                const Text('Sesi tidak bisa diverifikasi', textAlign: TextAlign.center, style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 20, color: kInk)),
                const SizedBox(height: 8),
                Text(api.lastError!, textAlign: TextAlign.center, style: const TextStyle(color: kMuted, fontSize: 12.5, height: 1.4)),
                const SizedBox(height: 18),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton.icon(
                    onPressed: () {
                      setState(() => _checking = true);
                      _check();
                    },
                    icon: const Icon(Icons.refresh_rounded),
                    label: const Text('Coba lagi'),
                  ),
                ),
                const SizedBox(height: 8),
                TextButton(onPressed: () => setState(() => _forceLogin = true), child: const Text('Lanjut ke halaman masuk', style: TextStyle(color: kMuted))),
              ],
            ),
          ),
        ),
      );
    }
    return authenticated ? const CustomerShell() : const LoginScreen();
  }
}
