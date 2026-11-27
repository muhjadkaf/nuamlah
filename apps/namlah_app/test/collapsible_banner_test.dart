import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:namlah/home_shell_scope.dart';
import 'package:namlah/widgets/collapsible_banner.dart';

class _Harness extends StatelessWidget {
  final bool collapsed;
  const _Harness({required this.collapsed});

  @override
  Widget build(BuildContext context) => HomeShellScope(
        collapsed: collapsed,
        onToggleCollapsed: () {},
        unread: 3,
        onOpenNotifikasi: () {},
        onOpenKomunitas: () {},
        onOpenAktivitas: () {},
        onOpenAkun: () {},
        onSelectTab: (_) {},
        selectedTab: 0,
        title: 'Komunitas',
        subtitle: 'koloni_kaliwates',
        child: MaterialApp(
          home: Scaffold(
            body: Column(
              children: [
                CollapsibleBanner(
                  title: 'Komunitas',
                  subtitle: 'koloni_kaliwates',
                  expandedChild: const SizedBox(
                    height: 48,
                    child: Center(child: Text('kontrol-slot')),
                  ),
                ),
              ],
            ),
          ),
        ),
      );
}

void main() {
  testWidgets('CollapsibleBanner expanded render (emblem, judul, slot, handle)', (tester) async {
    await tester.pumpWidget(const _Harness(collapsed: false));
    expect(find.text('Komunitas'), findsOneWidget);
    expect(find.text('NAMLAH · KOLONI_KALIWATES'), findsOneWidget);
    expect(find.text('kontrol-slot'), findsOneWidget);
    // Tombol notifikasi & pill "Saya" sengaja dibuang dari banner (tapak bawah = Akun & bottom nav).
    expect(find.byTooltip('Notifikasi'), findsNothing);
    expect(find.text('Saya'), findsNothing);
    expect(tester.takeException(), isNull);
  });

  testWidgets('CollapsibleBanner minimized render (chevron expand)', (tester) async {
    await tester.pumpWidget(const _Harness(collapsed: true));
    expect(find.text('Komunitas'), findsOneWidget);
    expect(find.byTooltip('Perluas banner'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
