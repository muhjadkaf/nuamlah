import 'package:flutter/material.dart';

import '../theme.dart';

/// Chip pilihan untuk slot kontrol di dalam banner (latar deep green).
class BannerChip extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;
  final Color? dot;
  final IconData? icon;

  const BannerChip({super.key, required this.label, required this.selected, required this.onTap, this.dot, this.icon});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: Material(
        color: selected ? kCream : Colors.transparent,
        shape: StadiumBorder(side: selected ? BorderSide.none : const BorderSide(color: Color(0x3DFFFDF7))),
        child: InkWell(
          customBorder: const StadiumBorder(),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                if (icon != null) ...[Icon(icon, size: 13, color: selected ? kDeep : const Color(0xFFDCE6DE)), const SizedBox(width: 5)],
                if (dot != null) ...[Container(width: 9, height: 9, decoration: BoxDecoration(color: dot, shape: BoxShape.circle)), const SizedBox(width: 6)],
                Text(
                  label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w700, color: selected ? kDeep : const Color(0xFFDCE6DE)),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Aksen tombol ringan di atas banner gelap (ikon kental, latar transparan).
class BannerIconButton extends StatelessWidget {
  final IconData icon;
  final VoidCallback? onTap;
  final String? tooltip;

  const BannerIconButton({super.key, required this.icon, this.onTap, this.tooltip});

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 38,
      height: 38,
      child: IconButton(
        onPressed: onTap,
        tooltip: tooltip,
        padding: EdgeInsets.zero,
        icon: Icon(icon, size: 19, color: kCream),
      ),
    );
  }
}

/// Dekorasi field putih pill untuk kontrol di dalam banner.
InputDecoration bannerSearchDecoration({required String hintText, Widget? suffixIcon}) => InputDecoration(
      hintText: hintText,
      prefixIcon: const Icon(Icons.search_rounded, size: 18, color: kMuted),
      suffixIcon: suffixIcon,
      isDense: true,
      filled: true,
      fillColor: Colors.white,
      hintStyle: const TextStyle(fontSize: 12, color: kMuted),
      contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      border: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide.none),
      enabledBorder: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide.none),
      focusedBorder: const OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(999)), borderSide: BorderSide(color: kGold, width: 1.6)),
    );
