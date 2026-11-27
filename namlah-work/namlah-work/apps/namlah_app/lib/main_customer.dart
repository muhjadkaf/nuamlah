import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'api_client.dart';
import 'cart.dart';
import 'customer/customer_app.dart';

/// Entry point aplikasi pelanggan LokalMart (customer portal).
/// Build:
///   flutter build apk  --flavor lokalmart --target lib/main_customer.dart \
///     --dart-define=LOKALMART_API_BASE=https://namlah.lokal.or.id
///   flutter build web  --target lib/main_customer.dart \
///     --dart-define=LOKALMART_API_BASE=https://namlah.lokal.or.id
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final api = CustomerApiClient();
  final cart = CartStore();
  await Future.wait([api.init(), cart.init()]);

  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider<ApiClient>.value(value: api),
        ChangeNotifierProvider<CartStore>.value(value: cart),
      ],
      child: const LokalMartCustomerApp(),
    ),
  );
}
