import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'package:namlah_shared/namlah_shared.dart' show roleLabel;
import 'login_screen.dart';

class AkunScreen extends StatelessWidget {
  const AkunScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final identity = api.identity;

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 30),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                CircleAvatar(
                  radius: 30,
                  backgroundColor: kDeep,
                  child: Text(_initials(identity?.name ?? identity?.login ?? 'S'), style: const TextStyle(color: kGold, fontWeight: FontWeight.w900, fontSize: 18)),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(identity?.name ?? identity?.login ?? 'Pengemudi', style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: kDeep)),
                      const SizedBox(height: 2),
                      Text(identity?.login ?? '', style: const TextStyle(fontSize: 11, color: kMuted)),
                      const SizedBox(height: 6),
                      Wrap(
                        spacing: 6,
                        runSpacing: 4,
                        children: [
                          if (identity?.semutId?.isNotEmpty == true) _tag(identity!.semutId!, kDeep, Colors.white),
                          if (identity?.roleCode?.isNotEmpty == true) _tag(roleLabel(identity?.roleCode, fallback: identity?.roleCode ?? 'Pengemudi'), const Color(0xFFFBF3D9), const Color(0xFF8A5A00)),
                          if (identity?.koloniCode?.isNotEmpty == true) _tag('Koloni ${identity!.koloniCode}', kSoft, kDeep),
                        ],
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        const Text('PENGATURAN', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, letterSpacing: 0.9, color: kMuted)),
        const SizedBox(height: 8),
        Card(
          child: Column(
            children: [
              ListTile(
                leading: const Icon(Icons.support_agent_rounded, color: kGreen),
                title: const Text('Pusat Bantuan'),
                subtitle: const Text('Kendala order? Hubungi Ratu Koloni Anda'),
                trailing: const Icon(Icons.chevron_right_rounded),
                onTap: () => _showBantuan(context),
              ),
              const Divider(height: 1, indent: 56),
              ListTile(
                leading: const Icon(Icons.policy_outlined, color: kDeep),
                title: const Text('Aturan Pengemudi'),
                subtitle: const Text('Selesaikan order sebelum mengambil yang baru'),
                trailing: const Icon(Icons.chevron_right_rounded),
                onTap: () => _showAturan(context),
              ),
              const Divider(height: 1, indent: 56),
              ListTile(
                leading: Icon(identity?.verified == true ? Icons.verified_rounded : Icons.gpp_maybe_outlined, color: identity?.verified == true ? kGreen : kGold),
                title: Text(identity?.verified == true ? 'Sesi terverifikasi Odoo' : 'Sesi tidak terverifikasi'),
                subtitle: Text(identity?.verified == true ? 'Akun portal Anda terhubung langsung ke Odoo. Ketuk untuk periksa ulang.' : 'Odoo tidak terjangkau — ketuk untuk coba lagi.'),
                trailing: const Icon(Icons.refresh_rounded, size: 18),
                onTap: () => _recheckSession(context),
              ),
            ],
          ),
        ),
        const SizedBox(height: 14),
        Card(
          color: const Color(0xFFFBE9E4),
          child: ListTile(
            leading: const Icon(Icons.logout_rounded, color: Color(0xFFB3372A)),
            title: const Text('Keluar', style: TextStyle(color: Color(0xFFB3372A), fontWeight: FontWeight.w900)),
            subtitle: const Text('Kembali ke layar login Portal Odoo.'),
            onTap: () => _confirmLogout(context),
          ),
        ),
        const SizedBox(height: 18),
        const Text('Namlah Driver v0.1.0 · Sistem of record: Namlah Superapp & Odoo', textAlign: TextAlign.center, style: TextStyle(fontSize: 10.5, color: kMuted)),
      ],
    );
  }

  static String _initials(String name) {
    final parts = name.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
    if (parts.isEmpty) return 'S';
    if (parts.length == 1) return parts.first.substring(0, 1).toUpperCase();
    return (parts.first.substring(0, 1) + parts[1].substring(0, 1)).toUpperCase();
  }

  static Widget _tag(String text, Color bg, Color fg) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
        decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(8)),
        child: Text(text, style: TextStyle(color: fg, fontSize: 10, fontWeight: FontWeight.w800)),
      );

  static Future<void> _showBantuan(BuildContext context) async {
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Pusat Bantuan Pengemudi'),
        content: const Text('Untuk kendala order (tidak bisa diambil, pelanggan tidak merespons, harga, rute):\n\n1. Hubungi Ratu Koloni / penanggung jawab armada Anda.\n2. Siapkan nomor order dan waktu kejadian.\n3. Jangan membatalkan order tanpa konfirmasi penanggung jawab.'),
        actions: [TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Mengerti'))],
      ),
    );
  }

  static Future<void> _showAturan(BuildContext context) async {
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Aturan Pengemudi'),
        content: const Text('1. Selesaikan order yang sedang berjalan sebelum mengambil yang baru.\n2. Ambil order dari tab Pekerjaan — satu order aktif pada satu waktu.\n3. Bagikan posisi Anda dengan jujur saat Layanan Aktif.\n4. Setujui pengantaran hanya bila barang/penumpang benar-benar dijemput.\n5. Selesaikan order Anda tepat setelah diserahkan.'),
        actions: [TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Mengerti'))],
      ),
    );
  }

  static Future<void> _recheckSession(BuildContext context) async {
    final api = context.read<ApiClient>();
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Memeriksa sesi…'), duration: Duration(seconds: 2)));
    await api.checkSession();
    if (!context.mounted) return;
    final ok = api.identity?.verified == true;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(ok ? 'Sesi terverifikasi ✓' : 'Masih tidak terverifikasi — coba lagi nanti.')));
  }

  static Future<void> _confirmLogout(BuildContext context) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Keluar dari Namlah Driver?'),
        content: const Text('Sesi Anda di perangkat ini akan ditutup.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Batal')),
          FilledButton.tonalIcon(onPressed: () => Navigator.pop(ctx, true), icon: const Icon(Icons.logout_rounded), label: const Text('Ya, keluar')),
        ],
      ),
    );
    if (confirmed != true || !context.mounted) return;
    final api = context.read<ApiClient>();
    await api.logout();
    if (!context.mounted) return;
    Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const LoginScreen()), (route) => false);
  }
}
