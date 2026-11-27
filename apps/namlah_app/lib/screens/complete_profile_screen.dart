import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'auth_gate.dart';
import 'login_screen.dart';

/// Ditampilkan bila sesi valid tetapi user belum punya Semut-ID / koloni.
/// Bukan error — hanya instruksi onboarding.
class CompleteProfileScreen extends StatelessWidget {
  const CompleteProfileScreen({super.key});

  Future<void> _refresh(BuildContext context) async {
    final ok = await context.read<ApiClient>().checkSession();
    if (!context.mounted) return;
    if (!ok) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Sesi Anda belum valid. Login ulang dulu.')));
      return;
    }
    Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const AuthGate()), (route) => false);
  }

  Future<void> _logout(BuildContext context) async {
    await context.read<ApiClient>().logout();
    if (!context.mounted) return;
    Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const LoginScreen()), (route) => false);
  }

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final name = api.identity?.name ?? '';
    final koloni = api.identity?.koloniCode ?? '';
    return Scaffold(
      backgroundColor: kCream,
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 32, 24, 24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              mainAxisSize: MainAxisSize.min,
              children: [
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
                const Center(
                  child: Text(
                    'Akun Anda belum jadi Semut',
                    style: TextStyle(color: kInk, fontSize: 26, fontWeight: FontWeight.w900, letterSpacing: 0.4),
                    textAlign: TextAlign.center,
                  ),
                ),
                const SizedBox(height: 6),
                const Center(
                  child: Text(
                    'Masuk diverifikasi, tetapi akun Anda belum terdaftar sebagai anggota koloni.',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: kMuted, fontSize: 13),
                  ),
                ),
                const SizedBox(height: 22),
                Container(
                  padding: const EdgeInsets.all(18),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(18),
                    border: Border.all(color: kInk, width: 1.8),
                    boxShadow: const [BoxShadow(color: Color(0x1F000000), offset: Offset(3, 3), blurRadius: 0)],
                  ),
                  child: const Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Text('Cara menjadi Semut', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: kDeep)),
                      SizedBox(height: 12),
                      _Step(number: '1', text: 'Hubungi Ratu Koloni Anda — hanya mereka yang bisa menambahkan Semut-ID & Koloni Anda.'),
                      _Step(number: '2', text: 'Ratu akan membagikan Semut-ID serta Koloni Anda lewat kanal yang sudah disepakati.'),
                      _Step(number: '3', text: 'Setelah itu, tekan tombol Segarkan di bawah.'),
                    ],
                  ),
                ),
                const SizedBox(height: 16),
                FilledButton(
                  onPressed: () => _refresh(context),
                  style: FilledButton.styleFrom(backgroundColor: kGold, foregroundColor: kInk, side: const BorderSide(color: kInk, width: 1.8), padding: const EdgeInsets.symmetric(vertical: 15)),
                  child: const Text('Saya sudah jadi Semut — Segarkan', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 14, color: kInk)),
                ),
                const SizedBox(height: 10),
                OutlinedButton(
                  onPressed: () => _logout(context),
                  style: OutlinedButton.styleFrom(foregroundColor: kDeep, side: const BorderSide(color: kInk), padding: const EdgeInsets.symmetric(vertical: 15)),
                  child: const Text('Keluar (login dengan akun yang benar)', style: TextStyle(fontWeight: FontWeight.w800)),
                ),
                const SizedBox(height: 10),
                Center(
                  child: Text(
                    koloni.isNotEmpty ? 'Koloni terpasang: $koloni' : 'Semoga segera mendapat Semut-ID!',
                    style: const TextStyle(color: kMuted, fontSize: 11),
                  ),
                ),
                if (name.trim().isNotEmpty)
                  Center(
                    child: Text(
                      'Nama terdaftar: ${name.trim()}',
                      style: const TextStyle(color: kMuted, fontSize: 10),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _Step extends StatelessWidget {
  final String number;
  final String text;
  const _Step({required this.number, required this.text});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 24,
            height: 24,
            decoration: const BoxDecoration(color: kGold, shape: BoxShape.circle),
            child: Center(child: Text(number, style: const TextStyle(color: kInk, fontSize: 12, fontWeight: FontWeight.w900))),
          ),
          const SizedBox(width: 10),
          Expanded(child: Text(text, style: const TextStyle(fontSize: 12.5, color: kInk))),
        ],
      ),
    );
  }
}
