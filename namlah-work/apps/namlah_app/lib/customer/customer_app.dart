import 'package:flutter/material.dart';

import 'customer_gate.dart';
import 'lokalmart_theme.dart';

/// Root aplikasi pelanggan LokalMart (customer portal).
/// Dipakai oleh entry point `lib/main_customer.dart` — bukan aplikasi Namlah.
class LokalMartCustomerApp extends StatelessWidget {
  const LokalMartCustomerApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'LokalMart',
      debugShowCheckedModeBanner: false,
      theme: buildLokalMartTheme(),
      home: const CustomerGate(),
    );
  }
}
