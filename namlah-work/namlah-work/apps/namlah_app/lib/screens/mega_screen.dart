import 'package:flutter/material.dart';
import '../widgets/friendly_error.dart';
import 'package:namlah_shared/namlah_shared.dart';
import 'package:provider/provider.dart';

import '../api_client.dart';
import '../models.dart';
import '../theme.dart';
import '../widgets/empty_state.dart';
import '../widgets/product_image.dart';
import '../widgets/hero_banner.dart';

/// Kurasi katalog Mega Koloni (`GET/POST /api/koloni/mega-picks`).
class MegaScreen extends StatefulWidget {
  const MegaScreen({super.key});

  @override
  State<MegaScreen> createState() => _MegaScreenState();
}

class _MegaScreenState extends State<MegaScreen> {
  final _banner = BannerCollapseController();

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }
  List<MegaCandidate> _candidates = const [];
  bool _loading = true;
  String? _error;
  final Set<int> _busy = {};

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final candidates = await context.read<ApiClient>().fetchMegaCandidates();
      if (!mounted) return;
      setState(() {
        _candidates = candidates;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = friendlyError(e);
        _loading = false;
      });
    }
  }

  Future<void> _toggle(MegaCandidate item, bool active) async {
    setState(() => _busy.add(item.submissionId));
    final result = await context.read<ApiClient>().toggleMegaPick(item.submissionId, active);
    if (!mounted) return;
    setState(() => _busy.remove(item.submissionId));
    if (result.ok) {
      await _load();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(result.error ?? 'Kurasi gagal.')));
    }
  }

  @override
  Widget build(BuildContext context) {
    final curated = _candidates.where((c) => c.curated).toList();
    final queue = _candidates.where((c) => !c.curated).toList();

    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Kurasi Mega',
            onBack: () => Navigator.of(context).maybePop(),
            trailing: [
              HeroIconButton(icon: Icons.refresh_rounded, onTap: _load, tooltip: 'Muat ulang'),
            ],
          ),
          Expanded(
            child: Scaffold(
      body: _loading
          ? const Center(child: CircularProgressIndicator(color: kGreen))
          : _error != null
              ? EmptyState(icon: '🔒', title: 'Kurasi tidak tersedia', description: _error!, actionLabel: 'Muat ulang', onAction: _load)
              : RefreshIndicator(
                  onRefresh: _load,
                  color: kGreen,
                  child: ListView(
                    padding: const EdgeInsets.fromLTRB(14, 14, 14, 20),
                    children: [
                      Text('ANTREAN KURASI · ${queue.length}', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w900, color: kGreen, letterSpacing: 0.6)),
                      const SizedBox(height: 8),
                      if (queue.isEmpty) const Text('Tidak ada antrean — semua sudah dikurasi.', style: TextStyle(fontSize: 11, color: kMuted)),
                      for (final item in queue) _candidateCard(item),
                      const SizedBox(height: 16),
                      Text('SUDAH TAYANG · ${curated.length}', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w900, color: kGreen, letterSpacing: 0.6)),
                      const SizedBox(height: 8),
                      if (curated.isEmpty) const Text('Belum ada kurasi tayang.', style: TextStyle(fontSize: 11, color: kMuted)),
                      for (final item in curated) _candidateCard(item),
                      const SizedBox(height: 12),
                      const Text('Tayang di Mega · terlihat semua koloni anak.', style: TextStyle(fontSize: 10, color: kMuted)),
                    ],
                  ),
                ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _candidateCard(MegaCandidate item) {
    final isBusy = _busy.contains(item.submissionId);
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              ProductImage(image: item.image, width: 52, height: 52, borderRadius: BorderRadius.circular(12)),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(item.name, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w800, color: kDeep)),
                    Text([if (item.storeName.isNotEmpty) item.storeName, item.sourceKoloniCode].join(' · '), style: const TextStyle(fontSize: 10, color: kMuted)),
                    Text(item.formattedPrice.isNotEmpty ? item.formattedPrice : rupiah(item.price), style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: kGreen)),
                  ],
                ),
              ),
              Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (isBusy) const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2, color: kGreen)),
                  Switch(
                    value: item.curated,
                    activeTrackColor: kGreen,
                    onChanged: isBusy ? null : (value) => _toggle(item, value),
                  ),
                  Text(item.curated ? 'Tayang' : 'Belum tayang', style: const TextStyle(fontSize: 9, color: kMuted)),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
