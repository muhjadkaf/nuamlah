import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'buyers_screen.dart';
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
                  radius: 32,
                  backgroundColor: kSurface2,
                  child: Text(_initials(identity?.name ?? identity?.login ?? 'K'), style: const TextStyle(fontFamily: kFontDisplay, color: kInk, fontWeight: FontWeight.w800, fontSize: 20)),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(identity?.name ?? identity?.login ?? 'Kasir', style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 16, color: kInk)),
                      Text(identity?.login ?? '', style: const TextStyle(fontSize: 11, color: kMuted)),
                      const SizedBox(height: 6),
                      Wrap(
                        spacing: 6,
                        runSpacing: 4,
                        children: [
                          if (identity?.semutId?.isNotEmpty == true) _tag(identity!.semutId!, Colors.white, kBg),
                          if (identity?.roleCode?.isNotEmpty == true) _tag('Kasir', kSurface3, kInk),
                          if (identity?.koloniCode?.isNotEmpty == true) _tag('Koloni ${identity!.koloniCode}', kSurface2, kInk),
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
        const Text('PEMBELI', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
        const SizedBox(height: 8),
        Card(
          child: ListTile(
            leading: const Icon(Icons.people_alt_outlined, color: kMuted),
            title: const Text('Pembeli Saya', style: TextStyle(color: kInk, fontWeight: FontWeight.w700)),
            subtitle: const Text('Kontak pembeli tersimpan — dipilih otomatis saat repeat order. Hanya Anda yang bisa mengaksesnya.', style: TextStyle(color: kMuted, fontSize: 12)),
            trailing: const Icon(Icons.chevron_right_rounded, color: kMuted),
            onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const BuyersScreen())),
          ),
        ),
        const SizedBox(height: 12),
        const Text('PENGATURAN & BANTUAN', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
        const SizedBox(height: 8),
        Card(
          child: Column(
            children: [
              ListTile(
                leading: const Icon(Icons.support_agent_rounded, color: kMuted),
                title: const Text('Pusat Bantuan Agen', style: TextStyle(color: kInk, fontWeight: FontWeight.w700)),
                subtitle: const Text('Kendala transaksi? Hubungi jaringan LokalMart.', style: TextStyle(color: kMuted, fontSize: 12)),
                trailing: const Icon(Icons.chevron_right_rounded, color: kMuted),
                onTap: () => _showBantuan(context),
              ),
              const Divider(height: 1, indent: 56),
              ListTile(
                leading: const Icon(Icons.verified_user_outlined, color: kMuted),
                title: const Text('Aturan Kasir Agen', style: TextStyle(color: kInk, fontWeight: FontWeight.w700)),
                subtitle: const Text('Sertakan metode pembayaran di setiap transaksi.', style: TextStyle(color: kMuted, fontSize: 12)),
                trailing: const Icon(Icons.chevron_right_rounded, color: kMuted),
                onTap: () => _showAturan(context),
              ),
              const Divider(height: 1, indent: 56),
              ListTile(
                leading: Icon(identity?.verified == true ? Icons.verified_rounded : Icons.gpp_maybe_outlined, color: identity?.verified == true ? Colors.white : kMuted),
                title: Text(identity?.verified == true ? 'Sesi terverifikasi' : 'Sesi tidak terverifikasi', style: const TextStyle(color: kInk, fontWeight: FontWeight.w700)),
                subtitle: Text(identity?.verified == true ? 'Akun Anda terhubung ke sistem LokalMart. Ketuk untuk periksa ulang.' : 'Sistem LokalMart tidak terjangkau — ketuk untuk coba lagi.', style: const TextStyle(color: kMuted, fontSize: 12)),
                trailing: const Icon(Icons.refresh_rounded, color: kMuted, size: 18),
                onTap: () => _recheckSession(context),
              ),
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
        const Text('Agen LokalMart v0.1.0 · LokalMart — PT LokalMart', textAlign: TextAlign.center, style: TextStyle(fontSize: 10.5, color: kFaint)),
      ],
    );
  }

  static String _initials(String name) {
    final parts = name.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
    if (parts.isEmpty) return 'K';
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
        backgroundColor: kSurface2,
        title: const Text('Pusat Bantuan Agen', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: const Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Untuk kendala transaksi, struk, atau akses aplikasi:', style: TextStyle(color: kInk, fontSize: 12.5)),
            SizedBox(height: 10),
            Text('1. Hubungi penanggung jawab koloni / Ratu Anda.\n2. Bawa nama toko, nomor order, dan waktu transaksi.\n3. Layanan pelanggan LokalMart merespons lewat jaringan koloni — bukan lewat komentar media sosial.', style: TextStyle(color: kMuted, fontSize: 12, height: 1.5)),
          ],
        ),
        actions: [FilledButton(onPressed: () => Navigator.pop(ctx), style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: const Text('Mengerti'))],
      ),
    );
  }

  static Future<void> _showAturan(BuildContext context) async {
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: kSurface2,
        title: const Text('Aturan Kasir Agen', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: const Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('1. Sertakan metode pembayaran di setiap transaksi.\n2. Cetak/bagikan struk setelah pembayaran — struk adalah bukti sah.\n3. Jangan memproses order tanpa barang tersedia.\n4. Harga jual mengikuti harga katalog atau di atasnya — tidak boleh di bawah harga modal.', style: TextStyle(color: kMuted, fontSize: 12, height: 1.6)),
          ],
        ),
        actions: [FilledButton(onPressed: () => Navigator.pop(ctx), style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: const Text('Mengerti'))],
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
        backgroundColor: kSurface2,
        title: const Text('Keluar dari Agen LokalMart?', style: TextStyle(color: kInk, fontWeight: FontWeight.w800)),
        content: const Text('Sesi Anda di perangkat ini akan ditutup.', style: TextStyle(color: kMuted)),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Batal', style: TextStyle(color: kMuted))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: kBg), child: const Text('Ya, keluar')),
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
