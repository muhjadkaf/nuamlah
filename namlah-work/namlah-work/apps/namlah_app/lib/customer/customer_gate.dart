import 'dart:async';

import 'package:flutter/material.dart';

import '../theme.dart';
import 'customer_auth_store.dart';
import 'customer_login_screen.dart';
import 'customer_register_screen.dart';
import 'customer_unlock_screen.dart';

/// Gerbang sesi aplikasi pelanggan LokalMart.
/// Punya binding lokal (HP+PIN tersimpan) → [CustomerUnlockScreen] (PIN device).
/// Belum ada binding → pilihan daftar / masuk (HP + PIN).
class CustomerGate extends StatefulWidget {
  const CustomerGate({super.key});

  @override
  State<CustomerGate> createState() => _CustomerGateState();
}

class _CustomerGateState extends State<CustomerGate> {
  Future<CustomerAccount?>? _future;

  @override
  void initState() {
    super.initState();
    _future = const CustomerAuthStore().load();
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<CustomerAccount?>(
      future: _future,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Scaffold(
            backgroundColor: kDeep,
            body: Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Image(image: AssetImage('assets/brand/lokalmart_stack.png'), width: 156, height: 168),
                  SizedBox(height: 18),
                  SizedBox(width: 26, height: 26, child: CircularProgressIndicator(strokeWidth: 2.6, color: kGold)),
                ],
              ),
            ),
          );
        }
        if (snapshot.data != null) {
          return const CustomerUnlockScreen();
        }
        // Belum ada binding — tunggu pilihan user (daftar / masuk).
        return const _OnboardingScreen();
      },
    );
  }
}

class _OnboardingScreen extends StatelessWidget {
  const _OnboardingScreen();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: kCream,
      body: SafeArea(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const SizedBox(height: 34),
            const Center(child: Image(image: AssetImage('assets/brand/lokalmart_wordmark.png'), width: 236, fit: BoxFit.contain)),
            const SizedBox(height: 6),
            const Center(child: Text('Belanja Produk Koloni', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: kMuted))),
            const Spacer(),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 30),
              child: Text(
                'Akun lokal — cukup nomor WhatsApp + PIN.\nNama Anda otomatis ("Pelanggan xxxx") dan masuk dalam koloni virtual LokalMart (member).',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 12, height: 1.45, color: kMuted),
              ),
            ),
            const SizedBox(height: 18),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 30),
              child: FilledButton.icon(
                onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CustomerRegisterScreen())),
                style: FilledButton.styleFrom(backgroundColor: kGold, foregroundColor: kDeep, minimumSize: const Size.fromHeight(52)),
                icon: const Icon(Icons.person_add_alt_1_rounded),
                label: const Text('Daftar LokalMart', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 15)),
              ),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 30),
              child: TextButton(
                onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CustomerLoginScreen())),
                child: const Text('Sudah punya akun? Masuk', style: TextStyle(fontWeight: FontWeight.w800, color: kDeep)),
              ),
            ),
            const SizedBox(height: 12),
            const Padding(
              padding: EdgeInsets.symmetric(horizontal: 30),
              child: Text('Masuk = HP + PIN yang sama.\nTanpa password. Tanpa email.', textAlign: TextAlign.center, style: TextStyle(fontSize: 10, color: kMuted, height: 1.4)),
            ),
            const Spacer(),
          ],
        ),
      ),
    );
  }
}
