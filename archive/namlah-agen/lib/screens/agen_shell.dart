import 'package:flutter/material.dart';

import '../theme.dart';
import 'akun_screen.dart';
import 'pos_screen.dart';
import 'riwayat_screen.dart';

class AgenShell extends StatefulWidget {
  const AgenShell({super.key});

  @override
  State<AgenShell> createState() => _AgenShellState();
}

class _AgenShellState extends State<AgenShell> {
  int _index = 0;

  static const _titles = ['Kasir', 'Riwayat', 'Akun'];
  static const _icons = [Icons.point_of_sale_rounded, Icons.receipt_long_rounded, Icons.person_rounded];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            Image.asset('assets/icon/icon.png', width: 30, height: 30),
            const SizedBox(width: 10),
            Text(_titles[_index], style: const TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kInk)),
          ],
        ),
      ),
      body: IndexedStack(
        index: _index,
        children: const [PosScreen(), RiwayatScreen(), AkunScreen()],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (value) => setState(() => _index = value),
        destinations: [
          for (var i = 0; i < _titles.length; i++) NavigationDestination(icon: Icon(_icons[i]), label: _titles[i]),
        ],
      ),
    );
  }
}
