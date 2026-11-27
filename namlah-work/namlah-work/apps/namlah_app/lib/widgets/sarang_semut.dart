/// Komunitas native — token & widget kecil, selaras dengan `theme.dart` (tema Namlah).
/// Catatan histori: file ini awalnya "SARANG SEMUT" (border ink 2px + hard shadow).
library;

import 'package:flutter/material.dart';

const nkCream = Color(0xFFFFFDF7);
const nkCreamSoft = Color(0xFFFFFDF7);
const nkPaper = Colors.white;
const nkGold = Color(0xFFF0B848);
const nkGoldDeep = Color(0xFFC57A23);
const nkInk = Color(0xFF142018);
const nkGreen = Color(0xFF1F7A4D);
const nkGreenDeep = Color(0xFF0C2F21);
const nkGreenDark = Color(0xFF0C2F21);
const nkMuted = Color(0xFF6B7A6D);
const nkBorder = Color(0xFFE4E8DE);
const nkChipSoft = Color(0xFFEAF1EA);
const nkShadow = Color(0x1F000000);

BoxDecoration nkCardDecoration({
  Color color = nkPaper,
  double radius = 16,
  double shadow = 2,
  Color shadowColor = nkShadow,
}) =>
    BoxDecoration(
      color: color,
      borderRadius: BorderRadius.circular(radius),
      border: Border.all(color: nkBorder, width: 1.4),
      boxShadow: [BoxShadow(color: shadowColor, offset: Offset(0, shadow), blurRadius: 8)],
    );

InputDecoration nkFieldDecoration({
  required String hintText,
  Widget? suffixIcon,
  EdgeInsets contentPadding = const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
}) =>
    InputDecoration(
      hintText: hintText,
      prefixIcon: const Icon(Icons.search_rounded, size: 19, color: nkMuted),
      suffixIcon: suffixIcon,
      isDense: true,
      filled: true,
      fillColor: nkPaper,
      hintStyle: const TextStyle(fontSize: 12, color: nkMuted),
      contentPadding: contentPadding,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: const BorderSide(color: nkBorder)),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: const BorderSide(color: nkBorder)),
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(14), borderSide: const BorderSide(color: nkGreen, width: 1.6)),
    );

/// Avatar lingkaran inisial — clean (tanpa border).
class NkAvatar extends StatelessWidget {
  final String text;
  final double radius;
  final Color background;
  final Color foreground;

  const NkAvatar({super.key, required this.text, this.radius = 18, this.background = nkGreen, this.foreground = Colors.white});

  @override
  Widget build(BuildContext context) {
    return CircleAvatar(
      radius: radius,
      backgroundColor: background,
      child: Text(text, style: TextStyle(color: foreground, fontWeight: FontWeight.w800, fontSize: radius * 0.78)),
    );
  }
}

/// Pill tab — gaya chip tema Namlah (hijau saat terpilih).
class NkTab extends StatelessWidget {
  final String label;
  final IconData icon;
  final bool selected;
  final VoidCallback onTap;

  const NkTab({super.key, required this.label, required this.icon, required this.selected, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        margin: const EdgeInsets.only(right: 8),
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(
          color: selected ? nkGreen : nkChipSoft,
          borderRadius: BorderRadius.circular(999),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 13, color: selected ? Colors.white : nkInk),
            const SizedBox(width: 6),
            Text(label, maxLines: 1, style: TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: selected ? Colors.white : nkInk)),
          ],
        ),
      ),
    );
  }
}

/// Chip pilihan — gaya chip tema Namlah.
class NkChoiceChip extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;

  const NkChoiceChip({super.key, required this.label, required this.selected, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        margin: const EdgeInsets.only(right: 8, bottom: 8),
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
        decoration: BoxDecoration(
          color: selected ? nkGreen : nkChipSoft,
          borderRadius: BorderRadius.circular(999),
        ),
        child: Text(
          label,
          maxLines: 1,
          style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: selected ? Colors.white : nkInk),
        ),
      ),
    );
  }
}
