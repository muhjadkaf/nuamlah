import 'package:flutter_test/flutter_test.dart';

import 'package:lokalrtc/main.dart';
import 'package:lokalrtc/token_service.dart';
import 'package:lokalrtc/config.dart';

void main() {
  testWidgets('LokalRTC home renders join form', (tester) async {
    await tester.pumpWidget(const LokalRtcApp());
    expect(find.text('LokalRTC'), findsOneWidget);
    expect(find.text('Masuk Room →'), findsOneWidget);
    expect(find.text('Nama room'), findsOneWidget);
  });

  test('normalizeRoom prefixes namlah- and sanitizes', () {
    expect(normalizeRoom('rapat-ratu'), 'namlah-rapat-ratu');
    expect(normalizeRoom('namlah-x-1'), 'namlah-x-1');
    expect(normalizeRoom('Rapat Ratu!!'), 'namlah-rapat-ratu');
    expect(normalizeRoom('   '), '');
  });

  test('normalizeRoom rejects empty', () {
    expect(normalizeRoom('---'), '');
  });

  test('autoMode falls back to unconfigured without vars', () {
    const cfg = AppConfig(url: '', tokenUrl: '', prebakedToken: '', devMode: false);
    expect(cfg.autoMode, JoinMode.unconfigured);
    const dev = AppConfig(url: '', tokenUrl: '', prebakedToken: '', devMode: true);
    expect(dev.autoMode, JoinMode.dev);
  });

  test('fromDevKeys mints HS256-ish 3-part JWT', () async {
    final creds = await fromDevKeys(url: 'ws://localhost:7880', room: 'namlah-test', name: 'Tester');
    expect(creds.token.split('.'), hasLength(3));
    expect(creds.url, 'ws://localhost:7880');
    expect(creds.room, 'namlah-test');
  });
}
