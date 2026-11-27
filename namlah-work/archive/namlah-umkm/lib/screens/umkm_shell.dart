import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import 'beranda_screen.dart';
import 'profil_screen.dart';
import 'produk_screen.dart';
import 'akun_screen.dart';
import 'kurasi_screen.dart';

class UmkmShell extends StatefulWidget {
  const UmkmShell({super.key});

  @override
  State<UmkmShell> createState() => _UmkmShellState();
}

class _UmkmShellState extends State<UmkmShell> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final role = (api.identity?.roleCode ?? '').toLowerCase();
    final isKurator = role == 'ratu' || role == 'admin';

    final titles = ['Beranda', 'Profil Toko', 'Produk', if (isKurator) 'Kurasi', 'Akun'];
    final icons = [Icons.home_rounded, Icons.storefront_rounded, Icons.inventory_2_rounded, if (isKurator) Icons.fact_check_rounded, Icons.person_rounded];
    final pages = [const BerandaScreen(), const ProfilScreen(), const ProdukScreen(), if (isKurator) const KurasiScreen(), const AkunScreen()];
    final safeIndex = _index.clamp(0, titles.length - 1);

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            Image.asset('assets/icon/icon.png', width: 30, height: 30),
            const SizedBox(width: 10),
            Text(titles[safeIndex], style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, letterSpacing: 0.3, color: kInk)),
          ],
        ),
      ),
      body: IndexedStack(
        index: safeIndex,
        children: pages,
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: safeIndex,
        onDestinationSelected: (value) => setState(() => _index = value),
        destinations: [
          for (var i = 0; i < titles.length; i++) NavigationDestination(icon: Icon(icons[i]), label: titles[i]),
        ],
      ),
    );
  }
}
