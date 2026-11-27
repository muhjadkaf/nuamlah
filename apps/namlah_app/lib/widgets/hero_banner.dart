import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../theme.dart';

/// Pengendali ciut/expand banner + auto-collapse saat scroll.
/// Pasang `handleScroll` ke `NotificationListener<ScrollNotification>` di body halaman,
/// dan oper controller ke [AppHeroBanner].
class BannerCollapseController extends ChangeNotifier {
  bool _collapsed = false;
  double _accum = 0;

  bool get collapsed => _collapsed;

  void toggle() {
    _collapsed = !_collapsed;
    _accum = 0;
    notifyListeners();
  }

  /// Lebarkan banner bila sedang ciut (mis. untuk fokuskan field pencarian).
  void expand() {
    if (_collapsed) {
      _collapsed = false;
      _accum = 0;
      notifyListeners();
    }
  }

  /// Callback untuk NotificationListener. Mengembalikan false agar listener lain tetap menerima notifikasi.
  bool handleScroll(ScrollNotification notification) {
    if (notification.metrics.axis != Axis.vertical) return false;
    if (notification is ScrollUpdateNotification) {
      final delta = notification.scrollDelta;
      if (delta == null) return false;
      _accum = (_accum + delta).clamp(-120.0, 120.0);
      if (delta > 0 && _accum >= 80 && !_collapsed) {
        _collapsed = true;
        _accum = 0;
        notifyListeners();
      } else if (delta < 0 && _accum <= -40 && _collapsed) {
        _collapsed = false;
        _accum = 0;
        notifyListeners();
      }
    } else if (notification is ScrollEndNotification) {
      _accum = 0;
    }
    return false;
  }
}

/// Hero kuning "Namlah Sarang Semut" — banner atas standar seluruh aplikasi.
///
/// Blok brand seragam (logo kumbang + wordmark + tagline) di kiri, info pengguna
/// di kanan (layar lebar), tombol aksi (mis. search/refresh) di antaranya.
/// Ciut menjadi mini bar 1 baris saat scroll (lihat [BannerCollapseController]).
class AppHeroBanner extends StatelessWidget {
  final BannerCollapseController controller;
  final String name;
  final String koloni;
  final String role;
  final String semutId;

  /// Ikon pencarian di kanan banner; tap akan memanggil callback ini (mis. ekspansi + fokus field).
  final VoidCallback? onSearch;
  final String searchTooltip;

  /// Aksi tambahan (mis. muat ulang) — tampil sebagai tombol bergaya hero.
  final List<Widget> trailing;

  /// Kontrol halaman (field pencarian + chip filter/pengelompokan) yang tampil di dalam hero.
  final Widget? controls;

  /// Bila di-set, hero menampilkan tombol panah kembali di pojok kiri (untuk layar dalam).
  final VoidCallback? onBack;

  /// Judul halaman untuk layar dalam; bila null, hero tampil sebagai brand lockup Beranda.
  final String? pageTitle;

  const AppHeroBanner({
    super.key,
    required this.controller,
    this.name = '',
    this.koloni = '',
    this.role = '',
    this.semutId = '',
    this.onSearch,
    this.searchTooltip = 'Cari & filter',
    this.trailing = const [],
    this.controls,
    this.onBack,
    this.pageTitle,
  });

  @override
  Widget build(BuildContext context) {
    final compact = MediaQuery.of(context).size.width < 700;
    return ListenableBuilder(
      listenable: controller,
      builder: (context, _) {
        return GestureDetector(
          onTap: controller.toggle,
          behavior: HitTestBehavior.opaque,
          child: AnimatedSize(
            duration: const Duration(milliseconds: 240),
            curve: Curves.easeOutCubic,
            alignment: Alignment.topCenter,
            child: controller.collapsed
                ? _MiniBar(
                    controller: controller,
                    name: name,
                    onBack: onBack,
                    pageTitle: pageTitle,
                    onSearch: onSearch,
                    searchTooltip: searchTooltip,
                    trailing: trailing,
                  )
                : _ExpandedHero(
                    controller: controller,
                    name: name,
                    koloni: koloni,
                    role: role,
                    semutId: semutId,
                    compact: compact,
                    onBack: onBack,
                    pageTitle: pageTitle,
                    onSearch: onSearch,
                    searchTooltip: searchTooltip,
                    trailing: trailing,
                    controls: controls,
                  ),
          ),
        );
      },
    );
  }
}

/// Tombol aksi standar hero (kotak cream, border ink, hard shadow) — dipakai untuk aksi tambahan di banner.
class HeroIconButton extends StatelessWidget {
  final IconData icon;
  final VoidCallback? onTap;
  final String tooltip;

  const HeroIconButton({
    super.key,
    required this.icon,
    required this.onTap,
    required this.tooltip,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(left: 8),
      child: Material(
        color: kCream,
        borderRadius: BorderRadius.circular(12),
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(12),
          child: Container(
            width: 42,
            height: 42,
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: kInk, width: 1.8),
              boxShadow: const [
                BoxShadow(
                  color: Color(0x1F000000),
                  offset: Offset(2, 2),
                  blurRadius: 0,
                ),
              ],
            ),
            child: Icon(icon, size: 20, color: kInk),
          ),
        ),
      ),
    );
  }
}

class _ExpandedHero extends StatelessWidget {
  final BannerCollapseController controller;
  final String name;
  final String koloni;
  final String role;
  final String semutId;
  final bool compact;
  final VoidCallback? onBack;
  final String? pageTitle;
  final VoidCallback? onSearch;
  final String searchTooltip;
  final List<Widget> trailing;
  final Widget? controls;

  const _ExpandedHero({
    required this.controller,
    required this.name,
    required this.koloni,
    required this.role,
    required this.semutId,
    required this.compact,
    required this.onBack,
    required this.pageTitle,
    required this.onSearch,
    required this.searchTooltip,
    required this.trailing,
    required this.controls,
  });

  String get _greeting {
    final h = DateTime.now().hour;
    if (h < 11) return 'SELAMAT PAGI';
    if (h < 15) return 'SELAMAT SIANG';
    if (h < 18) return 'SELAMAT SORE';
    return 'SELAMAT MALAM';
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          colors: [Color(0xFFFFF3C9), Color(0xFFFFE89A)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        border: Border(bottom: BorderSide(color: kInk, width: 2.5)),
      ),
      child: SafeArea(
        bottom: false,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: EdgeInsets.fromLTRB(
                compact ? 16 : 28,
                12,
                compact ? 10 : 28,
                10,
              ),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.center,
                children: [
                  if (onBack != null) ...[
                    HeroIconButton(icon: Icons.arrow_back_rounded, onTap: onBack, tooltip: 'Kembali'),
                    const SizedBox(width: 2),
                  ],
                  Container(
                    width: compact ? 66 : 84,
                    height: compact ? 66 : 84,
                    decoration: BoxDecoration(
                      color: kCream,
                      borderRadius: BorderRadius.circular(18),
                      border: Border.all(color: kInk, width: 2.2),
                      boxShadow: const [
                        BoxShadow(
                          color: Color(0x1F000000),
                          offset: Offset(3, 3),
                          blurRadius: 0,
                        ),
                      ],
                    ),
                    alignment: Alignment.center,
                    child: SvgPicture.asset(
                      'assets/icon/queen-ant.svg',
                      width: compact ? 62 : 76,
                      height: compact ? 62 : 76,
                      fit: BoxFit.contain,
                    ),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        if (pageTitle == null) ...[
                          const Text.rich(
                            TextSpan(
                              children: [
                                TextSpan(
                                  text: 'Namlah ',
                                  style: TextStyle(
                                    fontWeight: FontWeight.w900,
                                    fontSize: 24,
                                    color: kInk,
                                  ),
                                ),
                                TextSpan(
                                  text: 'Sarang Semut',
                                  style: TextStyle(
                                    fontWeight: FontWeight.w900,
                                    fontSize: 24,
                                    color: kGreen,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(height: 2),
                          const Text(
                            'Produk lokal resmi PT Lokal Karya Bakti',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              fontSize: 11.5,
                              fontWeight: FontWeight.w700,
                              color: kMuted,
                            ),
                          ),
                        ] else ...[
                          const Text(
                            'NAMLAH SARANG SEMUT',
                            style: TextStyle(
                              fontSize: 8.5,
                              fontWeight: FontWeight.w800,
                              color: kGreen,
                              letterSpacing: 1.4,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            pageTitle!,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontWeight: FontWeight.w900,
                              fontSize: 19,
                              color: kInk,
                              letterSpacing: 0.1,
                              height: 1.15,
                            ),
                          ),
                        ],
                      ],
                    ),
                  ),
                  if (onSearch != null)
                    HeroIconButton(
                      icon: Icons.search_rounded,
                      onTap: onSearch,
                      tooltip: searchTooltip,
                    ),
                  ...trailing,
                  if (!compact && pageTitle == null) ...[
                    const SizedBox(width: 14),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        Text(
                          _greeting,
                          style: const TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w800,
                            color: kDeep,
                            letterSpacing: 1.1,
                          ),
                        ),
                        Text(
                          name.toUpperCase(),
                          style: const TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w900,
                            color: kInk,
                            letterSpacing: 0.4,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            if (koloni.isNotEmpty)
                              HeroChip(label: koloni, active: true),
                            if (role.isNotEmpty)
                              HeroChip(label: role.toUpperCase()),
                            if (semutId.isNotEmpty) HeroChip(label: semutId),
                          ],
                        ),
                      ],
                    ),
                  ],
                ],
              ),
            ),
            if (controls != null)
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
                child: controls!,
              ),
          ],
        ),
      ),
    );
  }
}

class _MiniBar extends StatelessWidget {
  final BannerCollapseController controller;
  final String name;
  final VoidCallback? onBack;
  final String? pageTitle;
  final VoidCallback? onSearch;
  final String searchTooltip;
  final List<Widget> trailing;

  const _MiniBar({
    required this.controller,
    required this.name,
    required this.onBack,
    required this.pageTitle,
    required this.onSearch,
    required this.searchTooltip,
    required this.trailing,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      color: const Color(0xFFFFF3C9),
      decoration: const BoxDecoration(
        border: Border(bottom: BorderSide(color: kInk, width: 2.5)),
      ),
      child: SafeArea(
        bottom: false,
        child: SizedBox(
          height: 54,
          child: Row(
            children: [
              const SizedBox(width: 14),
              if (onBack != null) ...[
                HeroIconButton(
                  icon: Icons.arrow_back_rounded,
                  onTap: onBack,
                  tooltip: 'Kembali',
                ),
                const SizedBox(width: 7),
              ],
              Container(
                width: 32,
                height: 32,
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  color: kCream,
                  borderRadius: BorderRadius.circular(9),
                  border: Border.all(color: kInk, width: 1.5),
                ),
                child: SvgPicture.asset(
                  'assets/icon/queen-ant.svg',
                  width: 28,
                  height: 28,
                  fit: BoxFit.contain,
                ),
              ),
              const SizedBox(width: 9),
              Expanded(
                child: Text(
                  pageTitle ?? 'Namlah Sarang Semut',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w900,
                    color: kInk,
                  ),
                ),
              ),
              if (pageTitle == null && name.isNotEmpty)
                Text(
                  name.toUpperCase(),
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontSize: 10.5,
                    fontWeight: FontWeight.w800,
                    color: kDeep,
                  ),
                ),
              if (onSearch != null)
                HeroIconButton(
                  icon: Icons.search_rounded,
                  onTap: onSearch,
                  tooltip: searchTooltip,
                ),
              ...trailing,
              Semantics(
                button: true,
                label: 'Perluas banner',
                child: GestureDetector(
                  onTap: controller.toggle,
                  behavior: HitTestBehavior.opaque,
                  child: const Padding(
                    padding: EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                    child: Icon(
                      Icons.keyboard_arrow_down_rounded,
                      color: kInk,
                      size: 28,
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Field pencarian standar untuk di dalam hero (putih, border ink, hard shadow).
class HeroSearchField extends StatefulWidget {
  final TextEditingController controller;
  final FocusNode focusNode;
  final String hintText;

  const HeroSearchField({
    super.key,
    required this.controller,
    required this.focusNode,
    required this.hintText,
  });

  @override
  State<HeroSearchField> createState() => _HeroSearchFieldState();
}

class _HeroSearchFieldState extends State<HeroSearchField> {
  @override
  void initState() {
    super.initState();
    widget.controller.addListener(_onChanged);
  }

  @override
  void dispose() {
    widget.controller.removeListener(_onChanged);
    super.dispose();
  }

  void _onChanged() => setState(() {});

  @override
  Widget build(BuildContext context) {
    final hasText = widget.controller.text.isNotEmpty;
    return Container(
      height: 46,
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: kInk, width: 1.8),
        boxShadow: const [
          BoxShadow(
            color: Color(0x1F000000),
            offset: Offset(2, 2),
            blurRadius: 0,
          ),
        ],
      ),
      child: Row(
        children: [
          const SizedBox(width: 14),
          const Icon(Icons.search_rounded, size: 20, color: kMuted),
          const SizedBox(width: 8),
          Expanded(
            child: TextField(
              controller: widget.controller,
              focusNode: widget.focusNode,
              textInputAction: TextInputAction.search,
              style: const TextStyle(
                fontSize: 14,
                fontWeight: FontWeight.w600,
                color: kInk,
              ),
              decoration: InputDecoration(
                hintText: widget.hintText,
                hintStyle: const TextStyle(
                  fontSize: 13,
                  color: kMuted,
                  fontWeight: FontWeight.w500,
                ),
                border: InputBorder.none,
                isDense: true,
                contentPadding: EdgeInsets.zero,
              ),
            ),
          ),
          if (hasText)
            IconButton(
              onPressed: widget.controller.clear,
              tooltip: 'Bersihkan',
              icon: const Icon(Icons.close_rounded, size: 19, color: kMuted),
            )
          else
            const SizedBox(width: 10),
        ],
      ),
    );
  }
}

/// Chip pill ala hero kuning (dipakai di hero & kontrol halaman).
class HeroChip extends StatelessWidget {
  final String label;
  final bool active;
  final IconData? icon;
  final Color? dot;
  final VoidCallback? onTap;

  const HeroChip({
    super.key,
    required this.label,
    this.active = false,
    this.icon,
    this.dot,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(right: 7),
      child: Material(
        color: active ? kGold : Colors.white,
        shape: StadiumBorder(side: BorderSide(color: kInk, width: 1.6)),
        child: InkWell(
          onTap: onTap,
          customBorder: const StadiumBorder(),
          child: Container(
            margin: EdgeInsets.zero,
            padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 5),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                if (icon != null) ...[
                  Icon(icon, size: 13, color: kInk),
                  const SizedBox(width: 5),
                ],
                if (dot != null) ...[
                  Container(width: 9, height: 9, decoration: BoxDecoration(color: dot, shape: BoxShape.circle)),
                  const SizedBox(width: 6),
                ],
                Text(
                  label,
                  style: const TextStyle(
                    fontSize: 10,
                    fontWeight: FontWeight.w800,
                    color: kInk,
                    letterSpacing: 0.5,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
