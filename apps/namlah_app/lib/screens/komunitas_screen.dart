import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../theme.dart';
import '../widgets/hero_banner.dart';
import 'komunitas_native_screen.dart';

/// Komunitas — obrolan & forum koloni berbasis **Odoo Discuss**.
///
/// Semua platform (web/Android/iOS): Superapp Komunitas **native**
/// (Kabar/Artikel/Forum/Channel/Pesan + panggilan LiveKit lewat /api/livekit/token).
/// Tidak ada jalur embed OWL Discuss / iframe WebView dan tidak ada flag build.
class KomunitasScreen extends StatefulWidget {
  const KomunitasScreen({super.key});

  @override
  State<KomunitasScreen> createState() => _KomunitasScreenState();
}

class _KomunitasScreenState extends State<KomunitasScreen> {
  final _banner = BannerCollapseController();

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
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
}
