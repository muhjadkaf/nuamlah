import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';
import '../widgets/discuss_cookie.dart';
import '../widgets/discuss_embed.dart';
import 'komunitas_native_screen.dart';

/// Komunitas — obrolan & forum koloni berbasis **Odoo Discuss**.
///
/// Semua platform (web/Android/iOS): Superapp Komunitas **native**
/// (Kabar/Artikel/Forum/Channel/Pesan + panggilan LiveKit lewat /api/livekit/token).
/// Escape hatch: build dengan `--dart-define=KOMUNITAS_EMBED=true` untuk kembali
/// ke embed OWL Discuss (iframe/WebView) bila native bermasalah.
class KomunitasScreen extends StatefulWidget {
  const KomunitasScreen({super.key});

  @override
  State<KomunitasScreen> createState() => _KomunitasScreenState();
}

class _KomunitasScreenState extends State<KomunitasScreen> {
  static const _embed = bool.fromEnvironment('KOMUNITAS_EMBED', defaultValue: false);
  final _banner = BannerCollapseController();
  List<DiscussCookie>? _cookies;
  bool _loading = true;
  String _discussUrl = '';

  @override
  void initState() {
    super.initState();
    if (_embed) {
      _loadCookies();
    } else {
      _loading = false;
    }
  }

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }

  Future<void> _loadCookies() async {
    final api = context.read<ApiClient>();
    _discussUrl = '${api.baseUrl}/discuss';
    try {
      final cookies = await api.cookiesFor(api.baseUrl);
      if (!mounted) return;
      setState(() {
        _cookies = cookies.map((c) => DiscussCookie(name: c.name, value: c.value)).toList();
        _loading = false;
      });
    } catch (e) {
      debugPrint('KomunitasScreen: gagal memuat cookie sesi: $e');
      if (!mounted) return;
      setState(() {
        _cookies = const [];
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final api = context.watch<ApiClient>();
    final identity = api.identity;
    final name = (identity?.name?.trim().isNotEmpty ?? false) ? identity!.name!.trim() : 'Semut';
    final koloni = identity?.koloniCode?.trim() ?? '';
    final semutId = identity?.semutId ?? '';
    final role = identity?.roleCode ?? '';

    Widget heroBanner() => AppHeroBanner(
          controller: _banner,
          name: name,
          koloni: koloni,
          role: role,
          semutId: semutId,
          pageTitle: 'Komunitas',
          onBack: () => Navigator.of(context).maybePop(),
        );

    if (!_embed) {
      return ColoredBox(
        color: kCream,
        child: Column(
          children: [
            heroBanner(),
            const Expanded(child: KomunitasNativeScreen()),
          ],
        ),
      );
    }

    if (!_loading) {
      return ColoredBox(
        color: kCream,
        child: Column(
          children: [
            heroBanner(),
            Expanded(child: DiscussFrame(url: _discussUrl, cookies: _cookies ?? const [])),
          ],
        ),
      );
    }
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          heroBanner(),
          const Expanded(child: Center(child: CircularProgressIndicator(color: kGreen))),
        ],
      ),
    );
  }
}
