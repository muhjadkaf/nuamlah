import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:namlah/home_shell_scope.dart';

void main() {
  testWidgets('HomeShellScope.of di luar HomeShell mengembalikan fallback, tidak crash', (tester) async {
    late HomeShellScope scope;
    await tester.pumpWidget(MaterialApp(
      home: Builder(builder: (context) {
        scope = HomeShellScope.of(context);
        return const SizedBox();
      }),
    ));
    expect(scope.collapsed, isFalse);
    expect(scope.unread, 0);
    expect(scope.selectedTab, 0);
    expect(scope.title, 'Namlah');
    expect(() => scope.onToggleCollapsed(), returnsNormally);
    expect(() => scope.onSelectTab(2), returnsNormally);
    expect(() => scope.onOpenNotifikasi(), returnsNormally);
    expect(() => scope.onOpenKomunitas(), returnsNormally);
    expect(() => scope.onOpenAktivitas(), returnsNormally);
    expect(() => scope.onOpenAkun(), returnsNormally);
  });

  testWidgets('maybeOf mengembalikan null di luar HomeShell', (tester) async {
    late HomeShellScope? scope;
    await tester.pumpWidget(MaterialApp(
      home: Builder(builder: (context) {
        scope = HomeShellScope.maybeOf(context);
        return const SizedBox();
      }),
    ));
    expect(scope, isNull);
  });
}
