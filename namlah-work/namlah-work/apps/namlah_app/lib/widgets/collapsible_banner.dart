import 'package:flutter/material.dart';

import '../home_shell_scope.dart';
import '../theme.dart';

/// Top banner expanded/minimized — mirror Figma `top-banner-expanded` + `top-banner-minimized`.
///
/// Expanded: emblem semut + eyebrow NAMLAH + judul,
/// lalu slot [expandedChild] (kontrol per tab), lalu handle bar gold yang bisa di-tap untuk
/// menciutkan banner.
/// Minimized (56px): emblem kecil + judul satu baris + chevron gold untuk expand.
class CollapsibleBanner extends StatelessWidget {
  final String title;
  final String? subtitle;
  final Widget? expandedChild;

  /// Eyebrow brand & emblem diambil dari [HomeShellScope] (`brand`/`emblem`).
  const CollapsibleBanner({
    super.key,
    required this.title,
    this.subtitle,
    this.expandedChild,
  });

  @override
  Widget build(BuildContext context) {
    final shell = HomeShellScope.of(context);
    return Material(
      color: Colors.transparent,
      child: AnimatedSize(
        duration: const Duration(milliseconds: 240),
        curve: Curves.easeOutCubic,
        alignment: Alignment.topCenter,
        child: shell.collapsed
          ? _MiniBar(shell: shell, title: title, emblem: shell.emblem)
          : _Expanded(shell: shell, title: title, subtitle: subtitle, expandedChild: expandedChild, brand: shell.brand, emblem: shell.emblem),
      ),
    );
  }
}

class _Emblem extends StatelessWidget {
  final double size;
  final double fontSize;
  final String emblem;

  const _Emblem({required this.size, required this.fontSize, this.emblem = '🐜'});

  @override
  Widget build(BuildContext context) => Container(
        width: size,
        height: size,
        decoration: BoxDecoration(color: kGreen, borderRadius: BorderRadius.circular(size * 0.38)),
        alignment: Alignment.center,
        child: Text(emblem, style: TextStyle(fontSize: fontSize)),
      );
}

class _Expanded extends StatelessWidget {
  final HomeShellScope shell;
  final String title;
  final String? subtitle;
  final Widget? expandedChild;
  final String brand;
  final String emblem;

  const _Expanded({required this.shell, required this.title, this.subtitle, this.expandedChild, this.brand = 'NAMLAH', this.emblem = '🐜'});

  @override
  Widget build(BuildContext context) {
    final koloni = subtitle;

    return DecoratedBox(
      decoration: const BoxDecoration(
        borderRadius: BorderRadius.only(bottomLeft: Radius.circular(37), bottomRight: Radius.circular(37)),
        color: kDeep,
      ),
      child: SafeArea(
        bottom: false,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 8, 0),
              child: Row(
                children: [
                  _Emblem(size: 40, fontSize: 19, emblem: emblem),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          koloni == null || koloni.isEmpty ? brand : '$brand · ${koloni.toUpperCase()}',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(color: kGold, fontSize: 8.5, fontWeight: FontWeight.w800, letterSpacing: 1.6),
                        ),
                        Text(
                          title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(color: kCream, fontSize: 17, fontWeight: FontWeight.w900, height: 1.2),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            if (expandedChild != null) expandedChild!,
            // Handle minimize — bar gold di dasar banner
            Semantics(
              button: true,
              label: 'Ciutkan banner',
              child: GestureDetector(
                onTap: shell.onToggleCollapsed,
                behavior: HitTestBehavior.opaque,
                child: const SizedBox(
                  height: 14,
                  width: double.infinity,
                  child: Center(
                    child: SizedBox(
                      width: 32,
                      height: 4,
                      child: DecoratedBox(
                        decoration: BoxDecoration(color: kGold, borderRadius: BorderRadius.all(Radius.circular(2))),
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _MiniBar extends StatelessWidget {
  final HomeShellScope shell;
  final String title;
  final String emblem;

  const _MiniBar({required this.shell, required this.title, this.emblem = '🐜'});

  @override
  Widget build(BuildContext context) {
    return DecoratedBox(
      decoration: const BoxDecoration(
        borderRadius: BorderRadius.only(bottomLeft: Radius.circular(37), bottomRight: Radius.circular(37)),
        color: kDeep,
      ),
      child: SafeArea(
        bottom: false,
        child: InkWell(
          onTap: shell.onToggleCollapsed,
          child: SizedBox(
            height: 52,
            child: Row(
              children: [
                const SizedBox(width: 16),
                _Emblem(size: 30, fontSize: 14, emblem: emblem),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    title,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(color: kCream, fontSize: 13.5, fontWeight: FontWeight.w800),
                  ),
                ),
                IconButton(
                  onPressed: shell.onToggleCollapsed,
                  tooltip: 'Perluas banner',
                  icon: const Icon(Icons.keyboard_arrow_down_rounded, color: kGold, size: 26),
                ),
                const SizedBox(width: 2),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
