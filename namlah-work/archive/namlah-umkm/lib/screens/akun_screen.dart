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
      padding: const EdgeInsets.fromLTRB(14, 12, 14, 30),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                CircleAvatar(
                  radius: 33,
                  backgroundColor: kSurface2,
                  child: Text(_initials(identity?.name ?? identity?.login ?? 'U'), style: const TextStyle(fontFamily: kFontDisplay, color: kInk, fontWeight: FontWeight.w800, fontSize: 19)),
                ),
                const SizedBox(width: 13),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(identity?.name ?? identity?.login ?? 'Mitra UMKM', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 16, color: kInk)),
                      Text(identity?.login ?? '', style: const TextStyle(fontSize: 11, color: kMuted)),
                      const SizedBox(height: 6),
                      Wrap(
                        spacing: 6,
                        runSpacing: 4,
                        children: [
                          if (identity?.roleCode?.isNotEmpty == true) _tag(roleLabel(identity?.roleCode, fallback: 'Member'), kSurface3, kInk),
                          if (identity?.semutId?.isNotEmpty == true) _tag(identity!.semutId!, kAccent, kBg),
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
        const Text('TENTANG', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
        const SizedBox(height: 8),
        Card(
          child: Column(
            children: const [
              _InfoRow(icon: Icons.storefront_outlined, title: 'Toko UMKM Anda', subtitle: 'Toko Anda adalah koloni terdaftar di LokalMart.'),
              Divider(height: 1, indent: 56),
              _InfoRow(icon: Icons.map_outlined, title: 'Titik di Peta LokalMart', subtitle: 'Pelanggan melihat toko, jam buka & produk Anda di peta.'),
              Divider(height: 1, indent: 56),
              _InfoRow(icon: Icons.sell_outlined, title: 'Dijual atau Hanya Dilihat?', subtitle: 'Centang "Dijual di LokalMart" agar bisa dibeli.'),
            ],
          ),
        ),
        const SizedBox(height: 12),
        Card(
          child: ListTile(
            leading: const Icon(Icons.logout_rounded, color: Color(0xFFFFB4A6)),
            title: const Text('Keluar', style: TextStyle(color: Color(0xFFFFB4A6), fontWeight: FontWeight.w800)),
            subtitle: const Text('Sesi perangkat ini akan ditutup.', style: TextStyle(color: kMuted, fontSize: 12)),
            onTap: () => _confirmLogout(context),
          ),
        ),
        const SizedBox(height: 16),
        const Text('UMKM LokalMart v0.1.0 · PT LokalKaryaBakti', textAlign: TextAlign.center, style: TextStyle(fontSize: 10.5, color: kFaint)),
      ],
    );
  }

  static String _initials(String name) {
    final parts = name.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
    if (parts.isEmpty) return 'U';
    if (parts.length == 1) return parts.first.substring(0, 1).toUpperCase();
    return (parts.first.substring(0, 1) + parts[1].substring(0, 1)).toUpperCase();
  }

  static Widget _tag(String text, Color bg, Color fg) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
        decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(8)),
        child: Text(text, style: TextStyle(color: fg, fontSize: 10, fontWeight: FontWeight.w800)),
      );

  static Future<void> _confirmLogout(BuildContext context) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Keluar?', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: const Text('Sesi Anda di perangkat ini akan ditutup.', style: TextStyle(color: kMuted)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Batal', style: TextStyle(color: kMuted))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), style: FilledButton.styleFrom(backgroundColor: kAccent, foregroundColor: kBg), child: const Text('Ya, keluar')),
        ],
      ),
    );
    if (confirmed != true || !context.mounted) return;
    final api = context.read<ApiClient>();
    final serverOk = await api.logout();
    if (!context.mounted) return;
    Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const LoginScreen()), (route) => false);
    if (!serverOk) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Keluar lokal berhasil; sesi server mungkin masih aktif.')));
    }
  }
}

/// Baris informasi non-interaktif (bukan tombol).
class _InfoRow extends StatelessWidget {
  const _InfoRow({required this.icon, required this.title, required this.subtitle});

  final IconData icon;
  final String title;
  final String subtitle;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      child: Row(
        children: [
          Icon(icon, color: kMuted),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: const TextStyle(color: kInk, fontWeight: FontWeight.w700)),
                Text(subtitle, style: const TextStyle(color: kMuted, fontSize: 12)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
