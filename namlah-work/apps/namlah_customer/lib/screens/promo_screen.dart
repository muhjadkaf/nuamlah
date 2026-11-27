import 'package:flutter/material.dart';

import '../theme.dart';
import 'katalog_screen.dart';

class PromoScreen extends StatelessWidget {
  const PromoScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.fromLTRB(14, 14, 14, 30),
      children: [
        const Text('PROMO & POIN', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted)),
        const SizedBox(height: 4),
        const Text('Program member LokalMart sedang disiapkan.', style: TextStyle(color: kMuted, fontSize: 12)),
        const SizedBox(height: 16),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Row(children: [Icon(Icons.star_rounded, size: 16, color: kGold), SizedBox(width: 6), Text('POIN LOKALMART', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.2, color: kMuted))]),
                const SizedBox(height: 10),
                const Text('Poin & voucher akan hadir di sini', style: TextStyle(fontFamily: kFontDisplay, fontWeight: FontWeight.w800, fontSize: 20, color: kInk, height: 1.2)),
                const SizedBox(height: 8),
                const Text('Kumpulkan poin dari setiap belanja dan tukar dengan voucher diskon serta gratis ongkir. Fitur ini sedang dalam tahap akhir penyelesaian.', style: TextStyle(color: kMuted, fontSize: 12, height: 1.45)),
                const SizedBox(height: 14),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton.icon(
                    onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const KatalogScreen())),
                    icon: const Icon(Icons.shopping_bag_rounded, size: 18),
                    label: const Text('Belanja Sekarang'),
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 16),
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(color: kSurface2, borderRadius: BorderRadius.circular(16), border: Border.all(color: kLine)),
          child: const Row(
            children: [
              Icon(Icons.info_outline_rounded, size: 18, color: kMuted),
              SizedBox(width: 10),
              Expanded(child: Text('Sementara ini, diskon terbaik otomatis tampil di katalog. Pantau halaman ini untuk info poin member.', style: TextStyle(fontSize: 11.5, color: kMuted, height: 1.4))),
            ],
          ),
        ),
      ],
    );
  }
}
