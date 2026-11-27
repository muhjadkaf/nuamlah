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
      child: const NamlahDriverApp(),
    ),
  );
}

class NamlahDriverApp extends StatelessWidget {
  const NamlahDriverApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Namlah Driver',
      debugShowCheckedModeBanner: false,
      theme: buildDriverTheme(),
      home: const AuthGate(),
    );
  }
}
