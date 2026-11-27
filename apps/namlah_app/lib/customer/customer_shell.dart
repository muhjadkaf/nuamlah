import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../home_shell_scope.dart';
import '../screens/notifikasi_screen.dart';
import '../theme.dart';
import 'customer_account_screen.dart';
import 'customer_home_screen.dart';
import 'customer_katalog_screen.dart';
import 'customer_orders_screen.dart';

/// Shell aplikasi pelanggan LokalMart (customer portal).
/// Tab: Katalog · Pesanan Saya · Akun. Keranjang diakses lewat FAB di Katalog
/// atau tile "Isi keranjang" di Akun (CartScreen punya AppBar & bar total
/// sendiri — tidak cocok jadi tab di bawah nav mengambang).
class CustomerShell extends StatefulWidget {
  const CustomerShell({super.key});

  @override
  State<CustomerShell> createState() => _CustomerShellState();
}

class _CustomerShellState extends State<CustomerShell> {
  int _index = 0;
  int _unread = 0;
  bool _collapsed = false;
  double _scrollAccum = 0;

  static const _titles = ['Beranda', 'Katalog LokalMart', 'Pesanan Saya', 'Akun'];

  @override
  void initState() {
    super.initState();
    _refreshUnread();
  }

  Future<void> _refreshUnread() async {
    final api = context.read<ApiClient>();
    try {
      final last = await api.lastReadTimes();
      final counts = await api.fetchUnread(
        chatSince: last['chat']?.isNotEmpty == true ? last['chat'] : null,
        forumSince: last['forum']?.isNotEmpty == true ? last['forum'] : null,
        articleSince: last['article']?.isNotEmpty == true ? last['article'] : null,
      );
      if (!mounted) return;
      setState(() => _unread = counts.total);
    } catch (e) {
      // Biarkan badge terakhir yang valid — jangan klaim "semua terbaca".
      debugPrint('CustomerShell: gagal memuat notifikasi: $e');
    }
  }

  void _openNotifikasi() async {
    await Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => NotifikasiScreen(
        onOpenKomunitas: () {
          Navigator.of(context).pop();
          _notNamlah();
        },
        onOpenAktivitas: () {
          Navigator.of(context).pop();
          _notNamlah();
        },
      ),
    ));
    _refreshUnread();
  }

  void _notNamlah() {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Komunitas & aktivitas koloni tersedia di aplikasi Namlah.')));
  }

  void _toggleCollapsed() => setState(() {
        _collapsed = !_collapsed;
        _scrollAccum = 0;
      });

  bool _onScroll(ScrollNotification notification) {
    if (notification.metrics.axis != Axis.vertical) return false;
    if (notification is ScrollUpdateNotification) {
      final delta = notification.scrollDelta;
      if (delta == null) return false;
      _scrollAccum = (_scrollAccum + delta).clamp(-120.0, 120.0);
      if (delta > 0 && _scrollAccum >= 80 && !_collapsed) {
        setState(() {
          _collapsed = true;
          _scrollAccum = 0;
        });
      } else if (delta < 0 && _scrollAccum <= -40 && _collapsed) {
        setState(() {
          _collapsed = false;
          _scrollAccum = 0;
        });
      }
    } else if (notification is ScrollEndNotification) {
      _scrollAccum = 0;
    }
    return false;
  }

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final koloni = api.identity?.koloniCode;
    final subtitle = koloni?.isNotEmpty == true ? 'Koloni $koloni' : 'Belanja produk koloni';

    return HomeShellScope(
      collapsed: _collapsed,
      onToggleCollapsed: _toggleCollapsed,
      unread: _unread,
      onOpenNotifikasi: _openNotifikasi,
      onOpenKomunitas: _notNamlah,
      onOpenAktivitas: _notNamlah,
      onOpenAkun: () => setState(() => _index = 3),
      onSelectTab: (i) => setState(() => _index = i),
      selectedTab: _index,
      title: _titles[_index],
      subtitle: subtitle,
      brand: 'LOKALMART',
      emblem: '🛒',
      child: Scaffold(
        appBar: null,
        body: Stack(
          children: [
            Positioned.fill(
              child: NotificationListener<ScrollNotification>(
                onNotification: _onScroll,
                child: IndexedStack(
                  index: _index,
                  children: [
                  const CustomerHomeScreen(),
                  const CustomerKatalogScreen(),
                  const CustomerOrdersScreen(),
                  const CustomerAccountScreen(),
                ],
                ),
              ),
            ),
            Positioned(
              left: 0,
              right: 0,
              bottom: 0,
              child: DecoratedBox(
                decoration: kDark
                    ? const BoxDecoration()
                    : const BoxDecoration(
                        gradient: LinearGradient(
                          begin: Alignment.topCenter,
                          end: Alignment.bottomCenter,
                          colors: [Color(0x00FFFDF7), Color(0xB3FFFDF7)],
                        ),
                      ),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    SizedBox(height: kDark ? 0 : 28),
                    NavigationBar(
                      selectedIndex: _index,
                      onDestinationSelected: (value) => setState(() {
                        _index = value;
                        _scrollAccum = 0;
                      }),
                      destinations: const [
                        NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home_rounded), label: 'Beranda'),
                        NavigationDestination(icon: Icon(Icons.storefront_outlined), selectedIcon: Icon(Icons.storefront_rounded), label: 'Katalog'),
                        NavigationDestination(icon: Icon(Icons.receipt_long_outlined), selectedIcon: Icon(Icons.receipt_long_rounded), label: 'Pesanan'),
                        NavigationDestination(icon: Icon(Icons.person_outline_rounded), selectedIcon: Icon(Icons.person_rounded), label: 'Akun'),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
