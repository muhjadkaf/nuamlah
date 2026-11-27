import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'api_client.dart';
import 'screens/auth_gate.dart';
import 'theme.dart';
import 'widgets/flagship_splash.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final api = ApiClient();
  await api.init();

  runApp(
    ChangeNotifierProvider<ApiClient>.value(
      value: api,
      child: const LokalMartApp(),
    ),
  );
}

class LokalMartApp extends StatelessWidget {
  const LokalMartApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'LokalMart',
      debugShowCheckedModeBanner: false,
      theme: buildCustomerTheme(),
      // Webapp dikunci ke skala teks wajar agar angka PIN & judul tidak meluber.
      builder: (context, child) => MediaQuery.withClampedTextScaling(
        minScaleFactor: 0.85,
        maxScaleFactor: 1.0,
        child: child ?? const SizedBox.shrink(),
      ),
      home: const FlagshipSplash(child: AuthGate()),
    );
  }
}
