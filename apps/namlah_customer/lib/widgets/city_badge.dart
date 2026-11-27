import 'package:flutter/material.dart';

import '../theme.dart';

/// Badge "Tersedia di: Jember, Malang (+3)" — dipakai kartu & detail produk jastip.
class CityBadge extends StatelessWidget {
  const CityBadge({super.key, required this.cities, this.expanded = false});

  final List<String> cities;
  final bool expanded;

  @override
  Widget build(BuildContext context) {
    final visible = cities.where((c) => c.trim().isNotEmpty).toList();
    if (visible.isEmpty) return const SizedBox.shrink();
    final label = visible.length <= 3 ? 'Tersedia di: ${visible.join(', ')}' : 'Tersedia di: ${visible.take(2).join(', ')} (+${visible.length - 2})';
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Icon(Icons.location_on_rounded, size: 11, color: kGold),
        const SizedBox(width: 4),
        Flexible(
          child: Text(
            expanded ? 'Tersedia di: ${visible.join(', ')}' : label,
            maxLines: expanded ? 6 : 1,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(fontSize: 9.5, color: kGold, fontWeight: FontWeight.w700, height: 1.2),
          ),
        ),
      ],
    );
  }
}
