import 'package:flutter/material.dart';

/// Berbagi state shell (banner ciut/expand, badge notifikasi) ke semua tab.
class HomeShellScope extends InheritedWidget {
  final bool collapsed;
  final VoidCallback onToggleCollapsed;
  final int unread;
  final VoidCallback onOpenNotifikasi;
  final VoidCallback onOpenKomunitas;
  final VoidCallback onOpenAktivitas;
  final VoidCallback onOpenAkun;
  final void Function(int index) onSelectTab;
  final int selectedTab;
  final String title;
  final String subtitle;

  /// Eyebrow brand di banner (mis. 'NAMLAH' / 'LOKALMART') + emblem emoji.
  final String brand;
  final String emblem;

  const HomeShellScope({
    super.key,
    required this.collapsed,
    required this.onToggleCollapsed,
    required this.unread,
    required this.onOpenNotifikasi,
    required this.onOpenKomunitas,
    required this.onOpenAktivitas,
    required this.onOpenAkun,
    required this.onSelectTab,
    required this.selectedTab,
    required this.title,
    required this.subtitle,
    this.brand = 'NAMLAH',
    this.emblem = '🐜',
    required super.child,
  });

  /// Aman dipakai di layar mana pun: jika dipanggil di atas `Navigator`
  /// (layar hasil push, di atas `HomeShell`), kembalikan scope fallback
  /// no-op alih-alih melempar "Null check operator used on a null value".
  static HomeShellScope of(BuildContext context) {
    return context.dependOnInheritedWidgetOfExactType<HomeShellScope>() ?? const _FallbackHomeShellScope();
  }

  /// Null bila tidak ada di atas widget ini.
  static HomeShellScope? maybeOf(BuildContext context) => context.dependOnInheritedWidgetOfExactType<HomeShellScope>();

  @override
  bool updateShouldNotify(HomeShellScope oldWidget) =>
      collapsed != oldWidget.collapsed ||
      unread != oldWidget.unread ||
      selectedTab != oldWidget.selectedTab ||
      title != oldWidget.title ||
      subtitle != oldWidget.subtitle ||
      brand != oldWidget.brand ||
      emblem != oldWidget.emblem;
}

class _FallbackHomeShellScope extends HomeShellScope {
  const _FallbackHomeShellScope()
      : super(
          collapsed: false,
          onToggleCollapsed: _noop,
          unread: 0,
          onOpenNotifikasi: _noop,
          onOpenKomunitas: _noop,
          onOpenAktivitas: _noop,
          onOpenAkun: _noop,
          onSelectTab: _noopSelect,
          selectedTab: 0,
          title: 'Namlah',
          subtitle: '',
          child: const SizedBox.shrink(),
        );

  static void _noop() {}
  static void _noopSelect(int _) {}
}
