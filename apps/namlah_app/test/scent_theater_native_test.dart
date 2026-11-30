import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:namlah/widgets/scent_theater_native.dart';

void main() {
  testWidgets('ScentTheaterNative renders product QR/scene/chat/gift/process commands', (tester) async {
    final controller = ScentTheaterController();
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: SizedBox(
          width: 900,
          height: 700,
          child: ScentTheaterNative(
            brand: 'lokal',
            channel: 'live',
            embedded: true,
            enablePolling: false,
            controller: controller,
          ),
        ),
      ),
    ));
    await tester.pump();

    expect(find.text('LOKAL'), findsOneWidget);
    expect(find.textContaining('SCENE BOOT'), findsOneWidget);

    controller.push({
      'command': 'product',
      'payload': {
        'product': {
          'name': 'Kopi Senja Native',
          'description': 'Botol diamond clear black\nTop: bergamot\nHeart: kopi\nBase: amber',
          'price': 185000,
          'url': 'https://scent.lokal.or.id/quote/test-native',
          'qrUrl': 'https://api.qrserver.com/v1/create-qr-code/?size=320x320&data=test',
          'bottle': {'baseId': 'diamond', 'finish': 'clear', 'capFinish': 'black', 'dye': 'kopi'}
        }
      }
    });
    await tester.pump();
    expect(find.text('SCAN & ORDER'), findsOneWidget);
    expect(find.text('Kopi Senja Native'), findsWidgets);
    expect(find.text('Rp185.000'), findsOneWidget);
    expect(find.textContaining('Screenshot QR ini untuk pesan'), findsOneWidget);
    expect(find.textContaining('SCENE RESULT'), findsOneWidget);
    expect(find.textContaining('Produk aktif'), findsOneWidget);

    controller.push({'command': 'chat', 'payload': {'username': 'budi', 'text': 'mau kopi'}});
    await tester.pump();
    expect(find.textContaining('budi', findRichText: true), findsWidgets);
    expect(find.textContaining('mau kopi', findRichText: true), findsWidgets);

    controller.push({'command': 'gift', 'payload': {'username': 'sari', 'tier': 'rose'}});
    await tester.pump();
    expect(find.textContaining('sari'), findsWidgets);
    expect(find.textContaining('rose'), findsWidgets);

    controller.push({'command': 'process', 'payload': {}});
    await tester.pump();
    controller.push({'command': 'processStage', 'payload': {'stage': 2, 'label': 'Mixing'}});
    await tester.pump();
    expect(find.textContaining('PROCESS 2'), findsOneWidget);
    expect(find.textContaining('Mixing'), findsWidgets);

    controller.push({'command': 'cameraZoomIn', 'payload': {}});
    await tester.pump();
    expect(find.textContaining('Zoom'), findsWidgets);

    controller.push({'command': 'racks', 'payload': {}});
    await tester.pump();
    expect(find.textContaining('SCENE RACKS'), findsOneWidget);

    controller.push({'command': 'reset', 'payload': {}});
    await tester.pump();
    expect(find.textContaining('SCENE BOOT'), findsOneWidget);
  });
}

