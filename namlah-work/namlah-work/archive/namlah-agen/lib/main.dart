import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'api_client.dart';
import 'screens/auth_gate.dart';
import 'theme.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final api = ApiClient();
  await api.init();

  runApp(
    ChangeNotifierProvider<ApiClient>.value(
      value: api,
      child: const AgenLokalMartApp(),
    ),
  );
}

class AgenLokalMartApp extends StatelessWidget {
  const AgenLokalMartApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Agen LokalMart',
      debugShowCheckedModeBanner: false,
      theme: buildAgenTheme(),
      home: const AuthGate(),
    );
  }
}
