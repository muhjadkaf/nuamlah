import 'package:namlah_shared/namlah_shared.dart';

/// Klien HTTP ke backend Namlah — semua endpoint & logika API ada di paket
/// `namlah_shared` (dipendensi dari git repo `muhjadkaf/namlah-shared`).
/// Subclass ini hanya mengisi konfigurasi app (baseUrl + timeout).
class ApiClient extends NamlahApi {
  ApiClient()
      : super(
          baseUrl: const String.fromEnvironment('DRIVER_API_BASE', defaultValue: 'https://namlah-lokalmart.vercel.app'),
          connectTimeout: const Duration(seconds: 12),
          receiveTimeout: const Duration(seconds: 45),
        );
}
