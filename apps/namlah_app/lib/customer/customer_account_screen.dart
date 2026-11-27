import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../cart.dart';
import '../home_shell_scope.dart';
import '../models.dart';
import '../saved_accounts.dart';
import 'customer_auth_store.dart';
import '../theme.dart';
import '../widgets/collapsible_banner.dart';
import '../widgets/product_image.dart' show initialsOf;
import '../screens/edit_profil_screen.dart';
import 'change_pin_screen.dart';
import '../screens/cart_screen.dart';
import '../screens/notifikasi_screen.dart';
import 'customer_gate.dart';

/// Akun pelanggan LokalMart — versi ringkas dari AkunScreen Namlah:
/// profil, pesanan, keranjang, keamanan, dan keluar. Tanpa fitur internal koloni.
class CustomerAccountScreen extends StatelessWidget {
  const CustomerAccountScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final identity = api.identity;
    final cart = context.watch<CartStore>();
    final shell = HomeShellScope.of(context);

    return Column(
      children: [
        CollapsibleBanner(
          title: shell.title,
          subtitle: shell.subtitle,
        ),
        Expanded(
          child: ListView(
            padding: const EdgeInsets.fromLTRB(14, 16, 14, 130),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Row(
                    children: [
                      CircleAvatar(
                        radius: 34,
                        backgroundColor: kDeep,
                        child: Text(initialsOf(identity?.name ?? 'Pelanggan'), style: const TextStyle(color: kGold, fontWeight: FontWeight.w900, fontSize: 20)),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(identity?.name ?? 'Pelanggan LokalMart', style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w900, color: kDeep)),
                            if (identity?.login != null) Text(identity!.login!, style: const TextStyle(fontSize: 11, color: kMuted)),
                            const SizedBox(height: 6),
                            const Wrap(
                              spacing: 6,
                              runSpacing: 4,
                              children: [_Tag('Pelanggan LokalMart', Color(0xFFFBF3D9), Color(0xFF8A5A00))],
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Card(
                child: Column(
                  children: [
                    ListTile(
                      leading: const Icon(Icons.edit_rounded, color: kGreen),
                      title: const Text('Edit Profil'),
                      subtitle: const Text('Nama, foto, dan nomor telepon'),
                      trailing: const Icon(Icons.chevron_right_rounded),
                      onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const EditProfilScreen())),
                    ),
                    const Divider(height: 1, indent: 56),
                    ListTile(
                      leading: const Icon(Icons.pin_rounded, color: kDeep),
                      title: const Text('Ganti PIN'),
                      subtitle: const Text('PIN 4 atau 6 digit — sama dengan password Anda'),
                      trailing: const Icon(Icons.chevron_right_rounded),
                      onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const ChangePinScreen())),
                    ),
                    const Divider(height: 1, indent: 56),
                    ListTile(
                      leading: const Icon(Icons.notifications_outlined, color: kGold),
                      title: const Text('Notifikasi'),
                      subtitle: const Text('Pesanan, komentar, dan kabar toko'),
                      trailing: const Icon(Icons.chevron_right_rounded),
                      onTap: () => Navigator.of(context).push(MaterialPageRoute(
                        builder: (_) => NotifikasiScreen(
                          onOpenKomunitas: () => _notNamlah(context),
                          onOpenAktivitas: () => _notNamlah(context),
                        ),
                      )),
                    ),
                    const Divider(height: 1, indent: 56),
                    ListTile(
                      leading: const Icon(Icons.shopping_basket_rounded, color: kDeep),
                      title: const Text('Isi keranjang'),
                      subtitle: Text(cart.items.isEmpty ? 'Kosong' : '${cart.count} item · ${rupiah(cart.total)}'),
                      trailing: const Icon(Icons.chevron_right_rounded),
                      onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const CartScreen())),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 12),
              Card(
                child: Column(
                  children: [
                    const ListTile(
                      leading: Icon(Icons.verified_rounded, color: kGreen),
                      title: Text('LokalMart untuk Android & Web'),
                      subtitle: Text('Versi 0.4.0 (build 5) · Portal pelanggan · Sistem of record: Odoo · PT Lokal Karya Bakti'),
                    ),
                    const Divider(height: 1, indent: 56),
                    ListTile(
                      leading: const Icon(Icons.cleaning_services_outlined, color: kDeep),
                      title: const Text('Hapus data lokal'),
                      subtitle: const Text('Hapus cookie sesi, keranjang, dan akun tersimpan di perangkat ini.'),
                      onTap: () => _confirm(context, 'Hapus data lokal?', 'Keranjang, sesi, PIN tersimpan, dan akun di perangkat ini akan dihapus. Anda bisa daftar ulang / masuk dengan HP + PIN.', () async {
                        await cart.clear();
                        await api.clearLocalSessionData();
                        await const SavedAccountsService().clear();
                        await const CustomerAuthStore().unbind();
                        if (context.mounted) {
                          Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const CustomerGate()), (route) => false);
                        }
                      }),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 12),
              Card(
                color: const Color(0xFFFBE9E4),
                child: ListTile(
                  leading: const Icon(Icons.logout_rounded, color: Color(0xFFB3372A)),
                  title: const Text('Keluar', style: TextStyle(color: Color(0xFFB3372A), fontWeight: FontWeight.w900)),
                  subtitle: const Text('Tutup sesi & lepas tautan akun dari HP ini.'),
                  onTap: () => _confirm(context, 'Keluar dari LokalMart?', 'Sesi ditutup dan akun dilepas dari HP ini. Anda bisa daftar ulang / masuk lagi dengan HP + PIN.', () async {
                    await api.logout();
                    await const CustomerAuthStore().unbind();
                    if (context.mounted) {
                      Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const CustomerGate()), (route) => false);
                    }
                  }),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  static void _notNamlah(BuildContext context) {
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Komunitas & aktivitas koloni tersedia di aplikasi Namlah.')));
  }

  static void _confirm(BuildContext context, String title, String message, Future<void> Function() onConfirm) {
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(title),
        content: Text(message),
        actions: [
          TextButton(onPressed: () => Navigator.of(context).pop(), child: const Text('Batal')),
          FilledButton.tonalIcon(onPressed: () async { Navigator.of(context).pop(); await onConfirm(); }, icon: const Icon(Icons.check_rounded), label: const Text('Ya, lanjut')),
        ],
      ),
    );
  }
}

class _Tag extends StatelessWidget {
  const _Tag(this.text, this.bg, this.fg);

  final String text;
  final Color bg;
  final Color fg;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
        decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(8)),
        child: Text(text, style: TextStyle(color: fg, fontSize: 10, fontWeight: FontWeight.w800)),
      );
}
