import 'package:namlah_shared/namlah_shared.dart';

/// Klien HTTP Namlah — seluruh endpoint & logika API ada di paket `namlah_shared`.
/// Subclass ini hanya mengisi konfigurasi app (baseUrl + timeout).
///
/// Default host: `https://namlah.lokal.or.id` (proxy Vercel dihentikan 14 Nov 2026
/// — lihat `Docs/API-BASE-URL.md`). Override per build dengan
/// `--dart-define=NAMLAH_API_BASE=<url>`.
class ApiClient extends NamlahApi {
  ApiClient({String? baseUrl})
      : super(
          baseUrl: baseUrl ?? const String.fromEnvironment('NAMLAH_API_BASE', defaultValue: 'https://namlah.lokal.or.id'),
          connectTimeout: const Duration(seconds: 12),
          receiveTimeout: const Duration(seconds: 45),
        );
}

/// Klien HTTP untuk aplikasi pelanggan LokalMart (customer portal).
/// Host sama, override terpisah via `--dart-define=LOKALMART_API_BASE=<url>`.
class CustomerApiClient extends ApiClient {
  CustomerApiClient()
      : super(
          baseUrl: const String.fromEnvironment('LOKALMART_API_BASE', defaultValue: 'https://namlah.lokal.or.id'),
        );
}
