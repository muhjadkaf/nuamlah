import 'package:namlah_shared/namlah_shared.dart';

/// Klien HTTP ke backend Namlah — semua endpoint & logika API ada di paket
/// `namlah_shared`. Subclass ini hanya mengisi konfigurasi app (baseUrl).
class ApiClient extends NamlahApi {
  ApiClient()
      : super(
          baseUrl: const String.fromEnvironment('LOKALMART_API_BASE', defaultValue: 'https://namlah-lokalmart.vercel.app'),
        );
}
