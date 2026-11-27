import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../home_shell_scope.dart';
import '../services/trip_link.dart';
import 'aktivitas_screen.dart';
import 'akun_screen.dart';
import 'beranda_screen.dart';
import 'komunitas_screen.dart';
import 'notifikasi_screen.dart';

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _unread = 0;
  bool _collapsed = false;
  double _scrollAccum = 0;

  @override
  void initState() {
    super.initState();
    _refreshUnread();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      TripLink.openPendingIfAny(context);
    });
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
      debugPrint('HomeShell: gagal memuat notifikasi: $e');
    }
  }

  void _openNotifikasi() async {
    await Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => NotifikasiScreen(
        onOpenKomunitas: () {
          Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const KomunitasScreen()));
        },
        onOpenAktivitas: () {
          Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const AktivitasScreen()));
        },
      ),
    ));
    _refreshUnread();
  }

  void _toggleCollapsed() => setState(() {
        _collapsed = !_collapsed;
        _scrollAccum = 0;
      });

  Route _push(Widget screen) => MaterialPageRoute(builder: (_) => screen);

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
    final koloni = api.identity?.koloniCode ?? 'Koloni';

    return HomeShellScope(
      collapsed: _collapsed,
      onToggleCollapsed: _toggleCollapsed,
      unread: _unread,
      onOpenNotifikasi: _openNotifikasi,
      onOpenKomunitas: () => Navigator.of(context).push(_push(const KomunitasScreen())),
      onOpenAktivitas: () => Navigator.of(context).push(_push(const AktivitasScreen())),
      onOpenAkun: () => Navigator.of(context).push(_push(const AkunScreen())),
      onSelectTab: (_) {}, // backward compat — tab tidak dipakai lagi (semua via Beranda)
      selectedTab: 0,
      title: 'Beranda',
      subtitle: koloni,
      child: Scaffold(
        appBar: null,
        body: NotificationListener<ScrollNotification>(
          onNotification: _onScroll,
          child: const BerandaScreen(),
        ),
      ),
    );
  }
}

// backup restore test