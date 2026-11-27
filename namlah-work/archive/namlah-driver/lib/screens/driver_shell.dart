import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import 'akun_screen.dart';
import 'hasil_screen.dart';
import 'jobs_screen.dart';
import 'rute_screen.dart';

class DriverShell extends StatefulWidget {
  const DriverShell({super.key});

  @override
  State<DriverShell> createState() => _DriverShellState();
}

class _DriverShellState extends State<DriverShell> {
  int _index = 0;

  static const _titles = ['Pekerjaan', 'Rute', 'Hasil', 'Akun'];

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final koloni = api.identity?.koloniCode ?? 'Koloni';

    return Scaffold(
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(_titles[_index], style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 16)),
            Text('Koloni $koloni', style: const TextStyle(color: Color(0xFFB9CDC0), fontSize: 10.5, fontWeight: FontWeight.w600, height: 1.2)),
          ],
        ),
      ),
      body: IndexedStack(
        index: _index,
        children: const [JobsScreen(), RuteScreen(), HasilScreen(), AkunScreen()],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (value) => setState(() => _index = value),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.inbox_rounded), selectedIcon: Icon(Icons.inbox_rounded), label: 'Pekerjaan'),
          NavigationDestination(icon: Icon(Icons.route_rounded), selectedIcon: Icon(Icons.route_rounded), label: 'Rute'),
          NavigationDestination(icon: Icon(Icons.payments_outlined), selectedIcon: Icon(Icons.payments_rounded), label: 'Hasil'),
          NavigationDestination(icon: Icon(Icons.badge_outlined), selectedIcon: Icon(Icons.badge_rounded), label: 'Akun'),
        ],
      ),
    );
  }
}
