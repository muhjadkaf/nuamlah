import 'package:flutter/material.dart';

import 'package:namlah_shared/namlah_shared.dart'
    show AngkotRoute, kAngkotRoutes, angkotRouteDistanceKm, angkotRouteDurationMin, angkotRouteFare, rupiah;

import '../theme.dart';
import 'map_screen.dart';
import '../widgets/hero_banner.dart';

/// Transportasi — rute & tarif angkutan kota Jember (angkot + DAMRI/AKDP),
/// dihitung langsung dari poligon resmi rute (Wikimedia, ODbL-1.0).
/// Warna rute sama dengan yang tampil di Peta Koloni.
class TransportasiScreen extends StatefulWidget {
  const TransportasiScreen({super.key});

  @override
  State<TransportasiScreen> createState() => _TransportasiScreenState();
}

class _TransportasiScreenState extends State<TransportasiScreen> {
  final _banner = BannerCollapseController();

  @override
  void dispose() {
    _banner.dispose();
    super.dispose();
  }
  String _filter = 'all'; // all | kota | akdp

  bool _isAkdp(AngkotRoute r) => r.code.toUpperCase().startsWith('DAMRI');

  List<AngkotRoute> get _visible => switch (_filter) {
        'kota' => kAngkotRoutes.where((r) => !_isAkdp(r)).toList(),
        'akdp' => kAngkotRoutes.where(_isAkdp).toList(),
        _ => kAngkotRoutes,
      };

  Color _color(AngkotRoute r) {
    final hex = r.color.replaceFirst('#', '');
    final value = int.tryParse(hex.length == 6 ? 'FF$hex' : hex, radix: 16);
    return value != null ? Color(value) : kGreen;
  }

  @override
  Widget build(BuildContext context) {
    final kotaCount = kAngkotRoutes.where((r) => !_isAkdp(r)).length;
    final akdpCount = kAngkotRoutes.length - kotaCount;
    return ColoredBox(
      color: kCream,
      child: Column(
        children: [
          AppHeroBanner(
            controller: _banner,
            pageTitle: 'Transportasi',
            onBack: () => Navigator.of(context).maybePop(),
          ),
          Expanded(
            child: Scaffold(
      body: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Container(
            width: double.infinity,
            padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
            decoration: const BoxDecoration(color: kDeep, border: Border(bottom: BorderSide(color: kGold, width: 2))),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Moda Kota — Jember & Ambulu–Candipuro', style: TextStyle(color: Color(0xFFB9CDC0), fontSize: 11, fontWeight: FontWeight.w700, letterSpacing: 0.8)),
                const SizedBox(height: 4),
                Text(
                  '$kotaCount rute angkot kota · $akdpCount rute DAMRI/AKDP terdaftar',
                  style: const TextStyle(color: kCream, fontSize: 15, fontWeight: FontWeight.w900),
                ),
                const SizedBox(height: 2),
                const Text('Tarif referensi — konfirmasi ke operator / Dinas Perhubungan Jember.', style: TextStyle(color: Color(0xFFB9CDC0), fontSize: 10)),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 10, 12, 0),
            child: SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(
                children: [
                  for (final (value, label) in const [
                    ('all', 'Semua'),
                    ('kota', 'Angkot Kota'),
                    ('akdp', 'DAMRI / AKDP'),
                  ])
                    Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: ChoiceChip(
                        label: Text(label),
                        selected: _filter == value,
                        onSelected: (_) => setState(() => _filter = value),
                      ),
                    ),
                ],
              ),
            ),
          ),
          Expanded(
            child: ListView.separated(
              padding: const EdgeInsets.fromLTRB(12, 10, 12, 30),
              itemCount: _visible.length,
              separatorBuilder: (_, __) => const SizedBox(height: 8),
              itemBuilder: (context, i) {
                final route = _visible[i];
                final km = angkotRouteDistanceKm(route);
                final min = angkotRouteDurationMin(km, isAkdp: _isAkdp(route));
                final fare = angkotRouteFare(route);
                return Material(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(14),
                  child: InkWell(
                    onTap: () => _showRouteSheet(route),
                    borderRadius: BorderRadius.circular(14),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                      child: Row(
                        children: [
                          Container(
                            width: 46,
                            height: 46,
                            alignment: Alignment.center,
                            decoration: BoxDecoration(color: _color(route), borderRadius: BorderRadius.circular(11), border: Border.all(color: kInk, width: 1.4)),
                            child: Text(route.code, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 13)),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(route.relation, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 12.5, color: kInk, height: 1.3)),
                                const SizedBox(height: 2),
                                Text('${_isAkdp(route) ? 'DAMRI' : 'Angkot'} · ${km.toStringAsFixed(1)} km · ±$min mnt · ${rupiah(fare)}', style: const TextStyle(fontSize: 10.5, color: kMuted, fontWeight: FontWeight.w600)),
                              ],
                            ),
                          ),
                          const Icon(Icons.chevron_right_rounded, color: kMuted),
                        ],
                      ),
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
            ),
          ),
        ],
      ),
    );
  }

  void _showRouteSheet(AngkotRoute route) {
    final km = angkotRouteDistanceKm(route);
    final min = angkotRouteDurationMin(km, isAkdp: _isAkdp(route));
    final fare = angkotRouteFare(route);
    showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (sheetContext) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 4, 20, 18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  Container(
                    width: 48,
                    height: 48,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(color: _color(route), borderRadius: BorderRadius.circular(11), border: Border.all(color: kInk, width: 1.4)),
                    child: Text(route.code, style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w900, fontSize: 14)),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(route.relation, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 14, color: kInk)),
                        Text(_isAkdp(route) ? 'DAMRI / AKDP — antar kota' : 'Angkot kota', style: const TextStyle(fontSize: 11, color: kMuted, fontWeight: FontWeight.w700)),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              Row(
                children: [
                  _Stat(label: 'JARAK', value: '${km.toStringAsFixed(1)} km'),
                  const SizedBox(width: 8),
                  _Stat(label: '± WAKTU', value: '$min mnt'),
                  const SizedBox(width: 8),
                  _Stat(label: 'TARIF', value: rupiah(fare)),
                ],
              ),
              const SizedBox(height: 14),
              FilledButton.icon(
                onPressed: () {
                  Navigator.of(sheetContext).pop();
                  Navigator.of(context).push(MaterialPageRoute(builder: (_) => const MapScreen()));
                },
                style: FilledButton.styleFrom(backgroundColor: kDeep),
                icon: const Icon(Icons.map_rounded, size: 18),
                label: const Text('Lihat rute di Peta Koloni', style: TextStyle(fontWeight: FontWeight.w800)),
              ),
              const SizedBox(height: 6),
              const Text('Data rute: Dinas Perhubungan / Wikimedia Commons (ODbL-1.0).', textAlign: TextAlign.center, style: TextStyle(fontSize: 9.5, color: kMuted)),
            ],
          ),
        ),
      ),
    );
  }
}

class _Stat extends StatelessWidget {
  const _Stat({required this.label, required this.value});
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 6),
        decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE4E8DE))),
        child: Column(
          children: [
            Text(label, style: const TextStyle(fontSize: 9, fontWeight: FontWeight.w800, color: kMuted, letterSpacing: 0.7)),
            const SizedBox(height: 2),
            Text(value, style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w900, color: kDeep)),
          ],
        ),
      ),
    );
  }
}
