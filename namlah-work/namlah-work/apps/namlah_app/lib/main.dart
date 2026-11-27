import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'api_client.dart';
import 'cart.dart';
import 'screens/auth_gate.dart';
import 'screens/home_shell.dart';
import 'services/trip_link.dart';
import 'theme.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final api = ApiClient();
  final cart = CartStore();
  // Jangan biarkan satu init gagal menghentikan boot — app harus tetap jalan.
  try {
    await api.init();
  } catch (e, st) {
    // ignore: avoid_print
    print('init api gagal: $e\n$st');
  }
  try {
    await cart.init();
  } catch (e, st) {
    // ignore: avoid_print
    print('init cart gagal: $e\n$st');
  }

  // Tautan .../app/?trip=123&t=... dibaca sebelum runApp, lalu dibuka
  // setelah HomeShell siap (atau setelah login bila sesi belum ada).
  TripLink.captureFromWeb();
  try {
    await TripLink.resolve(api);
  } catch (_) {
    // abaikan — retry dilakukan di HomeShell
  }

  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider<ApiClient>.value(value: api),
        ChangeNotifierProvider<CartStore>.value(value: cart),
      ],
      child: const NamlahApp(),
    ),
  );
}

class NamlahApp extends StatelessWidget {
  const NamlahApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Namlah',
      debugShowCheckedModeBanner: false,
      theme: buildNamlahTheme(),
      home: const AuthGate(),
      routes: {
        '/home': (_) => const HomeShell(),
      },
    );
  }
}
