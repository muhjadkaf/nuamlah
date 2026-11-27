import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'home_shell.dart';
import '../widgets/hero_banner.dart';

/// Status pengajuan role — polling `GET /api/roles` sampai Ratu memutuskan.
/// Keputusan Ratu menutup task Odoo (proof_status approved/rejected).
class StatusPermintaanScreen extends StatefulWidget {
  final String? roleCode;
  const StatusPermintaanScreen({super.key, this.roleCode});

  @override
  State<StatusPermintaanScreen> createState() => _StatusPermintaanScreenState();
}

class _StatusPermintaanScreenState extends State<StatusPermintaanScreen> {
  final _banner = BannerCollapseController();
  Timer? _timer;
  String _status = 'pending';
  String? _message;
  int _failures = 0;

  @override
  void initState() {
    super.initState();
    _poll();
    _timer = Timer.periodic(const Duration(seconds: 5), (_) => _poll());
  }

  @override
  void dispose() {
    _banner.dispose();
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _poll() async {
    try {
      final result = await context.read<ApiClient>().fetchMyRoleRequests();
      String status = _status;
      for (final t in result.tasks) {
        final s = '${t['x_namlah_proof_status'] ?? ''}';
        if (s == 'approved' || s == 'rejected') {
          status = s;
          break;
        }
        if (s == 'pending') status = 'pending';
      }
      if (status == 'pending') {
        for (final m in result.memory) {
          final s = '${m['status'] ?? ''}';
          if (s == 'approved' || s == 'rejected') status = s;
        }
      }
      if (!mounted) return;
      setState(() {
        _status = status;
        _failures = 0;
      });
      if (status == 'approved') {
        _timer?.cancel();
        await context.read<ApiClient>().checkSession();
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Role baru aktif. Mode aplikasi berubah.')));
        await Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const HomeShell()));
      } else if (status == 'rejected') {
        _timer?.cancel();
        setState(() => _message = 'Ratu menolak pengajuan ini. Ajukan ulang dengan data yang benar.');
      }
    } catch (_) {
      // Jaringan/server bermasalah — beri tahu setelah beberapa kali gagal.
      if (!mounted) return;
      setState(() => _failures++);
    }
  }

  @override
  Widget build(BuildContext context) {
    final approved = _status == 'approved';
    final rejected = _status == 'rejected';
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Status Pengajuan',
            onBack: () => Navigator.of(context).maybePop(),
          ),
          Expanded(
            child: Scaffold(
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 20, 16, 24),
        children: [
          Text(approved ? '✅' : rejected ? '❌' : '⏳', textAlign: TextAlign.center, style: const TextStyle(fontSize: 46)),
          const SizedBox(height: 10),
          Text(
            approved ? 'Role Aktif' : rejected ? 'Pengajuan Ditolak' : 'Menunggu Validasi',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w900, color: kDeep),
          ),
          const SizedBox(height: 6),
          Text(
            approved
                ? 'Ratu telah menyetujui. Mode aplikasi Anda berubah.'
                : rejected
                    ? (_message ?? 'Ratu menolak pengajuan ini.')
                    : 'Pengajuan masuk ke task project koloni dan otomatis terperiksa tiap 5 detik.',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 12, color: kMuted),
          ),
          const SizedBox(height: 18),
          if (_failures >= 3) ...[
            Container(
              padding: const EdgeInsets.all(10),
              margin: const EdgeInsets.only(bottom: 12),
              decoration: BoxDecoration(color: const Color(0x1FFB6F5B), borderRadius: BorderRadius.circular(12)),
              child: Row(
                children: [
                  const Icon(Icons.wifi_off_rounded, color: Color(0xFFFFB4A6), size: 18),
                  const SizedBox(width: 8),
                  Expanded(child: Text('Belum bisa memeriksa status ($_failures kali gagal). Periksa koneksi — status diperbarui otomatis setelah tersambung.', style: const TextStyle(color: Color(0xFFFFB4A6), fontSize: 11.5, height: 1.35))),
                ],
              ),
            ),
          ],
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                children: [
                  ListTile(leading: const Icon(Icons.check_circle_rounded, color: kGreen), title: Text('Dibuat'), subtitle: Text(widget.roleCode != null ? 'Pengajuan role ${widget.roleCode}' : 'Pengajuan tercatat')),
                  ListTile(
                    leading: Icon(approved ? Icons.verified_rounded : Icons.hourglass_top_rounded, color: approved ? kGreen : (rejected ? Colors.red : kGold)),
                    title: Text('Divalidasi Ratu'),
                    subtitle: Text(approved ? 'Disetujui — task selesai' : rejected ? 'Ditolak — task selesai' : 'Menunggu'),
                  ),
                  ListTile(
                    leading: Icon(approved ? Icons.play_circle_filled_rounded : Icons.radio_button_unchecked_rounded, color: approved ? kGreen : kMuted),
                    title: const Text('Role aktif'),
                    subtitle: Text(approved ? 'Mode aplikasi berubah' : 'Setelah validasi'),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 18),
          FilledButton.icon(
            onPressed: () => Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const HomeShell())),
            icon: const Icon(Icons.home_rounded),
            label: const Text('Kembali ke Beranda'),
            style: FilledButton.styleFrom(backgroundColor: kDeep, minimumSize: const Size.fromHeight(50)),
          ),
        ],
      ),
            ),
          ),
        ],
      ),
    );
  }
}
